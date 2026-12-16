from fastapi import FastAPI

from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.billing import router as billing_router
from app.api.files import router as files_router
from app.api.storage import router as storage_router
from app.api.users import router as users_router

app = FastAPI(
    title="Cloud Data Storage API",
    description="Backend quản lý và lưu trữ tập tin trên Cloud",
    version="1.0.0"
)


# Đăng ký các API
app.include_router(auth_router)
app.include_router(billing_router)
app.include_router(users_router)
app.include_router(admin_router)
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
