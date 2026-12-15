from __future__ import annotations

from run_buddy.shared.spotify import SpotifyClient


def login(client: SpotifyClient) -> dict:
    return client.interactive_login()
