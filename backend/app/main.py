from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_v1_router
from app.core.config import settings
from app.infrastructure.cache.redis import redis_manager
from app.infrastructure.database.session import db_manager
from app.infrastructure.logging.logger import RequestIDMiddleware, setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    await db_manager.init_db()
    await redis_manager.initialize()
    yield
    await db_manager.close()
    await redis_manager.close()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(RequestIDMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_CREDENTIALS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_v1_router)


@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": settings.APP_VERSION}
