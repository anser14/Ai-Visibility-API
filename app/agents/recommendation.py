from __future__ import annotations

from pydantic import ValidationError

from app.utils.errors import ApiError
from app.utils.json_parsing import parse_json_lenient
from app.schemas.llm_outputs import LlmRecommendationOutput
from app.agents.llm_client import get_llm_client


class ContentRecommendationAgent:
    SYSTEM_PROMPT = (
        "You are the Content Recommendation Agent. You generate specific, actionable content recommendations "
        "to help a target domain appear in AI answers for a given query. Return ONLY valid JSON matching the schema. "
        "No markdown."
    )

    USER_PROMPT_TEMPLATE = (
        "Target domain: {domain}\n"
        "Query the domain is not visible for: {query_text}\n\n"
        "Return 3 to 5 recommendations.\n"
        "Each recommendation must include: content_type (blog_post|landing_page|faq), title, rationale, "
        "target_keywords (list), priority (high|medium|low).\n\n"
        "JSON schema to return:\n"
        "{{\n  \"recommendations\": [\n    {{\n      \"content_type\": \"blog_post\",\n      \"title\": \"...\",\n      \"rationale\": \"...\",\n      \"target_keywords\": [\"...\"],\n      \"priority\": \"high\"\n    }}\n  ]\n}}"
    )

    def run(self, *, domain: str, query_text: str):
        llm = get_llm_client()
        user_prompt = self.USER_PROMPT_TEMPLATE.format(domain=domain, query_text=query_text)
        result = llm.generate(system_prompt=self.SYSTEM_PROMPT, user_prompt=user_prompt)

        data = parse_json_lenient(result.text)
        try:
            parsed = LlmRecommendationOutput.model_validate(data)
        except ValidationError as exc:
            raise ApiError(
                message="LLM recommendation output failed validation",
                status_code=502,
                code="llm_invalid_output",
                details={"errors": exc.errors(), "raw": result.text[:1000]},
            )

        return {"recommendations": [r.model_dump() for r in parsed.recommendations], "tokens_used": result.tokens_used}
