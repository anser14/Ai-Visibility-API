from __future__ import annotations

from pydantic import BaseModel, Field


class LlmDiscoveredQueryItem(BaseModel):
    query_text: str = Field(min_length=5, max_length=300)


class LlmDiscoveryOutput(BaseModel):
    queries: list[LlmDiscoveredQueryItem] = Field(min_length=10, max_length=20)


class LlmRecommendationItem(BaseModel):
    content_type: str = Field(min_length=3, max_length=50)
    title: str = Field(min_length=5, max_length=255)
    rationale: str = Field(min_length=10, max_length=2000)
    target_keywords: list[str] = Field(min_length=2, max_length=12)
    priority: str = Field(pattern=r"^(high|medium|low)$")


class LlmRecommendationOutput(BaseModel):
    recommendations: list[LlmRecommendationItem] = Field(min_length=3, max_length=5)
