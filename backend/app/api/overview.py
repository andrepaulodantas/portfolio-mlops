"""Dashboard overview endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schemas import OverviewOut
from app.services.overview import build_overview

router = APIRouter(prefix="/api/overview", tags=["overview"])


@router.get("", response_model=OverviewOut)
def get_overview(db: Session = Depends(get_db)) -> OverviewOut:
    return build_overview(db)
