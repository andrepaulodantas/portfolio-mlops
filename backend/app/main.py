"""PulseML FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import drift, experiments, health, models, overview
from app import config, database
from app.services.seed import seed_if_empty


@asynccontextmanager
async def lifespan(_app: FastAPI):
    database.init_db()
    if config.settings.seed_on_startup:
        db = database.SessionLocal()
        try:
            seed_if_empty(db)
        finally:
            db.close()
    yield


app = FastAPI(
    title=config.settings.app_name,
    version=config.settings.app_version,
    description="Model registry, experiment tracker, and drift monitor.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(overview.router)
app.include_router(models.router)
app.include_router(experiments.router)
app.include_router(drift.router)
