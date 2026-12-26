"""FastAPI application entrypoint for CRISISIQ."""

from contextlib import asynccontextmanager
import sqlite3

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api.health import router as health_router
from backend.api.routes.incidents import router as incidents_router
from backend.api.routes.logistics import router as logistics_router
from backend.api.routes.resources import router as resources_router
from backend.api.routes.sectors import router as sectors_router
from backend.api.routes.simulation import router as simulation_router
from backend.config import APP_NAME, APP_VERSION, CORS_ORIGINS
from database.connection import init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=f"{APP_NAME} API",
    version="0.2.0",
    description="Adaptive crisis intelligence and resource optimization platform API.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(sqlite3.IntegrityError)
async def integrity_error_handler(_: Request, exc: sqlite3.IntegrityError):
    return JSONResponse(
        status_code=409,
        content={"detail": f"Database constraint violation: {exc}"},
    )


app.include_router(health_router, prefix="/api", tags=["system"])
app.include_router(sectors_router, prefix="/api")
app.include_router(incidents_router, prefix="/api")
app.include_router(resources_router, prefix="/api")
app.include_router(logistics_router, prefix="/api")
app.include_router(simulation_router, prefix="/api")


@app.get("/")
def root() -> dict[str, str]:
    return {
        "service": APP_NAME,
        "version": APP_VERSION,
        "status": "ok",
        "health": "/api/health",
        "docs": "/docs",
    }
