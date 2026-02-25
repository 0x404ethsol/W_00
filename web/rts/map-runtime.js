const MANIFEST_PATH = "/maps/manifest.json";

let manifestCache = null;
const mapCache = new Map();
const MAP_SIZE_VALUES = ["small", "medium", "large"];

function deepClone(value) {
  if (typeof structuredClone === "function") {
    return structuredClone(value);
  }
  return JSON.parse(JSON.stringify(value));
}

function toNumber(value, fallback) {
  const num = Number(value);
  return Number.isFinite(num) ? num : fallback;
}

function hashString(text) {
  const source = String(text || "");
  let hash = 2166136261;
  for (let i = 0; i < source.length; i += 1) {
    hash ^= source.charCodeAt(i);
    hash += (hash << 1) + (hash << 4) + (hash << 7) + (hash << 8) + (hash << 24);
  }
  return hash >>> 0;
}

function seededRng(seed) {
  let state = (seed >>> 0) || 1;
  return function next() {
    state = (1664525 * state + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

function normalizeModeList(modes) {
  if (!Array.isArray(modes) || modes.length === 0) {
    return ["1v1", "2v2", "3v3"];
  }

  const normalized = [];
  for (const mode of modes) {
    if (mode === "1v1" || mode === "2v2" || mode === "3v3") {
      normalized.push(mode);
    }
  }

  if (normalized.length === 0) {
    return ["1v1", "2v2", "3v3"];
  }

  return Array.from(new Set(normalized));
}

function classifyMapSize(width, height) {
  const area = Math.max(1, Math.round(toNumber(width, 1200)) * Math.round(toNumber(height, 720)));
  if (area <= 900000) return "small";
  if (area <= 1040000) return "medium";
  return "large";
}

function normalizeMapSize(size, fallback = "medium") {
  const normalized = String(size || "").toLowerCase();
  if (MAP_SIZE_VALUES.includes(normalized)) {
    return normalized;
  }
  return MAP_SIZE_VALUES.includes(fallback) ? fallback : "medium";
}

function normalizeMapMeta(entry, index) {
  const supportedModes = normalizeModeList(entry?.supportedModes);
  const modeFallbackSize = supportedModes.length === 1 && supportedModes[0] === "1v1"
    ? "small"
    : supportedModes.includes("3v3")
      ? "large"
      : "medium";
  const hasDimensions = Number.isFinite(Number(entry?.width)) && Number.isFinite(Number(entry?.height));
  const size = entry?.size
    ? normalizeMapSize(entry.size, modeFallbackSize)
    : hasDimensions
      ? classifyMapSize(entry.width, entry.height)
      : modeFallbackSize;
  return {
    mapId: String(entry?.mapId || `map_${index + 1}`),
    name: String(entry?.name || `Map ${index + 1}`),
    summary: String(entry?.summary || ""),
    supportedModes,
    recommendedMode: ["1v1", "2v2", "3v3"].includes(entry?.recommendedMode)
      ? entry.recommendedMode
      : null,
    size: normalizeMapSize(size, modeFallbackSize),
    tags: Array.isArray(entry?.tags) ? entry.tags.map((tag) => String(tag)) : [],
  };
}

function normalizeObstacle(entry, index) {
  return {
    id: String(entry?.id || `obs_${index + 1}`),
    x: toNumber(entry?.x, 0),
    y: toNumber(entry?.y, 0),
    w: Math.max(1, toNumber(entry?.w, 1)),
    h: Math.max(1, toNumber(entry?.h, 1)),
  };
}

function normalizeResourceNode(entry, index) {
  const amount = Math.max(0, Math.round(toNumber(entry?.amount, entry?.maxAmount ?? 4000)));
  const maxAmount = Math.max(amount, Math.round(toNumber(entry?.maxAmount, amount)));

  return {
    id: String(entry?.id || `res_${index + 1}`),
    x: toNumber(entry?.x, 0),
    y: toNumber(entry?.y, 0),
    amount,
    maxAmount,
    radius: Math.max(6, toNumber(entry?.radius, 24)),
  };
}

function normalizeObjectiveNode(entry, index) {
  return {
    id: String(entry?.id || `obj_${index + 1}`),
    x: toNumber(entry?.x, 0),
    y: toNumber(entry?.y, 0),
    radius: Math.max(12, toNumber(entry?.radius, 48)),
    owner: null,
    progressA: 0,
    progressB: 0,
    incomeTimer: 0,
  };
}

function normalizeTerrainTheme(theme = {}) {
  const baseGradient = Array.isArray(theme.baseGradient) ? theme.baseGradient.slice(0, 3) : [];
  while (baseGradient.length < 3) {
    baseGradient.push(["#35513d", "#2a4535", "#1f3429"][baseGradient.length]);
  }

  const obstacleGradient = Array.isArray(theme.obstacleGradient) ? theme.obstacleGradient.slice(0, 2) : [];
  while (obstacleGradient.length < 2) {
    obstacleGradient.push(["#3c474d", "#2b3338"][obstacleGradient.length]);
  }

  return {
    id: String(theme.id || "classic"),
    baseGradient,
    gridColor: String(theme.gridColor || "rgba(255, 255, 255, 0.14)"),
    obstacleGradient,
    waterColor: String(theme.waterColor || "rgba(79, 132, 166, 0.36)"),
    waterEdge: String(theme.waterEdge || "rgba(191, 229, 247, 0.28)"),
    decalColor: String(theme.decalColor || "rgba(20, 29, 22, 0.2)"),
  };
}

function normalizeWaterBody(entry) {
  return {
    x: toNumber(entry?.x, 0),
    y: toNumber(entry?.y, 0),
    w: Math.max(1, toNumber(entry?.w, 1)),
    h: Math.max(1, toNumber(entry?.h, 1)),
    rotation: toNumber(entry?.rotation, 0),
  };
}

function normalizeScrubPatch(entry) {
  return {
    x: toNumber(entry?.x, 0),
    y: toNumber(entry?.y, 0),
    rx: Math.max(2, toNumber(entry?.rx, 12)),
    ry: Math.max(2, toNumber(entry?.ry, 8)),
  };
}

function normalizeMapDefinition(raw, mapId) {
  const width = Math.max(320, Math.round(toNumber(raw?.width, 1200)));
  const height = Math.max(240, Math.round(toNumber(raw?.height, 720)));

  return {
    mapId: String(raw?.mapId || mapId),
    name: String(raw?.name || mapId),
    description: String(raw?.description || ""),
    width,
    height,
    size: normalizeMapSize(raw?.size, classifyMapSize(width, height)),
    terrainLayers: Array.isArray(raw?.terrainLayers) ? raw.terrainLayers.map((layer) => String(layer)) : ["base", "obstacles", "resource", "objective"],
    passabilityGrid: {
      cellSize: Math.max(4, Math.round(toNumber(raw?.passabilityGrid?.cellSize, 10))),
    },
    terrainTheme: normalizeTerrainTheme(raw?.terrainTheme),
    waterBodies: Array.isArray(raw?.waterBodies) ? raw.waterBodies.map(normalizeWaterBody) : [],
    scrubPatches: Array.isArray(raw?.scrubPatches) ? raw.scrubPatches.map(normalizeScrubPatch) : [],
    obstacles: Array.isArray(raw?.obstacles)
      ? raw.obstacles.map((entry, index) => normalizeObstacle(entry, index))
      : [],
    resourceNodes: Array.isArray(raw?.resourceNodes)
      ? raw.resourceNodes.map((entry, index) => normalizeResourceNode(entry, index))
      : [],
    objectiveNodes: Array.isArray(raw?.objectiveNodes)
      ? raw.objectiveNodes.map((entry, index) => normalizeObjectiveNode(entry, index))
      : [],
    spawnProfiles: raw?.spawnProfiles && typeof raw.spawnProfiles === "object" ? deepClone(raw.spawnProfiles) : {},
    ambiance: raw?.ambiance && typeof raw.ambiance === "object" ? deepClone(raw.ambiance) : null,
  };
}

function mapThemeFamily(map) {
  const id = String(map?.terrainTheme?.id || map?.mapId || "").toLowerCase();
  if (/winter|frost|helion|avalanche|snow|ice/.test(id)) return "winter";
  if (/sable|dune|canyon|sunstorm|red_rock|desert/.test(id)) return "desert";
  if (/vesper|ember|basalt|obsidian|volcanic|cinder/.test(id)) return "volcanic";
  if (/urban|arcology|airfield|refinery|industrial|trade/.test(id)) return "industrial";
  if (/river|fjord|delta|blackwater/.test(id)) return "river";
  return "temperate";
}

function themePropPool(family) {
  if (family === "winter") {
    return ["ice_spire", "frost_tree", "snow_scrub", "wreck_panel", "radar_pole"];
  }
  if (family === "desert") {
    return ["dune_rock", "dry_scrub", "wreck_panel", "antenna_stub", "sand_drum"];
  }
  if (family === "volcanic") {
    return ["basalt_spire", "ash_scrub", "lava_vent", "wreck_panel", "pipe_stub"];
  }
  if (family === "industrial") {
    return ["pipe_stack", "crate_cluster", "antenna_stub", "radar_pole", "wreck_panel"];
  }
  if (family === "river") {
    return ["wet_tree", "boulder", "crate_cluster", "pipe_stack", "radar_pole"];
  }
  return ["boulder", "tree", "scrub", "crate_cluster", "radar_pole"];
}

function ambientCountForSize(size) {
  if (size === "large") return 72;
  if (size === "medium") return 56;
  return 40;
}

function clearOfBlockingContent(map, x, y, pad = 24) {
  for (const obstacle of map.obstacles || []) {
    if (
      x + pad > obstacle.x &&
      x - pad < obstacle.x + obstacle.w &&
      y + pad > obstacle.y &&
      y - pad < obstacle.y + obstacle.h
    ) {
      return false;
    }
  }

  for (const node of map.resourceNodes || []) {
    const dx = node.x - x;
    const dy = node.y - y;
    if (dx * dx + dy * dy < Math.pow((node.radius || 24) + pad, 2)) {
      return false;
    }
  }

  for (const obj of map.objectiveNodes || []) {
    const dx = obj.x - x;
    const dy = obj.y - y;
    if (dx * dx + dy * dy < Math.pow((obj.radius || 44) + pad + 10, 2)) {
      return false;
    }
  }
  return true;
}

function generateAmbientProps(map) {
  const family = mapThemeFamily(map);
  const pool = themePropPool(family);
  const count = ambientCountForSize(map.size);
  const seed = hashString(`${map.mapId}:${map.size}:${family}`);
  const rng = seededRng(seed);
  const props = [];

  const marginX = Math.max(26, Math.round(map.width * 0.04));
  const marginY = Math.max(26, Math.round(map.height * 0.04));
  const centerX = map.width / 2;
  const centerY = map.height / 2;

  let attempts = 0;
  while (props.length < count && attempts < count * 45) {
    attempts += 1;
    let x = marginX + rng() * (map.width - marginX * 2);
    let y = marginY + rng() * (map.height - marginY * 2);

    const edgeBias = rng();
    if (edgeBias < 0.34) {
      x = marginX + rng() * map.width * 0.14;
    } else if (edgeBias < 0.68) {
      x = map.width - marginX - rng() * map.width * 0.14;
    }

    const centerDist = Math.hypot(x - centerX, y - centerY);
    const centerRadius = Math.min(map.width, map.height) * 0.16;
    if (centerDist < centerRadius && rng() < 0.72) {
      continue;
    }

    const scale = 0.75 + rng() * 1.45;
    const pad = 14 + scale * 7;
    if (!clearOfBlockingContent(map, x, y, pad)) {
      continue;
    }

    const type = pool[Math.floor(rng() * pool.length)];
    const layer = rng() > 0.58 ? "back" : "mid";
    props.push({
      id: `amb_${props.length + 1}`,
      type,
      x: Math.round(x * 10) / 10,
      y: Math.round(y * 10) / 10,
      scale: Math.round(scale * 100) / 100,
      rot: Math.round((rng() * Math.PI * 2) * 1000) / 1000,
      layer,
      alpha: Math.round((0.18 + rng() * 0.26) * 1000) / 1000,
    });
  }

  return {
    family,
    props,
  };
}

function normalizeSpawnSlot(slotData, slot, fallbackX, fallbackY) {
  return {
    slot,
    x: Math.round(toNumber(slotData?.x, fallbackX)),
    y: Math.round(toNumber(slotData?.y, fallbackY)),
  };
}

function autoSpawnSlots(width, height, playersPerTeam) {
  const teamA = [];
  const teamB = [];
  for (let i = 0; i < playersPerTeam; i += 1) {
    const y = Math.round(((i + 1) * height) / (playersPerTeam + 1));
    teamA.push({ slot: i, x: 120, y });
    teamB.push({ slot: i, x: width - 120, y });
  }
  return { teamA, teamB };
}

function resolveSpawnSlots(mapDef, mode) {
  const playersPerTeam = playersPerTeamForMode(mode);
  const profile = mapDef.spawnProfiles?.[mode];
  if (!profile || !Array.isArray(profile.teamA) || !Array.isArray(profile.teamB)) {
    return autoSpawnSlots(mapDef.width, mapDef.height, playersPerTeam);
  }

  const fallback = autoSpawnSlots(mapDef.width, mapDef.height, playersPerTeam);
  const teamA = [];
  const teamB = [];

  for (let slot = 0; slot < playersPerTeam; slot += 1) {
    teamA.push(normalizeSpawnSlot(profile.teamA[slot], slot, fallback.teamA[slot].x, fallback.teamA[slot].y));
    teamB.push(normalizeSpawnSlot(profile.teamB[slot], slot, fallback.teamB[slot].x, fallback.teamB[slot].y));
  }

  return { teamA, teamB };
}

async function fetchJson(path) {
  const response = await fetch(path, { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`map_fetch_failed:${response.status}`);
  }
  return response.json();
}

async function loadMapDefinition(mapId) {
  if (!mapCache.has(mapId)) {
    const raw = await fetchJson(`/maps/${mapId}.json`);
    mapCache.set(mapId, normalizeMapDefinition(raw, mapId));
  }
  return deepClone(mapCache.get(mapId));
}

function legacyFallbackMap() {
  return normalizeMapDefinition(
    {
      mapId: "frontline_crucible",
      name: "Frontline Crucible",
      description: "Fallback battle map.",
      width: 1200,
      height: 720,
      terrainLayers: ["base", "obstacles", "resource", "objective"],
      passabilityGrid: { cellSize: 12 },
      obstacles: [
        { x: 420, y: 120, w: 120, h: 90 },
        { x: 670, y: 120, w: 120, h: 90 },
        { x: 520, y: 290, w: 160, h: 120 },
        { x: 420, y: 500, w: 120, h: 90 },
        { x: 670, y: 500, w: 120, h: 90 }
      ],
      resourceNodes: [
        { id: "res_a1", x: 190, y: 160, amount: 4200, radius: 24 },
        { id: "res_a2", x: 230, y: 550, amount: 4200, radius: 24 },
        { id: "res_b1", x: 1010, y: 160, amount: 4200, radius: 24 },
        { id: "res_b2", x: 970, y: 550, amount: 4200, radius: 24 },
        { id: "res_mid_1", x: 600, y: 180, amount: 3600, radius: 24 },
        { id: "res_mid_2", x: 600, y: 540, amount: 3600, radius: 24 }
      ],
      objectiveNodes: [
        { id: "obj_top", x: 600, y: 110, radius: 48 },
        { id: "obj_mid", x: 600, y: 360, radius: 58 },
        { id: "obj_bot", x: 600, y: 610, radius: 48 }
      ]
    },
    "frontline_crucible"
  );
}

function hydrateMap(mapDef, mode) {
  const map = deepClone(mapDef);
  map.spawnSlots = resolveSpawnSlots(map, mode);
  map.resourceNodes = map.resourceNodes.map((node, index) => ({
    id: node.id || `res_${index + 1}`,
    x: toNumber(node.x, 0),
    y: toNumber(node.y, 0),
    amount: Math.max(0, Math.round(toNumber(node.amount, node.maxAmount ?? 4000))),
    maxAmount: Math.max(1, Math.round(toNumber(node.maxAmount, node.amount ?? 4000))),
    radius: Math.max(6, toNumber(node.radius, 24)),
  }));

  map.objectiveNodes = map.objectiveNodes.map((obj, index) => ({
    id: obj.id || `obj_${index + 1}`,
    x: toNumber(obj.x, 0),
    y: toNumber(obj.y, 0),
    radius: Math.max(12, toNumber(obj.radius, 48)),
    owner: null,
    progressA: 0,
    progressB: 0,
    incomeTimer: 0,
  }));

  map.ambiance = map.ambiance || generateAmbientProps(map);
  if (!Array.isArray(map.ambiance?.props)) {
    map.ambiance = generateAmbientProps(map);
  }

  return map;
}

export function playersPerTeamForMode(mode) {
  if (mode === "3v3") return 3;
  if (mode === "2v2") return 2;
  return 1;
}

export function mapSupportsMode(mapMeta, mode) {
  return Array.isArray(mapMeta?.supportedModes) && mapMeta.supportedModes.includes(mode);
}

export function mapSupportsSize(mapMeta, size = "any") {
  if (size === "any") {
    return true;
  }
  return normalizeMapSize(mapMeta?.size) === normalizeMapSize(size);
}

export function chooseMapForMode(catalog, mode, preferredMapId = null, preferredSize = "any") {
  if (!Array.isArray(catalog) || catalog.length === 0) {
    return null;
  }

  const compatible = catalog.filter((meta) => mapSupportsMode(meta, mode) && mapSupportsSize(meta, preferredSize));
  if (compatible.length === 0 && preferredSize !== "any") {
    return chooseMapForMode(catalog, mode, preferredMapId, "any");
  }
  const source = compatible.length > 0 ? compatible : catalog;

  if (preferredMapId) {
    const preferred = source.find(
      (meta) => meta.mapId === preferredMapId && mapSupportsMode(meta, mode) && mapSupportsSize(meta, preferredSize)
    );
    if (preferred) {
      return preferred;
    }
  }

  const byMode = source.find(
    (meta) => meta.recommendedMode === mode && mapSupportsMode(meta, mode) && mapSupportsSize(meta, preferredSize)
  );
  if (byMode) {
    return byMode;
  }

  const firstSupported = source.find((meta) => mapSupportsMode(meta, mode) && mapSupportsSize(meta, preferredSize));
  if (firstSupported) {
    return firstSupported;
  }

  return source[0];
}

export async function listMapCatalog() {
  if (!manifestCache) {
    const raw = await fetchJson(MANIFEST_PATH);
    const maps = Array.isArray(raw?.maps) ? raw.maps : [];
    manifestCache = maps.map((entry, index) => normalizeMapMeta(entry, index));
  }

  return manifestCache.map((meta) => ({
    ...meta,
    supportedModes: [...meta.supportedModes],
    size: meta.size,
    tags: [...meta.tags],
  }));
}

export async function createMap(mode, preferredMapId = null) {
  try {
    const catalog = await listMapCatalog();
    const selectedMeta = chooseMapForMode(catalog, mode, preferredMapId);
    if (selectedMeta) {
      const definition = await loadMapDefinition(selectedMeta.mapId);
      return hydrateMap(definition, mode);
    }
  } catch {
    // Fall back to a local built-in map when map catalog loading fails.
  }

  return hydrateMap(legacyFallbackMap(), mode);
}

export function isBlocked(map, x, y, radius = 0) {
  if (x < radius || y < radius || x > map.width - radius || y > map.height - radius) {
    return true;
  }

  for (const obstacle of map.obstacles) {
    if (
      x + radius > obstacle.x &&
      x - radius < obstacle.x + obstacle.w &&
      y + radius > obstacle.y &&
      y - radius < obstacle.y + obstacle.h
    ) {
      return true;
    }
  }
  return false;
}

export function clampToMap(map, x, y) {
  return {
    x: Math.max(0, Math.min(map.width, x)),
    y: Math.max(0, Math.min(map.height, y)),
  };
}

export function findNearestResourceNode(map, x, y) {
  let best = null;
  let bestDistSq = Number.POSITIVE_INFINITY;
  for (const node of map.resourceNodes) {
    if (node.amount <= 0) continue;
    const dx = node.x - x;
    const dy = node.y - y;
    const d2 = dx * dx + dy * dy;
    if (d2 < bestDistSq) {
      bestDistSq = d2;
      best = node;
    }
  }
  return best;
}

export function findNearestObjective(map, x, y) {
  let best = null;
  let bestDistSq = Number.POSITIVE_INFINITY;
  for (const obj of map.objectiveNodes) {
    const dx = obj.x - x;
    const dy = obj.y - y;
    const d2 = dx * dx + dy * dy;
    if (d2 < bestDistSq) {
      bestDistSq = d2;
      best = obj;
    }
  }
  return best;
}
