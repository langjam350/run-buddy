from __future__ import annotations

from run_buddy.shared.config import Settings, missing_keys


def check_keys(settings: Settings, *, require_tempo: bool = False) -> list[str]:
    return missing_keys(settings, require_tempo=require_tempo)
