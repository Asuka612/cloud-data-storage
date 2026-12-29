import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.api.checkout import router as checkout_router
from app.api.demo import router as demo_router
from app.api.sessions import router as sessions_router
from app.config import settings, validate_startup_settings
from app.database import Base, engine
from app import models
from app.webhook_worker import run_webhook_worker


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if not settings.api_secret or not settings.webhook_secret:
        raise RuntimeError("CLOUDPAY_API_SECRET and CLOUDPAY_WEBHOOK_SECRET must be configured")
    validate_startup_settings()
    Base.metadata.create_all(bind=engine)
    worker = asyncio.create_task(run_webhook_worker())
    try:
        yield
    finally:
        worker.cancel()
        try:
            await worker
        except asyncio.CancelledError:
            pass


app = FastAPI(title="CloudPay Gateway", version="1.0.0", lifespan=lifespan)
app.include_router(sessions_router)
app.include_router(checkout_router)
app.include_router(demo_router)


@app.get("/health")
def health():
    return JSONResponse({"status": "ok"})
