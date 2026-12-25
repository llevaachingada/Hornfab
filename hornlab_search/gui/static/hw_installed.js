// hw_installed.js — hornlab-search GUI   AGPL-3.0-or-later
//
// Horn + woofer · Installed speakers (#/hw/installed). The solved-speaker workspace:
// browse verified stored cases, compare assemblies side by side in linked 3-D + dimensioned
// section, audition DSP interactively against the retained fields (CPU only — no solver is
// reachable from a slider), check the 25-point tolerances, fit bounded candidates, and save
// named A/B comparisons. Legacy path-based inspection lives under "Technical details".
//
// Endpoints (all relative to the existing App):
//   GET  /api/hw/installed-library?q=&state=&box=&grid=&horn=&driver=&spacing=&cursor=&limit=
//   GET  /api/hw/installed-detail?ref=
//   GET  /api/hw/installed-geometry?ref=&detail=full|section
//   GET  /api/hw/installed-selection|installed-case|installed-compare   (legacy, details only)
//   GET  /api/hw/installed-pairs | installed-pair?id=
//   POST /api/hw/installed-replay   {ref, expected, revision, detail, point[, action]}
//   POST /api/hw/installed-fit      {ref, expected, revision, point, budget, slopes?, xo_candidates_hz?}
//   POST /api/hw/installed-pairs/save
//
// No acoustic arithmetic happens here: every number is the API's own field, formatted only.
// Requests carry per-slot AbortControllers + generation counters; a late response can never
// repaint a slot it no longer belongs to. Class prefix: hwi- (never collides with app.css).

import { tip } from "./glossary.js";
import { howSureHtml } from "./how_sure.js";
import { hornParts, mountHornPicker, nestedWhy } from "./horn_picker.js";
import { chart } from "./charts.js";
import { mountInstalled3D, sectionSvg } from "./hw_installed_visuals.js";
import { mountComponentPreview } from "./hw_installed_preview.js";
import { directivityHtml, mountDirectivity } from "./hw_installed_directivity.js";

const MISSING = "—";
const ROUTE = "#/hw/installed";
const esc = s => String(s == null ? "" : s)
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
  .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
const num = (v, d = 0) => (v == null || !isFinite(Number(v))) ? MISSING : Number(v).toFixed(d);
const fmtHz = v => (v == null || !isFinite(Number(v))) ? MISSING
  : Number(v) >= 1000 ? (Number(v) / 1000).toFixed(1) + " kHz" : Math.round(Number(v)) + " Hz";
const brk = s => esc(s).replace(/([_\-./])/g, "$1<wbr>");
const pill = (text, kind = "", title = "") =>
  `<span class="pill${kind ? " " + kind : ""}"${title ? ` title="${esc(title)}"` : ""}>${esc(text)}</span>`;
function refusalHtml(ref) {
  const code = String((ref && ref.code) || "REFUSED");
  const message = String((ref && ref.message) || "").trim();
  const remedy = String((ref && ref.remedy) || "").trim();
  return `<div class="hwi-refusal"><span class="hwi-code mono">${esc(code)}</span>
    <p class="hwi-refusal-msg">${esc(message || "no message was returned")}</p>
    ${remedy ? `<p class="hwi-refusal-fix"><span>Remedy</span>${esc(remedy)}</p>` : ""}</div>`;
}
const errBanner = msg => `<div class="alert error" role="alert"><b>Request failed:</b> ${esc(msg)}</div>`;
const kvHtml = rows => `<dl class="hwi-kv">${rows.filter(Boolean)
  .map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v}</dd>`).join("")}</dl>`;

// ── Scoped styles ─────────────────────────────────────────────────────────────
const STYLE_ID = "hwi-style";
const HWI_CSS = `
.hwi { display:block; min-width:0; }
.hwi [hidden] { display:none !important; }
.hwi .hwi-head { display:grid; gap:5px; min-width:0; }
.hwi .hwi-id { margin:0; font-size:0.76rem; overflow-wrap:anywhere; }
.hwi .hwi-toolbar { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin:12px 0; }
.hwi .hwi-pairbar { display:flex; flex-wrap:wrap; gap:8px; align-items:center; padding:10px 12px;
  border:1px solid var(--rule); border-radius:10px; background:var(--surface); margin-bottom:14px; }
.hwi .hwi-pairbar .hwi-slotchip { font-weight:600; }
.hwi .hwi-grid { display:grid; gap:16px; grid-template-columns:minmax(0,1fr); align-items:start; }
@media (min-width:1180px) { .hwi .hwi-grid { grid-template-columns:minmax(0,1fr) minmax(0,1fr) 300px; } }
@media (max-width:1179px) and (min-width:760px) { .hwi .hwi-grid { grid-template-columns:minmax(0,1fr) minmax(0,1fr); } .hwi .hwi-rail { grid-column:1 / -1; } }
.hwi .hwi-card { border:1px solid var(--rule); border-radius:12px; background:var(--surface); padding:12px; min-width:0; }
.hwi .hwi-card.active { outline:2px solid var(--accent); outline-offset:-2px; }
.hwi .hwi-card h3 { margin:0 0 2px; font-size:0.95rem; }
.hwi .hwi-view3d { min-height:200px; border:1px solid var(--rule); border-radius:8px; overflow:hidden; background:var(--viz-canvas); }
.hwi .hwi-section-svg { width:auto; max-width:100%; max-height:250px; height:auto; display:block; margin:0 auto; }
.hwi .hwi-rail { position:sticky; top:10px; max-height:calc(100vh - 20px); overflow-y:auto; }
.hwi .hwi-librows { max-height:42vh; overflow-y:auto; padding-right:4px; }
.hwi .hwi-libfilters { display:flex; flex-wrap:wrap; gap:8px 14px; align-items:end; }
.hwi .hwi-libfilters label { display:flex; flex-direction:column; gap:2px; font-size:0.82rem; }
.hwi .hwi-verdict > div { padding:3px 0; }
.hwi .hwi-kv { display:grid; grid-template-columns:auto 1fr; gap:2px 12px; margin:8px 0; font-size:0.82rem; }
.hwi .hwi-kv dt { color:var(--muted); } .hwi .hwi-kv dd { margin:0; }
.hwi .hwi-refusal { border:1px solid var(--bad); border-radius:8px; padding:10px 12px; margin:8px 0; }
.hwi .hwi-code { color:var(--bad); font-size:0.72rem; margin-right:8px; }
.hwi .hwi-refusal p { margin:4px 0; } .hwi .hwi-refusal-fix span { color:var(--accent-strong); font-weight:600; margin-right:6px; }
.hwi .hwi-ctl { display:grid; gap:3px; margin:10px 0; }
.hwi .hwi-ctl-head { display:flex; justify-content:space-between; align-items:baseline; gap:8px; }
.hwi .hwi-ctl-head label { font-weight:600; font-size:0.85rem; }
.hwi .hwi-ctl input[type=number], .hwi .hwi-ctl select { width:7.5em; font-family:var(--f-mono); font-size:0.82rem; }
.hwi .hwi-ctl input[type=range] { width:100%; }
.hwi .hwi-val { font-family:var(--f-mono); font-size:0.82rem; white-space:nowrap; }
.hwi .hwi-hint { font-size:0.74rem; color:var(--muted); }
.hwi .hwi-btnrow { display:flex; flex-wrap:wrap; gap:6px; margin:10px 0; }
.hwi .hwi-tabs { display:flex; gap:6px; flex-wrap:wrap; margin:8px 0; }
.hwi .hwi-tabs button[aria-pressed=true] { background:var(--accent); color:var(--on-accent); }
.hwi .hwi-verdict { border:1px solid var(--rule); border-radius:10px; padding:10px 12px; margin-top:12px; background:var(--surface); }
.hwi .hwi-librow { display:grid; grid-template-columns:1fr auto; gap:4px 12px; padding:8px 10px; border:1px solid var(--rule); border-radius:8px; margin:6px 0; }
.hwi .hwi-librow .hwi-actions { display:flex; gap:6px; align-items:start; }
.hwi .hwi-skel { display:grid; gap:8px; }
.hwi .hwi-peq { display:grid; grid-template-columns:auto 1fr 1fr 1fr auto; gap:6px; align-items:end; }
.hwi details.hwi-tech { margin-top:18px; border:1px solid var(--rule); border-radius:10px; padding:10px 12px; }
.hwi .hwi-log { font-size:0.72rem; color:var(--muted); max-height:120px; overflow:auto; }
.hwi .hwi-cursor { display:flex; gap:10px; align-items:center; flex-wrap:wrap; margin:8px 0; }
.hwi .hwi-cursor input[type=range] { flex:1 1 220px; }
.hwi .hwi-readout { font-variant-numeric:tabular-nums; }
@media (max-width:640px) { .hwi .hwi-peq { grid-template-columns:auto 1fr; } }
`;
function ensureStyles() {
  if (document.getElementById(STYLE_ID)) return;
  const el = document.createElement("style");
  el.id = STYLE_ID; el.textContent = HWI_CSS;
  document.head.appendChild(el);
}

// ── helpers ───────────────────────────────────────────────────────────────────
function defaultPoint() {
  return { xo_hz: 900, slope: "LR8", delay_channel: "woofer", delay_ms: 0,
           horn_gain_db: 0, woofer_polarity: 1, woofer_peq: [],
           normalization: "relative_at_nearest_xo_sample" };
}
const clonePoint = p => JSON.parse(JSON.stringify(p || defaultPoint()));
function pointEqual(a, b) { return JSON.stringify(a) === JSON.stringify(b); }
function signedDelay(p) { return p.delay_channel === "horn" ? -Number(p.delay_ms) : Number(p.delay_ms); }
function withSignedDelay(p, signed) {
  return { ...p, delay_channel: signed >= 0 ? "woofer" : "horn", delay_ms: Math.abs(signed) };
}
const RECOMMENDED_POLARITY = { LR2: -1, LR4: 1, LR8: 1 };

// ── the view ──────────────────────────────────────────────────────────────────
export async function viewInstalled(root, query = "") {
  ensureStyles();
  const params = new URLSearchParams(String(query || "").replace(/^[#/]+/, "").replace(/^\?/, ""));
  const slots = {
    A: { name: "A", ref: null, detail: null, geometryFull: null, geometrySection: null,
         point: defaultPoint(), lastApplied: null, lastResult: null, status: "empty",
         revision: 0, generation: 0, controller: null, history: [], error: null },
    B: { name: "B", ref: null, detail: null, geometryFull: null, geometrySection: null,
         point: defaultPoint(), lastApplied: null, lastResult: null, status: "empty",
         revision: 0, generation: 0, controller: null, history: [], error: null },
  };
  const state = {
    activeSlot: params.get("slot") === "B" ? "B" : "A",
    linkFilters: false,
    mode: params.get("mode") || "",
    libraryOpen: params.get("mode") === "library" || params.has("horn"),
    libraryCursor: null, libraryQuery: params.get("horn") || "",
    cursorFreq: null, chartTab: "level",
    linkedCamera: null, applyingCamera: false,
    savedPairs: [], candidate: null, disposed: false,
    geomCache: new Map(),
  };
  const legacy = {
    case: params.get("case") || "", run: params.get("run") || "", design: params.get("design") || "",
    box: params.get("box") || "12in", model: params.get("model") || "full",
    dx: params.get("dx") || "", dy: params.get("dy") || "", dz: params.get("dz") || "",
    open: params.get("open") || "", a: params.get("a") || "", b: params.get("b") || "",
  };

  // ── IO with abort + generation guards ──
  async function apiGet(path, signal) {
    const res = await fetch(path, { signal });
    const body = await res.json();
    if (!res.ok) throw new Error(body?.error || `HTTP ${res.status}`);
    return body;
  }
  async function apiPost(path, payload, signal) {
    const res = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload), signal });
    const body = await res.json();
    if (!res.ok) throw new Error(body?.error || `HTTP ${res.status}`);
    return body;
  }
  const log = [];
  function noteLog(line) {
    log.push(line);
    const host = root.querySelector?.("#hwi-log");
    if (host) host.textContent = log.slice(-12).join("\n");
  }

  function syncUrl() {
    const q = new URLSearchParams();
    if (slots.A.ref) q.set("a", slots.A.ref);
    if (slots.B.ref) q.set("b", slots.B.ref);
    q.set("slot", state.activeSlot);
    if (state.mode) q.set("mode", state.mode);
    if (legacy.case || legacy.run || legacy.design || legacy.open) {
      if (legacy.case) q.set("case", legacy.case);
      if (legacy.run) q.set("run", legacy.run);
      if (legacy.design) q.set("design", legacy.design);
      if (legacy.open) q.set("open", legacy.open);
      q.set("box", legacy.box); q.set("model", legacy.model);
      if (legacy.dx) q.set("dx", legacy.dx);
      if (legacy.dy) q.set("dy", legacy.dy);
      if (legacy.dz) q.set("dz", legacy.dz);
    }
    try { history.replaceState(null, "", `${ROUTE}?${q}`); } catch (_) { /* detached history in tests */ }
  }

  // ── slot loading ──
  async function loadSlot(name, ref, point) {
    const slot = slots[name];
    slot.generation += 1;
    slot.controller?.abort?.();
    slot.controller = new AbortController();
    const gen = slot.generation;
    slot.ref = ref; slot.detail = null; slot.geometryFull = null; slot.geometrySection = null;
    slot.lastResult = null; slot.status = "loading"; slot.error = null;
    if (point) slot.point = clonePoint(point);
    renderSlot(name); renderPairBar(); renderRail(); syncUrl();
    try {
      const detail = await apiGet(`/api/hw/installed-detail?ref=${encodeURIComponent(ref)}`, slot.controller.signal);
      if (gen !== slot.generation || !root.isConnected) return;
      if (!detail.ok) {
        slot.status = "refused"; slot.error = detail.refusal || { code: "REFUSED", message: "detail refused" };
        renderSlot(name); renderRail(); return;
      }
      slot.detail = detail;
      slot.status = "ready";
      {   // Picking a case collapses the library so the workspace (cards + DSP rail) is what
          // fills the screen; the toolbar button reopens it. (Screenshot feedback 23:41.)
        const lib = root.querySelector?.("#hwi-library");
        if (lib && !lib.hidden) { lib.hidden = true; state.libraryOpen = false; if (state.mode === "library") state.mode = ""; }
      }
      try { sessionStorage?.setItem("hwi-active-ref", ref); } catch (_) { /* private mode */ }
      renderSlot(name); renderPairBar(); renderRail();
      await loadGeometry(name, gen);
      if (gen !== slot.generation || !root.isConnected) return;
      await replaySlot(name, "preview");
    } catch (e) {
      if (e?.name === "AbortError" || gen !== slot.generation) return;
      slot.status = "error"; slot.error = { code: "REQUEST_FAILED", message: e.message || String(e) };
      renderSlot(name); renderRail();
    }
    maybeMatchedCompare();
  }

  async function loadGeometry(name, gen) {
    const slot = slots[name];
    if (!slot.ref) return;
    const cached = state.geomCache.get(slot.ref);
    try {
      if (cached?.full) { slot.geometryFull = cached.full; slot.geometrySection = cached.section; }
      else {
        const [section, full] = await Promise.all([
          apiGet(`/api/hw/installed-geometry?ref=${encodeURIComponent(slot.ref)}&detail=section`, slot.controller.signal),
          apiGet(`/api/hw/installed-geometry?ref=${encodeURIComponent(slot.ref)}&detail=full`, slot.controller.signal),
        ]);
        if (gen !== slot.generation || !root.isConnected) return;
        slot.geometrySection = section.ok ? section : null;
        slot.geometryFull = full.ok ? full : null;
        state.geomCache.set(slot.ref, { section: slot.geometrySection, full: slot.geometryFull });
        if (!section.ok && section.refusal) slot.error = slot.error || section.refusal;
      }
    } catch (e) {
      if (e?.name !== "AbortError") noteLog(`geometry ${name}: ${e.message || e}`);
    }
    renderSlot(name);
  }

  async function replaySlot(name, detailKind) {
    const slot = slots[name];
    if (!slot.ref || !slot.detail?.ok) return null;
    slot.generation += 1;
    slot.controller?.abort?.();
    slot.controller = new AbortController();
    const gen = slot.generation;
    const revision = ++slot.revision;
    const point = clonePoint(slot.point);
    slot.status = "editing";
    renderSlotHeader(name); renderVerdict();
    try {
      const res = await apiPost("/api/hw/installed-replay", {
        ref: slot.ref,
        expected: { physical_identity: slot.detail.case.physical_identity,
                    fields_sha256: slot.detail.case.fields_sha256 },
        revision, detail: detailKind, point,
      }, slot.controller.signal);
      if (gen !== slot.generation || slot.ref !== res.ref || revision !== res.revision
          || !root.isConnected) return null;   // late/stale response: never repaint
      if (!res.ok) {
        slot.status = "refused"; slot.error = res.refusal;
        slot.lastApplied = point;
        renderSlot(name); renderRail(); return res;
      }
      slot.lastResult = res; slot.lastApplied = point; slot.status = "ready"; slot.error = null;
      renderSlot(name);
      {   // never rebuild the rail under an active slider drag
        const ae = document.activeElement;
        const railHost = root.querySelector?.("#hwi-railhost");
        if (ae && railHost?.contains?.(ae) && ae.type === "range") syncRailValues();
        else renderRail();
      }
      renderCharts(); renderVerdict();
      directivity?.slotChanged(name);
      return res;
    } catch (e) {
      if (e?.name === "AbortError" || gen !== slot.generation) return null;
      slot.status = "error"; slot.error = { code: "REQUEST_FAILED", message: e.message || String(e) };
      slot.lastApplied = point;
      renderSlot(name); renderRail();
      return null;
    }
  }

  let directivity = null;  // directivity maps and 3D balloon (hw_installed_directivity.js)
  let previewTimer = null;
  let previewCtl = null;   // additive "Component preview (CPU)" panel (hw_installed_preview.js)
  function schedulePreview(name) {
    const names = state.linkFilters ? ["A", "B"].filter(n => slots[n].ref) : [name];
    for (const n of names) {
      slots[n].status = "editing";           // hide any stale pass badge immediately
      renderSlotHeader(n);
    }
    renderVerdict();
    clearTimeout(previewTimer);
    previewTimer = setTimeout(() => {
      if (state.disposed || !root.isConnected) return;
      for (const n of names) replaySlot(n, "preview");
      // Additive: the isolated-field preview follows the same explicit edit (its own
      // debounce/abort/digest). It never runs on page load, restore or a verified replay.
      previewCtl?.pointChanged?.(names);
    }, 220);
  }
  function applyEdit(name, mutate, { record = true, rebuild = true } = {}) {
    const targets = state.linkFilters ? ["A", "B"].filter(n => slots[n].ref) : [name];
    for (const n of targets) {
      const slot = slots[n];
      if (record) { slot.history.push(clonePoint(slot.point)); if (slot.history.length > 50) slot.history.shift(); }
      mutate(slot.point);
      slot.point = clonePoint(slot.point);
    }
    if (rebuild) syncRailControls(); else syncRailValues();
    for (const n of targets) schedulePreview(n);
  }
  function syncRailValues() {
    // In-place value sync for drags: never rebuild the rail DOM under the user's pointer.
    const p = slots[state.activeSlot].point;
    const set = (sel, v) => { const el = root.querySelector(sel); if (el && document.activeElement !== el) el.value = v; };
    set("#hwi-xo", p.xo_hz); set("#hwi-xo-num", p.xo_hz);
    set("#hwi-delay", p.delay_ms); set("#hwi-delay-num", p.delay_ms);
    set("#hwi-gain", p.horn_gain_db); set("#hwi-gain-num", p.horn_gain_db);
  }

  // ── rendering ──
  function slotLabel(slot) {
    if (!slot.ref) return "No case selected";
    const d = slot.detail;
    if (!d?.ok) return slot.status === "loading" ? "Opening…" : "Case unavailable";
    const c = d.case;
    const sp = d.axes?.spacing_mm, pr = d.axes?.projection_mm;
    const dims = sp != null ? ` · ${Math.round(sp)} / ${pr != null ? "+" + Math.round(pr) : "?"} mm` : "";
    return `${d.label || c.design_hash} · ${c.box}${dims}`;
  }
  function statusPill(slot) {
    if (slot.status === "ready" && slot.lastResult?.tolerance?.status === "pass") return pill("within tolerance", "good");
    if (slot.status === "ready" && slot.lastResult?.tolerance?.status === "known_failed") return pill("outside tolerance", "bad");
    if (slot.status === "ready") return pill("ready", "");
    if (slot.status === "editing") return pill("editing…", "warn");
    if (slot.status === "loading") return pill("opening…", "warn");
    if (slot.status === "refused" || slot.status === "error") return pill("needs attention", "bad");
    return pill("empty", "");
  }
  function dimsHtml(geo) {
    if (!geo?.ok) return `<p class="muted">Geometry unavailable for this case.</p>`;
    const d = geo.dimensions_mm || {};
    const cr = geo.clearance?.reading;
    const clearance = cr ? (cr.status === "at_least" ? `≥ ${num(cr.at_least_mm, 1)} mm (lower bound)`
      : `${num(cr.at_least_mm, 1)} mm (measured)`) : MISSING;
    return kvHtml([
      ["Axis spacing", `${num(d.spacing_axis_to_axis, 0)} mm`],
      ["Projection", `${d.projection_frontmost_ahead_of_baffle != null ? "+" : ""}${num(d.projection_frontmost_ahead_of_baffle, 0)} mm ahead of baffle`],
      ["Lip vs box top", d.lip_below_cabinet_top != null ? `${num(Math.abs(d.lip_below_cabinet_top), 0)} mm ${d.lip_below_cabinet_top >= 0 ? "below" : "above"} top` : MISSING],
      ["Box clearance", clearance],
      ["Distance", `${num(geo.bounds_mm ? 0 : null, 0) === MISSING ? "" : ""}stored pose witness`],
    ]);
  }
  function slotCardHtml(name) {
    const slot = slots[name];
    const active = state.activeSlot === name ? " active" : "";
    let body = "";
    if (slot.error && (slot.status === "refused" || slot.status === "error")) {
      body = refusalHtml(slot.error);
    } else if (!slot.ref) {
      body = `<p class="muted">Choose a solved speaker from <b>Open solved speakers</b> —
        ${name === "A" ? "pin the first case as A, then compare with B." : "B is optional; duplicate A to audition a delay change on the identical field."}</p>`;
    } else {
      body = `<div class="hwi-view3d" data-hwi-3d="${name}" ${slot.geometryFull ? `data-hwi-ready="1"` : ""}>
          <p class="muted" role="status" style="padding:10px">${slot.geometryFull ? "Loading 3-D…" : "Loading placed geometry…"}</p></div>
        ${slot.geometrySection?.ok ? sectionSvg(slot.geometrySection) : ""}
        ${dimsHtml(slot.geometrySection || slot.geometryFull)}`;
    }
    return `<section class="hwi-card${active}" data-hwi-card="${name}" aria-label="Speaker ${name}">
      <div style="display:flex;justify-content:space-between;gap:8px;align-items:start">
        <h3>${name} · ${esc(slotLabel(slot))}</h3><span data-hwi-pill="${name}">${statusPill(slot)}</span>
      </div>
      <div data-hwi-slotbody="${name}">${body}</div>
      <div class="hwi-btnrow">
        <button type="button" class="btn btn-sm" data-hwi-act="activate" data-slot="${name}">Edit ${name}</button>
        <button type="button" class="btn btn-sm" data-hwi-act="libraryA">Open solved speakers</button>
        ${slot.ref ? `<button type="button" class="btn btn-sm" data-hwi-act="change-geometry" data-slot="${name}">Change geometry</button>` : ""}
      </div>
    </section>`;
  }
  function renderSlotHeader(name) {
    const card = root.querySelector?.(`[data-hwi-card="${name}"]`);
    const slot = slots[name];
    if (card) {
      const h = card.querySelector("h3"); if (h) h.textContent = `${name} · ${slotLabel(slot)}`;
      const p = card.querySelector(`[data-hwi-pill="${name}"]`); if (p) p.innerHTML = statusPill(slot);
    }
    renderPairBar();
  }
  async function mountSlot3D(name) {
    const slot = slots[name];
    const host = root.querySelector?.(`[data-hwi-3d="${name}"]`);
    if (!host || !slot.geometryFull?.ok) return;
    if (host._hwiMountedFor === slot.ref && host.querySelector("canvas")) return;
    host._hwiMountedFor = slot.ref;
    const union = (() => {
      const a = slots.A.geometryFull?.bounds_mm, b = slots.B.geometryFull?.bounds_mm;
      if (!a || !b) return null;
      return { min_mm: a.min_mm.map((v, i) => Math.min(v, b.min_mm[i])),
               max_mm: a.max_mm.map((v, i) => Math.max(v, b.max_mm[i])) };
    })();
    await mountInstalled3D(host, slot.geometryFull, {
      label: slotLabel(slot), unionBoundsMm: union,
      initialCamera: state.linkedCamera,
      onCamera: cam => {
        state.linkedCamera = cam;
        if (state.applyingCamera) return;
        state.applyingCamera = true;
        for (const other of ["A", "B"]) {
          if (other === name) continue;
          root.querySelector?.(`[data-hwi-3d="${other}"]`)?.applyCamera?.(cam);
        }
        state.applyingCamera = false;
      },
    });
  }
  function renderSlot(name) {
    const card = root.querySelector?.(`[data-hwi-card="${name}"]`);
    if (!card) return;
    card.classList.toggle("active", state.activeSlot === name);
    const body = card.querySelector(`[data-hwi-slotbody="${name}"]`);
    const slot = slots[name];
    const existingHost = root.querySelector?.(`[data-hwi-3d="${name}"]`);
    if (existingHost?.querySelector?.("canvas") && existingHost._hwiMountedFor === slot.ref
        && slot.geometryFull?.ok && !(slot.error && (slot.status === "refused" || slot.status === "error"))) {
      renderSlotHeader(name);   // geometry + camera already mounted for this ref: keep them
      return;
    }
    if (body) {
      if (slot.error && (slot.status === "refused" || slot.status === "error")) body.innerHTML = refusalHtml(slot.error);
      else if (!slot.ref) body.innerHTML = `<p class="muted">Choose a solved speaker from <b>Open solved speakers</b>.</p>`;
      else {
        body.innerHTML = `<div class="hwi-view3d" data-hwi-3d="${name}"><p class="muted" role="status" style="padding:10px">${slot.geometryFull ? "Loading 3-D…" : "Loading placed geometry…"}</p></div>
          ${slot.geometrySection?.ok ? sectionSvg(slot.geometrySection) : ""}${dimsHtml(slot.geometrySection || slot.geometryFull)}`;
      }
    }
    renderSlotHeader(name);
    mountSlot3D(name);
  }

  function relationship() {
    const a = slots.A.detail, b = slots.B.detail;
    if (!a?.ok || !b?.ok) return "One speaker — geometry and its own DSP audition.";
    if (slots.A.ref === slots.B.ref) return "Same field, two DSP variants — exact same-sample comparison.";
    const ca = a.case, cb = b.case;
    if (ca.design_hash === cb.design_hash && ca.box === cb.box && ca.grid_id === cb.grid_id)
      return "Same horn, different placement — strict matched comparison may apply.";
    return "Different horns or configurations — side-by-side readings only; no matched delta or winner is claimed.";
  }
  function renderPairBar() {
    const host = root.querySelector?.("#hwi-pairbar");
    if (!host) return;
    host.innerHTML = `
      <span class="hwi-slotchip">A · ${esc(slotLabel(slots.A))}</span>
      <span class="muted" role="status">${esc(relationship())}</span>
      <span class="hwi-slotchip">B · ${esc(slotLabel(slots.B))}</span>
      <span style="flex:1"></span>
      <button type="button" class="btn btn-sm" data-hwi-pair="swap" ${!slots.B.ref ? "disabled title=\"Open B first\"" : ""}>Swap</button>
      <button type="button" class="btn btn-sm" data-hwi-pair="duplicate" ${!slots.A.ref ? "disabled title=\"Pin A first\"" : ""}>Duplicate as B</button>
      <button type="button" class="btn btn-sm" data-hwi-pair="resetB" ${!slots.B.ref ? "disabled title=\"Open B first\"" : ""}>Reset B filters</button>
      <button type="button" class="btn btn-sm" data-hwi-pair="copyAB" ${!slots.A.ref || !slots.B.ref ? "disabled title=\"Both A and B are needed\"" : ""}>Copy filters A → B</button>
      <button type="button" class="btn btn-sm" data-hwi-pair="link" aria-pressed="${state.linkFilters}">Link filters ${state.linkFilters ? "on" : "off"}</button>
      <button type="button" class="btn btn-sm" data-hwi-pair="undo">Undo</button>`;
    // Additive: keep the preview strip's slot/source label in step with the slots. It only
    // re-reads; a request happens only if the operator already selected preview mode.
    previewCtl?.sync?.();
  }

  // ── DSP rail ──
  function railHtml() {
    const slot = slots[state.activeSlot];
    const p = slot.point;
    const rec = RECOMMENDED_POLARITY[p.slope];
    const override = Number(p.woofer_polarity) !== rec;
    const peqRows = (p.woofer_peq || []).map((band, i) => `
      <div class="hwi-peq" data-peq-row="${i}">
        <label><input type="checkbox" data-peq-on="${i}" checked> band ${i + 1}</label>
        <label>Hz <input type="number" data-peq-fc="${i}" value="${esc(band[0])}" step="10" min="20"></label>
        <label>dB <input type="number" data-peq-g="${i}" value="${esc(band[1])}" step="0.25"></label>
        <label>Q <input type="number" data-peq-q="${i}" value="${esc(band[2])}" step="0.1" min="0.1"></label>
        <button type="button" class="btn btn-sm" data-peq-del="${i}">Remove</button>
      </div>`).join("");
    return `<section class="hwi-card hwi-rail" aria-label="DSP controls for ${state.activeSlot}">
      <h3>Editing ${state.activeSlot}</h3>
      <p class="hint" role="status">${slot.ref ? `Filters apply to ${state.activeSlot} only${state.linkFilters ? " (linked: edits mirror to both slots)" : ""}. Pose and calibration are never copied by a filter edit.`
        : "Open a solved speaker first — DSP edits need a verified field."}</p>
      <div class="hwi-ctl">
        <div class="hwi-ctl-head"><label for="hwi-xo">Crossover</label><span class="hwi-val" data-hwi-read="xo">${num(p.xo_hz, 0)} Hz</span></div>
        <input id="hwi-xo" type="range" min="700" max="1300" step="5" value="${esc(p.xo_hz)}" ${slot.ref ? "" : "disabled"}>
        <span class="hint">700–1300 Hz · nearest native sample is used and labelled on the plots · <input type="number" id="hwi-xo-num" value="${esc(p.xo_hz)}" step="5" min="700" max="1300" aria-label="Crossover in Hz" ${slot.ref ? "" : "disabled"}></span>
      </div>
      <div class="hwi-ctl">
        <div class="hwi-ctl-head"><label for="hwi-slope">Slope</label><span class="hwi-val">${esc(p.slope)}</span></div>
        <select id="hwi-slope" ${slot.ref ? "" : "disabled"}>
          ${["LR2", "LR4", "LR8"].map(s => `<option value="${s}"${s === p.slope ? " selected" : ""}>${s}</option>`).join("")}
        </select>
      </div>
      <div class="hwi-ctl">
        <div class="hwi-ctl-head"><label for="hwi-delay">Delay</label><span class="hwi-val" data-hwi-read="delay">${esc(p.delay_channel)} ${num(p.delay_ms, 4)} ms (${num(Number(p.delay_ms) * 1000, 0)} µs)</span></div>
        <input id="hwi-delay" type="range" min="0" max="1.5" step="0.00125" value="${esc(p.delay_ms)}" ${slot.ref ? "" : "disabled"}>
        <span class="hint">physical channel delay (research value, not a device command) ·
          <select id="hwi-delay-ch" aria-label="Delay channel" ${slot.ref ? "" : "disabled"}>
            <option value="woofer"${p.delay_channel === "woofer" ? " selected" : ""}>Delay woofer</option>
            <option value="horn"${p.delay_channel === "horn" ? " selected" : ""}>Delay horn</option>
          </select>
          <input type="number" id="hwi-delay-num" value="${esc(p.delay_ms)}" step="0.001" min="0" max="1.5" aria-label="Delay in milliseconds" ${slot.ref ? "" : "disabled"}> ms</span>
      </div>
      <div class="hwi-ctl">
        <div class="hwi-ctl-head"><label for="hwi-gain">Horn trim</label><span class="hwi-val" data-hwi-read="gain">${num(p.horn_gain_db, 2)} dB</span></div>
        <input id="hwi-gain" type="range" min="-12" max="6" step="0.025" value="${esc(p.horn_gain_db)}" ${slot.ref ? "" : "disabled"}>
        <span class="hint">−12…+6 dB · <input type="number" id="hwi-gain-num" value="${esc(p.horn_gain_db)}" step="0.25" aria-label="Horn trim in decibels" ${slot.ref ? "" : "disabled"}> dB</span>
      </div>
      <div class="hwi-ctl">
        <div class="hwi-ctl-head"><label>Woofer polarity</label><span class="hwi-val">${Number(p.woofer_polarity) > 0 ? "+1" : "−1"}${override ? " · override" : ""}</span></div>
        <div class="hwi-btnrow" style="margin:2px 0">
          <button type="button" class="btn btn-sm" data-hwi-pol="1" aria-pressed="${Number(p.woofer_polarity) === 1}" ${slot.ref ? "" : "disabled"}>+1</button>
          <button type="button" class="btn btn-sm" data-hwi-pol="-1" aria-pressed="${Number(p.woofer_polarity) === -1}" ${slot.ref ? "" : "disabled"}>−1</button>
        </div>
        <span class="hint">recommended for ${esc(p.slope)}: ${rec > 0 ? "+1" : "−1"}${override ? " — this setting is an explicit override" : ""}</span>
      </div>
      <div class="hwi-ctl">
        <div class="hwi-ctl-head"><label>Woofer PEQ</label>
          <label class="hint"><input type="checkbox" id="hwi-peq-bypass"> Bypass EQ</label></div>
        ${peqRows || `<p class="hint">No PEQ bands.</p>`}
        <div class="hwi-btnrow"><button type="button" class="btn btn-sm" id="hwi-peq-add" ${slot.ref && (p.woofer_peq || []).length < 2 ? "" : "disabled"}>Add band</button></div>
        <span class="hint">freq / gain / Q · cuts unlimited, boost ≤ +6 dB · at most 2 bands</span>
      </div>
      <div class="hwi-btnrow">
        <button type="button" class="btn btn-sm" id="hwi-align" ${slot.ref ? "" : "disabled"}>Align phase at crossover</button>
        <button type="button" class="btn btn-sm primary" id="hwi-check" ${slot.ref ? "" : "disabled"}>Check tolerances</button>
        <button type="button" class="btn btn-sm" id="hwi-fit" ${slot.ref ? "" : "disabled"}>Find better settings</button>
      </div>
      <div class="hwi-btnrow">
        <button type="button" class="btn btn-sm" id="hwi-revert" ${slot.lastApplied ? "" : "disabled"}>Revert</button>
        <button type="button" class="btn btn-sm" id="hwi-reset">Reset filters</button>
      </div>
      <p class="hint">Normalisation: relative at nearest crossover sample — simulated unit-drive sources,
        not measured SPL, efficiency or driver safety.</p>
      <div data-hwi-candidate>${state.candidate ? candidateHtml(state.candidate) : ""}</div>
    </section>`;
  }
  function candidateHtml(cand) {
    const c = cand.candidate;
    if (!c) return `<p class="hint">No candidate within budget.</p>`;
    return `<div class="hwi-card" style="margin-top:8px">
      <b>Suggested settings</b>
      <p class="hint">manual margin ${num(cand.incumbent.overall_margin_db, 2)} dB (${esc(cand.incumbent.status)}) →
        suggested ${num(c.overall_margin_db, 2)} dB (${esc(c.status)}) · ${esc(cand.evaluated)} evaluations</p>
      <p class="hint mono">${esc(c.point.slope)} · ${num(c.point.xo_hz, 0)} Hz · ${esc(c.point.delay_channel)} ${num(c.point.delay_ms, 4)} ms · horn ${num(c.point.horn_gain_db, 2)} dB</p>
      <div class="hwi-btnrow">
        <button type="button" class="btn btn-sm primary" id="hwi-apply-cand">Apply candidate</button>
        <button type="button" class="btn btn-sm" id="hwi-dismiss-cand">Dismiss</button>
      </div></div>`;
  }
  function renderRail() {
    const host = root.querySelector?.("#hwi-railhost");
    if (host) host.innerHTML = railHtml();
    wireRail();
  }
  function syncRailControls() {
    const rail = root.querySelector?.("#hwi-railhost");
    if (!rail) return;
    renderRail();
  }
  function renderVerdict() {
    const host = root.querySelector?.("#hwi-verdict");
    if (!host) return;
    const parts = [];
    for (const name of ["A", "B"]) {
      const slot = slots[name];
      const tol = slot.lastResult?.tolerance;
      if (!slot.ref) continue;
      if (!tol || tol.status === "not_evaluated") {
        parts.push(`<span><b>${name}</b> — nominal only; run <b>Check tolerances</b> for the 25-point verdict.</span>`);
        continue;
      }
      const rob = tol.robust_worst || {};
      const entries = [
        ["seated loss", rob.seated_loss_db], ["on-axis ripple", rob.ripple_db], ["vertical drop", rob.vertical_drop_db],
      ].filter(([, r]) => r && r.margin_db != null);
      if (!entries.length) { parts.push(`<span><b>${name}</b> — verdict undetermined (support missing).</span>`); continue; }
      const [label, worst] = entries.reduce((m, e) => e[1].margin_db < m[1].margin_db ? e : m);
      const nom = tol.nominal?.vertical_drop;
      const dropSentence = nom && nom.value_db != null
        ? ` Lowest vertical point ${num(nom.value_db, 2)} dB down (limit 6 dB).` : "";
      parts.push(`<span><b>${name}</b> — ${tol.status === "pass" ? "stays within" : tol.status === "known_failed" ? "fails" : "undetermined:"} the ${esc(label)} check is the smallest margin:
        <b>${num(worst.margin_db, 2)} dB headroom</b> (${num(worst.value_db, 2)} dB vs ${num(worst.limit_db, 1)} dB limit).${dropSentence}</span>`);
    }
    const cell = slot => slot.lastResult?.point ? `${esc(slot.lastResult.point.delay_channel)} ${num(slot.lastResult.point.delay_ms, 4)} ms` : "";
    host.innerHTML = (parts.length ? parts.map(p => `<div>${p}</div>`).join("") : `<div><span class="muted">Open a solved speaker to see its verdict here.</span></div>`)
      + `<div class="hint" style="margin-top:6px">Tolerance basis: 25 gain/delay perturbations (±0.05 ms, ±0.5 dB per slot choice) · simulated ideal sources · research reading, not a product clearance.</div>`;
  }

  // ── charts ──
  function pts(xs, ys) {
    const out = [];
    for (let i = 0; i < xs.length; i++) if (ys[i] != null && isFinite(ys[i])) out.push([xs[i], ys[i]]);
    return out;
  }
  function renderCharts() {
    const svg = root.querySelector?.("#hwi-chart-main");
    const svg2 = root.querySelector?.("#hwi-chart-second");
    if (!svg) return;
    const A = slots.A.lastResult, B = slots.B.lastResult;
    const ref = B?.series || A?.series;
    if (!ref) { svg.innerHTML = ""; if (svg2) svg2.innerHTML = ""; return; }
    const freqs = ref.freqs_hz;
    const cursor = state.cursorFreq ?? freqs[Math.floor(freqs.length / 2)];
    const vlines = [{ x: cursor, color: "var(--accent)", dash: "3 3", label: `${fmtHz(cursor)}` }];
    const Acol = "#2b7fb8", Bcol = "#d97b2b";
    if (state.chartTab === "level") {
      const series = [];
      if (A?.series) series.push({ pts: pts(freqs, A.series.on_axis.total_db), color: Acol, dash: "4 3", w: 1.2 });
      if (B?.series) series.push({ pts: pts(freqs, B.series.on_axis.total_db), color: Bcol, w: 1.8 });
      if (!B?.series && A?.series) series.push({ pts: pts(freqs, A.series.on_axis.total_db), color: Acol, w: 1.8 });
      chart(svg, { xlog: true, xlim: [Math.max(40, freqs[0]), freqs[freqs.length - 1]],
        ylim: [-24, 12], yticks: [-20, -12, -6, 0, 6], xticks: [100, 200, 400, 800, 1000, 2000, 4000],
        xlabel: "Hz", ylabel: "dB re on-axis @ xo sample", series, vlines,
        ariaLabel: "Combined on-axis level versus frequency" });
      if (svg2) {
        const s2 = [];
        const act = slots[state.activeSlot].lastResult;
        if (act?.series) {
          s2.push({ pts: pts(freqs, act.series.on_axis.horn_db), color: Acol, dash: "4 3", w: 1.1 });
          s2.push({ pts: pts(freqs, act.series.on_axis.woofer_db), color: Bcol, dash: "2 2", w: 1.1 });
          s2.push({ pts: pts(freqs, act.series.on_axis.total_db), color: "var(--ink)", w: 1.6 });
        }
        chart(svg2, { xlog: true, xlim: [Math.max(40, freqs[0]), freqs[freqs.length - 1]],
          ylim: [-40, 12], yticks: [-30, -18, -6, 0, 6], xticks: [100, 200, 400, 800, 1000, 2000, 4000],
          xlabel: "Hz", ylabel: "dB · branches + total", series: s2, vlines,
          ariaLabel: "Filtered horn, woofer and total branches" });
      }
    } else if (state.chartTab === "vertical") {
      const mk = (res, color, width, dash) => {
        const v = res?.vertical;
        if (!v?.angles_deg) return null;
        const env = res.tolerance?.status && res.tolerance.status !== "not_evaluated"
          ? v.worst_envelope_db : v.nominal_envelope_db;
        if (!env) return null;
        return { pts: pts(v.angles_deg, env), color, w: width, dash };
      };
      const series = [mk(A, Acol, 1.2, "4 3"), mk(B, Bcol, 1.8)].filter(Boolean);
      if (!series.length && !B) { const s = mk(A, Acol, 1.8); if (s) series.push(s); }
      if (!series.length && !A) { const s = mk(B, Bcol, 1.8); if (s) series.push(s); }
      const angs = (B?.vertical?.angles_deg || A?.vertical?.angles_deg || [-20, 20]);
      chart(svg, { xlim: [Math.min(...angs), Math.max(...angs)], ylim: [-9, 2],
        yticks: [-6, -3, 0], xticks: [-20, -10, 0, 10, 20], xlabel: "signed vertical angle (deg; − below axis)",
        ylabel: "dB re own on-axis mean", series,
        hlines: [{ y: -6, color: "var(--bad)", dash: "5 4" }],
        ariaLabel: "Vertical listening window lower envelope with minus 6 dB limit" });
      if (svg2) svg2.innerHTML = `<p class="hint" style="padding:8px">Nominal dashed, worst-of-25 solid (after Check tolerances).
        The −6 dB line is the vertical-drop test, not a beamwidth. Marked minima are native samples — nothing is interpolated.</p>`;
    } else {
      const act = slots[state.activeSlot].lastResult;
      const series = [];
      if (act?.series) {
        series.push({ pts: pts(freqs, act.series.on_axis.relative_phase_deg), color: Acol, w: 1.4 });
      }
      chart(svg, { xlog: true, xlim: [Math.max(40, freqs[0]), freqs[freqs.length - 1]],
        ylim: [-180, 180], yticks: [-180, -90, 0, 90, 180], xticks: [100, 200, 400, 800, 1000, 2000, 4000],
        xlabel: "Hz", ylabel: "woofer−horn phase (deg, on-axis)", series, vlines,
        hlines: [{ y: 0, color: "var(--muted)", dash: "3 3" }],
        ariaLabel: "Wrapped relative phase on axis; gaps are nulls" });
      if (svg2) {
        const s2 = act?.series ? [{ pts: pts(freqs, act.series.on_axis.cancellation_db), color: "var(--bad)", w: 1.4 }] : [];
        chart(svg2, { xlog: true, xlim: [Math.max(40, freqs[0]), freqs[freqs.length - 1]],
          ylim: [-40, 0], yticks: [-30, -20, -10, -3, 0], xticks: [100, 200, 400, 800, 1000, 2000, 4000],
          xlabel: "Hz", ylabel: "cancellation (dB)", series: s2, vlines,
          hlines: [{ y: -3, color: "var(--muted)", dash: "3 3" }],
          ariaLabel: "On-axis cancellation versus frequency" });
      }
    }
    const readout = root.querySelector?.("#hwi-cursor-readout");
    if (readout && ref) {
      const idx = freqs.reduce((best, f, i) => Math.abs(f - cursor) < Math.abs(freqs[best] - cursor) ? i : best, 0);
      const fmt = res => res?.series?.on_axis?.total_db?.[idx] != null ? `${num(res.series.on_axis.total_db[idx], 1)} dB` : MISSING;
      readout.textContent = `${fmtHz(freqs[idx])} · A ${fmt(A)} · B ${fmt(B)}`;
    }
  }

  // ── library ──
  async function loadLibrary(append) {
    const host = root.querySelector?.("#hwi-library-rows");
    if (!host) return;
    const q = encodeURIComponent(root.querySelector("#hwi-lib-q")?.value || state.libraryQuery || "");
    const st = encodeURIComponent(root.querySelector("#hwi-lib-state")?.value || "all");
    const box = encodeURIComponent(root.querySelector("#hwi-lib-box")?.value || "");
    const grid = encodeURIComponent(root.querySelector("#hwi-lib-grid")?.value || "");
    const cursor = append && state.libraryCursor ? `&cursor=${encodeURIComponent(state.libraryCursor)}` : "";
    try {
      const res = await apiGet(`/api/hw/installed-library?q=${q}&state=${st}&box=${box}&grid=${grid}&limit=25${cursor}`);
      if (!root.isConnected) return;
      state.libraryCursor = res.next_cursor;
      const fmtDate = iso => {
        const d = new Date(iso || "");
        return isNaN(d) ? MISSING : d.toLocaleString(undefined,
          { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
      };
      const statePill = row => row.result_state === "solved"
        ? pill("Solved", "good", "Stored metadata says solved; field bytes are verified when you open the row")
        : row.result_state === "build_only"
          ? pill("Build only", "warn", "Mesh built, no solved fields in this record")
          : pill("Needs attention", "bad", row.attention_reason || "This record needs attention before use");
      // Collapse duplicate observations of the same assembly (server sorts solved first, so
      // the group's first row is the representative): "solved (+3 builds)" instead of 4 rows
      // of near-identical gibberish. Grouping only on the unfiltered "all" view.
      let displayRows = res.rows || [];
      const groupCounts = new Map();
      if (!append && st === "all") {
        const seen = new Set();
        displayRows = displayRows.filter(row => {
          const key = [row.horn_design, row.box, row.grid_id,
            row.spacing_mm != null ? Math.round(row.spacing_mm) : "?",
            row.projection_mm != null ? Math.round(row.projection_mm) : "?"].join("|");
          groupCounts.set(key, (groupCounts.get(key) || 0) + 1);
          if (seen.has(key)) return false;
          seen.add(key);
          return true;
        });
        for (const row of displayRows) {
          const key = [row.horn_design, row.box, row.grid_id,
            row.spacing_mm != null ? Math.round(row.spacing_mm) : "?",
            row.projection_mm != null ? Math.round(row.projection_mm) : "?"].join("|");
          row._groupCount = groupCounts.get(key) || 1;
        }
      }
      const rowsHtml = displayRows.map(row => `
        <div class="hwi-librow">
          <div>
            <b>${esc(/^wrap|\u00b7/.test(row.label || "") ? row.label.replace("speaker_v1 ", "") : `${row.horn_family || "Speaker"} ${row.horn_design || ""}`)}</b>
            ${statePill(row)}
            ${row._groupCount > 1 ? `<span class="hint">(+${row._groupCount - 1} more observation${row._groupCount > 2 ? "s" : ""})</span>` : ""}
            <div class="hint">${row.spacing_mm != null ? `${num(row.spacing_mm, 0)} mm spacing${row.projection_mm != null ? ` · +${num(row.projection_mm, 0)} mm ahead` : ""} · ` : ""}${esc(row.box || "")}${row.cabinet_mm ? ` (${row.cabinet_mm.map(v => num(v, 0)).join("×")} mm)` : ""} · ${esc(row.driver_label || "")} · ${row.n_frequencies ? `${esc(row.n_frequencies)} freq` : ""} · ${fmtDate(row.date)}${row.score_present ? " · scored" : ""}</div>
            ${row.attention_reason ? `<div class="hint">${esc(row.attention_reason)}</div>` : ""}
          </div>
          <div class="hwi-actions">
            <button type="button" class="btn btn-sm" data-hwi-open="A" data-ref="${esc(row.ref)}">Pin as A</button>
            <button type="button" class="btn btn-sm" data-hwi-open="B" data-ref="${esc(row.ref)}">Compare as B</button>
          </div>
        </div>`).join("");
      const more = res.next_cursor ? `<button type="button" class="btn btn-sm" id="hwi-lib-more">More (${esc(res.count)} speakers)</button>` : "";
      const target = append ? host : root.querySelector("#hwi-library-rows");
      if (append) host.insertAdjacentHTML("beforeend", rowsHtml + more);
      else target.innerHTML = rowsHtml + more || `<p class="muted">No speakers match.</p>`;
      const moreBtn = root.querySelector("#hwi-lib-more");
      moreBtn?.addEventListener("click", () => { moreBtn.remove(); loadLibrary(true); });
      noteLog(`library: ${res.count} match(es), scan ${JSON.stringify(res.scan?.coverage || [])}`);
    } catch (e) {
      host.innerHTML = errBanner(e.message || String(e));
    }
  }

  // ── matched compare (strict, legacy reader) ──
  let matchedFor = "";
  function maybeMatchedCompare() {
    const a = slots.A.detail, b = slots.B.detail;
    const host = root.querySelector?.("#hwi-matched");
    if (!host || !a?.ok || !b?.ok) return;
    const ca = a.case, cb = b.case;
    const same = ca.design_hash === cb.design_hash && ca.box === cb.box && ca.grid_id === cb.grid_id
      && slots.A.ref !== slots.B.ref;
    if (!same) {
      host.innerHTML = slots.A.ref && slots.B.ref
        ? `<span class="hint">Strict matched comparison unavailable: ${ca.design_hash === cb.design_hash ? "different boxes/grids or fields" : "different horns (frame origins differ)"} — side-by-side readings only.</span>` : "";
      matchedFor = "";
      return;
    }
    const key = `${slots.A.ref}|${slots.B.ref}`;
    if (matchedFor === key) return;
    matchedFor = key;
    host.innerHTML = `<span class="hint" role="status">Checking strict comparability…</span>`;
    const da = a.provenance?.case_dir_label, db = b.provenance?.case_dir_label;
    if (!da || !db) { host.innerHTML = ""; return; }
    apiGet(`/api/hw/installed-compare?a=${encodeURIComponent(da)}&b=${encodeURIComponent(db)}`)
      .then(res => {
        if (!root.isConnected || matchedFor !== key) return;
        host.innerHTML = res.ok
          ? `<b>Matched comparison available.</b> <span class="hint">${esc(res.notes || JSON.stringify(res.compatibility || {}))}</span>`
          : refusalHtml(res.refusal);
      })
      .catch(e => { if (root.isConnected) host.innerHTML = errBanner(e.message || String(e)); });
  }

  // ── saved comparisons ──
  async function loadSavedList() {
    const host = root.querySelector?.("#hwi-saved");
    if (!host) return;
    try {
      const res = await apiGet("/api/hw/installed-pairs");
      state.savedPairs = res.pairs || [];
      host.innerHTML = state.savedPairs.length ? state.savedPairs.map(p => `
        <div class="hwi-btnrow" style="margin:4px 0">
          <button type="button" class="btn btn-sm" data-hwi-saved="${esc(p.id)}">${esc(p.title || p.id)}</button>
          <span class="hint">rev ${esc(p.revision)} · ${esc(p.relationship || "")}</span>
        </div>`).join("") : `<p class="hint">No saved comparisons yet.</p>`;
    } catch (e) { host.innerHTML = errBanner(e.message || String(e)); }
  }
  async function openSaved(id) {
    try {
      const res = await apiGet(`/api/hw/installed-pair?id=${encodeURIComponent(id)}`);
      if (!res.ok) { noteLog(`saved pair refused: ${res.refusal?.message || ""}`); return; }
      const sA = res.pair.slots?.A, sB = res.pair.slots?.B;
      if (sA?.ref) await loadSlot("A", sA.ref, sA.point);
      if (sB?.ref) await loadSlot("B", sB.ref, sB.point);
      for (const [n, s] of [["A", sA], ["B", sB]]) {
        if (s && s.status !== "available") noteLog(`saved slot ${n}: ${s.status} — ${s.reason || ""} (rebind by saving again)`);
      }
      state.activeSlot = sB?.ref ? "B" : "A";
      renderAll();
    } catch (e) { noteLog(`saved pair: ${e.message || e}`); }
  }
  async function saveComparison() {
    const slot = slots.A;
    if (!slot.ref || !slot.detail?.ok) return;
    const title = root.querySelector("#hwi-save-title")?.value || `Comparison ${new Date().toISOString().slice(0, 16)}`;
    const mk = s => s.ref ? { ref: s.ref, point: clonePoint(s.point) } : null;
    const payload = { title, slots: { A: mk(slots.A), ...(slots.B.ref ? { B: mk(slots.B) } : {}) },
                      relationship: relationship().slice(0, 80) };
    try {
      const res = await apiPost("/api/hw/installed-pairs/save", payload);
      noteLog(res.ok ? `saved comparison ${res.pair.id} rev ${res.pair.revision}` : `save refused: ${res.refusal?.message || ""}`);
      if (res.ok) await loadSavedList();
    } catch (e) { noteLog(`save: ${e.message || e}`); }
  }

  // ── exports ──
  function exportSettings() {
    const doc = {
      kind: "hornlab-installed-dsp-export-v1", research_only: true,
      exported_at: new Date().toISOString(),
      slots: ["A", "B"].filter(n => slots[n].ref).map(n => ({
        slot: n, ref: slots[n].ref,
        expected: { physical_identity: slots[n].detail?.case?.physical_identity,
                    fields_sha256: slots[n].detail?.case?.fields_sha256 },
        grid_id: slots[n].detail?.case?.grid_id, point: clonePoint(slots[n].point),
      })),
    };
    const blob = new Blob([JSON.stringify(doc, null, 2)], { type: "application/json" });
    triggerDownload(URL.createObjectURL(blob), "installed-dsp-settings.json");
  }
  function triggerDownload(href, name) {
    const a = document.createElement("a");
    a.href = href; a.download = name; a.click();
    setTimeout(() => URL.revokeObjectURL?.(href), 4000);
  }
  function exportPlot() {
    const svg = root.querySelector?.("#hwi-chart-main");
    if (!svg) return;
    try {
      const xml = new XMLSerializer().serializeToString(svg);
      const img = new Image();
      img.onload = () => {
        const canvas = document.createElement("canvas");
        canvas.width = img.width || 900; canvas.height = img.height || 320;
        canvas.getContext("2d").drawImage(img, 0, 0);
        triggerDownload(canvas.toDataURL("image/png"), "installed-comparison.png");
      };
      img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(xml);
    } catch (e) { noteLog(`plot export: ${e.message || e}`); }
  }

  // ── rail wiring ──
  function wireRail() {
    const rail = root.querySelector?.("#hwi-railhost");
    if (!rail) return;
    const name = state.activeSlot;
    const on = (sel, ev, fn) => { root.querySelector(sel)?.addEventListener(ev, fn); };
    const readNum = el => { const v = Number(el?.value); return isFinite(v) ? v : null; };
    on("#hwi-xo", "input", e => {
      const v = readNum(e.target); if (v == null) return;
      applyEdit(name, p => { p.xo_hz = v; }, { record: false, rebuild: false });
      const numEl = root.querySelector("#hwi-xo-num"); if (numEl) numEl.value = v;
      const rd = root.querySelector('[data-hwi-read="xo"]'); if (rd) rd.textContent = `${Math.round(v)} Hz`;
    });
    on("#hwi-xo-num", "change", e => {
      const v = readNum(e.target); if (v == null) return;
      applyEdit(name, p => { p.xo_hz = v; });
    });
    on("#hwi-slope", "change", e => {
      const slope = e.target.value;
      applyEdit(name, p => {
        const wasRecommended = Number(p.woofer_polarity) === RECOMMENDED_POLARITY[p.slope];
        p.slope = slope;
        if (wasRecommended) p.woofer_polarity = RECOMMENDED_POLARITY[slope];
      });
    });
    on("#hwi-delay", "input", e => {
      const v = readNum(e.target); if (v == null) return;
      applyEdit(name, p => { p.delay_ms = v; }, { record: false, rebuild: false });
      const rd = root.querySelector('[data-hwi-read="delay"]');
      if (rd) rd.textContent = `${slots[name].point.delay_channel} ${v.toFixed(4)} ms (${Math.round(v * 1000)} µs)`;
    });
    on("#hwi-delay", "change", () => {});
    on("#hwi-delay-ch", "change", e => {
      const ch = e.target.value;
      applyEdit(name, p => { p.delay_channel = ch; });
    });
    on("#hwi-delay-num", "change", e => {
      const v = readNum(e.target); if (v == null) return;
      applyEdit(name, p => { p.delay_ms = Math.max(0, v); });
    });
    on("#hwi-gain", "input", e => {
      const v = readNum(e.target); if (v == null) return;
      applyEdit(name, p => { p.horn_gain_db = v; }, { record: false, rebuild: false });
      const rd = root.querySelector('[data-hwi-read="gain"]'); if (rd) rd.textContent = `${v.toFixed(2)} dB`;
    });
    on("#hwi-gain-num", "change", e => {
      const v = readNum(e.target); if (v == null) return;
      applyEdit(name, p => { p.horn_gain_db = v; });
    });
    rail.querySelectorAll?.('input[type="range"]').forEach(el =>
      el.addEventListener("change", () => {
        const slot = slots[name];
        if (slot.lastApplied && !pointEqual(slot.point, slot.lastApplied)) {
          slot.history.push(clonePoint(slot.lastApplied));
        }
      }));
    rail.querySelectorAll?.("[data-hwi-pol]").forEach(btn => btn.addEventListener("click", () => {
      applyEdit(name, p => { p.woofer_polarity = Number(btn.dataset.hwiPol); });
    }));
    on("#hwi-peq-bypass", "change", e => {
      const bypass = e.target.checked;
      applyEdit(name, p => {
        if (bypass) { p._peqStash = clonePoint(p).woofer_peq; p.woofer_peq = []; }
        else { p.woofer_peq = p._peqStash || []; delete p._peqStash; }
      });
    });
    rail.querySelectorAll?.("[data-peq-fc],[data-peq-g],[data-peq-q]").forEach(el =>
      el.addEventListener("change", () => {
        const idx = Number((el.dataset.peqFc ?? el.dataset.peqG ?? el.dataset.peqQ));
        applyEdit(name, p => {
          const rows = p.woofer_peq.map(b => [...b]);
          const fc = Number(root.querySelector(`[data-peq-fc="${idx}"]`)?.value);
          const g = Number(root.querySelector(`[data-peq-g="${idx}"]`)?.value);
          const q = Number(root.querySelector(`[data-peq-q="${idx}"]`)?.value);
          if ([fc, g, q].every(isFinite)) rows[idx] = [fc, g, q];
          p.woofer_peq = rows;
        });
      }));
    rail.querySelectorAll?.("[data-peq-del]").forEach(btn => btn.addEventListener("click", () => {
      const idx = Number(btn.dataset.peqDel);
      applyEdit(name, p => { p.woofer_peq = (p.woofer_peq || []).filter((_, i) => i !== idx); });
    }));
    on("#hwi-peq-add", "click", () => {
      applyEdit(name, p => { p.woofer_peq = [...(p.woofer_peq || []), [300, -3, 1.2]]; });
    });
    on("#hwi-align", "click", async () => {
      const slot = slots[name];
      if (!slot.ref) return;
      try {
        const res = await apiPost("/api/hw/installed-replay", {
          ref: slot.ref, action: "align_phase",
          expected: { physical_identity: slot.detail.case.physical_identity,
                      fields_sha256: slot.detail.case.fields_sha256 },
          point: clonePoint(slot.point) });
        if (res.ok && res.point) {
          const { signed_woofer_delay_ms, recommended_polarity, polarity_override, ...clean } = res.point;
          applyEdit(name, p => { Object.assign(p, clean); });
        }
      } catch (e) { noteLog(`align phase: ${e.message || e}`); }
    });
    on("#hwi-check", "click", () => replaySlot(name, "check"));
    on("#hwi-fit", "click", async () => {
      const slot = slots[name];
      if (!slot.ref) return;
      try {
        const res = await apiPost("/api/hw/installed-fit", {
          ref: slot.ref, budget: 240,
          expected: { physical_identity: slot.detail.case.physical_identity,
                      fields_sha256: slot.detail.case.fields_sha256 },
          point: clonePoint(slot.point) });
        if (res.ok) { state.candidate = { ...res, slot: name }; renderRail(); }
        else noteLog(`fit refused: ${res.refusal?.message || ""}`);
      } catch (e) { noteLog(`fit: ${e.message || e}`); }
    });
    on("#hwi-apply-cand", "click", () => {
      const cand = state.candidate?.candidate?.point;
      if (!cand) return;
      const { signed_woofer_delay_ms, recommended_polarity, polarity_override, ...clean } = cand;
      applyEdit(state.candidate.slot || name, p => { Object.assign(p, clean); });
      state.candidate = null; renderRail();
    });
    on("#hwi-dismiss-cand", "click", () => { state.candidate = null; renderRail(); });
    on("#hwi-revert", "click", () => {
      const slot = slots[name];
      if (slot.lastApplied) { slot.point = clonePoint(slot.lastApplied); renderRail(); schedulePreview(name); }
    });
    on("#hwi-reset", "click", () => applyEdit(name, p => { Object.assign(p, defaultPoint()); }));
  }

  function renderAll() {
    // with nothing open there is nothing to tune or plot, so those panels stay out of the way
    root.querySelector("#hwi-root")?.classList?.toggle("hwi-empty", !slots.A.ref && !slots.B.ref);
    renderPairBar(); renderSlot("A"); renderSlot("B"); renderRail(); renderCharts(); renderVerdict(); maybeMatchedCompare();
  }

  // ── shell ──
  root.innerHTML = `<div class="hwi" id="hwi-root">
    <div class="hwi-head">
      <p class="eyebrow">Horn + woofer / Installed</p>
      <h2>Crossover tuner</h2>
      <p>Change filters by hand and compare two speakers. To browse results, open <a href="#/speakers">Speakers</a>.</p>
      <p class="hint" style="margin:0" data-hwi-claim>Works on stored solves with ideal drivers. <b>No slider here can start a solve.</b></p>
    </div>
    <div class="hwi-toolbar">
      <button type="button" class="btn primary btn-sm" id="hwi-open-lib">Open solved speakers</button>
      <button type="button" class="btn btn-sm" id="hwi-open-build">New combination</button>
      <span style="flex:1"></span>
      <input id="hwi-save-title" type="text" placeholder="Comparison title" aria-label="Comparison title" style="width:11em">
      <button type="button" class="btn btn-sm" id="hwi-save">Save comparison</button>
      <button type="button" class="btn btn-sm" id="hwi-export-json">Export settings (.json)</button>
      <button type="button" class="btn btn-sm" id="hwi-export-png">Export plot (.png)</button>
    </div>
    <div id="hwi-preview-host"></div>
    <section id="hwi-library" class="hwi-card" ${state.libraryOpen ? "" : "hidden"} aria-label="Solved speaker library">
      <h3>Open solved speakers</h3>
      <p class="hint">Metadata first — opening a row verifies its stored field bytes before any acoustic use.
        A valid field may have no score. Rejected and historical rows stay findable under "needs attention".</p>
      <div class="hwi-libfilters">
        <label>Search <input id="hwi-lib-q" type="search" value="${esc(state.libraryQuery)}" placeholder="horn, box, id…"></label>
        <label>State <select id="hwi-lib-state">
          <option value="all">all</option><option value="solved">solved</option>
          <option value="build_only">build only</option><option value="needs_attention">needs attention</option>
        </select></label>
        <label>Box <input id="hwi-lib-box" type="text" placeholder="10in_28L" style="width:7em"></label>
        <label>Grid <input id="hwi-lib-grid" type="text" placeholder="g51…" style="width:7em"></label>
        <button type="button" class="btn btn-sm" id="hwi-lib-go">Search</button>
        <button type="button" class="btn btn-sm" id="hwi-lib-rescan">Rescan</button>
      </div>
      <div id="hwi-library-rows" class="hwi-librows"><p class="hint" role="status">Candidates appear while rows verify on open.</p></div>
    </section>
    <section id="hwi-build" class="hwi-card" style="margin-bottom:16px" aria-label="New combination" hidden>
      <h3>New combination</h3>
      <div id="hwi-build-host"><p class="hint">Clone a solved speaker or start from an exact horn occurrence, set spacing-first placement,
        prepare geometry on the CPU, then review one deliberate BEM solve. The builder mounts in this panel.</p></div>
    </section>
    <div class="hwi-pairbar" id="hwi-pairbar"></div>
    <div class="hwi-matched" id="hwi-matched" style="margin-bottom:10px"></div>
    <div class="hwi-grid">
      <div data-hwi-slotA>${slotCardHtml("A")}</div>
      <div data-hwi-slotB>${slotCardHtml("B")}</div>
      <div id="hwi-railhost">${railHtml()}</div>
    </div>
    <section class="hwi-card" style="margin-top:16px" aria-label="Acoustic comparison">
      ${howSureHtml("together")}
      <div class="hwi-tabs" role="group" aria-label="Chart">
        <button type="button" class="btn btn-sm" data-hwi-tab="level" aria-pressed="${state.chartTab === "level"}">Combined level</button>
        <button type="button" class="btn btn-sm" data-hwi-tab="vertical" aria-pressed="${state.chartTab === "vertical"}">Vertical window</button>
        <button type="button" class="btn btn-sm" data-hwi-tab="phase" aria-pressed="${state.chartTab === "phase"}">Phase &amp; cancellation</button>
        <span style="flex:1"></span>
        <span class="hint">A dashed blue · B solid orange</span>
      </div>
      <div class="hwi-cursor">
        <label for="hwi-cursor-range">Cursor</label>
        <input id="hwi-cursor-range" type="range" min="40" max="4000" step="1" aria-label="Shared cursor frequency in hertz">
        <span class="hwi-val hwi-readout" id="hwi-cursor-readout" role="status">—</span>
      </div>
      <svg id="hwi-chart-main" tabindex="0" role="img" aria-label="Acoustic comparison chart"></svg>
      <svg id="hwi-chart-second" role="img" aria-label="Branch detail chart"></svg>
      <div class="hwi-verdict" id="hwi-verdict" role="status"></div>
    </section>
    ${directivityHtml()}
    <section class="hwi-card" style="margin-top:16px" aria-label="Saved comparisons">
      <h3>Saved comparisons</h3>
      <div id="hwi-saved"><p class="hint" role="status">Loading…</p></div>
    </section>
    <details class="hwi-tech" id="hwi-tech">
      <summary>Technical details — legacy inspection, identity records &amp; request log</summary>
      <div id="hwi-tech-host">
        <p class="hint">Old links keep working: <code>case/run/design/box/model/dx/dy/dz/open/a/b/mode</code> are honoured here.
          The pre-manifest control exercises the historical-import refusal on purpose.</p>
        <div class="hwi-btnrow">
          <button type="button" class="btn btn-sm" id="hwi-premanifest">Try the pre-manifest control</button>
          <button type="button" class="btn btn-sm" id="hwi-legacy-open">Open legacy case path…</button>
        </div>
        <div data-hwi-legacyout></div>
        <form id="hwi-legacy-compare">
          <h4>Compare two stored cases (strict)</h4>
          <label>A dir <input name="a" type="text" size="42" value="${esc(legacy.a)}"></label>
          <label>B dir <input name="b" type="text" size="42" value="${esc(legacy.b)}"></label>
          <button type="submit" class="btn btn-sm">Compare</button>
        </form>
        <div data-hwi-legacycompare></div>
      </div>
      <h4>Request log</h4>
      <pre class="hwi-log" id="hwi-log"></pre>
    </details>
  </div>`;

  // ── new combination builder (slice F host) ──
  const buildState = { reviewId: null, digest: null, summary: null, jobId: null, timers: new Set() };
  function buildDraftFromForm() {
    const srcKind = root.querySelector("#hwi-build-src")?.value || "cloneA";
    const draft = {
      box: root.querySelector("#hwi-build-box")?.value || "10in_28L",
      model: root.querySelector("#hwi-build-model")?.value || "full",
      grid: root.querySelector("#hwi-build-grid")?.value || "full",
    };
    if (srcKind === "cloneA" && slots.A.ref) draft.clone_ref = slots.A.ref;
    else if (srcKind === "cloneB" && slots.B.ref) draft.clone_ref = slots.B.ref;
    else {
      draft.run = root.querySelector("#hwi-build-run")?.value || "";
      draft.design = root.querySelector("#hwi-build-design")?.value || "";
    }
    const placementKind = root.querySelector('input[name="hwi-placement"]:checked')?.value || "spacing";
    draft.placement = placementKind === "spacing"
      ? { kind: "spacing",
          spacing_mm: Number(root.querySelector("#hwi-build-spacing")?.value || 220),
          projection_mm: Number(root.querySelector("#hwi-build-projection")?.value || 80) }
      : { kind: "flush" };
    return draft;
  }
  function renderBuild() {
    const host = root.querySelector("#hwi-build-host");
    if (!host) return;
    const baseBox = slots.A.detail?.case?.box || slots.B.detail?.case?.box || "10in_28L";
    host.innerHTML = `
      <p class="hint">Start from an exact saved horn or clone a solved speaker. A solved A stays pinned and usable;
        moving geometry here never changes A's verified field — it drafts a new identity for review.</p>
      <div class="hwi-btnrow">
        <label>Source <select id="hwi-build-src">
          <option value="cloneA"${slots.A.ref ? "" : " disabled"}>Clone A (${esc(slotLabel(slots.A))})</option>
          <option value="cloneB"${slots.B.ref ? "" : " disabled"}>Clone B (${esc(slotLabel(slots.B))})</option>
          <option value="run_design">A solved horn</option>
        </select></label>
        <input id="hwi-build-run" type="hidden"><input id="hwi-build-design" type="hidden">
      </div>
      <div id="hwi-build-horn"></div>
      <div class="hwi-btnrow">
        <label>Cabinet <select id="hwi-build-box">
          ${["10in_28L", "10in", "12in", "10in_narrow", "12in_narrow"].map(b =>
            `<option value="${b}"${b === baseBox ? " selected" : ""}>${b}</option>`).join("")}
        </select></label>
        <label>Model <select id="hwi-build-model"><option value="full">full</option><option value="half">half</option></select></label>
        <label>Grid <select id="hwi-build-grid"><option value="full">full (51-pt)</option><option value="search">search (28-pt)</option></select></label>
      </div>
      <fieldset style="border:1px solid var(--rule);border-radius:8px">
        <legend class="hint">Placement</legend>
        <label><input type="radio" name="hwi-placement" value="spacing" checked> Spacing-first (vertical axis spacing held fixed)</label>
        <div class="hwi-btnrow">
          <label>Axis spacing <input id="hwi-build-spacing" type="number" value="220" step="1" min="1" style="width:6em"> mm</label>
          <label>Frontmost ahead of baffle <input id="hwi-build-projection" type="number" value="80" step="1" style="width:6em"> mm</label>
        </div>
        <label><input type="radio" name="hwi-placement" value="flush"> Historical flush (nominal pose)</label>
      </fieldset>
      <div class="hwi-btnrow">
        <button type="button" class="btn primary btn-sm" id="hwi-build-review">Review solve plan</button>
        <span class="hint" role="status" data-hwi-build-status>Reviewing is pure: no build, no solve, no dispatch.</span>
      </div>
      <div id="hwi-build-summary"></div>
      <div id="hwi-build-monitor"></div>`;
    if (legacy.run && legacy.design && !slots.A.ref && !slots.B.ref) {   // a link that names a horn fills the form with it
      for (const [sel, value] of [["#hwi-build-src", "run_design"], ["#hwi-build-run", legacy.run], ["#hwi-build-design", legacy.design],
                                  ["#hwi-build-box", params.get("box")]]) { const el = root.querySelector(sel); if (el && value) el.value = value; }
    }
    if (!slots.A.ref && !slots.B.ref) { const src = root.querySelector("#hwi-build-src"); if (src) src.value = "run_design"; }
    root.querySelector("#hwi-build-src")?.addEventListener("change", showBuildHorn);
    showBuildHorn();
    root.querySelector("#hwi-build-review")?.addEventListener("click", planBuild);
    // Additive (component preview): a draft edit refreshes the preview. The panel debounces,
    // coalesces and aborts its own requests; nothing here dispatches or edits a slot.
    for (const sel of ["#hwi-build-src", "#hwi-build-run", "#hwi-build-design", "#hwi-build-box",
                       "#hwi-build-model", "#hwi-build-grid", "#hwi-build-spacing",
                       "#hwi-build-projection", 'input[name="hwi-placement"]']) {
      root.querySelectorAll(sel).forEach(el => el.addEventListener("change", () => previewCtl?.draftChanged?.()));
    }
  }
  /** The horn the draft starts from, when it does not clone a solved speaker. */
  function showBuildHorn() {
    const host = root.querySelector("#hwi-build-horn"), run = root.querySelector("#hwi-build-run"), design = root.querySelector("#hwi-build-design");
    if (!host || !run || !design) return;
    host.hidden = root.querySelector("#hwi-build-src")?.value !== "run_design";
    if (host.hidden) return;
    mountHornPicker(host, { horn: run.value && design.value ? `runs/${run.value.replaceAll("~", "/")}/designs/${design.value}` : "", why: nestedWhy, onPick: r => {
      const at = hornParts(r.key);
      run.value = at.run; design.value = at.design;
      const old = root.querySelector("#hwi-build-summary"); if (old) old.innerHTML = "";     // that review was of another horn
      buildState.reviewId = null;
      previewCtl?.draftChanged?.();
    } });
  }
  // Additive (component preview): prefill the existing builder from a preview draft and run the
  // existing review only. No job, no solve, no GPU; the operator still reviews and confirms.
  function reviewPreviewDraft(draft) {
    const panel = $("#hwi-build");
    if (!panel || !draft || typeof draft !== "object")
      return { ok: false, reason: "the New combination builder is not available" };
    const placement = (draft.placement && typeof draft.placement === "object") ? draft.placement : { kind: "flush" };
    if (placement.kind === "offset")
      return { ok: false, reason: "an exact offset placement cannot be typed into this form; review it from the preview or as spacing/flush" };
    const cloneRef = draft.clone_ref || "";
    let srcKind = "cloneA";
    if (cloneRef && cloneRef === slots.B.ref) srcKind = "cloneB";
    else if (cloneRef && cloneRef !== slots.A.ref) {
      if (draft.run && draft.design) srcKind = "run_design";
      else return { ok: false, reason: "this draft clones a case that is not open as A or B; open it first, then review" };
    } else if (!cloneRef && !(draft.run && draft.design)) {
      return { ok: false, reason: "this draft's source cannot be typed into the builder form; open the occurrence as A or B first" };
    }
    if (srcKind === "cloneA" && !slots.A.ref) return { ok: false, reason: "pin the cloned case as A first, then review" };
    if (srcKind === "cloneB" && !slots.B.ref) return { ok: false, reason: "open the cloned case as B first, then review" };
    panel.hidden = false;
    state.mode = "build";
    syncUrl();
    renderBuild();
    const setVal = (sel, value) => { const el = $(sel); if (el && value != null) el.value = value; };
    setVal("#hwi-build-src", srcKind);
    if (srcKind === "run_design") { setVal("#hwi-build-run", draft.run); setVal("#hwi-build-design", draft.design); }
    showBuildHorn();
    setVal("#hwi-build-box", draft.box);
    setVal("#hwi-build-model", draft.model);
    setVal("#hwi-build-grid", draft.grid);
    const kind = placement.kind === "spacing" ? "spacing" : "flush";
    const radio = root.querySelector(`input[name="hwi-placement"][value="${kind}"]`);
    if (radio) radio.checked = true;
    if (kind === "spacing") {
      setVal("#hwi-build-spacing", placement.spacing_mm);
      setVal("#hwi-build-projection", placement.projection_mm);
    }
    panel.scrollIntoView?.({ block: "nearest" });
    planBuild();
    return { ok: true };
  }
  async function planBuild() {
    const summaryHost = root.querySelector("#hwi-build-summary");
    const status = root.querySelector("[data-hwi-build-status]");
    if (!summaryHost) return;
    status.textContent = "Reviewing…";
    let res;
    try {
      res = await apiPost("/api/hw/installed-plan", { draft: buildDraftFromForm() });
    } catch (e) {
      summaryHost.innerHTML = errBanner(e.message || String(e));
      status.textContent = "";
      return;
    }
    if (!res.ok) {
      summaryHost.innerHTML = refusalHtml(res.refusal);
      status.textContent = "Fix the draft, then review again.";
      buildState.reviewId = null;
      return;
    }
    // the server refuses a locked solve anyway; say so before the click, not after it
    const auth = res.summary.exact_hit ? null : await apiGet("/api/hw/authorization").catch(() => null);
    const locked = auth && auth.allowed === false ? auth.reason || "needs owner approval" : "";
    buildState.reviewId = res.review_id;
    buildState.digest = res.digest;
    buildState.summary = res.summary;
    const s = res.summary;
    const cost = s.cost_seconds_estimate != null
      ? `≈${num(s.cost_seconds_estimate, 0)} s (from ${esc(s.cost_source || "a comparable stored case")})`
      : "Unknown (no comparable stored solve)";
    const reuseHtml = (s.reuse || []).map(r => `
      <div class="hwi-btnrow" style="margin:4px 0">
        <span>${esc(r.label)} · ${esc(r.result_state)}${r.exact_identity ? " · exact identity" : ""}</span>
        ${r.result_state === "solved" ? `<button type="button" class="btn btn-sm" data-build-open="${esc(r.ref)}">Open existing result</button>` : ""}
      </div>`).join("");
    summaryHost.innerHTML = `
      <div class="hwi-card" style="margin-top:10px">
        <b>Review ${esc(s.design_hash)} · ${esc(s.box)} · ${esc(s.model)} · ${esc(s.grid)}</b>
        <p class="hint">pose offset (dx, dy, dz) = ${esc((s.pose_offset_mm || []).map(v => num(v, 1)).join(", "))} mm ·
          clearance: ${esc(s.clearance_status || "unproven")} · support: ${esc(s.support || "unproven")} ·
          physical identity ${esc(String(s.physical_identity || "unresolved").slice(0, 12))}… (${esc(s.identity_source || "")})</p>
        <p class="hint">Solve cost estimate: ${cost}. Estimated time never becomes a progress percentage.</p>
        ${(s.warnings || []).map(w => `<p class="hint">${esc(w)}</p>`).join("")}
        ${reuseHtml}
        ${s.exact_hit ? `<p class="hint"><b>This exact speaker is already solved.</b> Opening it needs no new solve.</p>` : ""}
        ${s.needs_build ? `<div class="hwi-btnrow"><button type="button" class="btn btn-sm" id="hwi-build-prepare">Prepare geometry (CPU)</button>
          <span class="hint">builds and verifies the solver input only — no acoustic solve</span></div>` : ""}
        ${!s.exact_hit ? `<div class="hwi-btnrow"><button type="button" class="btn btn-sm primary" id="hwi-build-solve" ${locked ? "disabled" : ""}>Run one installed BEM solve</button>
          <span class="hint">${locked ? `Locked: ${esc(locked)}. Everything up to here works without it.` : "explicit GPU action for this reviewed case only"}</span></div>` : ""}
        <div data-hwi-build-action></div>
      </div>`;
    status.textContent = "Reviewed — nothing has been dispatched.";
    root.querySelector("#hwi-build-prepare")?.addEventListener("click", () => confirmAndLaunch("hw-installed-build"));
    root.querySelector("#hwi-build-solve")?.addEventListener("click", () => confirmAndLaunch("installed-bem"));
    summaryHost.querySelectorAll?.("[data-build-open]").forEach(btn =>
      btn.addEventListener("click", () => loadSlot(slots.A.ref ? "B" : "A", btn.dataset.buildOpen)));
  }
  async function confirmAndLaunch(kind) {
    const host = root.querySelector("[data-hwi-build-action]");
    const monitor = root.querySelector("#hwi-build-monitor");
    if (!host || !buildState.reviewId) return;
    host.innerHTML = `<p class="hint" role="status">Checking the exact command…</p>`;
    let preview;
    try {
      preview = await apiPost("/api/preview", { kind, args: { review_id: buildState.reviewId } });
    } catch (e) {
      host.innerHTML = errBanner(e.message || String(e));
      return;
    }
    if (preview.error) {
      host.innerHTML = `<div class="hwi-refusal"><span class="hwi-code mono">REFUSED</span>
        <p class="hwi-refusal-msg">${esc(preview.error)}</p>
        <p class="hwi-refusal-fix"><span>Remedy</span>Keep this reviewed draft and retry when the launch authority and GPU lane allow it.</p></div>`;
      return;
    }
    host.innerHTML = `
      <p class="hint">Exact command that will run:</p>
      <p class="mono" style="overflow-wrap:anywhere">${esc(preview.command || "")}</p>
      <div class="hwi-btnrow">
        <button type="button" class="btn btn-sm primary" id="hwi-build-confirm">${kind === "installed-bem" ? "Confirm — run one BEM solve" : "Confirm — prepare geometry"}</button>
        <button type="button" class="btn btn-sm" id="hwi-build-cancel">Not now</button>
      </div>`;
    root.querySelector("#hwi-build-cancel")?.addEventListener("click", () => { host.innerHTML = ""; });
    root.querySelector("#hwi-build-confirm")?.addEventListener("click", async ev => {
      ev.target.disabled = true;
      let launched;
      try {
        launched = await apiPost("/api/jobs", { kind, args: { review_id: buildState.reviewId } });
      } catch (e) {
        host.innerHTML = errBanner(e.message || String(e));
        return;
      }
      if (launched.error || !launched.id) {
        host.innerHTML = `<div class="hwi-refusal"><span class="hwi-code mono">REFUSED</span>
          <p class="hwi-refusal-msg">${esc(launched.error || "launch refused")}</p>
          <p class="hwi-refusal-fix"><span>Remedy</span>The reviewed draft is kept. Resolve the reason, then confirm again — a second approval of the same review is refused server-side.</p></div>`;
        ev.target.disabled = false;
        return;
      }
      buildState.jobId = launched.id;
      host.innerHTML = `<p class="hint" role="status">Job ${esc(launched.id)} started. Leaving this page does not cancel it.</p>`;
      pollJob(launched.id, monitor);
    });
  }
  function pollJob(jobId, monitorHost) {
    if (!monitorHost) return;
    const startedAt = Date.now();
    const tick = async () => {
      if (state.disposed || !root.isConnected) return;
      let job = null, receipt = null;
      try {
        job = await apiGet(`/api/job/${encodeURIComponent(jobId)}`);
      } catch (_) { /* job may not be registered yet */ }
      try {
        const r = await apiGet(`/api/hw/installed-receipt?review_id=${encodeURIComponent(buildState.reviewId || "")}`);
        receipt = r.receipt;
      } catch (_) { /* keep polling the job */ }
      const elapsed = Math.round((Date.now() - startedAt) / 1000);
      const tail = job?.log_tail || job?.tail || job?.log || "";
      monitorHost.innerHTML = `
        <div class="hwi-card" style="margin-top:10px">
          <b>Job ${esc(jobId)}</b> · ${esc(job?.status || "starting")} · ${elapsed} s elapsed
          ${receipt?.status ? `· receipt: ${esc(receipt.status)}` : ""}
          <div class="hwi-btnrow">
            <button type="button" class="btn btn-sm" id="hwi-build-stopwatch">Stop watching</button>
            ${receipt?.result_ref ? `<button type="button" class="btn btn-sm primary" id="hwi-build-openresult">Open result / compare with A</button>` : ""}
          </div>
          ${receipt?.error ? `<p class="hint">${esc(receipt.error)}</p>` : ""}
          ${tail ? `<pre class="hwi-log">${esc(String(tail).slice(-1200))}</pre>` : ""}
          <p class="hint">Job id ${esc(jobId)} · full log in the existing Jobs view. GPU solves are not cancellable from here — Stop watching only stops this monitor.</p>
        </div>`;
      root.querySelector("#hwi-build-stopwatch")?.addEventListener("click", () => {
        clearInterval(timer);
        buildState.timers.delete(timer);
        monitorHost.innerHTML = `<p class="hint">Stopped watching job ${esc(jobId)} — the job continues server-side. Reopen it from Jobs.</p>`;
      });
      root.querySelector("#hwi-build-openresult")?.addEventListener("click", () => {
        if (receipt?.result_ref) loadSlot(slots.A.ref ? "B" : "A", receipt.result_ref);
      });
      const terminal = job && ["done", "failed", "cancelled"].includes(job.status);
      if (terminal || receipt?.status) {
        clearInterval(timer);
        buildState.timers.delete(timer);
        if (!receipt && terminal) {
          monitorHost.insertAdjacentHTML("beforeend",
            `<p class="hint">Job ended (${esc(job.status)}). The receipt decides the outcome — reopen the review to check it.</p>`);
        }
      }
    };
    const timer = setInterval(tick, 2000);
    buildState.timers.add(timer);
    tick();
  }

  // ── shell wiring ──
  const $ = sel => root.querySelector(sel);
  $("#hwi-open-lib")?.addEventListener("click", () => {
    const lib = $("#hwi-library");
    lib.hidden = !lib.hidden;
    state.mode = lib.hidden ? "" : "library";
    if (!lib.hidden) loadLibrary(false);
    syncUrl();
  });
  $("#hwi-open-build")?.addEventListener("click", () => {
    const host = $("#hwi-build");
    host.hidden = !host.hidden;
    state.mode = host.hidden ? "" : "build";
    syncUrl();
    if (!host.hidden) { renderBuild(); host.scrollIntoView?.({ block: "nearest" }); }
  });
  $("#hwi-lib-go")?.addEventListener("click", () => loadLibrary(false));
  $("#hwi-lib-rescan")?.addEventListener("click", () => loadLibrary(false));
  $("#hwi-lib-q")?.addEventListener("change", () => loadLibrary(false));
  $("#hwi-save")?.addEventListener("click", saveComparison);
  $("#hwi-export-json")?.addEventListener("click", exportSettings);
  $("#hwi-export-png")?.addEventListener("click", exportPlot);
  root.addEventListener("click", e => {
    const openBtn = e.target.closest?.("[data-hwi-open]");
    if (openBtn) {
      state.activeSlot = openBtn.dataset.hwiOpen;
      loadSlot(openBtn.dataset.hwiOpen, openBtn.dataset.ref);
      return;
    }
    const actBtn = e.target.closest?.("[data-hwi-act]");
    if (actBtn) {
      if (actBtn.dataset.hwiAct === "activate") {
        state.activeSlot = actBtn.dataset.slot; syncUrl(); renderAll();
      } else if (actBtn.dataset.hwiAct === "libraryA") {
        $("#hwi-library").hidden = false; state.mode = "library"; loadLibrary(false); syncUrl();
      } else if (actBtn.dataset.hwiAct === "change-geometry") {
        const buildHost = $("#hwi-build");
        buildHost.hidden = false; state.mode = "build"; syncUrl();
        renderBuild();
        const sel = $("#hwi-build-src");
        if (sel) sel.value = actBtn.dataset.slot === "B" ? "cloneB" : "cloneA";
        showBuildHorn();
        buildHost.scrollIntoView?.({ block: "nearest" });
      }
      return;
    }
    const pairBtn = e.target.closest?.("[data-hwi-pair]");
    if (pairBtn) {
      const act = pairBtn.dataset.hwiPair;
      if (act === "swap" && slots.B.ref) {
        const tmp = { ref: slots.A.ref, point: clonePoint(slots.A.point) };
        const bPoint = clonePoint(slots.B.point);
        loadSlot("A", slots.B.ref, bPoint).then(() => tmp.ref && loadSlot("B", tmp.ref, tmp.point));
      } else if (act === "duplicate" && slots.A.ref) {
        loadSlot("B", slots.A.ref, clonePoint(slots.A.point));
      } else if (act === "resetB" && slots.B.ref) {
        applyEdit("B", p => { Object.assign(p, defaultPoint()); });
      } else if (act === "copyAB" && slots.A.ref && slots.B.ref) {
        const src = clonePoint(slots.A.point);
        applyEdit("B", p => { Object.assign(p, src); });
      } else if (act === "link") {
        state.linkFilters = !state.linkFilters;
        if (state.linkFilters) applyEdit(state.activeSlot, p => { Object.assign(p, clonePoint(slots[state.activeSlot].point)); });
        renderPairBar();
      } else if (act === "undo") {
        const slot = slots[state.activeSlot];
        const prev = slot.history.pop();
        if (prev) { slot.point = prev; renderRail(); schedulePreview(state.activeSlot); }
      }
      return;
    }
    const tabBtn = e.target.closest?.("[data-hwi-tab]");
    if (tabBtn) {
      state.chartTab = tabBtn.dataset.hwiTab;
      root.querySelectorAll("[data-hwi-tab]").forEach(b => b.setAttribute("aria-pressed", String(b === tabBtn)));
      renderCharts();
      return;
    }
    const savedBtn = e.target.closest?.("[data-hwi-saved]");
    if (savedBtn) openSaved(savedBtn.dataset.hwiSaved);
  });
  $("#hwi-cursor-range")?.addEventListener("input", e => {
    state.cursorFreq = Number(e.target.value);
    renderCharts();
  });
  const chartSvg = $("#hwi-chart-main");
  chartSvg?.addEventListener("pointermove", e => {
    const ref = slots.B.lastResult?.series || slots.A.lastResult?.series;
    if (!ref) return;
    const rect = chartSvg.getBoundingClientRect?.();
    if (!rect?.width) return;
    const frac = Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width));
    const lo = Math.log10(ref.freqs_hz[0]), hi = Math.log10(ref.freqs_hz[ref.freqs_hz.length - 1]);
    state.cursorFreq = Math.pow(10, lo + frac * (hi - lo));
    const range = $("#hwi-cursor-range");
    if (range) range.value = Math.round(state.cursorFreq);
    renderCharts();
  });
  chartSvg?.addEventListener("keydown", e => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault();
    const ref = slots.B.lastResult?.series || slots.A.lastResult?.series;
    if (!ref) return;
    const cur = state.cursorFreq ?? 900;
    const idx = ref.freqs_hz.reduce((best, f, i) => Math.abs(f - cur) < Math.abs(ref.freqs_hz[best] - cur) ? i : best, 0);
    const next = ref.freqs_hz[Math.min(ref.freqs_hz.length - 1, Math.max(0, idx + (e.key === "ArrowRight" ? 1 : -1)))];
    state.cursorFreq = next;
    const range = $("#hwi-cursor-range");
    if (range) range.value = Math.round(next);
    renderCharts();
  });
  $("#hwi-premanifest")?.addEventListener("click", async () => {
    const out = root.querySelector("[data-hwi-legacyout]");
    try {
      const res = await apiGet("/api/hw/installed-case?dir=system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in");
      out.innerHTML = res.ok ? `<p>Unexpected ok</p>` : refusalHtml(res.refusal);
    } catch (e) { out.innerHTML = errBanner(e.message || String(e)); }
  });
  $("#hwi-legacy-open")?.addEventListener("click", () => {
    const out = root.querySelector("[data-hwi-legacyout]");
    out.innerHTML = `<form id="hwi-legacy-case"><label>Case dir <input name="dir" type="text" size="48"></label>
      <button type="submit" class="btn btn-sm">Open (legacy path)</button></form><div data-hwi-legacyout2></div>`;
    out.querySelector("form")?.addEventListener("submit", async ev => {
      ev.preventDefault();
      const dir = new FormData(ev.target).get("dir");
      try {
        const res = await apiGet(`/api/hw/installed-case?dir=${encodeURIComponent(dir)}`);
        out.querySelector("[data-hwi-legacyout2]").innerHTML = res.ok
          ? `<pre>${esc(JSON.stringify(res.case, null, 1))}</pre>` : refusalHtml(res.refusal);
      } catch (e) { out.querySelector("[data-hwi-legacyout2]").innerHTML = errBanner(e.message || String(e)); }
    });
  });
  root.querySelector("#hwi-legacy-compare")?.addEventListener("submit", async ev => {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    const host = root.querySelector("[data-hwi-legacycompare]");
    try {
      const res = await apiGet(`/api/hw/installed-compare?a=${encodeURIComponent(fd.get("a"))}&b=${encodeURIComponent(fd.get("b"))}`);
      host.innerHTML = res.ok ? `<pre>${esc(JSON.stringify(res, null, 1))}</pre>` : refusalHtml(res.refusal);
    } catch (e) { host.innerHTML = errBanner(e.message || String(e)); }
  });
  root.addEventListener("keydown", e => {
    if (e.key !== "Escape" || state.disposed) return;
    const open = root.querySelector?.("details.hwi-tech[open]");
    if (open) { open.open = false; }
  });

  renderAll();
  wireRail();
  loadSavedList();
  if (state.libraryOpen) loadLibrary(false);
  if (state.mode === "build") { const b = $("#hwi-build"); if (b) { b.hidden = false; renderBuild(); } }

  // Additive "Component preview (CPU)" panel. Mounting is inert: it paints the mode strip and
  // the truth line only. Inventory/preview/fit/save requests exist only after an explicit user
  // action, and it never sees a job, build or solve handle. Slot A's verified result is untouched.
  const dirHost = $("#hwi-directivity");
  if (dirHost) directivity = mountDirectivity(dirHost, { getSlot: n => slots[n], post: apiPost });
  previewCtl = mountComponentPreview($("#hwi-preview-host"), {
    getSlotName: () => state.activeSlot,
    getRef: () => slots[state.activeSlot].ref,
    getPoint: () => clonePoint(slots[state.activeSlot].point),
    getCaseExpected: () => {
      const detail = slots[state.activeSlot].detail;
      return detail?.ok
        ? { physical_identity: detail.case?.physical_identity, fields_sha256: detail.case?.fields_sha256 }
        : null;
    },
    getInstalledResult: () => (slots.A.lastResult
      ? { ref: slots.A.ref, result: slots.A.lastResult, case: slots.A.detail?.case || null }
      : null),
    getDraft: () => {
      const panel = $("#hwi-build");
      if (!panel || panel.hidden) return null;
      try { return buildDraftFromForm(); } catch (_) { return null; }
    },
    applyPoint: point => {
      if (!point || typeof point !== "object") return;
      const keep = ["xo_hz", "slope", "delay_channel", "delay_ms", "horn_gain_db",
                    "woofer_polarity", "woofer_peq", "normalization"];
      const clean = {};
      for (const k of keep) if (point[k] !== undefined) clean[k] = point[k];
      applyEdit(state.activeSlot, p => { Object.assign(p, clean); });
    },
    reviewDraft: draft => reviewPreviewDraft(draft),
    log: noteLog,
  });

  // Deep links: a/b refs open slots; legacy params prefill Technical details.
  const initial = [];
  if (legacy.a) initial.push(loadSlot("A", legacy.a));
  if (legacy.b) initial.push(loadSlot("B", legacy.b));
  if (legacy.open && !legacy.a && !legacy.b) {
    try {
      const detail = await apiGet(`/api/hw/installed-detail?case=${encodeURIComponent(legacy.open)}`);
      if (detail.ok && detail.ref) initial.push(loadSlot(state.activeSlot, detail.ref));
    } catch (_) { /* legacy open stays visible in Technical details */ }
  }
  if (!legacy.a && !legacy.b && !legacy.open) {
    try {
      const last = sessionStorage?.getItem("hwi-active-ref");
      if (last && params.get("mode") !== "library") initial.push(loadSlot("A", last));
    } catch (_) { /* storage unavailable */ }
  }
  await Promise.allSettled(initial);
  renderAll();

  return () => {
    state.disposed = true;
    previewCtl?.dispose?.();
    directivity?.dispose?.();
    clearTimeout(previewTimer);
    for (const t of buildState.timers) clearInterval(t);
    buildState.timers.clear();
    for (const name of ["A", "B"]) {
      slots[name].controller?.abort?.();
      root.querySelector?.(`[data-hwi-3d="${name}"]`)?._dispose3d?.();
    }
  };
}
