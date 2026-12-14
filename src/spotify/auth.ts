import { createServer } from "node:http";
import { URL } from "node:url";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { resolve } from "node:path";

export type SpotifyCredentials = {
  clientId: string;
  clientSecret: string;
  redirectUri: string;
  scopes: string[];
};

export type SpotifyTokens = {
  access_token: string;
  refresh_token: string;
  expires_at: number;
  token_type: string;
  scope?: string;
};

const TOKEN_PATH = resolve(".spotify-tokens.json");

export function loadCredentialsFromEnv(): SpotifyCredentials {
  const clientId = process.env.SPOTIFY_CLIENT_ID;
  const clientSecret = process.env.SPOTIFY_CLIENT_SECRET;
  const redirectUri = process.env.SPOTIFY_REDIRECT_URI ?? "http://127.0.0.1:8787/callback";
  const scopes = (process.env.SPOTIFY_SCOPES ??
    "user-read-playback-state user-modify-playback-state user-read-currently-playing playlist-modify-private playlist-read-private")
    .split(/\s+/)
    .filter(Boolean);

  if (!clientId || !clientSecret || clientId.startsWith("your_")) {
    throw new Error(
      "Set SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET in .env (see .env.example).",
    );
  }

  return { clientId, clientSecret, redirectUri, scopes };
}

export function readStoredTokens(): SpotifyTokens | null {
  if (!existsSync(TOKEN_PATH)) return null;
  return JSON.parse(readFileSync(TOKEN_PATH, "utf8")) as SpotifyTokens;
}

export function writeStoredTokens(tokens: SpotifyTokens): void {
  writeFileSync(TOKEN_PATH, JSON.stringify(tokens, null, 2));
}

export function authorizationUrl(creds: SpotifyCredentials, state: string): string {
  const url = new URL("https://accounts.spotify.com/authorize");
  url.searchParams.set("client_id", creds.clientId);
  url.searchParams.set("response_type", "code");
  url.searchParams.set("redirect_uri", creds.redirectUri);
  url.searchParams.set("scope", creds.scopes.join(" "));
  url.searchParams.set("state", state);
  return url.toString();
}

async function tokenRequest(
  creds: SpotifyCredentials,
  body: URLSearchParams,
): Promise<SpotifyTokens> {
  const basic = Buffer.from(`${creds.clientId}:${creds.clientSecret}`).toString("base64");
  const response = await fetch("https://accounts.spotify.com/api/token", {
    method: "POST",
    headers: {
      Authorization: `Basic ${basic}`,
      "Content-Type": "application/x-www-form-urlencoded",
    },
    body,
  });
  if (!response.ok) {
    throw new Error(`Spotify token error ${response.status}: ${await response.text()}`);
  }
  const json = (await response.json()) as {
    access_token: string;
    refresh_token?: string;
    expires_in: number;
    token_type: string;
    scope?: string;
  };
  const previous = readStoredTokens();
  return {
    access_token: json.access_token,
    refresh_token: json.refresh_token ?? previous?.refresh_token ?? "",
    expires_at: Date.now() + json.expires_in * 1000,
    token_type: json.token_type,
    scope: json.scope,
  };
}

export async function exchangeCode(
  creds: SpotifyCredentials,
  code: string,
): Promise<SpotifyTokens> {
  const body = new URLSearchParams({
    grant_type: "authorization_code",
    code,
    redirect_uri: creds.redirectUri,
  });
  const tokens = await tokenRequest(creds, body);
  writeStoredTokens(tokens);
  return tokens;
}

export async function refreshAccessToken(
  creds: SpotifyCredentials,
  refreshToken: string,
): Promise<SpotifyTokens> {
  const body = new URLSearchParams({
    grant_type: "refresh_token",
    refresh_token: refreshToken,
  });
  const tokens = await tokenRequest(creds, body);
  writeStoredTokens(tokens);
  return tokens;
}

export async function ensureAccessToken(creds: SpotifyCredentials): Promise<string> {
  const stored = readStoredTokens();
  if (stored && stored.expires_at > Date.now() + 30_000) {
    return stored.access_token;
  }
  if (stored?.refresh_token) {
    const refreshed = await refreshAccessToken(creds, stored.refresh_token);
    return refreshed.access_token;
  }
  throw new Error("No Spotify tokens. Run the spotify spike once to authorize.");
}

export async function interactiveLogin(creds: SpotifyCredentials): Promise<SpotifyTokens> {
  const state = `rts-${Date.now()}`;
  const url = authorizationUrl(creds, state);
  console.log("Open this URL in a browser to authorize Spotify:\n");
  console.log(url);
  console.log("\nWaiting for callback on", creds.redirectUri);

  const redirect = new URL(creds.redirectUri);
  const code = await new Promise<string>((resolvePromise, reject) => {
    const server = createServer((req, res) => {
      try {
        const reqUrl = new URL(req.url ?? "/", `http://${req.headers.host}`);
        if (reqUrl.pathname !== redirect.pathname) {
          res.writeHead(404);
          res.end("Not found");
          return;
        }
        if (reqUrl.searchParams.get("state") !== state) {
          res.writeHead(400);
          res.end("State mismatch");
          reject(new Error("OAuth state mismatch"));
          server.close();
          return;
        }
        const error = reqUrl.searchParams.get("error");
        if (error) {
          res.writeHead(400);
          res.end(`Authorization error: ${error}`);
          reject(new Error(error));
          server.close();
          return;
        }
        const authCode = reqUrl.searchParams.get("code");
        if (!authCode) {
          res.writeHead(400);
          res.end("Missing code");
          reject(new Error("Missing OAuth code"));
          server.close();
          return;
        }
        res.writeHead(200, { "Content-Type": "text/plain" });
        res.end("Authorized. You can close this tab.");
        server.close();
        resolvePromise(authCode);
      } catch (err) {
        reject(err);
        server.close();
      }
    });
    server.listen(Number(redirect.port || 80), redirect.hostname);
  });

  return exchangeCode(creds, code);
}
