from __future__ import annotations

from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class BusinessProfile(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "business_profiles"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    industry: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(String(1024), nullable=False)
    competitors: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="created")

    pipeline_runs = relationship("PipelineRun", back_populates="profile", cascade="all, delete-orphan")
    queries = relationship("DiscoveredQuery", back_populates="profile", cascade="all, delete-orphan")
    recommendations = relationship(
        "ContentRecommendation", back_populates="profile", cascade="all, delete-orphan"
    )
