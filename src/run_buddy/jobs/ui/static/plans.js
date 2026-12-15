function cadenceLabel(plan) {
  if (plan.target_cadences?.length > 1) {
    return plan.target_cadences.map((c) => Math.round(c)).join(" / ");
  }
  if (plan.target_cadence_spm != null) return String(Math.round(plan.target_cadence_spm));
  return "—";
}

async function loadPlans() {
  const res = await fetch("/api/plans");
  const data = await res.json();
  const body = document.getElementById("plansBody");
  const empty = document.getElementById("plansEmpty");
  const plans = data.plans || [];
  empty.hidden = plans.length > 0;
  body.innerHTML = plans
    .map(
      (p) => `<tr>
        <td>${p.created_at || ""}</td>
        <td>${p.goal_label || ""} <span class="muted">(${p.mode})</span></td>
        <td>${cadenceLabel(p)}</td>
        <td>${p.total_duration_min ?? "—"} min</td>
        <td>${p.track_count ?? 0}</td>
        <td><a href="/plans/${p.id}">Open</a></td>
      </tr>`
    )
    .join("");
}

loadPlans();
