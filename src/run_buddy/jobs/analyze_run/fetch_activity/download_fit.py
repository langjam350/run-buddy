from __future__ import annotations

from run_buddy.shared.garmin_personal import GarminPersonalClient


def download_fit(client: GarminPersonalClient, activity_id: str | None = None) -> tuple[str, bytes]:
    activity_id = activity_id or client.latest_activity_id()
    return activity_id, client.download_fit_bytes(activity_id)
