$ErrorActionPreference = 'Stop'

$repoRoot = $PSScriptRoot
$rootEnv = Join-Path $repoRoot '.env'
$composeFile = Join-Path $repoRoot 'docker\docker-compose.yml'

function Stop-ManagedServer {
    param(
        [int]$Port,
        [string]$PidFile,
        [string]$CommandPattern,
        [string]$Name
    )

    $target = $null
    if (Test-Path $PidFile) {
        $savedPid = (Get-Content $PidFile -Raw).Trim()
        if ($savedPid -match '^\d+$') {
            $target = Get-CimInstance Win32_Process -Filter "ProcessId = $savedPid"
        }
    }

    if (-not $target) {
        $listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
            Select-Object -First 1
        if ($listener) {
            $target = Get-CimInstance Win32_Process -Filter "ProcessId = $($listener.OwningProcess)"
        }
    }

    if (-not $target) {
        Remove-Item $PidFile -ErrorAction SilentlyContinue
        Write-Output "$Name is not running."
        return
    }

    if ($target.CommandLine -notmatch $CommandPattern) {
        throw "Refusing to stop unrelated process PID $($target.ProcessId) on port $Port."
    }

    Stop-Process -Id $target.ProcessId
    for ($attempt = 0; $attempt -lt 15; $attempt++) {
        if (-not (Get-Process -Id $target.ProcessId -ErrorAction SilentlyContinue)) {
            break
        }
        Start-Sleep -Seconds 1
    }

    if (Get-Process -Id $target.ProcessId -ErrorAction SilentlyContinue) {
        throw "$Name process PID $($target.ProcessId) did not stop."
    }

    Remove-Item $PidFile -ErrorAction SilentlyContinue
    Write-Output "$Name stopped."
}

Stop-ManagedServer `
    -Port 5173 `
    -PidFile (Join-Path $env:TEMP 'cloud-data-storage-frontend.pid') `
    -CommandPattern 'vite[\\/]bin[\\/]vite\.js.*--port\s+5173' `
    -Name 'Frontend'

Stop-ManagedServer `
    -Port 8000 `
    -PidFile (Join-Path $env:TEMP 'cloud-data-storage-backend.pid') `
    -CommandPattern '-m\s+uvicorn\s+app\.main:app.*--port\s+8000' `
    -Name 'Backend'

if (-not (Test-Path $rootEnv)) {
    throw "Docker environment file not found: $rootEnv"
}

Push-Location $repoRoot
try {
    & docker compose --env-file $rootEnv -f $composeFile stop mysql storage
    if ($LASTEXITCODE -ne 0) {
        throw 'Could not stop MySQL and Silo with Docker Compose.'
    }
}
finally {
    Pop-Location
}

Write-Output 'All project services stopped. Database volumes are preserved.'
