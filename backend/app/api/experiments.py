"""Experiment tracking endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schemas import CompareRunsOut, CompareRunsRequest, ExperimentOut, ExperimentRunOut
from app.services import experiments

router = APIRouter(prefix="/api/experiments", tags=["experiments"])


@router.get("", response_model=list[ExperimentOut])
def list_experiments(db: Session = Depends(get_db)) -> list[ExperimentOut]:
    return experiments.list_experiments(db)


@router.get("/{experiment_id}", response_model=ExperimentOut)
def get_experiment(experiment_id: int, db: Session = Depends(get_db)) -> ExperimentOut:
    try:
        return experiments.get_experiment(db, experiment_id)
    except experiments.ExperimentError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/runs/{run_id}", response_model=ExperimentRunOut)
def get_run(run_id: int, db: Session = Depends(get_db)) -> ExperimentRunOut:
    try:
        return experiments.get_run(db, run_id)
    except experiments.ExperimentError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/compare", response_model=CompareRunsOut)
def compare_runs(payload: CompareRunsRequest, db: Session = Depends(get_db)) -> CompareRunsOut:
    try:
        return experiments.compare_runs(db, payload.run_ids)
    except experiments.ExperimentError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
