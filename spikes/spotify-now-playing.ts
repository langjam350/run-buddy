import { readFileSync, existsSync } from "node:fs";
import { loadCredentialsFromEnv, interactiveLogin, ensureAccessToken } from "../src/spotify/auth.js";
import { getCurrentlyPlaying, getQueue } from "../src/spotify/client.js";

function loadDotEnv(): void {
  if (!existsSync(".env")) return;
  for (const line of readFileSync(".env", "utf8").split("\n")) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) continue;
    const eq = trimmed.indexOf("=");
    if (eq < 0) continue;
    const key = trimmed.slice(0, eq).trim();
    const value = trimmed.slice(eq + 1).trim();
    if (!process.env[key]) process.env[key] = value;
  }
}

loadDotEnv();

const creds = loadCredentialsFromEnv();
let token: string;
try {
  token = await ensureAccessToken(creds);
} catch {
  const tokens = await interactiveLogin(creds);
  token = tokens.access_token;
}

const playing = await getCurrentlyPlaying(token);
const queue = await getQueue(token);

console.log("Currently playing:");
if (!playing?.item) {
  console.log("  (nothing / no active device)");
} else {
  const artists = (playing.item.artists ?? []).map((a) => a.name).join(", ");
  console.log(`  ${playing.item.name} — ${artists}`);
  console.log(`  uri=${playing.item.uri} playing=${playing.is_playing}`);
}

console.log("\nQueue (up next):");
if (!queue.queue?.length) {
  console.log("  (empty or unavailable)");
} else {
  for (const track of queue.queue.slice(0, 10)) {
    const artists = (track.artists ?? []).map((a) => a.name).join(", ");
    console.log(`  ${track.name} — ${artists}  ${track.uri}`);
  }
}

console.log(
  "\nMain path uses a pre-built playlist from the planner, not live queue steering. BPM stays in data/tracks.json.",
);
