from __future__ import annotations

import io
import zipfile
from typing import Any

import requests
from garmin_personal_api import GarminPersonalApiClient, PersonalApiAuthenticator

from run_buddy.shared.types import ActivitySample


TOKEN_URL = (
    "https://personal.connectapi.garmin.com/"
    "personalapitoken-service/personal-api/personal-api-key/token"
)


class GarminPersonalClient:
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self._auth = PersonalApiAuthenticator()

    def bearer_token(self) -> str:
        token = self._auth.obtain_token(self.api_key)
        return token.access_token

    def search_activities(self, *, start: int = 0, limit: int = 20) -> list[dict[str, Any]]:
        with GarminPersonalApiClient(self.bearer_token()) as client:
            result = client.search_activities(start=start, limit=limit)
            return list(result or [])

    def latest_activity_id(self) -> str:
        activities = self.search_activities(limit=1)
        if not activities:
            raise RuntimeError("No Garmin activities found")
        activity = activities[0]
        activity_id = activity.get("activityId") or activity.get("activityIdStr")
        if activity_id is None:
            raise RuntimeError("Activity payload missing activityId")
        return str(activity_id)

    def download_fit_bytes(self, activity_id: str) -> bytes:
        with GarminPersonalApiClient(self.bearer_token()) as client:
            zip_bytes = client.download_activity(int(activity_id))
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            names = [n for n in zf.namelist() if n.lower().endswith(".fit")]
            if not names:
                raise RuntimeError("No FIT file in activity ZIP")
            return zf.read(names[0])


def parse_fit_records(fit_bytes: bytes, *, cadence_is_per_foot: bool = False) -> list[ActivitySample]:
    import fitdecode

    samples: list[ActivitySample] = []
    started = None
    with fitdecode.FitReader(io.BytesIO(fit_bytes)) as fit:
        for frame in fit:
            if not isinstance(frame, fitdecode.FitDataMessage):
                continue
            if frame.name != "record":
                continue
            values = {field.name: field.value for field in frame.fields}
            ts = values.get("timestamp")
            if ts is None:
                continue
            if started is None:
                started = ts
            elapsed = (ts - started).total_seconds()
            cadence = values.get("cadence")
            if cadence is not None and cadence_is_per_foot:
                cadence = float(cadence) * 2
            elif cadence is not None:
                cadence = float(cadence)
            speed = values.get("speed")
            speed_f = float(speed) if speed is not None else None
            pace = (26.8224 / speed_f) if speed_f and speed_f > 0 else None
            hr = values.get("heart_rate")
            samples.append(
                ActivitySample(
                    t_seconds=float(elapsed),
                    heart_rate_bpm=float(hr) if hr is not None else None,
                    cadence_spm=cadence,
                    pace_min_per_mi=pace,
                    speed_m_s=speed_f,
                )
            )
    return samples


def exchange_token_raw(api_key: str) -> str:
    response = requests.post(
        TOKEN_URL,
        headers={"Authorization": f"ApiKey {api_key}"},
        timeout=30,
    )
    response.raise_for_status()
    return response.text.strip().strip('"')
