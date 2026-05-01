from __future__ import annotations

from pydantic import ValidationError

from app.utils.errors import ApiError
from app.utils.json_parsing import parse_json_lenient
from app.schemas.llm_outputs import LlmDiscoveryOutput
from app.agents.llm_client import get_llm_client


class QueryDiscoveryAgent:
    SYSTEM_PROMPT = (
        "You are the Query Discovery Agent. You generate commercially relevant, natural-language "
        "questions users would ask AI assistants when evaluating products/services in a competitive space. "
        "Return ONLY valid JSON matching the schema. No markdown. No extra keys."
    )

    USER_PROMPT_TEMPLATE = (
        "Generate 10 to 20 realistic queries for this business profile.\n"
        "Business name: {name}\n"
        "Domain: {domain}\n"
        "Industry: {industry}\n"
        "Description: {description}\n"
        "Competitors: {competitors}\n\n"
        "JSON schema to return:\n"
        "{{\n  \"queries\": [{{\"query_text\": \"...\"}}] \n}}"
    )

    def run(self, *, name: str, domain: str, industry: str, description: str, competitors: list[str]):
        llm = get_llm_client()
        user_prompt = self.USER_PROMPT_TEMPLATE.format(
            name=name,
            domain=domain,
            industry=industry,
            description=description,
            competitors=competitors,
        )
        result = llm.generate(system_prompt=self.SYSTEM_PROMPT, user_prompt=user_prompt)

        data = parse_json_lenient(result.text)
        try:
            parsed = LlmDiscoveryOutput.model_validate(data)
        except ValidationError as exc:
            raise ApiError(
                message="LLM discovery output failed validation",
                status_code=502,
                code="llm_invalid_output",
                details={"errors": exc.errors(), "raw": result.text[:1000]},
            )

        queries = [q.query_text.strip() for q in parsed.queries]
        # De-dupe while preserving order
        seen: set[str] = set()
        uniq: list[str] = []
        for q in queries:
            key = q.lower()
            if key not in seen:
                seen.add(key)
                uniq.append(q)

        return {"queries": uniq, "tokens_used": result.tokens_used}
