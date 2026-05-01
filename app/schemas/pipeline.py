from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.schemas.common import ApiModel


class TopOpportunityQuery(ApiModel):
    query_text: str
    estimated_search_volume: int
    competitive_difficulty: int
    opportunity_score: float
    domain_visible: bool
    visibility_position: int | None


class PipelineRecommendation(ApiModel):
    recommendation_uuid: str
    target_query_uuid: str
    content_type: str
    title: str
    rationale: str
    target_keywords: list[str] = Field(default_factory=list)
    priority: str
    created_at: datetime


class PipelineRunResponse(ApiModel):
    pipeline_run_uuid: str
    status: str
    queries_discovered: int
    queries_scored: int
    top_opportunity_queries: list[TopOpportunityQuery] = Field(default_factory=list)
    content_recommendations: list[PipelineRecommendation] = Field(default_factory=list)
    tokens_used: int | None
    error_message: str | None = None
