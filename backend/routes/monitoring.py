"""Monitoring start/stop/status endpoints."""

from fastapi import APIRouter, HTTPException

from backend.schemas.cameras import (
    MonitoringStartRequest,
    MonitoringStatusResponse,
)
from backend.services.monitoring_service import get_monitoring_service

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@router.post("/start", response_model=MonitoringStatusResponse)
def start_monitoring(body: MonitoringStartRequest = MonitoringStartRequest()):
    service = get_monitoring_service()
    ok = service.start(
        camera_source=body.camera_source,
        model_path=body.model_path,
    )
    if not ok:
        raise HTTPException(
            status_code=500,
            detail="Failed to start monitoring. Check camera source and model path.",
        )
    status = service.get_status()
    return MonitoringStatusResponse(**status)


@router.post("/stop", response_model=MonitoringStatusResponse)
def stop_monitoring():
    service = get_monitoring_service()
    service.stop()
    status = service.get_status()
    return MonitoringStatusResponse(**status)


@router.get("/status", response_model=MonitoringStatusResponse)
def monitoring_status():
    service = get_monitoring_service()
    status = service.get_status()
    return MonitoringStatusResponse(**status)
