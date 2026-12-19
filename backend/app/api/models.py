"""Model registry endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schemas import PromoteRequest, RegisteredModelOut, StageTransitionOut
from app.services import registry

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("", response_model=list[RegisteredModelOut])
def list_models(db: Session = Depends(get_db)) -> list[RegisteredModelOut]:
    return registry.list_models(db)


@router.get("/{model_id}", response_model=RegisteredModelOut)
def get_model(model_id: int, db: Session = Depends(get_db)) -> RegisteredModelOut:
    try:
        return registry.get_model(db, model_id)
    except registry.RegistryError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/{model_id}/versions/{version_id}/promote", response_model=StageTransitionOut)
def promote_version(
    model_id: int,
    version_id: int,
    payload: PromoteRequest,
    db: Session = Depends(get_db),
) -> StageTransitionOut:
    try:
        return registry.promote_version(db, model_id, version_id, payload.target_stage)
    except registry.RegistryError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/{model_id}/rollback", response_model=StageTransitionOut)
def rollback_model(model_id: int, db: Session = Depends(get_db)) -> StageTransitionOut:
    try:
        return registry.rollback_production(db, model_id)
    except registry.RegistryError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
