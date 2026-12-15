from __future__ import annotations

from run_buddy.shared.spotify import SpotifyClient


def apply_upcoming(client: SpotifyClient, playlist_id: str, uris: list[str]) -> None:
    if not uris or not playlist_id:
        return
    playing = client.currently_playing() or {}
    item = playing.get("item") or {}
    current_uri = item.get("uri")
    keep = [current_uri] if current_uri else []
    merged = keep + [u for u in uris if u not in keep]
    client.replace_playlist_items(playlist_id, merged)
