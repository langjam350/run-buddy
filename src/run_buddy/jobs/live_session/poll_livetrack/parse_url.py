from __future__ import annotations

from run_buddy.shared.livetrack import parse_share_url


def parse_url(url: str) -> tuple[str, str]:
    return parse_share_url(url)
