export type SpotifyTrackRef = {
  uri?: string;
  id?: string;
  name?: string;
  artists?: { name: string }[];
};

export type CurrentlyPlaying = {
  is_playing: boolean;
  progress_ms: number | null;
  item: SpotifyTrackRef | null;
};

export type PlayerQueue = {
  currently_playing: SpotifyTrackRef | null;
  queue: SpotifyTrackRef[];
};

async function spotifyFetch<T>(
  accessToken: string,
  path: string,
  init?: RequestInit,
): Promise<T> {
  const response = await fetch(`https://api.spotify.com/v1${path}`, {
    ...init,
    headers: {
      Authorization: `Bearer ${accessToken}`,
      ...(init?.headers ?? {}),
    },
  });
  if (response.status === 204) return undefined as T;
  if (!response.ok) {
    throw new Error(`Spotify ${path} failed: ${response.status} ${await response.text()}`);
  }
  return (await response.json()) as T;
}

export async function getCurrentlyPlaying(
  accessToken: string,
): Promise<CurrentlyPlaying | null> {
  const response = await fetch("https://api.spotify.com/v1/me/player/currently-playing", {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  if (response.status === 204) return null;
  if (!response.ok) {
    throw new Error(
      `Spotify /me/player/currently-playing failed: ${response.status} ${await response.text()}`,
    );
  }
  return (await response.json()) as CurrentlyPlaying;
}

export function getQueue(accessToken: string): Promise<PlayerQueue> {
  return spotifyFetch<PlayerQueue>(accessToken, "/me/player/queue");
}

export function addToQueue(accessToken: string, uri: string): Promise<void> {
  const q = new URLSearchParams({ uri });
  return spotifyFetch<void>(accessToken, `/me/player/queue?${q.toString()}`, {
    method: "POST",
  });
}

export function skipToNext(accessToken: string): Promise<void> {
  return spotifyFetch<void>(accessToken, "/me/player/next", { method: "POST" });
}

export function startPlaylistContext(
  accessToken: string,
  playlistUri: string,
): Promise<void> {
  return spotifyFetch<void>(accessToken, "/me/player/play", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ context_uri: playlistUri }),
  });
}

export async function createPrivatePlaylist(
  accessToken: string,
  userId: string,
  name: string,
  description: string,
): Promise<{ id: string; uri: string }> {
  return spotifyFetch<{ id: string; uri: string }>(
    accessToken,
    `/users/${encodeURIComponent(userId)}/playlists`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, description, public: false }),
    },
  );
}

export function replacePlaylistItems(
  accessToken: string,
  playlistId: string,
  uris: string[],
): Promise<void> {
  return spotifyFetch<void>(accessToken, `/playlists/${playlistId}/items`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ uris }),
  });
}

export function getMe(accessToken: string): Promise<{ id: string }> {
  return spotifyFetch<{ id: string }>(accessToken, "/me");
}
