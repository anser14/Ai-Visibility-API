from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.models.base import UUIDPrimaryKeyMixin


class PipelineRun(db.Model, UUIDPrimaryKeyMixin):
    __tablename__ = "pipeline_runs"

    profile_uuid: Mapped[str] = mapped_column(ForeignKey("business_profiles.uuid"), nullable=False, index=True)

    status: Mapped[str] = mapped_column(String(50), nullable=False, default="running")
    queries_discovered: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    queries_scored: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tokens_used: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(2048), nullable=True)

    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    profile = relationship("BusinessProfile", back_populates="pipeline_runs")
    queries = relationship("DiscoveredQuery", back_populates="run", cascade="all, delete-orphan")
