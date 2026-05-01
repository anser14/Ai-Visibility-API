from __future__ import annotations

from pydantic import BaseModel, Field, ValidationError

from app.services.dataforseo import DataForSeoClient
from app.utils.errors import ApiError
from app.utils.scoring import opportunity_score


class ScoredQuery(BaseModel):
    query_text: str
    estimated_search_volume: int = Field(ge=0)
    competitive_difficulty: int = Field(ge=0, le=100)
    domain_visible: bool
    visibility_position: int | None
    opportunity_score: float = Field(ge=0.0, le=1.0)


class VisibilityScoringAgent:
    """Scores a query using real keyword metrics and a real SERP visibility proxy."""

    def __init__(self):
        self._dfs = DataForSeoClient()

    def run(self, *, query_text: str, target_domain: str) -> dict:
        metrics = self._dfs.keyword_metrics(keyword=query_text)
        visibility = self._dfs.serp_visibility(keyword=query_text, target_domain=target_domain)

        score = opportunity_score(
            search_volume=metrics["estimated_search_volume"],
            difficulty=metrics["competitive_difficulty"],
            domain_visible=visibility["domain_visible"],
            query_text=query_text,
        )

        payload = {
            "query_text": query_text,
            "estimated_search_volume": metrics["estimated_search_volume"],
            "competitive_difficulty": metrics["competitive_difficulty"],
            "domain_visible": visibility["domain_visible"],
            "visibility_position": visibility["visibility_position"],
            "opportunity_score": score,
        }

        try:
            validated = ScoredQuery.model_validate(payload)
        except ValidationError as exc:
            raise ApiError(
                message="Scoring agent produced invalid output",
                status_code=500,
                code="scoring_invalid_output",
                details={"errors": exc.errors()},
            )

        return validated.model_dump()
