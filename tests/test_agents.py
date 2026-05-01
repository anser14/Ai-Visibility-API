from __future__ import annotations

from app.agents.discovery import QueryDiscoveryAgent
from app.agents.recommendation import ContentRecommendationAgent



class _FakeResult:
    def __init__(self, text: str, tokens_used: int | None = None):
        self.text = text
        self.tokens_used = tokens_used


class _FakeClient:
    def __init__(self, text: str):
        self._text = text

    def generate(self, *, system_prompt: str, user_prompt: str):
        return _FakeResult(self._text, tokens_used=123)


def test_discovery_agent_validates_json(monkeypatch):
    fake_json = '{"queries": [{"query_text": "Best seo tools for agencies"}] * 10}'
    # Build valid JSON with 10 entries
    fake_json = '{"queries": [' + ','.join(['{"query_text":"Query %s"}' % i for i in range(10)]) + ']}'

    monkeypatch.setattr(
        "app.agents.discovery.get_llm_client",
        lambda: _FakeClient(fake_json),
    )

    agent = QueryDiscoveryAgent()
    out = agent.run(
        name="Test",
        domain="example.com",
        industry="Test",
        description="Test",
        competitors=["a.com"],
    )

    assert len(out["queries"]) == 10
    assert out["tokens_used"] == 123


def test_recommendation_agent_validates_json(monkeypatch):
    fake_json = (
        '{"recommendations": ['
        '{"content_type":"blog_post","title":"Title One","rationale":"Rationale long enough","target_keywords":["k1","k2"],"priority":"high"},'
        '{"content_type":"faq","title":"Title Two","rationale":"Rationale long enough","target_keywords":["k1","k2"],"priority":"medium"},'
        '{"content_type":"landing_page","title":"Title Three","rationale":"Rationale long enough","target_keywords":["k1","k2"],"priority":"low"}'
        ']}'
    )

    monkeypatch.setattr(
        "app.agents.recommendation.get_llm_client",
        lambda: _FakeClient(fake_json),
    )

    agent = ContentRecommendationAgent()
    out = agent.run(domain="example.com", query_text="query")
    assert len(out["recommendations"]) == 3
    assert out["tokens_used"] == 123


def test_pipeline_partial_failure_isolated(monkeypatch):
    from app import create_app
    from app.extensions import db
    from app.models.profile import BusinessProfile
    from app.services.pipeline import PipelineOrchestrator

    class _TestingConfig:
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        SQLALCHEMY_TRACK_MODIFICATIONS = False
        OPENAI_API_KEY = None
        ANTHROPIC_API_KEY = None
        DATAFORSEO_LOGIN = None
        DATAFORSEO_PASSWORD = None
        ALLOW_MOCK_SERVICES = True
        SECRET_KEY = "test"

    app = create_app(_TestingConfig)

    with app.app_context():
        db.create_all()

        profile = BusinessProfile(
            name="Test",
            domain="example.com",
            industry="Test",
            description="Test",
            competitors=[],
            status="created",
        )
        db.session.add(profile)
        db.session.commit()

        class _Disc:
            def run(self, **kwargs):
                return {"queries": ["Query one", "Query two"], "tokens_used": 0}

        class _Score:
            def run(self, *, query_text: str, target_domain: str):
                if "one" in query_text:
                    raise Exception("boom")
                return {
                    "query_text": query_text,
                    "estimated_search_volume": 100,
                    "competitive_difficulty": 50,
                    "domain_visible": False,
                    "visibility_position": None,
                    "opportunity_score": 0.8,
                }

        class _Rec:
            def run(self, **kwargs):
                return {
                    "recommendations": [
                        {
                            "content_type": "blog_post",
                            "title": "Title One",
                            "rationale": "Rationale long enough",
                            "target_keywords": ["k1", "k2"],
                            "priority": "high",
                        }
                    ],
                    "tokens_used": 0,
                }

        monkeypatch.setattr("app.services.pipeline.QueryDiscoveryAgent", lambda: _Disc())
        monkeypatch.setattr("app.services.pipeline.VisibilityScoringAgent", lambda: _Score())
        monkeypatch.setattr("app.services.pipeline.ContentRecommendationAgent", lambda: _Rec())

        out = PipelineOrchestrator().run(profile=profile)
        assert out["status"] == "completed"
        assert out["queries_discovered"] == 2
        assert out["queries_scored"] == 1
