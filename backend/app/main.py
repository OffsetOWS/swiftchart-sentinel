"""Standalone FastAPI entry point for SwiftChart Sentinel (CoinGecko Long Tail Hackathon)."""
from contextlib import asynccontextmanager
import asyncio
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.sentinel import router as sentinel_router
from app.sentinel.config import get_sentinel_settings
from app.sentinel.service import get_sentinel_service


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_sentinel_settings()
    worker_task = None
    if settings.sentinel_enabled:
        service = get_sentinel_service()
        worker_task = asyncio.create_task(service.loop())
        service.worker = worker_task
    try:
        yield
    finally:
        if worker_task is not None:
            worker_task.cancel()
            try:
                await worker_task
            except asyncio.CancelledError:
                pass


app = FastAPI(
    title="SwiftChart Sentinel API",
    description="Solana long-tail token discovery, conservative qualification, and on-chain intelligence powered by CoinGecko API.",
    version="1.0.0",
    lifespan=lifespan,
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ALLOW_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(sentinel_router, prefix="/api")


@app.get("/health")
async def health():
    settings = get_sentinel_settings()
    return {
        "status": "ok",
        "service": "swiftchart-sentinel",
        "sentinel_enabled": settings.sentinel_enabled,
        "admission_enabled": settings.sentinel_admission_enabled,
        "live_trading_enabled": False,
    }
