from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ApiModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PaginationMeta(ApiModel):
    page: int
    per_page: int
    total: int
    pages: int


class ProfileStats(ApiModel):
    total_queries_discovered: int
    avg_opportunity_score: float | None


class Timestamped(ApiModel):
    created_at: datetime
