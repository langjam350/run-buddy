from __future__ import annotations

from typing import Any
from urllib.parse import quote

import requests


class GetSongBpmClient:
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self.base = "https://api.getsong.co"

    def lookup_bpm(self, title: str, artist: str) -> float | None:
        lookup = f"song:{title} artist:{artist}"
        url = f"{self.base}/search/?api_key={self.api_key}&type=both&lookup={quote(lookup)}&limit=5"
        response = requests.get(url, timeout=30)
        if response.status_code == 429:
            raise RuntimeError("GetSongBPM rate limited")
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        search = payload.get("search") or []
        if not search:
            return None
        best = search[0]
        tempo = best.get("tempo")
        if tempo is None:
            return None
        return float(tempo)
