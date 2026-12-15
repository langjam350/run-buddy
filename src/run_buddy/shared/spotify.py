from __future__ import annotations

import base64
import json
import secrets
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse

import requests

from run_buddy.shared.config import Settings
from run_buddy.shared.types import SpotifyTrack

AUTH_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"
API = "https://api.spotify.com/v1"


class SpotifyClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _basic(self) -> str:
        raw = f"{self.settings.spotify_client_id}:{self.settings.spotify_client_secret}"
        return base64.b64encode(raw.encode()).decode()

    def _write_tokens(self, payload: dict[str, Any]) -> dict[str, Any]:
        existing = self._read_tokens() or {}
        tokens = {
            "access_token": payload["access_token"],
            "refresh_token": payload.get("refresh_token", existing.get("refresh_token", "")),
            "expires_at": time.time() + int(payload["expires_in"]) - 30,
            "token_type": payload.get("token_type", "Bearer"),
            "scope": payload.get("scope"),
        }
        self.settings.token_path.write_text(json.dumps(tokens, indent=2))
        return tokens

    def _read_tokens(self) -> dict[str, Any] | None:
        path = self.settings.token_path
        if not path.exists():
            return None
        return json.loads(path.read_text())

    def interactive_login(self) -> dict[str, Any]:
        state = secrets.token_urlsafe(16)
        params = {
            "client_id": self.settings.spotify_client_id,
            "response_type": "code",
            "redirect_uri": self.settings.spotify_redirect_uri,
            "scope": self.settings.spotify_scopes,
            "state": state,
        }
        print("Open this URL to authorize Spotify:\n")
        print(f"{AUTH_URL}?{urlencode(params)}\n")
        redirect = urlparse(self.settings.spotify_redirect_uri)
        code_holder: dict[str, str] = {}

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                query = parse_qs(urlparse(self.path).query)
                if query.get("state", [None])[0] != state:
                    self.send_response(400)
                    self.end_headers()
                    self.wfile.write(b"State mismatch")
                    return
                if "error" in query:
                    code_holder["error"] = query["error"][0]
                    self.send_response(400)
                    self.end_headers()
                    self.wfile.write(b"Authorization error")
                    return
                code_holder["code"] = query["code"][0]
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"Authorized. You can close this tab.")

            def log_message(self, format: str, *args: Any) -> None:
                return

        server = HTTPServer((redirect.hostname or "127.0.0.1", int(redirect.port or 8787)), Handler)
        while "code" not in code_holder and "error" not in code_holder:
            server.handle_request()
        server.server_close()
        if "error" in code_holder:
            raise RuntimeError(code_holder["error"])
        return self.exchange_code(code_holder["code"])

    def exchange_code(self, code: str) -> dict[str, Any]:
        response = requests.post(
            TOKEN_URL,
            headers={
                "Authorization": f"Basic {self._basic()}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": self.settings.spotify_redirect_uri,
            },
            timeout=30,
        )
        response.raise_for_status()
        return self._write_tokens(response.json())

    def access_token(self) -> str:
        tokens = self._read_tokens()
        if tokens and tokens.get("expires_at", 0) > time.time():
            return tokens["access_token"]
        if tokens and tokens.get("refresh_token"):
            response = requests.post(
                TOKEN_URL,
                headers={
                    "Authorization": f"Basic {self._basic()}",
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": tokens["refresh_token"],
                },
                timeout=30,
            )
            response.raise_for_status()
            return self._write_tokens(response.json())["access_token"]
        raise RuntimeError("Spotify not authorized. Run: run-buddy setup")

    def has_tokens(self) -> bool:
        tokens = self._read_tokens()
        return bool(tokens and tokens.get("refresh_token"))

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        headers = kwargs.pop("headers", {})
        headers["Authorization"] = f"Bearer {self.access_token()}"
        response = requests.request(
            method, f"{API}{path}", headers=headers, timeout=30, **kwargs
        )
        if response.status_code == 204:
            return None
        response.raise_for_status()
        if not response.content:
            return None
        return response.json()

    def me(self) -> dict[str, Any]:
        return self._request("GET", "/me")

    def playlist_tracks(self, playlist_id: str) -> list[SpotifyTrack]:
        playlist_id = _playlist_id(playlist_id)
        items: list[SpotifyTrack] = []
        path: str | None = f"/playlists/{playlist_id}/tracks?limit=100"
        while path:
            if path.startswith("http"):
                response = requests.get(
                    path,
                    headers={"Authorization": f"Bearer {self.access_token()}"},
                    timeout=30,
                )
                response.raise_for_status()
                payload = response.json()
            else:
                payload = self._request("GET", path)
            for item in payload.get("items", []):
                track = item.get("track") or {}
                if not track.get("uri") or track.get("is_local"):
                    continue
                artists = ", ".join(a.get("name", "") for a in track.get("artists", []))
                items.append(
                    SpotifyTrack(
                        uri=track["uri"],
                        id=track.get("id", ""),
                        title=track.get("name", ""),
                        artist=artists,
                        duration_ms=int(track.get("duration_ms") or 0),
                    )
                )
            path = payload.get("next")
        return items


    def create_private_playlist(self, name: str, description: str) -> dict[str, Any]:
        user_id = self.me()["id"]
        return self._request(
            "POST",
            f"/users/{user_id}/playlists",
            headers={"Content-Type": "application/json"},
            json={"name": name, "description": description, "public": False},
        )

    def replace_playlist_items(self, playlist_id: str, uris: list[str]) -> None:
        playlist_id = _playlist_id(playlist_id)
        self._request(
            "PUT",
            f"/playlists/{playlist_id}/items",
            headers={"Content-Type": "application/json"},
            json={"uris": uris[:100]},
        )

    def add_to_playlist(self, playlist_id: str, uris: list[str], position: int | None = None) -> None:
        playlist_id = _playlist_id(playlist_id)
        body: dict[str, Any] = {"uris": uris[:100]}
        if position is not None:
            body["position"] = position
        self._request(
            "POST",
            f"/playlists/{playlist_id}/items",
            headers={"Content-Type": "application/json"},
            json=body,
        )

    def currently_playing(self) -> dict[str, Any] | None:
        try:
            return self._request("GET", "/me/player/currently-playing")
        except requests.HTTPError as exc:
            if exc.response is not None and exc.response.status_code in {204, 404}:
                return None
            raise

    def playback_state(self) -> dict[str, Any] | None:
        try:
            return self._request("GET", "/me/player")
        except requests.HTTPError as exc:
            if exc.response is not None and exc.response.status_code in {204, 404}:
                return None
            raise

    def queue(self) -> dict[str, Any] | None:
        try:
            return self._request("GET", "/me/player/queue")
        except requests.HTTPError as exc:
            if exc.response is not None and exc.response.status_code in {204, 403, 404}:
                return None
            raise

    def start_playlist(self, playlist_uri: str) -> None:
        self._request(
            "PUT",
            "/me/player/play",
            headers={"Content-Type": "application/json"},
            json={"context_uri": playlist_uri},
        )

    def add_to_queue(self, uri: str) -> None:
        self._request("POST", f"/me/player/queue?uri={uri}")


def _playlist_id(value: str) -> str:
    if value.startswith("spotify:playlist:"):
        return value.split(":")[-1]
    if "playlist/" in value:
        return value.split("playlist/")[-1].split("?")[0]
    return value
