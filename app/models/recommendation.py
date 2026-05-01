from __future__ import annotations

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class ContentRecommendation(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "content_recommendations"

    profile_uuid: Mapped[str] = mapped_column(ForeignKey("business_profiles.uuid"), nullable=False, index=True)
    query_uuid: Mapped[str] = mapped_column(ForeignKey("discovered_queries.uuid"), nullable=False, index=True)

    content_type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    rationale: Mapped[str] = mapped_column(String(2048), nullable=False)
    target_keywords: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    priority: Mapped[str] = mapped_column(String(20), nullable=False)

    profile = relationship("BusinessProfile", back_populates="recommendations")
    discovered_query = relationship("DiscoveredQuery", back_populates="recommendations")
