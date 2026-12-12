"""
ToolTune FastAPI Application.
Conforms to PRD Section 9, 10, and 11.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.config import settings
from backend.app.database import init_db, AsyncSessionLocal
from backend.app.services.seed_service import seed_initial_data
from backend.app.api.v1.projects import router as projects_router
from backend.app.api.v1.tools import router as tools_router
from backend.app.api.v1.datasets import router as datasets_router
from backend.app.api.v1.experiments import router as experiments_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize tables and seed baseline tools + benchmark dataset
    await init_db()
    async with AsyncSessionLocal() as session:
        await seed_initial_data(session)
    yield
    # Shutdown logic if needed


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="LLM Tool Selection Evaluation & Optimization Platform API",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routers
app.include_router(projects_router, prefix=settings.API_V1_STR)
app.include_router(tools_router, prefix=settings.API_V1_STR)
app.include_router(datasets_router, prefix=settings.API_V1_STR)
app.include_router(experiments_router, prefix=settings.API_V1_STR)


@app.get("/health")
@app.get(f"{settings.API_V1_STR}/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "tooltune-backend",
        "version": settings.VERSION
    }
