// Installed-speaker visuals (slice D): role-coloured linked 3-D + dimensioned centre section.
// Reuses view3d.js primitives (loadThree, buildSmoothGeometry); the legacy hw3d.js viewer is
// untouched. Coordinates arrive in mm from the placed mesh and are scaled once for display;
// saved camera state is {position, target} in display units and never alters stored vertices.
import { loadThree, buildSmoothGeometry, mirrorMesh } from "./view3d.js";

export const ROLE_COLORS = {
  horn_shell: "#2b7fb8",
  horn_throat: "#14507c",
  cabinet: "#9aa3ab",
  woofer_cone: "#e08a3c",
  port: "#565d63",
  shell: "#9aa3ab",
  unknown: "#9aa3ab",
};

const esc = s => String(s ?? "").replace(/[&<>"']/g, c =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/** Centre-section SVG from an installed-geometry payload (works with or without WebGL). */
export function sectionSvg(payload) {
  const segs = payload?.section?.segments_by_role || {};
  const dims = payload?.dimensions_mm || {};
  const markers = payload?.markers_mm || {};
  const bounds = payload?.bounds_mm || {};
  const lo = bounds.min_mm || [-260, -240, -330];
  const hi = bounds.max_mm || [260, 480, 120];
  // Plot axes: horizontal = z (forward, toward listener at right), vertical = y (up).
  const W = 640, H = 420, padL = 46, padR = 96, padT = 30, padB = 34;
  const zMin = lo[2] - 16, zMax = hi[2] + 16, yMin = lo[1] - 16, yMax = hi[1] + 16;
  const scale = Math.min((W - padL - padR) / (zMax - zMin), (H - padT - padB) / (yMax - yMin));   // one scale for both axes
  const x0 = padL + (W - padL - padR - scale * (zMax - zMin)) / 2;
  const X = z => x0 + (z - zMin) * scale;
  const Y = y => H - padB - (y - yMin) * scale;
  const lines = [];
  for (const [role, list] of Object.entries(segs)) {
    const color = ROLE_COLORS[role] || ROLE_COLORS.unknown;
    for (const seg of list) {
      lines.push(`<line x1="${X(seg[0][1]).toFixed(1)}" y1="${Y(seg[0][0]).toFixed(1)}" x2="${X(seg[1][1]).toFixed(1)}" y2="${Y(seg[1][0]).toFixed(1)}" stroke="${color}" stroke-width="1.1" opacity="0.85"/>`);
    }
  }
  const topY = dims.cabinet_top_y_mm, baffleZ = dims.baffle_z_mm;
  const coneY = markers.woofer_center?.[1], throatY = markers.horn_throat_centroid?.[1];
  const hornMaxZ = payload?.roles?.horn_shell?.extrema_mm?.max_mm?.[2];
  const extras = [];
  if (topY != null) {
    extras.push(`<line x1="${X(zMin)}" y1="${Y(topY)}" x2="${X(zMax)}" y2="${Y(topY)}" stroke="var(--muted)" stroke-dasharray="5 4"/>`);
    extras.push(`<text x="${X(zMin) + 2}" y="${Y(topY) - 4}" font-size="10" fill="var(--muted)">box top</text>`);
  }
  if (baffleZ != null) {
    extras.push(`<line x1="${X(baffleZ)}" y1="${Y(topY ?? yMax)}" x2="${X(baffleZ)}" y2="${Y(yMin)}" stroke="var(--muted)" stroke-dasharray="2 3" opacity="0.7"/>`);
  }
  if (coneY != null && throatY != null) {
    const dx = X(zMax) + 18;
    extras.push(`<line x1="${dx}" y1="${Y(throatY)}" x2="${dx}" y2="${Y(coneY)}" stroke="var(--ink)" stroke-width="1.2"/>`);
    extras.push(`<text x="${dx + 4}" y="${(Y(throatY) + Y(coneY)) / 2}" font-size="11" fill="var(--ink)" transform="rotate(-90 ${dx + 4} ${(Y(throatY) + Y(coneY)) / 2})" text-anchor="middle">${Math.round(dims.spacing_axis_to_axis ?? (throatY - coneY))} mm</text>`);
  }
  if (markers.horn_throat_centroid) {
    const t = markers.horn_throat_centroid;
    extras.push(`<text x="${X(t[2]) + 8}" y="${Y(t[1]) - 6}" font-size="11" font-weight="600" fill="var(--accent-strong)">Horn throat</text>`);
  }
  if (coneY != null && markers.woofer_center) {
    extras.push(`<text x="${X(markers.woofer_center[2]) - 8}" y="${Y(coneY) + 14}" font-size="11" font-weight="600" fill="#c97a2e" text-anchor="end">Woofer</text>`);
  }
  if (baffleZ != null && topY != null) {
    extras.push(`<text x="${X(zMin) + 6}" y="${Y(yMin) + 16}" font-size="11" font-weight="600" fill="var(--muted)">Cabinet</text>`);
  }
  if (hornMaxZ != null && baffleZ != null && throatY != null) {
    const dy = Y(throatY) - 14;
    extras.push(`<line x1="${X(baffleZ)}" y1="${dy}" x2="${X(hornMaxZ)}" y2="${dy}" stroke="var(--ink)" stroke-width="1.2"/>`);
    extras.push(`<text x="${(X(baffleZ) + X(hornMaxZ)) / 2}" y="${dy - 4}" font-size="10" fill="var(--ink)" text-anchor="middle">+${Math.round(dims.projection_frontmost_ahead_of_baffle ?? (hornMaxZ - baffleZ))} mm ahead of baffle</text>`);
  }
  return `<svg class="hwi-section-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Dimensioned centre section at x=0: spacing ${esc(dims.spacing_axis_to_axis ?? "unknown")} millimetres, projection ${esc(dims.projection_frontmost_ahead_of_baffle ?? "unknown")} millimetres">`
    + lines.join("") + extras.join("")
    + `<text x="${padL}" y="${H - 8}" font-size="10" fill="var(--muted)">forward +z →</text>`
    + `<text x="${W - padR - 2}" y="${padT - 8}" font-size="10" fill="var(--muted)" text-anchor="end">section x = 0 · mm · same scale</text>`
    + `</svg>`;
}

/**
 * Mount role-coloured linked 3-D. payload: installed-geometry full detail
 * ({points_mm, triangles: {role: [triIndices]}}). opts: {unionBoundsMm, onCamera, label}.
 * Returns a dispose function (also installed as host._dispose3d for the router sweep).
 * On any WebGL/library failure the host shows a note and the section SVG remains the truth.
 */
export async function mountInstalled3D(host, payload, opts = {}) {
  let disposed = false;
  let raf = 0, renderer = null, controls = null, sceneRef = null;
  const dispose = () => {
    if (disposed) return;
    disposed = true;
    cancelAnimationFrame(raf);
    try { controls?.dispose?.(); } catch (_) { /* already gone */ }
    sceneRef?.traverse(o => {
      o.geometry?.dispose?.();
      const mats = Array.isArray(o.material) ? o.material : (o.material ? [o.material] : []);
      mats.forEach(m => m.dispose?.());
    });
    if (renderer) {
      try { renderer.dispose?.(); } catch (_) { /* noop */ }
      renderer.domElement?.remove?.();
    }
    host._dispose3d = null;
  };
  host._dispose3d = dispose;
  host.dataset.v3d = "1";
  try {
    const THREE = await loadThree();
    if (!THREE || disposed || !host.isConnected) throw new Error("three.js unavailable");
    let OrbitControls;
    try { ({ OrbitControls } = await import("three/addons/controls/OrbitControls.js")); }
    catch (e) { throw new Error("orbit controls unavailable"); }
    if (disposed || !host.isConnected) throw new Error("unmounted");

    const width = Math.max(280, host.clientWidth || 460), height = opts.height || 240;
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height);
    renderer.domElement.style.display = "block";
    renderer.domElement.setAttribute("role", "img");
    renderer.domElement.setAttribute("aria-label", `Linked 3-D assembly${opts.label ? ` (${opts.label})` : ""} in millimetres. Drag to orbit.`);
    host.innerHTML = "";
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    sceneRef = scene;
    const points = payload.points_mm.flat().map(v => v * 0.001);   // mm → m once, display only
    // Payload carries per-role triangle index lists over the shared vertex array; expand directly.
    const roleTrisFlat = {};
    for (const [role, idxList] of Object.entries(payload.triangles || {})) {
      const flat = [];
      for (const ti of idxList) {
        const tri = payload.triangle_indices?.[ti] || [];
        flat.push(tri[0], tri[1], tri[2]);
      }
      roleTrisFlat[role] = flat;
    }
    const sceneGroup = new THREE.Group();
    for (const [role, flat] of Object.entries(roleTrisFlat)) {
      if (!flat.length) continue;
      // The solver models one side of a symmetric speaker; show the whole speaker.
      const whole = mirrorMesh(points, flat, payload.symmetry?.quadrants);
      const geo = buildSmoothGeometry(THREE, whole.verts, whole.tris);
      const mat = new THREE.MeshStandardMaterial({
        color: new THREE.Color(ROLE_COLORS[role] || ROLE_COLORS.unknown),
        roughness: 0.6, metalness: 0.05, side: THREE.DoubleSide,
      });
      sceneGroup.add(new THREE.Mesh(geo, mat));
    }
    scene.add(sceneGroup);
    sceneGroup.traverse(o => { if (o.geometry) o.geometry.computeBoundingBox?.(); });
    const bbox = new THREE.Box3().setFromObject(sceneGroup);
    const center = new THREE.Vector3(); bbox.getCenter(center);
    const size = new THREE.Vector3(); bbox.getSize(size);
    const ownDim = Math.max(size.x, size.y, size.z) || 0.5;
    // Shared scale for A/B linking comes from the union SIZE only; the centre and framing are
    // always this assembly's own box (expanding the box moved the centre and shrank A).
    let fitDim = ownDim;
    if (opts.unionBoundsMm) {
      const u = opts.unionBoundsMm;
      const unionDim = Math.max(u.max_mm[0] - u.min_mm[0], u.max_mm[1] - u.min_mm[1],
                                 u.max_mm[2] - u.min_mm[2]) * 0.001;
      fitDim = Math.max(ownDim, unionDim);
    }
    const maxDim = ownDim;
    const fov = 38, aspect = width / height;
    const fitV = (fitDim / 2) / Math.tan(THREE.MathUtils.degToRad(fov / 2));
    const fitH = (fitDim / 2) / (Math.tan(THREE.MathUtils.degToRad(fov / 2)) * aspect);
    const fitDist = Math.max(fitV, fitH) * 1.12;
    const camera = new THREE.PerspectiveCamera(fov, aspect, maxDim / 100, maxDim * 60);
    const viewDir = new THREE.Vector3(0.62, 0.42, 1.0).normalize();
    camera.position.copy(center).addScaledVector(viewDir, fitDist);
    camera.lookAt(center);
    controls = new OrbitControls(camera, renderer.domElement);
    controls.target.copy(center);
    controls.enableDamping = false;
    host.applyCamera = state => {
      if (disposed || !state) return;
      camera.position.set(...state.position);
      controls.target.set(...state.target);
      controls.update();
      renderer.render(scene, camera);
    };
    if (opts.initialCamera) host.applyCamera(opts.initialCamera);
    controls.addEventListener("change", () => {
      if (!disposed && opts.onCamera) {
        opts.onCamera({
          position: camera.position.toArray(),
          target: controls.target.toArray(),
        });
      }
    });
    const keydown = e => {
      const step = maxDim * 0.08;
      const views = {
        ArrowLeft: () => camera.position.x -= step, ArrowRight: () => camera.position.x += step,
        ArrowUp: () => camera.position.y += step, ArrowDown: () => camera.position.y -= step,
      };
      if (views[e.key]) { e.preventDefault(); views[e.key](); controls.update(); }
    };
    renderer.domElement.tabIndex = 0;
    renderer.domElement.addEventListener("keydown", keydown);
    scene.add(new THREE.AmbientLight(0xffffff, 0.85));
    const key = new THREE.DirectionalLight(0xffffff, 1.6);
    key.position.set(center.x + maxDim, center.y + maxDim * 1.4, center.z + maxDim * 1.8);
    scene.add(key);
    const fill = new THREE.DirectionalLight(0xffffff, 0.5);
    fill.position.set(center.x - maxDim, center.y, center.z - maxDim);
    scene.add(fill);
    const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(() => {
      if (disposed) return;
      const w = Math.max(240, host.clientWidth || width);
      renderer.setSize(w, height);
      camera.aspect = w / height;
      camera.updateProjectionMatrix();
      renderer.render(scene, camera);
    }) : null;
    ro?.observe(host);
    const loop = () => {
      if (disposed) return;
      renderer.render(scene, camera);
      raf = requestAnimationFrame(loop);
    };
    loop();
    const userDispose = dispose;
    return () => { ro?.disconnect(); renderer?.domElement?.removeEventListener("keydown", keydown); userDispose(); };
  } catch (e) {
    host.innerHTML = `<p class="muted" role="status">3-D unavailable (${esc(e.message || e)}) — the dimensioned section below is the geometry truth.</p>`;
    return dispose;
  }
}
