from __future__ import annotations

from run_buddy.shared.spotify import SpotifyClient
from run_buddy.shared.types import RunPlan


def push_spotify_playlist(client: SpotifyClient, plan: RunPlan) -> dict:
    playlist = client.create_private_playlist(
        name=f"Run Buddy {plan.goal_label}",
        description=f"run-buddy {plan.mode} plan",
    )
    uris = plan.track_uris[:100]
    if uris:
        client.replace_playlist_items(playlist["id"], uris)
    return {"id": playlist["id"], "uri": playlist["uri"], "uris": uris}
