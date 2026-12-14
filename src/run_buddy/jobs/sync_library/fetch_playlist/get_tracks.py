from __future__ import annotations

from run_buddy.shared.spotify import SpotifyClient
from run_buddy.shared.types import SpotifyTrack


def get_tracks(client: SpotifyClient, playlist: str) -> list[SpotifyTrack]:
    return client.playlist_tracks(playlist)
