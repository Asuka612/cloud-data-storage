$ErrorActionPreference = 'Stop'

$repoRoot = $PSScriptRoot
$backendDir = Join-Path $repoRoot 'backend'
$frontendDir = Join-Path $repoRoot 'frontend'
$python = Join-Path $backendDir 'venv\Scripts\python.exe'
$node = (Get-Command node.exe -ErrorAction Stop).Source
$backendEnv = Join-Path $backendDir '.env'
$rootEnv = Join-Path $repoRoot '.env'
$composeFile = Join-Path $repoRoot 'docker\docker-compose.yml'
$backendPidFile = Join-Path $env:TEMP 'cloud-data-storage-backend.pid'
$frontendPidFile = Join-Path $env:TEMP 'cloud-data-storage-frontend.pid'
$backendStdoutLog = Join-Path $env:TEMP 'cloud-data-storage-backend.out.log'
$backendStderrLog = Join-Path $env:TEMP 'cloud-data-storage-backend.err.log'
$frontendStdoutLog = Join-Path $env:TEMP 'cloud-data-storage-frontend.out.log'
$frontendStderrLog = Join-Path $env:TEMP 'cloud-data-storage-frontend.err.log'
$databaseProbeStdout = Join-Path $env:TEMP 'cloud-data-storage-database-probe.out.log'
$databaseProbeStderr = Join-Path $env:TEMP 'cloud-data-storage-database-probe.err.log'
$backendPattern = '-m\s+uvicorn\s+app\.main:app.*--port\s+8000'
$frontendPattern = 'vite[\\/]bin[\\/]vite\.js.*--port\s+5173'

if (-not (Test-Path $python)) {
    throw "Backend virtual environment not found: $python"
}
if (-not (Test-Path (Join-Path $frontendDir 'node_modules\vite\bin\vite.js'))) {
    throw "Frontend dependencies not found. Run npm install in $frontendDir first."
}
if (-not (Test-Path $backendEnv)) {
    throw "Backend environment file not found: $backendEnv"
}
if (-not (Test-Path $rootEnv)) {
    throw "Docker environment file not found: $rootEnv"
}

$secretLine = Get-Content $backendEnv | Where-Object { $_ -match '^\s*JWT_SECRET_KEY\s*=' } | Select-Object -First 1
if (-not $secretLine) {
    throw "JWT_SECRET_KEY is missing from $backendEnv"
}
$jwtSecret = ($secretLine -split '=', 2)[1].Trim().Trim('"').Trim("'")
if (-not $jwtSecret) {
    throw "JWT_SECRET_KEY is empty in $backendEnv"
}

$minutesLine = Get-Content $backendEnv | Where-Object { $_ -match '^\s*JWT_ACCESS_TOKEN_MINUTES\s*=' } | Select-Object -First 1
$env:JWT_SECRET = $jwtSecret
if ($minutesLine) {
    $env:ACCESS_TOKEN_EXPIRE_MINUTES = ($minutesLine -split '=', 2)[1].Trim().Trim('"').Trim("'")
}

Push-Location $repoRoot
try {
    & docker compose --env-file $rootEnv -f $composeFile up -d mysql storage
    if ($LASTEXITCODE -ne 0) {
        throw 'Could not start MySQL and Silo with Docker Compose.'
    }
}
finally {
    Pop-Location
}

$databaseReady = $false
$databaseCheck = 'from app.database.connection import check_database_connection; check_database_connection()'
Push-Location $backendDir
try {
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        $probe = Start-Process `
            -FilePath $python `
            -ArgumentList @('-c', ('"' + $databaseCheck + '"')) `
            -WorkingDirectory $backendDir `
            -RedirectStandardOutput $databaseProbeStdout `
            -RedirectStandardError $databaseProbeStderr `
            -PassThru `
            -Wait
        if ($probe.ExitCode -eq 0) {
            $databaseReady = $true
            break
        }
        Start-Sleep -Seconds 1
    }
}
finally {
    Pop-Location
}
if (-not $databaseReady) {
    throw 'MySQL did not become available. Check the Docker containers and backend/.env.'
}

$backendListener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
    Select-Object -First 1
if ($backendListener) {
    $existingBackend = Get-CimInstance Win32_Process -Filter "ProcessId = $($backendListener.OwningProcess)"
    if (-not $existingBackend -or $existingBackend.CommandLine -notmatch $backendPattern) {
        throw "Port 8000 is already in use by another process (PID $($backendListener.OwningProcess))."
    }
    Set-Content -Path $backendPidFile -Value $existingBackend.ProcessId -NoNewline
    $health = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health' -TimeoutSec 5
    if ($health.status -ne 'healthy') {
        throw 'A backend process is listening on port 8000 but did not pass its health check.'
    }
    Write-Output 'Backend is already running at http://127.0.0.1:8000'
}
else {
    $backendProcess = Start-Process `
        -FilePath $python `
        -ArgumentList @('-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8000') `
        -WorkingDirectory $backendDir `
        -RedirectStandardOutput $backendStdoutLog `
        -RedirectStandardError $backendStderrLog `
        -PassThru

    $serverProcess = $null
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        $listener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
            Select-Object -First 1
        if ($listener) {
            $serverProcess = Get-CimInstance Win32_Process -Filter "ProcessId = $($listener.OwningProcess)"
            break
        }
        if ($backendProcess.HasExited) {
            break
        }
        Start-Sleep -Seconds 1
    }

    if (-not $serverProcess -or $serverProcess.CommandLine -notmatch $backendPattern) {
        throw "Backend failed to start. Check its log: $backendStderrLog"
    }

    $health = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health' -TimeoutSec 5
    if ($health.status -ne 'healthy') {
        Stop-Process -Id $serverProcess.ProcessId -ErrorAction SilentlyContinue
        throw 'Backend started but did not pass its health check.'
    }

    Set-Content -Path $backendPidFile -Value $serverProcess.ProcessId -NoNewline
    Write-Output 'Backend is running at http://127.0.0.1:8000'
}

$frontendListener = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue |
    Select-Object -First 1
if ($frontendListener) {
    $existingFrontend = Get-CimInstance Win32_Process -Filter "ProcessId = $($frontendListener.OwningProcess)"
    if (-not $existingFrontend -or $existingFrontend.CommandLine -notmatch $frontendPattern) {
        throw "Port 5173 is already in use by another process (PID $($frontendListener.OwningProcess))."
    }
    Set-Content -Path $frontendPidFile -Value $existingFrontend.ProcessId -NoNewline
    Write-Output 'Frontend is already running at http://127.0.0.1:5173'
}
else {
    $frontendProcess = Start-Process `
        -FilePath $node `
        -ArgumentList @('node_modules/vite/bin/vite.js', '--host', '127.0.0.1', '--port', '5173', '--strictPort') `
        -WorkingDirectory $frontendDir `
        -RedirectStandardOutput $frontendStdoutLog `
        -RedirectStandardError $frontendStderrLog `
        -PassThru

    $serverProcess = $null
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        $listener = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue |
            Select-Object -First 1
        if ($listener) {
            $serverProcess = Get-CimInstance Win32_Process -Filter "ProcessId = $($listener.OwningProcess)"
            break
        }
        if ($frontendProcess.HasExited) {
            break
        }
        Start-Sleep -Seconds 1
    }

    if (-not $serverProcess -or $serverProcess.CommandLine -notmatch $frontendPattern) {
        throw "Frontend failed to start. Check its log: $frontendStderrLog"
    }

    $response = Invoke-WebRequest -Uri 'http://127.0.0.1:5173/' -UseBasicParsing -TimeoutSec 5
    if ($response.StatusCode -ne 200) {
        Stop-Process -Id $serverProcess.ProcessId -ErrorAction SilentlyContinue
        throw 'Frontend started but did not pass its HTTP check.'
    }

    Set-Content -Path $frontendPidFile -Value $serverProcess.ProcessId -NoNewline
    Write-Output 'Frontend is running at http://127.0.0.1:5173'
}

Write-Output 'API docs: http://127.0.0.1:8000/docs'
Write-Output 'Following backend and frontend logs. Ctrl+C stops monitoring only; services keep running.'

$logFiles = @(
    $backendStdoutLog,
    $backendStderrLog,
    $frontendStdoutLog,
    $frontendStderrLog
)
foreach ($logFile in $logFiles) {
    if (-not (Test-Path $logFile)) {
        New-Item -Path $logFile -ItemType File | Out-Null
    }
}
Get-Content -Path $logFiles -Tail 0 -Wait
