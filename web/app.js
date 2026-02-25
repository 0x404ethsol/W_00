const output = document.getElementById("output");
const queueForm = document.getElementById("queue-form");
const assembleBtn = document.getElementById("assemble-btn");
const queueHealthBtn = document.getElementById("queue-health-btn");
const verifyReplayBtn = document.getElementById("verify-replay-btn");
const scoreBtn = document.getElementById("score-btn");
const modeCards = Array.from(document.querySelectorAll(".mode-card[data-mode]"));
const modeSelect = queueForm.querySelector('select[name="mode"]');

const state = {
  mode: "2v2",
  region: "us-east",
  mapSizePreference: "any",
};

function print(data) {
  output.textContent = JSON.stringify(data, null, 2);
}

function syncModeCards() {
  const current = modeSelect.value;
  for (const card of modeCards) {
    card.classList.toggle("active", card.dataset.mode === current);
  }
}

async function callApi(path, body) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const json = await res.json();
  if (!res.ok) {
    throw new Error(JSON.stringify(json));
  }
  return json;
}

async function track(eventType, payload = {}) {
  try {
    await callApi("/v1/telemetry/events", {
      events: [
        {
          eventType,
          playerId: "console_user",
          mode: state.mode,
          payload,
        },
      ],
    });
  } catch (error) {
    // Telemetry should not block the command console flow.
  }
}

for (const card of modeCards) {
  card.addEventListener("click", () => {
    const mode = card.dataset.mode;
    if (!mode) return;
    modeSelect.value = mode;
    state.mode = mode;
    syncModeCards();
    print({ event: "mode-selected", mode });
  });
}

modeSelect.addEventListener("change", () => {
  state.mode = modeSelect.value;
  syncModeCards();
});

syncModeCards();

queueForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(queueForm);

  const payload = {
    playerId: form.get("playerId"),
    mode: form.get("mode"),
    partyId: null,
    region: form.get("region"),
    roleIntent: form.get("roleIntent"),
    mapSizePreference: form.get("mapSizePreference"),
    factionPool: ["atlas_legion", "nomad_front"],
    mapVetoes: [],
  };

  state.mode = payload.mode;
  state.region = payload.region;
  state.mapSizePreference = payload.mapSizePreference;

  try {
    const json = await callApi("/v2/queue/ticket", payload);
    print({ event: "queue-ticket", payload: json });
    await track("queue.enqueue", { mode: payload.mode, role: payload.roleIntent });
  } catch (error) {
    print({ error: String(error) });
  }
});

assembleBtn.addEventListener("click", async () => {
  try {
    const json = await callApi("/v1/match/assemble", { mode: state.mode });
    print({ event: "assemble", payload: json });
    await track("match.assemble", { mode: state.mode, quality: json.quality_score });
  } catch (error) {
    print({ error: String(error) });
  }
});

queueHealthBtn.addEventListener("click", async () => {
  try {
    const json = await callApi("/v1/queue/evaluate", {
      mode: state.mode,
      region: state.region,
    });
    print({ event: "queue-health", payload: json });
    await track("queue.evaluate", { window: json.search_window_seconds });
  } catch (error) {
    print({ error: String(error) });
  }
});

verifyReplayBtn.addEventListener("click", async () => {
  try {
    const replay = {
      header: {
        simVersion: "0.1.0",
        mapHash: "classic_plateau_v1",
        rulesChecksum: "rules-2026-02-16",
        seed: "seed-42",
        mode: state.mode,
      },
      commands: [
        { tick: 1, playerId: "p1", commandType: "gather", payload: { amount: 140 }, localSequence: 1 },
        { tick: 2, playerId: "p2", commandType: "gather", payload: { amount: 140 }, localSequence: 1 },
        { tick: 3, playerId: "p1", commandType: "train_unit", payload: { cost: 90, count: 1 }, localSequence: 2 },
        { tick: 4, playerId: "p2", commandType: "capture_objective", payload: { objectiveId: "intel_uplink" }, localSequence: 2 }
      ],
      metadata: {
        winner: "team_a",
        duration: 21.4,
      },
      runs: 5,
    };

    const json = await callApi("/v1/replay/verify-determinism", replay);
    print({ event: "replay-determinism", payload: json });
    await track("replay.verify", { deterministic: json.deterministic, runs: json.runs });
  } catch (error) {
    print({ error: String(error) });
  }
});

scoreBtn.addEventListener("click", async () => {
  try {
    const json = await callApi("/v1/performance/score", {
      unspentResourceRatio: 0.15,
      effectiveApm: 178,
      scoutingUptime: 0.58,
      teamPingResponseTimeSec: 2.0,
      controlGroupUsage: 0.75,
      missedSupplyBlocks: 1,
      antiAirReactionFailures: 0,
    });
    print({ event: "score", payload: json });
    await track("performance.score", { styleXp: json.styleXp });
  } catch (error) {
    print({ error: String(error) });
  }
});
