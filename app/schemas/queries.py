from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.schemas.common import ApiModel


class QueryItem(ApiModel):
    query_uuid: str
    query_text: str
    estimated_search_volume: int | None
    competitive_difficulty: int | None
    opportunity_score: float | None
    domain_visible: bool | None
    visibility_position: int | None
    discovered_at: datetime


class QueryListResponse(ApiModel):
    items: list[QueryItem] = Field(default_factory=list)
    page: int
    per_page: int
    total: int
    pages: int


class QueryRecheckResponse(ApiModel):
    query_uuid: str
    query_text: str
    estimated_search_volume: int | None
    competitive_difficulty: int | None
    opportunity_score: float | None
    domain_visible: bool | None
    visibility_position: int | None
