import {
  chooseMapForMode,
  listMapCatalog,
  mapSupportsMode,
  mapSupportsSize,
  playersPerTeamForMode,
} from "./rts/map-runtime.js";
import { createInputController } from "./rts/input.js";
import { buildRoleConfig, createSimulation } from "./rts/sim-core.js";
import {
  factionLabel,
  factionUnitName,
  listFactions,
  normalizeFactionLoadout,
} from "./rts/factions.js";
import {
  generalLabel,
  generalsForFaction,
  normalizeGeneralLoadout,
} from "./rts/generals.js";
import { generalUnitRoster } from "./rts/general-units.js";
import { slotColor } from "./rts/units.js";
import {
  DEFAULT_SKIN_THEMES,
  listSkinThemes,
  normalizeSkinThemes,
  skinThemeLabel,
  unitSkinMaterial,
} from "./rts/skins.js";
import { createRender3D } from "./rts/render3d/index.js";

const FIXED_DT = 1 / 30;
const HASH_FLUSH_INTERVAL = 5;

const canvas = document.getElementById("battlefield");
const ctx = canvas.getContext("2d");
const canvas3D = document.getElementById("battlefield-3d");
const battlefieldStage = document.querySelector(".battlefield-stage");
const miniMapCanvas = document.getElementById("mini-map");
const miniMapCtx = miniMapCanvas ? miniMapCanvas.getContext("2d") : null;

const modeSelect = document.getElementById("mode-select");
const mapSizeSelect = document.getElementById("map-size-select");
const mapSelect = document.getElementById("map-select");
const mapDescription = document.getElementById("map-description");
const modeChips = Array.from(document.querySelectorAll(".mode-chip[data-mode]"));
const commandSidebar = document.querySelector(".command-sidebar");
const factionSigil = document.getElementById("faction-sigil");
const roleASelect = document.getElementById("role-select-a");
const roleBSelect = document.getElementById("role-select-b");
const factionASelect = document.getElementById("faction-select-a");
const factionBSelect = document.getElementById("faction-select-b");
const generalASelect = document.getElementById("general-select-a");
const generalBSelect = document.getElementById("general-select-b");
const generalPrimer = document.getElementById("general-primer");
const generalSignature = document.getElementById("general-signature");
const skinASelect = document.getElementById("skin-select-a");
const skinBSelect = document.getElementById("skin-select-b");
const applySetupBtn = document.getElementById("apply-setup");
const restartBtn = document.getElementById("restart-match");
const toggleRendererBtn = document.getElementById("toggle-renderer");

const spawnWorkerBtn = document.getElementById("spawn-worker");
const spawnRifleBtn = document.getElementById("spawn-rifle");
const spawnTankBtn = document.getElementById("spawn-tank");
const generalUnitBtn1 = document.getElementById("general-unit-1");
const generalUnitBtn2 = document.getElementById("general-unit-2");
const generalUnitBtn3 = document.getElementById("general-unit-3");
const generalUnitBtn4 = document.getElementById("general-unit-4");
const loanBtn = document.getElementById("loan-btn");
const abilityABtn = document.getElementById("ability-a-btn");
const abilityBBtn = document.getElementById("ability-b-btn");
const synergyBtn = document.getElementById("synergy-btn");
const exportReplayBtn = document.getElementById("export-replay");
const workerCardLabel = document.getElementById("card-label-worker");
const rifleCardLabel = document.getElementById("card-label-rifle");
const tankCardLabel = document.getElementById("card-label-tank");
const generalUnitLabel1 = document.getElementById("general-unit-1-label");
const generalUnitLabel2 = document.getElementById("general-unit-2-label");
const generalUnitLabel3 = document.getElementById("general-unit-3-label");
const generalUnitLabel4 = document.getElementById("general-unit-4-label");
const generalUnitMeta1 = document.getElementById("general-unit-1-meta");
const generalUnitMeta2 = document.getElementById("general-unit-2-meta");
const generalUnitMeta3 = document.getElementById("general-unit-3-meta");
const generalUnitMeta4 = document.getElementById("general-unit-4-meta");
const abilityALabel = document.getElementById("ability-a-label");
const abilityBLabel = document.getElementById("ability-b-label");
const abilityAMeta = document.getElementById("ability-a-meta");
const abilityBMeta = document.getElementById("ability-b-meta");
const abilityAHint = document.getElementById("ability-a-hint");
const abilityBHint = document.getElementById("ability-b-hint");
const abilityACooldown = document.getElementById("ability-a-cooldown");
const abilityBCooldown = document.getElementById("ability-b-cooldown");

const hudTime = document.getElementById("hud-time");
const hudResources = document.getElementById("hud-resources");
const hudEnemyResources = document.getElementById("hud-enemy-resources");
const hudScore = document.getElementById("hud-score");
const hudSynergy = document.getElementById("hud-synergy");
const hudPower = document.getElementById("hud-power");
const hudSpike = document.getElementById("hud-spike");
const statusEl = document.getElementById("game-status");

let simulation = null;
let inputController = null;
let frameHandle = null;
let lastTs = 0;
let lag = 0;
let hashFlushTimer = 0;
let winnerPublished = false;
let mapCatalog = [];
let bootGeneration = 0;
let armedAbilitySlot = null;
let castReticlePoint = null;
let activeGeneralUnitRoster = [];
let renderMode = "2d";
let render3DAdapter = null;
let render3DAttempted = false;
let combatFx = [];
let debrisFx = [];
let ruinFx = [];
let scorchMarks = [];
let cameraKick = { x: 0, y: 0 };
let atmosphereState = null;
let spawnedRuinByUnit = new Set();
let manualStepActive = false;
const commandThemeClasses = listSkinThemes().map((theme) => `theme-${theme.id}`);
const MAX_COMBAT_FX = 320;
const MAX_SCORCH_MARKS = 120;
const MAX_DEBRIS_FX = 360;
const MAX_RUIN_FX = 18;

const runtimeQuery = new URLSearchParams(window.location.search);
if (runtimeQuery.get("renderer") === "3d") {
  renderMode = "3d";
}

const GENERAL_ACCENT_PROFILE = Object.freeze({
  bulwark_marshal: { accent: "#dcb574", deep: "#8f6230", sheen: "rgba(236, 204, 145, 0.35)" },
  sky_bastion: { accent: "#8ec6ff", deep: "#456fa3", sheen: "rgba(161, 213, 255, 0.34)" },
  ghost_artillery: { accent: "#a0afd1", deep: "#59688b", sheen: "rgba(186, 199, 230, 0.32)" },
  sand_wraith: { accent: "#d6b373", deep: "#88532e", sheen: "rgba(228, 194, 140, 0.32)" },
  raptor_queen: { accent: "#f1bc76", deep: "#9a5f2e", sheen: "rgba(255, 198, 126, 0.34)" },
  scrap_khan: { accent: "#c7a87f", deep: "#7c5530", sheen: "rgba(225, 186, 140, 0.3)" },
  prism_matriarch: { accent: "#f6b38d", deep: "#965131", sheen: "rgba(255, 191, 151, 0.34)" },
  molten_fist: { accent: "#ff986d", deep: "#8a3f24", sheen: "rgba(255, 170, 130, 0.35)" },
  drone_savant: { accent: "#9fd2ff", deep: "#47709f", sheen: "rgba(165, 214, 255, 0.32)" },
  aegis_spear: { accent: "#cfe9ff", deep: "#5b7fa3", sheen: "rgba(221, 243, 255, 0.32)" },
  whiteout_wing: { accent: "#d8f2ff", deep: "#6a8ea7", sheen: "rgba(233, 248, 255, 0.33)" },
  black_signal: { accent: "#9fc3df", deep: "#4a6586", sheen: "rgba(175, 202, 227, 0.32)" },
});

async function callApi(path, body) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    throw new Error(`api_${res.status}`);
  }
  return res.json();
}

function fireAndForget(path, body) {
  callApi(path, body).catch(() => {});
}

function formatClock(seconds) {
  const s = Math.max(0, Math.floor(seconds));
  const mm = String(Math.floor(s / 60)).padStart(2, "0");
  const ss = String(s % 60).padStart(2, "0");
  return `${mm}:${ss}`;
}

function setStatus(text, kind = "info") {
  statusEl.textContent = text;
  statusEl.classList.remove("win", "loss");
  if (kind === "win") statusEl.classList.add("win");
  if (kind === "loss") statusEl.classList.add("loss");
}

function applyRenderModeUi() {
  if (battlefieldStage) {
    battlefieldStage.classList.toggle("render3d", renderMode === "3d");
  }
  if (toggleRendererBtn) {
    toggleRendererBtn.textContent = renderMode === "3d" ? "2D Render" : "3D Render";
  }
}

async function ensureRender3D() {
  if (render3DAdapter?.ok) return true;
  if (render3DAttempted && !render3DAdapter?.ok) return false;
  render3DAttempted = true;
  if (!canvas3D) return false;

  let adapter;
  try {
    adapter = await createRender3D(canvas3D);
  } catch (error) {
    adapter = {
      ok: false,
      reason: "renderer_init_failed",
      error,
    };
  }
  render3DAdapter = adapter;
  if (!adapter?.ok) {
    setStatus("3D renderer unavailable. Staying on tactical 2D.", "loss");
    renderMode = "2d";
    applyRenderModeUi();
    return false;
  }
  if (typeof adapter.resize === "function") {
    adapter.resize();
  }
  return true;
}

function abilityReasonLabel(reason) {
  switch (reason) {
    case "cooldown":
      return "Cooling down";
    case "insufficient_energy":
      return "Insufficient energy";
    case "target_pos_required":
      return "Target required";
    case "target_unit_required":
      return "Unit target required";
    case "invalid_slot":
      return "Invalid slot";
    default:
      return "Unavailable";
  }
}

function keyLabelForSlot(slot) {
  return slot === "activeA" ? "Q" : "E";
}

function clearAbilityTargeting() {
  armedAbilitySlot = null;
  castReticlePoint = null;
  canvas.classList.remove("targeting");
  if (abilityABtn) abilityABtn.classList.remove("armed");
  if (abilityBBtn) abilityBBtn.classList.remove("armed");
}

function armAbilityTargeting(slot) {
  if (!simulation || simulation.state.winner) return;
  const check = simulation.canCastPlayerAbility(slot, null, null, { ignoreTargetCheck: true });
  if (!check.ok) {
    setStatus(`Ability unavailable: ${abilityReasonLabel(check.reason)}`, "loss");
    return;
  }

  armedAbilitySlot = slot;
  castReticlePoint = null;
  canvas.classList.add("targeting");
  if (abilityABtn) abilityABtn.classList.toggle("armed", slot === "activeA");
  if (abilityBBtn) abilityBBtn.classList.toggle("armed", slot === "activeB");
  setStatus(`${keyLabelForSlot(slot)} armed. Click battlefield or minimap to cast.`);
}

function castArmedAbilityAt(point) {
  if (!simulation || !armedAbilitySlot) return false;
  const result = simulation.castPlayerAbility(armedAbilitySlot, point, null);
  if (!result.ok) {
    setStatus(`Ability unavailable: ${abilityReasonLabel(result.reason)}`, "loss");
    clearAbilityTargeting();
    return false;
  }

  publishAction("power_cast");
  fireAndForget("/v2/match/power-cast", {
    matchId: simulation.state.matchId,
    playerId: "local_player",
    mode: simulation.state.mode,
    generalId: simulation.state.generalLoadout.teamA,
    slot: result.slot,
    abilityId: result.abilityId,
    targetPos: result.targetPos,
    clientTick: simulation.state.tick,
  });
  clearAbilityTargeting();
  return true;
}

function syncModeChips(mode) {
  for (const chip of modeChips) {
    chip.classList.toggle("active", chip.dataset.mode === mode);
  }
}

function mapMetaById(mapId) {
  return mapCatalog.find((meta) => meta.mapId === mapId) || null;
}

function syncMapSelect(mode, preferredMapId = null, preferredSize = "any") {
  const supported = mapCatalog.filter(
    (meta) => mapSupportsMode(meta, mode) && mapSupportsSize(meta, preferredSize)
  );
  mapSelect.innerHTML = "";

  if (supported.length === 0) {
    const crossSize = mapCatalog.filter((meta) => mapSupportsMode(meta, mode));
    if (crossSize.length === 0) {
      const fallbackOption = document.createElement("option");
      fallbackOption.value = "";
      fallbackOption.textContent = "Fallback: Frontline Crucible";
      mapSelect.appendChild(fallbackOption);
      mapSelect.disabled = true;
      return;
    }

    const fallbackOption = document.createElement("option");
    fallbackOption.value = "";
    fallbackOption.textContent = "No maps in this size bucket";
    mapSelect.appendChild(fallbackOption);
    mapSelect.disabled = true;
    return;
  }

  mapSelect.disabled = false;

  for (const meta of supported) {
    const option = document.createElement("option");
    option.value = meta.mapId;
    option.textContent = meta.name;
    mapSelect.appendChild(option);
  }

  let selectedMapId = preferredMapId;
  if (!supported.some((meta) => meta.mapId === selectedMapId)) {
    const selectedMeta = chooseMapForMode(mapCatalog, mode, preferredMapId, preferredSize);
    selectedMapId = selectedMeta?.mapId || supported[0].mapId;
  }

  mapSelect.value = selectedMapId;
}

function updateMapDescription(mode = modeSelect.value) {
  const requestedSize = mapSizeSelect?.value || "any";
  const hasModeMaps = mapCatalog.some((meta) => mapSupportsMode(meta, mode));
  const hasSizedModeMaps = mapCatalog.some(
    (meta) => mapSupportsMode(meta, mode) && mapSupportsSize(meta, requestedSize)
  );
  const meta = mapMetaById(mapSelect.value);
  if (!meta && hasModeMaps && !hasSizedModeMaps) {
    mapDescription.textContent = `No ${requestedSize} maps for ${mode}. Match setup will fallback to any-size map.`;
    return;
  }
  if (!meta) {
    mapDescription.textContent = "Map catalog unavailable. Falling back to local prototype map.";
    return;
  }
  mapDescription.textContent = `${meta.name} | ${meta.size.toUpperCase()} | ${meta.supportedModes.join(" / ")} | ${meta.summary}`;
}

async function loadMapCatalog() {
  try {
    mapCatalog = await listMapCatalog();
  } catch {
    mapCatalog = [];
  }

  syncMapSelect(modeSelect.value, mapSelect.value, mapSizeSelect?.value || "any");
  updateMapDescription(modeSelect.value);
}

function pointOnCanvas(event) {
  const rect = canvas.getBoundingClientRect();
  const scaleX = canvas.width / rect.width;
  const scaleY = canvas.height / rect.height;
  return {
    x: (event.clientX - rect.left) * scaleX,
    y: (event.clientY - rect.top) * scaleY,
  };
}

function pointOnMiniMap(event, state) {
  if (!miniMapCanvas || !state) {
    return { x: 0, y: 0 };
  }
  const rect = miniMapCanvas.getBoundingClientRect();
  const px = (event.clientX - rect.left) / rect.width;
  const py = (event.clientY - rect.top) / rect.height;
  return {
    x: Math.max(0, Math.min(state.map.width, px * state.map.width)),
    y: Math.max(0, Math.min(state.map.height, py * state.map.height)),
  };
}

function fillSkinOptions() {
  const themes = listSkinThemes();

  function hydrate(select, selectedTheme) {
    select.innerHTML = "";
    for (const theme of themes) {
      const option = document.createElement("option");
      option.value = theme.id;
      option.textContent = theme.label;
      option.title = theme.description;
      if (theme.id === selectedTheme) {
        option.selected = true;
      }
      select.appendChild(option);
    }
  }

  hydrate(skinASelect, DEFAULT_SKIN_THEMES.teamA);
  hydrate(skinBSelect, DEFAULT_SKIN_THEMES.teamB);
  syncCommandTheme(DEFAULT_SKIN_THEMES.teamA);
}

function fillFactionOptions() {
  const factions = listFactions();

  function hydrate(select, selectedFaction) {
    select.innerHTML = "";
    for (const faction of factions) {
      const option = document.createElement("option");
      option.value = faction.id;
      option.textContent = faction.label;
      option.title = faction.description;
      if (faction.id === selectedFaction) {
        option.selected = true;
      }
      select.appendChild(option);
    }
  }

  const defaults = normalizeFactionLoadout({});
  hydrate(factionASelect, defaults.teamA);
  hydrate(factionBSelect, defaults.teamB);
  syncFactionCards(defaults.teamA);
  syncGeneralOptions({
    teamA: defaults.teamA,
    teamB: defaults.teamB,
  });
}

function syncFactionCards(teamAFactionId) {
  if (workerCardLabel) workerCardLabel.textContent = factionUnitName(teamAFactionId, "worker");
  if (rifleCardLabel) rifleCardLabel.textContent = factionUnitName(teamAFactionId, "rifle");
  if (tankCardLabel) tankCardLabel.textContent = factionUnitName(teamAFactionId, "tank");
}

function hydrateGeneralSelect(select, factionId, selectedGeneral = null) {
  if (!select) return;
  const pool = generalsForFaction(factionId);
  select.innerHTML = "";
  for (const general of pool) {
    const option = document.createElement("option");
    option.value = general.id;
    option.textContent = `${general.name} · ${general.specialization}`;
    option.title = general.summary;
    if (selectedGeneral && selectedGeneral === general.id) {
      option.selected = true;
    }
    select.appendChild(option);
  }
}

function syncGeneralPrimer(generalLoadout, factionLoadout) {
  if (!generalPrimer) return;
  const teamAGeneral = generalsForFaction(factionLoadout.teamA).find((g) => g.id === generalLoadout.teamA);
  const teamBGeneral = generalsForFaction(factionLoadout.teamB).find((g) => g.id === generalLoadout.teamB);
  if (!teamAGeneral || !teamBGeneral) return;
  const baseText = `Team A: ${teamAGeneral.name} (${teamAGeneral.specialization}) vs Team B: ${teamBGeneral.name} (${teamBGeneral.specialization}).`;
  generalPrimer.dataset.baseText = baseText;
  generalPrimer.textContent = baseText;
}

function classifyGeneralUnitClass(unit) {
  const id = String(unit?.id || "");
  const role = String(unit?.role || "");
  if (/vtol|gunship|bomber|fighter|rotorcraft|drone|air/.test(id) || /air/.test(role)) {
    return "air";
  }
  if (/mortar|howitzer|battery|rocket|siege|platform|artillery/.test(id) || /siege|indirect/.test(role)) {
    return "artillery";
  }
  if (/buggy|bike|technical|truck|apc|ifv|sled|raider|harass/.test(id) || /raider|harass|recon/.test(role)) {
    return "raider";
  }
  if (/juggernaut|colossus|carrier|walker|tank|crawler|forge|heavy/.test(id) || /heavy|armor|assault/.test(role)) {
    return "heavy";
  }
  return "support";
}

function syncGeneralIdentity(factionId, generalId) {
  if (!commandSidebar) return;
  const profile = GENERAL_ACCENT_PROFILE[generalId] || {
    accent: "#a4d4ff",
    deep: "#4878b3",
    sheen: "rgba(167, 211, 255, 0.28)",
  };
  commandSidebar.dataset.faction = factionId || "";
  commandSidebar.dataset.general = generalId || "";
  commandSidebar.style.setProperty("--general-accent", profile.accent);
  commandSidebar.style.setProperty("--general-accent-deep", profile.deep);
  commandSidebar.style.setProperty("--general-sheen", profile.sheen);
  commandSidebar.style.setProperty("--general-mark", "rgba(236, 247, 255, 0.86)");

  const general = generalsForFaction(factionId).find((item) => item.id === generalId);
  if (generalSignature) {
    generalSignature.textContent = general
      ? `${general.name} // ${general.specialization}`
      : "Commander profile loading...";
  }
}

function syncGeneralUnitCards(teamAGeneralId) {
  const roster = generalUnitRoster(teamAGeneralId);
  activeGeneralUnitRoster = roster;
  const hotkeys = ["Z", "X", "C", "V"];

  const cards = [
    { btn: generalUnitBtn1, label: generalUnitLabel1, meta: generalUnitMeta1, index: 0 },
    { btn: generalUnitBtn2, label: generalUnitLabel2, meta: generalUnitMeta2, index: 1 },
    { btn: generalUnitBtn3, label: generalUnitLabel3, meta: generalUnitMeta3, index: 2 },
    { btn: generalUnitBtn4, label: generalUnitLabel4, meta: generalUnitMeta4, index: 3 },
  ];

  for (const card of cards) {
    if (!card.btn || !card.label || !card.meta) continue;
    const unit = roster[card.index];
    if (!unit) {
      card.label.textContent = "General Unit";
      card.meta.textContent = "Unavailable";
      card.btn.disabled = true;
      card.btn.dataset.unitClass = "support";
      card.btn.dataset.unitId = "";
      continue;
    }
    card.label.textContent = unit.label;
    card.meta.textContent = `${hotkeys[card.index]} · ${unit.cost} · ${unit.buildTime.toFixed(1)}s`;
    card.btn.disabled = false;
    card.btn.dataset.unitClass = classifyGeneralUnitClass(unit);
    card.btn.dataset.unitId = unit.id;
  }

  if (generalPrimer) {
    const baseText = generalPrimer.dataset.baseText || generalPrimer.textContent || "";
    generalPrimer.textContent = baseText;
  }
}

function queueGeneralUnitByIndex(index) {
  if (!simulation) return false;
  const unit = activeGeneralUnitRoster[index];
  if (!unit) {
    setStatus("General unit unavailable for this commander.", "loss");
    return false;
  }
  simulation.queueProductionForPlayer(unit.id);
  publishAction("produce_general");
  return true;
}

function syncGeneralOptions(factionLoadout) {
  const normalizedFactionLoadout = normalizeFactionLoadout(factionLoadout);
  const normalizedGeneral = normalizeGeneralLoadout(
    {
      teamA: generalASelect ? generalASelect.value : null,
      teamB: generalBSelect ? generalBSelect.value : null,
    },
    normalizedFactionLoadout
  );
  hydrateGeneralSelect(generalASelect, normalizedFactionLoadout.teamA, normalizedGeneral.teamA);
  hydrateGeneralSelect(generalBSelect, normalizedFactionLoadout.teamB, normalizedGeneral.teamB);
  syncGeneralPrimer(normalizedGeneral, normalizedFactionLoadout);
  syncGeneralUnitCards(normalizedGeneral.teamA);
  syncGeneralIdentity(normalizedFactionLoadout.teamA, normalizedGeneral.teamA);
}

function syncCommandTheme(themeId) {
  if (!commandSidebar) return;
  const normalizedThemeId = normalizeSkinThemes({
    teamA: themeId,
    teamB: themeId,
  }).teamA;
  commandSidebar.classList.remove(...commandThemeClasses);
  commandSidebar.classList.add(`theme-${normalizedThemeId}`);
  if (factionSigil) {
    factionSigil.title = `${skinThemeLabel(normalizedThemeId)} command set`;
  }
}

function pseudoRandom(index, seed) {
  const value = Math.sin(index * 12.9898 + seed * 78.233) * 43758.5453;
  return value - Math.floor(value);
}

function teamFxColor(teamId) {
  if (teamId === "teamA") {
    return {
      core: "110, 214, 255",
      flare: "177, 239, 255",
      scorch: "24, 36, 48",
    };
  }
  return {
    core: "255, 143, 96",
    flare: "255, 212, 156",
    scorch: "42, 24, 19",
  };
}

function mapSeedFromId(mapId = "") {
  let seed = 2166136261;
  for (let i = 0; i < mapId.length; i += 1) {
    seed ^= mapId.charCodeAt(i);
    seed += (seed << 1) + (seed << 4) + (seed << 7) + (seed << 8) + (seed << 24);
  }
  return seed >>> 0;
}

function atmosphereProfile(map) {
  const id = String(map?.terrainTheme?.id || map?.mapId || "").toLowerCase();
  const width = Number(map?.width || 1200);
  const height = Number(map?.height || 720);
  const scale = Math.max(0.72, Math.min(1.4, (width * height) / (1200 * 720)));

  if (/winter|frost|helion|avalanche/.test(id)) {
    return {
      kind: "snow",
      density: Math.round(56 * scale),
      color: "224, 239, 255",
      speedMin: 8,
      speedMax: 20,
      drift: 9,
      sizeMin: 1.1,
      sizeMax: 2.8,
      alphaMin: 0.16,
      alphaMax: 0.42,
    };
  }

  if (/vesper|ember|basalt|obsidian|storm|cinder/.test(id)) {
    return {
      kind: "ash",
      density: Math.round(64 * scale),
      color: "255, 187, 136",
      speedMin: 12,
      speedMax: 28,
      drift: 14,
      sizeMin: 1.2,
      sizeMax: 3.2,
      alphaMin: 0.12,
      alphaMax: 0.32,
    };
  }

  if (/sable|dune|canyon|sunstorm|red_rock|desert/.test(id)) {
    return {
      kind: "dust",
      density: Math.round(46 * scale),
      color: "229, 193, 146",
      speedMin: 16,
      speedMax: 38,
      drift: 18,
      sizeMin: 1.4,
      sizeMax: 3.6,
      alphaMin: 0.1,
      alphaMax: 0.24,
    };
  }

  if (/river|fjord|blackwater|delta/.test(id)) {
    return {
      kind: "mist",
      density: Math.round(42 * scale),
      color: "191, 227, 255",
      speedMin: 8,
      speedMax: 20,
      drift: 8,
      sizeMin: 1.8,
      sizeMax: 4.4,
      alphaMin: 0.08,
      alphaMax: 0.2,
    };
  }

  return {
    kind: "haze",
    density: Math.round(38 * scale),
    color: "204, 223, 244",
    speedMin: 9,
    speedMax: 19,
    drift: 7,
    sizeMin: 1.2,
    sizeMax: 3.4,
    alphaMin: 0.08,
    alphaMax: 0.2,
  };
}

function ensureAtmosphereState(map) {
  if (!map) return;
  if (atmosphereState && atmosphereState.mapId === map.mapId) return;

  const profile = atmosphereProfile(map);
  const seed = mapSeedFromId(map.mapId);
  const particles = [];
  for (let i = 0; i < profile.density; i += 1) {
    const t = pseudoRandom(i * 11 + 3, seed);
    const u = pseudoRandom(i * 13 + 7, seed);
    const w = pseudoRandom(i * 17 + 5, seed);
    const q = pseudoRandom(i * 19 + 9, seed);
    particles.push({
      x: t * map.width,
      y: u * map.height,
      speed: profile.speedMin + w * (profile.speedMax - profile.speedMin),
      driftScale: 0.6 + q * 0.9,
      size: profile.sizeMin + t * (profile.sizeMax - profile.sizeMin),
      alpha: profile.alphaMin + u * (profile.alphaMax - profile.alphaMin),
      phase: q * Math.PI * 2,
    });
  }

  atmosphereState = {
    mapId: map.mapId,
    profile,
    particles,
  };
}

function updateAtmosphere(state, dt) {
  if (!state?.map) return;
  ensureAtmosphereState(state.map);
  if (!atmosphereState) return;

  const { profile, particles } = atmosphereState;
  const width = state.map.width;
  const height = state.map.height;
  const t = state.time;

  for (const particle of particles) {
    const drift = Math.sin(t * 0.68 + particle.phase) * profile.drift * particle.driftScale;
    if (profile.kind === "dust") {
      particle.x += particle.speed * dt;
      particle.y += drift * dt * 0.55;
    } else if (profile.kind === "ash") {
      particle.y += particle.speed * dt;
      particle.x += drift * dt * 0.72;
    } else if (profile.kind === "mist") {
      particle.x += particle.speed * dt * 0.55;
      particle.y += drift * dt * 0.25;
    } else {
      particle.y += particle.speed * dt;
      particle.x += drift * dt * 0.45;
    }

    if (particle.x > width + 12) particle.x = -12;
    if (particle.x < -12) particle.x = width + 12;
    if (particle.y > height + 12) particle.y = -12;
    if (particle.y < -12) particle.y = height + 12;
  }
}

function pushCombatFx(entry) {
  combatFx.push(entry);
  if (combatFx.length > MAX_COMBAT_FX) {
    combatFx.splice(0, combatFx.length - MAX_COMBAT_FX);
  }
}

function pushDebrisFx(entry) {
  debrisFx.push(entry);
  if (debrisFx.length > MAX_DEBRIS_FX) {
    debrisFx.splice(0, debrisFx.length - MAX_DEBRIS_FX);
  }
}

function spawnDebrisBurst(x, y, now, teamId, magnitude = 1) {
  const palette = teamFxColor(teamId);
  const count = Math.max(5, Math.round(8 * magnitude));
  for (let i = 0; i < count; i += 1) {
    const angle = Math.random() * Math.PI * 2;
    const speed = (36 + Math.random() * 90) * (0.75 + magnitude * 0.45);
    const size = 2 + Math.random() * (4 + magnitude * 2.2);
    const life = 0.35 + Math.random() * (0.4 + magnitude * 0.2);
    pushDebrisFx({
      x,
      y,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed - (18 + Math.random() * 28),
      size,
      rot: Math.random() * Math.PI * 2,
      rotVel: (Math.random() * 5 - 2.5) * (1 + magnitude * 0.3),
      tint: Math.random() > 0.55 ? palette.core : palette.flare,
      smoke: Math.random() > 0.68,
      createdAt: now,
      expiresAt: now + life,
    });
  }
}

function pushRuinFx(entry) {
  ruinFx.push(entry);
  if (ruinFx.length > MAX_RUIN_FX) {
    ruinFx.splice(0, ruinFx.length - MAX_RUIN_FX);
  }
}

function spawnHqRuin(unit, now) {
  const palette = teamFxColor(unit.teamId);
  const shards = [];
  const shardCount = 10;
  for (let i = 0; i < shardCount; i += 1) {
    const angle = (Math.PI * 2 * i) / shardCount + Math.random() * 0.45;
    const radius = 7 + Math.random() * 18;
    shards.push({
      x: unit.x + Math.cos(angle) * radius,
      y: unit.y + Math.sin(angle) * radius * 0.72,
      w: 6 + Math.random() * 8,
      h: 2.4 + Math.random() * 3.8,
      rot: angle + (Math.random() * 0.8 - 0.4),
    });
  }
  pushRuinFx({
    id: `ruin_${unit.id}`,
    teamId: unit.teamId,
    x: unit.x,
    y: unit.y,
    createdAt: now,
    expiresAt: now + 180,
    coreRgb: palette.core,
    shards,
    smokeSeed: Math.random() * Math.PI * 2,
  });
  spawnDebrisBurst(unit.x, unit.y, now, unit.teamId, 3.2);
  addScorchMark(unit.x, unit.y, 28, now, palette.scorch);
}

function syncRuinSpawns(state) {
  const now = state?.time || 0;
  for (const unit of state.units || []) {
    if (unit.unitId !== "hq" || unit.hp > 0) continue;
    if (spawnedRuinByUnit.has(unit.id)) continue;
    spawnedRuinByUnit.add(unit.id);
    spawnHqRuin(unit, now);
  }
}

function addScorchMark(x, y, radius, now, tint = "22, 28, 36") {
  scorchMarks.push({
    x,
    y,
    radius: Math.max(6, radius),
    createdAt: now,
    expiresAt: now + 26,
    tint,
  });
  if (scorchMarks.length > MAX_SCORCH_MARKS) {
    scorchMarks.splice(0, scorchMarks.length - MAX_SCORCH_MARKS);
  }
}

function kickCamera(magnitude) {
  const kick = Math.max(0, magnitude);
  cameraKick.x += (Math.random() * 2 - 1) * kick;
  cameraKick.y += (Math.random() * 2 - 1) * kick;
}

function updateVisualFx(state, dt) {
  const now = state?.time || 0;
  for (const part of debrisFx) {
    part.x += part.vx * dt;
    part.y += part.vy * dt;
    part.vx *= Math.pow(0.22, dt * 0.8);
    part.vy += 120 * dt;
    part.rot += part.rotVel * dt;
  }

  combatFx = combatFx.filter((fx) => fx.expiresAt > now);
  debrisFx = debrisFx.filter((fx) => fx.expiresAt > now);
  ruinFx = ruinFx.filter((fx) => fx.expiresAt > now);
  scorchMarks = scorchMarks.filter((mark) => mark.expiresAt > now);

  const decay = Math.pow(0.12, dt * 2.3);
  cameraKick.x *= decay;
  cameraKick.y *= decay;
  if (Math.abs(cameraKick.x) < 0.08) cameraKick.x = 0;
  if (Math.abs(cameraKick.y) < 0.08) cameraKick.y = 0;
}

function drawTerrain(state) {
  const map = state.map;
  const theme = map.terrainTheme || {};
  const baseGradient = Array.isArray(theme.baseGradient)
    ? theme.baseGradient
    : ["#35513d", "#2a4535", "#1f3429"];

  const grad = ctx.createLinearGradient(0, 0, map.width, map.height);
  grad.addColorStop(0, baseGradient[0] || "#35513d");
  grad.addColorStop(0.5, baseGradient[1] || "#2a4535");
  grad.addColorStop(1, baseGradient[2] || "#1f3429");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, map.width, map.height);

  if (Array.isArray(map.scrubPatches) && map.scrubPatches.length > 0) {
    ctx.fillStyle = theme.decalColor || "rgba(20, 29, 22, 0.2)";
    for (const patch of map.scrubPatches) {
      ctx.beginPath();
      ctx.ellipse(
        patch.x,
        patch.y,
        patch.rx,
        patch.ry,
        0,
        0,
        Math.PI * 2
      );
      ctx.fill();
    }
  }

  if (Array.isArray(map.waterBodies) && map.waterBodies.length > 0) {
    for (const water of map.waterBodies) {
      ctx.save();
      ctx.translate(water.x + water.w / 2, water.y + water.h / 2);
      ctx.rotate(water.rotation || 0);

      const waterGrad = ctx.createLinearGradient(0, -water.h / 2, 0, water.h / 2);
      waterGrad.addColorStop(0, theme.waterEdge || "rgba(191, 229, 247, 0.28)");
      waterGrad.addColorStop(0.35, theme.waterColor || "rgba(79, 132, 166, 0.36)");
      waterGrad.addColorStop(1, "rgba(8, 18, 31, 0.22)");
      ctx.fillStyle = waterGrad;
      ctx.fillRect(-water.w / 2, -water.h / 2, water.w, water.h);

      ctx.strokeStyle = theme.waterEdge || "rgba(191, 229, 247, 0.28)";
      ctx.lineWidth = 1.2;
      ctx.strokeRect(-water.w / 2 + 0.5, -water.h / 2 + 0.5, water.w - 1, water.h - 1);
      ctx.restore();
    }
  }

  const mapSeed = map.mapId ? map.mapId.length * 97 : 137;
  const patchCount = Math.max(26, Math.floor((map.width * map.height) / 26000));
  for (let i = 0; i < patchCount; i += 1) {
    const px = pseudoRandom(i * 3 + 1, mapSeed) * map.width;
    const py = pseudoRandom(i * 3 + 2, mapSeed) * map.height;
    const rx = 12 + pseudoRandom(i * 3 + 3, mapSeed) * 36;
    const ry = 8 + pseudoRandom(i * 3 + 4, mapSeed) * 24;
    const alpha = 0.06 + pseudoRandom(i * 3 + 5, mapSeed) * 0.08;
    ctx.fillStyle = `rgba(21, 28, 20, ${alpha.toFixed(3)})`;
    ctx.beginPath();
    ctx.ellipse(px, py, rx, ry, pseudoRandom(i * 7 + 1, mapSeed) * Math.PI, 0, Math.PI * 2);
    ctx.fill();
  }

  ctx.strokeStyle = theme.gridColor || "rgba(255, 255, 255, 0.05)";
  ctx.lineWidth = 1;
  for (let x = 0; x <= map.width; x += 80) {
    ctx.beginPath();
    ctx.moveTo(x + 0.5, 0);
    ctx.lineTo(x + 0.5, map.height);
    ctx.stroke();
  }
  for (let y = 0; y <= map.height; y += 80) {
    ctx.beginPath();
    ctx.moveTo(0, y + 0.5);
    ctx.lineTo(map.width, y + 0.5);
    ctx.stroke();
  }

  for (const obstacle of map.obstacles) {
    const obstaclePalette = Array.isArray(theme.obstacleGradient)
      ? theme.obstacleGradient
      : ["#3c474d", "#2b3338"];
    const rockGrad = ctx.createLinearGradient(
      obstacle.x,
      obstacle.y,
      obstacle.x + obstacle.w,
      obstacle.y + obstacle.h
    );
    rockGrad.addColorStop(0, obstaclePalette[0] || "#3c474d");
    rockGrad.addColorStop(1, obstaclePalette[1] || "#2b3338");
    ctx.fillStyle = rockGrad;
    ctx.fillRect(obstacle.x, obstacle.y, obstacle.w, obstacle.h);
    ctx.strokeStyle = "rgba(192, 225, 232, 0.2)";
    ctx.strokeRect(obstacle.x + 0.5, obstacle.y + 0.5, obstacle.w - 1, obstacle.h - 1);
  }
}

function drawAmbientProps(state) {
  const props = state?.map?.ambiance?.props;
  if (!Array.isArray(props) || props.length === 0) return;

  for (const prop of props) {
    const scale = Math.max(0.5, Number(prop.scale || 1));
    const alpha = Math.max(0.06, Math.min(0.55, Number(prop.alpha || 0.2)));
    const type = String(prop.type || "scrub");
    ctx.save();
    ctx.translate(prop.x, prop.y);
    ctx.rotate(Number(prop.rot || 0));
    ctx.globalAlpha = alpha;

    if (type === "tree" || type === "wet_tree" || type === "frost_tree") {
      const trunk = type === "frost_tree" ? "rgba(184, 210, 232, 0.44)" : "rgba(72, 56, 40, 0.45)";
      const leaves = type === "wet_tree" ? "rgba(78, 120, 93, 0.34)" : type === "frost_tree" ? "rgba(219, 236, 255, 0.3)" : "rgba(92, 122, 80, 0.34)";
      ctx.fillStyle = trunk;
      ctx.fillRect(-1.4 * scale, -8 * scale, 2.8 * scale, 16 * scale);
      ctx.fillStyle = leaves;
      ctx.beginPath();
      ctx.ellipse(0, -8 * scale, 8.4 * scale, 6.1 * scale, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      continue;
    }

    if (type === "dune_rock" || type === "boulder" || type === "basalt_spire" || type === "ice_spire") {
      const rockColor = type === "ice_spire"
        ? "rgba(197, 223, 248, 0.38)"
        : type === "basalt_spire"
          ? "rgba(87, 72, 66, 0.42)"
          : "rgba(95, 88, 77, 0.34)";
      ctx.fillStyle = rockColor;
      ctx.beginPath();
      ctx.moveTo(-6.5 * scale, 4 * scale);
      ctx.lineTo(-3.2 * scale, -7.6 * scale);
      ctx.lineTo(4.8 * scale, -5.1 * scale);
      ctx.lineTo(7.4 * scale, 4.1 * scale);
      ctx.lineTo(-1.2 * scale, 8 * scale);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
      continue;
    }

    if (type === "pipe_stack" || type === "pipe_stub") {
      ctx.fillStyle = "rgba(106, 127, 150, 0.34)";
      ctx.fillRect(-7 * scale, -3 * scale, 14 * scale, 6 * scale);
      ctx.fillRect(-2 * scale, -8 * scale, 4 * scale, 16 * scale);
      ctx.restore();
      continue;
    }

    if (type === "crate_cluster" || type === "sand_drum") {
      ctx.fillStyle = "rgba(132, 110, 78, 0.35)";
      ctx.fillRect(-6 * scale, -4 * scale, 5 * scale, 5 * scale);
      ctx.fillRect(1 * scale, -3 * scale, 5 * scale, 5 * scale);
      ctx.fillRect(-2 * scale, 1 * scale, 4 * scale, 4 * scale);
      ctx.restore();
      continue;
    }

    if (type === "radar_pole" || type === "antenna_stub") {
      ctx.strokeStyle = "rgba(176, 201, 226, 0.38)";
      ctx.lineWidth = Math.max(1, 1.2 * scale);
      ctx.beginPath();
      ctx.moveTo(0, 7 * scale);
      ctx.lineTo(0, -9 * scale);
      ctx.moveTo(-4 * scale, -4 * scale);
      ctx.lineTo(4 * scale, -4 * scale);
      ctx.stroke();
      ctx.restore();
      continue;
    }

    if (type === "lava_vent") {
      ctx.fillStyle = "rgba(66, 40, 28, 0.45)";
      ctx.beginPath();
      ctx.ellipse(0, 0, 7 * scale, 4.2 * scale, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "rgba(255, 151, 92, 0.3)";
      ctx.beginPath();
      ctx.ellipse(0, -0.4 * scale, 3.2 * scale, 2 * scale, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      continue;
    }

    // Default scrub / wreck panel / ash scrub.
    ctx.fillStyle = type === "wreck_panel" ? "rgba(92, 112, 136, 0.34)" : "rgba(63, 83, 62, 0.25)";
    ctx.beginPath();
    ctx.ellipse(0, 0, 7.2 * scale, 3.6 * scale, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }
}

function drawAtmosphere(state) {
  if (!atmosphereState || atmosphereState.mapId !== state.map.mapId) return;
  const profile = atmosphereState.profile;
  for (const particle of atmosphereState.particles) {
    const pulse = 0.88 + Math.sin(state.time * 1.4 + particle.phase) * 0.12;
    const alpha = Math.max(0, particle.alpha * pulse);
    ctx.fillStyle = `rgba(${profile.color}, ${alpha.toFixed(3)})`;
    if (profile.kind === "dust") {
      ctx.beginPath();
      ctx.ellipse(particle.x, particle.y, particle.size * 1.8, particle.size * 0.9, particle.phase, 0, Math.PI * 2);
      ctx.fill();
      continue;
    }
    if (profile.kind === "mist") {
      ctx.beginPath();
      ctx.ellipse(particle.x, particle.y, particle.size * 2.2, particle.size * 1.3, 0, 0, Math.PI * 2);
      ctx.fill();
      continue;
    }
    if (profile.kind === "ash") {
      ctx.beginPath();
      ctx.rect(particle.x - particle.size * 0.3, particle.y - particle.size * 0.3, particle.size * 0.6, particle.size * 0.6);
      ctx.fill();
      continue;
    }
    ctx.beginPath();
    ctx.arc(particle.x, particle.y, particle.size * 0.55, 0, Math.PI * 2);
    ctx.fill();
  }
}

function objectiveTint(owner) {
  if (owner === "teamA") return "rgba(58, 206, 191, 0.35)";
  if (owner === "teamB") return "rgba(242, 126, 94, 0.35)";
  return "rgba(220, 230, 238, 0.17)";
}

function drawObjectives(state) {
  for (const objective of state.map.objectiveNodes) {
    ctx.beginPath();
    ctx.arc(objective.x, objective.y, objective.radius, 0, Math.PI * 2);
    ctx.fillStyle = objectiveTint(objective.owner);
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = objective.owner === "teamA" ? "#54f0dd" : objective.owner === "teamB" ? "#ff8b70" : "#d0e0e6";
    ctx.stroke();

    const progressA = Math.max(0, Math.min(1, objective.progressA / 100));
    const progressB = Math.max(0, Math.min(1, objective.progressB / 100));

    if (progressA > 0) {
      ctx.beginPath();
      ctx.strokeStyle = "#54f0dd";
      ctx.lineWidth = 4;
      ctx.arc(objective.x, objective.y, objective.radius + 8, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * progressA);
      ctx.stroke();
    }

    if (progressB > 0) {
      ctx.beginPath();
      ctx.strokeStyle = "#ff8b70";
      ctx.lineWidth = 4;
      ctx.arc(objective.x, objective.y, objective.radius + 14, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * progressB);
      ctx.stroke();
    }
  }
}

function drawResources(state) {
  for (const node of state.map.resourceNodes) {
    const maxAmount = Math.max(1, node.maxAmount || 4200);
    const aliveRatio = Math.max(0, node.amount / maxAmount);
    ctx.beginPath();
    ctx.arc(node.x, node.y, node.radius, 0, Math.PI * 2);
    ctx.fillStyle = node.amount > 0 ? "rgba(238, 205, 99, 0.85)" : "rgba(100, 108, 110, 0.6)";
    ctx.fill();

    ctx.beginPath();
    ctx.arc(node.x, node.y, Math.max(3, node.radius * aliveRatio), 0, Math.PI * 2);
    ctx.fillStyle = node.amount > 0 ? "rgba(255, 244, 184, 0.9)" : "rgba(95, 105, 107, 0.5)";
    ctx.fill();

    ctx.fillStyle = "rgba(6, 12, 17, 0.85)";
    ctx.fillRect(node.x - 22, node.y + node.radius + 6, 44, 6);
    ctx.fillStyle = "#eecd63";
    ctx.fillRect(
      node.x - 22,
      node.y + node.radius + 6,
      44 * Math.max(0, Math.min(1, node.amount / maxAmount)),
      6
    );
  }
}

function drawScorchMarks(state) {
  if (scorchMarks.length === 0) return;
  for (const mark of scorchMarks) {
    const life = Math.max(0, mark.expiresAt - state.time);
    const ratio = Math.max(0, Math.min(1, life / 26));
    const alpha = (0.12 + ratio * 0.14).toFixed(3);
    const innerAlpha = (0.1 + ratio * 0.08).toFixed(3);

    ctx.save();
    ctx.fillStyle = `rgba(${mark.tint}, ${alpha})`;
    ctx.beginPath();
    ctx.ellipse(mark.x, mark.y, mark.radius * 1.05, mark.radius * 0.72, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = `rgba(8, 10, 14, ${innerAlpha})`;
    ctx.beginPath();
    ctx.ellipse(mark.x, mark.y, mark.radius * 0.5, mark.radius * 0.32, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }
}

function drawCombatFx(state) {
  if (combatFx.length === 0) return;

  for (const fx of combatFx) {
    const life = Math.max(0, fx.expiresAt - state.time);
    const duration = Math.max(0.01, fx.expiresAt - fx.createdAt);
    const t = 1 - life / duration;

    if (fx.type === "tracer") {
      const alpha = Math.max(0, 0.65 - t * 0.65);
      ctx.save();
      ctx.strokeStyle = `rgba(${fx.rgb}, ${alpha.toFixed(3)})`;
      ctx.lineWidth = fx.width;
      ctx.beginPath();
      ctx.moveTo(fx.x1, fx.y1);
      ctx.lineTo(fx.x2, fx.y2);
      ctx.stroke();
      ctx.restore();
      continue;
    }

    if (fx.type === "flash") {
      const radius = fx.radius * (1 + t * 0.55);
      const alpha = Math.max(0, 0.52 - t * 0.52);
      const grad = ctx.createRadialGradient(fx.x, fx.y, 0, fx.x, fx.y, radius);
      grad.addColorStop(0, `rgba(${fx.coreRgb}, ${Math.max(0, alpha * 1.2).toFixed(3)})`);
      grad.addColorStop(1, `rgba(${fx.flareRgb}, 0)`);
      ctx.save();
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(fx.x, fx.y, radius, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      continue;
    }

    if (fx.type === "impact" || fx.type === "explosion") {
      const burst = fx.type === "explosion";
      const maxRadius = burst ? fx.radius * 2.05 : fx.radius * 1.3;
      const ringRadius = fx.radius * (0.45 + t * (burst ? 1.6 : 1.0));
      const alpha = Math.max(0, burst ? 0.78 - t * 0.78 : 0.55 - t * 0.55);

      ctx.save();
      const grad = ctx.createRadialGradient(fx.x, fx.y, 0, fx.x, fx.y, maxRadius);
      grad.addColorStop(0, `rgba(${fx.coreRgb}, ${Math.max(0, alpha).toFixed(3)})`);
      grad.addColorStop(0.55, `rgba(${fx.flareRgb}, ${(alpha * 0.58).toFixed(3)})`);
      grad.addColorStop(1, "rgba(0, 0, 0, 0)");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(fx.x, fx.y, maxRadius, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = `rgba(${fx.coreRgb}, ${Math.max(0, alpha * 0.9).toFixed(3)})`;
      ctx.lineWidth = burst ? 2.7 : 1.9;
      ctx.beginPath();
      ctx.arc(fx.x, fx.y, ringRadius, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }
  }
}

function drawDebrisFx(state) {
  if (debrisFx.length === 0) return;
  for (const part of debrisFx) {
    const life = Math.max(0, part.expiresAt - state.time);
    const duration = Math.max(0.01, part.expiresAt - part.createdAt);
    const ratio = Math.max(0, Math.min(1, life / duration));
    const alpha = ratio * 0.9;

    ctx.save();
    ctx.translate(part.x, part.y);
    ctx.rotate(part.rot);
    ctx.fillStyle = `rgba(${part.tint}, ${alpha.toFixed(3)})`;
    ctx.fillRect(-part.size * 0.5, -part.size * 0.22, part.size, part.size * 0.44);

    if (part.smoke) {
      ctx.fillStyle = `rgba(21, 24, 29, ${(alpha * 0.45).toFixed(3)})`;
      ctx.beginPath();
      ctx.arc(0, 0, part.size * (0.46 + (1 - ratio) * 0.4), 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }
}

function drawRuinFx(state) {
  if (ruinFx.length === 0) return;
  for (const ruin of ruinFx) {
    const life = Math.max(0, ruin.expiresAt - state.time);
    const total = Math.max(0.01, ruin.expiresAt - ruin.createdAt);
    const age = 1 - life / total;
    const alpha = Math.max(0.16, 0.58 - age * 0.24);

    ctx.save();
    ctx.globalAlpha = alpha;

    ctx.fillStyle = "rgba(18, 14, 12, 0.46)";
    ctx.beginPath();
    ctx.ellipse(ruin.x, ruin.y + 8, 30, 14, 0, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = "rgba(64, 56, 52, 0.62)";
    ctx.fillRect(ruin.x - 21, ruin.y - 7, 42, 16);

    for (const shard of ruin.shards) {
      ctx.save();
      ctx.translate(shard.x, shard.y);
      ctx.rotate(shard.rot);
      ctx.fillStyle = "rgba(82, 92, 104, 0.66)";
      ctx.fillRect(-shard.w / 2, -shard.h / 2, shard.w, shard.h);
      ctx.restore();
    }

    const pulse = 0.75 + Math.sin(state.time * 3.2 + ruin.smokeSeed) * 0.25;
    ctx.fillStyle = `rgba(${ruin.coreRgb}, ${(0.14 + pulse * 0.16).toFixed(3)})`;
    ctx.beginPath();
    ctx.ellipse(ruin.x, ruin.y - 1, 12, 6.5, 0, 0, Math.PI * 2);
    ctx.fill();

    for (let i = 0; i < 3; i += 1) {
      const puff = (state.time * 0.66 + ruin.smokeSeed + i * 0.8) % 3.8;
      const puffRatio = 1 - puff / 3.8;
      const px = ruin.x + (i - 1) * 9 + Math.sin(state.time * 1.6 + i) * 2;
      const py = ruin.y - 4 - puff * 11;
      ctx.fillStyle = `rgba(20, 24, 30, ${(0.08 + puffRatio * 0.2).toFixed(3)})`;
      ctx.beginPath();
      ctx.arc(px, py, 6 + puff * 2.4, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }
}

function unitHeading(unit) {
  const targetX = Number.isFinite(unit.targetX) ? unit.targetX : unit.x;
  const targetY = Number.isFinite(unit.targetY) ? unit.targetY : unit.y;
  const dx = targetX - unit.x;
  const dy = targetY - unit.y;
  if (dx * dx + dy * dy < 9) {
    return unit.teamId === "teamA" ? 0 : Math.PI;
  }
  return Math.atan2(dy, dx);
}

function isAirUnitId(unitId) {
  return /vtol|gunship|bomber|fighter|rotorcraft|snowhawk|drone/.test(unitId);
}

function isArtilleryUnitId(unitId) {
  return /mortar|howitzer|battery|rocket|siege|platform|bastion_gun/.test(unitId);
}

function isRaiderUnitId(unitId) {
  return /buggy|bike|technical|truck|apc|ifv|sled|car/.test(unitId);
}

function isHeavyUnitId(unitId) {
  return /juggernaut|colossus|command|node|carrier|crawler|tankette|walker|forge|platform/.test(unitId);
}

function drawUnitShape(unit, material) {
  const heading = unitHeading(unit);

  ctx.save();
  ctx.globalAlpha = unit.unitId === "hq" ? 0.4 : 0.46;
  ctx.fillStyle = material.shadow;
  ctx.beginPath();
  if (unit.unitId === "hq") {
    ctx.ellipse(unit.x, unit.y + 17, 29, 8, 0, 0, Math.PI * 2);
  } else {
    ctx.ellipse(unit.x, unit.y + unit.radius * 0.72, unit.radius * 1.28, unit.radius * 0.56, 0, 0, Math.PI * 2);
  }
  ctx.fill();
  ctx.restore();

  if (unit.unitId === "hq") {
    ctx.fillStyle = material.base;
    ctx.fillRect(unit.x - 24, unit.y - 19, 48, 38);

    ctx.fillStyle = material.panel;
    ctx.fillRect(unit.x - 18, unit.y - 14, 14, 11);
    ctx.fillRect(unit.x + 4, unit.y - 14, 14, 11);
    ctx.fillRect(unit.x - 8, unit.y + 2, 16, 10);
    ctx.fillRect(unit.x - 2, unit.y - 25, 4, 8);

    ctx.fillStyle = material.stripe;
    ctx.fillRect(unit.x - 24, unit.y - 19, 48, 4);
    ctx.fillRect(unit.x - 24, unit.y + 15, 48, 4);

    ctx.fillStyle = material.teamSignal;
    ctx.fillRect(unit.x - 3, unit.y - 19, 6, 38);

    ctx.fillStyle = material.trim;
    ctx.beginPath();
    ctx.moveTo(unit.x + 16, unit.y - 22);
    ctx.lineTo(unit.x + 22, unit.y - 27);
    ctx.lineTo(unit.x + 22, unit.y - 17);
    ctx.closePath();
    ctx.fill();

    ctx.strokeStyle = material.trim;
    ctx.lineWidth = 2;
    ctx.strokeRect(unit.x - 24, unit.y - 19, 48, 38);
    return;
  }

  if (unit.unitId === "worker") {
    ctx.save();
    ctx.translate(unit.x, unit.y);
    ctx.rotate(heading);

    ctx.fillStyle = material.base;
    ctx.beginPath();
    ctx.moveTo(0, -unit.radius - 1);
    ctx.lineTo(unit.radius + 1, -2);
    ctx.lineTo(unit.radius - 1, unit.radius - 1);
    ctx.lineTo(0, unit.radius + 1);
    ctx.lineTo(-unit.radius + 1, unit.radius - 1);
    ctx.lineTo(-unit.radius - 1, -2);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = material.panel;
    ctx.fillRect(-4, -3, 8, 6);
    ctx.fillStyle = material.trim;
    ctx.fillRect(-1, -6, 2, 12);
    ctx.fillStyle = material.teamSignal;
    ctx.fillRect(2, -2, 3, 4);
    ctx.fillStyle = material.stripe;
    ctx.fillRect(6, -1, 5, 2);

    ctx.strokeStyle = material.trim;
    ctx.lineWidth = 1.2;
    ctx.strokeRect(-unit.radius, -unit.radius + 1, unit.radius * 2, unit.radius * 2 - 2);
    ctx.restore();
    return;
  }

  if (unit.unitId === "rifle") {
    ctx.save();
    ctx.translate(unit.x, unit.y);
    ctx.rotate(heading);

    ctx.fillStyle = material.base;
    ctx.fillRect(-5, -6, 10, 12);
    ctx.fillStyle = material.panel;
    ctx.fillRect(-3, -10, 6, 4);
    ctx.fillStyle = material.stripe;
    ctx.fillRect(2, -1, 9, 2);
    ctx.fillRect(-9, 1, 4, 2);

    ctx.fillStyle = material.teamSignal;
    ctx.fillRect(-1, -6, 2, 12);
    ctx.strokeStyle = material.trim;
    ctx.lineWidth = 1.2;
    ctx.strokeRect(-5, -6, 10, 12);
    ctx.restore();
    return;
  }

  if (unit.unitId === "tank") {
    ctx.save();
    ctx.translate(unit.x, unit.y);
    ctx.rotate(heading);

    ctx.fillStyle = material.shadow;
    ctx.fillRect(-16, -11, 32, 3);
    ctx.fillRect(-16, 8, 32, 3);

    ctx.fillStyle = material.base;
    ctx.fillRect(-15, -8, 30, 16);
    ctx.fillStyle = material.panel;
    ctx.fillRect(-11, -6, 22, 12);
    ctx.fillStyle = material.stripe;
    ctx.fillRect(-11, -1, 22, 2);

    ctx.fillStyle = material.trim;
    ctx.beginPath();
    ctx.arc(0, 0, 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillRect(4, -1, 13, 2);

    ctx.fillStyle = material.teamSignal;
    ctx.fillRect(-2, -7, 4, 14);

    ctx.strokeStyle = material.trim;
    ctx.lineWidth = 1.3;
    ctx.strokeRect(-15, -8, 30, 16);
    ctx.restore();
    return;
  }

  if (isAirUnitId(unit.unitId)) {
    ctx.save();
    ctx.translate(unit.x, unit.y);
    ctx.rotate(heading);

    ctx.fillStyle = material.base;
    ctx.beginPath();
    ctx.moveTo(0, -unit.radius - 2);
    ctx.lineTo(unit.radius + 4, 2);
    ctx.lineTo(0, unit.radius + 1);
    ctx.lineTo(-unit.radius - 4, 2);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = material.panel;
    ctx.fillRect(-2, -unit.radius + 2, 4, unit.radius * 2 - 2);
    ctx.fillRect(-unit.radius, -1, unit.radius * 2, 2);

    ctx.strokeStyle = material.trim;
    ctx.lineWidth = 1.2;
    ctx.strokeRect(-unit.radius - 2, -3, unit.radius * 2 + 4, 6);

    ctx.fillStyle = material.teamSignal;
    ctx.fillRect(-1, -unit.radius - 1, 2, unit.radius + 5);
    ctx.restore();
    return;
  }

  if (isArtilleryUnitId(unit.unitId)) {
    ctx.save();
    ctx.translate(unit.x, unit.y);
    ctx.rotate(heading);

    ctx.fillStyle = material.base;
    ctx.fillRect(-unit.radius - 4, -unit.radius + 2, unit.radius * 2 + 8, unit.radius * 2 - 4);
    ctx.fillStyle = material.panel;
    ctx.fillRect(-unit.radius + 1, -unit.radius + 5, unit.radius * 2 - 2, unit.radius * 2 - 10);
    ctx.fillStyle = material.trim;
    ctx.fillRect(0, -unit.radius - 3, 3, unit.radius + 6);
    ctx.fillRect(0, -unit.radius - 3, unit.radius + 9, 2);
    ctx.fillStyle = material.teamSignal;
    ctx.fillRect(-3, -unit.radius + 2, 4, unit.radius * 2 - 4);

    ctx.strokeStyle = material.trim;
    ctx.lineWidth = 1.3;
    ctx.strokeRect(-unit.radius - 4, -unit.radius + 2, unit.radius * 2 + 8, unit.radius * 2 - 4);
    ctx.restore();
    return;
  }

  if (isRaiderUnitId(unit.unitId)) {
    ctx.save();
    ctx.translate(unit.x, unit.y);
    ctx.rotate(heading);

    ctx.fillStyle = material.shadow;
    ctx.fillRect(-unit.radius - 4, -unit.radius * 0.44, unit.radius * 2 + 8, 2);
    ctx.fillRect(-unit.radius - 4, unit.radius * 0.44, unit.radius * 2 + 8, 2);

    ctx.fillStyle = material.base;
    ctx.fillRect(-unit.radius - 2, -unit.radius + 2, unit.radius * 2 + 4, unit.radius * 2 - 4);
    ctx.fillStyle = material.panel;
    ctx.fillRect(-unit.radius + 2, -unit.radius + 5, unit.radius * 2 - 4, unit.radius * 2 - 10);
    ctx.fillStyle = material.stripe;
    ctx.fillRect(-unit.radius + 1, -1, unit.radius * 2 - 2, 2);
    ctx.fillStyle = material.teamSignal;
    ctx.fillRect(-2, -unit.radius + 2, 4, unit.radius * 2 - 4);

    ctx.strokeStyle = material.trim;
    ctx.lineWidth = 1.2;
    ctx.strokeRect(-unit.radius - 2, -unit.radius + 2, unit.radius * 2 + 4, unit.radius * 2 - 4);
    ctx.restore();
    return;
  }

  if (isHeavyUnitId(unit.unitId)) {
    ctx.save();
    ctx.translate(unit.x, unit.y);
    ctx.rotate(heading);

    ctx.fillStyle = material.shadow;
    ctx.fillRect(-unit.radius - 5, -unit.radius + 1, unit.radius * 2 + 10, 3);
    ctx.fillRect(-unit.radius - 5, unit.radius - 4, unit.radius * 2 + 10, 3);

    ctx.fillStyle = material.base;
    ctx.fillRect(-unit.radius - 4, -unit.radius + 3, unit.radius * 2 + 8, unit.radius * 2 - 6);
    ctx.fillStyle = material.panel;
    ctx.fillRect(-unit.radius + 2, -unit.radius + 6, unit.radius * 2 - 4, unit.radius * 2 - 12);
    ctx.fillStyle = material.trim;
    ctx.fillRect(0, -unit.radius + 1, 3, unit.radius * 2 - 2);
    ctx.fillStyle = material.teamSignal;
    ctx.fillRect(-3, -unit.radius + 3, 4, unit.radius * 2 - 6);

    ctx.strokeStyle = material.trim;
    ctx.lineWidth = 1.4;
    ctx.strokeRect(-unit.radius - 4, -unit.radius + 3, unit.radius * 2 + 8, unit.radius * 2 - 6);
    ctx.restore();
    return;
  }

  ctx.fillStyle = material.base;
  ctx.beginPath();
  ctx.arc(unit.x, unit.y, unit.radius, 0, Math.PI * 2);
  ctx.fill();

  ctx.fillStyle = material.panel;
  ctx.beginPath();
  ctx.arc(unit.x, unit.y, unit.radius - 3, 0, Math.PI * 2);
  ctx.fill();

  ctx.fillStyle = material.teamSignal;
  ctx.fillRect(unit.x - 2, unit.y - unit.radius, 4, unit.radius * 2);

  ctx.strokeStyle = material.trim;
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  ctx.arc(unit.x, unit.y, unit.radius, 0, Math.PI * 2);
  ctx.stroke();
}

function drawUnitHp(unit) {
  const ratio = Math.max(0, unit.hp / unit.maxHp);
  const barWidth = Math.max(18, unit.radius * 2 + 4);
  const x = unit.x - barWidth / 2;
  const y = unit.y - unit.radius - 11;

  ctx.fillStyle = "rgba(7, 14, 18, 0.86)";
  ctx.fillRect(x, y, barWidth, 4);
  ctx.fillStyle = ratio > 0.45 ? "#79e59a" : ratio > 0.2 ? "#f8c469" : "#ff7e7a";
  ctx.fillRect(x, y, barWidth * ratio, 4);
}

function drawOrders(state) {
  const selected = state.units.filter((u) => u.selected && u.hp > 0);
  if (selected.length === 0) return;

  ctx.strokeStyle = "rgba(192, 244, 255, 0.58)";
  ctx.lineWidth = 1.2;

  for (const unit of selected) {
    if (unit.unitId === "hq") continue;
    const dx = unit.targetX - unit.x;
    const dy = unit.targetY - unit.y;
    if (dx * dx + dy * dy < 16) continue;
    ctx.beginPath();
    ctx.moveTo(unit.x, unit.y);
    ctx.lineTo(unit.targetX, unit.targetY);
    ctx.stroke();
  }
}

function drawUnits(state) {
  const sorted = [...state.units].sort((a, b) => {
    if (a.unitId === "hq" && b.unitId !== "hq") return -1;
    if (a.unitId !== "hq" && b.unitId === "hq") return 1;
    return a.y - b.y;
  });

  for (const unit of sorted) {
    const material = unitSkinMaterial(unit);

    if (unit.hp <= 0) {
      const deathAge = Math.max(0, state.time - (unit.deadAt || state.time));
      if (unit.unitId === "hq") {
        const collapse = Math.max(0, Math.min(1, deathAge / 2.8));
        const sink = collapse * 13;
        const tilt = (unit.teamId === "teamA" ? -1 : 1) * collapse * 0.08;
        const alpha = Math.max(0.2, 0.8 - collapse * 0.52);

        ctx.save();
        ctx.translate(unit.x, unit.y + sink);
        ctx.rotate(tilt);
        ctx.globalAlpha = alpha;
        ctx.fillStyle = material.shadow;
        ctx.fillRect(-22, -18, 44, 36);
        ctx.fillStyle = "rgba(17, 12, 11, 0.58)";
        ctx.fillRect(-22, -4, 44, 22);
        ctx.restore();

        for (let i = 0; i < 3; i += 1) {
          const puff = (deathAge * 0.7 + i * 0.8) % 3.8;
          const puffRatio = 1 - puff / 3.8;
          const px = unit.x + (i - 1) * 8;
          const py = unit.y - 8 - puff * 7;
          ctx.fillStyle = `rgba(24, 28, 34, ${(0.09 + puffRatio * 0.17).toFixed(3)})`;
          ctx.beginPath();
          ctx.arc(px, py, 7 + puff * 2.2, 0, Math.PI * 2);
          ctx.fill();
        }
      } else {
        const fade = Math.max(0.14, 1 - deathAge / 7.2);
        ctx.save();
        ctx.globalAlpha = fade;
        ctx.strokeStyle = material.shadow;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(unit.x - unit.radius, unit.y - unit.radius);
        ctx.lineTo(unit.x + unit.radius, unit.y + unit.radius);
        ctx.moveTo(unit.x + unit.radius, unit.y - unit.radius);
        ctx.lineTo(unit.x - unit.radius, unit.y + unit.radius);
        ctx.stroke();
        ctx.restore();
      }
      continue;
    }

    drawUnitShape(unit, material);
    drawUnitHp(unit);

    if (unit.selected) {
      ctx.beginPath();
      ctx.arc(unit.x, unit.y, unit.radius + 6, 0, Math.PI * 2);
      ctx.strokeStyle = slotColor(unit.teamId, unit.slotIndex);
      ctx.lineWidth = 2;
      ctx.stroke();
    }

    if (unit.unitId === "worker" && unit.carrying > 0) {
      ctx.beginPath();
      ctx.arc(unit.x + unit.radius + 3, unit.y - unit.radius - 3, 3, 0, Math.PI * 2);
      ctx.fillStyle = material.glow;
      ctx.fill();
    }
  }
}

function drawSelectionRect(rect) {
  if (!rect) return;
  ctx.save();
  ctx.strokeStyle = "rgba(205, 253, 243, 0.78)";
  ctx.fillStyle = "rgba(129, 204, 189, 0.18)";
  ctx.lineWidth = 1.2;
  ctx.fillRect(rect.x1, rect.y1, rect.x2 - rect.x1, rect.y2 - rect.y1);
  ctx.strokeRect(rect.x1, rect.y1, rect.x2 - rect.x1, rect.y2 - rect.y1);
  ctx.restore();
}

function abilityRadiusForSlot(slot) {
  if (!simulation) return 100;
  const hud = simulation.playerAbilityHud();
  const ability = hud?.[slot];
  return Math.max(36, Number(ability?.effectProfile?.radius || 100));
}

function drawAbilityOverlays(state) {
  if (!state?.abilities) return;

  for (const strike of state.abilities.pendingStrikes || []) {
    const remaining = Math.max(0, strike.resolveAt - state.time);
    const ratio = Math.max(0, Math.min(1, remaining / Math.max(0.1, strike.telegraphSec)));
    const color = strike.teamId === "teamA" ? "rgba(110, 208, 255, 0.65)" : "rgba(255, 134, 111, 0.72)";
    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.setLineDash([8, 4]);
    ctx.beginPath();
    ctx.arc(strike.x, strike.y, strike.radius, 0, Math.PI * 2);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = `rgba(255, 226, 166, ${(0.08 + (1 - ratio) * 0.2).toFixed(3)})`;
    ctx.beginPath();
    ctx.arc(strike.x, strike.y, strike.radius * (0.2 + (1 - ratio) * 0.8), 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  for (const impact of state.recentAbilityImpacts || []) {
    const life = Math.max(0, impact.expiresAt - state.time);
    const alpha = Math.max(0, Math.min(1, life / 1.25));
    const color = impact.teamId === "teamA" ? "99, 220, 255" : "255, 157, 112";
    ctx.save();
    ctx.strokeStyle = `rgba(${color}, ${Math.max(0.2, alpha * 0.85).toFixed(3)})`;
    ctx.lineWidth = 2.2;
    ctx.beginPath();
    ctx.arc(impact.x, impact.y, impact.radius * (1 + (1 - alpha) * 0.3), 0, Math.PI * 2);
    ctx.stroke();
    ctx.fillStyle = `rgba(${color}, ${Math.max(0.12, alpha * 0.3).toFixed(3)})`;
    ctx.beginPath();
    ctx.arc(impact.x, impact.y, impact.radius * 0.46, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }
}

function drawAbilityReticle() {
  if (!simulation || !armedAbilitySlot || !castReticlePoint) return;
  const radius = abilityRadiusForSlot(armedAbilitySlot);

  ctx.save();
  ctx.strokeStyle = "rgba(255, 232, 166, 0.86)";
  ctx.lineWidth = 1.8;
  ctx.setLineDash([6, 4]);
  ctx.beginPath();
  ctx.arc(castReticlePoint.x, castReticlePoint.y, radius, 0, Math.PI * 2);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.beginPath();
  ctx.moveTo(castReticlePoint.x - 9, castReticlePoint.y);
  ctx.lineTo(castReticlePoint.x + 9, castReticlePoint.y);
  ctx.moveTo(castReticlePoint.x, castReticlePoint.y - 9);
  ctx.lineTo(castReticlePoint.x, castReticlePoint.y + 9);
  ctx.stroke();
  ctx.restore();
}

function drawMiniMap(state) {
  if (!miniMapCtx || !miniMapCanvas || !state || !state.map) return;

  const map = state.map;
  const mmWidth = miniMapCanvas.width;
  const mmHeight = miniMapCanvas.height;
  const scaleX = mmWidth / map.width;
  const scaleY = mmHeight / map.height;

  const theme = map.terrainTheme || {};
  const baseGradient = Array.isArray(theme.baseGradient)
    ? theme.baseGradient
    : ["#35513d", "#2a4535", "#1f3429"];

  const grad = miniMapCtx.createLinearGradient(0, 0, mmWidth, mmHeight);
  grad.addColorStop(0, baseGradient[0] || "#35513d");
  grad.addColorStop(0.5, baseGradient[1] || "#2a4535");
  grad.addColorStop(1, baseGradient[2] || "#1f3429");
  miniMapCtx.fillStyle = grad;
  miniMapCtx.fillRect(0, 0, mmWidth, mmHeight);

  miniMapCtx.strokeStyle = theme.gridColor || "rgba(255, 255, 255, 0.07)";
  miniMapCtx.lineWidth = 1;
  for (let gx = 0; gx <= map.width; gx += 160) {
    miniMapCtx.beginPath();
    miniMapCtx.moveTo(gx * scaleX + 0.5, 0);
    miniMapCtx.lineTo(gx * scaleX + 0.5, mmHeight);
    miniMapCtx.stroke();
  }
  for (let gy = 0; gy <= map.height; gy += 160) {
    miniMapCtx.beginPath();
    miniMapCtx.moveTo(0, gy * scaleY + 0.5);
    miniMapCtx.lineTo(mmWidth, gy * scaleY + 0.5);
    miniMapCtx.stroke();
  }

  if (Array.isArray(map.waterBodies)) {
    for (const water of map.waterBodies) {
      miniMapCtx.save();
      miniMapCtx.translate((water.x + water.w / 2) * scaleX, (water.y + water.h / 2) * scaleY);
      miniMapCtx.rotate(water.rotation || 0);
      miniMapCtx.fillStyle = theme.waterColor || "rgba(72, 132, 162, 0.45)";
      miniMapCtx.fillRect(
        (-water.w / 2) * scaleX,
        (-water.h / 2) * scaleY,
        water.w * scaleX,
        water.h * scaleY
      );
      miniMapCtx.restore();
    }
  }

  for (const obstacle of map.obstacles) {
    miniMapCtx.fillStyle = "rgba(18, 25, 31, 0.84)";
    miniMapCtx.fillRect(obstacle.x * scaleX, obstacle.y * scaleY, obstacle.w * scaleX, obstacle.h * scaleY);
  }

  for (const objective of map.objectiveNodes) {
    miniMapCtx.beginPath();
    miniMapCtx.arc(
      objective.x * scaleX,
      objective.y * scaleY,
      Math.max(2, objective.radius * Math.min(scaleX, scaleY) * 0.45),
      0,
      Math.PI * 2
    );
    miniMapCtx.fillStyle =
      objective.owner === "teamA"
        ? "rgba(79, 238, 208, 0.85)"
        : objective.owner === "teamB"
          ? "rgba(255, 141, 104, 0.9)"
          : "rgba(194, 210, 226, 0.68)";
    miniMapCtx.fill();
  }

  for (const node of map.resourceNodes) {
    miniMapCtx.fillStyle = node.amount > 0 ? "rgba(241, 210, 98, 0.95)" : "rgba(97, 105, 112, 0.55)";
    miniMapCtx.fillRect(node.x * scaleX - 1, node.y * scaleY - 1, 3, 3);
  }

  for (const unit of state.units) {
    if (unit.hp <= 0) continue;
    miniMapCtx.fillStyle = unit.teamId === "teamA" ? "#58d9ff" : "#ff8e73";
    const size = unit.unitId === "hq" ? 4 : unit.unitId === "tank" ? 3 : 2;
    miniMapCtx.fillRect(unit.x * scaleX - size / 2, unit.y * scaleY - size / 2, size, size);
  }

  const selectedUnits = state.units.filter((u) => u.selected && u.hp > 0);
  if (selectedUnits.length > 0) {
    miniMapCtx.strokeStyle = "rgba(225, 248, 255, 0.9)";
    miniMapCtx.lineWidth = 1.1;
    for (const unit of selectedUnits) {
      miniMapCtx.strokeRect(unit.x * scaleX - 2, unit.y * scaleY - 2, 4, 4);
    }
  }

  miniMapCtx.strokeStyle = "rgba(146, 185, 226, 0.8)";
  miniMapCtx.lineWidth = 1;
  miniMapCtx.strokeRect(0.5, 0.5, mmWidth - 1, mmHeight - 1);
}

function render(state) {
  if (renderMode === "3d" && render3DAdapter?.ok) {
    render3DAdapter.render(state);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.save();
    ctx.translate(cameraKick.x, cameraKick.y);
    drawAtmosphere(state);
    drawScorchMarks(state);
    drawRuinFx(state);
    drawOrders(state);
    drawAbilityOverlays(state);
    drawDebrisFx(state);
    drawCombatFx(state);
    if (inputController) {
      drawSelectionRect(inputController.getSelectionRect());
    }
    drawAbilityReticle();
    ctx.restore();
    drawMiniMap(state);
    return;
  }

  ctx.save();
  ctx.translate(cameraKick.x, cameraKick.y);
  drawTerrain(state);
  drawAmbientProps(state);
  drawAtmosphere(state);
  drawObjectives(state);
  drawResources(state);
  drawScorchMarks(state);
  drawRuinFx(state);
  drawOrders(state);
  drawAbilityOverlays(state);
  drawUnits(state);
  drawDebrisFx(state);
  drawCombatFx(state);

  if (inputController) {
    drawSelectionRect(inputController.getSelectionRect());
  }
  drawAbilityReticle();
  ctx.restore();
  drawMiniMap(state);
}

function updateAbilityCard(slot, detail) {
  const isA = slot === "activeA";
  const btn = isA ? abilityABtn : abilityBBtn;
  const label = isA ? abilityALabel : abilityBLabel;
  const meta = isA ? abilityAMeta : abilityBMeta;
  const hint = isA ? abilityAHint : abilityBHint;
  const cooldown = isA ? abilityACooldown : abilityBCooldown;
  if (!btn || !label || !meta || !hint || !cooldown) return;

  if (!detail) {
    btn.disabled = true;
    label.textContent = "Unavailable";
    meta.textContent = `${isA ? "Q" : "E"} · --`;
    hint.textContent = "No power data";
    cooldown.textContent = isA ? "Q" : "E";
    cooldown.style.setProperty("--cooldown", "0%");
    return;
  }

  label.textContent = detail.label || detail.abilityId || "General Power";
  meta.textContent = `${isA ? "Q" : "E"} · ${Math.round(Number(detail.energyCost || 0))}E`;
  hint.textContent = detail.ready
    ? `Counterplay: ${(detail.counterplayTags || []).slice(0, 2).join(", ") || "timing"}`
    : abilityReasonLabel(detail.disabledReason);

  const ratio = detail.cooldownSec > 0 ? Math.max(0, Math.min(1, detail.cooldownRemaining / detail.cooldownSec)) : 0;
  cooldown.style.setProperty("--cooldown", `${Math.round(ratio * 100)}%`);
  cooldown.textContent = ratio > 0.01 ? String(Math.ceil(detail.cooldownRemaining)) : (isA ? "Q" : "E");

  const blockedByTargeting = Boolean(armedAbilitySlot) && armedAbilitySlot !== slot;
  btn.disabled = Boolean(simulation?.state?.winner) || blockedByTargeting || (!detail.ready && detail.disabledReason !== "target_pos_required");
  btn.classList.toggle("armed", armedAbilitySlot === slot);
}

function updateHud(state) {
  hudTime.textContent = formatClock(state.time);
  hudResources.textContent = Math.round(state.economy.teams.teamA.resources).toString();
  hudEnemyResources.textContent = Math.round(state.economy.teams.teamB.resources).toString();
  hudScore.textContent = `${state.economy.teams.teamA.objectiveScore} - ${state.economy.teams.teamB.objectiveScore}`;
  hudSpike.textContent = state.spikeWindowLabel;

  if (playersPerTeamForMode(state.mode) >= 2) {
    hudSynergy.textContent = `${Math.floor(state.synergy.teamA.value)}%`;
    synergyBtn.disabled = state.synergy.teamA.value < 100;
  } else {
    hudSynergy.textContent = "N/A";
    synergyBtn.disabled = true;
  }

  const abilityHud = simulation?.playerAbilityHud ? simulation.playerAbilityHud() : null;
  if (hudPower) {
    if (abilityHud) {
      hudPower.textContent = `${Math.round(abilityHud.energy)}/${Math.round(abilityHud.maxEnergy)}`;
    } else {
      hudPower.textContent = "--";
    }
  }
  updateAbilityCard("activeA", abilityHud?.activeA || null);
  updateAbilityCard("activeB", abilityHud?.activeB || null);
}

function consumeNotifications() {
  if (!simulation) return;
  const notes = simulation.pullNotifications();
  if (notes.length === 0) return;

  const last = notes[notes.length - 1];
  if (!simulation.state.winner) {
    setStatus(last.text, last.kind === "error" ? "loss" : "info");
  }
}

function consumePowerEvents() {
  if (!simulation || typeof simulation.pullPowerEvents !== "function") return;
  const events = simulation.pullPowerEvents();
  if (!events || events.length === 0) return;
  const now = simulation.state.time;

  fireAndForget("/v1/telemetry/events", {
    events: events.map((event) => ({
      eventType: event.hits > 0 ? "power.hit" : "power.countered",
      playerId: "local_player",
      mode: simulation.state.mode,
      payload: {
        tick: event.tick,
        teamId: event.teamId,
        abilityId: event.abilityId,
        hits: event.hits,
        kills: event.kills,
        x: Number(event.x.toFixed(2)),
        y: Number(event.y.toFixed(2)),
        radius: event.radius,
      },
    })),
  });

  for (const event of events) {
    const palette = teamFxColor(event.teamId);
    const baseRadius = Math.max(14, (event.radius || 42) * 0.32);
    pushCombatFx({
      type: "explosion",
      x: event.x,
      y: event.y,
      radius: baseRadius,
      coreRgb: palette.core,
      flareRgb: palette.flare,
      createdAt: now,
      expiresAt: now + 0.5,
    });
    pushCombatFx({
      type: "impact",
      x: event.x,
      y: event.y,
      radius: Math.max(12, baseRadius * 0.65),
      coreRgb: palette.core,
      flareRgb: "255, 233, 192",
      createdAt: now,
      expiresAt: now + 0.38,
    });
    addScorchMark(event.x, event.y, Math.max(16, baseRadius * 0.55), now, palette.scorch);
    spawnDebrisBurst(event.x, event.y, now, event.teamId, 0.8 + (event.kills || 0) * 0.35);
    kickCamera(Math.max(1.8, (event.kills || 0) * 1.1 + (event.hits || 0) * 0.45));
  }
}

function consumeCombatEvents() {
  if (!simulation || typeof simulation.pullCombatEvents !== "function") return;
  const events = simulation.pullCombatEvents();
  if (!events || events.length === 0) return;

  const now = simulation.state.time;
  const budgeted = events.length > 160 ? events.slice(events.length - 160) : events;

  for (const event of budgeted) {
    const palette = teamFxColor(event.teamId);
    const deltaX = event.toX - event.fromX;
    const deltaY = event.toY - event.fromY;
    const dist = Math.hypot(deltaX, deltaY);
    if (dist < 2) continue;
    const nx = deltaX / dist;
    const ny = deltaY / dist;

    pushCombatFx({
      type: "flash",
      x: event.fromX + nx * 6,
      y: event.fromY + ny * 6,
      radius: Math.max(4, Math.min(9, 3 + event.damage * 0.04)),
      coreRgb: palette.flare,
      flareRgb: palette.core,
      createdAt: now,
      expiresAt: now + 0.11,
    });

    pushCombatFx({
      type: "tracer",
      x1: event.fromX + nx * 8,
      y1: event.fromY + ny * 8,
      x2: event.toX,
      y2: event.toY,
      rgb: palette.core,
      width: Math.max(1.1, Math.min(2.2, 0.9 + event.damage * 0.01)),
      createdAt: now,
      expiresAt: now + 0.08,
    });

    pushCombatFx({
      type: "impact",
      x: event.toX,
      y: event.toY,
      radius: Math.max(6, Math.min(18, 4 + event.damage * 0.06)),
      coreRgb: palette.core,
      flareRgb: "255, 226, 174",
      createdAt: now,
      expiresAt: now + 0.18,
    });

    if (event.killed) {
      const isHq = event.targetUnitId === "hq";
      const boomRadius = isHq ? 30 : Math.max(12, 8 + event.damage * 0.1);
      pushCombatFx({
        type: "explosion",
        x: event.toX,
        y: event.toY,
        radius: boomRadius,
        coreRgb: palette.core,
        flareRgb: palette.flare,
        createdAt: now,
        expiresAt: now + (isHq ? 0.7 : 0.45),
      });
      addScorchMark(event.toX, event.toY, isHq ? 24 : 14, now, palette.scorch);
      if (!isHq) {
        spawnDebrisBurst(event.toX, event.toY, now, event.teamId, 1.1);
      }
      kickCamera(isHq ? 4.5 : 1.4);
    }
  }
}

function flushHashes(force = false) {
  if (!simulation) return;
  const hashes = simulation.consumeStateHashes();
  if (hashes.length === 0 && !force) return;
  if (hashes.length > 0) {
    fireAndForget("/v1/match/state-hash-stream", {
      matchId: simulation.state.matchId,
      hashes,
    });
  }
}

function publishMatchStart(mode, skinThemes, mapId, factionLoadout = null, generalLoadout = null) {
  const selectedMeta = mapMetaById(mapId || "");
  fireAndForget("/v1/telemetry/events", {
    events: [
      {
        eventType: "battle.start",
        playerId: "local_player",
        mode,
        payload: {
          mapId: mapId || "frontline_crucible",
          skinThemes,
          factionLoadout,
          generalLoadout,
        },
      },
      {
        eventType: "map.context",
        playerId: "local_player",
        mode,
        payload: {
          mapId: mapId || "frontline_crucible",
          mapSize: selectedMeta?.size || "unknown",
          supportedModes: selectedMeta?.supportedModes || [],
        },
      },
    ],
  });
}

function publishAction(actionType) {
  if (!simulation || !actionType) return;
  fireAndForget("/v1/telemetry/events", {
    events: [
      {
        eventType: `battle.action.${actionType}`,
        playerId: "local_player",
        mode: simulation.state.mode,
        payload: {
          tick: simulation.state.tick,
        },
      },
    ],
  });
}

function publishMatchEnd() {
  if (!simulation) return;
  const winner = simulation.state.winner;
  fireAndForget("/v1/telemetry/events", {
    events: [
      {
        eventType: "battle.end",
        playerId: "local_player",
        mode: simulation.state.mode,
        payload: {
          winner,
          duration: Number(simulation.state.time.toFixed(2)),
        },
      },
    ],
  });
}

function simulateDelta(dt) {
  if (!simulation) return;
  const safeDt = Math.min(0.1, Math.max(0, Number(dt) || 0));
  if (safeDt <= 0) return;

  lag += safeDt;
  hashFlushTimer += safeDt;

  while (lag >= FIXED_DT) {
    simulation.tick(FIXED_DT);
    lag -= FIXED_DT;
  }

  if (hashFlushTimer >= HASH_FLUSH_INTERVAL) {
    hashFlushTimer = 0;
    flushHashes(false);
  }

  updateHud(simulation.state);
  consumeNotifications();
  consumeCombatEvents();
  consumePowerEvents();
  syncRuinSpawns(simulation.state);
  updateAtmosphere(simulation.state, safeDt);
  updateVisualFx(simulation.state, safeDt);
  render(simulation.state);

  if (simulation.state.winner && !winnerPublished) {
    winnerPublished = true;
    clearAbilityTargeting();
    flushHashes(true);
    publishMatchEnd();

    if (simulation.state.winner === "teamA") {
      setStatus("Victory. Enemy HQ chain collapsed.", "win");
    } else {
      setStatus("Defeat. Rebuild your opening and deny mid objectives earlier.", "loss");
    }
  }
}

function renderGameToText() {
  const coordSystem = "origin=top-left,+x=right,+y=down";
  if (!simulation?.state) {
    return JSON.stringify({
      mode: "booting",
      renderMode,
      coordSystem,
      status: statusEl?.textContent || "",
    });
  }
  const state = simulation.state;
  const units = (state.units || [])
    .filter((unit) => unit.hp > 0)
    .slice(0, 180)
    .map((unit) => ({
      id: unit.id,
      type: unit.unitId,
      team: unit.teamId,
      x: Math.round(unit.x * 10) / 10,
      y: Math.round(unit.y * 10) / 10,
      hp: Math.round(unit.hp),
      maxHp: Math.round(unit.maxHp || 0),
      selected: Boolean(unit.selected),
      carrying: Number(unit.carrying || 0),
    }));
  const objectives = (state.map?.objectiveNodes || []).map((node) => ({
    id: node.id,
    owner: node.owner || null,
    x: Math.round(node.x),
    y: Math.round(node.y),
    radius: Math.round(node.radius || 0),
  }));
  const resources = (state.map?.resourceNodes || []).map((node) => ({
    id: node.id,
    x: Math.round(node.x),
    y: Math.round(node.y),
    amount: Math.round(node.amount || 0),
  }));
  return JSON.stringify({
    mode: state.mode,
    renderMode,
    mapId: state.map?.mapId || "unknown",
    tick: state.tick,
    timeSec: Number(state.time.toFixed(2)),
    winner: state.winner || null,
    coordSystem,
    economy: {
      teamA: Math.round(state.economy?.teamA?.resources || 0),
      teamB: Math.round(state.economy?.teamB?.resources || 0),
      synergyA: Number((state.economy?.teamA?.synergy || 0).toFixed(3)),
      synergyB: Number((state.economy?.teamB?.synergy || 0).toFixed(3)),
      powerA: Math.round(state.economy?.teamA?.power || 0),
      powerB: Math.round(state.economy?.teamB?.power || 0),
    },
    selectedUnitIds: units.filter((u) => u.selected).map((u) => u.id),
    objectives,
    resources,
    units,
  });
}

function advanceTimeForAutomation(ms) {
  if (!simulation) return;
  const total = Math.max(0, Number(ms) || 0) / 1000;
  if (!Number.isFinite(total)) return;
  let remaining = Math.min(total, 0.7);
  manualStepActive = true;
  try {
    let safety = 0;
    while (remaining > 0.000001 && safety < 1200) {
      const step = Math.min(FIXED_DT, remaining);
      simulateDelta(step);
      remaining -= step;
      safety += 1;
    }
  } finally {
    manualStepActive = false;
  }
}

function tickFrame(ts) {
  if (!simulation) {
    frameHandle = requestAnimationFrame(tickFrame);
    return;
  }

  if (!lastTs) {
    lastTs = ts;
  }

  let dt = (ts - lastTs) / 1000;
  lastTs = ts;
  dt = Math.min(0.1, Math.max(0, dt));
  if (!manualStepActive) {
    simulateDelta(dt);
  }

  frameHandle = requestAnimationFrame(tickFrame);
}

async function bootSimulation() {
  const generation = ++bootGeneration;
  applySetupBtn.disabled = true;
  restartBtn.disabled = true;

  if (inputController) {
    inputController.destroy();
    inputController = null;
  }
  clearAbilityTargeting();

  const mode = modeSelect.value;
  syncModeChips(mode);
  syncMapSelect(mode, mapSelect.value, mapSizeSelect?.value || "any");
  updateMapDescription(mode);

  const roles = buildRoleConfig(mode, roleASelect.value, roleBSelect.value);
  const skinThemes = normalizeSkinThemes({
    teamA: skinASelect.value,
    teamB: skinBSelect.value,
  });
  const factionLoadout = normalizeFactionLoadout({
    teamA: factionASelect.value,
    teamB: factionBSelect.value,
  });
  const generalLoadout = normalizeGeneralLoadout(
    {
      teamA: generalASelect ? generalASelect.value : null,
      teamB: generalBSelect ? generalBSelect.value : null,
    },
    factionLoadout
  );
  syncGeneralPrimer(generalLoadout, factionLoadout);
  syncGeneralUnitCards(generalLoadout.teamA);
  syncGeneralIdentity(factionLoadout.teamA, generalLoadout.teamA);
  syncCommandTheme(skinThemes.teamA);
  const selectedMapId = mapSelect.disabled ? null : mapSelect.value || null;

  let nextSimulation = null;
  setStatus("Deploying battlefield...", "info");

  try {
    nextSimulation = await createSimulation({
      mode,
      roleConfig: roles,
      skinThemes,
      factionLoadout,
      generalLoadout,
      seed: `${mode}-${Date.now()}`,
      mapId: selectedMapId,
    });
  } catch {
    if (generation === bootGeneration) {
      setStatus("Simulation boot failed. Verify map data and try restart.", "loss");
    }
    return;
  } finally {
    if (generation === bootGeneration) {
      applySetupBtn.disabled = false;
      restartBtn.disabled = false;
    }
  }

  if (generation !== bootGeneration) {
    return;
  }

  simulation = nextSimulation;
  applyRenderModeUi();
  if (renderMode === "3d") {
    void ensureRender3D();
  }

  hashFlushTimer = 0;
  winnerPublished = false;
  lag = 0;
  lastTs = 0;
  combatFx = [];
  debrisFx = [];
  ruinFx = [];
  scorchMarks = [];
  cameraKick = { x: 0, y: 0 };
  atmosphereState = null;
  spawnedRuinByUnit = new Set();
  canvas.style.cursor = "default";

  inputController = createInputController({
    canvas,
    simulation,
    onSelectionChanged(units) {
      if (!simulation.state.winner) {
        if (units.length > 0) {
          setStatus(`${units.length} unit(s) selected`);
        }
      }
    },
    onQuickAction(actionType) {
      if (actionType) {
        publishAction(actionType);
      }
    },
    onAbilityHotkey(slot) {
      armAbilityTargeting(slot);
    },
    onGeneralUnitHotkey(slot) {
      queueGeneralUnitByIndex(slot);
    },
  });

  publishMatchStart(mode, skinThemes, simulation.state.map.mapId, factionLoadout, generalLoadout);

  const selectedMeta = mapMetaById(simulation.state.map.mapId);
  if (selectedMeta) {
    mapSelect.value = selectedMeta.mapId;
    updateMapDescription(mode);
  }

  setStatus(
    `Mode ${mode} on ${simulation.state.map.name}. ${factionLabel(factionLoadout.teamA)} (${generalLabel(factionLoadout.teamA, generalLoadout.teamA)}) vs ${factionLabel(factionLoadout.teamB)} (${generalLabel(factionLoadout.teamB, generalLoadout.teamB)}).`,
    "info"
  );
}

function wireButtons() {
  if (toggleRendererBtn) {
    toggleRendererBtn.addEventListener("click", async () => {
      if (renderMode === "2d") {
        const ok = await ensureRender3D();
        if (!ok) return;
        renderMode = "3d";
        setStatus("3D battlefield renderer enabled.");
      } else {
        renderMode = "2d";
        setStatus("Tactical 2D renderer enabled.");
      }
      applyRenderModeUi();
    });
  }

  window.addEventListener("resize", () => {
    if (render3DAdapter?.ok && typeof render3DAdapter.resize === "function") {
      render3DAdapter.resize();
    }
  });
  window.addEventListener("beforeunload", () => {
    if (render3DAdapter?.ok && typeof render3DAdapter.dispose === "function") {
      render3DAdapter.dispose();
    }
  });

  applySetupBtn.addEventListener("click", () => {
    void bootSimulation();
  });

  modeSelect.addEventListener("change", () => {
    const mode = modeSelect.value;
    syncModeChips(mode);
    syncMapSelect(mode, mapSelect.value, mapSizeSelect?.value || "any");
    updateMapDescription(mode);
  });

  if (mapSizeSelect) {
    mapSizeSelect.addEventListener("change", () => {
      syncMapSelect(modeSelect.value, mapSelect.value, mapSizeSelect.value);
      updateMapDescription(modeSelect.value);
    });
  }

  mapSelect.addEventListener("change", () => {
    updateMapDescription(modeSelect.value);
  });

  skinASelect.addEventListener("change", () => {
    syncCommandTheme(skinASelect.value);
  });

  if (factionASelect) {
    factionASelect.addEventListener("change", () => {
      syncFactionCards(factionASelect.value);
      syncGeneralOptions({
        teamA: factionASelect.value,
        teamB: factionBSelect.value,
      });
    });
  }

  if (factionBSelect) {
    factionBSelect.addEventListener("change", () => {
      syncGeneralOptions({
        teamA: factionASelect.value,
        teamB: factionBSelect.value,
      });
    });
  }

  if (generalASelect) {
    generalASelect.addEventListener("change", () => {
      const factions = normalizeFactionLoadout({
        teamA: factionASelect.value,
        teamB: factionBSelect.value,
      });
      const generals = normalizeGeneralLoadout(
        { teamA: generalASelect.value, teamB: generalBSelect.value },
        factions
      );
      syncGeneralPrimer(generals, factions);
      syncGeneralUnitCards(generals.teamA);
      syncGeneralIdentity(factions.teamA, generals.teamA);
    });
  }

  if (generalBSelect) {
    generalBSelect.addEventListener("change", () => {
      syncGeneralPrimer(
        normalizeGeneralLoadout({ teamA: generalASelect.value, teamB: generalBSelect.value }, normalizeFactionLoadout({
          teamA: factionASelect.value,
          teamB: factionBSelect.value,
        })),
        normalizeFactionLoadout({
          teamA: factionASelect.value,
          teamB: factionBSelect.value,
        })
      );
    });
  }

  for (const chip of modeChips) {
    chip.addEventListener("click", () => {
      const mode = chip.dataset.mode;
      if (!mode || modeSelect.value === mode) return;
      modeSelect.value = mode;
      syncModeChips(mode);
      syncMapSelect(mode, mapSelect.value, mapSizeSelect?.value || "any");
      updateMapDescription(mode);
      void bootSimulation();
    });
  }

  restartBtn.addEventListener("click", () => {
    void bootSimulation();
  });

  spawnWorkerBtn.addEventListener("click", () => {
    if (!simulation) return;
    simulation.queueProductionForPlayer("worker");
    publishAction("produce");
  });

  spawnRifleBtn.addEventListener("click", () => {
    if (!simulation) return;
    simulation.queueProductionForPlayer("rifle");
    publishAction("produce");
  });

  spawnTankBtn.addEventListener("click", () => {
    if (!simulation) return;
    simulation.queueProductionForPlayer("tank");
    publishAction("produce");
  });

  const generalUnitButtons = [
    { btn: generalUnitBtn1, index: 0 },
    { btn: generalUnitBtn2, index: 1 },
    { btn: generalUnitBtn3, index: 2 },
    { btn: generalUnitBtn4, index: 3 },
  ];
  for (const item of generalUnitButtons) {
    if (!item.btn) continue;
    item.btn.addEventListener("click", () => {
      queueGeneralUnitByIndex(item.index);
    });
  }

  loanBtn.addEventListener("click", () => {
    if (!simulation) return;
    simulation.requestLoanForPlayer();
    publishAction("loan");
  });

  if (abilityABtn) {
    abilityABtn.addEventListener("click", () => {
      armAbilityTargeting("activeA");
    });
  }

  if (abilityBBtn) {
    abilityBBtn.addEventListener("click", () => {
      armAbilityTargeting("activeB");
    });
  }

  synergyBtn.addEventListener("click", () => {
    if (!simulation) return;
    simulation.triggerPlayerSynergy();
    publishAction("synergy");
  });

  exportReplayBtn.addEventListener("click", async () => {
    if (!simulation) return;

    const replay = simulation.buildReplayPayload();
    const blob = new Blob([JSON.stringify(replay, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `${simulation.state.map.mapId}-replay-${simulation.state.mode}-${Date.now()}.json`;
    anchor.click();
    URL.revokeObjectURL(url);

    try {
      const report = await callApi("/v1/replay/verify-determinism", {
        ...replay,
        runs: 3,
      });
      setStatus(
        report.deterministic
          ? `Replay export complete. Deterministic hash ${report.finalStateHash.slice(0, 8)}.`
          : "Replay exported but determinism check failed.",
        report.deterministic ? "info" : "loss"
      );
    } catch {
      setStatus("Replay exported. Determinism API unavailable.");
    }
  });

  canvas.addEventListener("mousemove", (event) => {
    if (!simulation || simulation.state.winner) return;
    const point = pointOnCanvas(event);
    castReticlePoint = armedAbilitySlot ? point : castReticlePoint;

    if (armedAbilitySlot) {
      canvas.style.cursor = "crosshair";
      return;
    }

    const enemyHover = simulation.state.units.find(
      (u) =>
        u.hp > 0 &&
        u.teamId === "teamB" &&
        Math.hypot(u.x - point.x, u.y - point.y) <= u.radius + 6
    );
    canvas.style.cursor = enemyHover ? "crosshair" : "default";
  });

  canvas.addEventListener(
    "mousedown",
    (event) => {
      if (!simulation || simulation.state.winner || !armedAbilitySlot) return;
      if (event.button === 2) {
        event.preventDefault();
        event.stopImmediatePropagation();
        clearAbilityTargeting();
        setStatus("Ability targeting cancelled.");
        return;
      }
      if (event.button !== 0) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      const point = pointOnCanvas(event);
      castArmedAbilityAt(point);
    },
    true
  );

  window.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && armedAbilitySlot) {
      clearAbilityTargeting();
      setStatus("Ability targeting cancelled.");
    }
  });

  if (miniMapCanvas) {
    miniMapCanvas.addEventListener("contextmenu", (event) => {
      event.preventDefault();
    });

    miniMapCanvas.addEventListener("mousedown", (event) => {
      if (!simulation || simulation.state.winner) return;
      const point = pointOnMiniMap(event, simulation.state);

      if (event.button === 0) {
        if (armedAbilitySlot) {
          castArmedAbilityAt(point);
          return;
        }
        simulation.selectAt(point.x, point.y, event.shiftKey);
        return;
      }

      if (event.button === 2) {
        if (armedAbilitySlot) {
          clearAbilityTargeting();
          setStatus("Ability targeting cancelled.");
          return;
        }
        const result = simulation.issueContextOrder(point.x, point.y, event.shiftKey);
        if (result?.type) {
          publishAction(result.type);
        }
      }
    });
  }
}

async function start() {
  fillSkinOptions();
  fillFactionOptions();
  await loadMapCatalog();
  applyRenderModeUi();
  wireButtons();
  await bootSimulation();

  if (frameHandle) {
    cancelAnimationFrame(frameHandle);
  }
  frameHandle = requestAnimationFrame(tickFrame);
}

window.render_game_to_text = renderGameToText;
window.advanceTime = advanceTimeForAutomation;

start().catch(() => {
  setStatus("Startup failed. Check map files and refresh.", "loss");
});
