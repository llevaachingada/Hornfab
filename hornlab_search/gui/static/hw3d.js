// hw3d.js — hornlab-search GUI   AGPL-3.0-or-later
//
// 3-D geometry tab for a horn + woofer case (handoff §5.6 "Geometry 3D", §6 P3; native
// redesign G3, docs/handoffs/HORN_WOOFER_NATIVE_GUI_REDESIGN_2026-12-01.md §3 G3).
// Two meshes from GET /api/hw/mesh/<exp>/<case>?part=box|horn, one scene:
//   box  = the staged/parent exterior, one material per physical group when the payload
//          carries `role_tris` + accurate `groups`; otherwise ONE neutral material
//   horn = the manifest mesh with its scale + translation already applied
//
// Role rendering follows the backend contract, never a guessed tag number:
//   groups: [{name, dim:2, triangle_count, tri_start, tri_end}]
//   role_tris: optional flat per-triangle group index; groups_accurate: optional bool
// Only a declared name is coloured (driver / port / outer wall / horn wall). An unknown group
// stays neutral and is never promoted to a fabricated driver, port or motor. When role_tris is
// absent or groups_accurate is false the part is drawn with one neutral satin material and the
// panel says "roles unavailable (decimated)" — no invented roles.
//
// Materials are neutral satin (form over decoration): opaque cabinet by default, a distinct
// real-material colour for a declared driver surface and port mouth. Cabinet normals are flat
// (no smoothing across hard box edges); horn normals are smoothed WITHIN a role only, so a role
// seam is never smoothed over. The 100 / 85 / 45 / 15 % cabinet presets are the ghost/x-ray
// states: only the cabinet surface fades, so a distinct driver/port stays identifiable.
//
// Camera: orthographic Front / Side / Top plus the fitted isometric default, a "Reset fit" that
// reframes the assembly bounding box, fit-on-resize, orbit/zoom/pan, target = assembly bbox.
// The mesh net (view3d.js::buildMeshEdgeGeometry + createMeshNet) covers both parts and follows
// the shared look-extra setting.
//
// UNITS: every mesh coordinate, bbox, camera distance, grid and scale bar is in MILLIMETRES.
// The API returns mm and we do not rescale: three.js is unitless, so the whole scene stays in one
// unit (mm) and the 100 mm bar is literally 100 scene units long.
//
// CLEARANCE: the case record's bbox gap is drawn as a coloured measurement line and labelled
// "bbox lower bound" everywhere. It is never called a true physical clearance; support and
// driver mounting are not modelled, and no motor/depth tick is invented.
//
// The viewer is lazy: hw.js calls mountHw3D only on ?tab=geometry3d. The [data-v3d] host carries
// _dispose3d, which app.js's route() sweep calls before replacing the view. mountHw3D returns the
// same dispose function for callers that need it explicitly.

import { css } from "./charts.js";
import { loadThree, buildMeshEdgeGeometry, releaseMeshEdgeGeometry, loadLookExtras,
         createMeshNet, meshNetLook } from "./view3d.js";

const encKey = key => String(key).split("/").map(encodeURIComponent).join("/");
const esc = s => (s == null ? "" : String(s))
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
  .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
const num = (v, d = 1) => (v == null || !isFinite(v)) ? "?" : Number(v).toFixed(d);
const count = n => (n == null || !isFinite(n)) ? "?" : Number(n).toLocaleString("en-US");

async function api(path) {
  const r = await fetch(path);
  if (!r.ok) {
    let msg = String(r.status);
    try { const j = await r.json(); if (j && j.error) msg += " " + j.error; } catch { /* not JSON */ }
    throw new Error(msg);
  }
  return r.json();
}

const abortError = () => { const e = new Error("route changed"); e.aborted = true; return e; };

/** A CSS token as a THREE.Color, with a fallback for the first paint before theme tokens resolve. */
function tokenColor(THREE, name, fallback) {
  const v = css(name);
  try { return new THREE.Color(v || fallback); } catch { return new THREE.Color(fallback); }
}

function unionBboxes(a, b) {
  const lo = [0, 1, 2].map(i => Math.min(a[0][i], b[0][i]));
  const hi = [0, 1, 2].map(i => Math.max(a[1][i], b[1][i]));
  return { lo, hi, size: [hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]] };
}

/** Midpoint of the overlap on one axis, or the midpoint of the two nearest faces if separated. */
function overlapMid(a0, a1, b0, b1) {
  const lo = Math.max(a0, b0), hi = Math.min(a1, b1);
  if (lo <= hi) return (lo + hi) / 2;
  return a1 < b0 ? (a1 + b0) / 2 : (b1 + a0) / 2;
}

/**
 * The closest bbox faces along the separating axis, or the overlap slab when there is none.
 * All values are mm; the result is used only for the measurement overlay.
 */
function clearanceGeometry(boxB, hornB) {
  const b0 = boxB[0], b1 = boxB[1], h0 = hornB[0], h1 = hornB[1];
  const gaps = [0, 1, 2].map(i => Math.max(b0[i] - h1[i], h0[i] - b1[i]));
  const gap = Math.max(...gaps);
  const axis = gaps.indexOf(gap);
  const interLo = [0, 1, 2].map(i => Math.max(b0[i], h0[i]));
  const interHi = [0, 1, 2].map(i => Math.min(b1[i], h1[i]));
  const overlap = [0, 1, 2].map(i => interHi[i] - interLo[i]);
  const hasOverlap = overlap.every(v => v > 0);
  const pBox = [0, 0, 0], pHorn = [0, 0, 0];
  if (gap > 0) {
    // Separate along the largest positive gap; the other axes sit at the overlap midpoint.
    if (b1[axis] < h0[axis]) { pBox[axis] = b1[axis]; pHorn[axis] = h0[axis]; }
    else { pBox[axis] = b0[axis]; pHorn[axis] = h1[axis]; }
    for (const i of [0, 1, 2]) {
      if (i === axis) continue;
      const m = overlapMid(b0[i], b1[i], h0[i], h1[i]);
      pBox[i] = pHorn[i] = m;
    }
  } else {
    // No separating axis: use the assembly (z) axis through the intersection centre.
    pBox[0] = pHorn[0] = overlapMid(b0[0], b1[0], h0[0], h1[0]);
    pBox[1] = pHorn[1] = overlapMid(b0[1], b1[1], h0[1], h1[1]);
    pBox[2] = interLo[2]; pHorn[2] = interHi[2];
  }
  return { gap, axis, pBox, pHorn, interLo, interHi, overlap, hasOverlap };
}

// ── role materials ──────────────────────────────────────────────────────────
//
// Neutral satin values, theme-independent on purpose: a role colour that swapped with the theme
// would stop identifying the surface. Cabinet / driver / port / horn are the four declared names
// the payload can carry; anything else is neutral and unlabelled.

const ROLE_STYLE = {
  cabinet: { label: "Cabinet", hex: 0xb9b5aa, roughness: 0.58, metalness: 0.02, flat: true },
  driver:  { label: "Driver surface", hex: 0x3c4045, roughness: 0.74, metalness: 0.05, flat: false },
  port:    { label: "Port mouth", hex: 0x15171b, roughness: 0.86, metalness: 0.02, flat: false },
  horn:    { label: "Horn", hex: 0xd8d5cc, roughness: 0.50, metalness: 0.04, flat: false },
  neutral: { label: "Surface", hex: 0x9ba4a9, roughness: 0.62, metalness: 0.03, flat: false },
};
const ROLE_SWATCH = { cabinet: "#b9b5aa", driver: "#3c4045", port: "#15171b",
                      horn: "#d8d5cc", neutral: "#9ba4a9" };

/** A declared physical group name -> palette key. Only real names are mapped; an unknown group
 *  stays neutral. A "motor"/"source" tag is NOT a driver: nothing is fabricated from a tag. */
function roleKind(name, part) {
  const n = String(name || "").toLowerCase();
  if (/driver|cone|diaphragm/.test(n)) return "driver";
  if (/port|vent|duct/.test(n)) return "port";
  if (/outer_?wall|cabinet|enclosure|exterior|^box\b/.test(n)) return "cabinet";
  if (/horn|throat|flare|waveguide/.test(n)) return "horn";
  return part === "box" ? "cabinet" : "horn";
}

/**
 * Resolve the payload's role data to a per-triangle group index.
 * Contract: groups[] + optional flat role_tris + optional groups_accurate.
 * Returns {ok:false, reason} for the single-neutral-material fallback; never guesses.
 */
function resolveRoles(payload, part) {
  const groups = Array.isArray(payload.groups)
    ? payload.groups.filter(g => g && typeof g.name === "string") : [];
  const nTri = Math.floor((Array.isArray(payload.tris) ? payload.tris.length : 0) / 3);
  if (!groups.length) return { ok: false, groups, reason: "the payload carries no physical groups" };
  if (payload.groups_accurate === false) {
    return { ok: false, groups, reason: "the groups are marked inaccurate for this mesh" };
  }
  const roleTris = payload.role_tris;
  if (!Array.isArray(roleTris) || roleTris.length !== nTri) {
    return { ok: false, groups, reason: "the payload carries no per-triangle role index (role_tris)" };
  }
  const triGroup = new Int32Array(nTri);
  for (let i = 0; i < nTri; i += 1) {
    const v = roleTris[i];
    if (!Number.isInteger(v) || v < 0 || v >= groups.length) {
      return { ok: false, groups, reason: "a role index lies outside the declared group list" };
    }
    triGroup[i] = v;
  }
  return { ok: true, groups, triGroup, reason: null, part };
}

/** Split one payload into per-group geometries. Vertices are duplicated per group, so a role seam
 *  never shares a normal; the cabinet role is emitted non-indexed (flat) so hard box edges stay
 *  hard, while a curved role keeps its smoothed surface. */
function splitByRole(THREE, payload, triGroup, groups, kindOf) {
  const V = payload.verts, T = payload.tris;
  const nTri = triGroup.length;
  const buckets = groups.map(() => []);
  for (let t = 0; t < nTri; t += 1) buckets[triGroup[t]].push(t);
  const out = [];
  for (let g = 0; g < groups.length; g += 1) {
    const tris = buckets[g];
    if (!tris.length) continue;
    const kind = kindOf(groups[g], g);
    const flat = !!ROLE_STYLE[kind].flat;
    const remap = new Map();
    const pos = [], idx = [];
    for (const t of tris) {
      for (let k = 0; k < 3; k += 1) {
        const vi = T[t * 3 + k];
        const x = V[vi * 3], y = V[vi * 3 + 1], z = V[vi * 3 + 2];
        if (flat) { pos.push(x, y, z); continue; }
        let ni = remap.get(vi);
        if (ni === undefined) {
          ni = pos.length / 3;
          remap.set(vi, ni);
          pos.push(x, y, z);
        }
        idx.push(ni);
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    if (!flat) geo.setIndex(idx);
    geo.computeVertexNormals();
    geo.computeBoundingBox();
    out.push({ group: groups[g], kind, geo, triangles: tris.length });
  }
  return out;
}

function roleMaterial(THREE, kind) {
  const s = ROLE_STYLE[kind] || ROLE_STYLE.neutral;
  return new THREE.MeshStandardMaterial({
    color: new THREE.Color(s.hex), roughness: s.roughness, metalness: s.metalness,
    side: THREE.DoubleSide, flatShading: !!s.flat,
    // Coincident mesh-net lines must win the depth test against this surface.
    polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1,
  });
}

/** Longest triangle edge in the payload, in mm (a true fact of the displayed mesh). */
function longestEdgeMm(payload) {
  const V = payload.verts, T = payload.tris;
  if (!V || !T || T.length < 3) return null;
  let best = 0;
  for (let t = 0; t + 2 < T.length; t += 3) {
    for (let k = 0; k < 3; k += 1) {
      const a = T[t + k] * 3, b = T[t + ((k + 1) % 3)] * 3;
      const dx = V[a] - V[b], dy = V[a + 1] - V[b + 1], dz = V[a + 2] - V[b + 2];
      const d = dx * dx + dy * dy + dz * dz;
      if (d > best) best = d;
    }
  }
  return Math.sqrt(best);
}

function concatFloat32(list) {
  const total = list.reduce((n, a) => n + a.length, 0);
  const out = new Float32Array(total);
  let o = 0;
  for (const a of list) { out.set(a, o); o += a.length; }
  return out;
}

// View presets: three orthographic engineering directions plus the fitted isometric default.
// Front looks along −z (the mouth faces +z), side along −x, top along −y with −z as "up" on screen.
const VIEW_DIRS = {
  iso:   { dir: [1.0, 0.7, 1.45], up: [0, 1, 0], ortho: false },
  front: { dir: [0, 0, 1], up: [0, 1, 0], ortho: true },
  side:  { dir: [1, 0, 0], up: [0, 1, 0], ortho: true },
  top:   { dir: [0, 1, 0], up: [0, 0, -1], ortho: true },
};

/** Build the static 3-D viewer. Throws (so mountHw3D can fall back) on any load/build failure. */
async function build3d(host, key, opts, isDisposed) {
  host.innerHTML = `<p class="muted" role="status">Loading 3-D geometry…</p>`;
  const THREE = await loadThree();
  if (!THREE) throw new Error("three.js could not be loaded (CDN or import map unavailable)");
  let OrbitControls;
  try {
    ({ OrbitControls } = await import("three/addons/controls/OrbitControls.js"));
  } catch (e) {
    throw new Error(`OrbitControls could not be loaded (${e.message || e})`);
  }
  if (!host.isConnected || isDisposed()) throw abortError();

  const caseP = opts.caseData
    ? Promise.resolve(opts.caseData)
    : api(`/api/hw/case/${encKey(key)}`).catch(e => ({ error: e.message }));
  const [boxRes, hornRes] = await Promise.allSettled([
    api(`/api/hw/mesh/${encKey(key)}?part=box`),
    api(`/api/hw/mesh/${encKey(key)}?part=horn`),
  ]);
  const caseData = await caseP;
  if (boxRes.status !== "fulfilled" || hornRes.status !== "fulfilled") {
    const why = [];
    if (boxRes.status !== "fulfilled") why.push(`box mesh: ${boxRes.reason?.message || boxRes.reason}`);
    if (hornRes.status !== "fulfilled") why.push(`horn mesh: ${hornRes.reason?.message || hornRes.reason}`);
    return fallback(host, key, { ...opts, caseData }, why.join("; "));
  }
  if (!host.isConnected || isDisposed()) throw abortError();

  const box = boxRes.value, horn = hornRes.value;
  if (!box.verts?.length || !box.tris?.length) return fallback(host, key, { ...opts, caseData }, "the box mesh has no triangles");
  if (!horn.verts?.length || !horn.tris?.length) return fallback(host, key, { ...opts, caseData }, "the horn mesh has no triangles");

  const u = unionBboxes(box.bbox, horn.bbox);
  const maxDim = Math.max(...u.size);
  if (!isFinite(maxDim) || maxDim <= 0) return fallback(host, key, { ...opts, caseData }, "the mesh bounding box is empty");

  const stage = document.createElement("div");
  stage.className = "hw3d-stage";
  stage.setAttribute("role", "img");
  stage.setAttribute("aria-label",
    "3-D view of the staged box and horn in millimetres. Drag to orbit, scroll to zoom. " +
    "Physical roles are drawn with distinct materials when the mesh declares them. Buttons set " +
    "the view, cabinet opacity, part visibility and the mesh net; a menu sets the mesh net colour.");
  const decimated = [box.decimated && "box", horn.decimated && "horn"].filter(Boolean);
  host.innerHTML = `
    <div class="hw3d-controls" role="group" aria-label="3-D view controls">
      <span class="hw3d-control-label">View</span>
      <button type="button" class="btn btn-sm" data-hw3d-view="iso" aria-pressed="true"
        title="Fitted isometric view">Iso</button>
      <button type="button" class="btn btn-sm" data-hw3d-view="front" aria-pressed="false"
        title="Orthographic front (looking along −z; the mouth faces +z)">Front</button>
      <button type="button" class="btn btn-sm" data-hw3d-view="side" aria-pressed="false"
        title="Orthographic side (looking along −x)">Side</button>
      <button type="button" class="btn btn-sm" data-hw3d-view="top" aria-pressed="false"
        title="Orthographic top (looking down −y)">Top</button>
      <button type="button" class="btn btn-sm" data-hw3d-reset
        title="Refit the assembly bounding box and restore the isometric view">Reset fit</button>
      <span class="hw3d-control-label">Cabinet</span>
      ${[1, 0.85, 0.45, 0.15].map(o =>
        `<button type="button" class="btn btn-sm" data-hw3d-opacity="${o}" aria-pressed="${o === 1}"
          title="${o === 1 ? "Opaque cabinet (default)" : `Ghost / x-ray cabinet at ${Math.round(o * 100)}%`}"
          aria-label="Cabinet opacity ${Math.round(o * 100)} percent">${o === 1 ? "Opaque" : `${Math.round(o * 100)}%`}</button>`).join("")}
      <button type="button" class="btn btn-sm" data-hw3d-horn aria-pressed="true"
        title="Show or hide the horn mesh">Horn</button>
      <span data-hw3d-role-toggles></span>
      <label class="hw3d-control-label" for="hw3d-mesh-sel">Mesh</label>
      <select id="hw3d-mesh-sel" data-hw3d-mesh aria-label="Mesh net colour"
        title="Triangle net over both parts: off, white, black or gray"
        style="font-family:var(--f-mono);font-size:0.78rem;background:var(--surface,#fff);color:var(--ink,#222);border:1px solid var(--rule,#ccc);border-radius:4px;padding:1px 4px">
        <option value="off">off</option>
        <option value="white">white</option>
        <option value="black">black</option>
        <option value="gray">gray</option>
      </select>
    </div>
    <div class="hw3d-stage-host"></div>
    <p class="hw3d-note">box ${esc(count(box.triangle_count))} triangles · horn ${esc(count(horn.triangle_count))} triangles
      ${decimated.length ? `· decimated for display (${esc(decimated.join(", "))}, 60 k cap)` : ""}
      · longest edge: box ${esc(num(longestEdgeMm(box), 1))} mm / horn ${esc(num(longestEdgeMm(horn), 1))} mm
      · λ(1 kHz) 343 mm · frame: Boundary Lab project · units: mm</p>
    <p class="hw3d-note hw3d-roles-note" data-hw3d-roles-note hidden></p>
    <p class="hw3d-note">Clearance is the bounding-box <b>lower bound</b> measured between the two
      bboxes — never a true physical clearance. Support, driver mounting and a motor are not
      modelled and are not drawn.</p>`;
  const stageHost = host.querySelector(".hw3d-stage-host");
  stageHost.appendChild(stage);

  const scene = new THREE.Scene();
  scene.background = tokenColor(THREE, "--viz-canvas", "#e9edf0");
  if (!css("--viz-canvas")) scene.background = tokenColor(THREE, "--surface", "#ffffff");

  const geo = payload => {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(new Float32Array(payload.verts), 3));
    g.setIndex(new THREE.Uint32BufferAttribute(new Uint32Array(payload.tris), 1));
    g.computeVertexNormals();
    g.computeBoundingBox();
    return g;
  };
  const boxGeo = geo(box), hornGeo = geo(horn);

  // ── roles: one material per declared physical group, or one neutral material per part ──
  const cabinetMats = [];              // the materials the opacity presets drive
  const hornMeshes = [];
  const roleMeshes = [];               // {part, kind, meshes:[], group}
  const roleNotes = [];
  const baseGeos = [boxGeo, hornGeo];
  const roleKinds = new Map();         // kind -> {label, count}

  function noteRole(kind) {
    const s = ROLE_STYLE[kind] || ROLE_STYLE.neutral;
    const cur = roleKinds.get(kind) || { label: s.label, count: 0 };
    cur.count += 1;
    roleKinds.set(kind, cur);
  }

  for (const [partName, payload, baseGeo] of [["box", box, boxGeo], ["horn", horn, hornGeo]]) {
    const rr = resolveRoles(payload, partName);
    if (!rr.ok) {
      roleNotes.push(`${partName}: ${rr.reason}`);
      const mat = roleMaterial(THREE, "neutral");
      noteRole("neutral");
      const mesh = new THREE.Mesh(baseGeo, mat);
      scene.add(mesh);
      roleMeshes.push({ part: partName, kind: "neutral", meshes: [mesh], geo: baseGeo });
      if (partName === "box") cabinetMats.push(mat);
      if (partName === "horn") hornMeshes.push(mesh);
      continue;
    }
    const slices = splitByRole(THREE, payload, rr.triGroup, rr.groups,
      (g) => roleKind(g.name, partName));
    for (const s of slices) {
      const mat = roleMaterial(THREE, s.kind);
      noteRole(s.kind);
      const mesh = new THREE.Mesh(s.geo, mat);
      mesh.userData.hwRole = { part: partName, kind: s.kind, group: s.group.name };
      scene.add(mesh);
      roleMeshes.push({ part: partName, kind: s.kind, meshes: [mesh], geo: s.geo, group: s.group.name });
      if (s.kind === "cabinet") cabinetMats.push(mat);
      if (partName === "horn") hornMeshes.push(mesh);
    }
  }
  if (!cabinetMats.length) {
    // No box role resolved: keep the opacity control meaningful on a neutral box.
    for (const r of roleMeshes) if (r.part === "box") cabinetMats.push(r.meshes[0].material);
  }

  // ── mesh net over both parts: one merged edge buffer, one draw object ──
  const edgeGeos = [];
  const edgeArrs = [];
  for (const src of baseGeos) {
    const eg = buildMeshEdgeGeometry(src);
    edgeGeos.push(eg);
    const arr = eg.getAttribute("position") ? eg.getAttribute("position").array : null;
    if (arr && arr.length) edgeArrs.push(arr);
  }
  const meshNet = await createMeshNet();
  meshNet.setPositions(concatFloat32(edgeArrs));
  scene.add(meshNet.object);
  const meshSel = host.querySelector("select[data-hw3d-mesh]");
  meshSel.value = loadLookExtras().mesh;              // initial state follows the shared setting
  const applyMeshNet = () => {
    const look = meshNetLook(meshSel.value);
    meshNet.object.visible = !!look;
    if (look) {
      meshNet.material.color.copy(look.color);
      meshNet.material.opacity = look.opacity;
    }
  };
  applyMeshNet();

  // Lights: a hemisphere for the shadow side plus key/fill/rim, all scaled to the union.
  const center = new THREE.Vector3((u.lo[0] + u.hi[0]) / 2, (u.lo[1] + u.hi[1]) / 2, (u.lo[2] + u.hi[2]) / 2);
  const hemi = new THREE.HemisphereLight(0xffffff, 0x334048, 1.15);
  const keyLight = new THREE.DirectionalLight(0xffffff, 1.7);
  keyLight.position.copy(center).add(new THREE.Vector3(1.4, 2.2, 1.8).multiplyScalar(maxDim));
  const fill = new THREE.DirectionalLight(0xffffff, 0.55);
  fill.position.copy(center).add(new THREE.Vector3(-1.8, 0.5, 1.0).multiplyScalar(maxDim));
  const rim = new THREE.DirectionalLight(0xffffff, 0.65);
  rim.position.copy(center).add(new THREE.Vector3(-1.2, -1.0, -2.0).multiplyScalar(maxDim));
  scene.add(hemi, keyLight, fill, rim);

  // Grid: a truthful 100 mm pitch wherever the model fits, on the union's floor.
  const gridSpan = Math.max(200, Math.ceil(maxDim / 100) * 100);
  const grid = new THREE.GridHelper(gridSpan, Math.round(gridSpan / 100),
    tokenColor(THREE, "--muted", "#8fa3ad"), tokenColor(THREE, "--rule", "#c8d0d4"));
  grid.position.set(center.x, u.lo[1] - maxDim * 0.005, center.z);
  grid.material.transparent = true; grid.material.opacity = 0.38; grid.material.depthWrite = false;
  scene.add(grid);
  const axes = new THREE.AxesHelper(maxDim * 0.38);
  axes.position.set(u.lo[0], u.lo[1], u.lo[2]);
  axes.material.depthTest = false;
  axes.renderOrder = 2;
  scene.add(axes);

  // 100 mm scale bar at the front edge (mm are scene units). The label follows it on screen.
  const barLen = 100;
  const barX = center.x - barLen / 2;
  const barY = u.lo[1];
  const barZ = u.hi[2] + maxDim * 0.08;
  const barTick = Math.max(4, maxDim * 0.012);
  const barPts = [
    barX, barY, barZ, barX + barLen, barY, barZ,
    barX, barY - barTick, barZ, barX, barY + barTick, barZ,
    barX + barLen, barY - barTick, barZ, barX + barLen, barY + barTick, barZ,
  ];
  const barGeo = new THREE.BufferGeometry();
  barGeo.setAttribute("position", new THREE.Float32BufferAttribute(barPts, 3));
  const barMat = new THREE.LineBasicMaterial({
    color: tokenColor(THREE, "--accent", "#0d6e7a"), depthTest: false, transparent: true,
  });
  const bar = new THREE.LineSegments(barGeo, barMat);
  bar.renderOrder = 6;
  scene.add(bar);
  const barMid = new THREE.Vector3(barX + barLen / 2, barY + barTick, barZ);

  // Clearance measurement from the case record, drawn between the closest bbox faces.
  const row = caseData && caseData.row ? caseData.row : {};
  const rec = row.clearance || null;
  const status = rec && rec.status ? String(rec.status) : "NOT_CHECKED";
  const cg = clearanceGeometry(box.bbox, horn.bbox);
  const recordGapMm = rec && rec.aabb_gap_m != null ? rec.aabb_gap_m * 1000 : null;
  const overlapMm = cg.hasOverlap ? cg.overlap[cg.axis] : Math.abs(recordGapMm || cg.gap);
  const isPass = status === "PASS";
  const isViolation = /VIOLATION/i.test(status);
  const isUnproven = /UNPROVEN/i.test(status);
  const color = isPass ? tokenColor(THREE, "--good", "#2f7d3b")
    : isViolation ? tokenColor(THREE, "--bad", "#b23a3a")
    : tokenColor(THREE, "--warn", "#8a5414");
  const colorClass = isPass ? "pass" : isViolation ? "violation" : "warn";
  // Every wording names the lower bound; none claims a true physical clearance.
  const labelText = isViolation
    ? `bbox overlap ${num(overlapMm, 1)} mm · lower bound`
    : isPass
      ? `bbox gap ${num(recordGapMm == null ? cg.gap : recordGapMm, 1)} mm · lower bound`
      : isUnproven
        ? `${status} · bbox gap ${num(cg.gap, 1)} mm · lower bound`
        : `clearance not checked · bbox gap ${num(cg.gap, 1)} mm`;
  const lineGeo = new THREE.BufferGeometry();
  lineGeo.setAttribute("position", new THREE.Float32BufferAttribute([
    cg.pBox[0], cg.pBox[1], cg.pBox[2], cg.pHorn[0], cg.pHorn[1], cg.pHorn[2],
  ], 3));
  const lineMat = new THREE.LineBasicMaterial({ color, depthTest: false, transparent: true, opacity: 0.95 });
  const line = new THREE.Line(lineGeo, lineMat);
  line.renderOrder = 7;
  scene.add(line);
  // End ticks, so a 3 mm violation line is still visible.
  const tickLen = Math.max(6, maxDim * 0.018);
  const tickPts = [];
  for (const p of [cg.pBox, cg.pHorn]) {
    tickPts.push(p[0], p[1] - tickLen, p[2], p[0], p[1] + tickLen, p[2]);
  }
  const tickGeo = new THREE.BufferGeometry();
  tickGeo.setAttribute("position", new THREE.Float32BufferAttribute(tickPts, 3));
  const tickMat = new THREE.LineBasicMaterial({ color, depthTest: false, transparent: true, opacity: 0.95 });
  const ticks = new THREE.LineSegments(tickGeo, tickMat);
  ticks.renderOrder = 7;
  scene.add(ticks);
  // A violation gets a red plane over the intersection area plus a red 3-D intersection outline.
  let overlapPlane = null, overlapEdge = null;
  if (isViolation || (cg.hasOverlap && !isPass)) {
    const w = Math.max(1, cg.interHi[0] - cg.interLo[0]);
    const h = Math.max(1, cg.interHi[1] - cg.interLo[1]);
    const pg = new THREE.PlaneGeometry(w, h);
    const pm = new THREE.MeshBasicMaterial({
      color, transparent: true, opacity: 0.38, side: THREE.DoubleSide,
      depthWrite: false, depthTest: false,
    });
    overlapPlane = new THREE.Mesh(pg, pm);
    overlapPlane.position.set((cg.interLo[0] + cg.interHi[0]) / 2, (cg.interLo[1] + cg.interHi[1]) / 2,
      (cg.interLo[2] + cg.interHi[2]) / 2);
    overlapPlane.renderOrder = 5;
    scene.add(overlapPlane);
    if (cg.hasOverlap) {
      const bx = new THREE.Box3(new THREE.Vector3(...cg.interLo), new THREE.Vector3(...cg.interHi));
      overlapEdge = new THREE.Box3Helper(bx, color);
      overlapEdge.material.depthTest = false;
      overlapEdge.material.transparent = true;
      overlapEdge.material.opacity = 0.9;
      overlapEdge.renderOrder = 6;
      scene.add(overlapEdge);
    }
  }
  const clearMid = new THREE.Vector3(
    (cg.pBox[0] + cg.pHorn[0]) / 2, (cg.pBox[1] + cg.pHorn[1]) / 2, (cg.pBox[2] + cg.pHorn[2]) / 2);

  // Renderer + cameras. Distances are mm; the assembly bbox is the target and the fit source.
  const w = stage.clientWidth || 640, h = stage.clientHeight || 420;
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "low-power" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(w, h);
  meshNet.setSize(w, h);                 // LineMaterial.linewidth is in CSS pixels
  renderer.domElement.tabIndex = 0;
  renderer.domElement.setAttribute("role", "img");
  renderer.domElement.setAttribute("aria-label",
    "Interactive 3-D view of the box and horn in millimetres. Use the controls above for view, cabinet opacity, part visibility, mesh net colour and reset.");
  stage.appendChild(renderer.domElement);

  const R = 0.5 * Math.hypot(u.size[0], u.size[1], u.size[2]) || maxDim * 0.5;
  const fitH = () => R * 1.1;
  const persp = new THREE.PerspectiveCamera(45, w / h, Math.max(0.1, maxDim / 500), maxDim * 50);
  const ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, -maxDim * 20, maxDim * 20);
  let camera = persp;
  const setOrthoFrustum = aspect => {
    const hh = fitH(), hw = hh * Math.max(0.05, aspect);
    ortho.left = -hw; ortho.right = hw; ortho.top = hh; ortho.bottom = -hh;
    ortho.near = -maxDim * 20; ortho.far = maxDim * 20;
    ortho.updateProjectionMatrix();
  };
  const perspDistance = aspect => {
    const vfov = 45 * Math.PI / 180;
    const hfov = 2 * Math.atan(Math.tan(vfov / 2) * Math.max(0.05, aspect));
    return R / Math.sin(Math.min(vfov, hfov) / 2) * 1.04;
  };
  const makeControls = cam => {
    const c = new OrbitControls(cam, renderer.domElement);
    c.target.copy(center);
    c.enableDamping = true;
    c.dampingFactor = 0.08;
    c.update();
    return c;
  };
  let controls = makeControls(camera);

  const placeView = name => {
    const v = VIEW_DIRS[name] || VIEW_DIRS.iso;
    const cam = v.ortho ? ortho : persp;
    if (cam !== camera) {
      controls.dispose();
      camera = cam;
      controls = makeControls(camera);
    }
    const aspect = Math.max(0.05, (stage.clientWidth || w) / Math.max(1, (stage.clientHeight || h)));
    camera.up.set(v.up[0], v.up[1], v.up[2]);
    if (v.ortho) {
      setOrthoFrustum(aspect);
      camera.position.copy(center).addScaledVector(new THREE.Vector3(...v.dir).normalize(), R * 4);
      camera.zoom = 1;
    } else {
      camera.aspect = aspect;
      camera.updateProjectionMatrix();
      camera.position.copy(center)
        .addScaledVector(new THREE.Vector3(...v.dir).normalize(), perspDistance(aspect));
    }
    camera.lookAt(center);
    controls.target.copy(center);
    controls.update();
    host.querySelectorAll("button[data-hw3d-view]").forEach(b =>
      b.setAttribute("aria-pressed", String(b.dataset.hw3dView === name)));
  };

  host._hw3dInfo = () => ({
    triangles: renderer.info.render.triangles,
    geometries: renderer.info.memory.geometries,
    textures: renderer.info.memory.textures,
    calls: renderer.info.render.calls,
  });

  // Overlays: role/scale/orientation legend and two labels projected from world space each frame.
  const legendItems = [...roleKinds.entries()].map(([kind, info]) =>
    `<span style="display:inline-flex;align-items:center;gap:4px"><i style="display:inline-block;width:9px;height:9px;border-radius:2px;background:${ROLE_SWATCH[kind] || ROLE_SWATCH.neutral};border:1px solid rgba(0,0,0,0.25)"></i>${esc(info.label)}</span>`);
  const hud = document.createElement("div");
  hud.className = "hw3d-hud";
  hud.innerHTML = `${legendItems.join("")}
    <span>orientation: x lateral · y vertical · z depth (front +z)</span>
    <span>grid 100 mm · bar 100 mm · units mm</span>`;
  stage.appendChild(hud);

  // Role notes: one neutral material + a visible reason when roles are unavailable.
  const rolesNote = host.querySelector("[data-hw3d-roles-note]");
  if (rolesNote) {
    if (roleNotes.length) {
      const decimatedRoles = roleNotes.some(t => /inaccurate|decimat/i.test(t));
      rolesNote.hidden = false;
      rolesNote.innerHTML = `${decimatedRoles ? "Roles unavailable (decimated)" : "Roles unavailable"}
        — ${esc(roleNotes.join("; "))}. One neutral satin material is used for that part, so no
        driver, port or motor is implied.`;
    } else {
      rolesNote.hidden = true;
    }
  }
  // Separate visibility toggles for a declared driver / port role.
  const roleToggleHost = host.querySelector("[data-hw3d-role-toggles]");
  if (roleToggleHost) {
    roleToggleHost.innerHTML = "";
    for (const kind of ["driver", "port"]) {
      const meshes = roleMeshes.filter(r => r.kind === kind).flatMap(r => r.meshes);
      if (!meshes.length) continue;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-sm";
      btn.dataset.hw3dRoleToggle = kind;
      btn.setAttribute("aria-pressed", "true");
      btn.textContent = ROLE_STYLE[kind].label;
      btn.title = `Show or hide the declared ${ROLE_STYLE[kind].label.toLowerCase()} surface`;
      btn.addEventListener("click", () => {
        const on = !meshes.every(m => m.visible);
        for (const m of meshes) m.visible = on;
        btn.setAttribute("aria-pressed", String(on));
      });
      roleToggleHost.appendChild(btn);
    }
  }

  const clearLabel = document.createElement("div");
  clearLabel.className = `hw3d-clearance-label ${colorClass}`;
  clearLabel.textContent = labelText;
  stage.appendChild(clearLabel);
  const scaleLabel = document.createElement("div");
  scaleLabel.className = "hw3d-scale-label";
  scaleLabel.textContent = "100 mm";
  stage.appendChild(scaleLabel);

  const project = (v, el) => {
    const cw = stage.clientWidth || w, ch = stage.clientHeight || h;
    const p = v.clone().project(camera);
    const x = (p.x * 0.5 + 0.5) * cw;
    const y = (-p.y * 0.5 + 0.5) * ch;
    const visible = p.z > -1 && p.z < 1 && x > 8 && x < cw - 8 && y > 8 && y < ch - 8;
    el.style.display = visible ? "block" : "none";
    if (visible) el.style.transform = `translate(-50%,-50%) translate(${x}px,${y}px)`;
  };
  const updateLabels = () => {
    // The clearance chip lives in the reserved corner, never projected over the horn mouth.
    clearLabel.style.display = "block";
    clearLabel.style.transform = "translate(10px,10px)";
    project(barMid, scaleLabel);
  };

  const applySize = () => {
    const nw = Math.max(1, Math.round(stage.clientWidth || w));
    const nh = Math.max(1, Math.round(stage.clientHeight || h));
    renderer.setSize(nw, nh);
    meshNet.setSize(nw, nh);
    const aspect = nw / nh;
    persp.aspect = aspect;
    persp.updateProjectionMatrix();
    setOrthoFrustum(aspect);             // ortho zoom lives on camera.zoom, so this is a refit
    updateLabels();
  };
  const ro = new ResizeObserver(() => applySize());
  ro.observe(stage);

  // Cabinet opacity presets: 100 % is the opaque default; 85/45/15 % are ghost / x-ray.
  const setCabinetOpacity = o => {
    const opaque = o >= 0.999;
    const value = opaque ? 1 : Math.max(0.05, o);
    for (const m of cabinetMats) {
      m.transparent = !opaque;
      m.opacity = value;
      m.depthWrite = opaque || value >= 0.85;
      m.needsUpdate = true;
    }
  };
  host.querySelectorAll("button[data-hw3d-opacity]").forEach(btn => btn.addEventListener("click", () => {
    const o = Number(btn.dataset.hw3dOpacity);
    setCabinetOpacity(isFinite(o) ? o : 1);
    host.querySelectorAll("button[data-hw3d-opacity]").forEach(b =>
      b.setAttribute("aria-pressed", String(b === btn)));
  }));
  host.querySelectorAll("button[data-hw3d-view]").forEach(btn => btn.addEventListener("click", () => {
    placeView(btn.dataset.hw3dView);
    updateLabels();
  }));
  host.querySelector("button[data-hw3d-horn]").addEventListener("click", e => {
    const on = !hornMeshes.every(m => m.visible);
    for (const m of hornMeshes) m.visible = on;
    e.currentTarget.setAttribute("aria-pressed", String(on));
  });
  meshSel.addEventListener("change", applyMeshNet);    // this scene only, no persistence
  host.querySelector("button[data-hw3d-reset]").addEventListener("click", () => {
    placeView("iso");
    updateLabels();
  });

  let raf = 0;
  const tick = () => {
    raf = requestAnimationFrame(tick);
    controls.update();
    updateLabels();
    renderer.render(scene, camera);
  };
  tick();
  applySize();
  placeView("iso");
  updateLabels();

  // A lost WebGL context must not leave a frozen canvas looping forever.
  const onContextLost = e => {
    e.preventDefault();
    cancelAnimationFrame(raf);
    raf = 0;
    stage.insertAdjacentHTML("beforeend",
      `<p class="hw3d-note" role="status" style="position:absolute;inset:auto 8px 8px 8px;background:var(--surface,#fff);color:var(--ink,#222);padding:6px 8px;border:1px solid var(--rule,#ccc);border-radius:6px">The WebGL context was lost; the 3-D view stopped. Reload the page to rebuild it.</p>`);
  };
  renderer.domElement.addEventListener("webglcontextlost", onContextLost, false);

  let disposed = false;
  const dispose = () => {
    if (disposed) return;
    disposed = true;
    cancelAnimationFrame(raf);
    raf = 0;
    ro.disconnect();
    renderer.domElement.removeEventListener("webglcontextlost", onContextLost);
    controls.dispose();
    scene.traverse(obj => {
      if (!obj) return;
      if (obj.geometry) obj.geometry.dispose();
      const mats = Array.isArray(obj.material) ? obj.material : (obj.material ? [obj.material] : []);
      for (const m of mats) {
        for (const k of Object.keys(m)) {
          const v = m[k];
          if (v && v.isTexture) v.dispose();
        }
        m.dispose();
      }
    });
    for (const eg of edgeGeos) { eg.dispose(); }        // cached edge geometries, disposed here
    for (const src of baseGeos) { releaseMeshEdgeGeometry(src); src.dispose(); }
    meshNet.dispose();
    renderer.dispose();
    if (renderer.forceContextLoss) renderer.forceContextLoss();
    if (renderer.domElement && renderer.domElement.parentNode) {
      renderer.domElement.parentNode.removeChild(renderer.domElement);
    }
    host.innerHTML = "";
    host._hw3dInfo = () => ({ triangles: 0, geometries: 0, textures: 0, calls: 0 });
    host._dispose3d = () => {};
  };
  return dispose;
}

/** 2-D fallback: warn why 3-D is unavailable and render the existing elevations, never a blank panel. */
async function fallback(host, key, opts, reason) {
  host.innerHTML = "";
  host._hw3dInfo = () => ({ triangles: 0, geometries: 0, textures: 0, calls: 0 });
  host._dispose3d = () => {};
  const warn = document.createElement("div");
  warn.className = "alert warn";
  warn.setAttribute("role", "alert");
  warn.innerHTML = `<b>3-D is unavailable.</b> ${esc(reason || "the 3-D libraries or meshes could not be loaded")}. Showing the 2-D elevations instead.`;
  host.appendChild(warn);
  const stage = document.createElement("div");
  stage.className = "hw3d-fallback";
  host.appendChild(stage);
  try {
    const d = opts.caseData || await api(`/api/hw/case/${encKey(key)}`);
    const draw = typeof opts.drawGeometry === "function"
      ? opts.drawGeometry
      : (await import("./hw.js")).drawGeometry;
    if (d && d.geometry) draw(stage, d.geometry, d.row);
    else stage.insertAdjacentHTML("beforeend",
      `<p class="muted">No staged meshes are on disk for this case, so there are no elevations to draw.</p>`);
  } catch (e) {
    stage.insertAdjacentHTML("beforeend",
      `<p class="muted">The 2-D elevations are unavailable too: ${esc(e.message || e)}</p>`);
  }
  return () => {};
}

/**
 * Mount the 3-D viewer lazily. Returns a dispose function; the same function is installed on
 * host._dispose3d for app.js's [data-v3d] route sweep. The host must be connected to the document.
 */
export async function mountHw3D(host, key, opts = {}) {
  let disposed = false;
  host._dispose3d = () => { disposed = true; };
  host._hw3dInfo = () => ({ triangles: 0, geometries: 0, textures: 0, calls: 0 });
  try {
    const dispose = await build3d(host, key, opts, () => disposed);
    host._dispose3d = dispose;
    if (disposed) { dispose(); return () => {}; }
    return dispose;
  } catch (e) {
    if (e && e.aborted) return () => {};
    const dispose = await fallback(host, key, opts, e.message || String(e));
    host._dispose3d = dispose;
    if (disposed) dispose();
    return dispose;
  }
}
