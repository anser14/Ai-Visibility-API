from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.schemas.common import ApiModel


class RecommendationItem(ApiModel):
    recommendation_uuid: str
    target_query_uuid: str
    content_type: str
    title: str
    rationale: str
    target_keywords: list[str] = Field(default_factory=list)
    priority: str
    created_at: datetime


class RecommendationListResponse(ApiModel):
    items: list[RecommendationItem] = Field(default_factory=list)
