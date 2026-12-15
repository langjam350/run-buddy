from __future__ import annotations

from run_buddy.shared.tempo import GetSongBpmClient


def fetch_bpm(client: GetSongBpmClient, title: str, artist: str) -> float | None:
    return client.lookup_bpm(title, artist)
