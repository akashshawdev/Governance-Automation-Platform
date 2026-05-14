from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from app.core.config import settings
from app.api.endpoints import assets, compliance, policies, jobs, reports, auth
from app.db.session import engine
from app.db.base import Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    description="Enterprise Data Governance & Compliance Automation Platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth.router,       prefix="/api/v1/auth",       tags=["Authentication"])
app.include_router(assets.router,     prefix="/api/v1/assets",     tags=["Data Assets"])
app.include_router(compliance.router, prefix="/api/v1/compliance", tags=["Compliance"])
app.include_router(policies.router,   prefix="/api/v1/policies",   tags=["Policies"])
app.include_router(jobs.router,       prefix="/api/v1/jobs",       tags=["Jobs"])
app.include_router(reports.router,    prefix="/api/v1/reports",    tags=["Reports"])


@app.get("/health", tags=["Health"])
async def health_check():
    return JSONResponse({"status": "healthy", "service": settings.APP_NAME})


@app.get("/metrics", tags=["Monitoring"])
async def prometheus_metrics():
    """Prometheus-compatible metrics endpoint."""
    from app.services.metrics_service import get_metrics_text
    return JSONResponse(await get_metrics_text())
