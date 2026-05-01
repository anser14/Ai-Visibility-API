from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.models.base import UUIDPrimaryKeyMixin


class DiscoveredQuery(db.Model, UUIDPrimaryKeyMixin):
    __tablename__ = "discovered_queries"

    profile_uuid: Mapped[str] = mapped_column(ForeignKey("business_profiles.uuid"), nullable=False, index=True)
    run_uuid: Mapped[str] = mapped_column(ForeignKey("pipeline_runs.uuid"), nullable=False, index=True)

    query_text: Mapped[str] = mapped_column(String(1024), nullable=False)

    estimated_search_volume: Mapped[int | None] = mapped_column(Integer, nullable=True)
    competitive_difficulty: Mapped[int | None] = mapped_column(Integer, nullable=True)
    opportunity_score: Mapped[float | None] = mapped_column(nullable=True)

    domain_visible: Mapped[bool | None] = mapped_column(nullable=True)
    visibility_position: Mapped[int | None] = mapped_column(Integer, nullable=True)

    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    profile = relationship("BusinessProfile", back_populates="queries")
    run = relationship("PipelineRun", back_populates="queries")
    recommendations = relationship(
        "ContentRecommendation", back_populates="discovered_query", cascade="all, delete-orphan"
    )
