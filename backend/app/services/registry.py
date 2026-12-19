"""Model registry queries and stage transitions."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session, selectinload

from app.models.orm import ModelVersion, RegisteredModel
from app.models.schemas import RegisteredModelOut, StageTransitionOut

VALID_STAGES = {"Staging", "Production", "Archived"}


class RegistryError(Exception):
    """Raised when a registry operation cannot be completed."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _serialize_model(model: RegisteredModel) -> RegisteredModelOut:
    versions = sorted(model.versions, key=lambda item: item.version, reverse=True)
    production = next((item.version for item in versions if item.stage == "Production"), None)
    staging = next((item.version for item in versions if item.stage == "Staging"), None)
    payload = RegisteredModelOut.model_validate(model)
    payload.versions = [version for version in payload.versions]
    payload.production_version = production
    payload.staging_version = staging
    return payload


def list_models(db: Session) -> list[RegisteredModelOut]:
    models = (
        db.query(RegisteredModel)
        .options(selectinload(RegisteredModel.versions))
        .order_by(RegisteredModel.name.asc())
        .all()
    )
    return [_serialize_model(model) for model in models]


def get_model(db: Session, model_id: int) -> RegisteredModelOut:
    model = (
        db.query(RegisteredModel)
        .options(selectinload(RegisteredModel.versions))
        .filter(RegisteredModel.id == model_id)
        .one_or_none()
    )
    if model is None:
        raise RegistryError("Registered model was not found.", status_code=404)
    return _serialize_model(model)


def get_version(db: Session, version_id: int) -> ModelVersion:
    version = db.query(ModelVersion).filter(ModelVersion.id == version_id).one_or_none()
    if version is None:
        raise RegistryError("Model version was not found.", status_code=404)
    return version


def get_production_version(db: Session, model_id: int | None = None) -> ModelVersion | None:
    query = db.query(ModelVersion).filter(ModelVersion.stage == "Production")
    if model_id is not None:
        query = query.filter(ModelVersion.model_id == model_id)
    return query.order_by(ModelVersion.promoted_at.desc()).first()


def promote_version(db: Session, model_id: int, version_id: int, target_stage: str) -> StageTransitionOut:
    """Move a version to Staging, Production, or Archived.

    Promoting to Production archives the currently serving Production version
    of the same model so that exactly one Production artifact remains.
    """
    if target_stage not in VALID_STAGES:
        raise RegistryError(f"Unsupported stage '{target_stage}'.")

    version = get_version(db, version_id)
    if version.model_id != model_id:
        raise RegistryError("Model version does not belong to the requested model.", status_code=404)

    model = db.query(RegisteredModel).filter(RegisteredModel.id == model_id).one()
    previous_stage = version.stage
    archived_ids: list[int] = []

    if previous_stage == target_stage:
        return StageTransitionOut(
            model_id=model.id,
            model_name=model.name,
            version_id=version.id,
            version=version.version,
            previous_stage=previous_stage,
            current_stage=version.stage,
            archived_version_ids=[],
            message=f"Version {version.version} is already in {target_stage}.",
        )

    if target_stage == "Production":
        incumbents = (
            db.query(ModelVersion)
            .filter(
                ModelVersion.model_id == model_id,
                ModelVersion.stage == "Production",
                ModelVersion.id != version.id,
            )
            .all()
        )
        for incumbent in incumbents:
            incumbent.stage = "Archived"
            incumbent.promoted_at = _utcnow()
            archived_ids.append(incumbent.id)

    version.stage = target_stage
    version.promoted_at = _utcnow()
    db.commit()
    db.refresh(version)

    if target_stage == "Production":
        message = f"Promoted {model.name} v{version.version} to Production."
    elif target_stage == "Staging":
        message = f"Moved {model.name} v{version.version} to Staging."
    else:
        message = f"Archived {model.name} v{version.version}."

    return StageTransitionOut(
        model_id=model.id,
        model_name=model.name,
        version_id=version.id,
        version=version.version,
        previous_stage=previous_stage,
        current_stage=version.stage,
        archived_version_ids=archived_ids,
        message=message,
    )


def rollback_production(db: Session, model_id: int) -> StageTransitionOut:
    """Restore the most recently archived Production candidate and archive the current one."""
    model = db.query(RegisteredModel).filter(RegisteredModel.id == model_id).one_or_none()
    if model is None:
        raise RegistryError("Registered model was not found.", status_code=404)

    current = (
        db.query(ModelVersion)
        .filter(ModelVersion.model_id == model_id, ModelVersion.stage == "Production")
        .one_or_none()
    )
    if current is None:
        raise RegistryError("This model has no Production version to roll back.")

    candidate = (
        db.query(ModelVersion)
        .filter(
            ModelVersion.model_id == model_id,
            ModelVersion.stage == "Archived",
            ModelVersion.id != current.id,
        )
        .order_by(ModelVersion.version.desc())
        .first()
    )
    if candidate is None:
        raise RegistryError("No archived version is available for rollback.")

    previous_stage = candidate.stage
    current.stage = "Archived"
    current.promoted_at = _utcnow()
    candidate.stage = "Production"
    candidate.promoted_at = _utcnow()
    db.commit()
    db.refresh(candidate)

    return StageTransitionOut(
        model_id=model.id,
        model_name=model.name,
        version_id=candidate.id,
        version=candidate.version,
        previous_stage=previous_stage,
        current_stage=candidate.stage,
        archived_version_ids=[current.id],
        message=f"Rolled back {model.name} from v{current.version} to v{candidate.version}.",
    )
