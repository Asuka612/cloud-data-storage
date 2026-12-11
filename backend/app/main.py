from fastapi import FastAPI

from app.api.files import router as files_router
from app.api.storage import router as storage_router

app = FastAPI(
    title="Cloud Data Storage API",
    description="Backend quản lý và lưu trữ tập tin trên Cloud",
    version="1.0.0"
)


# Đăng ký các API quản lý tập tin
app.include_router(files_router)
app.include_router(storage_router)

@app.get("/")
def home():
    return {
        "message": "Cloud Data Storage Backend is running!"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }