import { readFileSync, existsSync } from "node:fs";
import type { RunPlan } from "../src/plan/types.js";
import {
  loadCredentialsFromEnv,
  interactiveLogin,
  ensureAccessToken,
} from "../src/spotify/auth.js";
import {
  createPrivatePlaylist,
  getMe,
  replacePlaylistItems,
} from "../src/spotify/client.js";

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

const planPath = process.argv[2] ?? "logs/plan-oscillation.json";
if (!existsSync(planPath)) {
  throw new Error(`Plan not found: ${planPath}. Run npm run spike:plan first.`);
}

const plan = JSON.parse(readFileSync(planPath, "utf8")) as RunPlan;
if (!plan.track_uris?.length) {
  throw new Error("Plan has no track_uris");
}

const creds = loadCredentialsFromEnv();
let token: string;
try {
  token = await ensureAccessToken(creds);
} catch {
  const tokens = await interactiveLogin(creds);
  token = tokens.access_token;
}

const me = await getMe(token);
const playlist = await createPrivatePlaylist(
  token,
  me.id,
  `RTS ${plan.goal_label}`,
  `run-buddy plan ${plan.mode} ${plan.created_at}`,
);

const chunk = plan.track_uris.slice(0, 100);
await replacePlaylistItems(token, playlist.id, chunk);

console.log(`Playlist: ${playlist.uri}`);
console.log(`Tracks written: ${chunk.length}`);
console.log("Play this playlist on your phone for the planned run.");
