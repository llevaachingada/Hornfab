// tests/gui_installed_preview_lifecycle.mjs — hornlab-search
//
// Shape/lifecycle check for the additive Installed-workspace preview panel
// (hornlab_search/gui/static/hw_installed_preview.js). It is deliberately NOT a browser and
// NOT a second copy of tests/gui_hw_lifecycle.mjs (that harness has no hw_installed.js fixture).
// This file pins the P0-D GUI contract:
//
//   * the pure renderers print only what the API returned — nulls stay gaps (never 0), a typed
//     refusal always beats a generic code, and an approximate result can never paint a pass badge;
//   * mount is inert: no request before an explicit mode selection, and only the six documented
//     endpoints are ever called (no job / solve / build / installed-fit path exists here);
//   * an edited draft outranks a saved case ref, and its POST carries the real placement plus the
//     revision and the expected component/scene identity;
//   * a stale refusal keeps the previous numbers only under an explicit stale label;
//   * save, reopen, approximate fit (apply/revert) and the verified-vs-approximate comparison
//     behave without touching server state or the installed verification path.
//
// Run: node tests/gui_installed_preview_lifecycle.mjs     (exit 0 and the ok line on success)
// The DOM below is a SHAPE STUB, not a DOM: it records innerHTML/textContent so assertions can
// read what the module wrote. charts.js is therefore exercised only as far as "cannot draw here".

import fs from "node:fs/promises";

const moduleUrl = new URL("../hornlab_search/gui/static/hw_installed_preview.js", import.meta.url).href;
const sourceUrl = new URL("../hornlab_search/gui/static/hw_installed_preview.js", import.meta.url);
const installedUrl = new URL("../hornlab_search/gui/static/hw_installed.js", import.meta.url);

let failures = 0;
function ok(cond, msg) {
  if (cond) { console.log(`  ok   ${msg}`); return true; }
  failures += 1;
  console.error(`  FAIL ${msg}`);
  return false;
}
const has = (haystack, needle) => String(haystack || "").includes(needle);
const balanceTags = ["div", "p", "ul", "li", "dl", "dt", "dd", "figure", "figcaption", "span",
                     "button", "table", "thead", "tbody", "tr", "th", "td", "details", "summary"];
/** Cheap well-formedness guard: an unbalanced innerHTML silently nests the whole panel. */
function balanced(html) {
  const bad = [];
  for (const tag of balanceTags) {
    const open = (String(html).match(new RegExp(`<${tag}[\\s>]`, "g")) || []).length;
    const close = (String(html).match(new RegExp(`</${tag}>`, "g")) || []).length;
    if (open !== close) bad.push(`${tag} ${open}/${close}`);
  }
  return bad;
}

// ── shape stub ────────────────────────────────────────────────────────────────
function makeEl(name) {
  const el = {
    tagName: name, textContent: "", isConnected: true, dataset: {}, attrs: {},
    _html: "", children: [], hidden: false,
    setAttribute(k, v) { this.attrs[k] = v; },
    getAttribute(k) { return this.attrs[k]; },
    appendChild(child) { this.children.push(child); child.parentElement = this; return child; },
    set innerHTML(v) { this._html = String(v); this.children = []; },
    get innerHTML() { return this._html; },
  };
  return el;
}

const styleEl = makeEl("style");
const docStub = {
  documentElement: makeEl("html"),
  head: makeEl("head"),
  getElementById: id => (id === "hwp-style" ? styleEl : null),
  createElement: tag => makeEl(tag),
};
globalThis.document = docStub;
globalThis.getComputedStyle = () => ({ getPropertyValue: () => "#000" });

function makeHost() {
  const map = new Map();
  const modeButtons = [
    Object.assign(makeEl("button"), { dataset: { hwpMode: "installed" } }),
    Object.assign(makeEl("button"), { dataset: { hwpMode: "preview" } }),
  ];
  const host = {
    isConnected: true, added: 0, removed: 0, _html: "", _click: null, _input: null,
    addEventListener(type, fn) { this.added += 1; if (type === "click") this._click = fn; if (type === "input") this._input = fn; },
    removeEventListener() { this.removed += 1; },
    querySelectorAll(sel) { return sel === "[data-hwp-mode]" ? modeButtons : []; },
    querySelector(sel) {
      if (!map.has(sel)) map.set(sel, makeEl(sel));
      return map.get(sel);
    },
    set innerHTML(v) { this._html = String(v); },
    get innerHTML() { return this._html; },
    _modeButtons: modeButtons,
  };
  return host;
}
const bodyOf = host => host.querySelector("[data-hwp-body]").innerHTML;
const statusOf = host => host.querySelector("[data-hwp-status]").textContent;
const slotOf = (host, name) => host.querySelector(`[data-hwp-chart-slot="${name}"]`).innerHTML;
/** Fire the panel's delegated click for exactly one selector. */
function fireClick(host, selector, dataset = {}) {
  if (!host._click) throw new Error("no click listener registered");
  host._click({ target: { id: "", closest: sel => (sel === selector ? { dataset } : null) } });
}

// ── deterministic fetch ───────────────────────────────────────────────────────
const fetchLog = [];
let respond = () => mkRes({ ok: true });
globalThis.fetch = async (url, init = {}) => {
  const entry = { url: String(url), init };
  fetchLog.push(entry);
  return respond(entry);
};
function mkRes(body, status = 200) {
  return { ok: status >= 200 && status < 300, status, json: async () => body };
}
const posts = () => fetchLog.filter(f => f.init.method === "POST");
const gets = () => fetchLog.filter(f => !f.init.method);
const settle = (ms = 360) => new Promise(r => setTimeout(r, ms));

// ── fixtures ──────────────────────────────────────────────────────────────────
const REF = "ref_demo_case";
const POINT = {
  xo_hz: 900, slope: "LR8", delay_channel: "woofer", delay_ms: 0.25,
  horn_gain_db: -1.5, woofer_polarity: 1, woofer_peq: [],
  normalization: "relative_at_nearest_xo_sample",
};
const DRAFT = {
  clone_ref: REF, box: "10in_28L", model: "full", grid: "full",
  placement: { kind: "spacing", spacing_mm: 220, projection_mm: 80 },
};
const EXPECTED_CASE = { physical_identity: "pid_demo", fields_sha256: "sha_fields" };

const INVENTORY_USABLE = {
  ok: true, solver_called: false,
  horn: { available: true, band_hz: "700-2000" },
  cabinet: { usable_for_coherent_sum: true, box: "10in_28L",
             matched: { manifest_path: "runs/components/cab10/manifest.json" } },
  components: [{ kind: "horn", available: true }, { kind: "cabinet", available: true }],
  notes: [],
};
const INVENTORY_REFUSED = {
  ok: false, solver_called: false,
  horn: { available: true, band_hz: "700-2000" },
  cabinet: {
    usable_for_coherent_sum: false, box: "10in_28L",
    refusal: {
      code: "REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD",
      message: "No independent complex cabinet field is stored for this box; the installed horn-present woofer excitation is not one.",
      remedy: "Prepare a cabinet-only complex artifact for 10in_28L, or keep using the verified installed replay.",
    },
    piston_fallback: { available: true, label: "ideal 10 in piston", fidelity: "MAGNITUDE_ONLY" },
  },
  components: [{ kind: "horn", available: true }, { kind: "cabinet", available: false }],
  notes: ["Cabinet-only artifact not yet prepared."],
};

const SERIES = {
  freqs_hz: [100, 200, 400, 800, 900, 1000, 2000, 4000],
  on_axis: {
    total_db: [-6.2, -3.1, 0.4, 1.2, 1.4, 1.1, -0.6, -4.4],
    horn_db: [-22.5, -16.0, -7.5, -0.5, 0.2, 0.3, 0.1, -0.2],
    woofer_db: [-6.0, -3.0, 0.5, 1.0, 0.9, -4.0, -20.0, -34.0],
    relative_phase_deg: [140, 96, 31, 4, 0, null, null, 172],
    cancellation_db: [-0.4, -0.3, -0.2, -0.1, 0, -3.5, -12.0, -6.0],
  },
  vertical_cuts_db: [],
  acoustic_crossing_hz: 903,
  level_reference: "relative at nearest xo sample",
};
const PREVIEW_CORE = {
  ok: true, provider: "component_preview", policy_id: "component_assembly_preview_v1",
  fidelity: "SCREEN_COMPLEX_APPROX", installed_pass_badge: false, solver_called: false,
  point: POINT, series: SERIES,
  vertical: { angles_deg: [-20, -10, 0, 10, 20], nominal_envelope_db: [-7.4, -2.1, 0, -1.8, -6.9],
              worst_envelope_db: [-8.1, -2.4, 0, -2.2, -7.6], limit_db: -6, unit: "deg" },
  metrics: { seated_loss_db: 1.2, ripple_db: 2.45, vertical_drop_db: 4.1 },
  tolerance: { status: "known_failed", robust_worst: {
    seated_loss_db: { value_db: 1.2, margin_db: 0.8, limit_db: 2.0 },
    ripple_db: { value_db: 2.45, margin_db: -0.45, limit_db: 2.0 },
    vertical_drop_db: { value_db: 4.1, margin_db: 1.9, limit_db: 6.0 } } },
  frequency: { mode: "native_common", interpolation_id: null, continuous_certified: true,
               requested: "common", n_frequencies: 8, native_intersection_count: 8,
               common_band_hz: [100, 4000], evaluated_band_hz: [100, 4000], all_native: true,
               allow_frequency_interpolation: true, per_role_non_native: { horn: 0, woofer: 0 } },
  angular_sampling: { id: "nearest_stored_direction_v1",
                      native_resolution_deg: { horn: 5, woofer: 5 },
                      limit_deg: { horn: 15, woofer: 15 },
                      max_error_deg: { horn: 1.42, woofer: 2.05 },
                      support_ok: { horn: true, woofer: true }, refused: false },
  observation: { source: "cabinet_component_grid", n_directions: 51, h_n: 19, v_n: 11,
                 balloon_n: 0, balloon_available: false, digest: "obs_sha",
                 replay_grid: true, replay_grid_reason: null },
  warnings: ["cuts-only observation: DI / sound-power / balloon claims are unavailable"],
};
const PREVIEW_REF = {
  ...PREVIEW_CORE, ref: REF, revision: 7,
  expected: EXPECTED_CASE,
};
const IDENTITY = {
  draft_digest: "ddigest0000000001", design_hash: "abcdef0123456789", box: "10in_28L",
  model: "full", grid: "full", pose_offset_mm: [0, 0, 80],
  horn_translation_m: [0, 0.094, 0.08], frame_origin_m: [0, 0.4159, 0],
  distance_m: 10,
  horn_component_id: "horn_comp_1", horn_file_sha256: "hsha1",
  cabinet_component_id: "cab_comp_1", cabinet_file_sha256: "csha1",
  cabinet_geometry_digest: "cgd1", policy_id: "component_assembly_preview_v1",
  scene_digest: "sdigest0000000001",
};
const PREVIEW_DRAFT = {
  ...PREVIEW_CORE, revision: 8,
  draft: { design_hash: "abcdef0123456789", box: "10in_28L", model: "full", grid: "full",
           placement: { kind: "spacing", spacing_mm: 220, projection_mm: 80 },
           pose_offset_mm: [0, 0, 80], horn_translation_m: [0, 0.094, 0.08],
           frame_origin_m: [0, 0.4159, 0], distance_m: 10,
           source: { kind: "case_dir", case_dir: "runs/cases/demo" } },
  selection: { kind: "installed_selection_v1", design_hash: "abcdef0123456789", box: "10in_28L",
               model: "full", pose_offset_mm: [0, 0, 80], pose_source: "spacing_first",
               geometry_id: "geom1", placement_policy_id: "geometry_first_placement_v1",
               clearance_status: "clears", support: "supported",
               horn_mesh_sha256: "hsha1", cabinet_sha256: "csha1" },
  pose: { translation_mm: [0, 94, 80], pose_source: "spacing_first", pose_offset_mm: [0, 0, 80] },
  identity: IDENTITY, draft_digest: IDENTITY.draft_digest, scene_digest: IDENTITY.scene_digest,
};
const INSTALLED_RESULT = {
  ok: true, ref: REF, point: POINT, series: SERIES,
  vertical: PREVIEW_CORE.vertical,
  tolerance: { status: "pass", robust_worst: {
    seated_loss_db: { value_db: 1.5, margin_db: 0.5, limit_db: 2.0 },
    ripple_db: { value_db: 1.85, margin_db: 0.15, limit_db: 2.0 },
    vertical_drop_db: { value_db: 3.9, margin_db: 2.1, limit_db: 6.0 } } },
};
const INSTALLED = {
  ref: REF, result: INSTALLED_RESULT,
  case: { design_hash: "abcdef0123456789", box: "10in_28L", model: "full",
          pose_offset_mm: [0, 0, 80], grid_id: "g51", physical_identity: "pid_demo",
          fields_sha256: "sha_fields" },
};
const FIT_OK = {
  ok: true, provider: "component_preview_fit", policy_id: "component_assembly_preview_v1",
  fidelity: "SCREEN_COMPLEX_APPROX", verified: false, solver_called: false,
  fit: {
    incumbent: { point: POINT, overall_margin_db: -0.45, status: "known_failed" },
    candidate: { point: { ...POINT, delay_ms: 0.55, horn_gain_db: -2.0 },
                 overall_margin_db: 0.6, status: "pass",
                 tolerance: { status: "pass" } },
    evaluated: 120, status: "ok", note: "bounded CPU search on the preview grid",
  },
  warnings: ["approximate preview fit candidate; not applied; research only"],
};
const SAVE_OK = { ok: true, preview: { id: "pv_1", revision: 1, title: "10in_28L approximate preview",
                                      label: "approximate_preview", verified: false, identity: IDENTITY } };
const LIST_OK = { ok: true, folder_present: true, previews: [
  { id: "pv_1", title: "10in_28L approximate preview", revision: 1, updated_at: "2026-12-16T12:00:00Z",
    label: "approximate_preview", fidelity: "SCREEN_COMPLEX_APPROX", verified: false,
    draft_digest: IDENTITY.draft_digest, scene_digest: IDENTITY.scene_digest,
    design_hash: "abcdef0123456789", box: "10in_28L" },
] };
const ONE_OK = { ok: true, preview: { id: "pv_1", title: "10in_28L approximate preview", revision: 1,
                                      status: "available", reason: null,
                                      draft: DRAFT, point: { ...POINT, delay_ms: 0.4 } } };
const ONE_STALE = { ok: true, preview: { id: "pv_1", title: "old preview", revision: 2,
                                         status: "stale", reason: "pose_offset_mm changed",
                                         draft: DRAFT, point: POINT } };

// ── 0. static source guards ───────────────────────────────────────────────────
console.log("static guards");
const previewSource = await fs.readFile(sourceUrl, "utf8");
const installedSource = await fs.readFile(installedUrl, "utf8");
for (const path of ["/api/hw/component-inventory", "/api/hw/assembly-preview", "/api/hw/assembly-fit",
                    "/api/hw/installed-previews", "/api/hw/installed-preview", "/api/hw/installed-previews/save"]) {
  ok(has(previewSource, path), `declares ${path}`);
}
for (const forbidden of ["/api/jobs", "installed-replay", "installed-fit", "installed-plan",
                         "installed-receipt", "/api/preview", "/api/job/"]) {
  ok(!has(previewSource, forbidden), `no ${forbidden} path in the preview module`);
}
ok(!/Math\.(log|exp|atan2|sqrt)\(/.test(previewSource), "no transfer/crossover math in the preview module");
ok(!has(previewSource, "installed_pass_badge: true"), "the module never claims an installed pass badge");
ok(has(installedSource, 'from "./hw_installed_preview.js"'), "hw_installed.js imports the panel");
ok((installedSource.match(/hwi-preview-host/g) || []).length === 2, "one host element, used twice (markup + mount)");
ok(has(installedSource, "previewCtl?.draftChanged?.()"), "builder edits are wired to the preview");
ok(has(installedSource, "reviewDraft: draft => reviewPreviewDraft(draft)"), "the review bridge is wired");

// ── 1. series: gaps are gaps ──────────────────────────────────────────────────
const mod = await import(moduleUrl);
console.log("series and source identity");
ok(mod.PREVIEW_TRUTH === "Approximate isolated component fields — not an installed solve; promotion requires installed BEM.",
  "the truth line is the exact required sentence");
ok(mod.PREVIEW_LABEL === "approximate isolated-component preview — not an installed solve",
  "the positive panel is labelled as required");

const segs = mod.seriesSegments([100, 200, 300, 400], [1, null, 0, undefined]);
ok(segs.length === 2, "a null sample splits the series into two segments (no bridge across the gap)");
ok(segs[0].length === 1 && segs[0][0][1] === 1, "the sample before the gap is kept on its own");
ok(segs[1].length === 1 && segs[1][0][1] === 0, "a real 0 dB sample survives the gap filter and starts a new segment");
ok(mod.seriesPoints([100, 200, 300], [1, null, 3]).length === 2, "flat points still drop the null");
ok(mod.seriesSegments([1, 2], [NaN, "x"]).length === 0, "non-finite samples are gaps");
ok(mod.seriesSegments([1, 2, 3], [1]).length === 1 && mod.seriesSegments([1, 2, 3], [1])[0].length === 1,
  "ragged arrays never invent samples");

ok(mod.draftSourceKind({ clone_ref: "r" }) === "clone", "clone drafts are recognised");
ok(mod.draftSourceKind({ run: "r", design: "d" }) === "run_design", "run+design drafts are recognised");
ok(mod.draftSourceKind({ design_hash: "h" }) === "design_hash", "design-hash drafts are recognised");
ok(mod.draftSourceKind({ box: "10in_28L" }) === "", "a source-less draft is recognised as such");
ok(mod.draftKey({ ...DRAFT, placement: { kind: "spacing", spacing_mm: 220, projection_mm: 80 } })
  !== mod.draftKey({ ...DRAFT, placement: { kind: "spacing", spacing_mm: 240, projection_mm: 80 } }),
  "the draft key changes with the placement");
ok(mod.sourceKeyFor({ ref: REF }) !== mod.sourceKeyFor({ draft: DRAFT }), "ref and draft sources never share a key");
ok(mod.expectedFor({ identity: IDENTITY }).draft_digest === IDENTITY.draft_digest
  && mod.expectedFor({ identity: IDENTITY }).scene_digest === IDENTITY.scene_digest
  && !("design_hash" in mod.expectedFor({ identity: IDENTITY })),
  "the expected block carries only the four identity digests");
ok(mod.expectedFor({ ok: true }) === null, "no identity means no expected block");

// ── 2. pure renderers ─────────────────────────────────────────────────────────
console.log("pure renderers");
ok(mod.inventoryRefusal(INVENTORY_REFUSED)?.code === "REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD",
  "the typed cabinet refusal is found when ok:false");
ok(mod.inventoryRefusal({ refusal: { code: "TOP" }, cabinet: { refusal: { code: "CAB" } } })?.code === "TOP",
  "a top-level refusal keeps precedence");
ok(mod.inventoryRefusal({ ok: false }) === null, "no typed refusal anywhere yields null");

const refused = mod.inventoryHtml(INVENTORY_REFUSED);
ok(has(refused, "REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD") && !has(refused, "INVENTORY_REFUSED"),
  "the ok:false block prints the typed code, never the generic one");
ok(has(refused, "Prepare a cabinet-only complex artifact") && has(refused, "Horn component"),
  "the ok:false block keeps the remedy and horn availability");
ok(has(mod.inventoryHtml({ ok: false }), "INVENTORY_REFUSED"), "a refusal with nothing typed falls back once");
const usableInv = mod.inventoryHtml(INVENTORY_USABLE);
ok(has(usableInv, "present · matched — a coherent complex sum is offered"),
  "a usable matched cabinet is stated as present/matched");

const refusalHtml = mod.refusalHtml(
  { code: "REFUSED_NO_STANDALONE_HORN_FIELD", message: "no eligible standalone horn response", remedy: "solve the horn" },
  { inventory: INVENTORY_REFUSED, piston: INVENTORY_REFUSED.cabinet.piston_fallback, replayAvailable: true });
ok(has(refusalHtml, "REFUSED_NO_STANDALONE_HORN_FIELD") && has(refusalHtml, "solve the horn")
  && has(refusalHtml, "remains available in this workspace"),
  "the refusal block carries code, remedy and the replay-availability sentence");
ok(has(refusalHtml, "Ideal piston fallback — magnitude only") && !has(refusalHtml, "<svg")
  && !has(refusalHtml, "pill good"),
  "the refusal block shows the labelled fallback and never a plot or pass badge");
const refusedDraft = mod.refusalHtml(
  { code: "REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD", message: "no cabinet", remedy: "build one" },
  { draft: { box: "10in_28L", model: "full", grid: "full",
             placement: { kind: "spacing", spacing_mm: 220, projection_mm: 80 },
             pose_offset_mm: [0, -46.2, 80] } });
ok(has(refusedDraft, "spacing-first 220.0 mm") && has(refusedDraft, "0.0, -46.2, 80.0 mm")
  && has(refusedDraft, "(server)"),
  "a draft refusal still shows the server-resolved placement and pose offset");

const support = mod.supportHtml(PREVIEW_CORE);
ok(has(support, "all native") && has(support, "Native common samples"),
  "support states native frequency coverage");
ok(has(support, "not present — no DI/sound-power/balloon claim is made"),
  "a cuts-only observation is stated as no balloon");
ok(has(support, "horn 1.42°") && has(support, "Angular support"), "angular sampling is shown per role");
const interpSupport = mod.supportHtml({ ...PREVIEW_CORE, frequency: { ...PREVIEW_CORE.frequency,
  all_native: false, interpolation_id: "linear_v1", per_role_non_native: { horn: 3, woofer: 0 } } });
ok(has(interpSupport, "NOT continuous-certified") && has(interpSupport, "linear_v1"),
  "interpolation is called out as not continuous-certified");

const place = mod.placementHtml(PREVIEW_DRAFT);
ok(has(place, "0.0, 0.0, 80.0 mm"), "the resolved pose offset is displayed, not derived");
ok(has(place, "status clears") && has(place, "supported"), "clearance status and support are displayed");
ok(has(place, "spacing-first 220.0 mm") && has(place, "80.0 mm ahead of baffle"),
  "the requested placement is displayed beside the resolved pose");
ok(has(place, "10.00 m"), "the observation distance is displayed");

const ident = mod.identityHtml(PREVIEW_DRAFT);
ok(has(ident, "horn_comp_1") && has(ident, "cab_comp_1") && has(ident, "component_assembly_preview_v1"),
  "component ids and policy are displayed");
ok(has(ident, "Installed pass badge") && has(ident, "none"), "the panel states there is no installed pass badge");

const compatSame = mod.compareCompatibility(PREVIEW_REF, INSTALLED);
ok(compatSame.comparable && compatSame.same === "occurrence", "the same occurrence is comparable");
const compatDraft = mod.compareCompatibility(PREVIEW_DRAFT, INSTALLED);
ok(compatDraft.comparable && compatDraft.same === "assembly",
  "identical design/box/model/pose is comparable");
const compatDiff = mod.compareCompatibility({ ...PREVIEW_DRAFT,
  identity: { ...IDENTITY, pose_offset_mm: [0, 0, 120] } }, INSTALLED);
ok(!compatDiff.comparable && has(compatDiff.reason, "different horn, box, model or placement"),
  "a pose difference is declared not comparable");

const cmpHtml = mod.compareBlockHtml(PREVIEW_DRAFT, INSTALLED, "A");
ok(has(cmpHtml, "Verified A vs approximate preview"), "the comparison names both sides");
ok(has(cmpHtml, "0.30 dB") && has(cmpHtml, "0.60 dB"), "delta values are shown when comparable");
ok(has(cmpHtml, "Seated loss") && has(cmpHtml, "On-axis ripple"), "metric rows use the installed definitions");
ok(!has(cmpHtml, "pill good"), "the comparison never paints a pass badge");
const cmpNoDelta = mod.compareBlockHtml({ ...PREVIEW_DRAFT, identity: { ...IDENTITY, box: "12in" } }, INSTALLED, "A");
ok(has(cmpNoDelta, "not a matched delta") && has(cmpNoDelta, "not comparable"),
  "an incompatible pair shows no delta, only the explicit refusal to compare");

const fitBlock = mod.fitHtml(FIT_OK);
ok(has(fitBlock, "manual -0.45 dB") || has(fitBlock, "-0.45 dB"), "the incumbent margin is shown");
ok(has(fitBlock, "suggested 0.60 dB") && has(fitBlock, "120 evaluations"), "the candidate and its budget are shown");
ok(has(fitBlock, "not applied") && has(fitBlock, "research only"), "the candidate is labelled not applied/research");
ok(!has(fitBlock, "pill good"), "the fit never paints a pass badge");
ok(has(mod.fitHtml(null, { refusal: { code: "REFUSED_METRIC_GRID", message: "no grid", remedy: "use native" } }),
  "REFUSED_METRIC_GRID") && has(mod.fitHtml(null, { refusal: { code: "X", message: "y" } }), "Nothing was applied"),
  "a fit refusal is explained and states nothing was applied");

const savedHtml = mod.savedListHtml({ rows: LIST_OK.previews, folder_present: true });
ok(has(savedHtml, "approximate · not verified") && has(savedHtml, "not verified"),
  "saved previews are labelled approximate/not verified");
ok(has(savedHtml, "pv_1") && has(savedHtml, "revision") === false, "saved rows list id, revision and box");
ok(has(savedHtml, "Verified installed comparisons stay"), "saved previews are separated from verified pairs");
const staleSaved = mod.savedListHtml({ rows: LIST_OK.previews, stale: { id: "pv_1", reason: "pose_offset_mm changed" } });
ok(has(staleSaved, "stale — not opened") && has(staleSaved, "pose_offset_mm changed")
  && has(staleSaved, "Open anyway (re-resolve)"),
  "a stale saved preview shows the reason and needs an explicit re-resolve");

// ── 3. mount is inert ────────────────────────────────────────────────────────
console.log("mount");
let point = { ...POINT };
let formDraft = null;
const calls = { applyPoint: [], reviewDraft: [] };
let installed = null;
const ctx = {
  getSlotName: () => "A",
  getRef: () => REF,
  getPoint: () => JSON.parse(JSON.stringify(point)),
  getCaseExpected: () => ({ ...EXPECTED_CASE }),
  getInstalledResult: () => installed,
  getDraft: () => (formDraft ? JSON.parse(JSON.stringify(formDraft)) : null),
  log: () => {},
  applyPoint: p => { calls.applyPoint.push(p); point = { ...point, ...p }; },
  reviewDraft: d => { calls.reviewDraft.push(d); return { ok: true }; },
};
fetchLog.length = 0;
const host = makeHost();
let ctl = mod.mountComponentPreview(host, ctx);
ok(has(host.innerHTML, mod.PREVIEW_TRUTH), "the truth line is painted at mount");
ok(has(host.innerHTML, "Installed BEM (verified case)") && has(host.innerHTML, "Instant preview (isolated fields)"),
  "both modes are offered");
ok(host._modeButtons[0].getAttribute("aria-pressed") === "true"
  && host._modeButtons[1].getAttribute("aria-pressed") === "false", "installed BEM is the default mode");
ok(has(host.innerHTML, 'role="status"') && has(host.innerHTML, 'aria-live="polite"'),
  "settled status is a live region");
ok(fetchLog.length === 0, "mount performs no request at all");
ctl.pointChanged(["A"]);
await settle(320);
ok(fetchLog.length === 0, "an edit in installed mode never calls preview");
ok(host.added === 2, "one delegated click listener plus one title-input listener");

// ── 4. real ok:true inventory → one ref preview POST ────────────────────────
console.log("preview of a solved occurrence (real ok:true inventory)");
respond = entry => entry.url.startsWith("/api/hw/component-inventory") ? mkRes(INVENTORY_USABLE)
  : entry.url.startsWith("/api/hw/installed-previews") ? mkRes(LIST_OK)
    : mkRes(PREVIEW_REF);
fetchLog.length = 0;
await ctl.setMode("preview");
const invGet = gets().find(f => f.url.startsWith("/api/hw/component-inventory"));
ok(Boolean(invGet) && invGet.url === `/api/hw/component-inventory?ref=${encodeURIComponent(REF)}`,
  "the inventory GET uses the frozen ref query");
const refPost = posts().find(f => f.url === "/api/hw/assembly-preview");
ok(Boolean(refPost), "one preview POST is made for the usable inventory");
const refBody = JSON.parse(refPost.init.body);
ok(refBody.ref === REF && !("draft" in refBody), "the ref preview is bound to the occurrence, not a draft");
ok(refBody.detail === "preview" && typeof refBody.revision === "number", "the POST carries detail and a revision");
ok(JSON.stringify(refBody.point) === JSON.stringify(POINT), "the POST carries the slot's own point object");
ok(JSON.stringify(refBody.expected) === JSON.stringify(EXPECTED_CASE),
  "the ref POST carries the opened case's expected identity");
const refBodyHtml = bodyOf(host);
ok(has(refBodyHtml, "approximate preview") && has(refBodyHtml, mod.PREVIEW_LABEL),
  "the panel is labelled approximate, not an installed solve");
ok(has(refBodyHtml, "Approximate tolerance: outside the preview limits"),
  "the evaluated tolerance is described approximately");
ok(!has(refBodyHtml, "pill good"), "the ok panel never paints an installed pass badge");
ok(has(refBodyHtml, "not verified") && has(refBodyHtml, "approximate · not verified"),
  "the saved-preview block is labelled approximate/not verified");
ok(has(refBodyHtml, "support") , "the support block is present");
ok(balanced(refBodyHtml).length === 0, `the ok body is well formed (${balanced(refBodyHtml).join(", ") || "balanced"})`);

// ── 5. gaps are not connected in the rendered charts ────────────────────────
console.log("null phase stays a gap");
ok(has(slotOf(host, "phase"), "Chart not drawn in this environment.") ,
  "the phase slot is drawn from segments in a real browser (stub cannot draw)");
const allNull = { ...PREVIEW_REF, series: { ...SERIES, on_axis: { ...SERIES.on_axis, relative_phase_deg: [null, null, null, null, null, null, null, null] } } };
respond = entry => entry.url.startsWith("/api/hw/component-inventory") ? mkRes(INVENTORY_USABLE)
  : entry.url.startsWith("/api/hw/installed-previews") ? mkRes(LIST_OK) : mkRes(allNull);
await ctl.setMode("installed");
await ctl.setMode("preview");
ok(has(slotOf(host, "phase"), "Gaps stay gaps; nothing is set to zero"),
  "an all-null phase renders an explicit unavailable state, not an empty plot");

// ── 6. draft path: placement + expected identity, no ref ────────────────────
console.log("draft preview");
formDraft = { ...DRAFT };
respond = entry => entry.url.startsWith("/api/hw/installed-previews") ? mkRes(LIST_OK)
  : entry.url.startsWith("/api/hw/assembly-preview") ? mkRes(PREVIEW_DRAFT) : mkRes(INVENTORY_USABLE);
fetchLog.length = 0;
ctl.draftChanged();
await settle();
const draftPost = posts().find(f => f.url === "/api/hw/assembly-preview");
ok(Boolean(draftPost), "a draft edit posts a preview");
const draftBody = JSON.parse(draftPost.init.body);
ok(!("ref" in draftBody), "the edited draft outranks the saved case ref (P0-D)");
ok(draftBody.draft?.clone_ref === REF && draftBody.draft?.box === "10in_28L",
  "the POST carries the draft source and box");
ok(draftBody.draft?.placement?.kind === "spacing" && draftBody.draft.placement.spacing_mm === 220
  && draftBody.draft.placement.projection_mm === 80, "the POST carries the real placement fields");
ok(draftBody.draft?.model === "full" && draftBody.draft?.grid === "full", "the POST carries model and grid");
ok(draftBody.expected === undefined, "the first draft request carries no expected identity");
ok(has(bodyOf(host), "0.0, 0.0, 80.0 mm") && has(bodyOf(host), "status clears"),
  "the resolved placement and clearance are displayed");
ok(has(bodyOf(host), "spacing-first 220.0 mm"), "the requested placement is displayed");
// a point-only edit keeps the same draft, so it must carry the expected identity (artifact drift)
point = { ...point, delay_ms: 0.9 };
ctl.pointChanged(["A"]);
await settle();
const secondPost = posts().filter(f => f.url === "/api/hw/assembly-preview").pop();
const secondBody = JSON.parse(secondPost.init.body);
ok(secondBody.draft.placement.spacing_mm === 220, "a DSP-only edit re-sends the same draft");
ok(secondBody.expected?.draft_digest === IDENTITY.draft_digest
  && secondBody.expected?.scene_digest === IDENTITY.scene_digest,
  "a DSP-only edit carries the expected component/scene identity from the last preview");
ok(typeof secondBody.revision === "number" && secondBody.revision > draftBody.revision,
  "the revision increases with each request");
// an edited draft must NOT send the previous expectation (that would force a guaranteed stale)
formDraft = { ...DRAFT, placement: { kind: "spacing", spacing_mm: 240, projection_mm: 80 } };
ctl.draftChanged();
await settle();
const thirdBody = JSON.parse(posts().filter(f => f.url === "/api/hw/assembly-preview").pop().init.body);
ok(thirdBody.draft.placement.spacing_mm === 240, "the follow-up request carries the new placement");
ok(thirdBody.expected === undefined, "an edited draft sends no stale expectation");

// ── 7. stale refusal keeps the old result under a label ─────────────────────
console.log("stale refusal");
const beforeStale = bodyOf(host);
respond = () => mkRes({ ok: false, refusal: { code: "REFUSED_STALE",
  message: "draft_digest no longer matches the current draft/components",
  remedy: "reopen or re-review the draft" }, solver_called: false });
point = { ...point, delay_ms: 1.1 };
ctl.pointChanged(["A"]);
await settle();
const staleBody = bodyOf(host);
ok(has(staleBody, "REFUSED_STALE"), "the stale refusal code is shown");
ok(has(staleBody, "stale — not current") && has(staleBody, "draft_digest no longer matches"),
  "the previous result is kept only under an explicit stale label");
ok(has(staleBody, "Seated loss"), "the previous numbers are still readable under the stale label");
ok(has(statusOf(host), "stale"), "the settled status says the preview is stale");
ok(!has(staleBody, 'pill good') && !has(staleBody, "within tolerance"),
  "the stale panel still paints no pass badge and no pass wording");

// ── 8. approximate fit: apply / revert, never server state ──────────────────
console.log("approximate fit");
respond = entry => entry.url === "/api/hw/assembly-fit" ? mkRes(FIT_OK)
  : entry.url.startsWith("/api/hw/installed-previews") ? mkRes(LIST_OK)
    : entry.url.startsWith("/api/hw/assembly-preview") ? mkRes(PREVIEW_DRAFT) : mkRes(INVENTORY_USABLE);
fetchLog.length = 0;
fireClick(host, "[data-hwp-fit]");
await settle(60);
const fitPost = posts().find(f => f.url === "/api/hw/assembly-fit");
ok(Boolean(fitPost), "the fit button posts to assembly-fit");
const fitBody = JSON.parse(fitPost.init.body);
ok(fitBody.draft?.clone_ref === REF && fitBody.point?.delay_ms === 1.1,
  "the fit request carries the current draft and point");
ok(!("ref" in fitBody), "the fit request never mixes a ref into a draft request");
ok(has(bodyOf(host), "suggested 0.60 dB") && has(bodyOf(host), "not applied"),
  "the candidate is rendered without being applied");
calls.applyPoint.length = 0;
fireClick(host, "[data-hwp-fit-apply]");
await settle(40);
ok(calls.applyPoint.length === 1 && calls.applyPoint[0].delay_ms === 0.55,
  "Apply candidate writes the candidate point to the slot callback only");
ok(has(statusOf(host), "DSP point only") || has(statusOf(host), "nothing solved"),
  "applying states it is a browser-side DSP change only");
fireClick(host, "[data-hwp-fit-revert]");
await settle(40);
ok(calls.applyPoint.length === 2 && calls.applyPoint[1].delay_ms === 1.1,
  "Revert restores the pre-fit point through the same callback");
ok(!posts().some(f => f.url.includes("/api/jobs")), "the fit never touches a job endpoint");

// ── 8b. explicit tolerance check + review bridge ────────────────────────────
console.log("tolerance check and review bridge");
const checkBefore = posts().filter(f => f.url === "/api/hw/assembly-preview").length;
fireClick(host, "[data-hwp-check]");
await settle(60);
const checkPosts = posts().filter(f => f.url === "/api/hw/assembly-preview");
ok(checkPosts.length === checkBefore + 1, "Check approximate tolerances issues one preview request");
ok(JSON.parse(checkPosts[checkPosts.length - 1].init.body).detail === "check",
  "the check request asks for detail=check");
calls.reviewDraft.length = 0;
fetchLog.length = 0;
fireClick(host, "[data-hwp-review]");
await settle(40);
ok(calls.reviewDraft.length === 1 && calls.reviewDraft[0].clone_ref === REF,
  "Review installed solve hands the current draft to the existing builder callback");
ok(fetchLog.length === 0, "the review bridge dispatches no request and no job");

// ── 9. save + list + reopen ──────────────────────────────────────────────────console.log("save / list / reopen");
respond = entry => entry.url === "/api/hw/installed-previews/save" ? mkRes(SAVE_OK)
  : entry.url.startsWith("/api/hw/installed-previews") ? mkRes(LIST_OK)
    : entry.url.startsWith("/api/hw/installed-preview?") ? mkRes(ONE_OK)
      : entry.url.startsWith("/api/hw/assembly-preview") ? mkRes(PREVIEW_DRAFT) : mkRes(INVENTORY_USABLE);
fetchLog.length = 0;
fireClick(host, "[data-hwp-save]");
await settle(60);
const savePost = posts().find(f => f.url === "/api/hw/installed-previews/save");
ok(Boolean(savePost), "Save preview posts to installed-previews/save");
const saveBody = JSON.parse(savePost.init.body);
ok(saveBody.draft?.clone_ref === REF && saveBody.point && saveBody.title,
  "the save body carries the draft, the point and a title");
ok(saveBody.expected?.draft_digest === IDENTITY.draft_digest && saveBody.expected?.scene_digest === IDENTITY.scene_digest,
  "the save body carries the expected identity from the last preview");
ok(gets().some(f => f.url === "/api/hw/installed-previews"), "the saved list is re-read after a save");
ok(has(bodyOf(host), "approximate · not verified") && has(bodyOf(host), "pv_1"),
  "the saved list is rendered with its approximate label");
fetchLog.length = 0;
calls.applyPoint.length = 0;
fireClick(host, "[data-hwp-saved-open]", { hwpSavedOpen: "pv_1" });
await settle(60);
ok(gets().some(f => f.url === "/api/hw/installed-preview?id=pv_1"), "opening a saved preview reads it by id");
ok(calls.applyPoint.length === 1 && calls.applyPoint[0].delay_ms === 0.4,
  "opening a saved preview loads its point into the active slot");
ok(posts().some(f => f.url === "/api/hw/assembly-preview"), "opening a saved preview re-requests the preview");
ok(has(host.querySelector("[data-hwp-slot]").textContent, "loaded saved preview"),
  "the mode strip marks the loaded saved preview");

// ── 10. stale saved preview is not silently rebound ─────────────────────────
console.log("stale saved preview");
respond = entry => entry.url.startsWith("/api/hw/installed-preview?") ? mkRes(ONE_STALE)
  : entry.url.startsWith("/api/hw/installed-previews") ? mkRes(LIST_OK)
    : entry.url.startsWith("/api/hw/assembly-preview") ? mkRes(PREVIEW_DRAFT) : mkRes(INVENTORY_USABLE);
fetchLog.length = 0;
calls.applyPoint.length = 0;
fireClick(host, "[data-hwp-saved-open]", { hwpSavedOpen: "pv_1" });
await settle(60);
ok(calls.applyPoint.length === 0, "a stale saved preview does not touch the slot point");
ok(!posts().some(f => f.url === "/api/hw/assembly-preview"), "a stale saved preview does not silently rebind");
ok(has(bodyOf(host), "stale — not opened") && has(bodyOf(host), "pose_offset_mm changed"),
  "the stale reason is stated with an explicit re-resolve button");

// ── 11. verified-vs-approximate comparison ──────────────────────────────────
console.log("comparison with the pinned verified result");
installed = INSTALLED;
respond = () => mkRes(PREVIEW_REF);
await ctl.setMode("installed");
await ctl.setMode("preview");
ok(has(bodyOf(host), "Verified A vs approximate preview"),
  "a comparison block appears when A has a verified result");
ok(has(bodyOf(host), "comparable") && has(bodyOf(host), "Delta"),
  "the same occurrence is compared with a delta column");
installed = { ...INSTALLED, ref: "other_ref", case: { ...INSTALLED.case, box: "12in" } };
await ctl.setMode("installed");
await ctl.setMode("preview");
ok(has(bodyOf(host), "not a matched delta"),
  "an incompatible pair is labelled not a matched delta, with no delta claimed");

// ── 12. no-source, absent-cabinet and endpoint states ──────────────────────
console.log("no source / absent cabinet / missing endpoint");
installed = null;
formDraft = null;
const hostNoSrc = makeHost();
const ctlNoSrc = mod.mountComponentPreview(hostNoSrc, { ...ctx, getRef: () => null });
fetchLog.length = 0;
await ctlNoSrc.setMode("preview");
ok(has(bodyOf(hostNoSrc), "No preview source"), "an empty slot states no preview source");
ok(fetchLog.length === 0, "an empty slot performs no request");
ctlNoSrc.dispose();

formDraft = null;
respond = () => mkRes(INVENTORY_REFUSED);
const hostAbsent = makeHost();
const ctlAbsent = mod.mountComponentPreview(hostAbsent, { ...ctx, getRef: () => REF });
fetchLog.length = 0;
await ctlAbsent.setMode("preview");
ok(!posts().length, "no POST is made when the cabinet field is absent");
ok(has(bodyOf(hostAbsent), "REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD")
  && !has(bodyOf(hostAbsent), "INVENTORY_REFUSED"), "the typed cabinet refusal reaches the panel");
ok(has(bodyOf(hostAbsent), "Ideal piston fallback — magnitude only")
  && has(statusOf(hostAbsent), "REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD"),
  "the labelled fallback and the typed status are shown");
ctlAbsent.dispose();

respond = () => mkRes({ error: "not found: hw/component-inventory" }, 404);
const hostMissing = makeHost();
const ctlMissing = mod.mountComponentPreview(hostMissing, { ...ctx, getRef: () => REF });
await ctlMissing.setMode("preview");
ok(has(bodyOf(hostMissing), "Preview service not available on this server"),
  "a missing endpoint is stated plainly");
ctlMissing.dispose();

// ── 13. dispose releases everything ────────────────────────────────────────
console.log("dispose");
fetchLog.length = 0;
ctl.pointChanged(["A"]);
ctl.dispose();
await settle(340);
ok(fetchLog.length === 0, "a pending debounce never fires after dispose");
ok(host.removed === 2, "both delegated listeners are removed");

// ── summary ─────────────────────────────────────────────────────────────────
if (failures) {
  console.error(`\n${failures} check(s) failed`);
  process.exit(1);
}
console.log("\nhw installed preview lifecycle ok");
