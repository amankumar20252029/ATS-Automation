"""FastAPI entrypoint for Greenhouse Multi-Company ATS Automation platform."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import CORS_ORIGINS, ensure_directories
from .database import init_db
from .logging_config import get_logger, log_event, setup_logging
from .routers import applications, companies, dashboard, jobs, profile, resumes
from .services.discovery import seed_companies_from_registry_and_audit


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    ensure_directories()
    setup_logging()
    init_db()
    seed_companies_from_registry_and_audit()
    logger = get_logger("main")
    log_event(logger, "Greenhouse ATS Automation API initialized")
    yield


app = FastAPI(
    title="Greenhouse Multi-Company ATS Job Application Automation",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard.router)
app.include_router(profile.router)
app.include_router(resumes.router)
app.include_router(companies.router)
app.include_router(jobs.router)
app.include_router(applications.router)


@app.get("/")
def root() -> dict:
    return {
        "service": "Greenhouse ATS Automation API",
        "docs": "/docs",
        "companies_registered": 30,
    }
