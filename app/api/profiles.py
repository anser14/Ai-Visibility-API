from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from pydantic import BaseModel, Field, ValidationError

from app.extensions import db
from app.models.profile import BusinessProfile
from app.models.query import DiscoveredQuery
from app.services.pipeline import PipelineOrchestrator
from app.utils.errors import ApiError
from app.schemas.profiles import ProfileCreateResponse, ProfileGetResponse
from app.schemas.common import ProfileStats
from app.schemas.pipeline import PipelineRunResponse
from app.extensions_limiter import limiter


bp = Blueprint("profiles", __name__)


def utcnow() -> datetime:
    return datetime.now(tz=timezone.utc)


class CreateProfileRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    domain: str = Field(min_length=3, max_length=255)
    industry: str = Field(min_length=1, max_length=255)
    description: str = Field(min_length=1, max_length=1024)
    competitors: list[str] = Field(default_factory=list)


@bp.post("/profiles")
def create_profile():
    try:
        payload = CreateProfileRequest.model_validate(request.get_json(silent=True) or {})
    except ValidationError as exc:
        raise ApiError(
            message="Invalid request body",
            status_code=400,
            code="validation_error",
            details={"errors": exc.errors()},
        )

    profile = BusinessProfile(
        name=payload.name,
        domain=payload.domain,
        industry=payload.industry,
        description=payload.description,
        competitors=payload.competitors,
        status="created",
    )

    db.session.add(profile)
    try:
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        raise ApiError(
            message="Failed to create profile",
            status_code=400,
            code="profile_create_failed",
            details={"error": str(exc)},
        )

    resp = ProfileCreateResponse(
        profile_uuid=profile.uuid,
        name=profile.name,
        domain=profile.domain,
        status=profile.status,
        created_at=profile.created_at,
    )
    return jsonify(resp.model_dump(mode="json")), 201


@bp.get("/profiles/<profile_uuid>")
def get_profile(profile_uuid: str):
    profile = BusinessProfile.query.filter_by(uuid=profile_uuid).first()
    if not profile:
        raise ApiError(message="Profile not found", status_code=404, code="not_found")

    total_queries = DiscoveredQuery.query.filter_by(profile_uuid=profile.uuid).count()
    avg_score = (
        db.session.query(db.func.avg(DiscoveredQuery.opportunity_score))
        .filter(DiscoveredQuery.profile_uuid == profile.uuid)
        .scalar()
    )

    resp = ProfileGetResponse(
        profile_uuid=profile.uuid,
        name=profile.name,
        domain=profile.domain,
        industry=profile.industry,
        description=profile.description,
        competitors=profile.competitors,
        status=profile.status,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
        stats=ProfileStats(
            total_queries_discovered=total_queries,
            avg_opportunity_score=float(avg_score) if avg_score is not None else None,
        ),
    )
    return jsonify(resp.model_dump(mode="json"))


@bp.post("/profiles/<profile_uuid>/run")
@limiter.limit("5 per minute")
def run_pipeline(profile_uuid: str):
    profile = BusinessProfile.query.filter_by(uuid=profile_uuid).first()
    if not profile:
        raise ApiError(message="Profile not found", status_code=404, code="not_found")

    orchestrator = PipelineOrchestrator()
    result = orchestrator.run(profile=profile)
    resp = PipelineRunResponse.model_validate(result)
    return jsonify(resp.model_dump(mode="json"))
