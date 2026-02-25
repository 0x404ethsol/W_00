async function getJson(url) {
  const res = await fetch(url, { cache: "no-store" });
  if (!res.ok) {
    throw new Error(`http_${res.status}`);
  }
  return res.json();
}

async function emit(eventType, payload = {}) {
  try {
    await fetch("/v1/telemetry/events", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        events: [
          {
            eventType,
            playerId: "landing_guest",
            mode: "marketing",
            payload,
          },
        ],
      }),
    });
  } catch {
    // Landing telemetry must never block page interactions.
  }
}

function setText(id, value) {
  const el = document.getElementById(id);
  if (el && typeof value === "string") {
    el.textContent = value;
  }
}

function setCta(id, cta) {
  const el = document.getElementById(id);
  if (!el || !cta) return;
  if (cta.label) el.textContent = cta.label;
  if (cta.href) el.setAttribute("href", cta.href);
  el.addEventListener("click", () => {
    void emit("landing.cta_click", { target: id, href: cta.href || "" });
  });
}

function renderPillars(pillars) {
  const root = document.getElementById("pillar-grid");
  if (!root) return;
  root.innerHTML = "";
  for (const pillar of pillars || []) {
    const card = document.createElement("article");
    card.className = "pillar-card";
    card.innerHTML = `<h3>${pillar.label || pillar.id || "Pillar"}</h3>`;
    root.appendChild(card);
  }
}

function titleFromFaction(factionId) {
  return String(factionId || "unknown").replace(/_/g, " ").replace(/\b\w/g, (m) => m.toUpperCase());
}

function renderFactionCards(catalog) {
  const root = document.getElementById("faction-grid");
  if (!root) return;
  root.innerHTML = "";

  const byFaction = (catalog && catalog.byFaction) || {};
  for (const [factionId, generals] of Object.entries(byFaction)) {
    const card = document.createElement("article");
    card.className = "faction-card";
    card.innerHTML = `<h3>${titleFromFaction(factionId)}</h3>`;
    const chips = document.createElement("div");
    chips.className = "general-chip-row";
    for (const general of generals) {
      const chip = document.createElement("span");
      chip.className = "general-chip";
      chip.textContent = `${general.name} · ${general.specialization}`;
      chips.appendChild(chip);
    }
    card.appendChild(chips);
    root.appendChild(card);
  }
}

async function start() {
  const [content, profiles] = await Promise.all([
    getJson("/v2/landing/content"),
    getJson("/v2/generals/art-profiles"),
  ]);

  setText("hero-title", content.hero?.title);
  setText("hero-subtitle", content.hero?.subtitle);
  setText("hero-tagline", content.hero?.tagline);

  setCta("cta-primary", content.cta?.primary);
  setCta("cta-secondary", content.cta?.secondary);
  setCta("cta-tertiary", content.cta?.tertiary);

  const catalog = profiles.catalog || content.catalog || {};
  setText("stat-factions", String(catalog.factionCount || 0));
  setText("stat-generals", String(catalog.totalGenerals || 0));

  renderPillars(content.pillars || []);
  renderFactionCards(catalog);

  await emit("landing.view", {
    theme: content.theme || "unknown",
    generals: catalog.totalGenerals || 0,
  });
}

start().catch(() => {
  // Keep the static landing usable if API is unavailable.
});
