from fastapi import FastAPI

app = FastAPI(
    title="Cloud Data Storage API",
    description="Backend quản lý và lưu trữ tập tin trên Cloud",
    version="1.0.0"
)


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