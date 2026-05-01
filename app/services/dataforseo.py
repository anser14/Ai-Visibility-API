from __future__ import annotations

import base64
from typing import Any

import requests
from flask import current_app

from app.utils.errors import ApiError


class DataForSeoClient:
    """
    Minimal DataForSEO REST client.
    Uses Basic Auth with DATAFORSEO_LOGIN / DATAFORSEO_PASSWORD.
    """

    def __init__(self):
        login = current_app.config.get("DATAFORSEO_LOGIN")
        password = current_app.config.get("DATAFORSEO_PASSWORD")
        if (not login or not password) and not current_app.config.get("ALLOW_MOCK_SERVICES"):
            raise ApiError(
                message="DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD are required for real search volume and SERP checks",
                status_code=500,
                code="missing_config",
            )

        self._mock = (not login or not password) and current_app.config.get("ALLOW_MOCK_SERVICES")
        if self._mock:
            self._headers = {}
            self._base_url = ""
            return

        token = base64.b64encode(f"{login}:{password}".encode("utf-8")).decode("utf-8")
        self._headers = {"Authorization": f"Basic {token}", "Content-Type": "application/json"}
        self._base_url = "https://api.dataforseo.com/v3"

    def _post(self, path: str, payload: list[dict[str, Any]]) -> dict[str, Any]:
        resp = requests.post(f"{self._base_url}{path}", headers=self._headers, json=payload, timeout=60)
        if resp.status_code >= 400:
            raise ApiError(
                message="DataForSEO API request failed",
                status_code=502,
                code="dataforseo_error",
                details={"status_code": resp.status_code, "body": resp.text[:1000]},
            )
        data = resp.json()
        return data

    def keyword_metrics(self, *, keyword: str, location_code: int = 2840, language_code: str = "en"):
        if getattr(self, "_mock", False):
            vol = 500
            diff = 55
            return {"estimated_search_volume": vol, "competitive_difficulty": diff}

        payload = [
            {
                "keywords": [keyword],
                "location_code": location_code,
                "language_code": language_code,
                "include_serp_info": False,
            }
        ]
        data = self._post("/keywords_data/google_ads/search_volume/live", payload)

        tasks = data.get("tasks") or []
        result0 = (tasks[0].get("result") or []) if tasks else []
        item0 = result0[0] if result0 else {}

        # DataForSEO returns monthly_searches or search_volume depending on dataset.
        volume = item0.get("search_volume")
        if volume is None:
            volume = item0.get("monthly_searches")

        competition_index = item0.get("competition_index")
        if competition_index is None:
            competition_index = item0.get("competition")

        try:
            volume_int = int(volume) if volume is not None else 0
        except (TypeError, ValueError):
            volume_int = 0

        try:
            diff_int = int(competition_index) if competition_index is not None else 50
        except (TypeError, ValueError):
            diff_int = 50

        diff_int = max(0, min(100, diff_int))
        return {"estimated_search_volume": volume_int, "competitive_difficulty": diff_int}

    def serp_visibility(self, *, keyword: str, target_domain: str, location_code: int = 2840, language_code: str = "en"):
        if getattr(self, "_mock", False):
            return {"domain_visible": False, "visibility_position": None}

        payload = [
            {
                "keyword": keyword,
                "location_code": location_code,
                "language_code": language_code,
                "device": "desktop",
                "os": "windows",
                "depth": 20,
            }
        ]
        data = self._post("/serp/google/organic/live/advanced", payload)

        tasks = data.get("tasks") or []
        result0 = (tasks[0].get("result") or []) if tasks else []
        items = result0[0].get("items") if result0 else []
        items = items or []

        target_domain = target_domain.lower().strip()

        best_pos: int | None = None
        for item in items:
            # typically 'domain' and 'rank_group' exist
            domain = (item.get("domain") or "").lower()
            if domain == target_domain or domain.endswith("." + target_domain):
                pos = item.get("rank_group") or item.get("rank_absolute")
                try:
                    pos_int = int(pos)
                except (TypeError, ValueError):
                    continue
                best_pos = pos_int if best_pos is None else min(best_pos, pos_int)

        return {
            "domain_visible": best_pos is not None,
            "visibility_position": best_pos,
        }
