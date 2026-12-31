"""FixSense FastAPI Application Entrypoint."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.routers import analytics, auth, blocks, complaints, ml, notifications, users
from app.services.ml_inference import ml_service


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Preload the trained ML model on startup so inference is instant.
    ml_service.load()
    yield


app = FastAPI(
    title="FixSense API",
    description="AI-Powered Complaint Intelligence System for Apartment Maintenance",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(blocks.router)
app.include_router(users.router)
app.include_router(complaints.router)
app.include_router(ml.router)
app.include_router(analytics.router)
app.include_router(notifications.router)


@app.get("/api/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)):
    db_ok = False
    db_error = None
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception as exc:
        db_error = type(exc).__name__

    payload = {
        "status": "ok" if db_ok else "degraded",
        "service": "FixSense API",
        "environment": settings.APP_ENV,
        "database_connected": db_ok,
        "database_backend": settings.DATABASE_URL.split("://")[0],
        "ml_model_loaded": ml_service.loaded,
        "ml_model_name": ml_service.metadata.get("selected_model") if ml_service.loaded else None,
    }
    if not db_ok:
        payload["database_error"] = db_error
        return JSONResponse(status_code=503, content=payload)
    return payload
