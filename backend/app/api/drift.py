"""Drift monitoring endpoints."""

import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app import database
from app.models.schemas import DriftBatchOut, DriftHistoryPoint, DriftSimulateRequest
from app.services import drift
from app.services.drift_engine import (
    FEATURE_KINDS,
    evaluate_feature,
    generate_baseline_sample,
    generate_current_sample,
)

router = APIRouter(prefix="/api/drift", tags=["drift"])


@router.get("/latest", response_model=DriftBatchOut | None)
def get_latest_drift(
    model_name: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> DriftBatchOut | None:
    return drift.latest_batch(db, model_name=model_name)


@router.get("/history", response_model=list[DriftHistoryPoint])
def get_drift_history(
    limit: int = Query(default=24, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[DriftHistoryPoint]:
    return drift.list_history(db, limit=limit)


@router.post("/simulate", response_model=DriftBatchOut)
def simulate_drift(
    payload: DriftSimulateRequest,
    db: Session = Depends(get_db),
) -> DriftBatchOut:
    try:
        return drift.simulate_production_drift(
            db,
            intensity=payload.intensity,
            sample_size=payload.sample_size,
        )
    except drift.DriftError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/simulate/stream")
async def simulate_drift_stream(
    intensity: str = Query(default="moderate"),
    sample_size: int = Query(default=2500, ge=500, le=20000),
) -> StreamingResponse:
    """Stream per-feature PSI and KS results while a live batch is scored."""
    if intensity not in {"mild", "moderate", "severe"}:
        raise HTTPException(status_code=400, detail="Intensity must be mild, moderate, or severe.")

    async def event_stream():
        db = database.SessionLocal()
        try:
            try:
                production = drift.resolve_production_version(db)
            except drift.DriftError as exc:
                yield f"event: error\ndata: {json.dumps({'detail': exc.message})}\n\n"
                return

            baseline = generate_baseline_sample(sample_size=4000, seed=42)
            current = generate_current_sample(sample_size=sample_size, intensity=intensity)
            model_name = production.model.name if production.model is not None else "fraud-detector"
            yield (
                "event: start\ndata: "
                + json.dumps(
                    {
                        "model_name": model_name,
                        "model_version": production.version,
                        "intensity": intensity,
                        "sample_size": sample_size,
                    }
                )
                + "\n\n"
            )

            for feature_name, baseline_values in baseline.items():
                result = evaluate_feature(
                    feature_name=feature_name,
                    baseline=baseline_values,
                    current=current[feature_name],
                    feature_kind=FEATURE_KINDS.get(feature_name, "feature"),
                )
                payload = {
                    "feature_name": result.feature_name,
                    "feature_kind": result.feature_kind,
                    "psi": result.psi,
                    "ks_statistic": result.ks_statistic,
                    "ks_pvalue": result.ks_pvalue,
                    "status": result.status,
                    "baseline_mean": result.baseline_mean,
                    "current_mean": result.current_mean,
                    "baseline_std": result.baseline_std,
                    "current_std": result.current_std,
                }
                yield f"event: feature\ndata: {json.dumps(payload)}\n\n"
                await asyncio.sleep(0.18)

            batch = drift.simulate_production_drift(
                db,
                intensity=intensity,
                sample_size=sample_size,
                baseline=baseline,
                current=current,
            )
            yield f"event: complete\ndata: {batch.model_dump_json()}\n\n"
        except Exception as exc:  # noqa: BLE001
            yield f"event: error\ndata: {json.dumps({'detail': str(exc)})}\n\n"
        finally:
            db.close()

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
