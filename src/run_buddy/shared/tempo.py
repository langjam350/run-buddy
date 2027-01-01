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


class ClaudeBpmEstimator:
    """Last-resort BPM guess from Claude's training knowledge.

    An estimate, not a measurement: it can be wrong or off by half/double
    time, so results are stored with source "ai_estimate" and can be
    overridden with `run-buddy bpm`.
    """

    URL = "https://api.anthropic.com/v1/messages"
    MODEL = "claude-haiku-5-5"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    def lookup_bpm(self, title: str, artist: str) -> float | None:
        prompt = (
            f'What is the tempo in BPM of the song "{title}" by {artist}? '
            "If you do not reliably know this specific recording, do not guess. "
            'Reply with only JSON: {"bpm": <number or null>, "confidence": "high"|"low"}'
        )
        response = requests.post(
            self.URL,
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": self.MODEL,
                "max_tokens": 60,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=30,
        )
        response.raise_for_status()
        text = "".join(
            block.get("text", "") for block in response.json().get("content", [])
        )
        return parse_estimate(text)


def parse_estimate(text: str) -> float | None:
    import json
    import re

    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
        bpm = data.get("bpm")
        if bpm is None or data.get("confidence") != "high":
            return None
        bpm = float(bpm)
    except (ValueError, TypeError):
        return None
    return bpm if 40 <= bpm <= 220 else None
