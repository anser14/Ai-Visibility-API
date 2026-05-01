from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.schemas.common import ApiModel, ProfileStats


class ProfileCreateResponse(ApiModel):
    profile_uuid: str
    name: str
    domain: str
    status: str
    created_at: datetime


class ProfileGetResponse(ApiModel):
    profile_uuid: str
    name: str
    domain: str
    industry: str
    description: str
    competitors: list[str] = Field(default_factory=list)
    status: str
    created_at: datetime
    updated_at: datetime
    stats: ProfileStats
