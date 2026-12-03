"""Health check endpoint."""

from fastapi import APIRouter

from config.settings import get_settings
from backend.schemas.cameras import HealthResponse
from backend.services.monitoring_service import get_monitoring_service
from database.connection import get_database

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check():
    settings = get_settings()
    monitoring = get_monitoring_service()
    status_info = monitoring.get_status()

    db_ok = "ok"
    try:
        get_database()
    except Exception:
        db_ok = "error"

    model_loaded = False
    detector = status_info.get("detector")
    if detector:
        model_loaded = detector.get("model_loaded", False)

    return HealthResponse(
        status="healthy" if db_ok == "ok" else "degraded",
        app_name=settings.app_name,
        version=settings.app_version,
        database=db_ok,
        model_loaded=model_loaded,
        monitoring_active=monitoring.is_running,
    )
