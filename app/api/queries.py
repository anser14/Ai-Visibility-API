from __future__ import annotations

from flask import Blueprint, jsonify, request

from app.agents.scoring import VisibilityScoringAgent
from app.extensions import db
from app.models.profile import BusinessProfile
from app.models.query import DiscoveredQuery
from app.models.recommendation import ContentRecommendation
from app.utils.errors import ApiError
from app.schemas.queries import QueryItem, QueryListResponse, QueryRecheckResponse
from app.schemas.recommendations import RecommendationItem, RecommendationListResponse


bp = Blueprint("queries", __name__)


@bp.get("/profiles/<profile_uuid>/queries")
def list_queries(profile_uuid: str):
    profile = BusinessProfile.query.filter_by(uuid=profile_uuid).first()
    if not profile:
        raise ApiError(message="Profile not found", status_code=404, code="not_found")

    min_score = request.args.get("min_score")
    status = request.args.get("status")
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 20))

    q = DiscoveredQuery.query.filter(DiscoveredQuery.profile_uuid == profile.uuid)

    if min_score is not None:
        try:
            min_score_f = float(min_score)
        except ValueError:
            raise ApiError(message="min_score must be a float", status_code=400, code="validation_error")
        q = q.filter(DiscoveredQuery.opportunity_score >= min_score_f)

    if status is not None:
        if status == "visible":
            q = q.filter(DiscoveredQuery.domain_visible.is_(True))
        elif status == "not_visible":
            q = q.filter(DiscoveredQuery.domain_visible.is_(False))
        elif status == "unknown":
            q = q.filter(DiscoveredQuery.domain_visible.is_(None))
        else:
            raise ApiError(
                message="status must be one of visible|not_visible|unknown",
                status_code=400,
                code="validation_error",
            )

    q = q.order_by(DiscoveredQuery.opportunity_score.desc().nullslast())

    pagination = q.paginate(page=page, per_page=per_page, error_out=False)

    resp = QueryListResponse(
        items=[
            QueryItem(
                query_uuid=row.uuid,
                query_text=row.query_text,
                estimated_search_volume=row.estimated_search_volume,
                competitive_difficulty=row.competitive_difficulty,
                opportunity_score=row.opportunity_score,
                domain_visible=row.domain_visible,
                visibility_position=row.visibility_position,
                discovered_at=row.discovered_at,
            )
            for row in pagination.items
        ],
        page=pagination.page,
        per_page=pagination.per_page,
        total=pagination.total,
        pages=pagination.pages,
    )

    return jsonify(resp.model_dump(mode="json"))


@bp.get("/profiles/<profile_uuid>/recommendations")
def list_recommendations(profile_uuid: str):
    profile = BusinessProfile.query.filter_by(uuid=profile_uuid).first()
    if not profile:
        raise ApiError(message="Profile not found", status_code=404, code="not_found")

    rows = (
        ContentRecommendation.query.filter(ContentRecommendation.profile_uuid == profile.uuid)
        .order_by(ContentRecommendation.created_at.desc())
        .all()
    )

    resp = RecommendationListResponse(
        items=[
            RecommendationItem(
                recommendation_uuid=r.uuid,
                target_query_uuid=r.query_uuid,
                content_type=r.content_type,
                title=r.title,
                rationale=r.rationale,
                target_keywords=r.target_keywords,
                priority=r.priority,
                created_at=r.created_at,
            )
            for r in rows
        ]
    )
    return jsonify(resp.model_dump(mode="json"))


@bp.post("/queries/<query_uuid>/recheck")
def recheck_query(query_uuid: str):
    row = DiscoveredQuery.query.filter_by(uuid=query_uuid).first()
    if not row:
        raise ApiError(message="Query not found", status_code=404, code="not_found")

    profile = BusinessProfile.query.filter_by(uuid=row.profile_uuid).first()
    if not profile:
        raise ApiError(message="Profile not found", status_code=404, code="not_found")

    agent = VisibilityScoringAgent()
    scored = agent.run(query_text=row.query_text, target_domain=profile.domain)

    row.estimated_search_volume = scored["estimated_search_volume"]
    row.competitive_difficulty = scored["competitive_difficulty"]
    row.opportunity_score = scored["opportunity_score"]
    row.domain_visible = scored["domain_visible"]
    row.visibility_position = scored["visibility_position"]

    db.session.commit()

    resp = QueryRecheckResponse(
        query_uuid=row.uuid,
        query_text=row.query_text,
        estimated_search_volume=row.estimated_search_volume,
        competitive_difficulty=row.competitive_difficulty,
        opportunity_score=row.opportunity_score,
        domain_visible=row.domain_visible,
        visibility_position=row.visibility_position,
    )
    return jsonify(resp.model_dump(mode="json"))
