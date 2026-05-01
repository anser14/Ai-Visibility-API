from __future__ import annotations

import json
import re
from typing import Any

from app.utils.errors import ApiError


_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)


def parse_json_lenient(text: str) -> dict[str, Any]:
    """
        Parse JSON from an LLM response.
    """

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        match = _JSON_RE.search(text)
        if not match:
            raise ApiError(
                message="LLM returned non-JSON output",
                status_code=502,
                code="llm_invalid_json",
                details={"raw": text[:1000]},
            )
        try:
            parsed = json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise ApiError(
                message="LLM returned malformed JSON",
                status_code=502,
                code="llm_invalid_json",
                details={"error": str(exc), "raw": text[:1000]},
            )

    if not isinstance(parsed, dict):
        raise ApiError(
            message="LLM returned JSON but not an object",
            status_code=502,
            code="llm_invalid_json",
            details={"raw": text[:1000]},
        )

    return parsed
