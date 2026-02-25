const TEAM_SIGNAL_COLORS = {
  teamA: ["#56d6ff", "#65f7b8", "#b7b2ff"],
  teamB: ["#ff8368", "#ffbb67", "#ffd978"],
};

export const SKIN_THEMES = Object.freeze({
  iron_republic: {
    id: "iron_republic",
    label: "Iron Republic",
    description: "Gunmetal armor, amber panels, frontline utility markings.",
    unitSkins: {
      worker: { base: "#6f7a82", panel: "#8f9ba5", trim: "#c9a656", stripe: "#d7be72", glow: "#ffdf8d" },
      rifle: { base: "#6a747d", panel: "#8a959d", trim: "#e1d5b1", stripe: "#cbb17b", glow: "#fff0c1" },
      tank: { base: "#556066", panel: "#77848f", trim: "#b48d52", stripe: "#d5b06b", glow: "#ffd179" },
      hq: { base: "#535f66", panel: "#73828a", trim: "#c09a5a", stripe: "#ddba77", glow: "#ffd682" },
    },
  },
  dust_raiders: {
    id: "dust_raiders",
    label: "Dust Raiders",
    description: "Desert steel, worn paint, hazard striping and sun-baked plating.",
    unitSkins: {
      worker: { base: "#8a705b", panel: "#aa876f", trim: "#d5b27b", stripe: "#f1d288", glow: "#ffe2a5" },
      rifle: { base: "#7f6652", panel: "#a08068", trim: "#d5c09f", stripe: "#d9aa66", glow: "#fff1c8" },
      tank: { base: "#745f4b", panel: "#957a60", trim: "#c79b64", stripe: "#e8bb72", glow: "#ffd889" },
      hq: { base: "#6f5947", panel: "#8c715a", trim: "#c3915c", stripe: "#e1ad63", glow: "#ffcb73" },
    },
  },
  midnight_foundry: {
    id: "midnight_foundry",
    label: "Midnight Foundry",
    description: "Dark industrial casing with heated-orange seams and reactor glow.",
    unitSkins: {
      worker: { base: "#4d5562", panel: "#6a7482", trim: "#d48d52", stripe: "#eea96e", glow: "#ffbe81" },
      rifle: { base: "#474f5b", panel: "#626d79", trim: "#d1c9b8", stripe: "#b78f64", glow: "#fff2df" },
      tank: { base: "#3f4853", panel: "#596673", trim: "#ca7f47", stripe: "#e69762", glow: "#ffb26a" },
      hq: { base: "#3c4650", panel: "#55626e", trim: "#bc7641", stripe: "#de8e57", glow: "#ffa95f" },
    },
  },
  glacial_front: {
    id: "glacial_front",
    label: "Glacial Front",
    description: "Cold composite armor, frosted trims, clean high-contrast readability.",
    unitSkins: {
      worker: { base: "#788995", panel: "#9eb2bf", trim: "#bdd8e4", stripe: "#d5e8f0", glow: "#dff8ff" },
      rifle: { base: "#6e7f8b", panel: "#96aab9", trim: "#e5ecef", stripe: "#c3dce5", glow: "#f4fdff" },
      tank: { base: "#647681", panel: "#8fa5b4", trim: "#b7d0da", stripe: "#c9e1e9", glow: "#d6f3fb" },
      hq: { base: "#5f717d", panel: "#879cab", trim: "#afc6d3", stripe: "#c6dde8", glow: "#d2eff8" },
    },
  },
});

const FALLBACK_THEME_ID = "iron_republic";

export const DEFAULT_SKIN_THEMES = Object.freeze({
  teamA: "iron_republic",
  teamB: "dust_raiders",
});

const ALL_THEME_IDS = Object.keys(SKIN_THEMES);

function clamp01(value) {
  return Math.max(0, Math.min(1, value));
}

function hexToRgb(hex) {
  const normalized = hex.replace("#", "");
  if (normalized.length !== 6) {
    return { r: 128, g: 128, b: 128 };
  }
  return {
    r: parseInt(normalized.slice(0, 2), 16),
    g: parseInt(normalized.slice(2, 4), 16),
    b: parseInt(normalized.slice(4, 6), 16),
  };
}

function rgbToHex({ r, g, b }) {
  return `#${[r, g, b]
    .map((value) => Math.max(0, Math.min(255, Math.round(value))).toString(16).padStart(2, "0"))
    .join("")}`;
}

function mixHex(a, b, ratio) {
  const t = clamp01(ratio);
  const c1 = hexToRgb(a);
  const c2 = hexToRgb(b);
  return rgbToHex({
    r: c1.r + (c2.r - c1.r) * t,
    g: c1.g + (c2.g - c1.g) * t,
    b: c1.b + (c2.b - c1.b) * t,
  });
}

function normalizeThemeId(themeId) {
  if (themeId && SKIN_THEMES[themeId]) {
    return themeId;
  }
  return FALLBACK_THEME_ID;
}

function hpRatio(unit) {
  if (!unit || !unit.maxHp) return 1;
  return clamp01(unit.hp / unit.maxHp);
}

export function damageStage(unit) {
  const ratio = hpRatio(unit);
  if (ratio <= 0.33) return "critical";
  if (ratio <= 0.7) return "damaged";
  return "healthy";
}

export function normalizeSkinThemes(value = {}) {
  return {
    teamA: normalizeThemeId(value.teamA || DEFAULT_SKIN_THEMES.teamA),
    teamB: normalizeThemeId(value.teamB || DEFAULT_SKIN_THEMES.teamB),
  };
}

export function listSkinThemes() {
  return ALL_THEME_IDS.map((id) => {
    const entry = SKIN_THEMES[id];
    return {
      id,
      label: entry.label,
      description: entry.description,
    };
  });
}

export function skinThemeLabel(themeId) {
  const normalized = normalizeThemeId(themeId);
  return SKIN_THEMES[normalized].label;
}

function themeForUnit(unit) {
  const themeId = normalizeThemeId(unit?.skinThemeId || "");
  return SKIN_THEMES[themeId];
}

function baseMaterial(theme, unitId) {
  return (
    theme.unitSkins[unitId] ||
    theme.unitSkins.rifle || {
      base: "#6f7a82",
      panel: "#9baab0",
      trim: "#ceb074",
      stripe: "#e2c791",
      glow: "#ffe9b8",
    }
  );
}

function wearRatioForStage(stage) {
  if (stage === "critical") return 0.45;
  if (stage === "damaged") return 0.22;
  return 0;
}

function sootRatioForStage(stage) {
  if (stage === "critical") return 0.3;
  if (stage === "damaged") return 0.14;
  return 0;
}

export function teamSignalColor(teamId, slotIndex = 0) {
  const palette = TEAM_SIGNAL_COLORS[teamId] || ["#d0d0d0"];
  return palette[slotIndex % palette.length];
}

export function unitSkinMaterial(unit) {
  const theme = themeForUnit(unit);
  const stage = damageStage(unit);
  const wear = wearRatioForStage(stage);
  const soot = sootRatioForStage(stage);
  const source = baseMaterial(theme, unit.unitId);

  return {
    themeId: theme.id,
    themeLabel: theme.label,
    stage,
    base: mixHex(source.base, "#4b3c35", wear),
    panel: mixHex(source.panel, "#533e35", wear * 0.9),
    trim: mixHex(source.trim, "#5a3f33", wear * 0.65),
    stripe: mixHex(source.stripe, "#4a3228", wear * 0.65),
    glow: mixHex(source.glow, "#8e7d65", wear * 0.35),
    shadow: mixHex(source.base, "#10181f", 0.55 + soot),
    teamSignal: teamSignalColor(unit.teamId, unit.slotIndex),
  };
}
