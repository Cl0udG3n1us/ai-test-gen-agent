"""FastAPI application entry point."""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.config import settings
from src.webhook.handler import router as webhook_router

logging.basicConfig(level=settings.log_level.upper())
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan: startup and shutdown events."""
    logger.info("Starting %s", settings.app_name)
    yield
    logger.info("Shutting down %s", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    description="AI-powered test generation agent for GitHub Pull Requests",
    lifespan=lifespan,
)

app.include_router(webhook_router, prefix="/webhook")


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint for Azure Container Apps."""
    return {"status": "healthy", "service": settings.app_name}
