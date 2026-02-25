const THREE_MODULE_SOURCES = Object.freeze([
  "/vendor/three.module.js",
  "https://unpkg.com/three@0.164.1/build/three.module.js",
]);
const MODULE_LOAD_TIMEOUT_MS = 6000;

const TEAM_COLORS = {
  teamA: 0x56d7ff,
  teamB: 0xff8e73,
};

const DEAD_COLOR = 0x2a2f35;

function toWorld(map, x, y) {
  return {
    x: Number(x) - map.width / 2,
    z: Number(y) - map.height / 2,
  };
}

function heading(unit) {
  const tx = Number.isFinite(unit.targetX) ? unit.targetX : unit.x;
  const ty = Number.isFinite(unit.targetY) ? unit.targetY : unit.y;
  const dx = tx - unit.x;
  const dy = ty - unit.y;
  if (dx * dx + dy * dy < 4) {
    return 0;
  }
  return Math.atan2(dy, dx);
}

function unitClass(unitIdRaw) {
  const unitId = String(unitIdRaw || "").toLowerCase();
  if (unitId === "hq") return "hq";
  if (unitId === "worker") return "worker";
  if (/(gunship|vtol|bomber|fighter|rotorcraft|drone|talon|kite|aurora|snowhawk|stormhawk)/.test(unitId)) return "air";
  if (/(howitzer|battery|mortar|platform|rocket|siege|flak|missile|sam)/.test(unitId)) return "artillery";
  if (/(bike|buggy|technical|truck|car|apc|ifv|sled|raider|scout)/.test(unitId)) return "raider";
  if (/(tank|carrier|crawler|colossus|juggernaut|walker|mbt|ram|spearhead|glacier|inferno|crucible)/.test(unitId)) return "armor";
  if (/(sniper|operative|trooper|sapper|pike|lancer|rifle|infantry|shade|cell|team)/.test(unitId)) return "infantry";
  if (/(node|array|forge|command|bastion|platform)/.test(unitId)) return "structure";
  return "infantry";
}

function unitGeometry(THREE, unitId) {
  const id = String(unitId || "").toLowerCase();
  const cls = unitClass(id);
  if (cls === "worker") return new THREE.ConeGeometry(4.8, 11, 8);
  if (cls === "hq") return new THREE.BoxGeometry(38, 17, 34);
  if (cls === "air") {
    if (/(bomber|carrier|storm|aurora)/.test(id)) return new THREE.BoxGeometry(18, 4, 21);
    if (/(drone|scout)/.test(id)) return new THREE.SphereGeometry(5.6, 9, 7);
    return new THREE.OctahedronGeometry(7.6, 0);
  }
  if (cls === "artillery") {
    if (/(battery|platform|sam)/.test(id)) return new THREE.CylinderGeometry(6.2, 9, 8.8, 8);
    return new THREE.CylinderGeometry(5.4, 8.4, 9.2, 8);
  }
  if (cls === "raider") {
    if (/(bike)/.test(id)) return new THREE.CapsuleGeometry(3.1, 7.6, 4, 8);
    return new THREE.BoxGeometry(11.5, 5.1, 15.4);
  }
  if (cls === "armor") {
    if (/(colossus|juggernaut|atlas|inferno|glacier)/.test(id)) return new THREE.BoxGeometry(18, 9.6, 23);
    return new THREE.BoxGeometry(15.5, 8, 19.5);
  }
  if (cls === "structure") return new THREE.DodecahedronGeometry(7, 0);
  if (id === "rifle") return new THREE.BoxGeometry(7, 8, 7);
  if (id === "tank") return new THREE.BoxGeometry(13, 7, 18);
  return new THREE.IcosahedronGeometry(6.2, 0);
}

function unitBaseHeight(unitId) {
  const cls = unitClass(unitId);
  if (cls === "hq") return 10;
  if (cls === "air") return 16;
  if (cls === "artillery") return 5.2;
  if (cls === "armor") return 5.4;
  if (cls === "raider") return 4.2;
  if (cls === "worker") return 3.5;
  return 4.7;
}

function mapVisualProfile(map) {
  const family = String(map?.ambiance?.family || "").toLowerCase();
  if (family === "winter") {
    return {
      clearColor: 0x162738,
      ground: 0x3f5668,
      fogColor: 0x102032,
      fogDensity: 0.00072,
      obstacle: 0x293646,
      gridMajor: 0x6f8eab,
      gridMinor: 0x2a3f55,
      keyLight: 0xd9ecff,
    };
  }
  if (family === "desert") {
    return {
      clearColor: 0x231b16,
      ground: 0x5e5344,
      fogColor: 0x251c16,
      fogDensity: 0.00058,
      obstacle: 0x4a3e33,
      gridMajor: 0x8d7f68,
      gridMinor: 0x3b342b,
      keyLight: 0xffe2bc,
    };
  }
  if (family === "volcanic") {
    return {
      clearColor: 0x23161a,
      ground: 0x43363a,
      fogColor: 0x251419,
      fogDensity: 0.00076,
      obstacle: 0x33262a,
      gridMajor: 0x7c5f64,
      gridMinor: 0x32262a,
      keyLight: 0xffcfb3,
    };
  }
  if (family === "industrial") {
    return {
      clearColor: 0x101a28,
      ground: 0x374554,
      fogColor: 0x111a27,
      fogDensity: 0.00062,
      obstacle: 0x243140,
      gridMajor: 0x64819d,
      gridMinor: 0x233547,
      keyLight: 0xe2eeff,
    };
  }
  if (family === "river") {
    return {
      clearColor: 0x13252c,
      ground: 0x3f5358,
      fogColor: 0x13232b,
      fogDensity: 0.00064,
      obstacle: 0x2f3f44,
      gridMajor: 0x6c8795,
      gridMinor: 0x2a3d44,
      keyLight: 0xdbf2ff,
    };
  }
  return {
    clearColor: 0x121e2d,
    ground: 0x364857,
    fogColor: 0x0f1622,
    fogDensity: 0.0006,
    obstacle: 0x273241,
    gridMajor: 0x5f7795,
    gridMinor: 0x243449,
    keyLight: 0xe7f1ff,
  };
}

function buildMaterial(THREE, teamId, isDead = false) {
  const color = isDead ? DEAD_COLOR : TEAM_COLORS[teamId] || 0xb3c4d8;
  return new THREE.MeshStandardMaterial({
    color,
    metalness: 0.28,
    roughness: 0.62,
    transparent: true,
    opacity: isDead ? 0.45 : 1,
    emissive: isDead ? 0x090b0d : 0x111a25,
    emissiveIntensity: isDead ? 0.08 : 0.22,
  });
}

function ambientPropStyle(type) {
  if (type === "tree" || type === "wet_tree" || type === "frost_tree") {
    return { geometry: "cone", color: 0x6b8b74, y: 6 };
  }
  if (type === "ice_spire") {
    return { geometry: "octa", color: 0xb4d3ef, y: 6 };
  }
  if (type === "dune_rock" || type === "boulder" || type === "basalt_spire") {
    return { geometry: "dodeca", color: 0x5e5750, y: 4 };
  }
  if (type === "pipe_stack" || type === "pipe_stub" || type === "radar_pole" || type === "antenna_stub") {
    return { geometry: "cylinder", color: 0x6d8098, y: 5 };
  }
  if (type === "crate_cluster" || type === "sand_drum" || type === "wreck_panel") {
    return { geometry: "box", color: 0x85715b, y: 3.8 };
  }
  if (type === "lava_vent") {
    return { geometry: "torus", color: 0xbf6541, y: 3.2 };
  }
  return { geometry: "sphere", color: 0x687b68, y: 3.6 };
}

function ambientPropGeometry(THREE, style, scale = 1) {
  const s = Math.max(0.4, scale);
  if (style.geometry === "cone") return new THREE.ConeGeometry(3.4 * s, 12 * s, 6);
  if (style.geometry === "octa") return new THREE.OctahedronGeometry(4.2 * s, 0);
  if (style.geometry === "dodeca") return new THREE.DodecahedronGeometry(3.9 * s, 0);
  if (style.geometry === "cylinder") return new THREE.CylinderGeometry(1.2 * s, 1.8 * s, 11 * s, 8);
  if (style.geometry === "torus") return new THREE.TorusGeometry(3.4 * s, 1.1 * s, 7, 20);
  if (style.geometry === "box") return new THREE.BoxGeometry(6.4 * s, 3.4 * s, 5.2 * s);
  return new THREE.SphereGeometry(3 * s, 8, 8);
}

function timeoutError(source) {
  const err = new Error(`three_module_timeout:${source}`);
  err.name = "ThreeModuleTimeout";
  return err;
}

function importWithTimeout(source) {
  let timerId = null;
  const timeout = new Promise((_, reject) => {
    timerId = setTimeout(() => reject(timeoutError(source)), MODULE_LOAD_TIMEOUT_MS);
  });
  return Promise.race([import(source), timeout]).finally(() => {
    if (timerId != null) {
      clearTimeout(timerId);
    }
  });
}

async function loadThreeModule() {
  const failures = [];
  for (const source of THREE_MODULE_SOURCES) {
    try {
      return await importWithTimeout(source);
    } catch (error) {
      failures.push(`${source}:${error?.name || "Error"}`);
    }
  }
  const joined = failures.join("|");
  const err = new Error(`three_load_failed:${joined}`);
  err.name = "ThreeModuleLoadFailed";
  throw err;
}

export async function createRender3D(canvas) {
  let THREE;
  try {
    THREE = await loadThreeModule();
  } catch (error) {
    return {
      ok: false,
      reason: "three_load_failed",
      error,
    };
  }

  const renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: true,
    alpha: true,
    powerPreference: "high-performance",
  });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.setClearColor(0x121e2d, 1);

  const scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0x0f1622, 0.00075);

  const camera = new THREE.OrthographicCamera(-600, 600, 360, -360, 0.1, 4000);
  camera.position.set(0, 980, 0.01);
  camera.up.set(0, 0, -1);
  camera.lookAt(0, 0, 0);

  const ambient = new THREE.HemisphereLight(0xb8dbff, 0x0a0e15, 0.82);
  scene.add(ambient);
  const keyLight = new THREE.DirectionalLight(0xe7f1ff, 1.12);
  keyLight.position.set(280, 460, 160);
  scene.add(keyLight);
  const fillLight = new THREE.DirectionalLight(0x89a8c2, 0.35);
  fillLight.position.set(-220, 240, -220);
  scene.add(fillLight);

  const world = {
    mapId: null,
    map: null,
    staticGroup: new THREE.Group(),
    dynamicGroup: new THREE.Group(),
    overlayGroup: new THREE.Group(),
    unitMeshes: new Map(),
    objectiveMeshes: new Map(),
    resourceMeshes: new Map(),
    strikeMeshes: new Map(),
  };
  scene.add(world.staticGroup);
  scene.add(world.dynamicGroup);
  scene.add(world.overlayGroup);

  let contextLost = false;
  const onContextLost = (event) => {
    event.preventDefault();
    contextLost = true;
  };
  const onContextRestored = () => {
    contextLost = false;
    if (world.map) {
      buildMap(world.map);
    }
  };
  canvas.addEventListener("webglcontextlost", onContextLost, false);
  canvas.addEventListener("webglcontextrestored", onContextRestored, false);

  function disposeObject(node) {
    for (const child of [...(node.children || [])]) {
      node.remove(child);
      disposeObject(child);
    }
    if (node.geometry) node.geometry.dispose();
    if (node.material) {
      if (Array.isArray(node.material)) {
        for (const material of node.material) material.dispose?.();
      } else {
        node.material.dispose?.();
      }
    }
  }

  function clearGroup(group) {
    for (const child of [...group.children]) {
      group.remove(child);
      disposeObject(child);
    }
  }

  function resize() {
    const width = Math.max(1, canvas.clientWidth || canvas.width || 1200);
    const height = Math.max(1, canvas.clientHeight || canvas.height || 720);
    renderer.setSize(width, height, false);

    const map = world.map || { width: 1200, height: 720 };
    const aspect = width / height;
    const zoom = 0.82;
    const desiredWidth = map.width * zoom;
    const desiredHeight = map.height * zoom;

    if (aspect > desiredWidth / desiredHeight) {
      const halfHeight = desiredHeight / 2;
      const halfWidth = halfHeight * aspect;
      camera.left = -halfWidth;
      camera.right = halfWidth;
      camera.top = halfHeight;
      camera.bottom = -halfHeight;
    } else {
      const halfWidth = desiredWidth / 2;
      const halfHeight = halfWidth / aspect;
      camera.left = -halfWidth;
      camera.right = halfWidth;
      camera.top = halfHeight;
      camera.bottom = -halfHeight;
    }
    camera.updateProjectionMatrix();
  }

  function buildMap(map) {
    world.map = map;
    world.mapId = map.mapId;
    clearGroup(world.staticGroup);
    world.objectiveMeshes.clear();
    world.resourceMeshes.clear();
    const profile = mapVisualProfile(map);
    scene.fog = new THREE.FogExp2(profile.fogColor, profile.fogDensity);
    keyLight.color.setHex(profile.keyLight);
    renderer.setClearColor(profile.clearColor, 1);

    const groundGeo = new THREE.PlaneGeometry(map.width, map.height, 1, 1);
    const groundMat = new THREE.MeshStandardMaterial({
      color: profile.ground,
      metalness: 0.02,
      roughness: 0.94,
      emissive: 0x131b24,
      emissiveIntensity: 0.17,
    });
    const ground = new THREE.Mesh(groundGeo, groundMat);
    ground.rotation.x = -Math.PI / 2;
    ground.position.set(0, 0, 0);
    world.staticGroup.add(ground);

    const grid = new THREE.GridHelper(map.width, Math.floor(map.width / 80), profile.gridMajor, profile.gridMinor);
    grid.rotation.x = Math.PI / 2;
    grid.position.set(0, 0.12, 0);
    world.staticGroup.add(grid);

    for (const obstacle of map.obstacles || []) {
      const { x, z } = toWorld(map, obstacle.x + obstacle.w / 2, obstacle.y + obstacle.h / 2);
      const geo = new THREE.BoxGeometry(obstacle.w, 20, obstacle.h);
      const mat = new THREE.MeshStandardMaterial({
        color: profile.obstacle,
        roughness: 0.84,
        metalness: 0.08,
      });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(x, 10, z);
      world.staticGroup.add(mesh);
    }

    for (const objective of map.objectiveNodes || []) {
      const { x, z } = toWorld(map, objective.x, objective.y);
      const geo = new THREE.TorusGeometry(Math.max(8, objective.radius * 0.22), 2, 8, 32);
      const mat = new THREE.MeshStandardMaterial({
        color: 0xcad8e6,
        emissive: 0x243241,
        emissiveIntensity: 0.35,
      });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.rotation.x = -Math.PI / 2;
      mesh.position.set(x, 1.4, z);
      world.staticGroup.add(mesh);
      world.objectiveMeshes.set(objective.id, mesh);
    }

    for (const node of map.resourceNodes || []) {
      const { x, z } = toWorld(map, node.x, node.y);
      const geo = new THREE.CylinderGeometry(4, 6, 8, 8);
      const mat = new THREE.MeshStandardMaterial({
        color: 0xe5c45b,
        emissive: 0x765f1e,
        emissiveIntensity: 0.48,
      });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(x, 4.2, z);
      world.staticGroup.add(mesh);
      world.resourceMeshes.set(node.id, mesh);
    }

    for (const prop of map.ambiance?.props || []) {
      const { x, z } = toWorld(map, prop.x, prop.y);
      const style = ambientPropStyle(prop.type);
      const geo = ambientPropGeometry(THREE, style, prop.scale || 1);
      const layer = prop.layer === "back" ? "back" : "mid";
      const layerScale = layer === "back" ? 0.84 : 1.06;
      const opacityScale = layer === "back" ? 0.74 : 1.12;
      const mat = new THREE.MeshStandardMaterial({
        color: style.color,
        roughness: 0.82,
        metalness: style.geometry === "cylinder" || style.geometry === "torus" ? 0.3 : 0.1,
        transparent: true,
        opacity: Math.max(0.14, Math.min(0.68, Number(prop.alpha || 0.4) * opacityScale)),
      });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.scale.setScalar(layerScale);
      mesh.position.set(x, style.y * layerScale + (layer === "back" ? -0.9 : 0.45), z);
      mesh.rotation.y = Number(prop.rot || 0);
      if (style.geometry === "torus") {
        mesh.rotation.x = -Math.PI / 2;
      }
      world.staticGroup.add(mesh);
      if (style.geometry === "cone") {
        const trunk = new THREE.Mesh(
          new THREE.CylinderGeometry(0.75, 1.1, 4.6, 6),
          new THREE.MeshStandardMaterial({
            color: 0x534534,
            roughness: 0.92,
            metalness: 0.02,
            transparent: true,
            opacity: Math.max(0.2, mat.opacity * 0.8),
          }),
        );
        trunk.position.set(x, 2.4 + (layer === "back" ? -0.5 : 0), z);
        world.staticGroup.add(trunk);
      }
    }

    resize();
  }

  function syncUnits(state) {
    const map = world.map;
    if (!map) return;

    const seen = new Set();
    for (const unit of state.units || []) {
      seen.add(unit.id);
      let mesh = world.unitMeshes.get(unit.id);
      if (!mesh) {
        const geo = unitGeometry(THREE, unit.unitId);
        const mat = buildMaterial(THREE, unit.teamId, unit.hp <= 0);
        mesh = new THREE.Mesh(geo, mat);
        const markerGeo = new THREE.RingGeometry(6, 8.4, 22);
        const markerMat = new THREE.MeshBasicMaterial({
          color: TEAM_COLORS[unit.teamId] || 0xb3c4d8,
          transparent: true,
          opacity: 0.48,
          side: THREE.DoubleSide,
        });
        const marker = new THREE.Mesh(markerGeo, markerMat);
        marker.rotation.x = -Math.PI / 2;
        marker.position.y = -unitBaseHeight(unit.unitId) + 0.36;
        marker.renderOrder = 2;
        mesh.add(marker);
        mesh.userData.marker = marker;
        world.dynamicGroup.add(mesh);
        world.unitMeshes.set(unit.id, mesh);
      }

      const { x, z } = toWorld(map, unit.x, unit.y);
      const cls = unitClass(unit.unitId);
      const seed = mesh.userData.seed || (Number(String(unit.id).replace(/\D+/g, "").slice(-4)) || 1);
      mesh.userData.seed = seed;
      const t = Number(state.clock || 0);
      const bob = cls === "air" ? Math.sin(t * 2.4 + seed * 0.37) * 1.55 : 0;
      const y = unitBaseHeight(unit.unitId) + bob;
      mesh.position.set(x, y, z);
      const scale = cls === "hq" ? 1.25 : cls === "air" ? 1.42 : cls === "artillery" ? 1.28 : cls === "armor" ? 1.2 : 1.14;
      mesh.scale.setScalar(scale);
      mesh.rotation.y = -heading(unit);
      mesh.rotation.z = cls === "air" ? Math.sin(t * 1.75 + seed * 0.29) * 0.06 : 0;

      const dead = unit.hp <= 0;
      const material = mesh.material;
      const targetColor = dead ? DEAD_COLOR : TEAM_COLORS[unit.teamId] || 0xb3c4d8;
      material.color.setHex(targetColor);
      material.opacity = dead ? 0.45 : 0.98;
      material.transparent = dead;
      const marker = mesh.userData.marker;
      if (marker) {
        const markerScale = cls === "hq" ? 2.7 : cls === "armor" ? 1.9 : cls === "air" ? 1.6 : 1.35;
        marker.scale.setScalar(markerScale);
        marker.material.color.setHex(targetColor);
        marker.material.opacity = dead ? 0.14 : unit.selected ? 0.76 : 0.48;
      }

      const hpRatio = Math.max(0, Math.min(1, unit.hp / Math.max(1, unit.maxHp || 1)));
      material.emissive.setHex(unit.selected ? 0x7bc6ff : 0x0d131d);
      material.emissiveIntensity = unit.selected ? 0.64 : 0.24 + hpRatio * 0.22;
    }

    for (const [id, mesh] of world.unitMeshes.entries()) {
      if (seen.has(id)) continue;
      world.dynamicGroup.remove(mesh);
      disposeObject(mesh);
      world.unitMeshes.delete(id);
    }
  }

  function syncObjectives(state) {
    const map = world.map;
    if (!map) return;

    for (const objective of map.objectiveNodes || []) {
      const mesh = world.objectiveMeshes.get(objective.id);
      if (!mesh) continue;
      if (objective.owner === "teamA") {
        mesh.material.color.setHex(TEAM_COLORS.teamA);
      } else if (objective.owner === "teamB") {
        mesh.material.color.setHex(TEAM_COLORS.teamB);
      } else {
        mesh.material.color.setHex(0xcad8e6);
      }
    }

    for (const node of map.resourceNodes || []) {
      const mesh = world.resourceMeshes.get(node.id);
      if (!mesh) continue;
      const ratio = Math.max(0.12, Math.min(1, node.amount / Math.max(1, node.maxAmount || 1)));
      mesh.scale.y = ratio;
      mesh.position.y = 2 + ratio * 4;
      mesh.material.opacity = ratio > 0.2 ? 0.98 : 0.55;
      mesh.material.transparent = ratio <= 0.2;
    }
  }

  function syncStrikes(state) {
    const map = world.map;
    if (!map) return;

    const seen = new Set();
    for (const strike of state.abilities?.pendingStrikes || []) {
      seen.add(strike.id);
      let mesh = world.strikeMeshes.get(strike.id);
      if (!mesh) {
        const geo = new THREE.RingGeometry(Math.max(6, strike.radius - 2), strike.radius + 2, 48);
        const mat = new THREE.MeshBasicMaterial({
          color: strike.teamId === "teamA" ? TEAM_COLORS.teamA : TEAM_COLORS.teamB,
          transparent: true,
          opacity: 0.65,
          side: THREE.DoubleSide,
        });
        mesh = new THREE.Mesh(geo, mat);
        mesh.rotation.x = -Math.PI / 2;
        world.overlayGroup.add(mesh);
        world.strikeMeshes.set(strike.id, mesh);
      }
      const { x, z } = toWorld(map, strike.x, strike.y);
      mesh.position.set(x, 1.5, z);
    }

    for (const [id, mesh] of world.strikeMeshes.entries()) {
      if (seen.has(id)) continue;
      world.overlayGroup.remove(mesh);
      mesh.geometry.dispose();
      mesh.material.dispose();
      world.strikeMeshes.delete(id);
    }
  }

  function render(state) {
    if (!state?.map) return;
    if (contextLost) return;
    if (state.map.mapId !== world.mapId) {
      buildMap(state.map);
    }
    syncObjectives(state);
    syncUnits(state);
    syncStrikes(state);
    renderer.render(scene, camera);
  }

  function dispose() {
    clearGroup(world.staticGroup);
    clearGroup(world.dynamicGroup);
    clearGroup(world.overlayGroup);
    world.unitMeshes.clear();
    world.objectiveMeshes.clear();
    world.resourceMeshes.clear();
    world.strikeMeshes.clear();
    canvas.removeEventListener("webglcontextlost", onContextLost, false);
    canvas.removeEventListener("webglcontextrestored", onContextRestored, false);
    renderer.dispose();
  }

  resize();

  return {
    ok: true,
    render,
    resize,
    dispose,
  };
}
