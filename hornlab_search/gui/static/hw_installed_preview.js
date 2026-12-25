// hw_installed_preview.js — hornlab-search GUI   AGPL-3.0-or-later
//
// "Component preview (CPU)" — one additive panel for the existing Installed workspace
// (#/hw/installed, hw_installed.js). It adds a compact evaluation-mode strip for the active
// slot and, when the operator explicitly selects "Instant preview (isolated fields)", a
// compact view of approximate isolated component fields, approximate fit, approximate
// saved previews, and a deliberate bridge to the existing verified workflows.
//
// Not a second GUI, route, tab, workspace or A/B state machine: it mounts into one host
// element that hw_installed.js provides, renders only inside that element, and reads slot,
// builder and verified-result state through callbacks. Slot A's verified result is never
// written by this module.
//
// Endpoints (frozen; implemented by gui/data_installed_preview.py — not by this module):
//   GET  /api/hw/component-inventory?ref=<caseRef>  or ?design_hash=<h>&box=<b>
//   POST /api/hw/assembly-preview   {ref | draft, point, detail, revision?, expected?}
//   POST /api/hw/assembly-fit       {ref | draft, point, budget?}
//   GET  /api/hw/installed-previews ;  GET /api/hw/installed-preview?id=
//   POST /api/hw/installed-previews/save  {id?, revision?, title?, draft, point, expected?}
//
// Guarantees this module keeps (each one is a regression the Node harness pins):
//   * six endpoints only — no job, solve, build, build-plan, fit-to-server or GPU request is
//     reachable from here, and the only job-adjacent action is a callback into the EXISTING
//     builder review (which itself cannot dispatch);
//   * nothing is fetched on mount or route restore: the inventory GET follows an explicit mode
//     selection, and a preview POST follows only an explicit edit/selection/fit/save;
//   * an edited draft always wins over a saved case ref (P0-D): geometry being edited is never
//     silently previewed as the verified occurrence;
//   * the JSON is rendered, never recomputed — no transfer, crossover, placement or tolerance
//     math lives here; the backend resolves the placement pose and we display it;
//   * null samples stay gaps: series are split into segments so a chart never connects across
//     an unknown/absent sample, and missing phase/envelope/metrics are stated as unavailable;
//   * an approximate preview can never paint an installed pass badge, and a saved preview is
//     always labelled approximate/not verified;
//   * every async completion is checked against a session id, a request revision and a request
//     digest before it may repaint; a refused-stale response keeps the previous result only
//     under an explicit "stale — not current" label;
//   * timers, the abort controller and the single click listener are released by dispose(),
//     and every callback re-checks host.isConnected.

import { howSureHtml } from "./how_sure.js";
import { chart, css } from "./charts.js";

export const MODE_INSTALLED = "installed";
export const MODE_PREVIEW = "preview";

/** The one line of truth shown with the mode strip, always. */
export const PREVIEW_TRUTH = "Approximate isolated component fields — not an installed solve; promotion requires installed BEM.";

/** The preview panel's own headline label. */
export const PREVIEW_LABEL = "approximate isolated-component preview — not an installed solve";

/** Shown wherever a preview state could be mistaken for a verdict. */
export const VERIFIED_REPLAY_NOTE = "Verified installed replay of the stored fields remains available in this workspace — a preview never replaces it.";

const INVENTORY_PATH = "/api/hw/component-inventory";
const PREVIEW_PATH = "/api/hw/assembly-preview";
const FIT_PATH = "/api/hw/assembly-fit";
const LIST_PATH = "/api/hw/installed-previews";
const ONE_PATH = "/api/hw/installed-preview";
const SAVE_PATH = "/api/hw/installed-previews/save";
const DEBOUNCE_MS = 260;
const MISSING = "—";

// ── formatting (no acoustics: every value below is the API's own number) ─────────
const esc = s => String(s == null ? "" : s)
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
  .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
const num = (v, d = 0) => (v == null || !isFinite(Number(v))) ? MISSING : Number(v).toFixed(d);
const fmtHz = v => (v == null || !isFinite(Number(v))) ? MISSING
  : Number(v) >= 1000 ? (Number(v) / 1000).toFixed(1) + " kHz" : Math.round(Number(v)) + " Hz";
const pill = (text, kind = "", title = "") =>
  `<span class="pill${kind ? " " + kind : ""}"${title ? ` title="${esc(title)}"` : ""}>${esc(text)}</span>`;
const shortHash = h => (h == null || h === "") ? MISSING : String(h).slice(0, 12) + "…";
const yesNo = v => v === true ? "yes" : v === false ? "no" : MISSING;
const list3 = a => (Array.isArray(a) && a.length === 3)
  ? a.map(v => num(v, 1)).join(", ") + " mm" : MISSING;

// ── series: gaps are gaps ─────────────────────────────────────────────────────
/**
 * Split a sampled x/y pair into contiguous finite runs. A null/undefined/non-finite y (or x)
 * is a GAP: the run is closed, so a renderer that draws one path per series can never
 * connect across an unknown sample (`Number(null)` is 0, so the null check comes first).
 */
export function seriesSegments(xs, ys) {
  const segs = [];
  if (!Array.isArray(xs) || !Array.isArray(ys)) return segs;
  let cur = [];
  const n = Math.min(xs.length, ys.length);
  for (let i = 0; i < n; i++) {
    const y = ys[i];
    const x = Number(xs[i]);
    if (y == null || !isFinite(x) || !isFinite(Number(y))) {
      if (cur.length) { segs.push(cur); cur = []; }
      continue;
    }
    cur.push([x, Number(y)]);
  }
  if (cur.length) segs.push(cur);
  return segs;
}

/** Flat finite samples (all segments concatenated) — kept for callers that only need points. */
export function seriesPoints(xs, ys) {
  return seriesSegments(xs, ys).flat();
}

/**
 * Chart series entries for one branch: one entry per contiguous run (so the drawn path stops
 * at a gap), and dotted single samples for isolated native points that no run can carry.
 */
function branchSegments(xs, ys, style) {
  const out = [];
  for (const seg of seriesSegments(xs, ys)) {
    if (seg.length >= 2) out.push({ ...style, pts: seg });
    else out.push({ ...style, pts: seg, dots: true, r: 2.2 });
  }
  return out;
}

// ── shared small blocks ───────────────────────────────────────────────────────
function scalarEntries(obj, limit = 6) {
  if (!obj || typeof obj !== "object") return [];
  const rows = [];
  for (const [k, v] of Object.entries(obj)) {
    if (v == null) continue;
    if (typeof v === "object") continue;               // nested structures are not flattened
    rows.push([k.replace(/_/g, " "), typeof v === "boolean" ? (v ? "yes" : "no") : String(v)]);
    if (rows.length >= limit) break;
  }
  return rows;
}
function scalarLine(obj) {
  const rows = scalarEntries(obj);
  return rows.length ? rows.map(([k, v]) => `${esc(k)} ${esc(v)}`).join(" · ") : "listed";
}
function kv(rows) {
  const usable = rows.filter(Boolean);
  if (!usable.length) return "";
  return `<dl class="hwp-kv">${usable.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v}</dd>`).join("")}</dl>`;
}
const note = text => `<p class="hwp-note">${esc(text)}</p>`;

// ── source identity ────────────────────────────────────────────────────────────
/** Which source key a builder draft carries (mirrors the server's three accepted kinds). */
export function draftSourceKind(draft) {
  if (!draft || typeof draft !== "object") return "";
  if (draft.clone_ref) return "clone";
  if (draft.run && draft.design) return "run_design";
  if (draft.design_hash) return "design_hash";
  return "";
}

/** Stable identity string for a draft: every field that changes what the server will resolve. */
export function draftKey(draft) {
  if (!draft || typeof draft !== "object") return "";
  const p = draft.placement && typeof draft.placement === "object" ? draft.placement : {};
  return JSON.stringify([
    draft.clone_ref || "", draft.run || "", draft.design || "", draft.design_hash || "",
    draft.box || "", draft.model || "", draft.grid || "",
    p.kind || "", p.spacing_mm ?? "", p.projection_mm ?? "",
    (Array.isArray(p.pose_offset_mm) ? p.pose_offset_mm.join(",") : ""),
  ]);
}

export function sourceKeyFor(src) {
  if (!src) return "";
  if (src.ref) return `ref:${src.ref}`;
  if (src.draft) return `draft:${draftKey(src.draft)}`;
  return "";
}
export function sourceLabelFor(src) {
  if (!src) return "no preview source";
  if (src.ref) return `case ${src.ref}`;
  const d = src.draft || {};
  const kind = draftSourceKind(d);
  const who = kind === "clone" ? `clone ${d.clone_ref}`
    : kind === "run_design" ? `${d.run} / ${d.design}`
      : kind === "design_hash" ? `design ${shortHash(d.design_hash)}` : "draft without a source";
  const pl = d.placement && d.placement.kind === "spacing"
    ? ` · ${num(d.placement.spacing_mm, 0)} / +${num(d.placement.projection_mm, 0)} mm`
    : d.placement && d.placement.kind === "offset" ? " · exact offset pose" : " · flush pose";
  return `draft ${who} · ${d.box || "?"} · ${d.model || "full"} · ${pl}`;
}
export function inventoryUrlFor(src) {
  if (!src) return "";
  if (src.ref) return `${INVENTORY_PATH}?ref=${encodeURIComponent(src.ref)}`;
  const d = src.draft || {};
  // Inventory only understands a design+box pair; a clone/run draft has neither until the
  // server resolves it, so the POST path is the one that carries a draft.
  if (d.design_hash) return `${INVENTORY_PATH}?design_hash=${encodeURIComponent(d.design_hash)}&box=${encodeURIComponent(d.box || "")}`;
  return "";
}

/** The expected-identity block for the next preview request (only for the same source). */
export function expectedFor(preview) {
  const id = preview && preview.identity;
  if (!id || typeof id !== "object") return null;
  const out = {};
  for (const key of ["draft_digest", "horn_file_sha256", "cabinet_file_sha256", "scene_digest"]) {
    if (id[key]) out[key] = id[key];
  }
  return Object.keys(out).length ? out : null;
}

// ── rendering: inventory ───────────────────────────────────────────────────────
/**
 * The typed refusal inside an inventory payload, wherever the backend put it.
 * A real `ok:false` inventory may carry NO top-level `refusal` — only `cabinet.refusal` — so a
 * generic code must never be printed when a typed one exists at any documented depth.
 */
export function inventoryRefusal(inv) {
  if (!inv || typeof inv !== "object") return null;
  for (const c of [inv.refusal, inv.cabinet?.refusal, inv.horn?.refusal]) {
    if (c && typeof c === "object" && (c.code || c.message || c.remedy)) return c;
  }
  return null;
}

function hornLine(horn) {
  if (horn == null) return `<span class="hwp-note">not returned by this inventory</span>`;
  if (typeof horn !== "object") return horn ? "available" : "absent";
  const avail = (horn.available === false || horn.present === false) ? "absent" : "available";
  // Only the display-relevant facts: structural keys (role, binding, refusal) live elsewhere.
  const shown = {};
  for (const k of ["band_hz", "fidelity", "component_id", "design_hash", "verification"]) {
    if (horn[k] != null) shown[k] = horn[k];
  }
  const rest = scalarLine(shown);
  return rest && rest !== "listed" ? `${avail} · ${rest}` : avail;
}

/** Presentational facts of an inventory payload. */
export function inventoryFactsHtml(inv) {
  if (!inv || typeof inv !== "object")
    return `<p class="hwp-unavail">The component inventory returned no readable payload.</p>`;
  const cab = inv.cabinet && typeof inv.cabinet === "object" ? inv.cabinet : {};
  const usable = cab.usable_for_coherent_sum === true;
  const comps = Array.isArray(inv.components) ? inv.components : [];
  const compText = comps.length
    ? `${comps.length} listed — ` + comps.slice(0, 6).map(c => {
        if (c == null) return "unnamed";
        if (typeof c !== "object") return esc(String(c));
        const name = c.label || c.kind || c.role || c.component_id || c.id || "unnamed";
        const avail = c.available === false || c.present === false ? " (absent)" : "";
        return esc(String(name)) + avail;
      }).join(" · ") + (comps.length > 6 ? ` · +${comps.length - 6} more` : "")
    : "none listed";
  const notes = (Array.isArray(inv.notes) ? inv.notes : [])
    .filter(n => n != null).slice(0, 6)
    .map(n => typeof n === "string" ? n : (n.message || n.text || ""));
  return `${kv([
    ["Horn component", hornLine(inv.horn)],
    ["Independent cabinet field", `${cab.box ? `<span class="mono">${esc(String(cab.box))}</span> · ` : ""}${usable
      ? `present${cab.matched ? " · matched" : ""} — a coherent complex sum is offered`
      : "absent — no independent complex woofer/cabinet field, so no coherent sum or phase"}`],
    ["Components", compText],
  ])}
  ${notes.length ? `<ul class="hwp-notes">${notes.filter(Boolean).map(n => `<li>${esc(String(n))}</li>`).join("")}</ul>` : ""}`;
}

/**
 * Public inventory block. An `ok:false` payload prints its typed refusal (never a generic code
 * when one exists) followed by the same facts.
 */
export function inventoryHtml(inv) {
  if (!inv || typeof inv !== "object")
    return `<p class="hwp-unavail">The component inventory returned no readable payload.</p>`;
  if (inv.ok !== false) return inventoryFactsHtml(inv);
  const r = inventoryRefusal(inv);
  const code = String(r?.code || "INVENTORY_REFUSED");
  const message = String(r?.message || "The inventory refused without a typed reason.");
  const remedy = String(r?.remedy || "").trim();
  return `<div class="hwp-unavail"><b>Component inventory refused</b>
      <p class="hwp-note mono">${esc(code)}</p>
      <p class="hwp-note">${esc(message)}</p>
      ${remedy ? `<p class="hwp-note"><b>Remedy</b> ${esc(remedy)}</p>` : ""}</div>
    ${inventoryFactsHtml(inv)}`;
}

/** The explicitly-labelled magnitude-only fallback. Never a plot, never a coherent sum. */
export function pistonFallbackHtml(piston) {
  if (!piston || typeof piston !== "object") return "";
  if (piston.available === false)
    return `<div class="hwp-unavail"><b>Ideal piston fallback</b>
      <p class="hwp-note">Not offered for this source. Nothing is substituted for a missing cabinet field.</p></div>`;
  const label = String(piston.label || piston.id || "ideal piston");
  return `<div class="hwp-unavail"><b>Ideal piston fallback — magnitude only</b>
    <p class="hwp-note">${esc(label)}${piston.fidelity ? ` · fidelity <span class="mono">${esc(String(piston.fidelity))}</span>` : ""}</p>
    ${piston.note ? `<p class="hwp-note">${esc(String(piston.note))}</p>` : ""}
    <p class="hwp-note">Amplitude-only reference at low fidelity. No coherent sum and no phase are shown, because none exist for it.</p></div>`;
}

// ── rendering: refusal ────────────────────────────────────────────────────────
export function refusalHtml(refusal, { inventory = null, piston = null, replayAvailable = true, draft = null } = {}) {
  const r = refusal && typeof refusal === "object" ? refusal : {};
  const code = String(r.code || "PREVIEW_REFUSED");
  const message = String(r.message || "").trim() || "The preview service refused without a message.";
  const remedy = String(r.remedy || "").trim();
  return `<div class="hwp-panel">
    <div class="hwp-head">
      ${pill("approximate preview unavailable", "warn")}
      <span class="mono hwp-code">${esc(code)}</span>
    </div>
    <div class="hwi-refusal">
      <p class="hwi-refusal-msg">${esc(message)}</p>
      ${remedy ? `<p class="hwi-refusal-fix"><span>Remedy</span>${esc(remedy)}</p>` : ""}
    </div>
    ${draft ? placementHtml({ draft }) : ""}
    ${replayAvailable ? `<p class="hwp-note">${esc(VERIFIED_REPLAY_NOTE)}</p>` : ""}
    ${inventory
      ? inventoryFactsHtml(inventory)
      : `<p class="hwp-note">No component inventory accompanied this refusal.</p>`}
    ${pistonFallbackHtml(piston)}
  </div>`;
}

// ── rendering: metrics / tolerance ────────────────────────────────────────────
const METRIC_LABELS = {
  acoustic_crossing_hz: "Acoustic crossing",
  seated_loss_db: "Seated loss",
  ripple_db: "On-axis ripple",
  vertical_drop_db: "Vertical drop",
  worst_margin_db: "Worst margin",
  cancellation_db: "Cancellation",
  level_reference: "Level reference",
};
function formatMetric(key, v) {
  if (typeof v === "boolean") return yesNo(v);
  if (typeof v === "string") return esc(v);
  if (typeof v !== "number" || !isFinite(v)) return `${MISSING} <span class="hwp-note">unavailable</span>`;
  if (/_hz$/.test(key)) return fmtHz(v);
  if (/_db$/.test(key)) return `${num(v, 2)} dB`;
  if (/_deg$/.test(key)) return `${num(v, 1)}°`;
  if (/_ms$/.test(key)) return `${num(v, 4)} ms`;
  if (/_mm$/.test(key)) return `${num(v, 1)} mm`;
  return num(v, 2);
}

export function summaryHtml(res) {
  const rows = [];
  const metrics = res?.metrics && typeof res.metrics === "object" ? res.metrics : {};
  for (const [k, v] of Object.entries(metrics)) {
    if (v == null || typeof v === "object") continue;
    rows.push([METRIC_LABELS[k] || k.replace(/_/g, " "), formatMetric(k, v)]);
  }
  const crossing = res?.series?.acoustic_crossing_hz;
  if (crossing != null && rows.every(([label]) => label !== METRIC_LABELS.acoustic_crossing_hz))
    rows.push([METRIC_LABELS.acoustic_crossing_hz, formatMetric("acoustic_crossing_hz", crossing)]);
  const levelRef = res?.series?.level_reference;
  if (levelRef != null && typeof levelRef !== "object")
    rows.push([METRIC_LABELS.level_reference, formatMetric("level_reference", levelRef)]);
  const metricsHtml = rows.length
    ? kv(rows)
    : `<p class="hwp-note">No scalar metrics were returned with this preview${res?.metrics_unavailable_reason
        ? ` — ${esc(String(res.metrics_unavailable_reason))}` : ""}.</p>`;
  return metricsHtml + toleranceHtml(res?.tolerance);
}

/** Preview tolerance block. Status words are always prefixed "approximate" — never a pass badge. */
export function toleranceHtml(tol) {
  if (!tol || typeof tol !== "object")
    return `<p class="hwp-note">No preview tolerance block was returned — treat every reading as an unscreened approximation.</p>`;
  const status = String(tol.status || "not_evaluated");
  const phrase = status === "pass" ? "within the preview limits"
    : status === "known_failed" ? "outside the preview limits"
      : "not evaluated (nominal preview only)";
  const extra = scalarEntries(tol, 6).filter(([k]) => k !== "status");
  return `<div class="hwp-unavail">
    <b>Approximate tolerance: ${esc(phrase)}</b> <span class="mono hwp-note">(${esc(status)})</span>
    ${extra.length ? `<p class="hwp-note">${extra.map(([k, v]) => `${esc(k)} ${esc(v)}`).join(" · ")}</p>` : ""}
    <p class="hwp-note">A preview status is a research reading against the same limit definitions; it is never an installed pass.</p></div>`;
}

export function warningsHtml(warnings) {
  const list = (Array.isArray(warnings) ? warnings : []).filter(w => w != null);
  if (!list.length) return "";
  return `<ul class="hwp-notes">${list.slice(0, 8).map(w =>
    `<li>${esc(typeof w === "string" ? w : (w.message || w.text || JSON.stringify(w)))}</li>`).join("")}</ul>`;
}

// ── rendering: support, placement, identity ───────────────────────────────────
function rangeText(r, unit = " Hz") {
  return (Array.isArray(r) && r.length === 2) ? `${fmtHz(r[0])} – ${fmtHz(r[1])}` : MISSING;
}
function perRole(map, fmt = v => String(v)) {
  if (!map || typeof map !== "object") return MISSING;
  const parts = Object.entries(map).filter(([, v]) => v != null)
    .map(([k, v]) => `${esc(k)} ${esc(fmt(v))}`);
  return parts.length ? parts.join(" · ") : MISSING;
}

/** Frequency support: this is a numerical fidelity gate, so it is shown, not implied. */
export function supportHtml(res) {
  const f = res?.frequency && typeof res.frequency === "object" ? res.frequency : null;
  const o = res?.observation && typeof res.observation === "object" ? res.observation : null;
  const s = res?.angular_sampling && typeof res.angular_sampling === "object" ? res.angular_sampling : null;
  const rows = [];
  if (f) {
    rows.push(["Frequency mode", `${esc(String(f.mode || MISSING))}${f.interpolation_id
      ? ` · <span class="mono">${esc(String(f.interpolation_id))}</span>` : ""}`]);
    rows.push(["Samples", `${num(f.n_frequencies, 0)} evaluated${
      f.all_native === true ? " · all native" : f.all_native === false ? " · some interpolated (NOT continuous-certified)" : ""}`]);
    if (f.native_intersection_count != null)
      rows.push(["Native common samples", num(f.native_intersection_count, 0)]);
    if (f.evaluated_band_hz) rows.push(["Evaluated band", rangeText(f.evaluated_band_hz)]);
    if (f.per_role_non_native && Object.keys(f.per_role_non_native).length)
      rows.push(["Non-native per role", perRole(f.per_role_non_native, v => `${v} sample(s)`)]);
  }
  if (o) {
    rows.push(["Observation", `${esc(String(o.source || MISSING))} · ${num(o.n_directions, 0)} directions${
      o.h_n != null && o.v_n != null ? ` · H${o.h_n}/V${o.v_n}` : ""}${o.balloon_n != null ? ` · balloon ${o.balloon_n}` : ""}`]);
    rows.push(["Full balloon", o.balloon_available === true ? "present in this grid"
      : "not present — no DI/sound-power/balloon claim is made"]);
    if (o.replay_grid_reason) rows.push(["Metric grid", esc(String(o.replay_grid_reason))]);
  }
  if (s) {
    rows.push(["Native angular resolution", perRole(s.native_resolution_deg, v => `${num(v, 2)}°`)]);
    rows.push(["Angular support", perRole(s.support_ok, yesNo)]);
    if (s.max_error_deg) rows.push(["Worst direction error", perRole(s.max_error_deg, v => `${num(v, 2)}°`)]);
  }
  return rows.length ? kv(rows) : note("The preview returned no frequency/observation support block.");
}

/** Placement actually resolved by the server (this module never derives an offset). */
export function placementHtml(res) {
  const sel = res?.selection && typeof res.selection === "object" ? res.selection : null;
  const draft = res?.draft && typeof res.draft === "object" ? res.draft : null;
  if (!sel && !draft) return "";
  const rows = [];
  if (draft) {
    const pl = draft.placement || {};
    rows.push(["Draft", `${esc(String(draft.box || MISSING))} · ${esc(String(draft.model || MISSING))} · grid ${esc(String(draft.grid || MISSING))}`]);
    rows.push(["Requested placement", pl.kind === "spacing"
      ? `spacing-first ${num(pl.spacing_mm, 1)} mm axis spacing / ${num(pl.projection_mm, 1)} mm ahead of baffle`
      : pl.kind === "offset" ? `exact offset ${list3(pl.pose_offset_mm)}`
        : "flush/nominal pose"]);
  }
  if (sel) {
    rows.push(["Resolved pose offset", list3(sel.pose_offset_mm)]);
    rows.push(["Pose source", esc(String(sel.pose_source || MISSING))]);
    rows.push(["Clearance", `status ${esc(String(sel.clearance_status || "unproven"))}`]);
    rows.push(["Support", esc(String(sel.support || "unproven"))]);
    rows.push(["Placement policy", esc(String(sel.placement_policy_id || MISSING))]);
  }
  if (draft && draft.frame_origin_m) rows.push(["Frame origin", list3(draft.frame_origin_m.map(v => v * 1e3))]);
  if (!sel && draft && Array.isArray(draft.pose_offset_mm))
    rows.push(["Resolved pose offset", `${list3(draft.pose_offset_mm)} <span class="hwp-note">(server)</span>`]);
  if (draft && draft.distance_m != null) rows.push(["Observation distance", `${num(draft.distance_m, 2)} m`]);
  if (res?.pose && typeof res.pose === "object" && res.pose.translation_mm)
    rows.push(["Horn translation", list3(res.pose.translation_mm)]);
  return kv(rows);
}

/** Component/scene identity: what was summed, and which immutable artifacts carried it. */
export function identityHtml(res) {
  const id = res?.identity && typeof res.identity === "object" ? res.identity : null;
  if (!id) return "";
  const rows = [
    ["Horn component", `${esc(shortHash(id.horn_component_id))}${id.horn_file_sha256 ? ` · sha ${esc(shortHash(id.horn_file_sha256))}` : ""}`],
    ["Cabinet component", `${esc(shortHash(id.cabinet_component_id))}${id.cabinet_file_sha256 ? ` · sha ${esc(shortHash(id.cabinet_file_sha256))}` : ""}`],
    ["Cabinet geometry", esc(shortHash(id.cabinet_geometry_digest))],
    ["Draft digest", esc(shortHash(id.draft_digest))],
    ["Scene digest", esc(shortHash(id.scene_digest))],
    ["Policy", esc(String(id.policy_id || MISSING))],
  ];
  if (res?.revision != null) rows.push(["Request revision", esc(String(res.revision))]);
  if (res?.installed_pass_badge === false) rows.push(["Installed pass badge", "none — this is not an installed result"]);
  return kv(rows);
}

// ── rendering: comparison with the pinned verified result ─────────────────────
const TOL_ROWS = [["seated_loss_db", "Seated loss"], ["ripple_db", "On-axis ripple"],
                  ["vertical_drop_db", "Vertical drop"]];
function tolEntry(tol, key) {
  const src = tol?.robust_worst?.[key] || tol?.nominal?.[key];
  if (!src || src.value_db == null || !isFinite(Number(src.value_db))) return null;
  return { value: Number(src.value_db), margin: src.margin_db == null ? null : Number(src.margin_db),
           limit: src.limit_db == null ? null : Number(src.limit_db) };
}

/**
 * Is the approximate preview describing the same physical assembly as the pinned verified case?
 * Only field-by-field equality is claimed; nothing is inferred. `comparable` is true only for the
 * same solved occurrence or for identical design hash + box + model + pose offset.
 */
export function compareCompatibility(preview, installed) {
  const a = installed?.result;
  if (!preview || !a) return { comparable: false, reason: "no verified installed result is pinned", rows: [] };
  const id = preview.identity && typeof preview.identity === "object" ? preview.identity : {};
  const c = installed.case && typeof installed.case === "object" ? installed.case : {};
  if (preview.ref && installed.ref && preview.ref === installed.ref) {
    return { comparable: true, same: "occurrence", rows: [],
             note: "same solved occurrence: the approximate isolated-component sum beside its installed field" };
  }
  const rows = [];
  const cmp = (label, x, y) => {
    if (x == null || x === "" || y == null || y === "") {
      rows.push([label, `${esc(String(x ?? MISSING))} vs ${esc(String(y ?? MISSING))} — not comparable`]);
      return null;
    }
    const same = String(x) === String(y);
    rows.push([label, `${esc(String(x))} vs ${esc(String(y))} — ${same ? "same" : "different"}`]);
    return same;
  };
  const pairs = [
    cmp("Design hash", id.design_hash, c.design_hash),
    cmp("Box", id.box, c.box),
    cmp("Model", id.model, c.model),
  ];
  const poseSame = Array.isArray(id.pose_offset_mm) && Array.isArray(c.pose_offset_mm)
    && id.pose_offset_mm.length === 3 && c.pose_offset_mm.length === 3
    && id.pose_offset_mm.every((v, i) => Math.abs(Number(v) - Number(c.pose_offset_mm[i])) < 1e-6);
  rows.push(["Pose offset", `${list3(id.pose_offset_mm)} vs ${list3(c.pose_offset_mm)} — ${poseSame ? "same" : "different"}`]);
  rows.push(["Grid", `${esc(String(preview.draft?.grid || MISSING))} vs plan ${esc(String(c.grid_id || MISSING))} — not comparable here`]);
  const comparable = pairs.every(v => v === true) && poseSame;
  return {
    comparable, same: comparable ? "assembly" : "", rows,
    reason: comparable ? "" : "different horn, box, model or placement — readings are side by side only",
    note: comparable
      ? "same design, box, model and resolved pose: the approximate sum beside the installed field"
      : "",
  };
}

/** Compact verified-vs-approximate block. A numeric delta is shown only when comparable. */
export function compareBlockHtml(preview, installed, label = "A") {
  const a = installed?.result;
  if (!preview || !a) return "";
  const compat = compareCompatibility(preview, installed);
  const rows = [];
  for (const [key, name] of TOL_ROWS) {
    const pv = tolEntry(preview.tolerance, key);
    const av = tolEntry(a.tolerance, key);
    if (!pv && !av) continue;
    let delta = `<span class="hwp-note">not comparable</span>`;
    if (compat.comparable && pv && av) {
      const d = pv.value - av.value;
      delta = `${d >= 0 ? "+" : "−"}${num(Math.abs(d), 2)} dB`;
    }
    rows.push([name,
      `${av ? `${num(av.value, 2)} dB${av.margin != null ? ` (margin ${num(av.margin, 2)})` : ""}` : MISSING} (verified ${label})`,
      `${pv ? `${num(pv.value, 2)} dB${pv.margin != null ? ` (margin ${num(pv.margin, 2)})` : ""}` : MISSING} (approx)`,
      delta]);
  }
  const head = compat.comparable
    ? `<b>Verified ${esc(label)} vs approximate preview</b> ${pill("comparable", "", "identical design, box, model and pose")}`
    : `<b>Verified ${esc(label)} vs approximate preview</b> ${pill("not a matched delta", "warn", compat.reason)}`;
  const body = rows.length
    ? `<table class="hwp-cmp"><thead><tr><th scope="col">Metric</th><th scope="col">Verified ${esc(label)}</th><th scope="col">Approximate</th><th scope="col">Delta</th></tr></thead>
      <tbody>${rows.map(([n, v, p, d]) => `<tr><th scope="row">${esc(n)}</th><td>${v}</td><td>${p}</td><td>${d}</td></tr>`).join("")}</tbody></table>`
    : `<p class="hwp-note">Neither side returned comparable tolerance values yet — run the installed check and the approximate check to compare.</p>`;
  return `<div class="hwp-unavail">
    <p class="hwp-note">${head}</p>
    ${compat.note ? `<p class="hwp-note">${esc(compat.note)}</p>` : ""}
    ${body}
    ${compat.rows.length ? kv(compat.rows) : ""}
    <p class="hwp-note">Approximate values follow the same metric definitions but a different field provider; a delta is never an installed verdict.</p>
  </div>`;
}

// ── rendering: approximate fit ────────────────────────────────────────────────
export function fitHtml(fit, { refusal = null, busy = false, canRevert = false } = {}) {
  if (refusal) {
    const r = refusal && typeof refusal === "object" ? refusal : {};
    return `<div class="hwp-unavail"><b>Approximate fit unavailable</b>
      <p class="hwp-note mono">${esc(String(r.code || "REFUSED_FIT"))}</p>
      <p class="hwp-note">${esc(String(r.message || "the preview fit refused"))}</p>
      ${r.remedy ? `<p class="hwp-note"><b>Remedy</b> ${esc(String(r.remedy))}</p>` : ""}
      <p class="hwp-note">Nothing was applied, solved or ranked.</p></div>`;
  }
  if (busy) return `<p class="hwp-note" role="status">Searching a bounded CPU candidate set…</p>`;
  if (!fit) return "";
  const f = fit.fit && typeof fit.fit === "object" ? fit.fit : null;
  const inc = f?.incumbent || null;
  const cand = f?.candidate || null;
  const pointLine = p => p
    ? `${esc(String(p.slope || MISSING))} · ${num(p.xo_hz, 0)} Hz · ${esc(String(p.delay_channel || ""))} ${num(p.delay_ms, 4)} ms · horn ${num(p.horn_gain_db, 2)} dB`
    : MISSING;
  return `<div class="hwp-unavail">
    <b>Approximate fit candidate</b> ${pill("not applied", "warn")} ${pill("research only")}
    ${f ? `<p class="hwp-note">status ${esc(String(f.status || MISSING))}${f.evaluated != null ? ` · ${esc(String(f.evaluated))} evaluations` : ""}${fit.verified === false ? " · unverified preview" : ""}</p>` : ""}
    ${inc ? `<p class="hwp-note">manual ${num(inc.overall_margin_db, 2)} dB (${esc(String(inc.status || MISSING))}) — ${pointLine(inc.point)}</p>` : ""}
    ${cand ? `<p class="hwp-note">suggested ${num(cand.overall_margin_db, 2)} dB (${esc(String(cand.status || MISSING))}) — ${pointLine(cand.point)}${cand.tolerance?.status ? ` · tolerance ${esc(String(cand.tolerance.status))}` : ""}</p>`
      : `<p class="hwp-note">No candidate within this budget.</p>`}
    ${f?.note ? `<p class="hwp-note">${esc(String(f.note))}</p>` : ""}
    ${warningsHtml(fit.warnings)}
    <div class="hwp-btnrow">
      <button type="button" class="btn btn-sm" data-hwp-fit-apply ${cand?.point ? "" : "disabled"}>Apply candidate to this slot's DSP</button>
      <button type="button" class="btn btn-sm" data-hwp-fit-revert ${canRevert ? "" : "disabled"}>Revert</button>
      <button type="button" class="btn btn-sm" data-hwp-fit-dismiss>Dismiss</button>
    </div>
    <p class="hwp-note">Applying changes this browser's DSP point only — no server state, no installed verification and no ranking. It is not a promotion.</p></div>`;
}

// ── rendering: saved approximate previews ─────────────────────────────────────
export function savedListHtml(saved = {}, { busy = false } = {}) {
  const rows = Array.isArray(saved.rows) ? saved.rows : null;
  const head = `<div class="hwp-head"><b>Saved approximate previews</b> ${pill("approximate · not verified")}
    <span style="flex:1"></span>
    <button type="button" class="btn btn-sm" data-hwp-saved-reload ${busy ? "disabled" : ""}>Reload list</button></div>`;
  const staleNotice = saved.stale
    ? `<div class="hwp-unavail">${pill("stale — not opened", "warn")}
        <p class="hwp-note">${esc(String(saved.stale.reason || "the saved draft no longer resolves"))}</p>
        <p class="hwp-note">Nothing was rebound. Opening anyway re-resolves the draft as a new preview and never restores the saved identity silently.</p>
        <div class="hwp-btnrow"><button type="button" class="btn btn-sm" data-hwp-saved-force>Open anyway (re-resolve)</button></div></div>`
    : "";
  if (saved.error) return `<div class="hwp-unavail">${head}<p class="hwp-note">${esc(String(saved.error))}</p>${staleNotice}</div>`;
  if (!rows) return `<div class="hwp-unavail">${head}<p class="hwp-note">Not listed yet — loading this list is an explicit action.</p></div>`;
  if (!rows.length) return `<div class="hwp-unavail">${head}<p class="hwp-note">No saved approximate previews${saved.folder_present === false ? " (the store folder does not exist yet)" : ""}.</p>${staleNotice}</div>`;
  return `<div class="hwp-unavail">${head}${staleNotice}
    <ul class="hwp-list">${rows.slice(0, 12).map(r => `<li>
      <button type="button" class="btn btn-sm" data-hwp-saved-open="${esc(String(r.id || ""))}">Open</button>
      <span>${esc(String(r.title || r.id || "untitled"))}</span>
      <span class="hwp-note">rev ${esc(String(r.revision ?? MISSING))} · ${esc(String(r.box || ""))} ${esc(String(r.design_hash || "").slice(0, 8))} · ${esc(String(r.updated_at || "").slice(0, 16))} · ${esc(String(r.label || "approximate_preview"))}${r.verified ? "" : " · not verified"}</span>
    </li>`).join("")}</ul>
    <p class="hwp-note">Verified installed comparisons stay in “Saved comparisons” below — these are separate and never verified.</p></div>`;
}

// ── styles (scoped; never redefines app.css or the hwi- classes) ──────────────
const STYLE_ID = "hwp-style";
const HWP_CSS = `
.hwp { display:grid; gap:8px; min-width:0; margin:0 0 12px; }
.hwp [hidden] { display:none !important; }
.hwp-modes { display:flex; flex-wrap:wrap; gap:8px; align-items:center; padding:8px 10px;
  border:1px solid var(--rule); border-radius:10px; background:var(--surface); min-width:0; }
.hwp-mlabel { font-size:0.72rem; text-transform:uppercase; letter-spacing:0.06em; color:var(--muted); }
.hwp-modes button[aria-pressed="true"] { background:var(--accent); color:var(--on-accent); border-color:var(--accent); }
.hwp-slot { font-family:var(--f-mono); font-size:0.74rem; color:var(--muted); overflow-wrap:anywhere; min-width:0; }
.hwp-truth { margin:0; font-size:0.76rem; color:var(--ink); border-left:2px solid var(--warn); padding-left:8px; }
.hwp-status { margin:0; font-size:0.78rem; color:var(--muted); min-height:1.2em; }
.hwp-panel { border:1px solid var(--rule); border-radius:12px; background:var(--surface); padding:12px;
  display:grid; gap:10px; min-width:0; }
.hwp-head { display:flex; flex-wrap:wrap; gap:4px 10px; align-items:center; }
.hwp-code { color:var(--bad); font-size:0.74rem; }
.hwp-kv { display:grid; grid-template-columns:auto 1fr; gap:2px 12px; margin:0; font-size:0.82rem; }
.hwp-kv dt { color:var(--muted); } .hwp-kv dd { margin:0; overflow-wrap:anywhere; }
.hwp-notes { margin:0; padding-left:18px; font-size:0.78rem; color:var(--muted); }
.hwp-note { margin:0; font-size:0.76rem; color:var(--muted); }
.hwp-btnrow { display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin:2px 0; }
.hwp-unavail { border:1px dashed var(--rule); border-radius:8px; padding:8px 10px; font-size:0.8rem; display:grid; gap:4px; }
.hwp-charts { display:grid; gap:10px; grid-template-columns:minmax(0,1fr); }
@media (min-width:900px) { .hwp-charts { grid-template-columns:repeat(3,minmax(0,1fr)); } }
.hwp-charts figure { margin:0; min-width:0; }
.hwp-charts figcaption { font-size:0.74rem; color:var(--muted); margin-bottom:2px; }
.hwp-charts svg { width:100%; height:auto; display:block; }
.hwp-cmp { width:100%; border-collapse:collapse; font-size:0.78rem; }
.hwp-cmp th, .hwp-cmp td { border-bottom:1px solid var(--rule); padding:2px 6px; text-align:left;
  vertical-align:top; }
.hwp-cmp thead th { color:var(--muted); font-weight:600; }
.hwp-list { margin:0; padding-left:0; list-style:none; display:grid; gap:4px; }
.hwp-list li { display:flex; flex-wrap:wrap; gap:6px; align-items:baseline; }
.hwp-details { border:1px solid var(--rule); border-radius:8px; padding:6px 10px; }
.hwp-details summary { cursor:pointer; font-size:0.8rem; font-weight:600; }
.hwp-save { display:flex; flex-wrap:wrap; gap:6px; align-items:center; }
.hwp-save input[type=text] { width:min(18em, 100%); }
@media (max-width:640px) { .hwp-kv { grid-template-columns:1fr; gap:0; } .hwp-kv dt { margin-top:4px; }
  .hwp-cmp { font-size:0.74rem; } }
`;
function ensureStyles() {
  const doc = globalThis.document;
  if (!doc || typeof doc.getElementById !== "function") return;
  if (doc.getElementById(STYLE_ID)) return;
  const el = doc.createElement("style");
  el.id = STYLE_ID;
  el.textContent = HWP_CSS;
  doc.head?.appendChild?.(el);
}

// ── the panel ─────────────────────────────────────────────────────────────────
const SKELETON = `<div class="hwp" data-hwp-root>
  <div class="hwp-modes" role="group" aria-labelledby="hwp-modes-label">
    <span class="hwp-mlabel" id="hwp-modes-label">Evaluation mode</span>
    <button type="button" class="btn btn-sm" data-hwp-mode="${MODE_INSTALLED}" aria-pressed="true">Installed BEM (verified case)</button>
    <button type="button" class="btn btn-sm" data-hwp-mode="${MODE_PREVIEW}" aria-pressed="false">Instant preview (isolated fields)</button>
    <span class="hwp-slot" data-hwp-slot></span>
  </div>
  <p class="hwp-truth" role="note">${esc(PREVIEW_TRUTH)}</p>
  <p class="hwp-status" data-hwp-status role="status" aria-live="polite"></p>
  <div data-hwp-body></div>
</div>`;

/**
 * Mount the additive preview panel.
 * host: an element inside the Installed workspace (hw_installed.js owns it).
 * ctx:  getSlotName(), getRef(), getPoint(), getCaseExpected(), getInstalledResult(),
 *       getDraft(), getDraftTitle(), log(), applyPoint(point), reviewDraft(draft)
 *       — all optional; everything is read through them at request time, so the panel never
 *       keeps a second copy of slot, builder or DSP state.
 * Returns { sync, pointChanged, draftChanged, setMode, refresh, openSaved, dispose }.
 */
export function mountComponentPreview(host, ctx = {}) {
  if (!host) return { sync() {}, pointChanged() {}, draftChanged() {}, setMode() {}, refresh() {}, openSaved() {}, dispose() {} };
  ensureStyles();
  host.innerHTML = SKELETON;

  const call = (name, fallback = null, ...args) => {
    try {
      const fn = ctx[name];
      return typeof fn === "function" ? fn(...args) : fallback;
    } catch (_) { return fallback; }
  };
  const getSlot = () => String(call("getSlotName", "") || "");
  const getRef = () => call("getRef", null) || null;
  const getPoint = () => {
    const p = call("getPoint", null);
    return p && typeof p === "object" ? p : null;
  };
  const getFormDraft = () => {
    const d = call("getDraft", null);
    return d && typeof d === "object" ? d : null;
  };
  const getInstalled = () => call("getInstalledResult", null) || null;
  const log = msg => { try { ctx.log?.(msg); } catch (_) { /* logging is never load-bearing */ } };

  const st = {
    mode: MODE_INSTALLED,
    phase: "off",          // off | need-source | inventory | loading | ready | refused | unavailable | error
    detail: "preview",     // preview | check (explicit button only)
    inv: null,
    result: null,
    staleNote: null,       // set when a REFUSED_STALE arrived while a previous result exists
    refusal: null,
    refusalCtx: null,
    error: null,
    session: 0,
    revision: 0,
    controller: null,
    timer: null,
    inFlight: false,
    dirty: false,
    boundKey: "",
    pinnedDraft: null,     // a saved preview loaded explicitly (panel state, not builder state)
    pinnedLabel: "",
    forceStaleOpen: false,
    expected: null,        // expected identity for the next request (same source only)
    expectedKey: "",
    fit: null,
    fitRefusal: null,
    fitBusy: false,
    fitAppliedFrom: null,
    reviewNote: null,
    saved: { rows: null, folder_present: null, error: null, busy: false, stale: null },
    save: { title: "", busy: false, message: "", id: null, revision: null, error: null },
    disposed: false,
  };

  const connected = () => !st.disposed && host.isConnected !== false;
  const el = sel => (typeof host.querySelector === "function" ? host.querySelector(sel) : null);

  function resolveSource() {
    // P0-D: an edited draft outranks a saved case ref — geometry being changed must never be
    // previewed as the verified occurrence.
    const form = getFormDraft();
    if (form) return { draft: form };
    if (st.pinnedDraft) return { draft: st.pinnedDraft };
    const ref = getRef();
    if (ref) return { ref };
    return null;
  }
  const sourceReady = src => Boolean(src && ((src.ref) || draftSourceKind(src.draft)));
  const boundKeyNow = () => `${getSlot()}|${sourceKeyFor(resolveSource())}`;

  function setStatus(text) {
    st.status = text;
    const node = el("[data-hwp-status]");
    if (node) node.textContent = text;
  }
  function setBusy(on) {
    const body = el("[data-hwp-body]");
    if (body && typeof body.setAttribute === "function") body.setAttribute("aria-busy", on ? "true" : "false");
  }

  // ── render ──
  function renderModes() {
    if (typeof host.querySelectorAll === "function") {
      for (const btn of host.querySelectorAll("[data-hwp-mode]")) {
        if (!btn || !btn.dataset) continue;
        btn.setAttribute("aria-pressed", String(btn.dataset.hwpMode === st.mode));
      }
    }
    const slotEl = el("[data-hwp-slot]");
    if (slotEl) {
      const src = resolveSource();
      const name = getSlot();
      slotEl.textContent = `${name ? `slot ${name} · ` : ""}${sourceLabelFor(src)}${st.pinnedDraft ? " · loaded saved preview" : ""}`;
    }
  }

  function headerHtml() {
    return `<div class="hwp-head">
      ${pill("approximate preview", "warn")}
      ${st.result?.fidelity ? pill(String(st.result.fidelity)) : ""}
      <span class="hwp-note">${esc(PREVIEW_LABEL)}</span>
      <span style="flex:1"></span>
      ${howSureHtml("apart")}
      <button type="button" class="btn btn-sm" data-hwp-refresh>Preview now</button>
      <button type="button" class="btn btn-sm" data-hwp-check>Check approximate tolerances</button>
    </div>`;
  }

  function resultHtml(res, { stale = false } = {}) {
    return `<div class="hwp-panel">
      ${headerHtml()}
      ${stale ? `<div class="hwp-unavail">${pill("stale — not current", "warn")}
        <p class="hwp-note">${esc(String(st.staleNote || "the draft or its components changed"))}</p>
        <p class="hwp-note">These numbers belong to the previous preview and are shown only so nothing disappears silently. Press <b>Preview now</b> to rebind.</p></div>` : ""}
      <div class="hwp-charts">
        <figure><figcaption>On-axis level — total, horn, woofer (approximate)</figcaption><div data-hwp-chart-slot="level"><p class="hwp-note">Reading samples…</p></div></figure>
        <figure><figcaption>Relative phase — gaps are nulls</figcaption><div data-hwp-chart-slot="phase"></div></figure>
        <figure><figcaption>Vertical lower envelope vs angle</figcaption><div data-hwp-chart-slot="vertical"></div></figure>
      </div>
      ${summaryHtml(res)}
      ${placementHtml(res)}
      ${compareBlockHtml(res, getInstalled(), "A")}
      ${fitBlockHtml()}
      ${st.reviewNote ? `<div class="hwp-unavail"><b>Review installed solve unavailable</b>
        <p class="hwp-note">${esc(String(st.reviewNote))}</p>
        <p class="hwp-note">The existing review path is unchanged; open <b>New combination</b> and review the draft there instead. Nothing was dispatched.</p></div>` : ""}
      ${saveBlockHtml()}
      ${savedListHtml(st.saved, { busy: st.saved.busy })}
      <details class="hwp-details"><summary>Support, identity and warnings</summary>
        ${supportHtml(res)}
        ${identityHtml(res)}
        ${warningsHtml(res.warnings)}
      </details>
      <p class="hwp-note"><b>${esc(PREVIEW_LABEL)}</b> — research reading of isolated component fields.
        It carries no installed pass badge and is not a product clearance. ${esc(VERIFIED_REPLAY_NOTE)}</p>
    </div>`;
  }

  function fitBlockHtml() {
    if (!st.fit && !st.fitRefusal && !st.fitBusy) {
      return `<div class="hwp-btnrow">
        <button type="button" class="btn btn-sm" data-hwp-fit>Find better settings (approximate)</button>
        <button type="button" class="btn btn-sm" data-hwp-review>Review installed solve…</button>
        <span class="hwp-note">Both are explicit actions: the fit never applies or ranks, the review never dispatches.</span>
      </div>`;
    }
    return `<div class="hwp-btnrow">
        <button type="button" class="btn btn-sm" data-hwp-fit ${st.fitBusy ? "disabled" : ""}>Find better settings (approximate)</button>
        <button type="button" class="btn btn-sm" data-hwp-review>Review installed solve…</button>
      </div>
      ${fitHtml(st.fit, { refusal: st.fitRefusal, busy: st.fitBusy, canRevert: Boolean(st.fitAppliedFrom) })}`;
  }

  function saveBlockHtml() {
    const canSave = Boolean(st.result);
    const msg = st.save.error
      ? `<p class="hwp-note"><span class="mono">${esc(String(st.save.error.code || "SAVE_REFUSED"))}</span> ${esc(String(st.save.error.message || ""))}${st.save.error.remedy ? ` — ${esc(String(st.save.error.remedy))}` : ""}</p>`
      : st.save.message ? `<p class="hwp-note">${esc(st.save.message)}</p>` : "";
    return `<div class="hwp-unavail">
      <div class="hwp-save">
        <label for="hwp-save-title">Preview title</label>
        <input id="hwp-save-title" type="text" value="${esc(st.save.title)}" placeholder="Approximate preview title" aria-label="Approximate preview title">
        <button type="button" class="btn btn-sm" data-hwp-save ${canSave && !st.save.busy ? "" : "disabled"}>${st.save.busy ? "Saving…" : "Save preview"}</button>
        <span class="hwp-note">${st.result?.ref
          ? "Stored as an approximate preview of a draft clone of this occurrence — never a verified comparison."
          : "Stored as an approximate preview (not verified); the server re-resolves the draft when it is reopened."}</span>
      </div>
      ${msg}
    </div>`;
  }

  function renderBody() {
    const body = el("[data-hwp-body]");
    if (!body) return;
    const off = st.mode !== MODE_PREVIEW;
    body.hidden = off;
    if (off) { body.innerHTML = ""; setBusy(false); return; }
    setBusy(st.phase === "inventory" || st.phase === "loading");
    if (st.phase === "need-source") {
      const draft = getFormDraft();
      const why = draft && !draftSourceKind(draft)
        ? `The open draft has no source yet. Pick a saved case to clone, or a run + design, in <b>New combination</b>.`
        : `Open a solved speaker, or open <b>New combination</b> to draft a new assembly, and the draft's horn/box identity becomes the preview source. Nothing is estimated from an empty slot.`;
      body.innerHTML = `<p class="hwp-unavail"><b>No preview source.</b> ${why}</p>`;
      return;
    }
    if (st.phase === "unavailable") {
      body.innerHTML = `<p class="hwp-unavail"><b>Preview service not available on this server.</b>
        <span class="hwp-note">${esc(st.error || "The component-preview endpoints did not answer.")}</span>
        <span class="hwp-note">This page's installed replay, comparisons and fit are unaffected.</span></p>`;
      return;
    }
    if (st.phase === "error") {
      body.innerHTML = `<p class="hwp-unavail"><b>Preview request failed.</b>
        <span class="hwp-note">${esc(st.error || "unknown error")}</span>
        <span class="hwp-note">Nothing was replayed, dispatched or solved. Try <b>Preview now</b> again.</span></p>`;
      return;
    }
    if (st.phase === "refused") {
      const keep = st.staleNote && st.result;
      body.innerHTML = refusalHtml(st.refusal, {
        inventory: st.refusalCtx?.inventory || null,
        piston: st.refusalCtx?.piston || null,
        replayAvailable: st.refusalCtx?.replayAvailable !== false,
        draft: st.refusalCtx?.draft || null,
      }) + (keep ? resultHtml(st.result, { stale: true }) : "");
      if (keep) drawCharts(st.result);
      return;
    }
    if (st.phase === "ready" && st.result) {
      body.innerHTML = resultHtml(st.result);
      drawCharts(st.result);
      return;
    }
    body.innerHTML = `<p class="hwp-note" role="status">${st.phase === "inventory"
      ? "Reading the component inventory…"
      : st.phase === "loading" ? "Computing the approximate preview on the CPU…" : "Idle."}</p>`;
  }

  // ── charts (presentation only: the arrays come from the API) ──
  function chartSvg() {
    const doc = host.ownerDocument || globalThis.document;
    if (!doc || typeof doc.createElementNS !== "function") return null;
    const svg = doc.createElementNS("http://www.w3.org/2000/svg", "svg");
    return (typeof svg.getBoundingClientRect === "function" && typeof svg.appendChild === "function") ? svg : null;
  }
  function dBounds(series) {
    let lo = Infinity, hi = -Infinity;
    for (const s of series) for (const [, y] of (s.pts || [])) { if (y < lo) lo = y; if (y > hi) hi = y; }
    if (!isFinite(lo) || !isFinite(hi)) return [-30, 12];
    lo = Math.floor(lo - 3); hi = Math.ceil(hi + 3);
    if (hi - lo < 18) { const mid = (hi + lo) / 2; lo = Math.floor(mid - 9); hi = Math.ceil(mid + 9); }
    return [lo, hi];
  }
  function paintChart(slotName, series, opts, emptyText) {
    const box = el(`[data-hwp-chart-slot="${slotName}"]`);
    if (!box) return;
    const usable = series.filter(s => s && s.pts && s.pts.length);
    if (!usable.length) {
      box.innerHTML = `<p class="hwp-unavail">${esc(emptyText)}</p>`;
      return;
    }
    const svg = chartSvg();
    if (!svg) { box.innerHTML = `<p class="hwp-note">Chart not drawn in this environment.</p>`; return; }
    box.innerHTML = "";
    box.appendChild(svg);
    try { chart(svg, { ...opts, series: usable }); }
    catch (e) { box.innerHTML = `<p class="hwp-unavail">Chart unavailable (${esc(e.message || String(e))}).</p>`; }
  }
  function drawCharts(res) {
    const s = res?.series || {};
    const freqs = Array.isArray(s.freqs_hz) ? s.freqs_hz : [];
    const oa = s.on_axis && typeof s.on_axis === "object" ? s.on_axis : {};
    const accent = css("--accent") || "#0d6e7a";
    const ink = css("--ink") || "#141a1f";
    const hornCol = "#2b7fb8", wooferCol = "#d97b2b";
    const xlim = freqs.length >= 2
      ? [Math.max(20, Number(freqs[0])), Number(freqs[freqs.length - 1])]
      : [100, 4000];

    const level = [
      ...branchSegments(freqs, oa.total_db, { color: ink, w: 1.8 }),
      ...branchSegments(freqs, oa.horn_db, { color: hornCol, dash: "4 3", w: 1.2 }),
      ...branchSegments(freqs, oa.woofer_db, { color: wooferCol, dash: "2 2", w: 1.2 }),
    ];
    const [lo, hi] = dBounds(level);
    paintChart("level", level, {
      xlog: true, xlim, ylim: [lo, hi], xlabel: "Hz", ylabel: "dB (approximate, shared reference)",
      ariaLabel: "Approximate on-axis level versus frequency: total, horn and woofer, broken at gaps",
    }, "Level unavailable — the preview returned no finite on-axis samples. Nothing is drawn in their place.");

    const phase = branchSegments(freqs, oa.relative_phase_deg, { color: accent, w: 1.4 });
    paintChart("phase", phase, {
      xlog: true, xlim, ylim: [-180, 180], yticks: [-180, -90, 0, 90, 180],
      xlabel: "Hz", ylabel: "woofer−horn phase (deg)", hlines: [{ y: 0, color: accent, dash: "3 3" }],
      ariaLabel: "Approximate wrapped relative phase on axis; the line breaks at nulls",
    }, "Relative phase unavailable — the preview returned nulls (no coherent phase at those samples). Gaps stay gaps; nothing is set to zero.");

    const v = res?.vertical && typeof res.vertical === "object" ? res.vertical : {};
    const angles = Array.isArray(v.angles_deg) ? v.angles_deg : [];
    const envSource = Array.isArray(v.worst_envelope_db) ? v.worst_envelope_db
      : Array.isArray(v.nominal_envelope_db) ? v.nominal_envelope_db : [];
    const env = branchSegments(angles, envSource, { color: ink, w: 1.6 });
    const limit = v.limit_db;
    const limitLine = (limit != null && isFinite(Number(limit)))
      ? [{ y: Number(limit), label: `limit ${num(Number(limit), 1)} dB` }] : [];
    paintChart("vertical", env, {
      xlim: angles.length >= 2 ? [Math.min(...angles), Math.max(...angles)] : [-20, 20],
      ylim: dBounds(env),
      xlabel: `signed vertical angle (deg${v.unit ? `, ${v.unit}` : "; − below axis"})`,
      ylabel: "dB re own on-axis mean",
      refLines: limitLine,
      ariaLabel: `Approximate vertical lower envelope versus angle, broken at gaps${limitLine.length ? ` with the returned ${limitLine[0].label}` : " (no limit line was returned)"}`,
    }, "Vertical envelope unavailable — the preview returned no finite angles/envelope samples.");
  }

  // ── request plumbing ──
  function cancelWork() {
    clearTimeout(st.timer); st.timer = null;
    st.controller?.abort?.(); st.controller = null;
    st.inFlight = false; st.dirty = false;
  }
  function requestDigest(src, point, detail) {
    return `${getSlot()}|${sourceKeyFor(src)}|${detail}|${JSON.stringify(point || null)}`;
  }
  function expectedNow() {
    return (st.expected && st.expectedKey && st.expectedKey === `${getSlot()}|${sourceKeyFor(resolveSource())}`)
      ? st.expected : null;
  }
  async function fetchJson(url, init) {
    const res = await fetch(url, init);
    let body = null;
    try { body = await res.json(); } catch (_) { body = null; }
    if (res.status === 404) {
      const err = new Error(body?.error || "endpoint not found");
      err.kind = "missing";
      throw err;
    }
    if (!res.ok) {
      const err = new Error(body?.error || `HTTP ${res.status}`);
      err.kind = "http";
      throw err;
    }
    return body;
  }

  function resetResultState() {
    st.result = null; st.refusal = null; st.refusalCtx = null; st.error = null;
    st.staleNote = null; st.fit = null; st.fitRefusal = null; st.fitAppliedFrom = null;
    st.reviewNote = null;
    st.expected = null; st.expectedKey = "";
  }

  /** Inventory GET (ref/design only), then one preview POST. Entry points are explicit. */
  async function enterPreview() {
    st.session += 1;
    const session = st.session;
    cancelWork();
    resetResultState();
    st.inv = null;
    st.detail = "preview";
    st.boundKey = boundKeyNow();
    renderModes();
    const src = resolveSource();
    if (!sourceReady(src)) {
      st.phase = "need-source";
      setStatus("Preview needs a source — open a solved speaker or draft an assembly first.");
      renderBody();
      return;
    }
    // A draft is resolved by the preview POST itself; a saved occurrence can be described first.
    if (src.draft) {
      await requestPreview(session);
      return;
    }
    st.phase = "inventory";
    setStatus("Reading the component inventory…");
    renderBody();
    st.controller = new AbortController();
    let inv;
    try {
      inv = await fetchJson(inventoryUrlFor(src), { signal: st.controller.signal });
    } catch (e) {
      if (e?.name === "AbortError" || session !== st.session || !connected()) return;
      st.phase = e.kind === "missing" ? "unavailable" : "error";
      st.error = e.kind === "missing"
        ? "GET /api/hw/component-inventory is not served yet."
        : (e.message || String(e));
      setStatus(st.phase === "unavailable"
        ? "Preview service not available on this server — installed replay is unaffected."
        : "Preview inventory failed — installed replay is unaffected.");
      renderBody();
      log(`preview inventory: ${e.message || e}`);
      return;
    }
    if (session !== st.session || !connected()) return;
    st.inv = inv;
    const cabinet = inv?.cabinet && typeof inv.cabinet === "object" ? inv.cabinet : {};
    if (inv?.ok === false || cabinet.usable_for_coherent_sum !== true) {
      const typed = inventoryRefusal(inv);
      st.phase = "refused";
      st.refusal = typed || (inv?.ok === false
        ? {
            code: "INVENTORY_REFUSED",
            message: "The component inventory refused without a typed reason, so no preview can be described.",
            remedy: "Open the case's technical details, or retry once the inventory is rebuilt.",
          }
        : {
            code: "NO_INDEPENDENT_CABINET_FIELD",
            message: "No independent complex cabinet/woofer field exists for this assembly, so isolated fields cannot be summed coherently.",
            remedy: "Keep using the verified installed replay, or prepare a cabinet-only acoustic artifact for this box.",
          });
      st.refusalCtx = {
        inventory: inv,
        piston: cabinet.piston_fallback || inv?.piston_fallback || inv?.horn?.piston_fallback || null,
        replayAvailable: true,
      };
      setStatus(typed
        ? `Preview unavailable (${st.refusal.code}) — verified installed replay is unaffected.`
        : "Preview unavailable: no independent cabinet field — verified installed replay is unaffected.");
      renderBody();
      return;
    }
    await requestPreview(session);
  }

  /** One preview POST for the current point/detail. Latest-only, abortable, digest-checked. */
  async function requestPreview(session, detail = st.detail) {
    const src = resolveSource();
    const point = getPoint();
    if (!sourceReady(src)) {
      st.phase = "need-source";
      setStatus("Preview needs a source — open a solved speaker or draft an assembly first.");
      renderBody();
      return;
    }
    if (!point) {
      st.phase = "error"; st.error = "No DSP point is available for this slot.";
      setStatus("Preview skipped: no point to evaluate.");
      renderBody();
      return;
    }
    st.detail = detail === "check" ? "check" : "preview";
    st.revision += 1;
    const revision = st.revision;
    const digest = requestDigest(src, point, st.detail);
    st.controller?.abort?.();
    st.controller = new AbortController();
    st.inFlight = true;
    st.phase = "loading";
    st.error = null;
    setStatus(st.detail === "check"
      ? "Checking the approximate tolerance corners on the CPU…"
      : "Computing the approximate preview on the CPU…");
    renderBody();
    const body = { point, detail: st.detail, revision };
    if (src.ref) body.ref = src.ref; else body.draft = src.draft;
    const expected = src.ref ? call("getCaseExpected", null) : expectedNow();
    if (expected) body.expected = expected;
    let res;
    try {
      res = await fetchJson(PREVIEW_PATH, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
        signal: st.controller.signal,
      });
    } catch (e) {
      st.inFlight = false;
      if (e?.name === "AbortError" || session !== st.session || revision !== st.revision || !connected()) return;
      st.phase = e.kind === "missing" ? "unavailable" : "error";
      st.error = e.kind === "missing"
        ? "POST /api/hw/assembly-preview is not served yet."
        : (e.message || String(e));
      setStatus(st.phase === "unavailable"
        ? "Preview service not available on this server — installed replay is unaffected."
        : "Preview request failed — installed replay is unaffected.");
      renderBody();
      log(`preview: ${e.message || e}`);
      return;
    }
    st.inFlight = false;
    // Stale guards: a response may only repaint the request it belongs to.
    if (session !== st.session || revision !== st.revision || !connected()) return;
    if (digest !== requestDigest(resolveSource(), getPoint(), st.detail)) {
      schedulePreview();
      return;
    }
    if (res?.ok === true) {
      st.result = res; st.refusal = null; st.refusalCtx = null; st.error = null; st.staleNote = null;
      st.expected = expectedFor(res); st.expectedKey = `${getSlot()}|${sourceKeyFor(src)}`;
      st.phase = "ready";
      if (!st.save.title) st.save.title = defaultTitle(res);
      setStatus(st.detail === "check"
        ? "Approximate tolerance corner check returned — still a research reading, not an installed pass."
        : "Approximate preview ready — a research reading of isolated fields, not an installed solve.");
      renderBody();
      log("preview: approximate result painted");
      if (st.saved.rows === null) void loadSaved();   // a list load after an explicit preview is cheap and read-only
    } else {
      const inv = res?.inventory || st.inv;
      const cabinet = inv?.cabinet && typeof inv.cabinet === "object" ? inv.cabinet : {};
      const refusal = res?.refusal || inventoryRefusal(inv) || inventoryRefusal(res)
        || { code: "PREVIEW_REFUSED", message: "The preview service refused without a typed reason." };
      const ctxNext = {
        inventory: inv || null,
        piston: res?.piston_fallback || cabinet.piston_fallback || inv?.horn?.piston_fallback || null,
        replayAvailable: res?.installed_replay_available !== false,
        draft: res?.draft || null,
      };
      const stale = String(refusal.code || "") === "REFUSED_STALE" && Boolean(st.result);
      if (!stale) resetResultState();
      if (inv) st.inv = inv;
      st.refusal = refusal;
      st.refusalCtx = ctxNext;
      if (stale) {
        // Keep the previous numbers, but only under an explicit stale label; never rebind silently.
        st.staleNote = String(refusal.message || "the draft or its components changed");
        st.phase = "refused";
        setStatus("Preview is stale — the previous result is labelled stale and nothing was rebound.");
      } else {
        st.phase = "refused";
        setStatus(`Preview refused (${refusal.code || "REFUSED"}) — verified installed replay is unaffected.`);
      }
      renderBody();
      log(`preview refused: ${refusal?.code || ""}`);
    }
    if (st.dirty) { st.dirty = false; schedulePreview(); }
  }

  function schedulePreview() {
    clearTimeout(st.timer);
    st.timer = setTimeout(() => {
      st.timer = null;
      if (!connected() || st.mode !== MODE_PREVIEW) return;
      if (st.inFlight) { st.dirty = true; return; }
      void requestPreview(st.session, st.detail);
    }, DEBOUNCE_MS);
  }

  async function setMode(next) {
    const mode = next === MODE_PREVIEW ? MODE_PREVIEW : MODE_INSTALLED;
    if (st.disposed) return;
    if (mode === st.mode) { renderModes(); return; }
    st.mode = mode;
    st.session += 1;
    cancelWork();
    renderModes();
    if (mode === MODE_INSTALLED) {
      st.phase = "off";
      setStatus("Installed BEM mode — stored fields replayed on the CPU; the preview panel is off.");
      renderBody();
      return;
    }
    await enterPreview();
  }

  // ── approximate fit ──
  async function runFit() {
    const src = resolveSource();
    const point = getPoint();
    if (!sourceReady(src) || !point) { st.fitRefusal = { code: "REFUSED_NO_SOURCE", message: "preview a source first" }; renderBody(); return; }
    st.fitBusy = true; st.fit = null; st.fitRefusal = null;
    setStatus("Searching a bounded CPU candidate set…");
    renderBody();
    const body = { point, budget: 120 };
    if (src.draft) body.draft = src.draft; else body.ref = src.ref;
    let res;
    try {
      res = await fetchJson(FIT_PATH, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
      });
    } catch (e) {
      st.fitBusy = false;
      st.fitRefusal = { code: e.kind === "missing" ? "ENDPOINT_MISSING" : "REFUSED_FIT",
                        message: e.message || String(e),
                        remedy: e.kind === "missing" ? "POST /api/hw/assembly-fit is not served by this server" : "" };
      setStatus("Approximate fit failed — nothing was applied.");
      renderBody();
      return;
    }
    st.fitBusy = false;
    if (!connected()) return;
    if (res?.ok === true) {
      st.fit = res; st.fitRefusal = null;
      setStatus("Approximate fit candidate returned — not applied, not ranked.");
    } else {
      st.fit = null; st.fitRefusal = res?.refusal || { code: "REFUSED_FIT", message: "the preview fit refused" };
      setStatus(`Approximate fit refused (${st.fitRefusal.code || "REFUSED_FIT"}) — nothing was applied.`);
    }
    renderBody();
  }

  function applyFitCandidate() {
    const cand = st.fit?.fit?.candidate?.point;
    if (!cand) return;
    const before = getPoint();
    if (before) st.fitAppliedFrom = before;
    call("applyPoint", null, cand);
    setStatus("Candidate applied to this slot's DSP point only — preview recomputing, nothing solved.");
    renderBody();
  }
  function revertFit() {
    if (!st.fitAppliedFrom) return;
    const back = st.fitAppliedFrom;
    st.fitAppliedFrom = null;
    call("applyPoint", null, back);
    setStatus("Reverted to the pre-fit DSP point — nothing was stored server-side.");
    renderBody();
  }

  // ── saved approximate previews ──
  function defaultTitle(res) {
    const box = res?.draft?.box || res?.selection?.box || "assembly";
    const hash = res?.identity?.design_hash || res?.draft?.design_hash || "";
    return `${box}${hash ? ` ${String(hash).slice(0, 8)}` : ""} approximate preview`;
  }
  /** The draft the server can store: the live draft, or an explicit clone of the opened case. */
  function draftForSave() {
    const src = resolveSource();
    if (src?.draft && draftSourceKind(src.draft)) return src.draft;
    if (src?.ref && st.result) {
      const d = st.result.draft || {};
      const sel = st.result.selection || {};
      return {
        clone_ref: src.ref,
        box: d.box || sel.box || "10in_28L",
        model: d.model || sel.model || "full",
        grid: d.grid || "full",
        placement: { kind: "flush" },   // a clone keeps the case's own stored pose
      };
    }
    return null;
  }
  async function savePreview() {
    const draft = draftForSave();
    if (!draft) { st.save.error = { code: "NO_DRAFT", message: "preview a draft or a case first" }; renderBody(); return; }
    st.save.busy = true; st.save.error = null; st.save.message = "";
    renderBody();
    const body = { title: st.save.title || defaultTitle(st.result), draft, point: getPoint() };
    if (st.save.id) { body.id = st.save.id; body.revision = st.save.revision; }
    const expected = expectedNow();
    if (expected) body.expected = expected;
    let res;
    try {
      res = await fetchJson(SAVE_PATH, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
      });
    } catch (e) {
      st.save.busy = false;
      st.save.error = { code: e.kind === "missing" ? "ENDPOINT_MISSING" : "SAVE_FAILED", message: e.message || String(e) };
      setStatus("Saving the approximate preview failed — nothing was written.");
      renderBody();
      return;
    }
    st.save.busy = false;
    if (!connected()) return;
    if (res?.ok === true) {
      st.save.id = res.preview?.id || st.save.id;
      st.save.revision = res.preview?.revision ?? st.save.revision;
      st.save.message = `Saved “${res.preview?.title || st.save.title}” · revision ${res.preview?.revision ?? "?"} · approximate, not verified.`;
      setStatus("Approximate preview saved — it stays labelled approximate and never verified.");
      await loadSaved();
    } else {
      st.save.error = res?.refusal || { code: "SAVE_REFUSED", message: "save refused" };
      setStatus(`Saving refused (${st.save.error.code || "REFUSED"}) — nothing was written.`);
    }
    renderBody();
  }
  async function loadSaved() {
    st.saved.busy = true;
    if (st.saved.rows === null) renderBody();
    let res;
    try {
      res = await fetchJson(LIST_PATH, {});
    } catch (e) {
      st.saved = { ...st.saved, busy: false, error: e.message || String(e) };
      renderBody();
      return;
    }
    st.saved = { busy: false, error: null,
                 rows: Array.isArray(res?.previews) ? res.previews : [],
                 folder_present: res?.folder_present ?? null };
    renderBody();
  }
  async function openSaved(id) {
    if (!id) return;
    let res;
    try {
      res = await fetchJson(`${ONE_PATH}?id=${encodeURIComponent(id)}`, {});
    } catch (e) {
      st.saved.error = e.message || String(e);
      renderBody();
      return;
    }
    if (!connected()) return;
    if (res?.ok !== true) {
      st.saved.error = res?.refusal?.message || "the saved preview could not be opened";
      renderBody();
      return;
    }
    const preview = res.preview || {};
    if (preview.status === "stale" && !st.forceStaleOpen) {
      st.saved.error = null;
      st.saved.stale = { id, reason: preview.reason || "the draft no longer resolves to the saved identity" };
      renderBody();
      return;
    }
    st.forceStaleOpen = false;
    st.saved.stale = null;
    st.pinnedDraft = preview.draft || null;
    st.pinnedLabel = preview.title || id;
    st.save.id = preview.id || id;
    st.save.revision = preview.revision ?? null;
    st.save.title = preview.title || st.save.title;
    st.expected = null; st.expectedKey = "";      // reopened drafts are re-resolved, never re-bound
    if (preview.point) call("applyPoint", null, preview.point);
    st.session += 1;
    cancelWork();
    renderModes();
    setStatus(preview.status === "stale"
      ? "Saved preview loaded without binding (its draft no longer resolves identically) — re-resolving now."
      : "Saved approximate preview loaded — re-resolving its draft now.");
    await requestPreview(st.session, "preview");
  }

  // ── lifecycle ──
  const onClick = e => {
    const t = e.target;
    if (!t || typeof t.closest !== "function") return;
    const modeBtn = t.closest("[data-hwp-mode]");
    if (modeBtn && modeBtn.dataset) { void setMode(modeBtn.dataset.hwpMode); return; }
    if (t.closest("[data-hwp-refresh]")) { void requestPreview(st.session, "preview"); return; }
    if (t.closest("[data-hwp-check]")) { void requestPreview(st.session, "check"); return; }
    if (t.closest("[data-hwp-fit]")) { void runFit(); return; }
    if (t.closest("[data-hwp-fit-apply]")) { applyFitCandidate(); return; }
    if (t.closest("[data-hwp-fit-revert]")) { revertFit(); return; }
    if (t.closest("[data-hwp-fit-dismiss]")) { st.fit = null; st.fitRefusal = null; st.fitAppliedFrom = null; renderBody(); return; }
    if (t.closest("[data-hwp-save]")) { void savePreview(); return; }
    if (t.closest("[data-hwp-saved-reload]")) { void loadSaved(); return; }
    const openBtn = t.closest("[data-hwp-saved-open]");
    if (openBtn && openBtn.dataset) { st.forceStaleOpen = false; void openSaved(openBtn.dataset.hwpSavedOpen); return; }
    if (t.closest("[data-hwp-saved-force]")) { st.forceStaleOpen = true; void openSaved(st.saved?.stale?.id); return; }
    if (t.closest("[data-hwp-review]")) {
      const review = call("reviewDraft", null, draftForSave());
      if (review && review.ok === false) {
        st.reviewNote = review.reason || "the existing builder could not be prefilled from this draft";
        setStatus("Review installed solve: the existing builder could not be prefilled — see the note.");
      } else {
        st.reviewNote = null;
        setStatus("Opened the existing New combination review with this draft — no job was dispatched.");
      }
      renderBody();
    }
  };
  if (typeof host.addEventListener === "function") host.addEventListener("click", onClick);
  const onInput = e => {
    const t = e.target;
    if (!t || !t.id || t.id !== "hwp-save-title") return;
    st.save.title = String(t.value || "");
  };
  if (typeof host.addEventListener === "function") host.addEventListener("input", onInput);

  const controllerApi = {
    /** Slot / source may have changed (hw_installed calls this from the pair bar render). */
    sync() {
      if (st.disposed) return;
      const key = boundKeyNow();
      if (key !== st.boundKey) {
        st.boundKey = key;
        st.session += 1;
        cancelWork();
        resetResultState();
        st.expected = null; st.expectedKey = "";
        if (st.mode === MODE_PREVIEW) { void enterPreview(); return; }
        st.phase = "off";
        setStatus("Installed BEM mode — stored fields replayed on the CPU; the preview panel is off.");
        renderBody();
      }
      renderModes();
    },
    /** A user edit landed on these slots (hw_installed calls this after its own debounce). */
    pointChanged(names) {
      if (st.disposed || st.mode !== MODE_PREVIEW) return;
      const slot = getSlot();
      if (Array.isArray(names) && names.length && slot && !names.includes(slot)) return;
      if (st.detail === "check") st.detail = "preview";   // an edit returns to the cheap detail
      if (!sourceReady(resolveSource())) {
        st.phase = "need-source";
        setStatus("Preview needs a source — open a solved speaker or draft an assembly first.");
        renderBody();
        return;
      }
      schedulePreview();
    },
    /** The New-combination draft form changed (source/box/model/grid/placement). */
    draftChanged() {
      if (st.disposed || st.mode !== MODE_PREVIEW) { renderModes(); return; }
      st.detail = "preview";
      st.session += 1;
      cancelWork();
      resetResultState();
      st.boundKey = boundKeyNow();
      if (!sourceReady(resolveSource())) {
        st.phase = "need-source";
        setStatus("The open draft has no source yet — pick a clone target or a run + design.");
        renderBody();
        renderModes();
        return;
      }
      renderModes();
      schedulePreview();
    },
    setMode,
    refresh: () => enterPreview(),
    openSaved,
    dispose() {
      if (st.disposed) return;
      st.disposed = true;
      st.session += 1;
      cancelWork();
      if (typeof host.removeEventListener === "function") {
        host.removeEventListener("click", onClick);
        host.removeEventListener("input", onInput);
      }
    },
  };
  renderModes();
  setStatus("Installed BEM mode — stored fields replayed on the CPU; the preview panel is off.");
  renderBody();
  return controllerApi;
}
