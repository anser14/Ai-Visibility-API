from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func

from app.agents.discovery import QueryDiscoveryAgent
from app.agents.recommendation import ContentRecommendationAgent
from app.agents.scoring import VisibilityScoringAgent
from app.extensions import db
from app.models.pipeline_run import PipelineRun
from app.models.query import DiscoveredQuery
from app.models.recommendation import ContentRecommendation
from app.models.profile import BusinessProfile


def utcnow() -> datetime:
    return datetime.now(tz=timezone.utc)


class PipelineOrchestrator:
    def run(self, *, profile: BusinessProfile) -> dict:
        run = PipelineRun(
            profile_uuid=profile.uuid,
            status="running",
            started_at=utcnow(),
        )
        db.session.add(run)
        db.session.commit()

        tokens_used_total: int = 0

        try:
            discovery_agent = QueryDiscoveryAgent()
            discovery = discovery_agent.run(
                name=profile.name,
                domain=profile.domain,
                industry=profile.industry,
                description=profile.description,
                competitors=profile.competitors,
            )
            if discovery.get("tokens_used"):
                tokens_used_total += int(discovery["tokens_used"])

            queries = discovery["queries"]
            run.queries_discovered = len(queries)
            db.session.commit()

            scoring_agent = VisibilityScoringAgent()

            scored_results: list[dict] = []
            for q in queries:
                try:
                    scored = scoring_agent.run(query_text=q, target_domain=profile.domain)
                    scored_results.append(scored)

                    dq = DiscoveredQuery(
                        profile_uuid=profile.uuid,
                        run_uuid=run.uuid,
                        query_text=scored["query_text"],
                        estimated_search_volume=scored["estimated_search_volume"],
                        competitive_difficulty=scored["competitive_difficulty"],
                        opportunity_score=scored["opportunity_score"],
                        domain_visible=scored["domain_visible"],
                        visibility_position=scored["visibility_position"],
                        discovered_at=utcnow(),
                    )
                    db.session.add(dq)
                    db.session.commit()
                except Exception:
                    db.session.rollback()
                    continue

            run.queries_scored = len(scored_results)
            db.session.commit()

            not_visible = [r for r in scored_results if not r.get("domain_visible")]
            not_visible.sort(key=lambda x: x.get("opportunity_score", 0.0), reverse=True)

            recommendations_created: list[ContentRecommendation] = []
            if not_visible:
                top_target = not_visible[0]

                rec_agent = ContentRecommendationAgent()
                recs = rec_agent.run(domain=profile.domain, query_text=top_target["query_text"])
                if recs.get("tokens_used"):
                    tokens_used_total += int(recs["tokens_used"])

                query_row = (
                    db.session.query(DiscoveredQuery)
                    .filter(
                        DiscoveredQuery.profile_uuid == profile.uuid,
                        DiscoveredQuery.run_uuid == run.uuid,
                        func.lower(DiscoveredQuery.query_text) == top_target["query_text"].lower(),
                    )
                    .first()
                )

                if query_row:
                    for rec in recs["recommendations"]:
                        row = ContentRecommendation(
                            profile_uuid=profile.uuid,
                            query_uuid=query_row.uuid,
                            content_type=rec["content_type"],
                            title=rec["title"],
                            rationale=rec["rationale"],
                            target_keywords=rec["target_keywords"],
                            priority=rec["priority"],
                        )
                        db.session.add(row)
                        recommendations_created.append(row)

                    db.session.commit()

            run.tokens_used = tokens_used_total or None
            run.status = "completed"
            run.completed_at = utcnow()
            db.session.commit()

            scored_sorted = sorted(scored_results, key=lambda x: x.get("opportunity_score", 0.0), reverse=True)
            top_3 = scored_sorted[:3]

            return {
                "pipeline_run_uuid": run.uuid,
                "status": run.status,
                "queries_discovered": run.queries_discovered,
                "queries_scored": run.queries_scored,
                "top_opportunity_queries": top_3,
                "content_recommendations": [
                    {
                        "recommendation_uuid": r.uuid,
                        "target_query_uuid": r.query_uuid,
                        "content_type": r.content_type,
                        "title": r.title,
                        "rationale": r.rationale,
                        "target_keywords": r.target_keywords,
                        "priority": r.priority,
                        "created_at": r.created_at.isoformat(),
                    }
                    for r in recommendations_created
                ],
                "tokens_used": run.tokens_used,
                "error_message": None,
            }
        except Exception as exc:
            db.session.rollback()
            run.status = "failed"
            run.error_message = str(exc)
            run.completed_at = utcnow()
            run.tokens_used = tokens_used_total or None
            db.session.commit()
            return {
                "pipeline_run_uuid": run.uuid,
                "status": run.status,
                "queries_discovered": run.queries_discovered,
                "queries_scored": run.queries_scored,
                "top_opportunity_queries": [],
                "content_recommendations": [],
                "tokens_used": run.tokens_used,
                "error_message": run.error_message,
            }
