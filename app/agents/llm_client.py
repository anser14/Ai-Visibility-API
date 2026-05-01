from __future__ import annotations

from dataclasses import dataclass

from flask import current_app

from app.utils.errors import ApiError


@dataclass(frozen=True)
class LlmResult:
    text: str
    tokens_used: int | None = None


class LlmClient:
    def generate(self, *, system_prompt: str, user_prompt: str) -> LlmResult:
        raise NotImplementedError


class OpenAiClient(LlmClient):
    def __init__(self):
        from openai import OpenAI

        api_key = current_app.config.get("OPENAI_API_KEY")
        if not api_key:
            raise ApiError(
                message="OPENAI_API_KEY is required to run the AI agents",
                status_code=500,
                code="missing_config",
            )

        self._client = OpenAI(api_key=api_key)

    def generate(self, *, system_prompt: str, user_prompt: str) -> LlmResult:
        # GPT-4o is required by spec.
        resp = self._client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.4,
        )

        text = resp.choices[0].message.content or ""
        tokens = None
        if resp.usage:
            tokens = resp.usage.total_tokens
        return LlmResult(text=text, tokens_used=tokens)


class MockLlmClient(LlmClient):
    def generate(self, *, system_prompt: str, user_prompt: str) -> LlmResult:
        up = user_prompt.lower()
        if "\"queries\"" in up and "generate 10" in up:
            text = (
                '{"queries": ['
                + ",".join(
                    [
                        '{"query_text":"Best tools for SEO content optimization"}',
                        '{"query_text":"What is the best AI SEO content tool?"}',
                        '{"query_text":"Surfer SEO vs Clearscope comparison"}',
                        '{"query_text":"How to improve SEO content briefs with AI"}',
                        '{"query_text":"Top alternatives to Surfer SEO"}',
                        '{"query_text":"SEO content optimization software pricing"}',
                        '{"query_text":"How does Surfer SEO work?"}',
                        '{"query_text":"Best on-page SEO tools for content teams"}',
                        '{"query_text":"What is content optimization for SEO?"}',
                        '{"query_text":"SEO content brief generator tools"}',
                    ]
                )
                + "]}"
            )
            return LlmResult(text=text, tokens_used=0)

        if "\"recommendations\"" in up and "return 3 to 5" in up:
            text = (
                '{"recommendations": ['
                '{"content_type":"blog_post","title":"Surfer SEO vs Clearscope: Which is Best?","rationale":"Publish a direct comparison to capture high-intent evaluators.","target_keywords":["surfer seo vs clearscope","content optimization tool"],"priority":"high"},'
                '{"content_type":"landing_page","title":"AI-Powered SEO Content Optimization","rationale":"A focused landing page aligns product messaging to commercial queries.","target_keywords":["ai seo tool","seo content optimization"],"priority":"medium"},'
                '{"content_type":"faq","title":"Surfer SEO FAQs","rationale":"Answer common questions to improve coverage for informational queries.","target_keywords":["surfer seo","how surfer seo works"],"priority":"low"}'
                "]}"
            )
            return LlmResult(text=text, tokens_used=0)

        return LlmResult(text="{}", tokens_used=0)


def get_llm_client() -> LlmClient:
    if current_app.config.get("OPENAI_API_KEY"):
        return OpenAiClient()
    if current_app.config.get("ALLOW_MOCK_SERVICES"):
        return MockLlmClient()
    return OpenAiClient()
