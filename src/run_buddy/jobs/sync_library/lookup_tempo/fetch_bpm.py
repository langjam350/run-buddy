from __future__ import annotations

from typing import Protocol


class BpmProvider(Protocol):
    def lookup_bpm(self, title: str, artist: str) -> float | None: ...


def fetch_bpm(
    providers: list[tuple[str, BpmProvider]], title: str, artist: str
) -> tuple[float | None, str | None]:
    """Try each (source, provider) in order; a provider that errors is skipped."""
    for source, provider in providers:
        try:
            bpm = provider.lookup_bpm(title, artist)
        except Exception:
            continue
        if bpm is not None:
            return bpm, source
    return None, None
