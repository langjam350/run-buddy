function pill(label, state) {
  const cls = state === "ok" ? "ok" : state === "warn" ? "warn" : state === "bad" ? "bad" : "";
  return `<span class="pill ${cls}">${label}</span>`;
}

function healthPills(health) {
  const map = {
    session: {
      running: ["Session running", "ok"],
      stopped: ["Session stopped", "bad"],
      idle: ["No session", "warn"],
      stale: ["Session stale", "bad"],
    },
    livetrack: {
      connected: ["LiveTrack connected", "ok"],
      waiting: ["LiveTrack waiting", "warn"],
      stale: ["LiveTrack stale", "bad"],
      "no-url": ["No LiveTrack URL", "warn"],
      idle: ["LiveTrack idle", ""],
    },
    spotify: {
      connected: ["Spotify connected", "ok"],
      "no-device": ["Spotify no device", "warn"],
      disconnected: ["Spotify disconnected", "bad"],
      error: ["Spotify error", "bad"],
    },
  };
  return ["session", "livetrack", "spotify"]
    .map((key) => {
      const value = health?.[key] || "idle";
      const [label, state] = map[key][value] || [value, ""];
      return pill(label, state);
    })
    .join("");
}

function drawSpark(svg, values) {
  const w = 300;
  const h = 72;
  if (!values.length) {
    svg.innerHTML = "";
    return;
  }
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = Math.max(1, max - min);
  const pts = values
    .map((v, i) => {
      const x = (i / Math.max(1, values.length - 1)) * w;
      const y = h - ((v - min) / span) * (h - 8) - 4;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
  svg.innerHTML = `<polyline fill="none" stroke="#3ecf8e" stroke-width="2" points="${pts}" />`;
}

async function refresh() {
  const note = document.getElementById("refreshNote");
  try {
    const res = await fetch("/api/dashboard");
    const data = await res.json();
    document.getElementById("health").innerHTML = healthPills(data.health);
    const hr = data.heart?.bpm;
    document.getElementById("hrValue").textContent = hr == null ? "—" : Math.round(hr);
    const age = data.heart?.sample_age_seconds;
    document.getElementById("hrMeta").innerHTML = [
      `Zone: <strong>${data.heart?.zone || "unknown"}</strong> (${data.heart?.zone2_min}-${data.heart?.zone2_max})`,
      `Cadence: <strong>${data.heart?.cadence_spm == null ? "—" : Math.round(data.heart.cadence_spm)}</strong>`,
      `Pace: <strong>${data.heart?.pace_min_per_mi == null ? "—" : data.heart.pace_min_per_mi.toFixed(2)}</strong> min/mi`,
      `Sample age: <strong>${age == null ? "—" : Math.round(age) + "s"}</strong>`,
      data.heart?.warning ? `<span class="error">${data.heart.warning}</span>` : "",
    ].filter(Boolean).join(" · ");
    drawSpark(document.getElementById("spark"), data.heart?.sparkline || []);

    const track = data.spotify?.track;
    document.getElementById("trackTitle").textContent = track?.title || "Nothing playing";
    document.getElementById("trackMeta").innerHTML = [
      track?.artist || "",
      track?.bpm != null ? `BPM ${track.bpm}` : "BPM —",
      data.spotify?.is_playing ? "playing" : "paused",
      data.spotify?.device?.name ? `on ${data.spotify.device.name}` : "no device",
    ].filter(Boolean).join(" · ");
    document.getElementById("adjustMeta").innerHTML = [
      `Target cadence: <strong>${data.control?.current_target_cadence ?? "—"}</strong>`,
      `Last adjust: <strong>${data.control?.last_adjust_at || "—"}</strong>`,
      data.control?.last_decision_reason ? `Reason: ${data.control.last_decision_reason}` : "",
    ].filter(Boolean).join(" · ");
    const queue = document.getElementById("queue");
    queue.innerHTML = (data.spotify?.queue || [])
      .map((t) => `<li><span>${t.title || t.uri} <span class="muted">${t.artist || ""}</span></span><span class="bpm">${t.bpm ?? "—"}</span></li>`)
      .join("") || `<li class="muted">No upcoming queue data</li>`;
    document.getElementById("stopBtn").disabled = !data.session?.active;
    note.textContent = `updated ${new Date().toLocaleTimeString()}`;
  } catch (err) {
    note.textContent = `poll error: ${err}`;
  }
}

document.getElementById("stopBtn").addEventListener("click", async () => {
  await fetch("/api/session/stop", { method: "POST" });
  refresh();
});

refresh();
setInterval(refresh, 3000);
