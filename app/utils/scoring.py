from __future__ import annotations

import math


def commercial_intent_multiplier(query_text: str) -> float:
    q = query_text.lower()
    commercial_terms = [
        "best",
        "top",
        "vs",
        "versus",
        "compare",
        "comparison",
        "pricing",
        "price",
        "alternative",
        "alternatives",
        "review",
        "tool",
        "software",
    ]
    return 1.0 if any(t in q for t in commercial_terms) else 0.85


def opportunity_score(
    *,
    search_volume: int,
    difficulty: int,
    domain_visible: bool,
    query_text: str,
    volume_cap: int = 10000,
) -> float:
    """Return an opportunity score in [0, 1].

    Formula balances:
    - volume (log-normalized)
    - ease (1 - difficulty)
    - visibility gap
    - commercial intent heuristic
    """

    vol = max(0, int(search_volume or 0))
    diff = max(0, min(100, int(difficulty or 0)))

    vol_norm = math.log1p(min(vol, volume_cap)) / math.log1p(volume_cap)
    ease = 1.0 - (diff / 100.0)
    gap = 1.0 if not domain_visible else 0.25
    intent = commercial_intent_multiplier(query_text)

    score = (0.45 * vol_norm) + (0.25 * ease) + (0.20 * gap) + (0.10 * (intent - 0.85) / 0.15)
    score = max(0.0, min(1.0, score))
    return float(score)
