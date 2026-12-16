"""FastAPI application entry point for the AI-Powered Railway Maintenance Block Planner."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, SessionLocal, engine
from app.routers import health, maintenance, reference
from app.services.data_loader import seed_database_from_csv


def initialize_database() -> None:
    """Create tables and seed initial demonstration CSV data if empty."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database_from_csv(db)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="AI-Powered Railway Maintenance Block Planner (Prototype)",
    description=(
        "Decision-support API for recommending Track A maintenance block windows at Yelahanka "
        "Railway Station using Google OR-Tools and configurable occupancy models."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(reference.router)
app.include_router(maintenance.router)
