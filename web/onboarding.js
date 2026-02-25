const playerInput = document.getElementById("player-id");
const loadBtn = document.getElementById("load-track");
const completeBtn = document.getElementById("complete-current");
const summaryEl = document.getElementById("track-summary");
const progressFill = document.getElementById("progress-fill");
const stepList = document.getElementById("step-list");
const actionNote = document.getElementById("action-note");

let state = null;

async function postJson(url, body) {
  const res = await fetch(url, {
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

async function getJson(url) {
  const res = await fetch(url, { cache: "no-store" });
  if (!res.ok) {
    throw new Error(`http_${res.status}`);
  }
  return res.json();
}

function render() {
  if (!state) return;
  const current = state.state;
  const completion = Math.round((Number(current.completion || 0) * 1000)) / 10;
  summaryEl.textContent = `${completion}% complete · current step: ${current.stepId}`;
  progressFill.style.width = `${completion}%`;
  stepList.innerHTML = "";

  for (const step of state.steps || []) {
    const li = document.createElement("li");
    const done = Array.isArray(current.completedSteps) && current.completedSteps.includes(step.stepId);
    const currentStep = current.stepId === step.stepId;
    if (done) li.classList.add("done");
    if (currentStep) li.classList.add("current");
    li.textContent = `${step.label} (${step.phase})`;
    stepList.appendChild(li);
  }

  const next = current.stepId === "completed" ? "Track complete. Enter ranked prep." : `Next: ${current.stepId}`;
  const powerHint = String(current.stepId || "").includes("power")
    ? "Use Q/E powers with clear telegraphs and counter windows."
    : "Maintain economy cadence and scouting uptime.";
  actionNote.textContent = `${next} · ${powerHint} · target combat minute: ${state.targets.firstMeaningfulCombatMinute}`;
  completeBtn.disabled = current.stepId === "completed";
}

async function loadTrack() {
  const playerId = String(playerInput.value || "pilot_alpha").trim();
  state = await getJson(`/v2/onboarding/current?playerId=${encodeURIComponent(playerId)}`);
  render();
}

async function completeCurrentStep() {
  if (!state) {
    await loadTrack();
  }
  if (!state || state.state.stepId === "completed") {
    return;
  }

  const playerId = String(playerInput.value || "pilot_alpha").trim();
  const stepId = state.state.stepId;
  const completion = await postJson("/v2/onboarding/step-complete", {
    playerId,
    stepId,
    mode: "onboarding",
    skillSignals: {
      macro: Math.random() * 0.4 + 0.6,
      scouting: Math.random() * 0.5 + 0.5,
      control: Math.random() * 0.5 + 0.5,
    },
  });
  state.state = completion.state;
  render();
}

loadBtn.addEventListener("click", () => {
  void loadTrack();
});

completeBtn.addEventListener("click", () => {
  void completeCurrentStep();
});

void loadTrack();
