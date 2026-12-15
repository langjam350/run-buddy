const planId = Number(location.pathname.split("/").pop());

async function loadPlan() {
  const res = await fetch(`/api/plans/${planId}`);
  if (!res.ok) {
    document.getElementById("planTitle").textContent = "Plan not found";
    return;
  }
  const data = await res.json();
  document.getElementById("planTitle").textContent = `Plan #${data.id} · ${data.goal_label}`;
  document.getElementById("planMeta").innerHTML = [
    `Mode: <strong>${data.mode}</strong>`,
    `Created: <strong>${data.created_at}</strong>`,
    data.spotify_playlist_uri
      ? `Playlist: <a href="${data.spotify_playlist_uri}">${data.spotify_playlist_uri}</a>`
      : "Playlist: —",
  ].join(" · ");

  const segments = data.timeline?.segments || [];
  document.getElementById("segments").innerHTML = segments
    .map((s) => {
      const tracks = (s.tracks || [])
        .map((t) => `${t.title} (${t.effective_bpm} via ${t.mode})`)
        .join(", ");
      return `<div class="segment">
        <div><strong>${s.phase}</strong> · target ${s.target_cadence_spm} spm · ${Math.round((s.t_end_seconds - s.t_start_seconds) / 60)} min</div>
        <div class="muted">${tracks || "no tracks"}</div>
      </div>`;
    })
    .join("") || `<p class="muted">No segments</p>`;

  const sessions = data.sessions || [];
  const analysis = data.analysis;
  document.getElementById("history").innerHTML = [
    sessions.length
      ? `<p>Sessions: ${sessions
          .map((s) => `#${s.id} ${s.status} ${s.started_at || ""}`)
          .join("; ")}</p>`
      : "<p>No sessions for this plan yet.</p>",
    analysis
      ? `<p>Latest analysis: Zone2 ${analysis.metrics?.zone2_pct?.toFixed?.(1) ?? "—"}% · suggested next cadence <strong>${analysis.suggested_next_cadence_spm ?? "—"}</strong></p>`
      : "<p>No analysis stored yet.</p>",
  ].join("");
}

document.getElementById("runForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  const msg = document.getElementById("runMsg");
  msg.textContent = "Starting…";
  const body = {
    livetrack_url: form.livetrack_url.value.trim() || null,
    minutes: form.minutes.value ? Number(form.minutes.value) : null,
  };
  const res = await fetch(`/api/plans/${planId}/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json();
  if (data.already_running) {
    msg.textContent = `Already running session #${data.session_id}`;
  } else if (data.session_id) {
    msg.textContent = `Started session #${data.session_id}`;
    location.href = "/";
  } else {
    msg.textContent = data.error || "Failed to start";
  }
});

document.getElementById("stopBtn").addEventListener("click", async () => {
  const res = await fetch("/api/session/stop", { method: "POST" });
  const data = await res.json();
  document.getElementById("runMsg").textContent = data.stopped
    ? `Stopped session #${data.session_id}`
    : data.reason || "No active session";
});

loadPlan();
