"""Camera endpoints."""

from fastapi import APIRouter

from backend.schemas.cameras import CameraResponse
from database.repository import CameraRepository

router = APIRouter(prefix="/cameras", tags=["cameras"])


@router.get("", response_model=list[CameraResponse])
def list_cameras():
    repo = CameraRepository()
    cameras = repo.get_cameras()
    return [
        CameraResponse(
            id=c.id,
            name=c.name,
            source_type=c.source_type,
            source_reference=c.source_reference,
            enabled=c.enabled,
            created_at=c.created_at,
        )
        for c in cameras
    ]
