// app.js — hornlab-search GUI   AGPL-3.0-or-later
// Single-page app with hash routing. No build step, vanilla ES modules.

import { chart, heat, cmap, drawCbar, niceTicks, diFromCuts, groupColor,
         el, NS, css, fmt, DEFW, polarMap, wallSection, familyColor, measuredWidth, isobarMap,
          logGrid, logTicks, AXES, fixedRange, wireScrollHints, isobarLegendHtml, globePlot,
         catColor, fmtSmart, sparkline, stackBarHtml, logNiceLimits } from "./charts.js";
import { TERMS as GLOSSARY, TERM_ORDER, tip } from "./glossary.js";
import { loadParamCatalog, paramTipHtml, typologyTipHtml, typologyChipsHtml } from "./paramtips.js";
import { init3d, loadThree, HEAT_RAMP_CSS } from "./view3d.js";
import { viewEvolution } from "./evolution.js";
import { viewBalloon } from "./balloon.js";
import { viewTypologySandbox } from "./sandbox.js";
import { viewUmap } from "./umap.js";
import { viewVerify } from "./verify.js";
import { mountStudy, mountStudyList } from "./studies.js";
import { mountStudyResults } from "./study_results.js";
import { drawStudyCharts } from "./study_charts.js";
import { mountCompareMethods } from "./compare_methods.js";
import { viewHwCases, viewHwCase, viewHwReadiness, viewHwOverview } from "./hw.js";
import { viewOverview } from "./overview.js";
import { viewHwScreens, viewHwScreen } from "./hw_screen.js";
import { viewHwNew, viewHwLaunch, viewHwDiscover } from "./hw_new.js";
import { viewInstalled } from "./hw_installed.js";
import { viewSpeaker, viewSpeakers } from "./speakers.js";
import { viewHwQuick } from "./hw_quick.js";
import { viewHwCompare } from "./hw_compare.js";
import { viewHwDsp } from "./hw_dsp.js";
import { viewExplorer } from "./explorer.js";
import { mountJump } from "./jump.js";
import { holdPlaneHtml, windowMiss, wireBeamHover, HOLD_FROM_HZ, HOLD_TO_HZ } from "./beam.js";
import { costSentence, holdTilesHtml, hornLink, paramTableHtml, runDesignsHtml, runDesignsNote, runWindow, scoredHold,
         scoreTableHtml } from "./run_page.js";

// ── XSS helper ─────────────────────────────────────────────────────
function esc(s) {
  return (s == null ? "–" : String(s))
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

/** "New run" has two modes on two routes: the guided Compose wizard and the Quick launch form.
 *  The same switch heads both pages (the nav carries one "New run" item). */
function newRunModeHtml(active) {
  const tab = (href, key, label, sub) => `<a class="run-tab-link" href="${href}"${active === key ? ' aria-current="page"' : ""}>${label} <span class="muted" style="font-weight:400">${sub}</span></a>`;
  return `<nav class="run-tabs new-run-modes" aria-label="New run mode">
    ${tab("#/compose", "compose", "Guided", "— step by step")}
    ${tab("#/launch", "launch", "Quick launch", "— from a saved config or brief")}
  </nav>`;
}

/** Escape an identifier and give it line-break points after _ - . / so long snake_case run,
 *  brief and family names wrap at a joint instead of forcing their column (or tile) wider. */
function brk(s) {
  return esc(s).replace(/([_\-./])/g, "$1<wbr>");
}

// ── Number / unit helpers ───────────────────────────────────────────
// fmt(v, d) is imported from charts.js (2 decimals default)
const fmtHz  = v => v == null ? "–" : v >= 1000 ? (v/1000).toFixed(1) + " kHz" : Math.round(v) + " Hz";
const fmtDeg = v => v == null ? "–" : Number(v).toFixed(0) + "°";
const fmtMm  = v => v == null ? "–" : Math.round(v) + " mm";
const fmtDb  = v => v == null ? "–" : Number(v).toFixed(1) + " dB";
const fmtPct = v => v == null ? "–" : Number(v).toFixed(0) + "%";

/**
 * Axis limits for a frequency chart: the union of the brief band's finite endpoints and the
 * solved grid's finite first/last frequencies, so the full brief band is visible AND no solved
 * point can overflow past the axis. Falls back to the band, then to [100, 10000]. Pure.
 */
export function freqAxisLimits(band, freqs) {
  const positive = v => { const n = Number(v); return isFinite(n) && n > 0 ? n : null; };
  const vals = [];
  const b = Array.isArray(band) ? band : [];
  for (const v of b.slice(0, 2)) { const n = positive(v); if (n != null) vals.push(n); }
  const f = Array.isArray(freqs) ? freqs : [];
  if (f.length) {
    const a = positive(f[0]), z = positive(f[f.length - 1]);
    if (a != null) vals.push(a);
    if (z != null) vals.push(z);
  }
  if (!vals.length) return [100, 10000];
  const lo = Math.min(...vals), hi = Math.max(...vals);
  return hi > lo ? [lo, hi] : [lo, lo * 1.05];      // never a zero-width log axis
}

/**
 * Convergence bucket counts over the FULL run history. ``data.py`` writes ``J[i] = null`` for a
 * failed row (it writes ``999`` only on older payloads), so a null is a failure here too — otherwise
 * the footer silently reports "0 failed" while the KPI strip counts the real failures. Pure.
 *
 * Returns ``{ok, failed}`` where each is an array of ``[evalIndex, value|null]`` pairs.
 */
export function convergenceCounts(rawJ, failThresh = 999) {
  const ok = [], failed = [];
  (Array.isArray(rawJ) ? rawJ : []).forEach((j, i) => {
    if (j == null) { failed.push([i, null]); return; }
    const v = Number(j);
    if (!isFinite(v) || v >= failThresh) failed.push([i, isFinite(v) ? v : null]);
    else ok.push([i, v]);
  });
  return { ok, failed };
}

/**
 * Per-parameter CMA σ normalised to the parameter's bound width. Returns one row per parameter
 * name, in names order, with ``final`` (last finite generation), ``lo``/``hi`` (range across
 * generations) and ``n`` (finite generations). A parameter with no finite σ keeps ``final: null``
 * so the view can show it as "no data" instead of silently drawing nothing. Pure.
 */
export function stddevBars(stddevByGen, paramNames, sens) {
  const names = Array.isArray(paramNames) ? paramNames : [];
  const gens = Array.isArray(stddevByGen) ? stddevByGen : [];
  const byKey = new Map((Array.isArray(sens) ? sens : []).map(s => [s && s.key, s]));
  const boundWidth = pn => {
    const ps = byKey.get(pn);
    const bw = ps ? Math.abs(Number(ps.hi) - Number(ps.lo)) : 0;
    return isFinite(bw) && bw > 0 ? bw : 1;
  };
  const normalised = gens.map(g => names.map((pn, pi) => {
    const raw = Array.isArray(g) ? g[pi] : null;
    const v = Number(raw);
    return raw != null && isFinite(v) ? v / boundWidth(pn) : null;
  }));
  return names.map((pn, pi) => {
    const vals = normalised.map(r => r[pi]).filter(v => v != null);
    return {
      key: pn,
      final: vals.length ? vals[vals.length - 1] : null,
      lo: vals.length ? Math.min(...vals) : null,
      hi: vals.length ? Math.max(...vals) : null,
      n: vals.length,
    };
  });
}

/** Truncate an SVG label to fit ``maxPx`` at the given per-character estimate, ellipsis included. */
export function fitSvgLabel(text, maxPx, charPx = 6) {
  const s = String(text == null ? "" : text);
  const maxChars = Math.max(1, Math.floor(Math.max(0, maxPx) / charPx));
  return s.length <= maxChars ? s : s.slice(0, Math.max(1, maxChars - 1)) + "…";
}

// ── API helpers ────────────────────────────────────────────────────

async function api(path) {
  const r = await fetch(path);
  if (!r.ok) { const t = await r.text().catch(() => ""); throw new Error(`${r.status} ${t}`); }
  return r.json();
}

async function post(path, body) {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const j = await r.json().catch(() => ({ error: "invalid response" }));
  return j;
}

// ── Seed-shape check (ONE child process; gui/data.py::list_configs(defer=True)) ──────────────
/** Count the rows whose honest seed gate has no finished answer yet. Additive API keys:
 *  seed_check "checking" (the ONE child check is resolving it) / "error" (it crashed; retryable). */
function seedCheckPending(xs) {
  const list = xs || [];
  return {
    checking: list.filter(x => x.seed_check === "checking").length,
    failed: list.filter(x => x.seed_check === "error").length,
    reason: (list.find(x => x.seed_check === "error") || {}).seed_check_reason || "",
  };
}

/** Banner HTML for the seed-shape check; "" when every row already has its finished answer. */
function seedCheckNoteHtml(xs) {
  const p = seedCheckPending(xs);
  if (p.checking) {
    return `<div class="hint" role="status">Checking shapes: ${p.checking} saved config${p.checking === 1 ? "" : "s"} — names are shown now; the disabled marks fill in when the check finishes.</div>`;
  }
  if (p.failed) {
    return `<div class="alert warn" role="alert">The saved-config shape check failed: ${esc(p.reason || "unknown error")} <button type="button" class="btn" id="seed-check-retry">Retry</button></div>`;
  }
  return "";
}

/** Wire a seed banner: Retry starts a NEW check; while one runs, poll /api/seed-check until it
 *  ends, then clear the banner and call ``onDone`` (the page's own refresh) or say how to update.
 *  Polling stops silently when the host detached (the user navigated away). */
function wireSeedCheck(hostId, xs, onDone) {
  const host = document.getElementById(hostId);
  if (!host) return;
  const retry = document.getElementById("seed-check-retry");
  if (retry) retry.onclick = async () => {
    retry.disabled = true;
    try { await api("/api/configs?retry=1"); }
    catch (e) { retry.disabled = false; showToast("Could not retry: " + e.message, "error"); return; }
    host.innerHTML = `<div class="hint" role="status">Checking shapes again in one child process — names stay visible.</div>`;
    wireSeedCheck(hostId, [{ seed_check: "checking", seed_check_reason: "" }], onDone);
  };
  const p = seedCheckPending(xs);
  if (!p.checking) return;
  let ticks = 0;
  const tick = async () => {
    if (!host.isConnected || ticks++ > 400) return;     // detached, or ~10 min: stop quietly
    let st = null;
    try { st = await api("/api/seed-check"); } catch (e) { /* transient: keep polling */ }
    if (!host.isConnected) return;
    if (!st || !st.checking) {
      if (st && st.error) {                            // the retry crashed too: say so, re-arm Retry
        host.innerHTML = seedCheckNoteHtml([{ seed_check: "error", seed_check_reason: st.error }]);
        wireSeedCheck(hostId, [{ seed_check: "error", seed_check_reason: st.error }], onDone);
        return;
      }
      host.innerHTML = "";
      if (onDone) onDone();
      else host.innerHTML = `<div class="hint" role="status">Shape check finished — reload this page to update the disabled marks.</div>`;
      return;
    }
    setTimeout(tick, 1500);
  };
  setTimeout(tick, 1200);
}

// ── Routing ────────────────────────────────────────────────────────

// The view container is REPLACED on every navigation: a slow view that finishes after the user has
// moved on then writes into a detached element instead of painting over the current page.
let ROOT = document.getElementById("view-root");
const currentRoot = () => ROOT;
let disposeStudy = null;
async function studyRequest(path, options = {}) {
  const response = await fetch(path, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) { const error = new Error(data.error || "Study request failed"); error.status = response.status; throw error; }
  return data;
}
const studyQuery = root => root ? `?root=${encodeURIComponent(root)}` : "";
const studyApi = {
  listStudies: ({signal}) => studyRequest("/api/studies", {signal}),
  listStudyMonitor: ({limit = 50, cursor = 0, refresh = false, signal} = {}) => {
    const params = new URLSearchParams({limit: String(limit), cursor: String(cursor)});
    if (refresh) params.set("refresh", "1");
    return studyRequest(`/api/studies/monitor?${params}`, {signal});
  },
  createStudy: ({spec, key}, {signal}) => studyRequest("/api/studies", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({spec, idempotency_key:key}), signal}),
  getStudy: (id, {root, signal}) => studyRequest(`/api/studies/${encodeURIComponent(id)}${studyQuery(root)}`, {signal}),
  getStudyMonitor: (id, {root, signal}) => studyRequest(`/api/studies/${encodeURIComponent(id)}/monitor${studyQuery(root)}`, {signal}),
  getPanel: (id, phase, {root, signal}) => studyRequest(`/api/studies/${encodeURIComponent(id)}/${encodeURIComponent(phase)}${studyQuery(root)}`, {signal}),
  getArtifact: (id, artifact, {root, signal}) => studyRequest(`/api/studies/${encodeURIComponent(id)}/artifacts/${encodeURIComponent(artifact)}${studyQuery(root)}`, {signal}),
  // P1 observation bridge (Lane A contract).  Read-only GETs; a missing endpoint/file surfaces
  // as a normal request error with `status`, which the Results workspace renders as absence.
  getObservations: (id, {page = 1, pageSize = 50, sort = "best_j", root, signal} = {}) => {
    const params = new URLSearchParams({page: String(page), page_size: String(pageSize), sort: String(sort)});
    if (root) params.set("root", root);
    return studyRequest(`/api/studies/${encodeURIComponent(id)}/observations?${params}`, {signal});
  },
  getObservation: (id, solveId, {root, signal} = {}) => studyRequest(`/api/studies/${encodeURIComponent(id)}/observations/${encodeURIComponent(solveId)}${studyQuery(root)}`, {signal}),
  getObservationGeometry: (id, solveId, {tier = "screen", root, signal} = {}) => {
    const params = new URLSearchParams({tier: String(tier)});
    if (root) params.set("root", root);
    return studyRequest(`/api/studies/${encodeURIComponent(id)}/observations/${encodeURIComponent(solveId)}/geometry?${params}`, {signal});
  },
  getObservationAcoustics: (id, solveId, {tier = "screen", root, signal} = {}) => {
    const params = new URLSearchParams({tier: String(tier)});
    if (root) params.set("root", root);
    return studyRequest(`/api/studies/${encodeURIComponent(id)}/observations/${encodeURIComponent(solveId)}/acoustics?${params}`, {signal});
  },
  getObservationBalloon: (id, solveId, {tier = "screen", root, signal} = {}) => {
    const params = new URLSearchParams({tier: String(tier)});
    if (root) params.set("root", root);
    return studyRequest(`/api/studies/${encodeURIComponent(id)}/observations/${encodeURIComponent(solveId)}/balloon?${params}`, {signal});
  },
  action: (id, kind, payload, {root, signal}) => {
    const paths = {decision:"decision", revise:"revise", analyze:"jobs", propose:"jobs", diagnose:"jobs", solve_design:"jobs", package:"package", launch:"launch", cancel:"cancel", queue_study:"queue", create_child:"child"};
    if (!paths[kind]) throw new Error("This action is not available");
    const body = kind === "analyze" || kind === "propose" || kind === "diagnose" || kind === "solve_design" ? {...payload, kind} : {...payload};
    if (root) body.root = root;
    return studyRequest(`/api/studies/${encodeURIComponent(id)}/${paths[kind]}`, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(body), signal});
  },
};
const comparisonApi = {
  list: ({signal}) => studyRequest("/api/comparisons", {signal}),
  board: (name, {signal}) => studyRequest(`/api/comparisons/${encodeURIComponent(name)}`, {signal}),
};

// Study links carry an optional phase segment; a legacy or hand-typed link without one lands on
// Overview, and an old `?phase=` keeps working. Ids are opaque [A-Za-z0-9_-] tokens.
const STUDY_LINK_PHASES = new Set(["live", "overview", "data", "explain", "propose", "execute", "decide", "results", "horns", "explore"]);
function studyLinkHash(id, phase, query) {
  const params = new URLSearchParams(query || "");
  const wanted = phase || params.get("phase");
  params.delete("phase");
  const known = wanted && STUDY_LINK_PHASES.has(wanted) ? wanted : "overview";
  const rest = params.toString();
  return `#/bayes/study/${id}/${known}${rest ? `?${rest}` : ""}`;
}

const ROUTES = [
  { re: /^#\/$/,                        fn: () => { location.hash = "#/overview"; } },   // O1: Overview lands first
  { re: /^#\/home$/,                    fn: () => viewHome() },

  { re: /^#\/status$/,                  fn: () => viewStatus() },
  { re: /^#\/campaigns$/,               fn: () => viewCampaignsList() },
  { re: /^#\/campaign\/(.+)$/,          fn: m => viewCampaignDetail(m[1]) },
  { re: /^#\/runs(?:\?(.*))?$/,         query: true, fn: m => viewRunsList(m[1] || "") },
  { re: /^#\/run\/([^\/?#]+)\/verify\/compare(?:\?(.*))?$/, fn: m => viewVerify(ROOT, m[1], "compare", m[2] || ""), query: true },
  { re: /^#\/run\/([^\/?#]+)\/verify(?:\?(.*))?$/,         fn: m => viewVerify(ROOT, m[1], "table",   m[2] || ""), query: true },
  { re: /^#\/run\/(.+)\/3d$/,           fn: m => viewRun3D(m[1]) },
  { re: /^#\/run\/(.+)\/balloon(?:\?(.*))?$/, fn: m => viewBalloon(ROOT, m[1], "screen", m[2] || ""), query: true },     // W6: BL-style balloon
  { re: /^#\/run\/(.+)\/evolution$/,    fn: m => viewEvolution(ROOT, m[1]) },
  { re: /^#\/run\/(.+)\/umap$/,         fn: m => viewUmap(ROOT, m[1]) },
  { re: /^#\/run\/(.+)\/archive$/,      fn: m => viewRunArchive(m[1]) },
  { re: /^#\/run\/(.+)$/,               fn: m => viewRunDetail(m[1]) },
  // Bayes group (B-studies + method board). Old analysis routes redirect, keeping any suffix or query.
  { re: /^#\/analysis\/studies((?:\/[^?#]*)?(?:\?.*)?)$/, query: true, fn: m => { location.hash = "#/bayes/studies" + m[1]; } },
  { re: /^#\/analysis\/compare-methods(\?.*)?$/,      query: true, fn: m => { location.hash = "#/bayes/board" + (m[1] || ""); } },
  { re: /^#\/analysis\/study\/([^\/?#]+)(?:\/([^\/?#]+))?(?:\?(.*))?$/, query: true,
    fn: m => { location.hash = studyLinkHash(m[1], m[2], m[3]); } },
  // A bare study link ("#/bayes/study/<id>" from an old bookmark or a hand-typed URL) opens Overview.
  { re: /^#\/bayes\/study\/([^\/?#]+)(?:\?(.*))?$/, query: true,
    fn: m => { location.hash = studyLinkHash(m[1], null, m[2]); } },
  { re: /^#\/bayes\/studies$/,       fn: () => { disposeStudy = mountStudyList(ROOT, {api:studyApi, onCreated: s => { location.hash = `#/bayes/study/${encodeURIComponent(s.id)}/overview${s.root ? `?root=${encodeURIComponent(s.root)}` : ""}`; }}); } },
  { re: /^#\/bayes\/study\/([^\/?#]+)\/(results|horns|explore|learning|setup)(?:\?(.*))?$/, query: true, fn: m => { const query = m[3] || ""; const root = new URLSearchParams(query).get("root"); disposeStudy = mountStudyResults(ROOT, {studyId:decodeURIComponent(m[1]), tab:m[2], query, api:studyApi, rootId:root, onError:error => console.error("study results", error)}); } },
  { re: /^#\/bayes\/study\/([^\/?#]+)\/(live|overview|data|explain|propose|execute|decide)(?:\?(.*))?$/, query: true, fn: m => { const root = new URLSearchParams(m[3] || "").get("root"); const phase = m[2]; disposeStudy = mountStudy(ROOT, {studyId:decodeURIComponent(m[1]), phase, api:studyApi, rootId:root, drawCharts:drawStudyCharts, pollMs: phase === "live" ? 10000 : 5000, onError:error => console.error("study panel", error)}); } },
  { re: /^#\/bayes\/board$/,         fn: () => { disposeStudy = mountCompareMethods(ROOT, {api:comparisonApi}); } },
  { re: /^#\/overview(?:\?(.*))?$/,     query: true, fn: m => viewOverview(ROOT, m[1] || "") },
  { re: /^#\/analysis$/,                fn: () => viewAnalysis() },
  { re: /^#\/analysis\/([^\/?#]+)$/,    fn: m => viewAnalysis(m[1]) },
  { re: /^#\/elites$/,                  fn: () => viewElites() },
  { re: /^#\/explorer(?:\?(.*))?$/,      query: true, fn: m => viewExplorer(ROOT, m[1] || "") },
  { re: /^#\/compare$/,                 fn: () => viewCompare() },
  { re: /^#\/briefs$/,                  fn: () => viewBriefs() },
  { re: /^#\/compose$/,                 fn: () => viewCompose() },
  { re: /^#\/launch$/,                  fn: () => viewLaunch() },
  { re: /^#\/typologies$/,              fn: () => viewTypologies() },
  { re: /^#\/typology\/([^\/?#]+)$/,    fn: m => viewTypologySandbox(ROOT, m[1]) },
  { re: /^#\/glossary$/,                fn: () => viewGlossary() },
  // Horn + woofer system (read-only G0 views; hw.js)
  { re: /^#\/speakers$/,                 fn: () => viewSpeakers(ROOT) },
  { re: /^#\/speaker\/([^\/?#]+)(?:\?(.*))?$/, query: true, fn: m => viewSpeaker(ROOT, decodeURIComponent(m[1]), m[2] || "") },
  { re: /^#\/hw$/,                       fn: () => viewHwOverview(ROOT) },
  { re: /^#\/hw\/quick(?:\?(.*))?$/,    query: true, fn: m => viewHwQuick(ROOT, m[1] || "") },
  { re: /^#\/hw\/new(?:\?(.*))?$/,      query: true, fn: m => viewHwNew(ROOT, m[1] || "") },
  { re: /^#\/hw\/installed(?:\?(.*))?$/, query: true, fn: m => viewInstalled(ROOT, m[1] || "") },
  { re: /^#\/hw\/launch(?:\?(.*))?$/,   query: true, fn: m => viewHwLaunch(ROOT, m[1] || "") },
  { re: /^#\/hw\/discover(?:\?(.*))?$/, query: true, fn: m => viewHwDiscover(ROOT, m[1] || "") },
  { re: /^#\/hw\/compare(?:\?(.*))?$/,  query: true, fn: m => viewHwCompare(ROOT, m[1] || "") },
  { re: /^#\/hw\/case\/([^\/?#]+)\/([^\/?#]+)\/crossover(?:\?(.*))?$/, query: true,
    fn: m => viewHwDsp(ROOT, decodeURIComponent(m[1]), decodeURIComponent(m[2]), m[3] || "") },
  { re: /^#\/hw\/cases(?:\?(.*))?$/,     query: true, fn: m => viewHwCases(ROOT, m[1] || "") },
  { re: /^#\/hw\/screens(?:\?(.*))?$/,   query: true, fn: m => viewHwScreens(ROOT, m[1] || "") },
  { re: /^#\/hw\/screen\/([0-9a-f]{16})(?:\?(.*))?$/, query: true,
    fn: m => viewHwScreen(ROOT, m[1], m[2] || "") },
  { re: /^#\/hw\/case\/([^\/?#]+)\/([^\/?#]+)(?:\?(.*))?$/, query: true,
    fn: m => viewHwCase(ROOT, decodeURIComponent(m[1]) + "/" + decodeURIComponent(m[2]), m[3] || "") },
  { re: /^#\/hw\/readiness$/,          fn: () => viewHwReadiness(ROOT) },
];

function route() {
  if (disposeStudy) { disposeStudy(); disposeStudy = null; }
  // Guard the remove() beyond optional-chaining: headless guards/older shims can hand back
  // element-like objects without .remove(); browsers always have it, so behavior is identical.
  const _srcEl = document.getElementById("study-return-context");
  if (_srcEl && typeof _srcEl.remove === "function") _srcEl.remove();
  // Dispose any 3D scene: every init3d-tagged container carries [data-v3d] (the 3D page's
  // #view3d-wrap, the run page's inline viewer, the evolution player). Sweeping the marker — rather
  // than only the old #view3d-wrap id — kills every live renderer and rAF loop while its container
  // is still attached, so no WebGL context or animation loop outlives its view.
  document.querySelectorAll("[data-v3d]").forEach(el => { if (el._dispose3d) el._dispose3d(); });
  // Clear status timer if navigating away
  if (!location.hash.startsWith("#/status") && location.hash !== "" && location.hash !== "#/") {
    clearStatusTimer();
  }
  // The nav run-control pill: #view-root is replaced but the nav never is, so re-invoking it here
  // keeps wiring fresh on every route/theme-observer re-render; the sig-skip keeps an armed click
  // alive when nothing changed (stateless-idempotent; never tagged [data-v3d]).
  renderNavPill();

  const fresh = document.createElement("div");
  fresh.id = "view-root"; fresh.className = ROOT.className; fresh.setAttribute("role", "main");
  ROOT.replaceWith(fresh); ROOT = fresh;
  const hash = location.hash || "#/overview";   // owner O1: the live Overview is the landing page
  const path = hash.split("?")[0];
  if (path.startsWith("#/run/") && hash.includes("?")) {
    const params = new URLSearchParams(hash.split("?")[1]);
    const back = params.get("return") || "";
    const study = params.get("study") || "";
    const match = back.match(/^#\/(?:bayes|analysis)\/study\/([A-Za-z0-9_-]+)\/(live|overview|data|explain|propose|execute|decide)(?:\?.*)?$/);
    if (match && match[1] === study) {
      const link = document.createElement("a"); link.id = "study-return-context";
      link.href = back; link.textContent = "← Return to study";
      ROOT.before(link);
    }
  }
  for (const { re, fn, query } of ROUTES) {
    // Verify routes own their query string (design/sort/compare selection); every other route
    // matches the bare path so a stray ?param cannot leak into a captured run id.
    const m = (query ? hash : path).match(re);
    if (m) { updateNav(path); const done = fn(m); keepPlace(globalThis.history?.state?.y || 0, fresh, done); return done; }
  }
  ROOT.innerHTML = "";
  const p = document.createElement("p"); p.className = "muted";
  p.textContent = "Unknown view: " + hash;  // textContent: never inject URL as HTML
  ROOT.appendChild(p);
}

function updateNav(hash) {
  document.querySelectorAll("#app-nav ul li a").forEach(a => {
    const h = a.getAttribute("href");
    const isActive =
      (h === "#/overview" && (hash === "#/" || hash === "#/overview")) ||
      (h === "#/explorer" && hash === "#/explorer") ||
      (h === "#/home" && hash === "#/home") ||
      (h === "#/status" && hash === "#/status") ||
      (h === "#/campaigns" && (hash === "#/campaigns" || hash.startsWith("#/campaign/"))) ||
      (h === "#/runs" && (hash === "#/runs" || hash.startsWith("#/run/"))) ||
      (h === "#/analysis" && (hash === "#/analysis" || hash.startsWith("#/analysis/"))) ||
      (h === "#/bayes/studies" && (hash === "#/bayes/studies" || hash.startsWith("#/bayes/study/"))) ||
      (h === "#/bayes/board" && hash === "#/bayes/board") ||
      (h === "#/elites" && hash === "#/elites") ||
      (h === "#/compare" && hash === "#/compare") ||
      (h === "#/briefs" && hash === "#/briefs") ||
      (h === "#/compose" && hash === "#/compose") ||
      (h === "#/compose" && hash.split("?")[0] === "#/launch") ||   // one "New run" item covers both modes
      (h === "#/launch" && hash === "#/launch") ||
      (h === "#/typologies" && (hash === "#/typologies" || hash.startsWith("#/typology/"))) ||
      (h === "#/speakers" && (hash === "#/speakers" || hash.startsWith("#/speaker/"))) ||
      (h === "#/hw" && hash === "#/hw") ||
      (h === "#/hw/quick" && hash.startsWith("#/hw/quick")) ||
      (h === "#/hw/new" && (hash === "#/hw/new" || hash === "#/hw/launch")) ||
      (h === "#/hw/installed" && hash.startsWith("#/hw/installed")) ||
      (h === "#/hw/cases" && (hash === "#/hw/cases" || hash.startsWith("#/hw/case/") ||
                              hash.startsWith("#/hw/compare"))) ||
      (h === "#/hw/screens" && (hash === "#/hw/screens" || hash.startsWith("#/hw/screen/"))) ||
      (h === "#/hw/readiness" && hash === "#/hw/readiness") ||
      (h === "#/glossary" && hash === "#/glossary");
    a.classList.toggle("active", isActive);
    if (isActive) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
}

window.addEventListener("hashchange", route);

// ── Back and Forward return to the same spot ───────────────────────
// The place is kept in the browser's own history entry. A page opened by a link is a new entry without one, so it
// starts at its top.
let _savePlace = 0;
window.addEventListener("scroll", () => {
  clearTimeout(_savePlace);
  const page = location.href, y = Math.round(window.scrollY);      // a link clicked right after scrolling is already another page
  _savePlace = setTimeout(() => { if (location.href === page) history.replaceState({ ...history.state, y }, ""); }, 120);
}, { passive: true });

/** Scroll `view` to `y`. Views fill in stages and push each other down, so the place is set again while the page
 *  settles, unless the reader takes over. */
function keepPlace(y, view, done) {
  window.scrollTo?.(0, y);
  if (!y) return;
  const stop = new AbortController();
  for (const type of ["wheel", "touchstart", "pointerdown", "keydown"])
    window.addEventListener(type, () => stop.abort(), { passive: true, signal: stop.signal });
  const again = () => { if (!stop.signal.aborted && view.isConnected) window.scrollTo(0, y); };
  Promise.resolve(done).then(again, again).then(() => {
    for (const ms of [250, 700, 1600]) setTimeout(again, ms);
    setTimeout(() => stop.abort(), 1700);
  });
}

// ── Shared helpers ─────────────────────────────────────────────────

function skel(msg = "") {
  ROOT.innerHTML = `<div class="stack skeleton" style="gap:18px;opacity:0.6">
    <div class="skeleton-block" style="height:2.2rem;width:min(260px,60%)"></div>
    <div class="skeleton-block" style="height:1rem;width:min(400px,80%)"></div>
    <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:var(--rule);border:1px solid var(--rule);border-radius:6px;overflow:hidden">
      ${[0,0,0,0].map(()=>`<div class="skeleton-block" style="height:64px"></div>`).join("")}
    </div>
    <div class="skeleton-block" style="height:180px"></div>
    ${msg ? `<p class="muted" style="opacity:0.5;font-size:0.82rem">${esc(msg)}</p>` : ""}
  </div>`;
}

function errBanner(msg) {
  return `<div class="alert error" role="alert"><b>Error:</b> ${esc(msg)}</div>`;
}

/** "40 % better" / "3 % worse" / "–": score change from the starting design (lower score = better).
 *  A start that failed (1000 penalty) has no meaningful percentage. */
const CMP_LABEL = {
  bw_h_deg: "Beamwidth, horizontal", bw_v_deg: "Beamwidth, vertical", di_db: "Directivity index",
  on_axis_db: "On-axis response", ripple_h_db: "Polar ripple, horizontal", ripple_v_db: "Polar ripple, vertical",
};

function betterPct(seed, best) {
  if (best == null || !seed || seed >= 900) return "–";
  const p = (1 - best / seed) * 100;
  if (Math.abs(p) < 0.05) return "no change";
  return `${Math.abs(p).toFixed(0)} % ${p > 0 ? "better" : "worse"}`;
}

/** Runs-table "solves" cell: evaluations done, the run's recorded budget and what is left.
 *  `n` counts every row of the run; a run past its budget shows no remainder.  A run with no
 *  recorded budget shows only the honest count — never an invented target. */
function solvesProgressHtml(r) {
  const done = Number(r && r.n) || 0;
  const budget = Number(r && r.budget);
  if (!(isFinite(budget) && budget > 0)) return `${done.toLocaleString()} eval${done === 1 ? "" : "s"}`;
  const line = `${done.toLocaleString()} / ${budget.toLocaleString()}`, left = (budget - done).toLocaleString();
  return done > budget ? `<span title="over budget: a resumed run keeps every earlier evaluation">${line}</span>`
    : done === budget ? line
    : `${line} · <span class="muted" title="${left} remaining of the recorded budget">${left} left</span>`;
}

/** Brief, non-blocking message in the corner (replaces alert()). */
function showToast(msg, kind = "info") {
  let box = document.getElementById("toasts");
  if (!box) { box = document.createElement("div"); box.id = "toasts"; box.setAttribute("aria-live", "polite"); document.body.appendChild(box); }
  const t = document.createElement("div"); t.className = "toast " + kind; t.textContent = msg;
  box.appendChild(t); setTimeout(() => t.remove(), kind === "error" ? 9000 : 4500);
}

function pill(text, cls) {
  return `<span class="pill ${cls}">${esc(text)}</span>`;
}

function timeSince(iso) {
  if (!iso) return "–";
  const s = Math.round((Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 60) return `${s}s ago`;
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  return `${Math.floor(s / 86400)}d ago`;
}

function fmtDur(ms) {
  if (!isFinite(ms) || ms < 0) return "–";
  if (ms < 60000) return `${Math.round(ms / 1000)}s`;
  if (ms < 3600000) return `${(ms / 60000).toFixed(1)}m`;
  if (ms < 86400000) return `${(ms / 3600000).toFixed(1)}h`;
  return `${(ms / 86400000).toFixed(1)}d`;
}

/** Session-aware accounting for a live run: a resumed run's budget belongs to the CURRENT
 *  invocation (run.json 'resumes'), while `n` stays the lifetime row count. Falls back to the
 *  lifetime-vs-budget rendering when the server predates the `session` block. */
function sessionAccounting(cur) {
  const ses = (cur && cur.session) || { n: cur && cur.n, budget: cur && cur.budget, resumed: false, n_resumes: 0 };
  ses.n = ses.n || 0;
  return ses;
}

/** The queue the GUI should show: the server now ranks queue logs by mtime (`queues`), with the
 *  compat `queue_log` key already pointing at the newest — prefer `queues[0]`, fall back clean. */
function newestQueue(data) {
  return (data && data.queues && data.queues[0]) || (data && data.queue_log) || {};
}

/** Both lanes' queues: the newest-by-mtime log first; a segmented selector switches the timeline
 *  across the newest few (the server ships 5) so any past night stays one click away. */
let _statusQueueSel = 0;
function queuesBlockHtml(data, withTail = false, sel = 0) {
  const list = (data.queues && data.queues.length)
    ? data.queues.slice(0, 5)
    : [data.queue_log].filter(Boolean);
  if (!list.length) return "";
  const idx = Math.min(Math.max(0, sel), list.length - 1);
  const q = list[idx];
  const tabs = list.length > 1
    ? `<div class="btn-row" style="margin-bottom:8px;flex-wrap:wrap;gap:6px">${list.map((qq, i) =>
        `<button class="btn queue-tab ${i === idx ? "primary" : ""}" data-i="${i}" style="font-size:0.72rem;padding:3px 8px">${esc(String(qq.name || "").replace(/^queue_/, "").replace(/\.log$/, ""))}</button>`).join("")}</div>`
    : "";
  const card = `<div class="card" style="min-width:0">
      <div class="eyebrow" style="margin-bottom:10px">Queue — ${esc(q.name || "")}</div>
      <div class="timeline">${queueTimelineHtml(q.steps || [])}</div>
      ${withTail && (q.tail || []).length ? `<div class="log-tail" id="queue-tail" aria-label="queue log">${esc(q.tail.join("\n"))}</div>` : ""}
    </div>`;
  return `${tabs}${card}`;
}

/** Wire the queue-tab buttons inside `container` (re-entrant: each re-render rewires). The Status
 *  page remembers its selection across polls via _statusQueueSel. */
function wireQueueTabs(container, data) {
  if (!container) return;
  container.querySelectorAll(".queue-tab").forEach(b => b.onclick = () => {
    const i = Number(b.dataset.i);
    if (container.id === "st-queues") _statusQueueSel = i;
    container.innerHTML = queuesBlockHtml(data, container.id === "st-queues", i);
    wireQueueTabs(container, data);
  });
}

/** Live solver hosts, labelled per lane ("GPU x · CPU y · z stale"); pre-lane servers show the
 *  raw julia process count. */
function hostsLabel(data) {
  const h = data && data.hosts;
  if (!h) return String((data && data.julia_procs) ?? "–");
  const parts = [`GPU ${h.gpu ?? 0}`, `CPU ${h.cpu ?? 0}`];
  if (h.stale) parts.push(`${h.stale} stale`);
  return parts.join(" · ");
}

function failurePills(obj) {
  return Object.entries(obj || {})
    .filter(([, v]) => v > 0)
    .map(([k, v]) => `<span class="pill bad">${esc(v + "× " + k.replace(/_/g, " "))}</span>`)
    .join(" ") || pill("none", "good");
}

function dimStr(dims) {
  if (!dims) return "–";
  return `${fmtMm(dims.mouth_w_mm)} × ${fmtMm(dims.mouth_h_mm)} × ${fmtMm(dims.depth_mm)}`;
}

// ── View HOME ──────────────────────────────────────────────────────

// /api/leaders takes ~18 s on the real data set; it must never hold up the first paint. Every
// Home render takes a new epoch and a late leaderboard response only paints if its epoch is
// still current (a newer render, or a different ROOT after navigation, supersedes it).
let _homeEpoch = 0;

/** The leading family of every brief, newest work first. Extracted so the slow /api/leaders response can
 *  repaint just this region (#home-leaders) after the rest of the page has painted. */
function homeLeadersHtml(leaders, pending = false) {
  if (pending) return `<p class="muted">Loading leaderboard…</p>`;
  if (!leaders || !leaders.length) return `<p class="muted">No scored campaigns yet. Start one from <a href="#/compose">New run</a>.</p>`;
  const { shown, hidden } = homeLeadersFilter(leaders, _homeShowAllBriefs);
  const rows = shown.slice().sort((x, y) => String(y.last_activity || "").localeCompare(String(x.last_activity || ""))).map(l => {
    // Two separate facts: how the family ranking was decided (campaign tier), and whether the leading
    // design has been re-solved at verify resolution.
    const race = l.tier !== "compare" ? "one pass each" : l.clearly_ahead ? `<span class="good-text">clearly ahead</span>` : `<span class="warn-text">too close to call</span>`;
    const lead = l.n_families > 1 ? `${race} <span class="muted">of ${esc(l.n_families)}</span>` : `<span class="muted">only one tried</span>`;
    const family = l.best_run_id ? `<a href="#/run/${esc(l.best_run_id)}">${esc(l.family)}</a>` : esc(l.family);
    return `<tr><td class="cut" title="${esc(l.brief)}">${midCutHtml(l.brief, 18)}</td><td class="cut" title="${esc(l.family)}">${family}</td>
      <td>${holdPlaneHtml(l.hold, "h", { letter: false })}</td><td>${holdPlaneHtml(l.hold, "v", { letter: false })}</td>
      <td class="r"><b>${fmt(l.median_j)}</b></td><td class="r">${esc(l.dims ? dimStr(l.dims).replaceAll(" mm", "") : "–")}</td>
      <td>${l.verified ? `<span class="good-text">verified</span>` : `<span class="muted">not yet</span>`}</td><td>${lead}</td>
      <td class="cut muted" title="${esc(l.runner_up || "")}">${l.runner_up ? `${esc(l.runner_up)} (+${fmt(l.gap)})` : "–"}</td>
      <td class="muted">${l.last_activity ? esc(String(l.last_activity).slice(0, 10)) : "–"}</td></tr>`;
  }).join("");
  const more = hidden ? `${hidden} older brief${hidden === 1 ? "" : "s"} hidden (no activity in ${HOME_RECENT_DAYS} days). <a href="#" id="home-show-all-briefs">Show all briefs</a>`
    : _homeShowAllBriefs ? `<a href="#" id="home-show-recent-briefs">Show recent briefs only</a>` : "";
  return `<p class="muted" style="font-size:0.82rem">The family with the lowest median score in each brief's latest campaign of its strongest tier. Scores compare within one brief only. ${more}</p>
    <div class="tbl-wrap"><table class="home-leaders"><thead><tr><th>Brief</th><th>Leading family</th><th>${tip("held_angle", "H held")}</th><th>${tip("held_angle", "V held")}</th><th class="r">Score</th><th class="r">W × H × D mm</th>
      <th>Verified</th><th>Lead</th><th>Next family</th><th>Last run</th></tr></thead><tbody>${rows}</tbody></table></div>`;
}

/** Pure: the run page's Verification card from a /api/verify report (plan §3.1). States:
 *  redirect (a linked verify run) · standalone · pairs with verified rows · none yet. The copyable
 *  command uses the exact run id; nothing here is invented — missing numbers render "–". */
function verificationCardHtml(rep, runId) {
  const cmd = `hornlab-search verify --run "runs/${runId}" --top 5`;
  const open = `<a class="btn primary" href="#/run/${esc(runId)}/verify">Open verify view →</a>`;
  if (!rep) return "";
  const line = (html, cls = "") => `<div class="card run-next${cls}" role="note">${html}</div>`;
  if (rep.kind === "redirect") {
    const parent = rep.redirect_to
      ? `<a class="btn primary" href="#/run/${esc(rep.redirect_to)}/verify">Open the parent's verify view →</a> <a class="btn" href="#/run/${esc(rep.redirect_to)}">Parent run →</a>`
      : `<span class="muted">Its parent run is not in this runs folder (moved or deleted).</span>`;
    return line(`<b>This is a verification run.</b> It re-solved designs from another run at higher resolution; its rows are not a search, so search-history panels below do not apply. ${parent}`);
  }
  if (rep.kind === "standalone")
    return line(`<b>Single-design verification.</b> One design solved at verify resolution (verify J ${fmt((rep.summary || {}).best_verify_j)}); there is no screen run to compare it against. ${open}`);
  const s = rep.summary || {};
  const n = s.n_verified || 0;
  if (rep.kind === "none" || !n)
    return line(`<b>Not verified yet.</b> Screen scores usually flatter a horn. Re-solve the best ones before you print: <code class="mono">${esc(cmd)}</code> <button type="button" class="btn-sm" data-copy="${esc(cmd)}">Copy</button>`);
  const rank = s.screen1_verify_rank != null ? `screen #1 is verify #${s.screen1_verify_rank}` : "";
  const bias = s.bias_median_pct != null ? `screen scores were ${fmt(Math.abs(s.bias_median_pct), 1)}% ${s.bias_median_pct >= 0 ? "optimistic" : "pessimistic"} (median)` : "";
  const facts = [`<b>${n} design${n === 1 ? "" : "s"} verified</b>`, s.n_failed ? `${s.n_failed} failed` : "",
    `best verify J ${fmt(s.best_verify_j)}${s.best_verify_hash ? ` (${esc(String(s.best_verify_hash).slice(0, 12))})` : ""}`, rank, bias]
    .filter(Boolean).join(" · ");
  const warn = rep.comparable === false ? `<span class="warn-text">Screen and verify were scored differently (${esc(rep.comparable_reason || "different settings")}), so no ranking across them.</span>` : "";
  return line(`<span>${facts}. Pick a design to print from the verified ones, not from the screen score.</span>${warn}${open}`);
}

const HOME_RECENT_DAYS = 31;   // owner decision 2026-11-12: 31 days (was 14); every brief on the real tree is active within 30 days, so this hides nothing there
let _homeShowAllBriefs = false;

/** Pure: split leaderboard rows into those shown (activity within HOME_RECENT_DAYS, or all when
 *  showAll) and a hidden count. Rows without a timestamp stay visible (never hide on missing data). */
function homeLeadersFilter(leaders, showAll, now = Date.now()) {
  const list = Array.isArray(leaders) ? leaders : [];
  if (showAll) return { shown: list, hidden: 0 };
  const cutoff = now - HOME_RECENT_DAYS * 86400000;
  const shown = list.filter(l => {
    const t = l.last_activity ? new Date(l.last_activity).getTime() : NaN;
    return !isFinite(t) || t >= cutoff;
  });
  return { shown, hidden: list.length - shown.length };
}

/** Paint the slow leaderboard into an already-rendered Home. Dropped when a newer Home render
 *  has started (epoch) or the user navigated away (ROOT identity changed). */
async function patchHomeLeaders(ROOT, myEpoch) {
  let leaders = null, error = null;
  try {
    leaders = await api("/api/leaders");
  } catch (e) {
    error = e;
  }
  if (myEpoch !== _homeEpoch || ROOT !== currentRoot()) return;
  const box = ROOT.querySelector("#home-leaders");
  if (!box) return;
  if (error) {
    box.innerHTML = `<p class="muted">Leaderboard unavailable — ${esc(error.message || String(error))}</p>`;
    return;
  }
  const list = Array.isArray(leaders) ? leaders : [];
  const paint = () => {
    box.innerHTML = homeLeadersHtml(list);
    const toggle = (id, v) => {
      const a = box.querySelector(id);
      if (a) a.onclick = (ev) => { ev.preventDefault(); _homeShowAllBriefs = v; paint(); };
    };
    toggle("#home-show-all-briefs", true);
    toggle("#home-show-recent-briefs", false);
  };
  paint();
}

async function viewHome() {
  const ROOT = currentRoot();     // this view's own container (see route())
  const myEpoch = ++_homeEpoch;  // this render supersedes any pending leaderboard paint
  skel("Loading dashboard…");
  let statusData, campaigns, runs;
  try {
    [statusData, campaigns, runs] = await Promise.all([
      api("/api/status"),
      api("/api/campaigns").catch(() => []),
      api("/api/runs").catch(() => []),
    ]);
  } catch (e) {
    ROOT.innerHTML = errBanner("Could not load home: " + e.message);
    return;
  }
  if (myEpoch !== _homeEpoch || ROOT !== currentRoot()) return;

  const cur = statusData.current;
  const lock = statusData.gpu_lock;

  // GPU / running card — session-aware: a resumed run's budget covers THIS invocation only
  let gpuCard;
  if (cur && lock && lock.alive) {
    const ses = sessionAccounting(cur);
    const budget = ses.budget || 0;
    const pct = budget ? Math.min(100, Math.round((ses.n / budget) * 100)) : 100;
    const over = !!(budget && ses.n > budget);
    const budgetCls = over ? "bad" : pct >= 90 ? "warn" : "";
    const failS = cur.failures_session != null ? cur.failures_session
      : Object.values(cur.failures || {}).reduce((a, v) => a + v, 0);
    const barCls = over ? "bad" : failS / Math.max(ses.n, 1) > 0.3 ? "warn" : "";
    const eta = cur.eta_min != null ? `~${Math.round(cur.eta_min)} min left` : "";
    const rate = cur.rate_per_h != null ? `${cur.rate_per_h.toFixed(0)}/h` : "";
    const sesHtml = budget
      ? `<b class="${budgetCls}">${ses.n} / ${budget} this session (${pct}%)${over ? " over budget" : ""}</b>`
      : `${cur.n.toLocaleString()} rows`;
    const sesSub = ses.resumed ? `resumed ×${ses.n_resumes} · ${cur.n.toLocaleString()} rows lifetime` : "";
    gpuCard = `<div class="card status-card running-card">
      <div class="label">▶ Running: ${esc(cur.name || cur.id)}</div>
      <div style="margin:6px 0">
        <div class="progress-wrap"><div class="progress-bar ${barCls}" style="width:${pct}%"></div></div>
        <div style="display:flex;justify-content:space-between;margin-top:4px;font-size:0.8rem;color:var(--muted)">
          <span>${sesHtml}${sesSub ? ` · ${esc(sesSub)}` : ""}</span>
          <span>${eta}</span>
        </div>
      </div>
      <div class="kpis" style="margin-top:4px">
        <div class="kpi"><span>Best score</span><b>${fmt(cur.best_j)}</b></div>
        <div class="kpi"><span>Started score</span><b>${fmt(cur.seed_j && cur.seed_j < 900 ? cur.seed_j : null)}</b></div>
        <div class="kpi"><span>Rate (session)</span><b>${rate || "–"}</b></div>
        <div class="kpi"><span>Failures${cur.failures_session != null ? " (session)" : ""}</span><b title="${esc(Object.values(cur.failures || {}).reduce((a, v) => a + v, 0))} lifetime">${failS}</b></div>
      </div>
      <div class="btn-row" style="margin-top:8px">
        <a class="btn primary" href="#/run/${esc(cur.id)}">Open run →</a>
        <a class="btn" href="#/status">Status</a>
      </div>
    </div>`;
  } else {
    gpuCard = "";          // idle: the menu's lane lines already say so on every page
  }

  // CPU second lane card (2026-11-12): same running-card treatment as the GPU lane, from the
  // additive cpu_current block (or the older cpu_job/cpu_lock shape). Sits right after the GPU
  // card so the two running lanes read as a pair.
  const cpuCard = cpuRunningCardHtml(statusData);

  // Best horn per brief: from /api/leaders (latest campaign of the strongest tier per brief, ranked by
  // median score; never from raw runs, which include superseded and out-of-envelope designs).
  // leaders arrive after first paint: #home-leaders is patched in place by patchHomeLeaders().
  const bestBriefHtml = homeLeadersHtml([], true);

  const guideHtml = `<details class="card guide" id="guide">
    <summary><b>How to use this</b> <span class="muted">— four steps from a target to a printable horn</span></summary>
    <ol class="guide-steps">
      <li><b>Pick a brief</b> (<a href="#/briefs">Briefs</a>): the target coverage, frequency band and maximum size. Save a copy to change it.</li>
      <li><b>Choose horn families</b> (<a href="#/typologies">Typologies</a>): classical horns, hybrids and mesher families. Families that cannot meet the brief are greyed out.</li>
      <li><b>Run a search</b> (<a href="#/launch">Launch</a>): start with <i>dry-run</i> (checks the shapes mesh, seconds), then <i>screen</i> (minutes per family). Only one GPU job runs at a time.</li>
      <li><b>Read the results</b> (<a href="#/campaigns">Campaigns</a> → a family → its run): beamwidth and directivity against the target, the horn's size and cross-section, the time-lapse of the search, then <i>Export STEP for CAD</i>.</li>
    </ol>
    <p class="muted" style="margin:6px 0 0">Lower score = closer to the brief. Hover any underlined label for what it means, or open the <a href="#/glossary">Glossary</a>.</p>
  </details>`;

  ROOT.innerHTML = `<div class="stack" style="gap:14px">
    <div class="page-head"><h2>Best per brief</h2><span class="sp"></span>
      <a class="btn" href="#/campaigns">Campaigns</a><a class="btn" href="#/briefs">Briefs</a><a class="btn primary" href="#/launch">New run →</a></div>
    <div class="home-lane-cards">${gpuCard}${cpuCard}</div>
    <div id="home-lanes"></div>
    ${nightRunningCardHtml(statusData)}
    <div id="home-leaders">${bestBriefHtml}</div>
    ${queuesBlockHtml(statusData)}
    ${guideHtml}
  </div>`;

  // The first paint is done; the slow leaderboard (/api/leaders) fills in later, in place.
  patchHomeLeaders(ROOT, myEpoch);
  // E.2 lanes panel: cheap, but it is patched in AFTER the first paint (same pattern as the
  // leaderboard) so the first-paint Promise.all stays at exactly status + campaigns + runs.
  patchHomeLanes(ROOT, myEpoch);
}

/** Paint the E.2 solve-lane panel into an already-rendered Home; dropped when a newer Home
 *  render has started (epoch) or the user navigated away (ROOT identity changed). Dropped
 *  silently when /api/lanes 404s (an older server) — the panel is optional. */
async function patchHomeLanes(ROOT, myEpoch) {
  let lanes;
  try {
    lanes = await api("/api/lanes");
  } catch {
    return;
  }
  if (myEpoch !== _homeEpoch || ROOT !== currentRoot()) return;
  const box = ROOT.querySelector("#home-lanes");
  const busy = lanes && (lanes.alert || (lanes.lanes || []).some(l => l.lock || l.job));
  if (box && busy) box.innerHTML = lanesPanelHtml(lanes);
}

// ── View 1: Status ─────────────────────────────────────────────────

let _statusTimer = null;
let _statusRendered = false;

function clearStatusTimer() {
  if (_statusTimer) { clearInterval(_statusTimer); _statusTimer = null; }
  _statusRendered = false;
}

async function viewStatus() {
  const ROOT = currentRoot();     // this view's own container (see route())
  if (!_statusRendered) skel("Loading status…");
  let data, jobs;
  try {
    [data, jobs] = await Promise.all([
      api("/api/status"),
      api("/api/jobs").catch(() => []),   // the stop affordance correlates the GUI's own jobs
    ]);
  } catch (e) {
    if (!_statusRendered) ROOT.innerHTML = errBanner("Could not load status: " + e.message);
    return;
  }

  if (!_statusRendered) {
    if (ROOT !== currentRoot()) return;   // the user navigated away while this loaded
  renderStatus(data, jobs);
    _statusRendered = true;
  } else {
    updateStatusInPlace(data, jobs);
  }

  if (!_statusTimer) {
    _statusTimer = setInterval(() => {
      const h = location.hash;
      if (h !== "#/status" && h !== "" && h !== "#/") { clearStatusTimer(); return; }
      if (document.hidden) return;
      viewStatus();
    }, 10000);
  }
}

function renderStatus(data, jobs = []) {
  const lock = data.gpu_lock;
  const disk = data.disk || {};
  const cur = data.current;
  const aff = stopAffordanceFor(jobs, lock);

  ROOT.innerHTML = `
    <div class="stack" style="gap:24px">
      <div>
        <div class="eyebrow">System</div>
        <h2>Status</h2>
      </div>
      <div class="status-grid" id="st-cards">
        <div id="st-lock">${lockCardHtml(lock)}</div>
        <div id="st-cpu" class="status-card">${cpuLaneCardHtml(data)}</div>
        <div class="status-card">
          <div class="label">${tip("dims", "VRAM used")}</div>
          <div class="value num" id="st-vram">${data.vram_mib != null ? data.vram_mib.toFixed(0) : "–"} <small style="font-size:1rem">MiB</small></div>
        </div>
        <div class="status-card">
          <div class="label">${tip("julia", "Solver hosts")}</div>
          <div class="value num" id="st-julia" style="font-size:1.15rem" title="Live BEAT worker hosts per lane, plus stale registry entries">${esc(hostsLabel(data))}</div>
        </div>
        <div class="status-card">
          <div class="label">Disk free</div>
          <div class="value num" id="st-disk-val">${disk.free_gb != null ? disk.free_gb.toFixed(1) : "–"} <small style="font-size:1rem">GB</small></div>
          <div class="sub" id="st-disk-sub">${disk.total_gb != null ? disk.total_gb.toFixed(0) + " GB total · " + (100 - disk.free_gb / disk.total_gb * 100).toFixed(0) + "% used" : ""}</div>
        </div>
      </div>
      <div id="st-night">${nightRunningCardHtml(data)}</div>
      <div id="st-current-card">${currentRunCard(cur, aff)}</div>
      <div id="st-cpu-current-card">${cpuRunningCardHtml(data)}</div>
      <div class="btn-row">
        <button id="btn-refresh">↻ Refresh</button>
        <button id="btn-gpuclean" class="danger" ${lock && lock.alive ? "disabled title='A live job holds the GPU lock'" : ""}>gpu-clean</button>
      </div>
      <div class="stack" style="gap:8px" id="st-queues">${queuesBlockHtml(data, true, _statusQueueSel)}</div>
    </div>`;

  document.getElementById("btn-refresh").onclick = () => { _statusRendered = false; viewStatus(); };
  wireStopButton(aff);
  wireQueueTabs(document.getElementById("st-queues"), data);
  pillFeed(data, jobs);   // the nav pill shares this poll's look (no extra fetch on this view)
  document.getElementById("btn-gpuclean").onclick = async () => {
    if (!confirm("Run gpu-clean? This kills stale Julia/BEAT processes.")) return;
    const r = await post("/api/gpu-clean", {});
    if (r.error) showToast(r.error, "error");
    else showToast("gpu-clean: " + (r.text || "done").trim().split(String.fromCharCode(10)).slice(-1)[0], "good");
    _statusRendered = false;
    viewStatus();
  };
}

function lockCardHtml(lock) {
  if (lock) {
    const ago = timeSince(lock.start_time);
    const alivePill = lock.alive ? pill("alive", "good") : pill("stale", "warn");
    return `<div class="status-card gpu-lock-card" aria-label="GPU lock">
      <div class="label">${tip("lock", "GPU lock")}</div>
      <div class="value">${esc(lock.user || "–")}</div>
      <div class="sub" title="${esc(lock.command)}" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:30ch">${esc(lock.command || "–")}</div>
      <div class="sub">PID ${esc(lock.pid)} · started ${esc(ago)} ${alivePill}</div>
    </div>`;
  }
  return `<div class="status-card gpu-idle-card" aria-label="GPU lock">
    <div class="label">${tip("lock", "GPU lock")}</div>
    <div class="value good-text">Free</div>
  </div>`;
}

/** The stop-run affordance for the Status page (pure): JobManager only tracks GUI-started jobs, so
 *  the GUI's honest correlation is by job ownership. One GPU job at a time makes "a GUI-started GPU
 *  job is running" unambiguous — that job IS the current run, labelled with its kind + argv tail.
 *  A lock held with NO GUI GPU job = a run started outside the GUI (terminal): never a button.
 *  Nothing running => idle => nothing rendered (absence is honest).
 *  Returns {state: "gui-cancel"|"external"|"idle", job?, note?, lock?}. */
function stopAffordanceFor(jobs, lock) {
  const list = Array.isArray(jobs) ? jobs : [];
  const runningGpu = list.filter(j => j && j.status === "running" && j.gpu === true);
  if (runningGpu.length) {
    const j = runningGpu[runningGpu.length - 1];   // the newest one owns the GPU (one GPU at a time)
    return { state: "gui-cancel", job: j,
             note: runningGpu.length > 1 ? `${runningGpu.length} GUI GPU jobs are running — the newest one owns the GPU lock` : "" };
  }
  const l = (lock && typeof lock === "object") ? lock : null;
  if (l && l.alive) return { state: "external", lock: l };
  return { state: "idle" };
}

/** One stop-region state as HTML (pure): gui-cancel => the danger Stop button + what it targets;
 *  external => the danger Kill run button (owner 2026-10-25: the GUI MAY kill the externally-
 *  started run that holds OUR gpu lock — the lock file records exactly which pid holds it, so the
 *  kill is pid-targeted + gpu-clean, never arbitrary); idle => nothing. */
function stopRegionHtml(aff) {
  if (!aff || aff.state === "idle") return "";
  if (aff.state === "external") {
    const l = aff.lock || {};
    const pid = l.pid != null ? l.pid : "?";
    return `<div style="margin-top:8px">
      <div class="btn-row" style="flex-wrap:wrap;gap:8px;align-items:center">
        <button class="btn danger" id="btn-kill-run" title="Kills the externally-started run that holds our GPU lock: pid ${esc(pid)} with its child tree, then a gpu-clean pass">Kill GPU run</button>
        <span class="mono muted" style="font-size:0.75rem">external run · pid ${esc(pid)}</span>
      </div>
      <div class="hint" id="st-kill-msg" role="status" style="margin:4px 0 0"></div>
    </div>`;
  }
  const j = aff.job || {};
  const tail = String(Array.isArray(j.argv) ? j.argv.slice(1).join(" ") : "").slice(0, 90);
  return `<div style="margin-top:8px">
    <div class="btn-row" style="flex-wrap:wrap;gap:8px;align-items:center">
      <button class="btn danger" id="btn-stop-run" title="Stops the run: the job's process tree is killed and a gpu-clean pass runs after GPU jobs">Stop run</button>
      <span class="mono muted" style="font-size:0.75rem" id="st-stop-what">GUI job ${esc(j.id || "")} · ${esc(j.kind || "")}${tail ? " · " + esc(tail) : ""}</span>
    </div>
    ${aff.note ? `<div class="hint" style="margin:4px 0 0">${esc(aff.note)}</div>` : ""}
    <div class="hint" id="st-stop-msg" role="status" style="margin:4px 0 0"></div>
  </div>`;
}

/** Shared two-step arm for dangerous one-liner buttons (no confirm() dialogs): click 1 arms — the
 *  button reads opts.armLabel, opts.armedMsgHtml (HTML) states what the second click does, and the
 *  arm clears itself after 5 s; click 2 restores the face label and runs opts.fire(btn, msgEl). The
 *  message element is looked up by id at click time, so re-renders may replace it. Shared by the
 *  Status stop button, the nav pill's stop and the nav pill's resume. */
function wireTwoStepArm(btn, msgId, opts) {
  if (!btn) return;
  const face = btn.textContent;
  let armed = false, timer = null;
  const msg = () => (typeof msgId === "string" ? document.getElementById(msgId) : msgId);
  const disarm = () => {
    armed = false;
    if (timer) { clearTimeout(timer); timer = null; }
    if (btn.isConnected) {
      btn.textContent = face;
      btn.removeAttribute("aria-pressed");
      const m = msg();
      if (m) m.innerHTML = "";
    }
  };
  btn.onclick = async () => {
    if (!armed) {
      armed = true;
      btn.textContent = opts.armLabel;
      btn.setAttribute("aria-pressed", "true");
      const m = msg();
      if (m) m.innerHTML = opts.armedMsgHtml || "";
      if (opts.onArm) opts.onArm(m);
      timer = setTimeout(disarm, 5000);
      return;
    }
    if (timer) { clearTimeout(timer); timer = null; }
    armed = false;
    btn.textContent = face;
    btn.removeAttribute("aria-pressed");
    await opts.fire(btn, msg());
  };
}

/** Two-step arm for the Status Stop button (no confirm() dialogs): the first click arms ("Confirm
 *  stop", auto-disarms after 5 s), the second sends the cancel and shows the honest post-action
 *  status. Called on every status render/refresh — the current state always comes from the last
 *  poll. */
function wireStopButton(aff) {
  const btn = document.getElementById("btn-stop-run");
  if (btn && aff && aff.state === "gui-cancel" && aff.job) {
    wireTwoStepArm(btn, "st-stop-msg", {
      armLabel: "Confirm stop",
      armedMsgHtml: `<span class="warn-text">click again to confirm — the job's process tree is killed and a gpu-clean pass runs</span>`,
      fire: async (b, m) => {
        b.disabled = true;
        if (m) m.textContent = "stop requested — the run dir records the stop; wait for the job to exit + a gpu-clean pass";
        const r = await post("/api/job/" + aff.job.id + "/cancel", {});
        if (r && r.error && m) m.innerHTML = `<span class="warn-text">${esc(r.error)}</span>`;
        else showToast("Stop requested — the job is killed and a gpu-clean pass runs after GPU jobs.", "info");
      }
    });
    return;
  }
  // External state (owner 2026-10-25): the run holding our GPU lock was NOT started by the GUI —
  // the kill targets exactly the pid the lock file records (+ its child tree), then gpu-clean.
  const kill = document.getElementById("btn-kill-run");
  const lock = aff && aff.state === "external" ? aff.lock : null;
  if (kill && lock) {
    const pid = lock.pid != null ? lock.pid : "?";
    wireTwoStepArm(kill, "st-kill-msg", {
      armLabel: "Confirm kill",
      armedMsgHtml: `<span class="warn-text">click again to confirm — kills the externally-started process holding the GPU lock (pid ${esc(pid)}) with its child tree, then a gpu-clean pass</span>`,
      fire: async (b, m) => {
        b.disabled = true;
        if (m) m.textContent = "kill requested…";
        const r = await post("/api/stop-current", {});
        if (r && r.error) { b.disabled = false; if (m) m.innerHTML = `<span class="warn-text">${esc(r.error)}</span>`; }
        else {
          if (m) m.textContent = `killed pid ${r && r.killed != null ? r.killed : "?"} — gpu-clean pass ran`;
          showToast("Run killed — a gpu-clean pass ran after it.", "info");
        }
      }
    });
  }
}

// ── Toolbar run-control pill (left nav, every view) ─────────────────────────────────────────
// Owner decision: the run Stop control ALSO lives in the left nav as a compact pill on every view,
// plus a Resume affordance for stopped GUI search runs. The nav markup is a static file served
// verbatim (server.py::_static — not rendered per request), so app.js owns the pill end to end and
// index.html stays untouched. Data: the Status page's existing /api/status + /api/jobs poll feeds
// the pill, and a small dedicated poll (10 s, skipped while the tab is hidden; /api/jobs +
// /api/status + /api/runs) covers every other route. The holder is injected once below the nav
// links; every re-render is content-only and stateless-idempotent (route() / theme MutationObserver
// simply redraw it), carries no 3D disposal marker (route()'s sweep ignores it), styled with the
// existing theme vars only.

/** The run-dir line pattern the search log carries (same shape renderJobs keys its "Open run" link
 *  on; data.py RUN_ID modulo the anchors). */
const RUN_IN_LOG = /[0-9]{8}T[0-9]{6}Z-[a-z]+-[0-9a-f]{6}/g;

/** Pure: the POST /api/preview + /api/jobs args to resume a stopped search job under the LANDED
 *  contract — the CLI's --resume takes a run directory and jobs.py refuses a bare switch, so the
 *  run id is sourced from the job's OWN log (the run-dir lines it printed) and validated against
 *  the /api/runs summaries: the run must exist and must not have exhausted its recorded budget
 *  (an exhausted run is finished — budget top-ups stay a deliberate owner action, never a pill
 *  side-effect). Omitted on purpose: --config (the CLI reuses run_dir/config.yaml, so a config
 *  edited after the stop can never poison the replay) and --budget (a per-invocation NEW-eval cap;
 *  omitting reuses the run's own config budget). mode rides through from the run's summary rows —
 *  the CLI's resume default is screen and run.json["mode"] gets rewritten, so a verify/final run
 *  would silently drop its mode without it. null when no resumable run can be sourced: the pill
 *  degrades to an honest note instead of a button. */
function resumeArgsFor(job, runs) {
  if (!job || job.kind !== "search" || !Array.isArray(job.log_tail)) return null;
  const byId = new Map((Array.isArray(runs) ? runs : []).filter(r => r && r.id).map(r => [r.id, r]));
  const seen = new Set();
  for (const line of job.log_tail) {
    const m = String(line).match(RUN_IN_LOG);
    if (m) m.forEach(id => seen.add(id));
  }
  const cands = [...seen].map(id => byId.get(id)).filter(Boolean)
    .filter(r => r.budget == null || r.n < r.budget)
    .sort((a, b) => String(a.id).localeCompare(String(b.id)));
  const r = cands.slice(-1)[0];
  if (!r) return null;                                   // nothing in the runs list backs the log line
  const args = { resume: r.id };
  if (r.mode) args.mode = r.mode;                        // never let the screen default rewrite a mode
  return args;
}

/** Pure: may the run-detail "Continue this run" control be shown? Only a run whose stored command
 *  was a search: the CLI then loads <run>/config.yaml on --resume, so the same configuration is
 *  reused. A missing/null command (or any other command) renders no card at all. */
function continueRunAvailable(d) {
  return !!(d && typeof d.command === "string" && d.command.trim().startsWith("hornlab-search search"));
}

/** Pure: is this run-detail payload a verification run? A verify run re-solves designs from a
 *  search run, so its page carries no search history (plan WP4 item 5). `d.summary.mode` is the
 *  live shape; `d.mode` is the fallback for older payloads. */
function runIsVerify(sum, d) {
  return (((sum && sum.mode) || (d && d.mode)) === "verify");
}

/** Pure: the POST /api/jobs args for adding N NEW evaluations to an opened search run. Mirrors
 *  resumeArgsFor's contract: no --config (the CLI reuses the run's stored config.yaml), no
 *  --max-evals (it counts replays too; --budget is the NEW-evaluation cap), and mode only when the
 *  run declares one (otherwise the CLI's screen default would rewrite the run's mode). Returns
 *  {args, n} on valid input, {error} on blank id / non-integer / out-of-range nonsense. */
function continueRunArgs(run, rawN) {
  const id = run && typeof run.id === "string" ? run.id.trim() : "";
  if (!id) return { error: "this run has no id to resume" };
  let n;
  if (typeof rawN === "number") {
    n = rawN;
  } else if (typeof rawN === "string" && /^[0-9]+$/.test(rawN.trim())) {
    n = Number(rawN.trim());
  } else {
    return { error: "enter a whole number of evaluations between 1 and 5000" };
  }
  if (!Number.isInteger(n) || n < 1 || n > 5000)
    return { error: "enter a whole number of evaluations between 1 and 5000" };
  const args = { resume: id, budget: n };
  if (run.mode) args.mode = run.mode;                    // never let the screen default rewrite a mode
  return { args, n };
}

/** Pure: is this job a stopped GUI search run a Resume affordance may target? Cancelled by the
 *  GUI, or failed with a real exit code. "ended (GUI restarted)" is deliberately excluded: whether
 *  that subprocess still runs is unknown to this GUI session, and resuming it could double-run a
 *  solver. */
function resumeableSearchJob(j) {
  return !!j && j.kind === "search" &&
    (j.status === "cancelled" || (j.status === "failed" && j.returncode != null && j.returncode !== 0));
}

/** Pure decision for the nav pill: the Status page's stop rule first (a GUI GPU job running →
 *  stop; a foreign lock → external), then the newest stopped search worth resuming; otherwise idle,
 *  which renders nothing (absence honest). Returns {state: "stop"|"external"|"resume"|"idle",
 *  job?, args?, lock?, note?}. External beats resume: with the GPU held the launch would only be
 *  refused, so the pill stays quiet about it. */
const RESUME_OFFER_DAYS = 3;     // later than this, resuming is a choice made on the run's own page

function toolbarPillFor(jobs, lock, runs, now = Date.now()) {
  const stop = stopAffordanceFor(jobs, lock);
  if (stop.state === "gui-cancel") return { state: "stop", job: stop.job, note: stop.note };
  if (stop.state === "external") return { state: "external", lock: stop.lock };
  const list = Array.isArray(jobs) ? jobs : [];
  const cands = list.filter(j => resumeableSearchJob(j) && !(now - Date.parse(j.ended) > RESUME_OFFER_DAYS * 86400000));
  if (cands.length) {
    const job = cands.slice().sort((a, b) => String(a.id).localeCompare(String(b.id))).slice(-1)[0];
    return { state: "resume", job, args: resumeArgsFor(job, runs) };
  }
  return { state: "idle" };
}

/** Pure HTML for one pill state (compact, nav-width, existing theme classes/vars only): stop → the
 *  danger button + what it targets; external → the danger KILL run button (owner 2026-10-25: the
 *  GUI MAY kill the externally-started run that holds OUR gpu lock — the lock file records exactly
 *  which pid holds it, so the kill is pid-targeted + gpu-clean, never arbitrary); resume → the
 *  primary button + what it resumes (an honest note instead of a button when the argv carries no
 *  --config); idle → a small always-visible "no run in progress" indicator (owner directive: the
 *  pill is a VISIBLE toolbar control at all times, not honest-absence). */
function toolbarPillHtml(pill) {
  const state = pill ? pill.state : "idle";
  const wrap = inner =>
    `<div class="nav-runctl" style="padding:6px 16px 4px;display:grid;gap:4px;margin-top:2px">${inner}</div>`;
  const BTN = "width:100%;padding:5px 10px;font-size:0.8rem;line-height:1.25";
  // wrap (never ellipsis): the job id / resume target is what the operator needs to read
  const SUB = "font-size:0.64rem;line-height:1.35;white-space:normal;overflow-wrap:anywhere";
  const MSG = "font-size:0.66rem;line-height:1.3;white-space:normal";
  if (state === "external") {
    const l = pill.lock || {};
    const pid = l.pid != null ? l.pid : "?";
    return wrap(`<button class="btn danger" id="tb-kill-run" style="${BTN}" title="Kills the externally-started run that holds our GPU lock: pid ${esc(pid)} with its child tree, then a gpu-clean pass">■ Kill GPU run</button>
      <span class="mono muted" style="${SUB}">GPU lane · external run · pid ${esc(pid)}</span>
      <span id="tb-kill-msg" role="status" style="${MSG}"></span>`);
  }
  if (state === "idle") {
    return wrap(`<span class="pill" style="display:block;${SUB};color:var(--muted)" title="No run in progress — start one from Compose or Launch">no run in progress</span>`);
  }
  const j = pill.job || {};
  if (state === "stop") {
    return wrap(`<button class="btn danger" id="tb-stop-run" style="${BTN}" title="Stops the run: process tree killed + gpu-clean">■ Stop</button>
      <span class="mono muted" style="${SUB}">job ${esc(j.id || "?")} · ${esc(j.kind || "?")}</span>
      ${pill.note ? `<span class="warn-text" style="${MSG}">${esc(pill.note)}</span>` : ""}
      <span id="tb-stop-msg" role="status" style="${MSG}"></span>`);
  }
  if (state === "idle") {
    return wrap(`<span class="pill" style="display:block;${SUB};color:var(--muted)" title="No run in progress — start one from Compose or Launch">no run in progress</span>`);
  }
  if (!pill.args) {
    return wrap(`<span class="pill warn" style="display:block;${SUB}" title="The stopped search's log names no resumable run folder (or its budget is exhausted) — a resume needs that run directory">stopped search — no resumable run folder</span>
      <span class="mono muted" style="${SUB}">job ${esc(j.id || "?")} · no resume from here</span>`);
  }
  return wrap(`<button class="btn primary" id="tb-resume-run" style="${BTN}" title="Relaunches the stopped search from its run folder — cached evals replay free; budget is per invocation">▶ Resume search</button>
    <span class="mono muted" style="${SUB}">job ${esc(j.id || "?")} · resume ${esc(pill.args.resume)}</span>
    <span id="tb-resume-msg" role="status" style="${MSG}"></span>`);
}

/** The resume contract probe: /api/preview runs jobs.build_argv with the SAME validation a launch
 *  would (and zero side effects), so the resume can only fire when the server's OWN previewed
 *  command really carries a --resume* flag. If the landed jobs.py names its switch differently (or
 *  an older build ignores args.resume), the probe returns not-ok and the button degrades to an
 *  honest note — never a silently started fresh search. */
async function resumePreview(pill) {
  const r = await post("/api/preview", { kind: "search", args: pill.args });
  if (r.error) return { ok: false, why: `the server refused the resume: ${r.error}` };
  const toks = String(r.command || "").split(" ");
  if (!toks.some(t => t.startsWith("--resume")))
    return { ok: false, why: "this server build adds no --resume flag — a launch would start a FRESH search, not a resume; nothing was started" };
  return { ok: true, command: String(r.command || "") };
}
/** Wires the pill's one button, stateless per render: each re-render rebuilds content and re-arms
 *  from scratch, so an armed state never fires at a stale job. `root` scopes the queries so the
 *  duplicated holders (links column + nav-footer circle) wire independently. The resume arm probes
 *  the server's contract on the ARM click and blocks the confirm click (with the honest reason)
 *  when the previewed argv shows no resume flag. */
function wireToolbarPill(pill, root = document, idsuf = "") {
  const stopBtn = root.querySelector(`#tb-stop-run${idsuf}`);
  if (stopBtn && pill.state === "stop" && pill.job) {
    wireTwoStepArm(stopBtn, root.querySelector(`#tb-stop-msg${idsuf}`), {
      armLabel: "Confirm stop",
      armedMsgHtml: `<span class="warn-text">click again to confirm — process tree killed + gpu-clean</span>`,
      fire: async (b, m) => {
        b.disabled = true;
        if (m) m.textContent = "stop requested — wait for the job to exit + the gpu-clean pass";

        const r = await post("/api/job/" + pill.job.id + "/cancel", {});
        if (r && r.error) { if (m) m.innerHTML = `<span class="warn-text">${esc(r.error)}</span>`; }
        else {
          showToast("Stop requested — the job is killed and a gpu-clean pass runs after GPU jobs.", "info");
          if (m) m.textContent = "stop requested";
          pollNavOnce();
        }
      }
    });
    return;
  }
  // External state (owner 2026-10-25): the pill's Kill run targets exactly the pid recorded in OUR
  // gpu lock file (the externally-started run + its child tree) and then gpu-clean.
  const killBtn = root.querySelector(`#tb-kill-run${idsuf}`);
  if (killBtn && pill.state === "external") {
    wireTwoStepArm(killBtn, root.querySelector(`#tb-kill-msg${idsuf}`), {
      armLabel: "Confirm kill",
      armedMsgHtml: `<span class="warn-text">click again to confirm — kills the externally-started process holding our GPU lock (its pid is in the tooltip) with its child tree, then a gpu-clean pass</span>`,
      fire: async (b, m) => {
        b.disabled = true;
        if (m) m.textContent = "kill requested…";
        const r = await post("/api/stop-current", {});
        if (r && r.error) { b.disabled = false; if (m) m.innerHTML = `<span class="warn-text">${esc(r.error)}</span>`; }
        else {
          if (m) m.textContent = `killed pid ${r && r.killed != null ? r.killed : "?"} — gpu-clean pass ran`;
          showToast("Run killed — a gpu-clean pass ran after it.", "info");
          pollNavOnce();
        }
      }
    });
    return;
  }
  const rsBtn = root.querySelector(`#tb-resume-run${idsuf}`);
  if (rsBtn && pill.state === "resume") wireResumeArm(rsBtn, root.querySelector(`#tb-resume-msg${idsuf}`), pill);
}

function wireResumeArm(btn, msg, pill) {
  let probe = null;
  wireTwoStepArm(btn, msg, {
    armLabel: "Confirm resume",
    armedMsgHtml: `<span class="warn-text">checking the server's resume contract…</span>`,
    onArm: m => {
      resumePreview(pill).then(res => {
        probe = res;
        if (!m || !m.isConnected) return;
        if (res.ok) {
          m.innerHTML = `<span class="warn-text">click again to confirm — resumes from its run folder; cached evals replay free, budget is per invocation</span>
            <span class="mono muted" style="font-size:0.62rem;line-height:1.3;white-space:normal;word-break:break-all">${esc(res.command)}</span>`;
        } else {
          m.innerHTML = `<span class="warn-text">${esc(res.why)}</span>`;
        }
      });
    },
    fire: async (b, m) => {
      if (!probe || !probe.ok) {
        if (m) m.innerHTML = `<span class="warn-text">${esc(probe ? probe.why : "the server's resume check has not returned — nothing was launched")}</span>`;
        return;
      }
      b.disabled = true;
      if (m) m.textContent = "launching…";
      const r = await post("/api/jobs", { kind: "search", args: pill.args });
      if (r && r.error) {
        b.disabled = false;
        if (m) m.innerHTML = `<span class="warn-text">${esc(r.error)}</span>`;
      } else {
        if (m) m.textContent = `resume launched — job ${r && r.id ? r.id : "?"}`;
        showToast("Resume launched — cached evals replay free; the budget cap applies to its new evals.", "good");
        pollNavOnce();
      }
    }
  });
}

let _pillJobs = null, _pillStatus = null, _pillRuns = null, _pillTimer = null, _pillSig = "", _pillLanes = null;

/** Injects the pill holder once, directly below the nav links (after #app-nav ul, before the
 *  .nav-spacer). The nav is never re-rendered by route() (only #view-root is), but the guard makes
 *  the injection idempotent under any future re-render path. */
function ensureNavRunCtl() {
  let holder = document.getElementById("nav-runctl");
  if (holder && holder.isConnected) return holder;
  const nav = document.getElementById("app-nav");
  if (!nav) return null;
  holder = document.createElement("div");
  holder.id = "nav-runctl";
  const ul = nav.querySelector("ul");
  if (ul) ul.after(holder); else nav.appendChild(holder);
  return holder;
}

function renderNavPill() {
  const holder = ensureNavRunCtl();
  if (!holder) return;
  const pill = toolbarPillFor(_pillJobs, _pillStatus ? _pillStatus.gpu_lock : null, _pillRuns);
  const night = nightChipHtml(_pillStatus);
  const sig = JSON.stringify(pill) + laneChipsHtml(_pillLanes) + night;
  if (sig === _pillSig && holder.firstElementChild) return;   // unchanged: keep the wired DOM (an armed click survives the poll)
  _pillSig = sig;
  holder.innerHTML = toolbarPillHtml(pill) + laneChipsHtml(_pillLanes) + night;
  wireToolbarPill(pill, holder);
}

/** Short form of the step kind, for the 218 px sidebar line. */
function nightStepShortKind(command) {
  const kind = nightStepKind(command);
  if (kind.startsWith("study run")) return "BoTorch run";
  if (kind.startsWith("study prep")) return "BoTorch prep";
  if (kind.startsWith("study diag")) return "BoTorch diag";
  return kind;
}

/** The night's open step, one line under the lane chips. The pill above only knows about a GPU
 *  lock, so a night preparing or running a study (lock-free, CPU-side) used to read as "no run in
 *  progress" everywhere in the shell. */
function nightChipHtml(status) {
  const found = openNightStep(status);
  if (!found) return "";
  const step = found.step;
  const night = String(found.queue.name || "").replace(/^queue_/, "").replace(/\.log$/, "");
  const text = `▶ NIGHT ${step.name || "step"} · ${nightStepShortKind(step.command)}`;
  return `<span class="mono" style="font-size:0.64rem;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;display:block;max-width:100%;padding:0 16px 6px" title="Night ${esc(night)}, started ${esc(step.started || "")}${step.study_label ? ` - study ${esc(step.study_label)}` : ""}">${esc(text)}</span>`;
}

/** Pure: one compact line per solve lane (GPU, CPU) for the sidebar, from /api/lanes, so the
 *  sidebar always says what BOTH lanes are doing (the pill above only covers the GPU lock).
 *  Absent payload (older server) renders nothing. */
function laneChipsHtml(lanes) {
  const list = lanes && Array.isArray(lanes.lanes) ? lanes.lanes : [];
  if (!list.length) return "";
  const SUB = "font-size:0.64rem;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;display:block";
  const rows = list.map(l => {
    const name = String(l.lane || "?").toUpperCase();
    const busy = !!(l.lock && l.lock.alive);
    const what = l.job && l.job.name ? l.job.name
      : busy ? "running" : (l.last_job && l.last_job.id ? `idle · last ${l.last_job.id}` : "idle");
    const n = l.run ? (l.run.session_n != null ? l.run.session_n : l.run.n_rows) : null;
    const nNum = n != null ? Number(n) : NaN;
    const rows = Number.isFinite(nNum) ? ` · ${nNum.toLocaleString()} evals` : "";
    const rate = l.run && l.run.rate_per_h != null ? ` · ${Math.round(Number(l.run.rate_per_h))}/h` : "";
    const eta = l.run && l.run.eta_min != null ? ` · ETA ${Math.round(Number(l.run.eta_min))} min` : "";
    const cls = l.alert ? "warn-text" : busy ? "" : "muted";
    return `<span class="mono ${cls}" style="${SUB}" title="${esc(name)} lane: ${esc(what)}${esc(rows)}${esc(rate)}${esc(eta)}">${busy ? "●" : "○"} ${esc(name)} · ${esc(what)}${esc(rows)}${esc(rate)}${esc(eta)}</span>`;
  }).join("");
  return `<div class="nav-lanes" role="status" aria-label="Solve lanes" style="padding:0 16px 6px;display:grid;gap:2px">${rows}</div>`;
}

async function pollNavOnce() {
  const [jobs, st, lanes] = await Promise.all([
    api("/api/jobs").catch(() => null),
    api("/api/status").catch(() => null),
    api("/api/lanes").catch(() => null),  // both solve lanes for the sidebar lane lines
  ]);
  if (lanes) _pillLanes = lanes;
  if (jobs) _pillJobs = jobs;
  if (st) _pillStatus = st;
  // The run list (1 MB on a full archive) only checks the run id a Resume button would use, so it is read
  // when there is one to offer and not on every tick of every open page.
  if (toolbarPillFor(_pillJobs, _pillStatus?.gpu_lock, null).state === "resume")
    _pillRuns = await api("/api/runs").catch(() => _pillRuns);
  renderNavPill();
}

/** The Status page's own /api/status + /api/jobs poll feeds the pill too (one shared look, no
 *  extra fetch while that view is open). */
function pillFeed(data, jobs) {
  if (data) _pillStatus = data;
  if (Array.isArray(jobs)) _pillJobs = jobs;
  renderNavPill();
}

function startNavRunPill() {
  renderNavPill();
  pollNavOnce();                      // immediate feed: the resume state should not wait one tick
  if (_pillTimer) return;
  _pillTimer = setInterval(() => { if (!document.hidden) pollNavOnce(); }, 10000);
}

function currentRunCard(cur, aff = null) {
  if (!cur) {
    // the current-run card with no run folder yet: a GUI GPU job is running (startup window) —
    // honest minimal card, no invented progress numbers
    if (!aff || aff.state !== "gui-cancel") return "";
    const j = aff.job || {};
    const tail = String(Array.isArray(j.argv) ? j.argv.slice(1).join(" ") : "").slice(0, 90);
    return `<div class="card running-card" style="margin-top:-4px">
      <div class="eyebrow" style="margin-bottom:6px">Running now</div>
      <div style="font-weight:500">GPU job ${esc(j.kind || "")}${tail ? ` — ${esc(tail)}` : ""}</div>
      <p class="muted" style="font-size:0.82rem;margin:6px 0 0">no run folder written yet — evaluations appear here once the search starts writing.</p>
      ${stopRegionHtml(aff)}
    </div>`;
  }
  const ses = sessionAccounting(cur);
  const budget = ses.budget || 0;
  const pct = budget ? Math.min(100, Math.round((ses.n / budget) * 100)) : 100;
  const over = !!(budget && ses.n > budget);
  const budgetCls = over ? "bad" : pct >= 90 ? "warn" : "";
  const eta = cur.eta_min != null ? `~${Math.round(cur.eta_min)} min left` : "";
  const sesHtml = budget
    ? `<b class="${budgetCls}">${ses.n} / ${budget} this session (${pct}%)${over ? " over budget" : ""}</b>`
    : `${cur.n.toLocaleString()} rows`;
  const sesSub = ses.resumed ? `resumed ×${ses.n_resumes} · ${cur.n.toLocaleString()} rows lifetime` : "";
  return `<div class="card running-card" style="margin-top:-4px">
    <div class="eyebrow" style="margin-bottom:6px">Running now</div>
    <div style="font-weight:500">${esc(cur.name || cur.id)}</div>
    <div class="progress-wrap" style="margin:8px 0 4px"><div class="progress-bar ${over ? "bad" : ""}" style="width:${pct}%"></div></div>
    <div style="display:flex;justify-content:space-between;font-size:0.8rem;color:var(--muted)">
      <span>${sesHtml}${sesSub ? ` · ${esc(sesSub)}` : ""}</span>
      <span>${eta}</span>
    </div>
    <div class="kpis" style="margin-top:8px">
      <div class="kpi"><span>Score: best</span><b>${fmt(cur.best_j)}</b></div>
      <div class="kpi"><span>Score: start</span><b>${fmt(cur.seed_j && cur.seed_j < 900 ? cur.seed_j : null)}</b></div>
      <div class="kpi"><span>Rate (session)</span><b>${cur.rate_per_h ? cur.rate_per_h.toFixed(0) + "/h" : "–"}</b></div>
    </div>
    ${stopRegionHtml(aff)}
  </div>`;
}

/** Full-width CPU-lane card (pure): the same running-card treatment as currentRunCard, for a CPU
 *  search or verify job. Handles both payload shapes: the additive `cpu_current` block AND older
 *  servers (no `session` -> n vs cpu_job.target; no `kind` -> cpu_job.kind or mode). A null or
 *  missing field prints "–" or drops its element — never a fabricated percentage, rate or ETA.
 *  idle: Home keeps an honest Free card, Status renders nothing (`opts.home` gates it). */
function cpuRunningCardHtml(data, opts = {}) {
  const lock = (data && data.cpu_lock) || null;
  const job = (data && data.cpu_job) || {};
  const cur = (data && data.cpu_current) || null;
  const alive = !!(lock && lock.alive);

  if (!alive) {
    if (!opts.home) return "";
    return `<div class="card status-card">
      <div class="label">CPU lane</div>
      <div class="value good-text">Free</div>
      <div class="sub">no CPU job running</div>
    </div>`;
  }

  if (!cur) {
    // lock alive, no evaluation row written yet: honest starting card, no invented numbers
    const name = job.name || job.run_id || "working";
    const started = job.started ? `started ${esc(timeSince(job.started))}` : "starting now";
    const pid = lock.pid != null ? ` · PID ${esc(lock.pid)}` : "";
    return `<div class="card running-card" style="margin-top:-4px">
      <div class="eyebrow" style="margin-bottom:6px">Running now · CPU lane</div>
      <div style="font-weight:500">${esc(name)}</div>
      <p class="muted" style="font-size:0.82rem;margin:6px 0 0">${started} · waiting for the first evaluation row${pid}</p>
    </div>`;
  }

  // kind: additive `kind` -> older cpu_job.kind -> the run mode
  const kind = cur.kind || job.kind || cur.mode || "search";
  const isVerify = kind === "verify" || cur.mode === "verify";
  const n = Number(cur.n) || 0;
  const ses = cur.session || null;
  const sN = ses && ses.n != null ? Number(ses.n) : n;
  // a session's budget belongs to THIS invocation; without a session block fall back to n/target
  const budget = ses
    ? (ses.budget != null && isFinite(Number(ses.budget)) ? Number(ses.budget) : null)
    : (job.target != null && isFinite(Number(job.target)) ? Number(job.target) : null);
  const known = budget != null && budget > 0;
  const pct = known ? Math.min(100, Math.round((sN / budget) * 100)) : 0;
  const over = !!(known && sN > budget);
  const leftText = known
    ? `<b${over ? ` class="bad"` : pct >= 90 ? ` class="warn"` : ""}>${sN.toLocaleString()} / ${budget.toLocaleString()} ${isVerify ? "verified" : "this session"} (${pct}%)${over ? " over budget" : ""}</b>`
    : `${sN.toLocaleString()} ${isVerify ? "verified · target unknown" : "evals"}`;
  const etaNum = cur.eta_min != null ? Number(cur.eta_min) : NaN;
  const eta = isFinite(etaNum) ? `~${Math.round(etaNum)} min left` : "";
  const rateNum = cur.rate_per_h != null ? Number(cur.rate_per_h) : NaN;
  const rate = isFinite(rateNum) ? `${Math.round(rateNum)}/h` : "–";
  const best = cur.best_j != null ? cur.best_j : cur.session_best_j;
  const seed = cur.seed_j != null && cur.seed_j < 900 ? cur.seed_j : null;
  const failures = cur.failures_session != null ? cur.failures_session : "–";
  const name = job.name || cur.name || cur.run_id || "CPU job";
  const bar = known
    ? `<div class="progress-wrap" style="margin:8px 0 4px"><div class="progress-bar${over ? " bad" : pct >= 90 ? " warn" : ""}" style="width:${pct}%"></div></div>`
    : "";
  const open = cur.run_id ? `<a class="btn primary" href="#/run/${esc(cur.run_id)}">Open run →</a>` : "";

  return `<div class="card running-card" style="margin-top:-4px">
    <div class="eyebrow" style="margin-bottom:6px">Running now · CPU lane</div>
    <div style="font-weight:500">${esc(name)}</div>
    ${bar}
    <div style="display:flex;justify-content:space-between;font-size:0.8rem;color:var(--muted)">
      <span>${leftText}</span>
      <span>${eta}</span>
    </div>
    <div class="kpis" style="margin-top:8px">
      <div class="kpi"><span>Best score</span><b>${fmt(best)}</b></div>
      ${isVerify ? "" : `<div class="kpi"><span>Started score</span><b>${fmt(seed)}</b></div>`}
      <div class="kpi"><span>Rate (session)</span><b>${rate}</b></div>
      <div class="kpi"><span>Failures (session)</span><b>${failures}</b></div>
    </div>
    <div class="btn-row" style="margin-top:8px">
      ${open}
      <a class="btn" href="#/status">Status</a>
    </div>
  </div>`;
}

/** Compact Status-grid CPU lane card (pure): label, busy/Free, job name, n/target + pct, PID.
 *  Says "evals" for a search job and "verified" for a verify job; no row yet is stated plainly. */
function cpuLaneCardHtml(data) {
  const l = (data && data.cpu_lock) || null;
  if (l && l.alive) {
    const job = (data && data.cpu_job) || {};
    const cu = (data && data.cpu_current) || null;
    const kind = (cu && (cu.kind || cu.mode)) || job.kind || "search";
    const isVerify = kind === "verify";
    const ses = cu && cu.session;
    const n = ses && ses.n != null ? Number(ses.n)
      : (cu && cu.n != null ? Number(cu.n) : null);
    const target = ses && ses.budget != null ? Number(ses.budget)
      : (job.target != null ? Number(job.target) : null);
    const pct = n != null && isFinite(target) && target > 0 ? Math.min(100, Math.round((n / target) * 100)) : null;
    const count = n != null
      ? `${n.toLocaleString()}${isFinite(target) && target > 0 ? ` / ${target.toLocaleString()}` : ""} ${isVerify ? "verified" : "evals"}${pct != null ? ` (${pct}%)` : ""}`
      : "no rows yet";
    return `<div class="label">CPU lane</div>
      <div class="value">busy</div>
      <div class="sub" title="${esc(l.command || "")}" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:30ch">${esc(job.name || (cu ? cu.run_id : "working"))}</div>
      <div class="sub">${count}${cu && cu.last ? ` · last ${esc(timeSince(cu.last))}` : ""} · PID ${esc(l.pid)}</div>`;
  }
  return `<div class="label">CPU lane</div><div class="value good-text">Free</div>`;
}

function queueTimelineHtml(steps) {
  const shown = steps.slice(-15);
  // Only the LAST START without an END is the job running right now. An earlier step that never
  // wrote an END was abandoned (the night file was reloaded / the runner moved on), so calling it
  // "running" after its successor started was a lie the Status page told for hours.
  let openAt = -1;
  shown.forEach((s, i) => { if (s.started && !s.ended && !s.skipped) openAt = i; });
  return `<div class="timeline" style="margin-bottom:8px">
    ${shown.map((s, i) => {
      const isOpen = i === openAt;
      const dot = s.skipped ? "skip" : s.exit == null ? (isOpen ? "run" : "skip") : s.exit === 0 ? "done" : "failed";
      let dur = "";
      if (s.started && s.ended) {
        dur = fmtDur(new Date(s.ended) - new Date(s.started));
      } else if (s.skipped) { dur = "skipped"; }
      else if (s.started && isOpen) { dur = fmtDur(Date.now() - new Date(s.started)) + " running"; }
      else if (s.started) { dur = "no END line"; }
      const exitNote = s.exit != null && s.exit !== 0 ? ` <span class="tl-exit-bad">exit ${s.exit}</span>` : "";
      return `<div class="tl-row">
        <div class="tl-dot ${dot}" title="${isOpen ? "running" : dot}"></div>
        <span class="tl-name">${esc(s.name)}</span>
        <span class="tl-time">${esc(dur)}${exitNote}</span>
      </div>`;
    }).join("")}
  </div>`;
}

/** The night's currently open queue step, if any. A night can be working without holding either
 *  lane lock (a study prep/run is CPU-only; only the solver takes the GPU lane), so the lane cards
 *  read "Free" while it runs — this is what names it. */
function openNightStep(data) {
  const queues = (data && Array.isArray(data.queues) && data.queues.length)
    ? data.queues
    : (data && data.queue_log ? [data.queue_log] : []);
  for (const q of queues) {
    const step = q && q.open_step;
    if (step && step.started) return { queue: q, step };
  }
  return null;
}

function nightStepKind(command) {
  const cmd = String(command || "");
  if (/studies\.cli\s+diagnose/.test(cmd)) return "study diagnostics";
  if (/studies\.cli\s+run/.test(cmd)) return "study run (BoTorch)";
  if (/prepare_study\.py/.test(cmd)) return "study prep (BoTorch)";
  if (/ search --/.test(cmd)) return "search";
  if (/verify/.test(cmd)) return "verify";
  return "job";
}

/** "Running now" card for the night's open step. Links the study when the step names one, so a
 *  BoTorch study is one click from the page that shows its progress. */
function nightRunningCardHtml(data) {
  const found = openNightStep(data);
  if (!found) return "";
  const night = String(found.queue.name || "").replace(/^queue_/, "").replace(/\.log$/, "");
  const step = found.step;
  const kind = nightStepKind(step.command);
  const elapsed = step.started ? fmtDur(Date.now() - new Date(step.started).getTime()) : "";
  const target = step.study_id
    ? `<a class="btn" href="#/bayes/study/${encodeURIComponent(step.study_id)}/live">Open the study live view →</a>`
    : `<a class="btn" href="#/bayes/studies">Open studies →</a>`;
  return `<div class="card running-card" id="st-night-card" style="margin-top:-4px">
    <div class="eyebrow" style="margin-bottom:6px">Running now — night ${esc(night)}</div>
    <div style="font-weight:500">${esc(step.name || "step")} <span class="muted">(${esc(kind)})</span></div>
    <p class="muted" style="font-size:0.82rem;margin:6px 0 0">Started ${esc(step.started)}${elapsed ? ` · ${esc(elapsed)} elapsed` : ""}${step.study_label ? ` · study ${esc(step.study_label)}` : ""}. The lane cards above track the solver lanes: a study prep or run does not hold either lock.</p>
    <div class="btn-row" style="margin-top:8px">${target}<a class="btn" href="#/status">Status</a></div>
  </div>`;
}

function updateStatusInPlace(data, jobs = []) {
  const lock = data.gpu_lock;
  const disk = data.disk || {};
  const aff = stopAffordanceFor(jobs, lock);

  const sl = document.getElementById("st-lock");
  if (sl) sl.innerHTML = lockCardHtml(lock);

  const sc = document.getElementById("st-cpu");
  if (sc) sc.innerHTML = cpuLaneCardHtml(data);

  // the night's open step: appears/vanishes on the poll, so a prep or study run is never invisible
  const sn = document.getElementById("st-night");
  if (sn) sn.innerHTML = nightRunningCardHtml(data);

  // the current-run card goes live on the poll: progress numbers refresh, the card appears when a
  // run starts, and the stop affordance always reflects the last poll's jobs/lock state
  const cc = document.getElementById("st-current-card");
  if (cc) { cc.innerHTML = currentRunCard(data.current, aff); wireStopButton(aff); }

  // the CPU lane's full-width running card refreshes on the same poll as the GPU card
  const ccp = document.getElementById("st-cpu-current-card");
  if (ccp) ccp.innerHTML = cpuRunningCardHtml(data);

  const sv = document.getElementById("st-vram");
  if (sv) sv.innerHTML = `${data.vram_mib != null ? data.vram_mib.toFixed(0) : "–"} <small style="font-size:1rem">MiB</small>`;

  const sj = document.getElementById("st-julia");
  if (sj) { sj.textContent = hostsLabel(data); sj.title = "Live BEAT worker hosts per lane, plus stale registry entries"; }

  const sd = document.getElementById("st-disk-val");
  if (sd) sd.innerHTML = `${disk.free_gb != null ? disk.free_gb.toFixed(1) : "–"} <small style="font-size:1rem">GB</small>`;

  const ss = document.getElementById("st-disk-sub");
  if (ss) ss.textContent = disk.total_gb != null ? `${disk.total_gb.toFixed(0)} GB total · ${(100 - disk.free_gb / disk.total_gb * 100).toFixed(0)}% used` : "";

  const qs = document.getElementById("st-queues");
  if (qs) { qs.innerHTML = queuesBlockHtml(data, true, _statusQueueSel); wireQueueTabs(qs, data); }

  const gc = document.getElementById("btn-gpuclean");
  if (gc) gc.disabled = !!(lock && lock.alive);
  pillFeed(data, jobs);   // the nav pill shares this poll's look (no extra fetch on this view)
}

// ── View 2: Campaigns list ─────────────────────────────────────────

async function viewCampaignsList() {
  const ROOT = currentRoot();     // this view's own container (see route())
  skel();
  let camps;
  try { camps = await api("/api/campaigns"); }
  catch (e) { ROOT.innerHTML = errBanner(e.message); return; }

  if (!camps.length) {
    ROOT.innerHTML = `<div class="stack" style="gap:20px">
      <div><div class="eyebrow">All campaigns</div><h2>Campaigns</h2></div>
      <p class="muted">No campaigns found. <a href="#/launch">Launch a campaign →</a></p>
    </div>`;
    return;
  }

  let rows = camps.map(c => `<tr class="clickable ${c.superseded ? "superseded" : ""}" onclick="location.hash='#/campaign/${esc(c.id)}'">
    <td><b>${brk(c.id)}</b>${c.superseded ? ` ${pill("superseded", "warn")}` : ""}</td>
    <td>${pill(c.tier || "–", c.tier === "compare" ? "warn" : c.tier === "screen" ? "info" : "good")}</td>
    <td>${brk(c.brief || "–")}</td>
    <td class="r">${esc(c.n_entries)}</td>
    <td class="r">${esc((c.seeds || []).join(", "))}</td>
    <td class="muted" style="font-size:0.82rem">${brk((c.families || []).slice(0, 4).join(", ")) + (c.families && c.families.length > 4 ? " …" : "")}</td>
  </tr>`).join("");

  ROOT.innerHTML = `
    <div class="stack" style="gap:20px">
      <div>
        <div class="eyebrow">All campaigns</div>
        <h2>Campaigns</h2>
      </div>
      <div class="tbl-wrap">
        <table>
          <thead><tr><th>ID</th><th>Tier</th><th>Brief</th><th class="r">Entries</th><th class="r">Seeds</th><th>Families</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    </div>`;
}

// ── View 2 detail: Campaign detail ────────────────────────────────

const TIER_DESC = {
  "dry-run": "Meshes each starting design only — no solving. Takes seconds. Checks the geometry is valid.",
  "screen":  "One search per family, budget max(40, 10 × parameters). A coarse first ranking in minutes per family. Enough to pick the top 2–3 families.",
  "compare": "Two repeats, budget max(150, 25 × parameters). The minimum to claim one family beats another. Takes hours — never run during a live search.",
};

async function viewCampaignDetail(id) {
  const ROOT = currentRoot();     // this view's own container (see route())
  skel();
  let camp;
  try { camp = await api("/api/campaign/" + id); }
  catch (e) { ROOT.innerHTML = errBanner(e.message); return; }

  const entries = camp.entries || [];

  // Compute common scale for wall profiles
  let allR = [], allZ = [];
  entries.forEach(e => {
    const p = ((e.best || {}).profile) || {};
    [["h", 1], ["v", -1]].forEach(([k]) => {
      (p[k] || []).forEach(pt => { allR.push(Math.abs(pt[1])); allZ.push(pt[0]); });
    });
  });
  const sharedRmax = allR.length ? Math.max(...allR) * 1.1 : 200;
  const sharedZmin = allZ.length ? Math.min(...allZ) - 5 : 0;
  const sharedZmax = allZ.length ? Math.max(...allZ) + 5 : 220;

  // Separation analysis
  function isSeparated(a, b) {
    if (a.median_j == null || b.median_j == null) return null;
    const diff = b.median_j - a.median_j;
    const thresh = Math.max(a.spread || 0, b.spread || 0);
    return diff > thresh;
  }

  // Leaderboard rows
  let lbRows = entries.map((e, i) => {
    const gc = groupColor(e.group || "");
    const gpill = `<span class="pill" style="border-color:${gc};box-shadow:inset 3px 0 0 ${gc}">${esc(e.group || "–")}</span>`;
    const pinnedPills = (e.pinned || []).map(k => `<span class="pill bad">${esc(k)}</span>`).join(" ") || "";
    const failCount = Object.values(e.failures || {}).reduce((a, v) => a + v, 0);
    const seedLinks = (e.jobs || []).map(j => j.run_id
      ? `<a href="#/run/${esc(j.run_id)}">${esc("s" + j.seed)}</a>` : `s${esc(j.seed)}`).join(" ");

    // Use best_run_id if available (new API field)
    const bestLink = e.best_run_id
      ? `onclick="location.hash='#/run/${esc(e.best_run_id)}'" style="cursor:pointer"`
      : "";
    const dimCell = e.dims ? dimStr(e.dims) : "–";

    // Separation from next: row tint stays, plus a text badge (state not by colour alone)
    let rowCls = "", rankNote = "";
    if (i < entries.length - 1) {
      const next = entries[i + 1];
      const sep = isSeparated(e, next);
      if (sep === true) {
        rowCls = "row-ahead";
        const pctDelta = e.median_j ? ((next.median_j - e.median_j) / e.median_j) * 100 : null;
        rankNote = (pctDelta != null && isFinite(pctDelta) && pctDelta > 0)
          ? `+${Math.round(pctDelta)} %` : "leader";
      } else if (sep === false) {
        rowCls = "row-not-sep";
        rankNote = "within noise";
      }
    }

    return `<tr class="${rowCls}" ${bestLink}>
      <td class="r mono">${i + 1}${rankNote ? ` <small class="muted">${esc(rankNote)}</small>` : ""}</td>
      <td><b>${esc(e.name)}</b></td>
      <td>${gpill}</td>
      <td class="r">${fmt(e.best_j)}</td>
      <td class="r">${fmt(e.median_j)}</td>
      <td class="r">${fmt(e.spread)}</td>
      <td class="muted" style="font-size:0.8rem;white-space:normal">${esc(dimCell)}</td>
      <td class="r">${esc(e.evals || "–")}</td>
      <td class="r">${failCount > 0 ? `<span class="warn-text">${failCount}</span>` : "0"}</td>
      <td>${pinnedPills}</td>
      <td style="font-size:0.8rem">${seedLinks}</td>
    </tr>`;
  }).join("");

  const tierDesc = TIER_DESC[camp.tier] || "";

  ROOT.innerHTML = `
    <div class="stack" style="gap:24px">
      <div>
        <div class="eyebrow">Campaign · ${esc(camp.tier || "")}</div>
        <h2>${esc(camp.id)}</h2>
        <p class="muted" style="font-size:0.85rem">Brief: ${esc(camp.brief || "–")} · Seeds: ${esc((camp.seeds || []).join(", "))}</p>
        ${tierDesc ? `<p class="muted" style="font-size:0.82rem;margin-top:4px">${esc(tierDesc)}</p>` : ""}
        ${camp.superseded ? `<div class="alert warn" style="margin-top:8px"><b>Superseded.</b> This campaign ran before the 22 Oct fixes (native configs were scored on their own targets and the brief's size envelope was not enforced). Kept for the record; it is excluded from Home, Typologies and rankings.</div>` : ""}
      </div>
      <div>
        <p class="muted" style="font-size:0.78rem;margin-bottom:8px">
          <span style="display:inline-flex;align-items:center;gap:5px"><span style="width:10px;height:10px;background:var(--good);border-radius:50%;display:inline-block"></span> Green left border = clearly ahead of next rank</span> ·
          <span style="display:inline-flex;align-items:center;gap:5px"><span style="width:10px;height:10px;background:var(--warn);border-radius:50%;display:inline-block"></span> Orange = not separated from next</span>
        </p>
        <div class="tbl-wrap">
          <table>
            <thead><tr>
              <th class="r">#</th><th>Name</th><th>Group</th>
              <th class="r">${tip("J", "Best score")}</th>
              <th class="r">${tip("median", "Median")}</th>
              <th class="r">${tip("spread", "Spread")}</th>
              <th>${tip("dims", "Horn size W×H×D")}</th>
              <th class="r">Evals</th>
              <th class="r">${tip("failures", "Failures")}</th>
              <th>${tip("pinned", "At limit")}</th>
              <th>Seeds</th>
            </tr></thead>
            <tbody>${lbRows}</tbody>
          </table>
        </div>
      </div>
      <div>
        <h3 style="margin-bottom:10px">Wall profiles — best design per family</h3>
        <p class="muted" style="font-size:0.82rem">H right (positive r), V mirrored left. Shared mm scale. Click a card to open the run.</p>
        <div class="camp-grid" id="wall-profiles"></div>
      </div>
      <div>
        <h3 style="margin-bottom:8px">Best design of each family</h3>
        <div class="legend" id="bw-legend" style="margin-bottom:8px"></div>
        <div class="grid2">
          <div class="fig">
            <div class="fig-head"><h3>Beamwidth (−6 dB) vs target</h3>
              <div class="toggle-row" id="bw-toggle"><!-- H10: injected by JS -->
                <button aria-pressed="true" id="btn-bw-h">Horizontal</button>
                <button aria-pressed="false" id="btn-bw-v">Vertical</button>
              </div></div>
            <div class="cap" id="camp-bw-cap">Shaded: target ±10 %. Lighter panel: scored band.</div>
            <svg id="bw-chart"></svg>
          </div>
          <div class="fig">
            <h3>Directivity index vs target</h3>
            <div class="cap" id="camp-di-cap">Dashed: DI target from brief coverage angles.</div>
            <svg id="di-overlay"></svg>
          </div>
        </div>
      </div>
      <!-- H10: Cross-run convergence history (same objective version only) -->
      <div id="camp-history-block">
        <h3 style="margin-bottom:6px">Cross-run history</h3>
        <p class="muted" style="font-size:0.82rem" id="camp-history-cap">Best-so-far convergence per family (same objective version). Loading…</p>
        <svg id="c-camp-conv" style="width:100%"></svg>
      </div>
    </div>`;

  // Wall cross-sections, one card per family, all on ONE shared mm scale so sizes compare directly
  const profGrid = document.getElementById("wall-profiles");
  let ext = { rmax: 1, z0: Infinity, z1: -Infinity };
  entries.forEach(e => { const p = (e.best || {}).profile || {};
    for (const k of ["h", "v"]) for (const [z, r] of (p[k] || [])) {
      ext.rmax = Math.max(ext.rmax, Math.abs(r)); ext.z0 = Math.min(ext.z0, z); ext.z1 = Math.max(ext.z1, z); } });
  entries.forEach((e, idx) => {
    const cell = document.createElement("div"); cell.className = "camp-prof";
    if (e.best_run_id) { cell.onclick = () => { location.hash = "#/run/" + e.best_run_id; }; cell.tabIndex = 0; cell.setAttribute("role", "link"); }
    const col = familyColor(idx);
    cell.innerHTML = `<h4><span class="swatch" style="background:${col}"></span>${esc(e.name)}</h4>`;
    const sv = document.createElementNS(NS, "svg"); sv.setAttribute("class", "camp-sec");
    cell.appendChild(sv);
    const cap = document.createElement("div"); cap.className = "camp-dims";
    cap.textContent = e.dims ? `${Math.round(e.dims.mouth_w_mm)} × ${Math.round(e.dims.mouth_h_mm)} × ${Math.round(e.dims.depth_mm)} mm` : "no solved design";
    cell.appendChild(cap);
    profGrid.appendChild(cell);
    requestAnimationFrame(() => wallSection(sv, (e.best && e.best.profile) ? [{ profile: e.best.profile, color: col, filled: true }] : [],
                                            { H: 130, compact: true, extent: isFinite(ext.z0) ? ext : null }));
  });

  // Overlays of each family's best design: beamwidth (H or V) and DI, one colour per family
  const target = camp.target || (entries.find(e => e.best && e.best.target) || {}).target || {};
  // P0 scoring truth for the campaign brief (additive; absent = the historical full-width target).
  const campSv = camp.scoring_view || null;
  const campCov = campSv && campSv.coverage ? campSv.coverage : null;
  const campDi = campSv && campSv.di ? campSv.di : null;
  const campFloor = campSv && campSv.bw8k_floor ? campSv.bw8k_floor : null;
  const campNotes = campSv && campSv.notes ? campSv.notes : null;
  const campWide = campCov ? campCov.below_mode : null;
  const campWeights = camp.weights || null;
  let bwPlane = "h";
  function drawBW() {
    const bwSvg = document.getElementById("bw-chart"), diSvg = document.getElementById("di-overlay");
    const legDiv = document.getElementById("bw-legend");
    if (!bwSvg) return;
    const freqsRef = (entries.find(e => e.best && e.best.freqs) || { best: { freqs: [] } }).best.freqs || [];
    if (!freqsRef.length) { bwSvg.innerHTML = "<text x='10' y='20'>No frequency data</text>"; return; }
    const tgtH = target.coverage_h_deg, tgtV = target.coverage_v_deg;
    const tgt = bwPlane === "h" ? tgtH : tgtV;
    const allBW = [];
    entries.forEach(e => { const b = e.best || {}; (bwPlane === "h" ? (b.bw_h || []) : (b.bw_v || [])).forEach(v => v != null && allBW.push(v)); });
    if (tgt != null) allBW.push(tgt);
    const band = [target.band_lo_hz || freqsRef[0], target.band_hi_hz || freqsRef[freqsRef.length - 1]];
    const xlim = freqAxisLimits(band, freqsRef);
    const f0c = Number(target.f0_hz);
    const f0Finite = isFinite(f0c) && f0c > 0 ? f0c : null;
    const vlines = f0Finite ? [{ x: f0Finite, color: css("--warn"), dash: true, label: "f0 " + fmtHz(f0Finite) }] : [];
    // Scored-range target + floor truth (campaign-level; null keeps the historical full-width target).
    const scoreLo = campCov ? (bwPlane === "h" ? campCov.h_lo_hz : campCov.v_lo_hz) : null;
    const floorDeg = campFloor ? (bwPlane === "v" ? campFloor.floor_v_deg : campFloor.floor_h_deg) : null;
    if (floorDeg != null) allBW.push(floorDeg);
    const bwRef = [], bwArea = [];
    let bwFill = [];
    if (tgt != null) {
      if (scoreLo != null) {
        bwRef.push({ pts: [[scoreLo, tgt], [xlim[1], tgt]], label: (bwPlane === "h" ? "H" : "V") + " target " + tgt + "°" });
        bwArea.push({ top: [[scoreLo, tgt * 1.1], [xlim[1], tgt * 1.1]],
                      bottom: [[scoreLo, tgt * 0.9], [xlim[1], tgt * 0.9]],
                      color: css("--best"), opacity: 0.10 });
        if (campWide === "one_sided") {
          bwArea.push({ top: [[xlim[0], 180], [scoreLo, 180]],
                        bottom: [[xlim[0], tgt], [scoreLo, tgt]],
                        color: css("--best"), opacity: 0.08 });
        }
      } else {
        bwFill = [{ y0: tgt * 0.9, y1: tgt * 1.1, color: css("--best"), opacity: 0.10 }];
        bwRef.push({ y: tgt, label: (bwPlane === "h" ? "H" : "V") + " target " + tgt + "°" });
      }
    }
    if (floorDeg != null) bwRef.push({ y: floorDeg, label: "8k floor " + floorDeg + "°" });
    // Apply fixed BW range (C4: degree multiples)
    const bwSpec = { ...AXES.beamwidth };
    const bwRange = fixedRange(bwSpec, allBW);
    chart(bwSvg, {
      H: 260, xlog: true, xlim, ylim: [bwRange.lo, bwRange.hi],
      yticks: (() => { const t = []; for (let v = bwRange.lo; v <= bwRange.hi + 1; v += bwSpec.major) t.push(v); return t; })(),
      xlabel: "Hz", ylabel: "deg", band, vlines,
      fill: bwFill, area: bwArea, refLines: bwRef,
      series: entries.map((e, idx) => { const b = e.best || {}, F2 = b.freqs || freqsRef;
        const arr = bwPlane === "h" ? (b.bw_h || []) : (b.bw_v || []);
        return { pts: F2.map((f, i) => [f, arr[i] ?? null]), color: familyColor(idx), w: idx === 0 ? 2.4 : 1.6 }; }),
      markers: true,
    });
    if (diSvg) {
      const dit = target.di_target_db ?? (tgtH && tgtV ? diFromCuts(tgtH, tgtV) : null);
      const dall = []; entries.forEach(e => ((e.best || {}).di || []).forEach(v => v != null && dall.push(v)));
      const diRef = [];
      if (campDi) {
        // DI level line only when that term is weighted AND the level is scored.
        const diWeight = campWeights ? Number(campWeights.di) : 0;
        if (diWeight !== 0 && campDi.level_scored && campDi.level_db != null) {
          diRef.push({ y: campDi.level_db, label: "DI level target " + fmt(campDi.level_db, 2) + " dB" });
        }
        // Slope guide: slope is scored, intercept is display-only (family mean over the scored band).
        if (campDi.slope_scored && Number.isFinite(campDi.slope_db_per_dec) && scoreLo != null) {
          const vals = [];
          entries.forEach(e => { const b = e.best || {}, F2 = b.freqs || freqsRef;
            F2.forEach((f, i) => { const v = (b.di || [])[i]; if (v != null && isFinite(v) && f >= scoreLo) vals.push(v); }); });
          if (vals.length) {
            const mean = vals.reduce((a, v) => a + v, 0) / vals.length;
            const slope = campDi.slope_db_per_dec;
            const endY = mean + slope * (Math.log10(xlim[1]) - Math.log10(scoreLo));
            if (!(slope === 0 && diRef.length)) {
              diRef.push({ pts: [[scoreLo, mean], [xlim[1], endY]],
                           label: "slope guide " + fmt(slope, 2) + " dB/dec", dash: true });
              dall.push(endY);
            }
          }
        }
      } else if (dit != null) {
        diRef.push({ y: dit, label: "DI target" });
        dall.push(dit);
      }
      const diSpec = { ...AXES.di };
      const diRange = fixedRange(diSpec, dall);
      chart(diSvg, {
        H: 260, xlog: true, xlim, ylim: [diRange.lo, diRange.hi],
        yticks: (() => { const t = []; for (let v = diRange.lo; v <= diRange.hi + 1; v += diSpec.major) t.push(v); return t; })(),
        xlabel: "Hz", ylabel: "dB", band, vlines,
        refLines: diRef,
        series: entries.map((e, idx) => { const b = e.best || {}, F2 = b.freqs || freqsRef;
          return { pts: F2.map((f, i) => [f, (b.di || [])[i] ?? null]), color: familyColor(idx), w: idx === 0 ? 2.4 : 1.6 }; }),
        markers: true,
      });
    }
    legDiv.innerHTML = entries.map((e, idx) => `<span><i style="color:${familyColor(idx)};border-top-color:${familyColor(idx)}"></i>${esc(e.name)}${idx === 0 ? " (rank 1)" : ""}</span>`).join("")
      + (tgt != null ? `<span class="dash-ref">target</span>` : "");
    // Captions: truthful wording only when the additive scoring payload exists; old campaigns unchanged.
    const bwCap = document.getElementById("camp-bw-cap");
    if (bwCap) {
      if (!campSv) {
        bwCap.innerHTML = "Shaded: target ±10 %. Lighter panel: scored band.";
      } else {
        const parts = ["Shaded ±10%: visual guide, NOT the scoring tolerance. Dotted line: scored coverage target (constant; drawn only where cov scores). Lighter panel: scored band."];
        if (scoreLo != null) {
          if (campWide === "one_sided") parts.push("wide free below f0 (one-sided).");
          else if (campWide === "mask") parts.push("Below f0: masked (unscored).");
        }
        if (campCov && campCov.narrow_ratio != null && campCov.narrow_ratio !== 1) parts.push(`Narrow side ×${campCov.narrow_ratio}.`);
        if (campNotes && campNotes.illustrative_corridor) parts.push("Hypothetical narrowing corridor (if shown) is display-only and may violate the 8 kHz floor.");
        if (campFloor) parts.push(`narrow-only 8 kHz floor ${campFloor.floor_h_deg}° × ${campFloor.floor_v_deg}° (pen ${fmt(campFloor.penalty_raw, 2)}).`);
        bwCap.innerHTML = parts.join(" ");
      }
    }
    const diCap = document.getElementById("camp-di-cap");
    if (diCap) {
      if (!campSv) {
        diCap.innerHTML = "Dashed: DI target from brief coverage angles.";
      } else {
        const segs = [];
        if (campDi && campDi.slope_db_per_dec != null) segs.push("target " + fmt(campDi.slope_db_per_dec, 2) + " dB/dec");
        diCap.innerHTML = "Fitted DI slope over scored band" + (segs.length ? ": " + segs.join(" · ") : "")
          + " — slope is scored; when di weight is 0 the intercept is NOT (translation-invariant).";
      }
    }
  }
  drawBW();
  document.getElementById("btn-bw-h").onclick = () => {
    bwPlane = "h";
    document.getElementById("btn-bw-h").setAttribute("aria-pressed", "true");
    document.getElementById("btn-bw-v").setAttribute("aria-pressed", "false");
    drawBW();
  };
  document.getElementById("btn-bw-v").onclick = () => {
    bwPlane = "v";
    document.getElementById("btn-bw-h").setAttribute("aria-pressed", "false");
    document.getElementById("btn-bw-v").setAttribute("aria-pressed", "true");
    drawBW();
  };

  // H10: Cross-run convergence history
  // Load each entry's best run convergence curve and plot on shared axes
  const campHistCap = document.getElementById("camp-history-cap");
  const campConvSvg = document.getElementById("c-camp-conv");
  const objVersions = new Set(entries.map(e => e.objective_version).filter(v => v != null));
  const mixedVersions = objVersions.size > 1;
  if (mixedVersions && campHistCap) {
    campHistCap.textContent = "Mixed objective versions — convergence not shown across versions. Each run's history is on its own run page.";
    if (campConvSvg) campConvSvg.style.display = "none";
  } else {
    const runsToLoad = entries.filter(e => e.best_run_id).slice(0, 8);  // cap at 8 families
    Promise.allSettled(runsToLoad.map(e => api("/api/run/" + e.best_run_id).catch(() => null)))
      .then(results => {
        const campRoot = document.getElementById("camp-history-block");
        if (!campRoot || !campRoot.isConnected) return;
        const convergencePairs = [];
        results.forEach((res, ri) => {
          if (res.status !== "fulfilled" || !res.value) return;
          const rd = res.value;
          const jArr = (rd.J || []).filter(v => v != null && v < 999);
          if (!jArr.length) return;
          let rb2 = Infinity;
          const best2 = jArr.map((j, i) => [i, (rb2 = Math.min(rb2, j))]);
          convergencePairs.push({ name: runsToLoad[ri].name, color: familyColor(ri), pts: best2, n: rd.summary?.n || jArr.length });
        });
        if (!convergencePairs.length) {
          if (campHistCap) campHistCap.textContent = "No convergence data available.";
          return;
        }
        const maxN = Math.max(...convergencePairs.map(p => p.n));
        const allJ = convergencePairs.flatMap(p => p.pts.map(pt => pt[1]));
        const jMax = Math.max(...allJ, 1) * 1.1;
        if (campHistCap) campHistCap.textContent = `Best-so-far curves per family. Same eval axis (max ${maxN} evals).`;
        if (campConvSvg) {
          chart(campConvSvg, {
            H: 200, xlim: [0, maxN], ylim: [0, jMax],
            xticks: niceTicks(0, maxN, 5), yticks: niceTicks(0, jMax, 4),
            xlabel: "evaluation", ylabel: "score",
            series: convergencePairs.map(p => ({ pts: p.pts, color: p.color, w: 1.8 })),
            ariaLabel: "Cross-run convergence history per family",
          });
        }
      });
  }
}

// ── View 3: Runs list ──────────────────────────────────────────────

/** What /api/runs/unified last answered, so Back from a run paints the list at once; a fresh answer follows. */
let _runsSeen = null;

async function viewRunsList(query = "") {
  const ROOT = currentRoot();     // this view's own container (see route())
  let list = null;
  if (_runsSeen) { list = mountRunsList(ROOT, query); list.show(_runsSeen); }
  else skel();
  let fresh;
  try {
    // Stage 2: one read-only union row per proven package.  The route falls back to the legacy
    // /api/runs list when an older Python server is still serving the new static bundle.
    const [union, status, studies, favs] = await Promise.all([
      api("/api/runs/unified?study_limit=200").catch(() => null),
      api("/api/status").catch(() => null),
      api("/api/studies/monitor?limit=50").catch(() => api("/api/studies").catch(() => null)),
      api("/api/favorites").catch(() => null),
    ]);
    const rows = Array.isArray(union) ? union : Array.isArray(union?.rows) ? union.rows : await api("/api/runs");
    fresh = { rows, status, studies, favs, counts: union?.counts || null };
  }
  catch (e) { if (ROOT === currentRoot()) ROOT.innerHTML = errBanner(e.message); return; }
  if (ROOT !== currentRoot()) return;   // the user navigated away while this loaded
  _runsSeen = fresh;
  (list || mountRunsList(ROOT, query)).show(fresh);
}

/** Study ids the night is working on right now (from the annotated open queue steps). */
function openStepStudyIds(status) {
  const ids = new Set();
  const queues = (status && Array.isArray(status.queues) && status.queues.length)
    ? status.queues
    : (status && status.queue_log ? [status.queue_log] : []);
  const key = (id, root) => `${root || ""}|${id}`;
  for (const q of queues) {
    const step = q && q.open_step;
    if (step && step.study_id) {
      if (step.study_root) ids.add(key(step.study_id, step.study_root));
      else ids.add(step.study_id);   // older servers omit study_root
    }
  }
  return ids;
}

/** The studies the night is working on now. "" when none is: finished studies live on Bayes → Studies. */
function studiesOnNightHtml(studies, status) {
  const runningIds = openStepStudyIds(status);
  const running = (Array.isArray(studies?.studies) ? studies.studies : [])
    .filter(s => s && (runningIds.has(`${s.root || ""}|${s.id}`) || runningIds.has(s.id)));
  if (!running.length) return "";
  return `<div class="card" style="min-width:0"><div class="eyebrow" style="margin-bottom:6px">Studies running now</div>${running.map(s => {
    const state = String(s.status || s.state || "unknown");
    const cls = state === "executing" ? "good" : state.startsWith("stale") || state.includes("unconfirmed") ? "warn" : "";
    return `<div><a href="#/bayes/study/${encodeURIComponent(s.id)}/live${s.root ? `?root=${encodeURIComponent(s.root)}` : ""}">${esc(s.name || s.question || s.id)}</a>
      ${pill(state.replace(/_/g, " "), cls)} <span class="muted mono" style="font-size:0.74rem">${esc(s.root_label || "")}${s.revision != null ? ` · rev ${esc(s.revision)}` : ""}</span></div>`;
  }).join("")}</div>`;
}

const _worseWobble = r => r.hold?.h_wobble == null || r.hold?.v_wobble == null ? null : Math.max(r.hold.h_wobble, r.hold.v_wobble);
const _runBox = r => r.dims ? r.dims.mouth_w_mm * r.dims.mouth_h_mm * r.dims.depth_mm : null;
const _runGain = r => r.seed_j > 0 && r.seed_j < 900 && r.best_j != null ? 1 - r.best_j / r.seed_j : null;

/** What the Runs list can be ordered by: [name in the menu, value of a row, whether big values come first]. */
const RUN_SORTS = {
  active: ["Recently active", r => r.last || r.started, true],
  date:   ["Newest first", r => r.started, true],
  steady: ["Steadiest beam", _worseWobble, false],            // judged on each run's worse plane
  h:      ["Steadiest horizontal", r => r.hold?.h_wobble, false],
  v:      ["Steadiest vertical", r => r.hold?.v_wobble, false],
  size:   ["Smallest horn", _runBox, false],
  score:  ["Best score, by brief", r => r.best_j, false],
  change: ["Most improved on its start", _runGain, true],
  solves: ["Most solves", r => r.n, true],
  name:   ["Name", r => String(r.name || r.id), false],
  family: ["Family", r => r.family, false],
  brief:  ["Brief", r => r.brief, false],
};

/** Runs in the asked order, as [heading, rows] blocks. Only a score sort needs headings: scores compare
 *  inside one identity (brief, objective version, fidelity, optimizer), so each identity is its own block and
 *  the block with the newest work comes first. A row without the value sorts last in either direction. */
function orderRuns(rows, sort, flipped = false) {
  const [, value, bigFirst] = RUN_SORTS[sort] || RUN_SORTS.active;
  const sign = bigFirst !== flipped ? -1 : 1;
  const cmp = (a, b) => {
    const x = value(a), y = value(b);
    if (x == null || y == null) return (x == null) - (y == null);
    return sign * (typeof x === "string" ? x.localeCompare(y) : x - y);
  };
  if (sort !== "score") return [["", [...rows].sort(cmp)]];
  const blocks = new Map();
  for (const r of rows) {
    const key = scoreIdentity(r);
    if (!blocks.has(key)) blocks.set(key, []);
    blocks.get(key).push(r);
  }
  const newest = list => list.reduce((t, r) => { const x = String(r.last || r.started || ""); return x > t ? x : t; }, "");
  return [...blocks.values()].sort((a, b) => newest(b).localeCompare(newest(a)))
    .map(list => [blocks.size > 1 ? `${scoreIdentityLabel(list[0])} · ${optimizerLabel(list[0].algorithm)}` : "", list.sort(cmp)]);
}

/** Every typed word must appear somewhere in what identifies the run. */
function runMatchesText(r, text) {
  const hay = [r.name, r.id, r.family, r.generator, r.brief, r.best_hash, optimizerLabel(r.algorithm), r.study_id, r.package_id]
    .filter(Boolean).join(" ").toLowerCase();
  return String(text || "").toLowerCase().split(/\s+/).every(w => hay.includes(w));
}

/** A long name cut in its middle, because the names here differ at the end as often as at the start. */
function midCutHtml(text, tail = 14) {
  const s = String(text ?? ""), at = s.length - tail;
  return at < 4 ? esc(s) : `<span class="mid-cut"><span>${esc(s.slice(0, at))}</span><span>${esc(s.slice(at))}</span></span>`;
}

/** Today's work in elapsed time, anything older as a date. */
function whenText(iso) {
  const t = new Date(iso);
  if (!iso || isNaN(t)) return "–";
  if (Date.now() - t < 86400000) return timeSince(iso);
  const day = t.toLocaleDateString("en-US", { month: "short", day: "numeric" });
  return t.getFullYear() === new Date().getFullYear() ? `${day} ${String(t.getHours()).padStart(2, "0")}:${String(t.getMinutes()).padStart(2, "0")}` : `${day} ${t.getFullYear()}`;
}

function runRowHtml(r, fav, sort = "active") {
  const live = rowIsLive(r), study = isStudyRow(r);
  const href = study ? r.study_href || `#/bayes/study/${encodeURIComponent(r.id)}/overview` : `#/run/${r.id}`;
  const short = /-([0-9a-f]{6})$/.exec(r.id)?.[1];
  const failed = study ? 0 : r.n - r.n_ok;
  const tags = [
    live && !study ? pill("running", "good") : "",
    study ? pill(`study · ${String(r.status || r.state || "unknown").replace(/_/g, " ")}`, "") : "",
    !study && r.algorithm && r.algorithm !== "cma" ? `<span class="pill${r.mirror_state ? " warn" : ""}" title="${esc(`optimizer that proposed these designs${
      r.mirror_state === "unresolved" ? "; the study this run was copied from is not in this folder" : r.mirror_state === "ambiguous" ? "; more than one run matches its study, so they are listed separately" : ""}`)}">${esc(optimizerLabel(r.algorithm))}</span>` : "",
    r.mode === "verify" ? `<span class="pill warn" title="${esc(r.verify_of_run_id ? `Re-solved designs of ${r.verify_of_run_id} at higher resolution` : "One design solved at higher resolution; no parent run in this folder")}">verify</span>`
      : r.has_inline_verify || r.has_verify_runs ? `<span class="run-ok" title="Some of its designs were re-solved at higher resolution" aria-label="has verified designs">✓<span> verified</span></span>` : "",
    !study && r.study_href ? `<a class="pill" href="${esc(r.study_href)}" title="${esc(r.study_detail || "The study this run belongs to")}">study</a>` : ""].join("");
  const score = `<span class="muted">${esc(String(r.score_label || "").replace(/^J (v\d+)$/, "$1"))}</span> <b>${fmt(r.best_j)}</b>`;
  const ch = study ? "–" : betterPct(r.seed_j, r.best_j);
  return `<tr class="run-row${live ? " run-live" : !study && ch === "no change" && r.n > 1 ? " row-flat" : ""}" data-href="${esc(href)}">
    <td class="cut" title="started ${esc(r.started || "–")}, last result ${esc(r.last || "–")}">${live ? `<span class="live-dot" title="writing results now">●</span> ` : ""}${esc(whenText(sort === "date" ? r.started : r.last || r.started))}</td>
    <td><div class="run-name"><a href="${esc(href)}" title="${esc(r.name)} (${esc(r.id)})">${esc(r.name)}</a>${favoriteMarkHtml(fav)}${short ? `<span class="mono muted">${short}</span>` : ""}${tags ? `<span class="run-tags">${tags}</span>` : ""}</div></td>
    <td>${holdPlaneHtml(r.hold, "h", { letter: false, bar: true })}</td><td>${holdPlaneHtml(r.hold, "v", { letter: false, bar: true })}</td>
    <td class="r">${r.dims ? esc(dimStr(r.dims).replaceAll(" mm", "")) : "–"}</td>
    <td class="r" title="${esc(scoreIdentityLabel(r))}">${score}</td>
    <td class="r ${ch.endsWith("better") ? "good-text" : "muted"}" title="${study ? "A study has no starting design to compare with" : `start ${esc(r.seed_j < 900 ? fmt(r.seed_j) : "failed")}, best ${esc(fmt(r.best_j))}`}">${ch.replace(" %", "%")}</td>
    <td class="r cut"${failed ? ` title="${failed.toLocaleString()} of ${r.n.toLocaleString()} did not solve"` : ""}>${study ? `${Number(r.n || 0).toLocaleString()} calls` : solvesProgressHtml(r)}${failed ? ` · <span class="${failed > r.n / 2 ? "warn-text" : "muted"}">${(failed / r.n * 100).toFixed(0)}% failed</span>` : ""}</td>
    <td class="cut" title="${esc([r.family, r.generator].filter(Boolean).join(" · "))}">${esc(r.family)}</td>
    <td class="cut" title="${esc(r.brief || "no brief")}">${midCutHtml(r.brief)}</td></tr>`;
}

const RUN_ROWS_FIRST = 250;     // rows drawn before "Show all"; the filters always search every run

/** Build the Runs page once and return `show(data)`, so a fresher answer updates the rows without taking the
 *  text the user is typing. Filters and order live in the link: Back, a bookmark and a reload keep them. */
function mountRunsList(ROOT, query) {
  const q = new URLSearchParams(query);
  let data = null, all = false;
  ROOT.innerHTML = `
    <div class="stack" style="gap:14px">
      <div class="page-head"><h2>Runs</h2><span id="runs-count" class="muted" role="status"></span><span class="sp"></span>
        <a class="btn" href="#/bayes/studies">Bayesian studies</a><a class="btn primary" href="#/launch">New run →</a></div>
      <div id="runs-now"></div>
      <div class="filter-bar runs-filter">
        <input id="run-filter" name="q" type="search" placeholder="Name, id, design hash, brief, family…" aria-label="filter runs" autocomplete="off">
        <select id="run-filter-brief" name="brief" aria-label="filter by brief"></select>
        <select id="run-filter-family" name="family" aria-label="filter by family"></select>
        <select id="run-filter-mode" name="mode" aria-label="filter by run mode"></select>
        <select id="run-filter-algo" name="algo" aria-label="filter by optimizer"></select>
        <select id="run-filter-version" name="v" aria-label="filter by objective version"></select>
        <label class="fav-filter" title="Runs whose id or best design you starred"><input type="checkbox" id="run-filter-fav" name="fav"> <span class="fav-mark" style="margin:0">★</span> <span id="run-fav-n">Favorites</span></label>
        <select id="run-sort" name="sort" class="sort-sel" aria-label="sort runs">${Object.entries(RUN_SORTS).map(([k, [label]]) => `<option value="${k}">${esc(label)}</option>`).join("")}</select>
      </div>
      <div class="tbl-wrap runs-wrap">
        <table id="runs-table">
          <thead><tr>
            <th>Started</th><th>Name</th>
            <th data-sort="h">${tip("held_angle", "H held")}</th><th data-sort="v">${tip("held_angle", "V held")}</th>
            <th class="r" data-sort="size">W × H × D mm</th>
            <th class="r" data-sort="score">${tip("J", "Score")}</th>
            <th class="r" data-sort="change">Change</th>
            <th class="r" data-sort="solves">Solves done / remaining</th>
            <th>Family</th><th>Brief</th>
          </tr></thead>
          <tbody id="runs-tbody"></tbody>
        </table>
      </div>
    </div>`;
  const $ = id => ROOT.querySelector("#" + id);
  const fields = [...ROOT.querySelectorAll(".runs-filter [name]")], tbody = $("runs-tbody");
  const heads = [...ROOT.querySelectorAll("#runs-table th")];
  [["active", 0], ["name", 1], ["family", 8], ["brief", 9]].forEach(([k, i]) => { heads[i].dataset.sort = k; });

  const setOptions = (id, name, options) => {
    // A filter from the link stays selected even when no run has that value, so the empty list explains itself.
    const want = $(id).value || q.get(name) || "";
    if (want && !options.some(([v]) => v === want)) options.push([want, `${want} (0)`]);
    $(id).innerHTML = options.map(([v, t]) => `<option value="${esc(v)}">${esc(t)}</option>`).join("");
    $(id).value = want;
  };
  const counted = (rows, of) => {
    const n = new Map();
    for (const r of rows) { const v = of(r); if (v != null && v !== "") n.set(String(v), (n.get(String(v)) || 0) + 1); }
    return [...n].sort((a, b) => a[0].localeCompare(b[0], undefined, { numeric: true }));
  };

  const render = () => {
    const f = Object.fromEntries(fields.map(el => [el.name, el.type === "checkbox" ? el.checked : el.value]));
    const favOf = r => favoriteForRun(data.favs, r.id, r.best_hash);
    const rows = data.rows.filter(r => (!f.fav || favOf(r)) && runModeMatches(r, f.mode) && optimizerMatches(r, f.algo)
      && (!f.brief || r.brief === f.brief) && (!f.family || r.family === f.family)
      && (!f.v || objectiveVersionOf(r) === Number(f.v)) && runMatchesText(r, f.q));
    const flipped = q.get("flip") === "1";
    const blocks = orderRuns(rows, f.sort, flipped);
    if (f.sort === "active" && !flipped) blocks[0][1].sort((a, b) => rowIsLive(b) - rowIsLive(a));   // working now comes first
    let room = all ? Infinity : RUN_ROWS_FIRST;
    const html = blocks.map(([heading, list]) => {
      const shown = list.slice(0, Math.max(0, room)); room -= shown.length;
      return shown.length ? (heading ? `<tr class="run-group"><th colspan="10" scope="rowgroup">${esc(heading)} <span class="muted">· ${list.length} run${list.length === 1 ? "" : "s"}</span></th></tr>` : "")
        + shown.map(r => runRowHtml(r, favOf(r), f.sort)).join("") : "";
    }).join("");
    const filtered = rows.length < data.rows.length, hidden = all ? 0 : Math.max(0, rows.length - RUN_ROWS_FIRST);
    tbody.innerHTML = html + (hidden ? `<tr><td colspan="10"><button type="button" class="btn" data-all>Show ${hidden.toLocaleString()} more</button></td></tr>` : "")
      || `<tr><td colspan="10" class="muted" style="text-align:center;padding:24px">${data.rows.length ? `No run matches these filters. <button type="button" class="btn" data-clear>Clear them</button>`
        : `No runs in this folder yet. <a href="#/launch">Launch a search →</a>`}</td></tr>`;
    $("runs-count").innerHTML = filtered ? `${rows.length.toLocaleString()} of ${data.rows.length.toLocaleString()} · <button type="button" class="linkish" data-clear>clear filters</button>` : data.rows.length.toLocaleString();
    heads[0].textContent = f.sort === "date" ? "Started" : "Updated";      // the column shows what it is ordered by
    heads[0].dataset.sort = f.sort === "date" ? "date" : "active";
    const bigFirst = RUN_SORTS[f.sort][2] !== flipped;
    for (const th of heads) th.setAttribute("aria-sort", th.dataset.sort === f.sort ? (bigFirst ? "descending" : "ascending") : "none");
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries(f)) if (v && !(k === "sort" && v === "active")) p.set(k, v === true ? "1" : v);
    if (flipped) p.set("flip", "1");
    if (ROOT === currentRoot()) history.replaceState(history.state, "", "#/runs" + (String(p) ? "?" + p : ""));
  };
  const sortBy = key => { q.set("flip", key === $("run-sort").value && q.get("flip") !== "1" ? "1" : ""); $("run-sort").value = key; render(); };

  for (const th of heads) {
    th.tabIndex = 0; th.classList.add("sortable");
    th.addEventListener("click", () => sortBy(th.dataset.sort));
    th.addEventListener("keydown", ev => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); sortBy(th.dataset.sort); } });
  }
  for (const el of fields) el.addEventListener(el.type === "search" ? "input" : "change", () => { if (el.name === "sort") q.delete("flip"); render(); });
  ROOT.addEventListener("click", ev => {
    if (ev.target.closest("[data-clear]")) { for (const el of fields) if (el.name !== "sort") el.type === "checkbox" ? el.checked = false : el.value = ""; return render(); }
    if (ev.target.closest("[data-all]")) { all = true; return render(); }
    const row = ev.target.closest("tr[data-href]");
    if (row && !ev.target.closest("a,button") && !String(getSelection())) location.hash = row.dataset.href;
  });

  return { show(fresh) {
    const first = !data;
    data = fresh;
    const rows = data.rows, n = f => rows.filter(f).length;
    const pick = (blank, pairs, label = v => v) => [["", blank], ...pairs.map(([v, c]) => [v, `${label(v)} (${c})`])];
    setOptions("run-filter-brief", "brief", pick("All briefs", counted(rows, r => r.brief)));
    setOptions("run-filter-family", "family", pick("All families", counted(rows, r => r.family)));
    setOptions("run-filter-mode", "mode", [["", "Every kind"], ["screen", `Screen (${n(r => runModeMatches(r, "screen"))})`], ["verify", `Verify (${n(r => runModeMatches(r, "verify"))})`],
      ["has_verify", `With verified designs (${n(r => runModeMatches(r, "has_verify"))})`], ["study", `Studies (${n(isStudyRow)})`]]);
    // "bo" is both one recorded optimizer name and the filter for all Bayesian ones; the menu offers the filter.
    const algos = counted(rows, r => r.algorithm || "cma").filter(([a]) => a !== "bo");
    setOptions("run-filter-algo", "algo", [...pick("All optimizers", algos, optimizerLabel), ["bo", `Any Bayesian (${n(isBoRun)})`]]);
    setOptions("run-filter-version", "v", pick("All score versions", counted(rows, objectiveVersionOf).reverse(), v => `J v${v}`));
    const starred = n(r => favoriteForRun(data.favs, r.id, r.best_hash));
    $("run-fav-n").textContent = data.favs?.error ? "Favorites unreadable" : `Favorites (${starred})`;
    $("run-filter-fav").disabled = !starred && !$("run-filter-fav").checked;
    if (first) {
      $("run-filter").value = q.get("q") || ""; $("run-filter-fav").checked = q.get("fav") === "1";
      $("run-sort").value = q.get("sort") in RUN_SORTS ? q.get("sort") : "active";
    }
    const c = data.counts;
    $("runs-now").innerHTML = nightRunningCardHtml(data.status) + studiesOnNightHtml(data.studies, data.status)
      + (c?.ambiguous ? `<p class="warn-text" role="note">${c.ambiguous} stud${c.ambiguous === 1 ? "y matches" : "ies match"} more than one run folder, so each is listed on its own row.</p>` : "");
    render();
  } };
}

/** Pure: <option>s for the Compare pickers, filtered by free text (name/family/brief/id) and
 *  optionally restricted to one brief; `keep` (a selected run id) is always included. */
function compareOptionsHtml(runs, q, brief, keep = "") {
  const needle = String(q || "").trim().toLowerCase();
  return (runs || []).filter(r => r.id === keep || (
      (!brief || r.brief === brief) &&
      (!needle || [r.name, r.family, r.brief, r.id, optimizerLabel(r.algorithm)].some(v => String(v || "").toLowerCase().includes(needle)))))
    .map(r => `<option value="${esc(r.id)}">${esc(r.name)} · ${esc(optimizerLabel(r.algorithm))} · ${esc(r.brief || "no brief")} · ${esc(jVersionLabel(r))} best ${fmt(r.best_j)}${r.mode === "verify" ? " · verify" : ""} — ${esc(r.id)}</option>`)
    .join("");
}

/** A run is live when its newest row is under 2 minutes old (a run with no rows is NOT live). */
function runIsLive(r) {
  if (!r || !r.last) return false;
  const t = new Date(r.last).getTime();
  return isFinite(t) && (Date.now() - t) < 120000;
}

/** Mode filter: "" all, "screen", "verify", "has_verify" (inline verify folder or a linked verify run). */
function runModeMatches(r, mode) {
  if (isStudyRow(r)) {
    if (mode === "" || mode === "study") return true;
    if (mode === "screen") return r.best_j != null;
    if (mode === "has_verify") return r.best_verify_j != null;
    return false;
  }
  if (!mode) return true;
  if (mode === "study") return false;
  const isVerify = r.mode === "verify";
  if (mode === "verify") return isVerify;
  if (mode === "screen") return !isVerify;
  if (mode === "has_verify") return !!r.has_inline_verify || !!r.has_verify_runs;
  return true;
}

/** Pills after a run's name: running · verify · verified designs (pure). */
/** Optimizer labels (2026-11-19). BO/TuRBO study solves appear as ordinary runs through the
 *  mirror folders written by tools/night_queue/mirror_bo_studies.py (run.json ``algorithm``). */
const OPTIMIZER_LABELS = { cma: "CMA-ES", cma_me: "CMA-ME", turbo: "TuRBO", scalar: "BO scalar",
                           pareto: "BO Pareto", bo: "BO" };

/** Stage 2 score identity: F (home fitness) and J versions are never one axis.  Brief, source and
 *  fidelity are part of the key, so a J from a different brief/fidelity is not ranked alongside. */
function scoreIdentity(r) {
  if (!r) return "unknown";
  const base = r.score_key || (r.fitness ? `F:${r.fitness}` : `J:v${objectiveVersionOf(r)}`);
  return [base, r.score_profile || r.algorithm || "", r.brief || "",
          r.score_source || (r.source_study ? "mirror" : "run_folder"),
          r.score_fidelity || r.mode || ""].join("|");
}
function scoreIdentityLabel(r) {
  const base = r && r.score_label ? r.score_label
    : (r && r.fitness ? `F ${r.fitness}` : jVersionLabel(r));
  const bits = [base, r && r.brief ? String(r.brief) : null,
    r && (r.score_fidelity || r.mode) ? String(r.score_fidelity || r.mode) : null].filter(Boolean);
  return bits.join(" · ");
}
function isStudyRow(r) { return r && r.record_kind === "study"; }
function rowIsLive(r) {
  if (isStudyRow(r)) return ["executing", "preparing", "queued"].includes(String(r.status || ""));
  return runIsLive(r);
}
const BO_ALGOS = new Set(["turbo", "scalar", "pareto", "bo"]);
function optimizerLabel(a) { return OPTIMIZER_LABELS[a || "cma"] || String(a); }
function isBoRun(r) { return BO_ALGOS.has(r && r.algorithm); }
function optimizerMatches(r, f) {
  if (!f) return true;
  if (f === "bo") return isBoRun(r);
  return (r.algorithm || "cma") === f;
}

function runModeBadgesHtml(r, live) {
  const out = [];
  if (live) out.push(pill("running", "good"));
  out.push(`<span class="pill algo-${esc(isBoRun(r) ? "bo" : "cma")}" title="optimizer that proposed these designs">${esc(optimizerLabel(r.algorithm))}</span>`);
  if (r.mode === "verify") out.push(pill("verify", "warn"));
  else if (r.has_inline_verify || r.has_verify_runs) out.push(pill("verified designs", "good"));
  return out.join(" ");
}

/** "↳ verification of <parent>" for a verify run (pure). A verify run without a parent in this
 *  runs folder is either a single-design verification (search --mode verify) or one whose parent
 *  was moved/deleted; the summary cannot tell those apart, so the line says exactly that. */
function runParentLineHtml(r) {
  if (r.mode !== "verify") return "";
  if (r.verify_of_run_id)
    return `<br><span style="font-size:0.72rem">↳ verification of <a href="#/run/${esc(r.verify_of_run_id)}" onclick="event.stopPropagation()" class="mono">${esc(r.verify_of_run_id)}</a></span>`;
  return `<br><span class="muted" style="font-size:0.72rem">↳ single-design verification · no parent run in this folder</span>`;
}

// ── View 3 detail: Run detail ──────────────────────────────────────

// -- WP11b: CMA-ME quality-diversity atlas (read-only, plain canvas) -----------
// Data: GET /api/archive/<run> (data.py::run_archive) over the pinned archive_heatmap.json:
//   {bins: [bins_h, bins_v], ranges: {h: [lo, hi], v: [lo, hi]},
//    cells: [{h_center, v_center, objective, design_hash}],
//    descriptors: {h: name, v: name}}   (occupied bins only; descriptors may be absent)
// A plain cma run has no such file: the endpoint reports available:false and this view says so.
async function viewRunArchive(id) {
  const ROOT = currentRoot();     // this view's own container (see route())
  ROOT.innerHTML = `<p class="muted">Loading the quality-diversity atlas…</p>`;
  let A;
  try { A = await api("/api/archive/" + encodeURIComponent(id)); }
  catch (e) { ROOT.innerHTML = errBanner(e.message); return; }
  if (!A.available) {
    ROOT.innerHTML = `<div class="stack" style="gap:12px">
      <div class="eyebrow">Quality-diversity atlas</div><h2>${esc(id)}</h2>
      <p class="muted">This run has no atlas. Only a CMA-ME search (<code>search.algorithm: cma_me</code>)
        writes <code>archive_heatmap.json</code>; a plain cma run never does.</p>
      <p><a href="#/run/${esc(id)}">← back to the run</a></p></div>`;
    return;
  }
  const bins = A.bins || [1, 1], rng = A.ranges || {};
  const nbH = Math.max(1, Math.trunc(bins[0]) || 1), nbV = Math.max(1, Math.trunc(bins[1]) || 1);
  const axH = Array.isArray(rng.h) ? rng.h.map(Number) : [0, 180];
  const axV = Array.isArray(rng.v) ? rng.v.map(Number) : [0, 180];
  const cells = (A.cells || []).filter(c => c && isFinite(c.h_center) && isFinite(c.v_center)
                                            && isFinite(c.objective));
  if (!cells.length) {
    ROOT.innerHTML = `<div class="stack" style="gap:12px">
      <div class="eyebrow">Quality-diversity atlas</div><h2>${esc(id)}</h2>
      <p class="muted">The archive has no occupied bins yet.</p>
      <p><a href="#/run/${esc(id)}">← back to the run</a></p></div>`;
    return;
  }
  const totalBins = nbH * nbV, coverage = totalBins ? cells.length / totalBins : 0;
  const evals = A.stats && A.stats.total_evals != null ? A.stats.total_evals : null;
  // G2 (plan §3.1): the atlas header surfaces the run's run.json.qd provenance (algorithm,
  // descriptor meanings, coverage, non-cached evals) from the C-1 run payload. An absent qd
  // block (older CMA-ME runs) keeps the header exactly as committed — and the canvas code below
  // is untouched by this addition.
  let QD = null;
  try { QD = (await api("/api/run/" + encodeURIComponent(id))).qd || null; } catch { QD = null; }
  const jmin = Math.min(...cells.map(c => c.objective)), jmax = Math.max(...cells.map(c => c.objective));
  const labH = (A.descriptors && A.descriptors.h) || "descriptor (h)";
  const labV = (A.descriptors && A.descriptors.v) || "descriptor (v)";
  ROOT.innerHTML = `<div class="stack" style="gap:16px">
    <div><div class="eyebrow">Quality-diversity atlas · CMA-ME</div><h2>${esc(id)}</h2>
      <p class="muted" style="margin:2px 0 0">${cells.length} of ${totalBins} bins occupied
        (${fmtPct(coverage * 100)}${evals != null ? ", " + esc(evals) + " evaluations" : ""}).
        Axes: <code>${esc(labH)}</code> (horizontal) × <code>${esc(labV)}</code> (vertical), degrees.
        Hollow cells never held an evaluated design.
        <a href="#/run/${esc(id)}">← back to the run</a></p>
      ${qdProvenanceCaption(QD)}</div>
    <div class="fig"><h3>Archive: best objective per descriptor bin</h3>
      <div class="cap">Colour: objective J (lower is better, brightest). Hover a cell for its descriptor
        centre, objective and design hash.</div>
      <canvas id="qd-canvas" width="720" height="540" style="max-width:100%"></canvas>
      <div class="legend" style="align-items:center">
        <span class="mono">worst J ${fmt(jmax, 3)}</span>
        <canvas id="qd-cbar" style="width:180px;height:10px;border:1px solid var(--rule)"></canvas>
        <span class="mono">best J ${fmt(jmin, 3)}</span>
      </div>
      <div id="qd-hover" class="mono muted" style="min-height:1.2em"></div></div>
  </div>`;
  drawCbar(document.getElementById("qd-cbar"));
  const cv = document.getElementById("qd-canvas"), g = cv.getContext("2d");
  const padL = 78, padB = 58, padT = 16, padR = 20;
  const W = cv.width - padL - padR, H = cv.height - padT - padB;
  const cw = W / nbH, ch = H / nbV;
  // descriptor value -> bin index, clamped: a cell centre at the top edge lands in the last bin
  const binOf = (v, ax, n) => {
    if (!(ax[1] > ax[0])) return 0;
    return Math.max(0, Math.min(n - 1, Math.floor((v - ax[0]) / (ax[1] - ax[0]) * n)));
  };
  const byBin = new Map();
  for (const c of cells) {
    const key = binOf(c.h_center, axH, nbH) + "," + binOf(c.v_center, axV, nbV);
    const old = byBin.get(key);                       // one elite per bin by contract; keep the best anyway
    if (!old || c.objective < old.objective) byBin.set(key, c);
  }
  g.fillStyle = css("--surface") || "#15181c"; g.fillRect(padL, padT, W, H);
  g.strokeStyle = css("--rule") || "#333"; g.lineWidth = 1;
  for (let i = 0; i <= nbH; i++) {
    const x = padL + i * cw; g.beginPath(); g.moveTo(x, padT); g.lineTo(x, padT + H); g.stroke();
  }
  for (let j = 0; j <= nbV; j++) {
    const y = padT + j * ch; g.beginPath(); g.moveTo(padL, y); g.lineTo(padL + W, y); g.stroke();
  }
  for (const [key, c] of byBin) {
    const [i, j] = key.split(",").map(Number);
    const t = jmax > jmin ? (c.objective - jmin) / (jmax - jmin) : 0.5;
    const [rr, gg, bb] = cmap(1 - t);                 // t = 0 (best objective) -> bright/warm end
    g.fillStyle = `rgb(${rr},${gg},${bb})`;
    g.fillRect(padL + i * cw + 1, padT + H - (j + 1) * ch + 1, cw - 2, ch - 2);
  }
  g.fillStyle = css("--label") || "#aaa"; g.font = "11px monospace";
  g.textAlign = "center"; g.textBaseline = "top";
  const stepH = Math.max(1, Math.round(nbH / 6)), stepV = Math.max(1, Math.round(nbV / 5));
  for (let i = 0; i < nbH; i += stepH) {
    const c = axH[0] + (i + 0.5) * (axH[1] - axH[0]) / nbH;
    g.fillText(fmtDeg(c), padL + (i + 0.5) * cw, padT + H + 6);
  }
  g.textAlign = "right"; g.textBaseline = "middle";
  for (let j = 0; j < nbV; j += stepV) {
    const c = axV[0] + (j + 0.5) * (axV[1] - axV[0]) / nbV;
    g.fillText(fmtDeg(c), padL - 6, padT + H - (j + 0.5) * ch);
  }
  g.textAlign = "center"; g.textBaseline = "alphabetic";
  g.fillText(labH, padL + W / 2, cv.height - 10);
  g.save(); g.translate(14, padT + H / 2); g.rotate(-Math.PI / 2);
  g.fillText(labV, 0, 0); g.restore();
  const hover = document.getElementById("qd-hover");
  cv.onmousemove = ev => {
    const b = cv.getBoundingClientRect();
    const x = (ev.clientX - b.left) * cv.width / b.width - padL;
    const y = padT + H - (ev.clientY - b.top) * cv.height / b.height;
    const i = Math.floor(x / cw), j = Math.floor(y / ch);
    if (i < 0 || j < 0 || i >= nbH || j >= nbV) { hover.textContent = ""; return; }
    const c = byBin.get(i + "," + j);
    hover.textContent = c
      ? `bin [${i}, ${j}] · ${labH} ${fmtDeg(c.h_center)} · ${labV} ${fmtDeg(c.v_center)} · J ${fmt(c.objective, 4)} · design ${String(c.design_hash || "").slice(0, 12)}`
      : `bin [${i}, ${j}] · empty`;
  };
  cv.onmouseleave = () => { hover.textContent = ""; };
}

// ── Provenance strips · GUI plan phases G1–G4 (contracts C-1/C-2, badge matrix §7) ──────
// Honesty rules: a badge renders ONLY when its source key exists in the payload (identity keys
// backend + freqs_hz are always present and show the baseline group, exactly like /api/compare;
// every other key renders only when the run is non-default — never an empty shell, never a
// default claim); every number is traceable through the badge's title tooltip, which names the
// exact key path the value was read from (solve_group.* / run.json.restarts /
// run_detail.search_restarts.*). These helpers are pure (no DOM) and exported for offline node
// tests (tests/test_gui_brief_authoring.py), mirroring the view3d.js::mirrorMesh precedent.

function _trimNum(v) {                      // 3000 -> "3", 2500 -> "2.5", 2.0 -> "2", 0.25 -> "0.25"
  const n = Number(v);
  if (!isFinite(n)) return String(v);
  return Number.isInteger(n) ? String(n) : String(+n.toFixed(2));
}

function _jsonish(v) {                      // tooltip value: scalar as text, objects/arrays as JSON
  if (v == null || typeof v !== "object") return String(v);
  try { return JSON.stringify(v); } catch { return String(v); }
}

/** One provenance badge row (pure). `group` holds only non-default provenance keys, in the C-2
 *  fingerprint vocabulary of data.py::_solve_group_fingerprint, so the run-detail extractor and
 *  the compare view's server groups share this builder. `prefix`/`tips` name the source paths in
 *  the tooltips ("group_a." for compare sides; explicit paths for run detail). */
function renderProvenanceBadges(group, prefix = "", tips = {}) {
  const g = (group && typeof group === "object") ? group : {};
  const src = (tips && typeof tips === "object") ? tips : {};
  const out = [];
  const bad = (key, text) => out.push(
    `<span class="pill" title="${esc(prefix + (src[key] || key) + " = " + _jsonish(g[key]))}">${esc(text)}</span>`);
  // Order follows the plan §7 badge matrix, with the C-2 identity keys (backend, freqs_hz) at the
  // front: the compare sides always carry both, so their badge row shows the baseline group.
  if (g.backend) bad("backend", String(g.backend));
  if (g.freqs_hz && typeof g.freqs_hz === "object") {
    const idt = g.freqs_hz, parts = [];
    if (idt.mode) parts.push(String(idt.mode));
    if (idt.band_lo_hz != null && idt.band_hi_hz != null) parts.push(`${_trimNum(idt.band_lo_hz)}–${_trimNum(idt.band_hi_hz)} Hz`);
    if (idt.verify_points_per_octave != null) parts.push(`${idt.verify_points_per_octave}/oct verify`);
    if (parts.length) bad("freqs_hz", `grid ${parts.join(" ")}`);
  }
  if (g.cuda_fused === true) bad("cuda_fused", "fused CUDA");
  if (g.near_correction && g.solve_precision != null) bad("near_correction", `near-corrected · ${g.solve_precision}`);
  else if (g.near_correction) bad("near_correction", "near-corrected");
  else if (g.solve_precision != null) bad("solve_precision", `${g.solve_precision} precision`);
  if (g.source_profile_alpha != null && Number(g.source_profile_alpha) !== 0) {
    bad("source_profile_alpha", `source plug α=${_trimNum(g.source_profile_alpha)}${g.source_profile ? ` (${g.source_profile})` : ""}`);
  }
  if (g.source_motion && g.source_motion !== "normal") bad("source_motion", `source motion ${g.source_motion}`);
  if (g.mesh_policy) {
    const e = Array.isArray(g.band_edges_hz) ? g.band_edges_hz : [];
    const tail = e.length
      ? (e.every(x => Number(x) >= 1000)
          ? e.map(x => _trimNum(Number(x) / 1000)).join("/") + " k"
          : e.map(x => fmtHz(Number(x))).join("/"))
      : "";
    bad("mesh_policy", tail ? `band-split ${tail}` : String(g.mesh_policy));
  }
  if (g.rear_res_factor != null && Number(g.rear_res_factor) !== 1) bad("rear_res_factor", `rear ×${_trimNum(g.rear_res_factor)}`);
  if (g.mounting) {
    const mnt = (typeof g.mounting === "object" && g.mounting) || { type: String(g.mounting) };
    if (mnt.type) bad("mounting", `${mnt.type}${mnt.depth_mm != null ? ` d=${_trimNum(mnt.depth_mm)} mm` : ""}`);
  }
  if (g.cad_route === true) bad("cad_route", "cad STEP");   // geometry source: the mesh came from a CAD STEP body
  if (g.objective_version != null && Number(g.objective_version) !== 1) bad("objective_version", `J v${_trimNum(g.objective_version)}`);
  if (g.qd_algorithm) bad("qd_algorithm", g.qd_algorithm === "cma_me" ? "CMA-ME" : String(g.qd_algorithm));
  if (g.restarts_count != null && Number(g.restarts_count) > 0) {
    const mode = typeof g.restarts_mode === "string" ? g.restarts_mode.toUpperCase() : "";
    bad("restarts_count", `${mode || "restarts"} ×${_trimNum(g.restarts_count)}`);
  }
  return out.join(" ");
}

/** The provenance group of one /api/run/<id> payload (pure): read straight from the reader's
 *  `solve_group` (data.py::run_detail) — the same fingerprint /api/compare exposes as
 *  group_a/group_b — so run detail and the compare view share one badge vocabulary and one set
 *  of tooltip paths. The restart count rides the C-1 restarts array; restart mode/max ride the
 *  reader's `search_restarts` (absent when config.yaml carries no valid search.restarts — then
 *  the badge never claims a mode). Returns {group, tips}; tips[key] names the exact key path. */
function runProvenanceGroup(d) {
  const g = {}, tips = {};
  const sg = (d && typeof d.solve_group === "object" && d.solve_group) || null;
  if (sg) for (const k of Object.keys(sg)) { g[k] = sg[k]; tips[k] = "solve_group." + k; }
  if (Array.isArray(d && d.restarts) && d.restarts.length) {
    g.restarts_count = d.restarts.length; tips.restarts_count = "run.json.restarts";
    const sr = (d && typeof d.search_restarts === "object" && d.search_restarts) || null;
    if (sr && sr.mode) {
      g.restarts_mode = sr.mode; tips.restarts_mode = "run_detail.search_restarts.mode";
      if (sr.max != null) { g.restarts_max = sr.max; tips.restarts_max = "run_detail.search_restarts.max"; }
    }
  }
  return { group: g, tips };
}

/** The restart schedule card (G2, plan §3.2): one text-pill row per entry of the C-1 `restarts`
 *  array (as-is), the honest empty state when only older pycma logs exist, and nothing at all for
 *  a non-restart run (absence stays honest). Pure; returns HTML. */
function restartScheduleHtml(d, id) {
  const runs = Array.isArray(d && d.restarts) ? d.restarts : [];
  const dirs = Array.isArray(d && d.restart_dirs) ? d.restart_dirs.filter(x => typeof x === "string" && x) : [];
  if (!runs.length && !dirs.length) return "";   // absence = not a restart run — render nothing
  const runId = String(id || (d && d.summary && d.summary.id) || "");
  // pycma logs: when the reader lands its cma_files listing (contract [{path, name, size}], sorted,
  // [] when none) the caption becomes clickable chips on the LIVE C-5 raw log route — every name is
  // a listed file, none invented. Listing absent (reader not landed) => the URL-shape caption with
  // its parenthetical; listing present but empty => the honest "no files there" caption, no note.
  const hasCmaListing = !!(d && Array.isArray(d.cma_files));
  const cmaFiles = hasCmaListing
    ? d.cma_files.filter(f => f && typeof f === "object" && typeof f.path === "string" && f.path) : [];
  const logChips = cmaFiles.map(f =>
    `<a class="pill" href="/runs/${esc(runId)}/${esc(f.path)}" download` +
    ` title="pycma log · ${esc(f.path)}${f.size != null ? " · " + esc(f.size) + " bytes" : ""}">↓ ${esc(f.name || f.path.split("/").pop())}</a>`)
    .join(" ");
  const logs = logChips
    ? `<div class="hint" style="margin:6px 0 0">pycma logs (raw, never parsed; each file serves by its exact name): ` +
      `<span class="pill-row" style="display:inline-flex;vertical-align:middle">${logChips}</span></div>`
    : (dirs.length
      ? `<p class="hint" style="margin:6px 0 0">pycma logs: ${dirs.map(x => `<code>${esc(x)}</code>`).join(", ")} — raw, never parsed. Each file downloads at <code>/runs/${esc(runId)}/cma/restart_k/&lt;file&gt;</code>${hasCmaListing ? "" : " (raw log route; the API lists the directories, not the file names)"}</p>`
      : "");
  if (!runs.length) {
    // pycma logs listed but this run.json predates the restarts block: the honest empty state
    return `<div class="fig restart-schedule-card"><h3>Restart schedule</h3>
      <p class="muted" style="font-size:0.85rem;margin:6px 0 0">pycma logs available, run.json predates the restarts block — nothing to schedule.</p>${logs}</div>`;
  }
  const sr = (d && typeof d.search_restarts === "object" && d.search_restarts) || null;
  const head = sr && sr.mode
    ? `<div class="cap">mode ${esc(sr.mode)} · max ${esc(sr.max ?? "–")} — run_detail.search_restarts (the run's config search.restarts)</div>`
    : `<div class="cap">restart rows read <code>run.json.restarts</code> as-is — the run's config carries no valid <code>search.restarts</code> block</div>`;
  const rows = runs.map((r, i) => {
    const rr = (r && typeof r === "object") ? r : {};
    const k = rr.index != null ? rr.index : i;
    const pillHtml = (key, txt) => txt == null ? ""
      : `<span class="pill" title="run.json.restarts[${esc(k)}].${esc(key)} = ${esc(_jsonish(rr[key]))}">${esc(txt)}</span>`;
    return `<div class="pill-row" style="margin:4px 0">` +
      pillHtml("index", `restart ${k}`) +
      pillHtml("popsize", rr.popsize != null ? `popsize ${rr.popsize}` : null) +
      pillHtml("sigma0", rr.sigma0 != null ? `σ0 ${rr.sigma0}` : null) +
      pillHtml("evals_in_restart", rr.evals_in_restart != null ? `evals ${rr.evals_in_restart}` : null) +
      pillHtml("stop", rr.stop != null ? `stop ${rr.stop}` : null) +
      `</div>`;
  }).join("");
  return `<div class="fig restart-schedule-card"><h3>Restart schedule</h3>${head}${rows}${logs}</div>`;
}

/** The C-1/step-detail lookup (pure): `step_files_detail` entries ({name, inventory|null} — the
 *  parsed step/<name>.inventory.json sidecar next to the UNCHANGED step_files name list) matched
 *  by name. Unmatched entries are ignored (no fabricated chips); an absent list means no chip
 *  carries sidecar data. */
function stepInvByName(detail) {
  const m = new Map();
  for (const e of (Array.isArray(detail) ? detail : [])) {
    if (e && typeof e === "object" && typeof e.name === "string" && e.name) {
      m.set(e.name, (e.inventory && typeof e.inventory === "object" && e.inventory !== null) ? e.inventory : null);
    }
  }
  return m;
}

/** One STEP chip in the run-detail files row (G4's chip half). `name` comes from the unchanged
 *  C-1 `step_files` list; `inv` is the matched `step_files_detail` inventory (null when the
 *  sidecar is absent). With a sidecar the chip renders ONLY the facts it carries — the WP14
 *  exporter's tool/tool_sha/grid fields or the CAD contract's faces/solids/closed/tool_sha256/
 *  tool_path (chip summary e.g. "driver=1 · wall=9 · solid ✓ · tool <sha8>") — a segment absent
 *  from the sidecar renders nothing, nothing is invented; the tooltip names every present key
 *  with its value. Without a sidecar the chip is unchanged (silent absence). Pure; returns HTML. */
function stepChipHtml(name, inv, id) {
  name = typeof name === "string" ? name : String((name && name.name) || "");
  if (!name) return "";
  const href = `/runs/${esc(id)}/step/${encodeURIComponent(name)}`;
  const rank = name.replace(/^.*_(rank\d+)_.*$/, "$1");
  inv = (inv && typeof inv === "object" && inv !== null) ? inv : null;
  if (!inv) return `<a class="pill" href="${href}" download>↓ ${esc(rank)}</a>`;
  const bits = [];                                       // chip face segments (rendered joined " · ")
  if (Array.isArray(inv.grid) && inv.grid.length)
    bits.push(inv.grid.map(x => String(x).replace(/x/g, "×")).join(" + ") + " STEP");
  const faces = (Array.isArray(inv.faces) ? inv.faces : []).filter(x => x && typeof x.label === "string");
  if (faces.length)
    bits.push(faces.map(x => `${x.label}=${x.count == null ? "–" : x.count}`).join(" · "));
  if (inv.closed != null)
    bits.push(inv.closed ? "solid ✓" : "solid ✗");
  else if (inv.solids != null)
    bits.push(`solids ${_trimNum(inv.solids)}`);
  const shaKey = inv.tool_sha256 != null ? "tool_sha256" : (inv.tool_sha != null ? "tool_sha" : null);
  const shaRaw = shaKey ? String(inv[shaKey]).trim() : "";
  if (shaRaw) bits.push(`tool ${shaRaw.slice(0, 8)}`);
  if (!bits.length) return `<a class="pill" href="${href}" download>↓ ${esc(rank)}</a>`;
  // tooltip: every present key with its exact value
  const tipBits = [`step/${name}`, `step/${name}.inventory.json`];
  if (inv.tool_path != null) tipBits.push(`tool_path=${_jsonish(inv.tool_path)}`);
  else if (inv.tool != null) tipBits.push(`tool=${_jsonish(inv.tool)}`);
  if (shaRaw) tipBits.push(`${shaKey}=${shaRaw}`);
  if (faces.length) tipBits.push(`faces=${_jsonish(faces)}`);
  if (inv.solids != null) tipBits.push(`solids=${_jsonish(inv.solids)}`);
  if (inv.closed != null) tipBits.push(`closed=${_jsonish(inv.closed)}`);
  if (Array.isArray(inv.grid)) tipBits.push(`grid=${_jsonish(inv.grid)}`);
  return `<a class="pill" href="${href}" download title="${esc(tipBits.join(" · "))}">↓ ${esc(bits.join(" · "))} <span class="muted">(${esc(rank)})</span></a>`;
}

/** The run.json.qd provenance caption for the atlas header (G2, plan §3.1). Renders each key that
 *  exists, descriptor meanings as code tooltips, and nothing when the block is absent/partial.
 *  Pure; returns HTML. */
function qdProvenanceCaption(qd) {
  if (!qd || typeof qd !== "object") return "";
  const parts = [];
  if (qd.algorithm) parts.push(`algorithm <code title="run.json.qd.algorithm">${esc(qd.algorithm)}</code>`);
  const dh = qd.descriptors && qd.descriptors.h, dv = qd.descriptors && qd.descriptors.v;
  if (dh || dv) {
    const one = (name, meaning, path) => name
      ? `<code title="${esc((meaning ? meaning + " — " : "") + path)}">${esc(name)}</code>` : "–";
    parts.push(`descriptors H ${one(dh, qd.descriptor_h_meaning, "run.json.qd.descriptors.h")}` +
               ` · V ${one(dv, qd.descriptor_v_meaning, "run.json.qd.descriptors.v")}`);
  }
  if (qd.occupied_bins != null && qd.total_bins != null) {
    parts.push(`coverage ${esc(qd.occupied_bins)}/${esc(qd.total_bins)} bins`);
  }
  if (qd.total_evals != null) {
    parts.push(`${esc(qd.total_evals)} evaluations${qd.non_cached != null ? ` (${esc(qd.non_cached)} non-cached)` : ""}`);
  }
  if (!parts.length) return "";
  return `<p class="hint" style="margin:4px 0 0" role="note">atlas provenance (run.json.qd): ${parts.join(" · ")}</p>`;
}

/** The f11 caveat sentence (§3.4): any band whose top frequency sits above f11 compares geometry
 *  only there — the driver no longer behaves like a real one. Shown ONLY when BOTH numbers are
 *  known in the run-detail payload (f11 from the best design's metrics scalars; band_hi from the
 *  resolved target). Pure; returns HTML or "". */
function f11CaveatHtml(d) {
  const t = (d && d.target) || {};
  const sc = ((d && d.best && d.best.scalars) || {});
  const f11 = sc.f11_hz != null ? sc.f11_hz : sc.n_hz;      // n_hz = the same J1′-root formula (older scalars)
  if (f11 == null || !isFinite(Number(f11)) ||
      t.band_hi_hz == null || !(Number(t.band_hi_hz) > Number(f11))) return "";
  const f11Path = sc.f11_hz != null ? "best.scalars.f11_hz" : "best.scalars.n_hz";
  return `<p class="muted" style="font-size:0.82rem;margin:6px 0 0" role="note">` +
    `<span class="warn-text">8–12 kHz compares GEOMETRIES, not drivers (above f11 the source is an idealized rigid cap)</span> ` +
    `<span class="muted">(f11 = ${esc(fmtHz(f11))}, band_hi = ${esc(fmtHz(t.band_hi_hz))} — ${f11Path} vs target.band_hi_hz)</span></p>`;
}

/** The scoring-floor KPI (objective v3): rendered ONLY when target.f0_hz is present — v3's cov and
 *  dislope terms score only f >= f0, everything below is masked. Nothing is rendered when the
 *  brief carries no f0 (absence stays honest, no "–" placeholder). Pure; returns one KPI div or "". */
function f0KpiHtml(t) {
  const f0 = (t && t.f0_hz != null) ? Number(t.f0_hz) : null;
  if (f0 == null || !isFinite(f0)) return "";
  const title = "target.f0_hz — cov and dislope score only frequencies f ≥ f0; everything below is masked (objective v3)";
  return `<div class="kpi" title="${esc(title)}"><span>Scoring floor ` +
    `<small style="font-family:var(--f-mono);font-size:0.6rem;color:var(--muted)">f≥</small></span>` +
    `<b>${esc(fmtHz(f0))}</b></div>`;
}

/** The compare mounting warn: a mounting difference is a different objective landscape (J improves
 *  under the enclosure), so it is never rankable across. Rendered under the generic mixed banner
 *  ONLY when mixed_keys carries "mounting". Pure; returns HTML or "". */
function mountingRankWarnHtml(mixed) {
  const keys = Array.isArray(mixed) ? mixed : [];
  if (!keys.includes("mounting")) return "";
  return `<p class="hint" role="note" style="margin:0"><span class="warn-text">mounting differs — ` +
    `a different objective landscape (J improves under the enclosure); never rank across mountings.</span></p>`;
}

/** K-law preflight summary (the feasibility facts already stored in config.yaml). Rendered above
 *  the derivation table: mouth size the law requires, the brief envelope, the coverage the
 *  envelope can hold at f0, and a per-plane fit pill. "Held by the envelope" is never presented
 *  as the built horn's performance. Pure; "" when no K-law key is present; "–" for missing. */
function seedKlawHtml(feas) {
  const keys = ["f0_hz", "required_mouth_w_mm", "required_mouth_h_mm", "envelope_mouth_w_mm",
                "envelope_mouth_h_mm", "held_coverage_w_deg", "held_coverage_v_deg",
                "feasible_w", "feasible_v"];
  if (!keys.some(k => feas[k] != null)) return "";
  const roundOrDash = (v, unit = "") => {
    const n = Number(v);
    return (v != null && isFinite(n)) ? Math.round(n) + unit : "–";
  };
  const f0s = (feas.f0_hz != null && isFinite(Number(feas.f0_hz))) ? fmtHz(Number(feas.f0_hz)) : "–";
  const mouth = `${roundOrDash(feas.required_mouth_w_mm)} × ${roundOrDash(feas.required_mouth_h_mm)} mm`;
  const env = `${roundOrDash(feas.envelope_mouth_w_mm)} × ${roundOrDash(feas.envelope_mouth_h_mm)} mm`;
  const held = `H ${roundOrDash(feas.held_coverage_w_deg, "°")} / V ${roundOrDash(feas.held_coverage_v_deg, "°")}`;
  const planePill = (label, ok, need) => {
    if (ok === true) return pill(`${label} fits`, "good");
    if (ok === false)
      return `<span class="pill warn" title="below the Keele ESTIMATE for this envelope; a heuristic, not proof the pattern cannot be held">${esc(`${label} short: needs ${roundOrDash(need)} mm`)}</span>`;
    return `<span class="muted">–</span>`;
  };
  return `<div class="seed-klaw">` +
    `<p class="hint" style="margin:0" role="note">f0 ${esc(f0s)} · K-law mouth ${esc(mouth)} · envelope ${esc(env)}</p>` +
    `<p class="hint" style="margin:2px 0 0" role="note">held at f0 by the envelope: ${esc(held)}</p>` +
    `<div class="pill-row" style="margin:6px 0 0">${planePill("H", feas.feasible_w, feas.required_mouth_w_mm)}` +
    `${planePill("V", feas.feasible_v, feas.required_mouth_h_mm)}</div>` +
    `<p class="hint" style="margin:4px 0 0" role="note">K-law = Keele-style heuristic estimate: a planning guide, ` +
    `not a physical limit and not the measured pattern-control onset (that comes from the solved field).</p></div>`;
}

/** The brief-driven seed derivation card (S1a feasibility record, written to the run's config.yaml
 *  under `feasibility`). Rendered when feasibility.derivation is a non-empty array OR a K-law
 *  summary is present; every sub-key may be absent (never crashes, "–" for missing numbers), and a
 *  missing feasibility block renders literally nothing. `objective` (optional) selects the honest
 *  below-f0 suffix; omitting it keeps the original "(masked under v3)" string.
 *  `seed_policy` (optional, Fix D 2026-11-16): when "explicit" the entire card is hidden — the
 *  seed was set directly and brief-driven derivation was skipped. Pure; HTML or "". */
function seedDerivationHtml(feas, objective, seed_policy) {
  // Fix D: hide card when seed_policy is "explicit" (brief derivation was skipped).
  if (seed_policy === "explicit") return "";
  if (!feas || typeof feas !== "object") return "";
  const rows = (Array.isArray(feas.derivation) ? feas.derivation : []).filter(r => r && typeof r === "object");
  const klaw = seedKlawHtml(feas);
  if (!rows.length && !klaw) return "";
  const rule = (feas.rule != null && feas.rule !== "")
    ? `<code>${esc(feas.rule)}</code>` : `<span class="muted">–</span>`;
  const cap = `${rule} — derived values clamped into the brief envelope and each knob's existing ` +
    `bounds; widening never automatic`;
  // below-f0 counts: only the groups whose screen_/verify_ keys arrived. The suffix names the
  // objective actually in play; the one-argument call keeps the original v3 wording.
  const count = (n, total) =>
    `${n != null ? esc(n) : "–"}/${total != null ? esc(total) : "–"}`;
  const groups = [];
  if (feas.screen_freqs_below_f0 != null || feas.screen_freqs_total != null)
    groups.push(`screen: ${count(feas.screen_freqs_below_f0, feas.screen_freqs_total)} solved freqs below f0`);
  if (feas.verify_freqs_below_f0 != null || feas.verify_freqs_total != null)
    groups.push(`verify: ${count(feas.verify_freqs_below_f0, feas.verify_freqs_total)}`);
  // Fix D: use the actual objective version number instead of always showing "v3".
  // For the mask case, v3 is the floor (it introduced masking); v7+ uses its own version.
  const ver = (objective && typeof objective === "object" && Number(objective.version) > 0)
    ? Number(objective.version) : 3;
  let suffix = `(masked under v${ver})`;
  if (objective && typeof objective === "object") {
    if (objective.cov_below_f0 === "mask" || (!objective.cov_below_f0 && ver <= 5)) {
      const maskVer = Math.max(3, ver);   // v1/v2+mask still labelled "v3" (historical); v7→"v7"
      suffix = `(masked under v${maskVer}: cov + dislope score only f ≥ f0)`;
    } else if (objective.cov_below_f0 === "one_sided")
      suffix = "(one_sided: below f0 a wider pattern is forgiven, a narrower one still scores)";
  }
  const counts = groups.length
    ? `<p class="hint" style="margin:6px 0 0" role="note">${groups.join(" · ")} ${suffix}</p>` : "";
  const body = rows.map(r => {
    const knob = (r.knob != null && r.knob !== "") ? esc(r.knob) : "–";
    // derived: the number in mm; when it was not derived AND nothing was applied, the entry's own
    // note explains why (never an invented number); otherwise "–"
    let derived;
    if (r.derived_mm != null && isFinite(Number(r.derived_mm)))
      derived = esc(_trimNum(r.derived_mm) + " mm");
    else if (r.applied == null && r.note)
      derived = `<span class="muted">${esc(r.note)}</span>`;
    else
      derived = "–";
    const applied = r.applied == null ? "–" : (r.applied ? "applied" : "not applied");
    const flag = r.clamped_to_bound === true
      ? `<span class="pill warn">clamped to bound</span>`
      : `<span class="muted">seeded</span>`;
    return `<tr><td data-seedknob="${esc(r.knob ?? "")}">${knob}</td><td class="r">${derived}</td><td>${esc(applied)}</td><td>${flag}</td></tr>`;
  }).join("");
  const table = rows.length ? `<div class="tbl-wrap"><table>
        <thead><tr><th>Knob</th><th class="r">Derived</th><th>Applied</th><th>Result</th></tr></thead>
        <tbody>${body}</tbody>
      </table></div>` : "";
  return `<div class="fig seed-derivation-card"><h3>Seed derivation (brief-driven, clamp-only)</h3>
      ${klaw}<div class="cap">${cap}</div>${counts}${table}</div>`;
}

/** The brief editor's objective-version options (v1-v7, the versions the objective package
 *  actually implements). Pure; returns the seven <option> tags, selected per the brief's own
 *  objective.version. The default for a NEW brief is unchanged (NEW_BRIEF_DEFAULTS below). */
function objectiveVersionOptionsHtml(sel) {
  return [
    [1, "v1 legacy"],
    [2, "v2 detrended"],
    [3, "v3 below-f0 mask"],
    [4, "v4 tolerance-normalised"],
    [5, "v5 MEH system"],
    [6, "v6 loading_smooth (Le Cléac'h)"],
    [7, "v7 loading + CD gates (hi-fi/PA)"],
  ].map(([v, label]) => `<option value="${v}" ${sel === v ? "selected" : ""}>${esc(label)}</option>`)
    .join("\n                ");
}

// ── Objective-version guard ────────────────────────────────────────
// A J score is only comparable inside one objective definition. Run summaries and the umap /
// compare payloads carry objective_version (gui/data.py::run_objective_version, v1 when absent).
// These pure helpers keep the label, the mixed-set banner and the grouped order identical
// everywhere J is ranked or compared (runs list, compare view, Design cloud, run detail).

/** The version as a positive integer; an absent/odd value is v1, never a guess. */
function objectiveVersionOf(x) {
  const v = (x && typeof x === "object") ? x.objective_version : x;
  const n = Number(v);
  return Number.isFinite(n) && n > 0 ? n : 1;
}

/** "J vN" — the label every J column/legend wears. */
function jVersionLabel(x) {
  return `J v${_trimNum(objectiveVersionOf(x))}`;
}

/** Every distinct objective version in the set, newest definition first. */
function objectiveVersions(runs) {
  return [...new Set((runs || []).map(objectiveVersionOf))].sort((a, b) => b - a);
}

const J_VERSION_BANNER = "J is only comparable within one objective version — the table is grouped by version";

/** Version → row count over the displayed set, newest definition first. */
function objectiveVersionCounts(runs) {
  const counts = new Map();
  for (const r of runs || []) {
    const v = objectiveVersionOf(r);
    counts.set(v, (counts.get(v) || 0) + 1);
  }
  return [...counts.entries()].sort((a, b) => b[0] - a[0]);
}

/** Banner when the displayed set mixes objective versions; "" when it does not. Informational
 *  (role=note, .alert.info): the table IS grouped by version and every J is labelled — the old
 *  amber-alert copy read as an error on a corpus that has always spanned v1-v7. */
function objectiveVersionBannerHtml(runs) {
  const counts = objectiveVersionCounts(runs);
  if (counts.length <= 1) return "";
  const span = counts.length === 2
    ? `v${counts[0][0]} and v${counts[1][0]}`
    : `v${counts[counts.length - 1][0]}…v${counts[0][0]}`;
  const chips = counts.map(([v, n]) => `<span class="pill" style="margin:2px 6px 0 0">J v${v} ×${n}</span>`).join("");
  return `<div class="alert info" role="note">${esc(J_VERSION_BANNER)}.
    <span class="muted">This list spans ${esc(span)}:</span><div style="margin-top:4px">${chips}</div></div>`;
}

/** Runs-table order. When the set mixes versions, group by objective version (newest definition
 *  first) and apply the chosen key INSIDE each group; a single-version set is untouched.
 *  `active` = most recently WRITTEN first (a resumed run keeps its old started-date but is the
 *  only lane actually appending; today's default). */
function sortRunsForTable(runs, sort) {
  const arr = [...(runs || [])];
  const byKey = (a, b) => {
    if (sort === "best_j") return (a.best_j ?? Infinity) - (b.best_j ?? Infinity);
    if (sort === "name") return String(a.name || "").localeCompare(String(b.name || ""));
    // "activity" (default): newest written row first — a resumed run that is live today sorts on
    // top even though its run id (and `started`) are weeks old.
    if (sort === "activity" || sort === "active") return String(b.last || b.started || "").localeCompare(String(a.last || a.started || ""));
    return String(b.started || "").localeCompare(String(a.started || ""));
  };
  const versions = objectiveVersions(arr);
  if (versions.length <= 1) return arr.sort(byKey);
  // Mixed J versions: keep each version's block intact (J is never compared across versions) but
  // order the BLOCKS the same way when the user asked for recent-first. Newest-definition-first
  // would otherwise park today's v10 single solves under an older v11 block — a just-finished run
  // reads as "missing" from the top of the page.
  const groups = new Map(versions.map(v => [v, []]));
  for (const r of arr) groups.get(objectiveVersionOf(r)).push(r);
  const newest = list => (list || []).reduce((m, r) => {
    const t = String(r.last || r.started || "");
    return t > m ? t : m;
  }, "");
  const recentFirst = sort === "activity" || sort === "active" || sort === "date";
  const order = [...groups.keys()];
  if (recentFirst) order.sort((a, b) => newest(groups.get(b)).localeCompare(newest(groups.get(a))));
  else order.sort((a, b) => b - a);
  return order.flatMap(v => groups.get(v).sort(byKey));
}

/** The run's verify re-solves (``verify --run X`` → ``X/verify/``). Rows pair by design hash:
 *  when both backends solved the same design the table shows ΔJ = CPU − GPU, the direct two-lane
 *  parity evidence (2026-11-12 cross-check jobs). Pure; "" when the run has no verify output. */
function verifyBlockHtml(ver) {
  if (!ver || !ver.rows || !ver.rows.length) return "";
  const byHash = new Map();
  for (const r of ver.rows) {
    const k = String(r.design_hash || "?");
    if (!byHash.has(k)) byHash.set(k, []);
    byHash.get(k).push(r);
  }
  const rowsHtml = [...byHash.entries()].map(([hash, rs]) => {
    const gpu = rs.find(r => !r.backend || r.backend === "beat_cuda" || r.backend === "beat_metal");
    const cpu = rs.find(r => r.backend && r.backend.includes("cpu"));
    let dj = `<td class="r muted">–</td>`;
    if (gpu && cpu && gpu.objective != null && cpu.objective != null) {
      const d = cpu.objective - gpu.objective;
      dj = `<td class="r mono" style="font-size:0.76rem">${d >= 0 ? "+" : ""}${d.toFixed(6)}</td>`;
    }
    const cells = rs.map(r =>
      `<div style="font-size:0.74rem"><span class="mono muted">${esc(r.backend || "beat_cuda")}</span> · J ${fmt(r.objective, 4)} · ${esc(timeSince(r.created_utc))}${r.ok === false ? ' · <span class="warn-text">failed</span>' : ""}</div>`).join("");
    return `<tr><td class="mono" style="font-size:0.76rem">${esc(hash)}</td><td>${cells}</td>${dj}</tr>`;
  }).join("");
  return `<div class="fig" id="verify-block">
      <h3>Verify re-solves</h3>
      <div class="cap">${ver.n} row(s) from <span class="mono">verify/</span> — higher-fidelity re-solves of this run's designs. ΔJ = CPU − GPU where both backends solved the same design (J, not dB).</div>
      <div class="tbl-wrap"><table>
        <thead><tr><th>Design</th><th>Solves</th><th class="r">ΔJ (CPU−GPU)</th></tr></thead>
        <tbody>${rowsHtml}</tbody>
      </table></div>
    </div>`;
}

/** Per-design gate pass/fail chips for the gates present in the run's audit CSV. Pure; "" when
 *  the run carries no gate audit, so the view renders NO column rather than inventing one. */
function gateAuditHtml(audit) {
  if (!audit || audit.available !== true) return "";
  const gates = Array.isArray(audit.gates) ? audit.gates : [];
  const entries = Object.entries(audit.designs || {});
  if (!gates.length || !entries.length) return "";
  const labels = audit.labels || {};
  const chip = v => v === true ? `<span class="pill good">pass</span>`
    : v === false ? `<span class="pill bad">fail</span>`
    : `<span class="muted">–</span>`;
  entries.sort((a, b) => ((a[1].J ?? Infinity) - (b[1].J ?? Infinity)) || a[0].localeCompare(b[0]));
  const head = gates.map(g => `<th class="r">${esc(labels[g] || g)}</th>`).join("");
  const rowHtml = ([hash, e]) => {
    const g = e.gates || {};
    const cells = gates.map(k => `<td class="r">${chip(g[k])}</td>`).join("");
    return `<tr><td class="mono">${esc(hash)}</td><td class="r">${fmt(e.J, 3)}</td><td>${esc(e.tier || "–")}</td>${cells}</tr>`;
  };
  // Lead with the GATE_AUDIT_LEAD best-J rows plus every verify-tier row; the rest fold into
  // "Show all" so the response charts below are not pushed thousands of pixels down.
  const { lead, rest } = gateAuditSplit(entries);
  const table = (rs) => `<div class="tbl-scroll">
          <div class="tbl-scroll-hint" aria-hidden="true">scroll for all columns →</div>
          <div class="tbl-wrap"><table>
            <thead><tr><th>Design</th><th class="r">J</th><th>${tip("audit_tier", "Audit tier")}</th>${head}</tr></thead>
            <tbody>${rs.map(rowHtml).join("")}</tbody>
          </table></div>
        </div>`;
  return `<div class="fig" id="gate-audit-card">
        <h3>Gate audit</h3>
        <div class="cap">Per-design pass/fail from <span class="mono">${esc(audit.source || "")}</span>. All ${gates.length} audited gate columns are shown — scroll sideways when the card is narrow. Audit tier is the fidelity the audit scored that row at.</div>
        ${table(lead)}
        ${rest.length ? `<details class="gate-audit-more"><summary>Show all ${entries.length} audited designs (${rest.length} more)</summary>${table(rest)}</details>` : ""}
      </div>`;
}

/** Budget KPI text. A resumed run's `--budget` is the size of THAT resume, not the run's total,
 *  so "996 / 117 over budget" is wrong: say "996 evals total · this resume +117" instead. */
function budgetKpi(n, budget, command) {
  const N = Number(n) || 0, B = Number(budget) || 0;
  const resumed = /--resume(\s|=|$)/.test(String(command || ""));
  if (B && resumed && N > B) return { text: `${N.toLocaleString()} evals total · this resume +${B.toLocaleString()}`, cls: "" };
  const over = !!(B && N > B);
  const pct = B ? Math.round((N / B) * 100) : 0;
  return { text: `${N.toLocaleString()}${B ? " / " + B.toLocaleString() : ""}${over ? " over budget" : ""}`,
           cls: over ? "bad" : pct >= 90 ? "warn" : "" };
}

const GATE_AUDIT_LEAD = 10;

/** Split sorted gate-audit entries into the always-visible lead (best GATE_AUDIT_LEAD by J, plus
 *  every verify-tier row) and the folded remainder. Order inside each part is preserved. */
function gateAuditSplit(entries) {
  const lead = [], rest = [];
  entries.forEach((en, i) => ((i < GATE_AUDIT_LEAD || (en[1] && en[1].tier === "verify")) ? lead : rest).push(en));
  return { lead, rest };
}

// ── E.2: lanes panel (Home card) ───────────────────────────────────
// Pure renderers over /api/lanes (gui/data.py::lane_status); absent lane files render as
// idle/–, never invented. Missing payload (older server) renders nothing.

function ageLabel(min) {
  if (min == null || !isFinite(min)) return "–";
  if (min < 1) return "<1 min";
  if (min < 60) return Math.round(min) + " min";
  return (min / 60).toFixed(1) + " h";
}

function laneRowHtml(l) {
  // A stale lock means the process that took it is gone: never call that job "running" (the
  // Status page and the lane card already say the lane is free).
  const staleLock = !!(l.lock && !l.lock.alive);
  const job = l.job && staleLock
    ? `<span class="warn-text">not running</span> <span class="muted">— stale lock left by ${esc(l.job.name || "?")}${l.job.started ? ` (started ${esc(l.job.started)})` : ""}</span>`
    : l.job
    ? `running: ${esc(l.job.name || "?")}${l.job.started ? ` · since ${esc(l.job.started)}` : ""}`
    : (l.last_job
       ? `idle · last: ${esc(l.last_job.id || "?")} exit ${esc(l.last_job.exit_code ?? "–")}`
       : "idle");
  const run = l.run
    ? `${esc(l.run.n_rows)} rows · best ${fmt(l.run.best_j)} · newest ${ageLabel(l.run.newest_row_age_min)} ago`
      + (l.run.rate_per_h != null ? ` · ${Math.round(Number(l.run.rate_per_h))}/h` : "")
      + (l.run.eta_min != null ? ` · ETA ${Math.round(Number(l.run.eta_min))} min` : "")
    : (l.note && !staleLock ? `<span class="muted">${esc(l.note)}</span>` : "–");
  const runLink = l.run && l.run.id
    ? `<a href="#/run/${esc(l.run.id)}" style="font-size:0.8rem">run →</a>` : "";
  const lockPill = !l.lock ? pill("free", "good")
    : (l.lock.alive ? pill("lock live", "warn") : pill("lock stale", "bad"));
  return `<tr>
    <td><b>${esc((l.lane || "?").toUpperCase())}</b></td>
    <td>${lockPill}</td>
    <td>${job}</td>
    <td class="r">${run} ${runLink}</td>
    <td>${l.alert ? `<span class="pill bad">ALERT</span> <span class="muted">${esc(l.alert.reason || "")}</span>`
                   : staleLock ? `<span title="The lane lock file is still on disk but the process that took it has exited">${pill("stale lock", "warn")}</span>`
                   : pill("ok", "good")}</td>
  </tr>`;
}

function lanesPanelHtml(lanes) {
  if (!lanes || !Array.isArray(lanes.lanes) || !lanes.lanes.length) return "";
  const head = lanes.alert
    ? `<div class="alert error" role="alert">Lane alert on ${esc((lanes.alert_lanes || []).join(", ") || "a lane")} — newest row is stale while its job is running.</div>` : "";
  return `<div class="card" id="lanes-panel">
    <div class="eyebrow" style="margin-bottom:10px">Solve lanes — GPU + CPU queue status</div>
    ${head}
    <div class="tbl-wrap"><table>
      <thead><tr><th>Lane</th><th>Lock</th><th>Job</th><th class="r">Run (rows · best J · newest row)</th><th>Health</th></tr></thead>
      <tbody>${lanes.lanes.map(laneRowHtml).join("")}</tbody>
    </table></div>
  </div>`;
}

/** Verdict chip for the seed-variance "A beats B" rule (schema 2026-11-12): a-beats-b / b-beats-a
 *  / indicative (rule holds but < 5 seeds) / no-verdict. Pure. */
function verdictChipHtml(verdict) {
  if (verdict === "a-beats-b") return `<span class="pill good">A beats B</span>`;
  if (verdict === "b-beats-a") return `<span class="pill good">B beats A</span>`;
  if (verdict === "indicative") return `<span class="pill warn">indicative (&lt; 5 seeds)</span>`;
  if (verdict == null) return `<span class="muted">–</span>`;
  return `<span class="muted">${esc(verdict)}</span>`;
}

// ── E.1: analysis page (#/analysis) ────────────────────────────────
// Read-only visual report over stored Group A outputs (convergence / seed variance /
// sensitivity / links / walls / term balance / fidelity, schema revision 2026-11-12) plus the
// frozen M1 study cards. The API may deliver a nested ``sections[]`` list (report_day layout)
// or the older flat ``<tool>`` keys; both render through the same pure HTML builders. Every
// number printed here comes from the stored JSON — nothing is estimated, derived or ranked
// across objective versions. A missing payload renders nothing; a missing ``sections`` list is
// rebuilt from the flat keys with id "default" (degrade path). No analysis ever runs in the GUI.
//
// The builders are pure HTML (no DOM). Charts register a draw job and the view runs it in a
// requestAnimationFrame after insertion, so a window resize (which re-runs route()) redraws.

const ANALYSIS_SECTION_TOOLS = ["convergence", "seed_variance", "sensitivity", "links",
  "walls", "term_balance", "fidelity", "parameter_study", "source_fidelity",
  "qd_compare", "geometry_descriptors", "hypothesis_cards", "surrogate_validation"];
const ANALYSIS_TERM_PALETTE = 8;

let _AN_CHART_JOBS = [];

function _runBaseName(p) {
  return String(p || "").split(/[\\/]/).pop() || "run";
}

function _anNum(v, d = 2) {
  return (v == null || !isFinite(Number(v))) ? "–" : fmt(Number(v), d);
}

function _anPct(v, d = 1) {
  return (v == null || !isFinite(Number(v))) ? "–" : `${Number(v).toFixed(d)}%`;
}

function _anInt(v) {
  return (v == null || !isFinite(Number(v))) ? "–" : String(Math.trunc(Number(v)));
}

function _anObj(v) {
  return (v && typeof v === "object" && !Array.isArray(v)) ? v : {};
}

function _anArr(v) {
  return Array.isArray(v) ? v : [];
}

function _anRunId(runDir) {
  const id = _runBaseName(runDir);
  return (id && id !== "run") ? id : null;
}

function _anRunLink(runDir, report = true) {
  const id = _anRunId(runDir);
  if (!id) return "";
  const run = `<a href="#/run/${encodeURIComponent(id)}" class="mono">${esc(id)}</a>`;
  const rep = report
    ? ` · <a href="/runs/${encodeURIComponent(id)}/report.html" target="_blank" rel="noopener">↗ report</a>` : "";
  return `<span class="muted">${run}${rep}</span>`;
}

/** One section record per tool. Prefers lane A's nested ``sections[]``; falls back to the flat
 *  ``<tool>`` keys with id "default" so old fixtures and M1 root artifacts still render. */
function analysisSectionsOf(d) {
  const out = [];
  if (d && Array.isArray(d.sections)) {
    for (const s of d.sections) {
      if (!s || typeof s !== "object" || !s.tool) continue;
      const tool = String(s.tool);
      if (!ANALYSIS_SECTION_TOOLS.includes(tool)) continue;
      out.push({
        id: s.id != null ? String(s.id) : "default",
        tool,
        data: s.data,
        files: _anArr(s.files).map(String),
        has_png: s.has_png === true,
        pngs: _anArr(s.pngs).map(String),
      });
    }
  }
  for (const tool of ANALYSIS_SECTION_TOOLS) {
    if (!d || d[tool] == null || out.some(s => s.tool === tool)) continue;
    out.push({ id: "default", tool, data: d[tool],
      files: _anArr((_anObj(d && d.tool_files) || {})[tool]).map(String),
      has_png: false, pngs: [] });
  }
  out.sort((a, b) => ANALYSIS_SECTION_TOOLS.indexOf(a.tool) - ANALYSIS_SECTION_TOOLS.indexOf(b.tool)
    || String(a.id).localeCompare(String(b.id)));
  return out;
}

/** Lane A's ``errors[]``; old payloads may only carry ``report_day.sections[]``. */
function analysisErrorsOf(d) {
  if (d && Array.isArray(d.errors)) return d.errors.filter(e => e && typeof e === "object");
  const rd = _anObj(d && d.report_day);
  if (Array.isArray(rd.sections)) {
    return rd.sections.filter(s => s && s.status === "error")
      .map(s => ({ id: s.id, tool: s.tool, status: s.status, error: s.error }));
  }
  return [];
}

/** Every convergence run object, whether stored per-section (real) or in an old ``runs[]``. */
function analysisConvergenceRuns(sections) {
  const runs = [];
  for (const sec of sections) {
    if (sec.tool !== "convergence" || !sec.data) continue;
    const x = sec.data;
    if (Array.isArray(x.runs) && x.runs.length) {
      for (const r of x.runs) if (r && typeof r === "object") runs.push({ sec, run: r });
    } else if (Array.isArray(x.curve)) {
      runs.push({ sec, run: x });
    }
  }
  return runs;
}

function _anChartJob(kind, payload) {
  const id = `an-chart-${_AN_CHART_JOBS.length}`;
  _AN_CHART_JOBS.push({ id, kind, payload });
  return id;
}

function _anDrawCharts() {
  for (const job of _AN_CHART_JOBS) {
    const svg = document.getElementById(job.id);
    if (!svg) continue;
    if (job.kind === "convergence") _anDrawConvergence(svg, job.payload);
    else if (job.kind === "fidelity") _anDrawFidelity(svg, job.payload);
    else if (job.kind === "geometry-navigation") _anDrawGeometryNavigation(svg, job.payload);
    else if (job.kind === "qd-front") _anDrawQdFront(svg, job.payload);
  }
}

function _anCurve(curve) {
  return _anArr(curve).filter(p => p && p.n != null && p.best != null
    && isFinite(Number(p.n)) && isFinite(Number(p.best)))
    .map(p => [Number(p.n), Number(p.best)]);
}

function _anPadDomain(lo, hi) {
  const span = hi > lo ? hi - lo : Math.max(1, Math.abs(hi) * 0.05);
  return [lo - span * 0.05, hi + span * 0.05];
}

/** Geometry navigation only: one dot series per k-means cluster (never a ranking). */
function _anDrawGeometryNavigation(svg, nav) {
  const rows = _anArr(nav && nav.rows)
    .filter(r => r && isFinite(Number(r.pc1)) && isFinite(Number(r.pc2)));
  if (!rows.length) return;
  const keys = [...new Set(rows.map(r => String(r.cluster == null ? "–" : r.cluster)))];
  keys.sort((a, b) => {
    const na = Number(a), nb = Number(b);
    if (isFinite(na) && isFinite(nb)) return na - nb;
    return a.localeCompare(b);
  });
  // Shared validated categorical palette (--accent and --best were the same hue, so clusters 1
  // and 2 were indistinguishable). Clusters past slot 8 fold to the neutral "other" colour.
  const series = keys.map((key, i) => ({
    pts: rows.filter(r => String(r.cluster == null ? "–" : r.cluster) === key)
      .map(r => [Number(r.pc1), Number(r.pc2)]),
    color: catColor(i),
    dots: true,
    r: 3,
  })).filter(s => s.pts.length);
  if (!series.length) return;
  const xs = rows.map(r => Number(r.pc1)), ys = rows.map(r => Number(r.pc2));
  const [xlo, xhi] = _anPadDomain(Math.min(...xs), Math.max(...xs));
  const [ylo, yhi] = _anPadDomain(Math.min(...ys), Math.max(...ys));
  chart(svg, {
    xlim: [xlo, xhi], ylim: [ylo, yhi],
    xticks: niceTicks(xlo, xhi, 5), yticks: niceTicks(ylo, yhi, 5),
    xlabel: "PC1", ylabel: "PC2",
    series,
    markers: false,
    ariaLabel: "geometry navigation map (navigation only): PC1 versus PC2 coloured by k-means cluster",
  });
}

/** Eligible QD front only: dots + sorted front polyline + dashed frozen reference lines. */
function _anDrawQdFront(svg, payload) {
  const p = _anObj(payload);
  const front = _anArr(p.arm && p.arm.front)
    .filter(x => x && Array.isArray(x.objectives) && x.objectives.length >= 2
      && isFinite(Number(x.objectives[0])) && isFinite(Number(x.objectives[1])));
  if (!front.length) return;
  const pts = front.map(x => [Number(x.objectives[0]), Number(x.objectives[1])]);
  const sorted = pts.slice().sort((a, b) => a[0] - b[0]);
  const ref = _anArr(p.reference).map(Number);
  const xs = pts.map(x => x[0]), ys = pts.map(x => x[1]);
  if (isFinite(ref[0])) xs.push(ref[0]);
  if (isFinite(ref[1])) ys.push(ref[1]);
  const [xlo, xhi] = _anPadDomain(Math.min(...xs), Math.max(...xs));
  const [ylo, yhi] = _anPadDomain(Math.min(...ys), Math.max(...ys));
  const axes = _anArr(p.axes);
  const axLabel = (a) => {
    const o = _anObj(a);
    return `${o.name == null ? "–" : String(o.name)} [${o.unit == null ? "–" : String(o.unit)}]`;
  };
  chart(svg, {
    xlim: [xlo, xhi], ylim: [ylo, yhi],
    xticks: niceTicks(xlo, xhi, 5), yticks: niceTicks(ylo, yhi, 5),
    xlabel: axLabel(axes[0]), ylabel: axLabel(axes[1]),
    series: [
      { pts: sorted, color: css("--accent"), w: 2 },
      { pts, color: css("--best"), dots: true, r: 3 },
    ],
    vlines: isFinite(ref[0]) ? [{ x: ref[0], color: css("--warn"), dash: true }] : [],
    hlines: isFinite(ref[1]) ? [{ y: ref[1], color: css("--warn"), dash: true }] : [],
    markers: false,
    ariaLabel: "eligible QD front with the frozen reference lines (excluded rows are not plotted)",
  });
}

function _anSectionHead(sec, extra = "") {
  const d = _anObj(sec && sec.data);
  const bits = [];
  if (d.brief) bits.push(`<span>${esc(d.brief)}</span>`);
  if (d.family) bits.push(`<span>${esc(d.family)}</span>`);
  if (d.objective_version != null) bits.push(`<span>${esc(jVersionLabel(d))}</span>`);
  if (extra) bits.push(`<span>${esc(extra)}</span>`);
  return `<div class="an-sec-head"><b class="mono">${esc(sec && sec.id)}</b> ${bits.join(" · ")}</div>`;
}

// A. Shared lookups + hero -------------------------------------------------
// Report v2 (2026-11-14): decision-first. The page opens with what to change in the next
// solves, then a per-run scoreboard, then the evidence sections. Percentages, ratios and
// durations are plain arithmetic over stored fields (n_rows, refusals, curve[].wall_s,
// evals_to_1pct, top_decile_raw / tolerances …); nothing is re-estimated, and J is never
// compared across objective versions.

function _anKpi(label, value, cls, sub) {
  return `<div class="kpi"><span>${esc(label)}</span>`
    + `<b${cls ? ` class="${cls}"` : ""}>${value}</b>`
    + (sub ? `<div class="an-kpi-sub mono">${esc(sub)}</div>` : "") + `</div>`;
}

/** Compact human number (shared fmtSmart): 600 · 12.3 · 2.13 · 0.687. */
const _anVal = fmtSmart;

function _anDur(s) {
  const n = Number(s);
  if (!isFinite(n) || n < 0) return "";
  return n < 5400 ? `${Math.round(n / 60)} min` : `${(n / 3600).toFixed(1)} h`;
}

/** "convergence_g1" → "g1" (the day-spec tag the owner uses for a run). */
function _anTag(sec) {
  const id = String((sec && sec.id) || "");
  const t = String((sec && sec.tool) || "");
  return id.startsWith(t + "_") ? id.slice(t.length + 1) : id;
}

/** run id → {brief, family, version, tags}, gathered from every section that names the run. */
function _anRunIndex(sections) {
  const idx = new Map();
  for (const sec of sections) {
    const d = _anObj(sec.data);
    const id = _anRunId(d.run_dir);
    if (!id) continue;
    const cur = idx.get(id) || { id, brief: null, family: null, version: null, tags: new Set() };
    if (d.brief && !cur.brief) cur.brief = String(d.brief);
    if (d.family && !cur.family) cur.family = String(d.family);
    if (d.objective_version != null && cur.version == null) cur.version = d.objective_version;
    if (sec.id !== "default") cur.tags.add(_anTag(sec));
    idx.set(id, cur);
  }
  return idx;
}

/** Human run name: "brief · family" (withFamily) or just the brief, falling back to family / id. */
function _anRunLabel(idx, runDir, fallback, withFamily = true) {
  const id = _anRunId(runDir);
  const info = id ? idx.get(id) : null;
  const name = info && (info.brief || info.family)
    ? (withFamily || !info.brief ? [info.brief, info.family] : [info.brief]).filter(Boolean).join(" · ")
    : (id || fallback || "run");
  return `<b class="mono">${esc(name)}</b>`;
}

/** Convergence facts the page states; every field comes from the stored run object. */
function _anConvStats(run) {
  const curve = _anArr(run && run.curve)
    .filter(p => p && isFinite(Number(p.n)) && isFinite(Number(p.best)));
  if (!curve.length) return null;
  const last = curve[curve.length - 1];
  const seed = Number(curve[0].best);
  const best = isFinite(Number(run.final_best)) ? Number(run.final_best) : Number(last.best);
  const nNew = isFinite(Number(run.n_new_valid)) ? Number(run.n_new_valid) : Number(last.n);
  const plateau = isFinite(Number(run.evals_to_1pct)) ? Number(run.evals_to_1pct) : null;
  const kinds = Object.entries(_anObj(run.refusals)).filter(([, v]) => isFinite(Number(v)))
    .map(([k, v]) => [k, Number(v)]).sort((a, b) => b[1] - a[1]);
  const refused = kinds.reduce((a, [, v]) => a + v, 0);
  const rows = isFinite(Number(run.n_rows)) ? Number(run.n_rows) : null;
  const wallAt = (n) => {
    let w = null;
    for (const p of curve) if (Number(p.n) <= n && isFinite(Number(p.wall_s))) w = Number(p.wall_s);
    return w;
  };
  const wallEnd = wallAt(Infinity);
  const wallPlateau = plateau != null ? wallAt(plateau) : null;
  return {
    seed, best, nNew, plateau, refused, rows, kinds, wallEnd, wallPlateau,
    still: run.last20_improvement === true,
    stillPct: isFinite(Number(run.last20_improvement_pct)) ? Number(run.last20_improvement_pct) : null,
    improvePct: seed > 0 ? (seed - best) / seed * 100 : null,
    refusedPct: rows ? refused / rows * 100 : null,
    slackPct: (plateau != null && nNew > 0) ? Math.max(0, (nNew - plateau) / nNew * 100) : null,
  };
}

/** Rule-built next-solve actions. Each rule fires only when its stored evidence exists. */
function analysisActions(sections, errors) {
  const idx = _anRunIndex(sections);
  const acts = [];
  const wallSecs = sections.filter(s => s.tool === "walls" && s.data);

  // 1. Walls with a widen proposal: the search wanted more room.
  for (const sec of wallSecs) {
    const d = sec.data;
    const walls = new Map(_anArr(d.walls).filter(w => w && w.key != null).map(w => [String(w.key), w]));
    const items = _anArr(d.proposal).filter(p => p && p.key != null && /^widen/.test(String(p.action || ""))).map(p => {
      const w = walls.get(String(p.key)) || {};
      const lower = /_lo$/.test(String(p.action)), upper = /_hi$/.test(String(p.action));
      const frac = Number(lower ? w.frac_lo : upper ? w.frac_hi : NaN);
      const from = lower ? `${_anVal(w.lo)} → <b>${_anVal(p.new_lo)}</b>` : upper ? `${_anVal(w.hi)} → <b>${_anVal(p.new_hi)}</b>`
        : `${_anVal(p.new_lo)} … ${_anVal(p.new_hi)}`;
      return { p, frac, side: lower ? "lower" : upper ? "upper" : "", from };
    });
    if (!items.length) continue;
    const fracTxt = (it) => isFinite(it.frac) ? `${_anPct(it.frac * 100, 0)} of the best designs` : "most of the best designs";
    const one = items.length === 1 ? items[0] : null;
    acts.push({ pri: 1, kind: "Bounds",
      title: one
        ? `Widen <span class="mono">${esc(one.p.key)}</span> ${one.side} limit: <span class="mono">${one.from}</span>`
        : `Widen ${fmt(items.length, 0)} ${esc(d.family || "")} limits the best designs are pressed against`,
      detail: (one
        ? `${fracTxt(one)} sit pressed against this limit — the optimiser wanted to go further than the box allowed.`
        : `<ul class="an-act-list">${items.map(it => `<li><span class="mono">${esc(it.p.key)}</span> ${it.side} limit <span class="mono">${it.from}</span> — ${fracTxt(it)} sit at it</li>`).join("")}</ul>The optimiser wanted to go further than the box allowed.`)
        + " Check each new value is physically safe before using it.",
      ev: `${_anRunLabel(idx, d.run_dir)} · ${esc(items[0].p.reason || "")}`,
      go: _anGoLaunch(idx, d.run_dir, "edit the family bounds first — launch does not change them") });
  }

  // 2/5. Budget: still improving (too short) or settled early (budget slack).
  for (const { sec, run } of analysisConvergenceRuns(sections)) {
    const st = _anConvStats(run);
    if (!st) continue;
    const who = _anRunLabel(idx, run.run_dir, sec.id);
    if (st.still) {
      acts.push({ pri: 1, kind: "Budget",
        title: `Give ${who} more evaluations`,
        detail: `Best J was still falling in the last 20% of the run${st.stillPct != null ? ` (${_anPct(st.stillPct)} further gain)` : ""} after ${fmt(st.nNew, 0)} valid evaluations${st.wallEnd ? ` and ${_anDur(st.wallEnd)}` : ""}. The search had not finished — continue it from its best, or re-run with a larger budget.`,
        ev: `${_runBaseName(run.run_dir)}`, go: _anGoRun(run.run_dir, "Open the run to continue it (Run setup & controls)") });
    } else if (st.slackPct != null && st.slackPct >= 50) {
      const tail = (st.wallEnd != null && st.wallPlateau != null) ? ` (${_anDur(st.wallEnd - st.wallPlateau)})` : "";
      acts.push({ pri: 3, kind: "Budget",
        title: `${who} settled early — budget to spare`,
        detail: `It came within 1% of its final best after ${fmt(st.plateau, 0)} of ${fmt(st.nNew, 0)} valid evaluations; the last ${_anPct(st.slackPct, 0)}${tail} improved J by less than 1%. A shorter budget, or the same budget split across extra seeds, buys more information.`,
        ev: `${_runBaseName(run.run_dir)}` });
    }
    // 3. Refusals: budget spent without a solve.
    if (st.refusedPct != null && st.refusedPct >= 25 && st.kinds.length) {
      const [k0, v0] = st.kinds[0];
      acts.push({ pri: 2, kind: "Bounds",
        title: `Stop spending ${_anPct(st.refusedPct, 0)} of ${who}'s budget on refused designs`,
        detail: `${fmt(st.refused, 0)} of ${fmt(st.rows, 0)} evaluations never reached the solver — mostly <span class="mono">${esc(k0)}</span> (${fmt(v0, 0)}). Narrowing the box to where good designs live (below) turns more of the budget into real solves.`,
        ev: `${_runBaseName(run.run_dir)} · ${st.kinds.map(([k, v]) => `${esc(k)} ${fmt(v, 0)}`).join(" · ")}` });
    }
  }

  // 4. Narrow proposals, one action per walls section.
  for (const sec of wallSecs) {
    const d = sec.data;
    const walls = new Map(_anArr(d.walls).filter(w => w && w.key != null).map(w => [String(w.key), w]));
    const nar = _anArr(d.proposal).filter(p => p && p.key != null && String(p.action) === "narrow")
      .map(p => {
        const w = walls.get(String(p.key)) || {};
        const span = Number(w.hi) - Number(w.lo), nspan = Number(p.new_hi) - Number(p.new_lo);
        return { p, w, keep: (span > 0 && isFinite(nspan)) ? nspan / span : 1 };
      }).sort((a, b) => a.keep - b.keep);
    if (!nar.length) continue;
    const top = nar.slice(0, 3).map(({ p, w }) =>
      `<span class="mono">${esc(p.key)}</span> ${_anVal(w.lo)}…${_anVal(w.hi)} → <b class="mono">${_anVal(p.new_lo)}…${_anVal(p.new_hi)}</b>`).join("; ");
    acts.push({ pri: 2, kind: "Bounds",
      title: `Narrow ${fmt(nar.length, 0)} ${esc(d.family || "")} knob${nar.length === 1 ? "" : "s"} to where the best 10% live`,
      detail: `Biggest cuts: ${top}. A tighter box focuses the next search on proven ground; keep the wide box for exploration runs. Full list under “Where the best designs live”.`,
      ev: `${_anRunLabel(idx, d.run_dir)} · top-decile span padded 5%`,
      go: _anGoLaunch(idx, d.run_dir, "edit the family bounds first — launch does not change them") });
  }

  // 6. Screen fidelity.
  for (const sec of sections.filter(s => s.tool === "fidelity" && s.data)) {
    const d = sec.data;
    const bias = Number(d.bias_median_pct), t5 = Number(d.spearman_top5);
    if (!(isFinite(bias) && Math.abs(bias) >= 10) && !(isFinite(t5) && t5 < 0.7)) continue;
    const dir = bias >= 0 ? "higher (worse)" : "lower (better)";
    acts.push({ pri: 2, kind: "Verify",
      title: `Verify more than the screen's #1`,
      detail: `On ${fmt(d.n_pairs, 0)} designs solved both ways, verify J came out ${_anPct(Math.abs(bias))} ${dir} than screen J (median)${isFinite(t5) ? `, and the screen's ranking of its top 5 agrees with verify only at ρ = ${_anNum(t5)}` : ""}. Send the top 5 or more to verify and pick the winner on verify J.`,
      ev: `${_anRunLabel(idx, d.run_dir)}`, go: _anGoRun(d.run_dir, "Open the run for its verify command") });
  }

  // 7. Objective bottleneck: a big share of J AND still over tolerance in the best 10%.
  for (const sec of sections.filter(s => s.tool === "term_balance" && s.data)) {
    const d = sec.data, sh = _anObj(d.shares), raw = _anObj(d.top_decile_raw), tol = _anObj(d.tolerances);
    for (const t of Object.keys(sh)) {
      const share = Number(sh[t] && sh[t].median), r = Number(raw[t] && raw[t].median), tl = Number(tol[t]);
      if (!(share >= 0.15 && tl > 0 && isFinite(r) && r / tl > 1)) continue;
      acts.push({ pri: 2, kind: "Objective",
        title: `<span class="mono">${esc(t)}</span> is what holds ${_anRunLabel(idx, d.run_dir)} back`,
        detail: `It makes up ${_anPct(share * 100, 0)} of J, and even the best 10% of designs sit at ${(r / tl).toFixed(1)}× its tolerance (${_anVal(r)} vs ${_anVal(tl)}). Either this geometry family can't reach that target, or the tolerance is stricter than the brief needs — decide which before the next run.`,
        ev: `term_balance ${esc(_anTag(sec))} · weight ${_anVal(_anObj(d.weights)[t])}`,
        go: `<a class="an-go" href="#/briefs">Review the brief's tolerances →</a>` });
    }
  }

  // 8. Dominant driver (only when the surrogate explains J reasonably well).
  for (const sec of sections.filter(s => s.tool === "sensitivity" && s.data)) {
    const d = sec.data, sur = _anObj(d.surrogate);
    const imp = _anArr(sur.importance).filter(i => i && i.key != null && isFinite(Number(i.permutation_importance)))
      .sort((a, b) => Number(b.permutation_importance) - Number(a.permutation_importance));
    if (sur.available !== true || !(Number(sur.r2) >= 0.4) || imp.length < 2) continue;
    const a = Number(imp[0].permutation_importance), b = Number(imp[1].permutation_importance);
    if (!(a > 0 && a >= 2 * Math.max(b, 0))) continue;
    const sp = _anArr(d.spearman).find(p => p && String(p.key) === String(imp[0].key));
    const shift = _anArr(d.top_decile_shift).find(p => p && String(p.key) === String(imp[0].key));
    const rho = sp ? Number(sp.rho) : NaN;
    const dirTxt = isFinite(rho) && Math.abs(rho) >= 0.1
      ? ` Larger values went with ${rho < 0 ? "better (lower)" : "worse (higher)"} J (ρ = ${rho.toFixed(2)}).` : "";
    const shiftTxt = shift && isFinite(Number(shift.mean_top)) && isFinite(Number(shift.mean_all))
      ? ` The best 10% average ${_anVal(shift.mean_top)} against ${_anVal(shift.mean_all)} overall.` : "";
    acts.push({ pri: 3, kind: "Insight",
      title: `<span class="mono">${esc(imp[0].key)}</span> drives J in ${_anRunLabel(idx, d.run_dir)}`,
      detail: `Shuffling it moves J by ${_anVal(a)} on average — ${b > 0 ? `${(a / b).toFixed(1)}×` : "far more than"} the next knob (<span class="mono">${esc(imp[1].key)}</span>).${dirTxt}${shiftTxt} Spend exploration on this knob; the weak ones can stay fixed.`,
      ev: `sensitivity ${esc(_anTag(sec))} · surrogate R² ${_anNum(sur.r2)}` });
  }

  // 9. Sections that refused to run are knowledge gaps.
  for (const e of _anArr(errors)) {
    const msg = String(e && e.error || "");
    const seed = String(e && e.tool) === "seed_variance";
    acts.push({ pri: 3, kind: "Gap",
      title: seed ? "Seed repeatability is still unknown" : `${esc(e.tool || "a section")} was not computed`,
      detail: seed
        ? "The seed check refused to pool its runs because they are not one task/scoring identity, so nobody can yet say whether a best J is skill or luck. Run five seeds of one brief, on one lane, with one identical config."
        : "This section refused to run; nothing was estimated in its place. See the message below.",
      ev: `<span class="mono">${esc(e && e.id)}</span> · ${esc(msg.length > 90 ? msg.slice(0, 90) + "…" : msg)}` });
  }
  return acts.sort((a, b) => a.pri - b.pri);
}

const _AN_PRI_HEAD = { 1: "Do first", 2: "Then", 3: "Good to know" };

/** Follow-through links for an action: open the run (continue / verify live there) or open Quick
 *  launch with the run's brief prefilled. Bounds are family-config edits the launch form cannot
 *  carry, so that link says so instead of implying the change is applied. */
function _anGoRun(runDir, label) {
  const id = _anRunId(runDir);
  return id ? `<a class="an-go" href="#/run/${encodeURIComponent(id)}">${esc(label)} →</a>` : "";
}
function _anGoLaunch(idx, runDir, note) {
  const id = _anRunId(runDir), info = id ? idx.get(id) : null;
  if (!info || !info.brief) return "";
  return `<a class="an-go" href="#/launch?brief=${encodeURIComponent(info.brief)}&tier=screen">New screen run on ${esc(info.brief)} →</a>${note ? ` <span class="muted">${esc(note)}</span>` : ""}`;
}

function analysisActionsHtml(acts) {
  if (!acts.length) return "";
  let n = 0, lastPri = null;
  const items = acts.map(a => {
    const head = a.pri !== lastPri ? `<li class="an-act-group">${esc(_AN_PRI_HEAD[a.pri] || "")}</li>` : "";
    lastPri = a.pri;
    n += 1;
    return `${head}<li class="an-act an-act-p${a.pri}">
      <span class="an-act-n" aria-hidden="true">${n}</span>
      <div class="an-act-body">
        <div class="an-act-title">${a.title}</div>
        <div class="an-act-text">${a.detail}</div>
        <div class="an-meta">${a.ev}</div>
        ${a.go ? `<div class="an-go-row">${a.go}</div>` : ""}
      </div>
      <span class="an-act-kind">${esc(a.kind)}</span>
    </li>`;
  }).join("");
  return `<section class="card an-block" id="an-s-actions">
    <div class="eyebrow">Next solves</div>
    <h2>What to change before the next run</h2>
    <p class="muted">Built from the evidence below. Nothing here is applied automatically — each line says which run it came from.</p>
    <ol class="an-acts">${items}</ol>
  </section>`;
}

function _anNavHtml(have) {
  const links = [["actions", "Actions"], ["runs", "Runs"], ["score", "Score"], ["bounds", "Bounds"],
    ["drivers", "Drivers"], ["fidelity", "Screen vs verify"], ["gaps", "Not computed"], ["tech", "Technical"]]
    .filter(([k]) => have.has(k));
  if (links.length < 3) return "";
  return `<nav class="an-nav" aria-label="Report sections">${links.map(([k, t]) =>
    `<button type="button" class="an-nav-btn" onclick="document.getElementById('an-s-${k}')?.scrollIntoView({behavior:'smooth',block:'start'})">${esc(t)}</button>`).join("")}</nav>`;
}

function _anTitleOf(id) {
  const m = /^day_(\d{4})-(\d{2})-(\d{2})$/.exec(String(id || ""));
  if (!m) return esc(id || "analysis");
  const dt = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
  return `Day report · ${dt.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" })}`;
}

function analysisHeroHtml(d, sections, errors, acts) {
  const conv = analysisConvergenceRuns(sections);
  const stats = conv.map(c => _anConvStats(c.run)).filter(Boolean);
  const still = stats.filter(s => s.still).length;
  const rows = stats.reduce((a, s) => a + (s.rows || 0), 0);
  const refused = stats.reduce((a, s) => a + (s.rows ? s.refused : 0), 0);
  const props = sections.filter(s => s.tool === "walls" && s.data).flatMap(s => _anArr(s.data.proposal));
  const widen = props.filter(p => p && /^widen/.test(String(p.action || ""))).length;
  const narrow = props.filter(p => p && String(p.action) === "narrow").length;
  const fid = sections.find(s => s.tool === "fidelity" && s.data);
  const fd = fid ? _anObj(fid.data) : null;
  const versions = [...new Set(conv.map(c => objectiveVersionOf(c.run)))].sort((a, b) => b - a);
  const nErrors = Array.isArray(errors) ? errors.length : 0;

  const kpis = [];
  if (conv.length) {
    kpis.push(_anKpi("runs analysed", fmt(conv.length, 0), "",
      `${fmt(conv.length - still, 0)} settled · ${fmt(still, 0)} still improving`));
  }
  if (rows > 0) {
    const pct = refused / rows * 100;
    kpis.push(_anKpi("budget never solved", _anPct(pct, 0), pct >= 25 ? "warn" : "",
      `${fmt(refused, 0)} of ${fmt(rows, 0)} evaluations refused`));
  }
  if (props.length) kpis.push(_anKpi("bound changes proposed", fmt(widen + narrow, 0), widen ? "warn" : "", `${fmt(widen, 0)} widen · ${fmt(narrow, 0)} narrow`));
  if (fd && fd.bias_median_pct != null) {
    const b = Number(fd.bias_median_pct);
    kpis.push(_anKpi("screen optimism", `${b >= 0 ? "+" : "−"}${_anPct(Math.abs(b), 0)}`,
      Math.abs(b) >= 10 ? "warn" : "", "verify J vs screen J, median"));
  }
  if (nErrors) kpis.push(_anKpi("not computed", fmt(nErrors, 0), "bad", `section${nErrors === 1 ? "" : "s"} refused to run`));

  const p1 = acts.filter(a => a.pri === 1).length;
  const lede = [
    conv.length ? `${fmt(conv.length, 0)} search run${conv.length === 1 ? "" : "s"}${versions.length > 1 ? ` across ${versions.length} objective versions (J v${versions.join(", v")})` : ""}.` : "",
    p1 ? `${fmt(p1, 0)} change${p1 === 1 ? "" : "s"} should go into the next solves first; ${fmt(acts.length - p1, 0)} more below.` : (acts.length ? `${fmt(acts.length, 0)} findings below.` : ""),
  ].filter(Boolean).join(" ");

  const meta = [d && d.generated_utc ? `generated ${esc(String(d.generated_utc).replace("T", " ").replace("Z", " UTC"))}` : null,
    d && d.id ? `<span class="mono">${esc(d.id)}</span>` : null].filter(Boolean).join(" · ");
  return `<header class="card an-hero">
    <div class="eyebrow">Analysis report</div>
    <h1 class="an-h1">${_anTitleOf(d && d.id)}</h1>
    ${lede ? `<p class="lede">${lede}</p>` : ""}
    ${kpis.length ? `<div class="kpis">${kpis.join("")}</div>` : ""}
    <p class="an-meta">${meta}</p>
  </header>`;
}

// B. Runs at a glance: scoreboard + convergence small multiples -----------

function _anSpark(curve) {
  return sparkline(_anCurve(curve), { log: true, label: "best-so-far J, log scale" });
}

function _anBudgetBar(st) {
  if (!st || !st.rows) return "";
  const useful = st.still || st.plateau == null ? st.nNew : Math.min(st.plateau, st.nNew);
  const after = Math.max(0, st.nNew - useful);
  const other = Math.max(0, st.rows - st.nNew - st.refused);
  const pct = v => _anPct(v / st.rows * 100, 0);
  return stackBarHtml([
    { value: useful, cls: "an-bud-use", title: `solved while improving: ${fmt(useful, 0)} (${pct(useful)})` },
    { value: after, cls: "an-bud-late", title: `solved after settling (<1% gain): ${fmt(after, 0)} (${pct(after)})` },
    { value: st.refused, cls: "an-bud-ref", title: `refused before solving: ${fmt(st.refused, 0)} (${pct(st.refused)})` },
    { value: other, cls: "an-bud-oth", title: `cached / other: ${fmt(other, 0)}` },
  ], { total: st.rows, cls: "an-bud",
    ariaLabel: `${fmt(useful, 0)} solved while improving, ${fmt(after, 0)} solved after settling, ${fmt(st.refused, 0)} refused, of ${fmt(st.rows, 0)}` })
    + `<div class="an-meta">${fmt(st.nNew, 0)} solved · ${fmt(st.refused, 0)} refused${st.wallEnd ? ` · ${_anDur(st.wallEnd)}` : ""}</div>`;
}

function analysisScoreboardHtml(sections) {
  const conv = analysisConvergenceRuns(sections);
  if (!conv.length) return "";
  const byV = new Map();
  for (const c of conv) {
    const v = objectiveVersionOf(c.run);
    if (!byV.has(v)) byV.set(v, []);
    byV.get(v).push(c);
  }
  const groups = [...byV.entries()].sort((a, b) => b[0] - a[0]).map(([v, list]) => {
    const rows = list.map(({ sec, run }) => {
      const st = _anConvStats(run);
      if (!st) return "";
      const id = _anRunId(run.run_dir);
      const status = st.still
        ? `<span class="pill warn">▲ still improving${st.stillPct != null ? ` +${_anPct(st.stillPct)}` : ""}</span>`
        : `<span class="pill good">✓ settled</span>`;
      const when = st.plateau != null ? `<div class="an-meta">within 1% after ${fmt(st.plateau, 0)} evals</div>` : "";
      return `<div class="an-sb-row" role="row">
        <div class="an-sb-name" role="cell"><b class="mono">${esc(run.brief || id || sec.id)}</b>
          <div class="an-meta">${[run.family ? esc(run.family) : "", sec.id !== "default" ? `<span class="an-tag">${esc(_anTag(sec))}</span>` : "",
            id ? `<a href="#/run/${encodeURIComponent(id)}" class="mono">${esc(id.replace(/^(\d{8})T(\d{4})\d*Z-/, "$1 $2 · "))}</a>` : ""].filter(Boolean).join(" ")}</div></div>
        <div class="an-sb-spark" role="cell">${_anSpark(run.curve)}</div>
        <div class="an-sb-j" role="cell"><span class="an-sb-seed">${_anVal(st.seed)} →</span> <b>${_anVal(st.best)}</b>
          ${st.improvePct != null ? `<div class="an-meta">−${_anPct(st.improvePct, 0)} from seed</div>` : ""}</div>
        <div class="an-sb-status" role="cell">${status}${when}</div>
        <div class="an-sb-bud" role="cell">${_anBudgetBar(st)}</div>
      </div>`;
    }).join("");
    return `<div class="an-sb-group" role="rowgroup"><div class="an-sb-ghead">Objective J v${esc(_trimNum(v))}<span class="muted"> — compare J only inside this group</span></div>${rows}</div>`;
  }).join("");
  const cards = conv.map(({ sec, run }) => analysisConvergenceCardHtml(sec, run)).filter(Boolean).join("");
  return `<section class="card an-block" id="an-s-runs">
    <div class="eyebrow">Runs at a glance</div>
    <h2>How each search went</h2>
    <p class="muted">Lower J is better. The line is best-so-far J (log scale). The bar shows where the evaluation budget went.</p>
    <div class="an-legend">
      <span><i class="an-sw an-bud-use"></i>solved while improving</span>
      <span><i class="an-sw an-bud-late"></i>solved after settling (&lt;1% gain)</span>
      <span><i class="an-sw an-bud-ref"></i>refused before solving</span>
    </div>
    <div class="an-sb" role="table" aria-label="Run scoreboard">
      <div class="an-sb-row an-sb-head" role="row"><div role="columnheader">Run</div><div role="columnheader">Best J over time</div>
        <div role="columnheader">Seed → best J</div><div role="columnheader">Status</div><div role="columnheader">Budget</div></div>
      ${groups}
    </div>
    ${cards ? `<details class="an-details an-conv-details" open><summary>Convergence detail — one chart per run</summary><div class="an-conv-grid">${cards}</div></details>` : ""}
  </section>`;
}


function _anDrawConvergence(svg, run) {
  const pts = _anCurve(run && run.curve).filter(p => p[1] > 0);
  if (!pts.length) return;
  const maxN = Math.max(1, ...pts.map(p => p[0]));
  const ys = pts.map(p => p[1]);
  const [lo, hi] = logNiceLimits(Math.min(...ys), Math.max(...ys));
  // Under one decade the 1-2-5 ladder gives only the ends; fall back to evenly spaced values.
  let ylt = logTicks(lo, hi);
  if (ylt.length < 3) ylt = niceTicks(lo, hi, 4).filter(v => v >= lo && v <= hi);
  const plateau = Number(run && run.evals_to_1pct);
  const settled = run && run.last20_improvement !== true && isFinite(plateau) && plateau < maxN;
  chart(svg, {
    H: 200, ylog: true,
    xlim: [0, maxN], ylim: [lo, hi],
    xticks: niceTicks(0, maxN, 5), yticks: ylt,
    xlabel: "valid evaluations", ylabel: "best J",
    series: [{ pts, color: css("--best"), w: 2 }],
    refLines: [{ y: pts[0][1], label: "seed", dash: true }],
    unscored: settled ? [{ x0: plateau, x1: maxN, label: "<1% gain" }] : [],
    markers: false,
    ariaLabel: `best-so-far objective for ${_runBaseName(run && run.run_dir)}, log scale`,
  });
}

function analysisConvergenceCardHtml(sec, run) {
  const st = _anConvStats(run);
  if (!st) return "";
  const badge = st.still
    ? `<span class="pill warn">▲ still improving</span>` : `<span class="pill good">✓ settled</span>`;
  const chartId = _anChartJob("convergence", run);
  const bits = [`best J ${_anVal(st.best)}`, `${fmt(st.nNew, 0)} valid evals`];
  if (st.plateau != null) bits.push(`within 1% after ${fmt(st.plateau, 0)}`);
  return `<div class="an-conv">
    <div class="an-card-head"><h3 class="an-h3"><span class="mono">${esc(run.brief || _anRunId(run.run_dir) || sec.id)}</span>
      <span class="muted">${esc([run.family, jVersionLabel(run)].filter(Boolean).join(" · "))}</span></h3>${badge}</div>
    <svg id="${chartId}" class="an-chart" style="width:100%" role="img" aria-label="best-so-far objective"></svg>
    <div class="an-meta">${bits.join(" · ")}</div>
    <div class="an-meta">${_anRunLink(run.run_dir)}</div>
  </div>`;
}

function analysisConvergenceGridHtml(sections) {
  const cards = analysisConvergenceRuns(sections)
    .map(({ sec, run }) => analysisConvergenceCardHtml(sec, run)).filter(Boolean);
  return cards.length ? `<div class="an-conv-grid">${cards.join("")}</div>` : "";
}

// C. What the score is made of ---------------------------------------------

function analysisTermBalanceHtml(sections) {
  const secs = sections.filter(s => s.tool === "term_balance" && s.data
    && Object.keys(_anObj(s.data.shares)).length);
  if (!secs.length) return "";
  const idx = _anRunIndex(sections);
  const body = secs.map(sec => {
    const d = sec.data;
    const shares = _anObj(d.shares), weights = _anObj(d.weights), tol = _anObj(d.tolerances), raw = _anObj(d.top_decile_raw);
    const med = t => Number(shares[t] && shares[t].median) || 0;
    const terms = Object.keys(shares).sort((a, b) => med(b) - med(a));
    const slot = (i) => i < ANALYSIS_TERM_PALETTE - 1 ? i + 1 : ANALYSIS_TERM_PALETTE;   // slot 8 = "other"
    const bar = stackBarHtml(terms.map((t, i) => ({
      value: med(t), cls: `cat-${slot(i)}`, label: `${t} ${(med(t) * 100).toFixed(0)}%`,
      title: `${t}: ${(med(t) * 100).toFixed(1)}% of J (median), mean ${_anPct(Number(shares[t] && shares[t].mean) * 100)}`,
    })), { cls: "an-term-bar-lg", ariaLabel: "median share of J by term" });
    const rows = terms.map((t, i) => {
      const r = Number(raw[t] && raw[t].median), tl = Number(tol[t]);
      const ratio = (tl > 0 && isFinite(r)) ? r / tl : null;
      const over = ratio != null && ratio > 1;
      const bullet = ratio != null
        ? `<div class="an-tol" title="${esc(`best-10% median ${_anVal(r)} vs tolerance ${_anVal(tl)}`)}"><div class="an-tol-fill${over ? " over" : ""}" style="width:${(Math.min(ratio, 3) / 3 * 100).toFixed(1)}%"></div><div class="an-tol-mark"></div></div>
           <span class="mono${over ? " an-over" : ""}">${ratio.toFixed(2)}×${over ? " over" : ""}</span>` : `<span class="muted">–</span>`;
      return `<tr><td><span class="an-sw cat-${slot(i)}"></span> <span class="mono">${esc(t)}</span></td>
        <td class="r mono">${_anPct(med(t) * 100, 0)}</td>
        <td class="r mono">${weights[t] != null ? _anVal(weights[t]) : "–"}</td>
        <td class="r mono">${tol[t] != null ? _anVal(tol[t]) : "–"}</td>
        <td class="r mono">${isFinite(r) ? _anVal(r) : "–"}</td>
        <td class="an-tol-cell">${bullet}</td></tr>`;
    }).join("");
    return `<div class="an-sec">
      <div class="an-sec-head">${_anRunLabel(idx, d.run_dir, sec.id, false)} <span class="muted">${esc([d.family, jVersionLabel(d), d.n_valid != null ? `${fmt(d.n_valid, 0)} valid designs` : ""].filter(Boolean).join(" · "))}</span></div>
      ${bar}
      <div class="tbl-wrap"><table class="an-tbl"><thead><tr><th>Term</th><th class="r">Share of J</th><th class="r">Weight</th><th class="r">Tolerance</th><th class="r">Best 10% (median)</th><th>vs tolerance <span class="muted">(1× = on target)</span></th></tr></thead>
        <tbody>${rows}</tbody></table></div>
    </div>`;
  }).join("");
  return `<section class="card an-block" id="an-s-score">
    <div class="eyebrow">Objective balance</div>
    <h2>What the score is made of</h2>
    <p class="muted">Each bar splits J into its terms — the big segments are where the optimiser spent its effort. The right-hand column asks whether the best 10% of designs actually reach each term's tolerance; a term that is both large and over tolerance is the bottleneck.</p>
    ${body}
  </section>`;
}

// D. Where the best designs live (bound walls + proposals) ------------------

function analysisWallsSectionHtml(sections) {
  const secs = sections.filter(s => s.tool === "walls" && s.data
    && (_anArr(s.data.walls).length || _anArr(s.data.proposal).length));
  if (!secs.length) return "";
  const idx = _anRunIndex(sections);
  const body = secs.map(sec => {
    const d = sec.data, walls = _anArr(d.walls).filter(w => w && w.key != null);
    const prop = new Map(_anArr(d.proposal).filter(p => p && p.key != null).map(p => [String(p.key), p]));
    const show = [], quiet = [];
    for (const w of walls) {
      const p = prop.get(String(w.key));
      if (w.wall_lo || w.wall_hi || p) show.push({ w, p }); else quiet.push(String(w.key));
    }
    for (const [k, p] of prop) if (!walls.some(w => String(w.key) === k)) show.push({ w: { key: k }, p });
    const rank = ({ w, p }) => (w.wall_lo || w.wall_hi) ? 0 : (p && /^widen/.test(String(p.action))) ? 1 : 2;
    const keep = ({ w, p }) => {
      const s = Number(w.hi) - Number(w.lo), n = p ? Number(p.new_hi) - Number(p.new_lo) : s;
      return s > 0 && isFinite(n) ? n / s : 1;
    };
    show.sort((a, b) => rank(a) - rank(b) || keep(a) - keep(b));
    const rows = show.map(({ w, p }) => {
      const lo = Number(w.lo), hi = Number(w.hi), nlo = p ? Number(p.new_lo) : lo, nhi = p ? Number(p.new_hi) : hi;
      const vals = [lo, hi, nlo, nhi].filter(isFinite);
      if (!vals.length) return "";
      const a = Math.min(...vals), b = Math.max(...vals), span = b > a ? b - a : 1;
      const L = v => ((v - a) / span * 100).toFixed(2);
      const box = isFinite(lo) && isFinite(hi) ? `<div class="an-bx-box" style="left:${L(lo)}%;width:${(Number(L(hi)) - Number(L(lo))).toFixed(2)}%"></div>` : "";
      const pr = p && isFinite(nlo) && isFinite(nhi) ? `<div class="an-bx-prop" style="left:${L(nlo)}%;width:${(Number(L(nhi)) - Number(L(nlo))).toFixed(2)}%"></div>` : "";
      const wl = w.wall_lo && isFinite(lo) ? `<div class="an-bx-wall" style="left:${L(lo)}%" title="${esc(`${_anPct(Number(w.frac_lo) * 100, 0)} of the best designs at the lower limit`)}"></div>` : "";
      const wh = w.wall_hi && isFinite(hi) ? `<div class="an-bx-wall" style="left:${L(hi)}%" title="${esc(`${_anPct(Number(w.frac_hi) * 100, 0)} of the best designs at the upper limit`)}"></div>` : "";
      const verdict = (w.wall_lo || w.wall_hi)
        ? `<span class="an-flag warn">wall ${w.wall_lo ? "low" : "high"} · ${_anPct(Number(w.wall_lo ? w.frac_lo : w.frac_hi) * 100, 0)}</span>`
        : p ? `<span class="an-flag">${esc(String(p.action).replace(/_/g, " "))}</span>` : "";
      const nums = `${_anVal(lo)} … ${_anVal(hi)}${p ? ` → <b>${_anVal(nlo)} … ${_anVal(nhi)}</b>` : ""}`;
      return `<div class="an-bx-row" title="${esc(p && p.reason ? p.reason : "")}">
        <span class="mono an-bx-key">${esc(w.key)}</span>
        <div class="an-bx-track" role="img" aria-label="${esc(`${w.key}: current ${_anVal(lo)} to ${_anVal(hi)}${p ? `, proposed ${_anVal(nlo)} to ${_anVal(nhi)}` : ""}`)}">${box}${pr}${wl}${wh}</div>
        <span class="mono an-bx-nums">${nums}</span>
        <span class="an-bx-verdict">${verdict}</span>
      </div>`;
    }).join("");
    return `<div class="an-sec">
      <div class="an-sec-head">${_anRunLabel(idx, d.run_dir, sec.id, false)} <span class="muted">${esc([d.family, d.top_decile_n != null ? `best ${fmt(d.top_decile_n, 0)} designs` : ""].filter(Boolean).join(" · "))}</span></div>
      ${rows ? `<div class="an-bx">${rows}</div>` : ""}
      ${quiet.length ? `<p class="an-meta">No change suggested for ${fmt(quiet.length, 0)} knob${quiet.length === 1 ? "" : "s"}: ${quiet.map(esc).join(", ")}</p>` : ""}
      <div class="an-meta">${_anRunLink(d.run_dir)}</div>
    </div>`;
  }).join("");
  return `<section class="card an-block" id="an-s-bounds">
    <div class="eyebrow">Search box</div>
    <h2>Where the best designs live</h2>
    <p class="muted">Each track is one knob's search range. A wall marker means most of the best 10% of designs sat at that limit, so the optimiser wanted more room. Proposals are candidates only; nothing is applied here.</p>
    <div class="an-legend">
      <span><i class="an-sw an-bx-box-sw"></i>current range</span>
      <span><i class="an-sw an-bx-prop-sw"></i>proposed range (best 10% span + 5%)</span>
      <span><i class="an-sw an-bx-wall-sw"></i>wall</span>
    </div>
    ${body}
  </section>`;
}

// E. What moves the score (sensitivity) -------------------------------------

function analysisSensitivitySectionHtml(sections) {
  const secs = sections.filter(s => s.tool === "sensitivity" && s.data && _anArr(s.data.spearman).length);
  if (!secs.length) return "";
  const idx = _anRunIndex(sections);
  const body = secs.map(sec => {
    const d = sec.data, sur = _anObj(d.surrogate);
    const useImp = sur.available === true && _anArr(sur.importance).length > 0;
    const imp = new Map(_anArr(sur.importance).filter(i => i && i.key != null).map(i => [String(i.key), i]));
    const rho = new Map(_anArr(d.spearman).filter(p => p && p.key != null).map(p => [String(p.key), p]));
    const shift = new Map(_anArr(d.top_decile_shift).filter(p => p && p.key != null).map(p => [String(p.key), p]));
    const keys = [...new Set([...rho.keys(), ...imp.keys()])];
    const impOf = k => Number(imp.get(k) && imp.get(k).permutation_importance);
    const rhoOf = k => { const p = rho.get(k); return p ? Number(p.rho != null ? p.rho : p.rho_abs) : NaN; };
    const maxImp = Math.max(0, ...keys.map(impOf).filter(isFinite));
    const score = k => useImp ? (isFinite(impOf(k)) ? impOf(k) : -1) : Math.abs(rhoOf(k)) || 0;
    keys.sort((a, b) => score(b) - score(a));
    const matters = k => (useImp && maxImp > 0 && impOf(k) > 0.02 * maxImp) || Math.abs(rhoOf(k)) >= 0.15;
    const shown = keys.filter(matters), rest = keys.filter(k => !matters(k));
    const row = k => {
      const iv = impOf(k), r = rhoOf(k), sh = shift.get(k);
      const iw = useImp && maxImp > 0 && isFinite(iv) ? Math.max(0, Math.min(100, iv / maxImp * 100)) : 0;
      const dir = !isFinite(r) ? `<span class="muted">–</span>`
        : Math.abs(r) < 0.1 ? `<span class="muted">no clear trend</span>`
        : `<span class="an-dir ${r < 0 ? "good" : "bad"}">larger → ${r < 0 ? "better" : "worse"}</span>`;
      const rw = isFinite(r) ? Math.min(50, Math.abs(r) * 50) : 0;
      const sh2 = sh && isFinite(Number(sh.mean_top)) && isFinite(Number(sh.mean_all))
        ? `<span class="mono">${_anVal(sh.mean_top)}</span> <span class="muted">vs ${_anVal(sh.mean_all)}</span>` : `<span class="muted">–</span>`;
      return `<tr><td class="mono">${esc(k)}</td>
        ${useImp ? `<td><div class="an-ibar"><div class="an-ibar-fill" style="width:${iw.toFixed(1)}%"></div></div></td><td class="r mono">${isFinite(iv) ? _anVal(iv) : "–"}</td>` : ""}
        <td><div class="an-rho"><div class="an-rho-mid"></div><div class="an-rho-fill ${r < 0 ? "neg" : "pos"}" style="width:${rw.toFixed(1)}%"></div></div></td>
        <td class="r mono">${isFinite(r) ? r.toFixed(2) : "–"}</td>
        <td>${dir}</td>
        ${shift.size ? `<td class="r">${sh2}</td>` : ""}</tr>`;
    };
    const head = `<tr><th>Knob</th>${useImp ? `<th colspan="2">Importance <span class="muted">(ΔJ when shuffled)</span></th>` : ""}<th colspan="2">Rank correlation <span class="nocaps">ρ</span></th><th>Direction</th>${shift.size ? `<th class="r">Best 10% vs all (mean)</th>` : ""}</tr>`;
    const r2 = Number(sur.r2);
    const caveat = useImp ? `<p class="an-meta">Importance from a ${esc(sur.model || "surrogate")} fit that explains ${_anPct(r2 * 100, 0)} of J's variation (R²)${r2 < 0.6 ? " — treat the ranking as rough" : ""}. ρ is descriptive, not causal.</p>` : `<p class="an-meta">ρ is descriptive, not causal; no surrogate importance was stored.</p>`;
    return `<div class="an-sec">
      <div class="an-sec-head">${_anRunLabel(idx, d.run_dir, sec.id, false)} <span class="muted">${esc([d.family, jVersionLabel(d), d.n_valid != null ? `n ${fmt(d.n_valid, 0)}` : ""].filter(Boolean).join(" · "))}</span></div>
      <div class="tbl-wrap"><table class="an-tbl"><thead>${head}</thead><tbody>${shown.map(row).join("")}</tbody></table></div>
      ${rest.length ? `<p class="an-meta">No measurable effect (${fmt(rest.length, 0)}): ${rest.map(esc).join(", ")}</p>` : ""}
      ${caveat}
    </div>`;
  }).join("");
  return `<section class="card an-block" id="an-s-drivers">
    <div class="eyebrow">Sensitivity</div>
    <h2>Which knobs move the score</h2>
    <p class="muted">Importance says how much J depends on a knob; direction says which way to push it. “Larger → better” means bigger values went with lower J. Knobs with no measurable effect are candidates to freeze.</p>
    ${body}
  </section>`;
}

// F. Seed variance --------------------------------------------------------

function _anSeedGroups(sv) {
  const direct = _anObj(sv && sv.groups);
  if (Object.keys(direct).length) return direct;
  return _anObj(_anObj(sv && sv.descriptive_historical).groups);
}

function _anSeedStrip(g) {
  const seeds = _anArr(g.seeds).filter(s => s && isFinite(Number(s.best_j)));
  if (!seeds.length) return "";
  const vals = seeds.map(s => Number(s.best_j));
  const lo = Math.min(...vals), hi = Math.max(...vals);
  const span = hi > lo ? hi - lo : 1;
  const pos = v => 2 + ((Number(v) - lo) / span) * 96;
  const ci = _anArr(g.ci95_median_best).map(Number).filter(isFinite);
  let band = "";
  if (ci.length === 2) {
    const a = Math.max(2, Math.min(98, pos(ci[0]))), b = Math.max(2, Math.min(98, pos(ci[1])));
    band = `<div class="an-sv-band" style="left:${Math.min(a, b).toFixed(2)}%;width:${Math.abs(b - a).toFixed(2)}%"></div>`;
  }
  const med = isFinite(Number(g.median_best))
    ? `<div class="an-sv-median" style="left:${Math.max(2, Math.min(98, pos(g.median_best))).toFixed(2)}%"></div>` : "";
  const dots = seeds.map(s => {
    const title = `best J ${_anNum(s.best_j)}${s.run_dir ? " · " + _runBaseName(s.run_dir) : ""}`;
    return `<span class="an-sv-dot" style="left:${pos(s.best_j).toFixed(2)}%" title="${esc(title)}"></span>`;
  }).join("");
  return `<div class="an-sv-track"><div class="an-sv-axis"></div>${band}${dots}${med}</div>`;
}

function analysisSeedVarianceSectionHtml(sections) {
  const secs = sections.filter(s => s.tool === "seed_variance" && s.data
    && Object.keys(_anSeedGroups(s.data)).length);
  if (!secs.length) return "";
  return secs.map(sec => {
    const d = sec.data, groups = _anSeedGroups(d);
    const rows = Object.keys(groups).sort().map(name => {
      const g = _anObj(groups[name]);
      const n = Number(g.n_seeds);
      const pilot = isFinite(n) && n < 5 ? `<span class="pill warn">pilot — not a verdict</span>` : "";
      const stats = [
        g.n_seeds != null ? `n seeds ${fmt(g.n_seeds, 0)}` : null,
        g.median_best != null ? `median best J ${_anNum(g.median_best)}` : null,
        g.spread_best != null ? `spread ${_anNum(g.spread_best)}` : null,
        _anArr(g.ci95_median_best).length === 2
          ? `95% CI ${_anNum(g.ci95_median_best[0])}…${_anNum(g.ci95_median_best[1])}` : null,
      ].filter(Boolean).join(" · ");
      return `<div class="an-sec"><div class="an-card-head"><b class="mono">${esc(name)}</b>${pilot}</div>
        ${_anSeedStrip(g)}
        <div class="an-meta mono">${stats}</div></div>`;
    }).join("");
    const verdicts = _anArr(d.verdicts).filter(v => v && v.verdict && v.verdict !== "indicative");
    const vHtml = verdicts.length ? `<div class="pill-row">${verdicts.map(v => verdictChipHtml(v.verdict)).join("")}</div>` : "";
    return `<div class="card">
      <div class="eyebrow">Seed variance</div>
      <h2>Are the results repeatable across seeds?</h2>
      <p class="muted">One run per seed. A wide spread means the best J depends on luck. The docs treat fewer than five seeds as a pilot, not a verdict.</p>
      ${_anSectionHead(sec)}
      ${rows}
      ${vHtml}
    </div>`;
  }).join("");
}

// G. Fidelity (screen vs verify) ------------------------------------------

function _anDrawFidelity(svg, data) {
  const pts = _anArr(data && data.pairs)
    .filter(p => p && isFinite(Number(p.j_screen)) && isFinite(Number(p.j_verify)))
    .map(p => [Number(p.j_screen), Number(p.j_verify)]);
  if (!pts.length) return;
  const vals = pts.flat();
  const lo = Math.min(...vals), hi = Math.max(...vals);
  const pad = hi > lo ? (hi - lo) * 0.08 : Math.max(1, Math.abs(hi) * 0.05);
  // Same scale on both axes and a square plot area, so the 45° agreement line really is 45°.
  chart(svg, {
    W: 360, square: true,
    xlim: [lo - pad, hi + pad], ylim: [lo - pad, hi + pad],
    xticks: niceTicks(lo - pad, hi + pad, 5), yticks: niceTicks(lo - pad, hi + pad, 5),
    xlabel: "screen J (cheap solve)", ylabel: "verify J",
    series: [
      { pts: [[lo - pad, lo - pad], [hi + pad, hi + pad]], color: css("--rule"), w: 1, dash: true },
      { pts, color: css("--accent"), dots: true, r: 4, opacity: 0.85 },
    ],
    markers: false,
    ariaLabel: "screen versus verify objective scatter with the equal-score diagonal",
  });
}

function analysisFidelitySectionHtml(sections) {
  const secs = sections.filter(s => s.tool === "fidelity" && s.data && _anArr(s.data.pairs).length);
  if (!secs.length) return "";
  const idx = _anRunIndex(sections);
  const body = secs.map(sec => {
    const d = sec.data;
    const pairs = _anArr(d.pairs).filter(p => p && isFinite(Number(p.j_screen)) && isFinite(Number(p.j_verify)));
    const above = pairs.filter(p => Number(p.j_verify) > Number(p.j_screen)).length;
    const chartId = _anChartJob("fidelity", d);
    const bias = Number(d.bias_median_pct);
    const kpis = [
      isFinite(bias) ? _anKpi("verify vs screen", `${bias >= 0 ? "+" : "−"}${_anPct(Math.abs(bias), 0)}`,
        Math.abs(bias) >= 10 ? "warn" : "", bias >= 0 ? "screen looks better than it is" : "screen looks worse than it is") : "",
      d.spearman_all != null ? _anKpi("rank agreement, all", _anNum(d.spearman_all), Number(d.spearman_all) >= 0.6 ? "good" : "warn",
        `Spearman ρ over ${fmt(d.n_pairs != null ? d.n_pairs : pairs.length, 0)} pairs`) : "",
      d.spearman_top5 != null ? _anKpi("rank agreement, top 5", _anNum(d.spearman_top5), Number(d.spearman_top5) >= 0.7 ? "good" : "warn",
        "what matters when picking finalists") : "",
    ].filter(Boolean).join("");
    const table = pairs.length ? `<details class="an-details"><summary>All ${fmt(pairs.length, 0)} pairs</summary>
      <div class="tbl-wrap"><table class="an-tbl"><thead><tr><th>Design</th><th class="r">screen J</th><th class="r">verify J</th><th class="r">bias %</th></tr></thead>
      <tbody>${pairs.slice().sort((a, b) => Number(a.j_screen) - Number(b.j_screen)).map(p => `<tr><td class="mono">${esc(p.design_hash || "–")}</td><td class="r mono">${_anNum(p.j_screen)}</td><td class="r mono">${_anNum(p.j_verify)}</td><td class="r mono">${_anNum(p.bias_pct, 1)}</td></tr>`).join("")}</tbody></table></div></details>` : "";
    return `<div class="an-sec">
      <div class="an-sec-head">${_anRunLabel(idx, d.run_dir, sec.id, false)} <span class="muted">${esc([d.family, jVersionLabel(d), d.n_verify != null ? `${fmt(d.n_verify, 0)} verified of ${fmt(d.n_screen, 0)} screened` : ""].filter(Boolean).join(" · "))}</span></div>
      <div class="an-fid">
        <svg id="${chartId}" class="an-chart an-fid-chart" role="img" aria-label="screen versus verify objective"></svg>
        ${kpis ? `<div class="kpis an-fid-kpis">${kpis}</div>` : ""}
      </div>
      <p class="an-meta">${fmt(above, 0)} of ${fmt(pairs.length, 0)} points sit above the dashed line — those designs scored worse once verified.</p>
      ${table}
      <div class="an-meta">${_anRunLink(d.run_dir)}</div>
    </div>`;
  }).join("");
  return `<section class="card an-block" id="an-s-fidelity">
    <div class="eyebrow">Fidelity</div>
    <h2>Can we trust a screen score?</h2>
    <p class="muted">A screen solve is cheap; a verify solve is accurate. On the dashed line both agree. What matters most is whether the screen puts the right designs at the top.</p>
    ${body}
  </section>`;
}

// H. Link candidates ------------------------------------------------------

function analysisLinksSectionHtml(sections) {
  const secs = sections.filter(s => s.tool === "links" && s.data && _anArr(s.data.proposed_links).length);
  if (!secs.length) return "";
  const idx = _anRunIndex(sections);
  const body = secs.map(sec => {
    const d = sec.data;
    const cards = _anArr(d.proposed_links).filter(p => p && p.knob_b && p.knob_a).map(p => {
      const offN = Number(p.offset);
      const offTxt = isFinite(offN) ? `${offN < 0 ? "−" : "+"} ${Math.abs(offN).toPrecision(4)}` : "+ ?";
      const r2 = Number(p.r2);
      const strong = isFinite(r2) && r2 >= 0.8;
      return `<div class="an-link">
        <div class="mono an-link-eq">${esc(p.knob_b)} ≈ ${_anNum(p.scale, 3)} · ${esc(p.knob_a)} ${offTxt}</div>
        <div class="an-r2"><div class="an-r2-fill${strong ? " ok" : ""}" style="width:${(Math.max(0, Math.min(1, r2)) * 100).toFixed(1)}%"></div><div class="an-r2-bar" title="0.8 bar"></div></div>
        <div class="an-meta">R² ${_anNum(r2, 2)} · ${strong ? "strong enough to consider tying these knobs" : "below the 0.8 bar — a hint, not a rule"} · ${esc(p.source || "proposed")}</div>
      </div>`;
    }).join("");
    return `<div class="an-sec">
      <div class="an-sec-head">${_anRunLabel(idx, d.run_dir, sec.id, false)} <span class="muted">${esc([d.family, d.top_decile_n != null ? `best ${fmt(d.top_decile_n, 0)} designs` : ""].filter(Boolean).join(" · "))}</span></div>
      ${cards}
    </div>`;
  }).join("");
  return `<section class="card an-block" id="an-s-links">
    <div class="eyebrow">Link candidates</div>
    <h2>Knob pairs that move together</h2>
    <p class="muted">Among the best designs these knobs rise and fall together. A strong link could become one knob, shrinking the search. Observed correlation only; nothing is applied.</p>
    ${body}
  </section>`;
}

// I. Not computed (honest callout) ----------------------------------------

function analysisErrorsHtml(errors) {
  if (!Array.isArray(errors) || !errors.length) return "";
  return `<section class="card an-block an-gap" id="an-s-gaps">
    <div class="eyebrow">Not computed</div>
    <h2>${errors.length === 1 ? "One section was not reported" : `${fmt(errors.length, 0)} sections were not reported`}</h2>
    <p class="muted">A refuse-to-run is a result: this tool will not pool runs that are not one task/scoring identity. Nothing was estimated in its place.</p>
    ${errors.map(e => `<div class="an-sec"><div class="an-card-head"><b class="mono">${esc(e.id != null ? e.id : "?")}</b>
      <span class="mono muted">${esc(e.tool || "?")}</span></div>
      <div class="log-tail mono">${esc(e.error != null ? e.error : (e.status || "not reported"))}</div></div>`).join("")}
  </section>`;
}

// J. Technical appendix (collapsed) ---------------------------------------

const ANALYSIS_APPENDIX_FIELDS = {
  convergence: ["run_dir", "brief", "family", "objective_version", "n_rows", "n_valid",
    "n_new_valid", "n_cached", "final_best", "evals_to_1pct", "evals_to_5pct",
    "last20_improvement", "last20_improvement_pct", "refusals"],
  term_balance: ["run_dir", "brief", "family", "objective_version", "n_valid", "n_top",
    "weights", "tolerances"],
  walls: ["run_dir", "family", "top_decile_n", "wall_rel", "wall_frac", "note"],
  sensitivity: ["run_dir", "family", "objective_version", "n_valid", "top_decile_n"],
  links: ["run_dir", "family", "top_decile_n"],
  fidelity: ["run_dir", "brief", "objective_version", "family", "n_screen", "n_verify",
    "n_pairs", "bias_median_pct", "spearman_all", "spearman_top5", "note"],
  seed_variance: ["seed_rule"],
  parameter_study: ["schema_version", "protocol"],
  source_fidelity: ["schema_version", "protocol"],
  qd_compare: ["schema", "hypervolume_difference_a_minus_b", "equal_cost", "frozen_reference",
    "interpretation"],
  geometry_descriptors: ["schema_version", "descriptor_keys", "geometry_only"],
  hypothesis_cards: ["status", "card_id", "resolved_context_sha256", "evidence"],
  surrogate_validation: ["schema_version", "code_version", "input_key", "validation_mode",
    "advisory_only", "changes_defaults", "complete"],
};

function _anRawValue(v) {
  if (v == null) return "–";
  if (typeof v === "object") return `<span class="mono">${esc(JSON.stringify(v))}</span>`;
  if (typeof v === "boolean") return v ? "true" : "false";
  return esc(String(v));
}

function _anFileLinks(d, sec) {
  if (!d || !d.id) return "";
  const names = [...new Set([..._anArr(sec.files), ..._anArr(sec.pngs)])].filter(Boolean);
  if (!names.length) return "";
  // Flat-key sections have id "default": their tool_files live in the set root, not a
  // per-section subdirectory (which is the nested report_day layout).
  const base = sec.id === "default"
    ? `/analysis/${encodeURIComponent(d.id)}/`
    : `/analysis/${encodeURIComponent(d.id)}/${encodeURIComponent(sec.id)}/`;
  return `<div class="run-files">${names.map(n =>
    `<a class="pill mono" href="${base}${encodeURIComponent(n)}" target="_blank" rel="noopener">${esc(n)}</a>`).join("")}</div>`;
}

/** Tool-specific raw tables the scalar field list cannot carry (Spearman ρ, R², seed CI, …). */
function _anAppendixExtra(sec) {
  const d = _anObj(sec.data);
  if (sec.tool === "sensitivity") {
    const sp = _anArr(d.spearman).filter(p => p && p.key != null);
    const sur = _anObj(d.surrogate);
    const spTbl = sp.length ? `<div class="tbl-wrap"><table><thead><tr><th>Knob</th><th class="r">ρ</th><th class="r">n</th></tr></thead>
      <tbody>${sp.map(p => `<tr><td class="mono">${esc(p.key)}</td><td class="r">${_anNum(p.rho != null ? p.rho : p.rho_abs, 3)}</td><td class="r">${_anNum(p.n, 0)}</td></tr>`).join("")}</tbody></table></div>` : "";
    const surTxt = sur.available === true
      ? `<p class="an-meta mono">surrogate ${esc(sur.model || "?")} · R² ${_anNum(sur.r2, 3)} · n_train ${_anNum(sur.n_train, 0)} · n_test ${_anNum(sur.n_test, 0)}</p>` : "";
    return spTbl + surTxt;
  }
  if (sec.tool === "links") {
    const pairs = _anArr(d.pairs).filter(p => p && p.a && p.b);
    return pairs.length ? `<div class="tbl-wrap"><table><thead><tr><th>Pair</th><th class="r">ρ</th><th class="r">scale</th><th class="r">offset</th><th class="r">R²</th></tr></thead>
      <tbody>${pairs.map(p => {
        const f = _anObj(p.fit);
        return `<tr><td class="mono">${esc(p.a)} · ${esc(p.b)}</td><td class="r">${_anNum(p.rho, 3)}</td><td class="r">${_anNum(f.scale, 4)}</td><td class="r">${_anNum(f.offset, 4)}</td><td class="r">${_anNum(f.r2, 3)}</td></tr>`;
      }).join("")}</tbody></table></div>` : "";
  }
  if (sec.tool === "seed_variance") {
    const groups = _anSeedGroups(d);
    const names = Object.keys(groups).sort();
    return names.length ? `<div class="tbl-wrap"><table><thead><tr><th>Group</th><th class="r">Seeds</th><th class="r">Median</th><th class="r">Spread</th><th class="r">95% CI</th></tr></thead>
      <tbody>${names.map(n => {
        const g = _anObj(groups[n]);
        const ci = _anArr(g.ci95_median_best).length === 2
          ? `${_anNum(g.ci95_median_best[0])}…${_anNum(g.ci95_median_best[1])}` : "–";
        return `<tr><td class="mono">${esc(n)}</td><td class="r">${_anNum(g.n_seeds, 0)}</td><td class="r">${_anNum(g.median_best)}</td><td class="r">${_anNum(g.spread_best)}</td><td class="r">${ci}</td></tr>`;
      }).join("")}</tbody></table></div>` : "";
  }
  if (sec.tool === "walls") {
    const prop = _anArr(d.proposal);
    return prop.length ? `<div class="tbl-wrap"><table><thead><tr><th>Knob</th><th>Action</th><th class="r">New lo</th><th class="r">New hi</th><th>Reason</th></tr></thead>
      <tbody>${prop.map(p => `<tr><td class="mono">${esc(p.key)}</td><td>${esc(p.action)}</td><td class="r">${_anNum(p.new_lo, 3)}</td><td class="r">${_anNum(p.new_hi, 3)}</td><td class="muted">${esc(p.reason || "")}</td></tr>`).join("")}</tbody></table></div>` : "";
  }
  return "";
}

function _anAppendixTable(d, sec) {
  const fields = ANALYSIS_APPENDIX_FIELDS[sec.tool] || [];
  const data = _anObj(sec.data);
  const rows = fields.filter(k => data[k] != null).map(k => {
    const value = (k === "run_dir" && typeof data[k] === "string") ? _anRunLink(data[k]) : _anRawValue(data[k]);
    return `<tr><td class="mono">${esc(k)}</td><td class="r">${value}</td></tr>`;
  }).join("");
  return `<h3>${esc(sec.tool)} · ${esc(sec.id)}</h3>
    ${rows ? `<div class="tbl-wrap"><table><thead><tr><th>Field</th><th class="r">Stored value</th></tr></thead><tbody>${rows}</tbody></table></div>`
      : `<p class="muted">no scalar fields recorded</p>`}
    ${_anAppendixExtra(sec)}
    ${_anFileLinks(d, sec)}`;
}

function analysisAppendixHtml(d, sections, errors) {
  const report = d && d.report_md != null
    ? `<details class="card guide"><summary><b>REPORT.md</b>${d.report_md_truncated ? " (truncated)" : ""}</summary>
       <pre style="white-space:pre-wrap">${esc(d.report_md)}</pre></details>` : "";
  if (!sections.length) {
    return report || `<div class="card"><p class="muted">No analysis outputs are recorded for this set.</p></div>`;
  }
  const tables = sections.map(s => _anAppendixTable(d, s)).join("");
  const errText = errors.length ? `<h3>Errors (verbatim)</h3>${errors.map(e =>
    `<div class="log-tail mono">${esc(e.error != null ? e.error : "not reported")}</div>`).join("")}` : "";
  const appendix = `<details class="card an-block" id="an-s-tech"><summary><b>For the technical reader</b> <span class="muted">— every stored field, raw tables and source files</span></summary>
    <p class="an-meta">Percentages, ratios and durations elsewhere on this page are simple arithmetic over these stored fields; nothing is re-estimated.</p>
    ${tables || `<p class="muted">no stored tool fields</p>`}${errText}</details>`;
  return appendix + report;
}

function analysisM1Html(sections) {
  const ps = sections.filter(s => s.tool === "parameter_study" && s.data);
  const sf = sections.filter(s => s.tool === "source_fidelity" && s.data);
  if (!ps.length && !sf.length) return "";
  const psHtml = ps.map(s => analysisParameterStudyHtml(s.data)).join("");
  const caveatHz = studyCaveatHz(ps.length ? ps[0].data : null);
  const sfHtml = sf.map(s => analysisSourceFidelityHtml(s.data, caveatHz)).join("");
  return psHtml + sfHtml;
}

function _anBoolText(v) {
  return v === true ? "true" : (v === false ? "false" : "–");
}

function _anIdChip(label, value) {
  return `<span class="pill mono">${esc(label)} ${esc(value == null || value === "" ? "not present" : value)}</span>`;
}

function _anListHtml(items, heading) {
  const xs = _anArr(items).filter(x => x != null && String(x) !== "");
  if (!xs.length) return "";
  return `<h3>${esc(heading)}</h3><ul class="guide-steps">${xs.map(x => `<li>${esc(x)}</li>`).join("")}</ul>`;
}

function analysisGeometrySectionHtml(gd) {
  if (!gd || typeof gd !== "object" || Array.isArray(gd)) return "";
  if (!Object.keys(gd).length) return "";
  const designs = _anArr(gd.designs).filter(x => x && typeof x === "object");
  const d0 = designs.length ? designs[0] : {};
  const prov = _anObj(d0.provenance);
  const fams = new Set(designs.map(x => String(x.family == null ? "–" : x.family)));
  const sha = prov.resolver_source_sha256 == null ? null : String(prov.resolver_source_sha256);
  const kpis = [
    _anKpi("designs", fmt(designs.length, 0)),
    _anKpi("families", fmt(fams.size, 0)),
    _anKpi("resolution", prov.resolution_mm != null ? `${_anNum(prov.resolution_mm, 3)} mm` : "–"),
    _anKpi("resolver", sha ? `<span class="mono">${esc(sha.slice(0, 12))}</span>` : "not present"),
  ].join("");
  const rows = designs.map(x => {
    const geo = _anObj(x.geometry);
    return `<tr>
      <td class="mono" title="${esc(x.design_hash || "")}">${esc(x.design_hash || "–")}</td>
      <td>${esc(x.family || "–")}</td>
      <td class="r">${_anNum(geo.length_mm, 3)}</td>
      <td class="r">${_anNum(geo.mouth_width_mm, 3)} × ${_anNum(geo.mouth_height_mm, 3)}</td>
      <td class="r">${_anNum(geo.mouth_aspect_w_h, 3)}</td>
      <td class="r">${_anNum(geo.mouth_to_throat_area_ratio, 3)}</td>
      <td class="r">${_anNum(geo.mouth_width_over_length, 3)}</td>
      <td class="r">${_anNum(geo.mouth_height_over_length, 3)}</td>
    </tr>`;
  }).join("");
  const table = designs.length ? `<div class="tbl-wrap"><table>
    <thead><tr><th>Design</th><th>Family</th><th class="r">Length mm</th><th class="r">Mouth W × H mm</th>
      <th class="r">Aspect W/H</th><th class="r">Mouth/throat area</th><th class="r">W/L</th><th class="r">H/L</th></tr></thead>
    <tbody>${rows}</tbody></table></div>` : `<p class="muted">no designs recorded</p>`;
  const nav = _anObj(gd.navigation);
  let navHtml = "";
  if (Array.isArray(nav.rows)) {
    const chartId = _anChartJob("geometry-navigation", nav);
    const ratio = _anArr(_anObj(nav.pca).explained_variance_ratio).map(Number);
    const km = _anObj(nav.kmeans);
    navHtml = `<h3>Navigation map</h3>
      <svg id="${chartId}" class="an-chart" style="width:100%" role="img" aria-label="geometry navigation map (navigation only): PC1 versus PC2"></svg>
      <div class="an-meta mono">PCA explained variance ${_anPct(ratio[0] * 100, 1)} / ${_anPct(ratio[1] * 100, 1)} · k-means ${_anInt(km.clusters)} clusters · seed ${_anInt(km.seed)}</div>
      ${nav.note != null ? `<p class="cap muted">${esc(nav.note)}</p>` : ""}`;
  }
  return `<div class="card" id="an-geometry-panel">
    <div class="eyebrow">Geometry descriptors — geometry only</div>
    <h2>Geometry descriptors</h2>
    <div class="kpis">${kpis}</div>
    ${table}
    <h3>Provenance</h3>
    <div class="an-meta mono">${esc(prov.api || "not present")} · ${esc(prov.resolver_module || "not present")} · ${esc(sha || "not present")}</div>
    <div class="an-meta mono">mesh_built ${_anBoolText(prov.mesh_built)} · gmsh_called ${_anBoolText(prov.gmsh_called)} · bem_called ${_anBoolText(prov.bem_called)}</div>
    ${navHtml}
    <p class="muted">Geometry only and scale-aware: a larger copy behaves differently at a fixed frequency. PCA/k-means are navigation aids, not acoustic similarity or quality.</p>
  </div>`;
}

function analysisHypothesisSectionHtml(card) {
  if (!card || typeof card !== "object" || Array.isArray(card)) return "";
  if (!Object.keys(card).length) return "";
  const ident = _anObj(card.identity);
  const parents = _anArr(card.parents).filter(p => p && typeof p === "object");
  const exps = _anArr(card.experiments).filter(e => e && typeof e === "object");
  const cardId = card.card_id == null ? null : String(card.card_id);
  const status = card.status == null ? "not present" : String(card.status);
  const chips = [
    `<span class="pill">${esc(status)}</span>`,
    `<span class="pill mono" title="${esc(cardId || "")}">${esc(cardId ? cardId.slice(0, 12) : "not present")}</span>`,
    _anIdChip("objective", ident.objective_version != null ? `v${ident.objective_version}` : null),
    _anIdChip("task", ident.task_id),
    _anIdChip("scoring context", ident.scoring_context_id),
    _anIdChip("physical spec", ident.physical_spec_id),
  ].join(" ");
  const parentHtml = parents.map(p => {
    const sha = p.source_sha256 == null ? null : String(p.source_sha256);
    return `<div class="an-sec"><div class="an-card-head"><b class="mono">${esc(p.id || "–")}</b>
      <span class="muted">${esc(p.family || "–")}</span></div>
      <div class="an-meta mono">design ${esc(p.design_hash || "–")} · source ${esc(p.source || "–")} · sha ${esc(sha ? sha.slice(0, 12) : "not present")}</div>
      <details class="an-details"><summary>params</summary><pre class="mono">${esc(JSON.stringify(p.params == null ? {} : p.params, null, 1))}</pre></details></div>`;
  }).join("");
  const expRows = exps.map(e => `<tr>
    <td class="mono">${esc(e.role || "–")}</td>
    <td class="mono">${esc(e.design_hash || "–")}</td>
    <td>${esc(typeof e.config === "string" ? e.config : (e.config == null ? "-" : JSON.stringify(e.config)))}</td>
    <td>${esc(e.removed_feature != null ? e.removed_feature : "-")}</td>
    <td>${esc(e.validation || "–")}</td>
    <td>${esc(e.physical_feasibility || "–")}</td>
  </tr>`).join("");
  const expTable = exps.length ? `<div class="tbl-wrap"><table><thead><tr>
    <th>Role</th><th>Design</th><th>Config</th><th>Removed feature</th><th>Validation</th><th>Physical feasibility</th>
    </tr></thead><tbody>${expRows}</tbody></table></div>` : `<p class="muted">no experiments recorded</p>`;
  const band = _anArr(card.expected_band_hz);
  const bandText = band.length >= 2 ? `${_anInt(band[0])} – ${_anInt(band[1])} Hz`
    : (band.length ? `${_anInt(band[0])} Hz` : "–");
  return `<div class="card" id="an-hypothesis-panel">
    <div class="eyebrow">Hypothesis card — proposed experiment</div>
    <h2>Hypothesis card</h2>
    <div class="pill-row">${chips}</div>
    <h3>Parents</h3>
    ${parentHtml || `<p class="muted">no parents recorded</p>`}
    <h3>Role matrix</h3>
    ${expTable}
    <div class="an-meta">expected band Hz: <span class="mono">${bandText}</span></div>
    <div class="an-meta">trade-off: ${esc(card.trade_off != null ? card.trade_off : "–")}</div>
    ${_anListHtml(card.features, "Features")}
    ${_anListHtml(card.unknowns, "Unknowns")}
    ${_anListHtml(card.constraints, "Constraints")}
    <p class="muted">Hypothesis only: acoustic effects and mesh feasibility are unmeasured until the normal evaluator runs.</p>
  </div>`;
}

function analysisQdSectionHtml(qd) {
  if (!qd || typeof qd !== "object" || Array.isArray(qd)) return "";
  if (!Object.keys(qd).length) return "";
  const ident = _anObj(qd.identity);
  const axes = _anArr(qd.axes);
  const arms = _anArr(qd.arms).filter(a => a && typeof a === "object");
  const manifests = _anObj(qd.input_manifests);
  const manifestHtml = Object.keys(manifests).sort().map(k => {
    const m = _anObj(manifests[k]);
    const sha = m.sha256 == null ? null : String(m.sha256);
    return `<span class="mono">${esc(k)}: ${esc(m.source || "not present")} @ ${esc(sha ? sha.slice(0, 12) : "not present")}</span>`;
  }).join(" · ");
  const identity = [
    _anIdChip("objective", ident.objective_version != null ? `v${ident.objective_version}` : null),
    _anIdChip("scoring context", ident.scoring_context_id),
    _anIdChip("task", ident.task_id),
    _anIdChip("spec", ident.spec_id),
    _anIdChip("family", ident.family),
  ].join(" ");
  const ax0 = _anObj(axes[0]), ax1 = _anObj(axes[1]);
  const axisLine = axes.length >= 2
    ? `x: ${esc(ax0.name == null ? "–" : ax0.name)} [${esc(ax0.unit == null ? "–" : ax0.unit)}] · minimize · y: ${esc(ax1.name == null ? "–" : ax1.name)} [${esc(ax1.unit == null ? "–" : ax1.unit)}] · minimize`
    : "axes not present";
  const ec = _anObj(qd.equal_cost);
  const total = ec.total != null ? fmt(ec.total, 0) : "–";
  const armRows = arms.map(a => {
    const dup = _anArr(a.duplicate_eligible_attempt_ids);
    return `<tr>
      <td class="mono">${esc(a.arm_id || "–")}</td>
      <td>${esc(a.algorithm || "–")}</td>
      <td class="r">${_anNum(a.n_eligible, 0)}</td>
      <td class="r">${_anNum(a.n_eligible_attempts, 0)}</td>
      <td class="r">${_anNum(dup.length, 0)}</td>
      <td class="r">${_anNum(a.n_excluded, 0)}</td>
      <td class="r">${_anNum(a.hypervolume, 4)}</td>
    </tr>`;
  }).join("");
  const armTable = arms.length ? `<div class="tbl-wrap"><table><thead><tr>
    <th>Arm</th><th>Algorithm</th><th class="r">Eligible</th><th class="r">Eligible attempts</th>
    <th class="r">Duplicates</th><th class="r">Excluded</th><th class="r">Hypervolume</th></tr></thead>
    <tbody>${armRows}</tbody></table></div>` : `<p class="muted">no arms recorded</p>`;
  const charts = arms.map(a => {
    const chartId = _anChartJob("qd-front", { axes: qd.axes, reference: qd.frozen_reference, arm: a });
    const excl = _anArr(a.excluded_ids);
    const dup = _anArr(a.duplicate_eligible_attempt_ids);
    const ids = (xs) => xs.length ? xs.map(String).map(esc).join(", ") : "-";
    return `<div class="an-sec">
      <div class="an-card-head"><b class="mono">${esc(a.arm_id || "–")}</b><span class="muted">${esc(a.algorithm || "–")}</span></div>
      <svg id="${chartId}" class="an-chart" style="width:100%" role="img" aria-label="eligible QD front for ${esc(a.arm_id || "arm")}"></svg>
      <div class="an-meta mono">excluded (${excl.length}): ${ids(excl)}</div>
      <div class="an-meta mono">duplicates (${dup.length}): ${ids(dup)}</div>
    </div>`;
  }).join("");
  return `<div class="card" id="an-qd-panel">
    <div class="eyebrow">Equal-cost QD / Pareto comparison</div>
    <h2>Equal-cost QD / Pareto comparison</h2>
    <div class="pill-row">${identity}</div>
    <div class="an-meta mono">${manifestHtml || "manifest sources not present"}</div>
    <div class="an-meta mono">${axisLine}</div>
    <div class="pill-row"><span class="pill mono">Equal total: ${esc(total)} attempt-equivalent evaluations (successful + failed + refused + training + other; not elapsed time).</span></div>
    ${armTable}
    ${charts}
    <div class="an-meta">A - B (descriptive, not a win claim): <span class="mono">${_anNum(qd.hypervolume_difference_a_minus_b, 4)}</span></div>
    ${qd.interpretation != null ? `<p class="cap muted">${esc(qd.interpretation)}</p>` : ""}
  </div>`;
}

function analysisSurrogateSectionHtml(sv, candidates) {
  if (!sv || typeof sv !== "object" || Array.isArray(sv)) return "";
  if (!Object.keys(sv).length) return "";
  const status = sv.status == null ? "not present" : String(sv.status);
  const key = sv.input_key == null ? null : String(sv.input_key);
  const chips = [
    `<span class="pill ${sv.status === "ok" ? "good" : (sv.status === "refused" ? "bad" : "")}">${esc(status)}</span>`,
    _anIdChip("mode", sv.validation_mode),
    `<span class="pill mono">advisory_only ${_anBoolText(sv.advisory_only)}</span>`,
    `<span class="pill mono">changes_defaults ${_anBoolText(sv.changes_defaults)}</span>`,
    _anIdChip("code", sv.code_version),
    `<span class="pill mono" title="${esc(key || "")}">input_key ${esc(key ? key.slice(0, 12) : "not present")}</span>`,
    `<span class="pill mono">resumed ${_anBoolText(sv.resumed)}</span>`,
    `<span class="pill mono">stale_partial_replaced ${_anBoolText(sv.stale_partial_replaced)}</span>`,
  ].join(" ");
  const cands = _anArr(candidates)
    .filter(c => c && typeof c === "object")
    .map(c => `${c.name == null ? "–" : String(c.name)} (${c.status == null ? "–" : String(c.status)})`)
    .join(", ");
  const candHtml = cands ? `<div class="an-meta mono">candidates: ${esc(cands)}</div>` : "";
  if (status !== "ok") {
    return `<div class="card" id="an-surrogate-panel">
      <div class="eyebrow">Advisory surrogate validation</div>
      <h2>Advisory surrogate validation</h2>
      <div class="pill-row">${chips}</div>
      ${candHtml}
      <div class="log-tail mono">${esc(sv.reason != null ? sv.reason : "not present")}</div>
      <div class="log-tail mono">${esc(sv.detail != null ? sv.detail : "not present")}</div>
    </div>`;
  }
  const ev = _anObj(sv.evaluation);
  const split = _anObj(sv.split);
  const checks = _anObj(split.checks);
  const checkRows = Object.keys(checks).map(k =>
    `<tr><td class="mono">${esc(k)}</td><td class="r">${_anRawValue(checks[k])}</td></tr>`).join("");
  const splitHtml = `<h3>Split</h3>
    <div class="an-meta mono">n_train ${_anNum(ev.n_train, 0)} · n_test ${_anNum(ev.n_test, 0)} · n_ood_fallback ${_anNum(ev.n_ood_fallback, 0)} · support_radius ${_anNum(ev.support_radius, 4)}</div>
    ${checkRows ? `<div class="tbl-wrap"><table><thead><tr><th>Check</th><th class="r">Value</th></tr></thead><tbody>${checkRows}</tbody></table></div>` : ""}`;
  const feas = _anObj(ev.feasibility);
  const bins = _anArr(feas.reliability_bins).filter(b => b && typeof b === "object");
  const binRows = bins.map(b => {
    const bin = _anArr(b.bin);
    return `<tr><td class="mono">${_anNum(bin[0], 3)}–${_anNum(bin[1], 3)}</td>
      <td class="r">${_anNum(b.n, 0)}</td><td class="r">${_anNum(b.mean_pred, 3)}</td><td class="r">${_anNum(b.observed, 3)}</td></tr>`;
  }).join("");
  const feasHtml = `<h3>Feasibility</h3>
    <div class="an-meta mono">Brier ${_anNum(feas.brier, 4)} · baseline ${_anNum(feas.brier_baseline, 4)} (lower is better)</div>
    ${binRows ? `<div class="tbl-wrap"><table><thead><tr><th>Bin lo–hi</th><th class="r">n</th><th class="r">mean_pred</th><th class="r">observed</th></tr></thead><tbody>${binRows}</tbody></table></div>` : ""}`;
  const reg = _anObj(ev.regression);
  let regHtml = "";
  if (reg.status === "insufficient_data") {
    regHtml = `<h3>Regression</h3><div class="an-meta mono">status insufficient_data · n_ood_fallback ${_anNum(reg.n_ood_fallback, 0)}</div>`;
  } else if (reg.status === "ok") {
    const targets = _anObj(reg.targets);
    const rows = Object.keys(targets).map(name => {
      const t = _anObj(targets[name]);
      const isJ = name === "j";
      return `<tr><td class="mono">${esc(name)}</td><td class="r">${_anNum(t.mae, 4)}</td>
        <td class="r">${_anNum(t.mae_baseline, 4)}</td><td class="r">${_anNum(t.spearman, 3)}</td>
        <td class="r">${_anNum(t.interval_95_coverage, 3)}</td>
        <td class="r">${isJ ? _anNum(t.topk_recall, 3) : "–"}</td>
        <td class="r">${isJ ? _anNum(t.regret, 4) : "–"}</td>
        <td>${isJ ? esc(t.direction || "minimize") : "–"}</td></tr>`;
    }).join("");
    regHtml = `<h3>Regression</h3>${rows ? `<div class="tbl-wrap"><table><thead><tr>
      <th>Target</th><th class="r">MAE</th><th class="r">Baseline MAE</th><th class="r">Spearman</th>
      <th class="r">95% coverage</th><th class="r">Top-k recall (j)</th><th class="r">Regret (j)</th><th>Direction</th>
      </tr></thead><tbody>${rows}</tbody></table></div>` : `<p class="muted">no targets recorded</p>`}`;
  } else if (reg.status != null) {
    regHtml = `<h3>Regression</h3><div class="an-meta mono">status ${esc(reg.status)}</div>`;
  }
  const prop = _anObj(sv.proposals);
  const list = _anArr(prop.proposals).filter(p => p && typeof p === "object");
  const propRows = list.map(p => `<tr>
    <td class="mono">${esc(p.candidate_id || "–")}</td>
    <td>${esc(p.role || "–")}</td>
    <td>${p.predicted_j == null ? `<span class="muted">no prediction (outside training support)</span>` : _anNum(p.predicted_j, 4)}</td>
    <td class="r">${_anNum(p.uncertainty, 4)}</td>
    <td>${_anBoolText(p.in_support)}</td>
    <td>${_anBoolText(p.measured)}</td>
    <td>${esc(p.status || "–")}</td>
  </tr>`).join("");
  const propHtml = Object.keys(prop).length ? `<h3>Proposals</h3>
    ${list.length ? `<div class="tbl-wrap"><table><thead><tr><th>Candidate</th><th>Role</th><th>Prediction</th>
      <th class="r">Uncertainty</th><th>In support</th><th>Measured</th><th>Status</th></tr></thead>
      <tbody>${propRows}</tbody></table></div>` : `<p class="muted">no proposals recorded</p>`}
    ${prop.note != null ? `<p class="cap muted">${esc(prop.note)}</p>` : ""}` : "";
  return `<div class="card" id="an-surrogate-panel">
    <div class="eyebrow">Advisory surrogate validation</div>
    <h2>Advisory surrogate validation</h2>
    <div class="pill-row">${chips}</div>
    ${candHtml}
    ${splitHtml}
    ${feasHtml}
    ${regHtml}
    ${propHtml}
    <p class="muted">Advisory only: stored-label mode validates supplied evidence. It cannot reconstruct raw arrays and does not make the production surrogate score v4.</p>
  </div>`;
}

function analysisExtrasHtml(d) {
  const extras = _anArr(d && d.extra_tools);
  return extras.length ? `<div class="card"><div class="eyebrow">Other tool outputs</div>
    <p class="muted">${extras.map(t => `<span class="pill mono">${esc(t)}</span>`).join(" ")} — no dedicated renderer; read them in <span class="mono">REPORT.md</span> and the raw JSON. Their contents are never guessed here.</p></div>` : "";
}

/** The whole report body for one set (no view chrome). Pure HTML; registers chart jobs. */
function analysisPageHtml(d) {
  _AN_CHART_JOBS = [];
  const sections = analysisSectionsOf(d);
  const errors = analysisErrorsOf(d);
  const toolData = (tool) => {
    const sec = sections.find(s => s.tool === tool && s.data != null);
    return sec ? sec.data : (d ? d[tool] : null);
  };
  const acts = analysisActions(sections, errors);
  const parts = {
    actions: analysisActionsHtml(acts),
    runs: analysisScoreboardHtml(sections),
    score: analysisTermBalanceHtml(sections),
    bounds: analysisWallsSectionHtml(sections),
    drivers: analysisSensitivitySectionHtml(sections),
    fidelity: analysisFidelitySectionHtml(sections),
    gaps: analysisErrorsHtml(errors),
  };
  const have = new Set(Object.entries(parts).filter(([, v]) => v).map(([k]) => k));
  if (sections.length) have.add("tech");
  return [
    analysisHeroHtml(d, sections, errors, acts),
    _anNavHtml(have),
    parts.actions,
    parts.runs,
    parts.score,
    parts.bounds,
    parts.drivers,
    analysisSeedVarianceSectionHtml(sections),
    parts.fidelity,
    analysisLinksSectionHtml(sections),
    analysisM1Html(sections),
    analysisGeometrySectionHtml(toolData("geometry_descriptors")),
    analysisHypothesisSectionHtml(toolData("hypothesis_cards")),
    analysisQdSectionHtml(toolData("qd_compare")),
    analysisSurrogateSectionHtml(toolData("surrogate_validation"),
      d ? d.surrogate_validation_candidates : null),
    parts.gaps,
    analysisExtrasHtml(d),
    analysisAppendixHtml(d, sections, errors),
  ].filter(Boolean).join("");
}

/** Index page (#/analysis, no set id). Empty state and its command stay verbatim. */
function analysisIndexHtml(data) {
  const rows = _anArr(data).filter(s => s && typeof s === "object").map(s => {
    const nErr = Number(s.n_errors);
    const errCell = (s.n_errors == null) ? `<span class="muted">–</span>`
      : (nErr > 0 ? pill(fmt(nErr, 0), "bad") : `<span class="muted">0</span>`);
    return `<tr class="clickable" onclick="location.hash='#/analysis/${encodeURIComponent(s.id)}'">
      <td class="mono">${esc(s.id === "." ? "(analysis folder itself)" : s.id)}</td>
      <td>${_anArr(s.tools).map(t => `<span class="pill">${esc(t)}</span>`).join(" ") || `<span class="muted">no tool headers parsed</span>`}</td>
      <td class="r">${s.n_sections != null ? fmt(s.n_sections, 0) : `<span class="muted">–</span>`}</td>
      <td class="r">${errCell}</td>
      <td class="r">${esc(s.generated_utc || "–")}</td>
    </tr>`;
  }).join("");
  const empty = `<div class="card"><p class="muted">No analysis outputs under the configured folder yet
    (server default <span class="mono">runs/analysis/</span>; override with
    <span class="mono">hornlab-search gui --analysis-dir</span>). The Group A tools
    (<span class="mono">tools/analysis/</span>) write <span class="mono">REPORT.md</span> + JSON + PNG
    there; this page only renders what they wrote — it never runs an analysis.</p>
    <p class="muted" style="margin:8px 0 4px">To make a report set, run this in a terminal at the repository root (the day spec lists which runs and tools):</p>
    <div class="log-tail mono" style="max-height:none;user-select:all">.venv\\Scripts\\python.exe tools\\analysis\\report_day.py --spec tools\\analysis\\specs\\day_2026-11-12.yaml --out runs\\analysis\\day_2026-11-12</div></div>`;
  return `<div class="stack" style="gap:22px">
    <div><div class="eyebrow">Reports</div><h2>Analysis</h2><a href="#/bayes/studies">Studies</a> · <a href="#/bayes/board">Method board</a></div>
    ${rows ? `<div class="card"><div class="eyebrow" style="margin-bottom:8px">Report sets</div>
      <div class="tbl-wrap"><table><thead><tr><th>Set</th><th>Tools</th><th class="r">Sections</th><th class="r">Errors</th><th class="r">Generated</th></tr></thead>
      <tbody>${rows}</tbody></table></div></div>` : empty}
  </div>`;
}

// ── M1 (bo-study-v1.1): parameter study + source & fidelity ──────
// Read-only renderers over the two frozen study artifacts (PARENT_M0_FREEZE.md §8).
// They never load arrays/NPZ, never call a solver and never rank J across objective
// versions. A missing/old-schema payload degrades to an explicit note (never invented).

const STUDY_UNIT_SUFFIX = [
  ["_khz", "kHz"], ["_hz", "Hz"], ["_mm", "mm"], ["_deg", "°"], ["_db", "dB"],
  ["_pct", "%"], ["_ms", "ms"], ["_s", "s"], ["_m", "m"],
];

function _studyFmt(v, unit) {
  let body;
  const n = (typeof v === "number") ? v
    : ((typeof v === "string" && v.trim() !== "" && isFinite(Number(v))) ? Number(v) : null);
  if (n != null) body = isFinite(n) ? fmt(n, Number.isInteger(n) ? 0 : 2) : "–";
  else body = v == null ? "–" : String(v);
  return unit ? `${esc(body)} ${esc(unit)}` : esc(body);
}

function _studyBareValue(v) {
  if (v == null) return "–";
  if (typeof v === "object" && !Array.isArray(v) && v.value != null) return _studyFmt(v.value, null);
  if (typeof v === "number" || (typeof v === "string" && v.trim() !== "" && isFinite(Number(v)))) {
    return _studyFmt(v, null);
  }
  if (Array.isArray(v)) {
    if (v.length > 8) return `<span class="mono">${esc(v.slice(0, 8).join(", "))} … (${v.length} values)</span>`;
    return esc(v.join(", "));
  }
  if (typeof v === "object") return `<span class="mono">${esc(JSON.stringify(v).slice(0, 160))}</span>`;
  return esc(v);
}

/** Unit from an explicit {value, unit} object, else from the key suffix; null when unknown. */
function studyUnitForKey(key, value) {
  if (value && typeof value === "object" && value.unit != null && String(value.unit) !== "") {
    return String(value.unit);
  }
  const k = String(key || "").toLowerCase();
  for (const [suffix, unit] of STUDY_UNIT_SUFFIX) if (k.endsWith(suffix)) return unit;
  return null;
}

function studyActivityBadge(category) {
  const c = String(category || "unknown").toLowerCase();
  const cls = c === "searched" ? "good"
    : (c === "inactive" ? "bad"
    : ((c === "conditional" || c === "unresolved") ? "warn" : ""));
  return `<span class="pill ${cls}">${esc(c)}</span>`;
}

/** Schema gate: absent payload renders nothing; an old/unknown payload renders a note only. */
function studySchemaGate(payload, tool) {
  if (payload == null || typeof payload !== "object" || Array.isArray(payload)) {
    return { ok: false, html: "" };
  }
  if (!Object.keys(payload).length) return { ok: false, html: "" };
  const label = tool === "parameter_study" ? "Parameter study" : "Source &amp; fidelity";
  if (payload.tool != null && String(payload.tool) !== tool) {
    return { ok: false, html: `<div class="card"><div class="eyebrow">${label}</div>
      <p class="muted">The payload names tool <span class="mono">${esc(payload.tool)}</span>; this page renders
      <span class="mono">${esc(tool)}</span> only. Contents are not interpreted.</p></div>` };
  }
  if (payload.schema_version == null) {
    return { ok: false, html: `<div class="card"><div class="eyebrow">${label}</div>
      <p class="muted">No <span class="mono">schema_version</span> recorded (this page renders schema v1 only).
      Contents are not interpreted.</p></div>` };
  }
  if (Number(payload.schema_version) !== 1) {
    return { ok: false, html: `<div class="card"><div class="eyebrow">${label}</div>
      <p class="muted"><span class="mono">schema_version ${esc(payload.schema_version)}</span> is not rendered
      (this page renders v1 only). Contents are not interpreted.</p></div>` };
  }
  return { ok: true, html: "" };
}

function _studyObjectRowsHtml(obj, keyLabel) {
  if (!obj || typeof obj !== "object" || Array.isArray(obj)) return "";
  const keys = Object.keys(obj).filter(k => obj[k] != null).sort();
  if (!keys.length) return "";
  const rows = keys.map(k => {
    const v = obj[k];
    const unit = studyUnitForKey(k, v);
    const shown = unit || (typeof v === "number" ? "unitless" : "—");
    return `<tr><td class="mono">${esc(k)}</td><td class="r mono">${_studyBareValue(v)}</td><td>${esc(shown)}</td></tr>`;
  }).join("");
  return `<div class="tbl-wrap"><table><thead><tr><th>${esc(keyLabel || "Descriptor")}</th><th class="r">Value</th><th>Unit</th></tr></thead><tbody>${rows}</tbody></table></div>`;
}

function _studyTaskIdentityHtml(ti) {
  if (!ti || typeof ti !== "object" || Array.isArray(ti)) return "";
  const rt = (ti.resolved_target && typeof ti.resolved_target === "object") ? ti.resolved_target : {};
  const rows = [];
  const add = (label, value, unit) => {
    if (value == null || value === "") return;
    let text;
    if (Array.isArray(value)) text = `<span class="mono">${value.map(v => esc(v)).join(" – ")}</span>`;
    else if (typeof value === "object") text = `<span class="mono">${esc(JSON.stringify(value))}</span>`;
    else text = `<span class="mono">${esc(String(value))}</span>`;
    rows.push(`<tr><td>${esc(label)}</td><td class="r">${text}</td><td>${esc(unit || "—")}</td></tr>`);
  };
  add("Config", ti.config);
  add("Brief", ti.brief_name);
  add("Brief hash", ti.brief_hash);
  add("Objective version", ti.objective_version != null ? "v" + ti.objective_version : null);
  const band = rt.band_hz != null ? rt.band_hz
    : (rt.band_lo_hz != null && rt.band_hi_hz != null ? [rt.band_lo_hz, rt.band_hi_hz] : ti.band_hz);
  const cov = rt.coverage_deg != null ? rt.coverage_deg
    : (rt.coverage_h_deg != null && rt.coverage_v_deg != null
       ? [rt.coverage_h_deg, rt.coverage_v_deg] : null);
  add("Band", band, "Hz");
  add("Coverage (H × V)", cov, "°");
  add("f0", rt.f0_hz != null ? rt.f0_hz : ti.f0_hz, "Hz");
  add("Coverage narrow ratio", rt.cov_narrow_ratio != null ? rt.cov_narrow_ratio : ti.cov_narrow_ratio, "unitless");
  add("Coverage below f0", rt.cov_below_f0 != null ? rt.cov_below_f0 : ti.cov_below_f0);
  add("DI reference", rt.diag_reference != null ? rt.diag_reference : ti.diag_reference);
  const w = (ti.weights && typeof ti.weights === "object") ? ti.weights : {};
  const t = (ti.tolerances && typeof ti.tolerances === "object") ? ti.tolerances : {};
  const termKeys = [...new Set([...Object.keys(w), ...Object.keys(t)])].sort();
  if (!rows.length && !termKeys.length) return "";
  const wrows = termKeys.map(k => `<tr><td class="mono">${esc(k)}</td>
    <td class="r">${w[k] != null ? _studyFmt(w[k], null) : "–"}</td>
    <td class="r">${t[k] != null ? _studyFmt(t[k], null) : "–"}</td></tr>`).join("");
  return `<h3>Task identity</h3>
    <div class="tbl-wrap"><table><thead><tr><th>Field</th><th class="r">Value</th><th>Unit</th></tr></thead>
    <tbody>${rows.join("")}</tbody></table></div>
    ${wrows ? `<h4 style="margin:10px 0 4px">Weights and tolerances</h4>
      <div class="cap">Weights are unitless; tolerances are in each objective term's metric units.</div>
      <div class="tbl-wrap"><table><thead><tr><th>Term</th><th class="r">Weight (unitless)</th><th class="r">Tolerance (metric units)</th></tr></thead>
      <tbody>${wrows}</tbody></table></div>` : ""}`;
}

function _studyCohortHtml(co) {
  if (!co || typeof co !== "object" || Array.isArray(co)) return "";
  const bits = [];
  if (co.rows != null) bits.push(`<span class="pill">${esc(String(co.rows))} rows (count)</span>`);
  if (co.unique_geometries != null) {
    bits.push(`<span class="pill">${esc(String(co.unique_geometries))} unique geometries (count)</span>`);
  }
  if (co.unique_design_hash != null) {
    bits.push(`<span class="pill">${esc(String(co.unique_design_hash))} unique design hashes (count)</span>`);
  }
  if (co.unique_physical_solves != null) {
    bits.push(`<span class="pill">${esc(String(co.unique_physical_solves))} unique physical solves (count)</span>`);
  }
  if (co.scored_exact_complete != null) {
    bits.push(`<span class="pill">${esc(String(co.scored_exact_complete))} exact-complete scores (count)</span>`);
  }
  if (co.run_ids_missing === true) bits.push(`<span class="pill warn">run ids missing</span>`);
  else if (co.run_ids_missing === false) bits.push(`<span class="pill good">run ids recorded</span>`);
  if (co.generated_utc) bits.push(`<span class="muted">generated ${esc(co.generated_utc)}</span>`);
  const chiplists = [];
  for (const key of ["di_source_counts", "pairing_status_counts", "run_provenance_counts",
                     "screen_vs_verify", "native_catalog_fidelities", "objective_versions"]) {
    const v = co[key];
    if (!v || typeof v !== "object" || Array.isArray(v)) continue;
    const chips = Object.entries(v).filter(([, x]) => x != null)
      .map(([k, x]) => `<span class="pill mono">${esc(k)} ${esc(String(x))}</span>`).join(" ");
    if (chips) chiplists.push(`<p class="cap">${esc(key.replace(/_/g, " "))}: ${chips}</p>`);
  }
  if (co.experiment_identity && typeof co.experiment_identity === "object"
      && co.experiment_identity.status != null) {
    const st = String(co.experiment_identity.status);
    const cls = st === "insufficient_evidence" ? "warn" : "";
    chiplists.push(`<p class="cap">Independent-experiment identity: ${pill(st, cls)}
      ${co.experiment_identity.note ? `<span class="muted">${esc(co.experiment_identity.note)}</span>` : ""}</p>`);
  }
  const ex = co.exclusions;
  let exHtml = "";
  if (Array.isArray(ex)) {
    const items = ex.filter(x => x != null);
    if (items.length) exHtml = `<p class="cap">Exclusions: ${items.map(x => esc(typeof x === "string" ? x : JSON.stringify(x))).join(" · ")}</p>`;
  } else if (ex && typeof ex === "object" && Object.keys(ex).length) {
    exHtml = `<h4 style="margin:8px 0 4px">Exclusions (as recorded)</h4>${_studyRawPairsHtml(ex)}`;
  }
  if (!bits.length && !chiplists.length && !exHtml) return "";
  return `<h3>Cohort</h3>
    ${bits.length ? `<p style="margin:4px 0">${bits.join(" ")}</p>` : ""}
    ${chiplists.join("")}${exHtml}`;
}

function _studyControlsHtml(controls) {
  const arr = Array.isArray(controls) ? controls.filter(c => c && typeof c === "object") : [];
  if (!arr.length) return "";
  const rows = arr.map(c => {
    const res = (c.resolved && typeof c.resolved === "object") ? c.resolved : {};
    const bound = (res.bound && typeof res.bound === "object") ? res.bound : {};
    const unit = (c.unit != null && String(c.unit) !== "")
      ? String(c.unit) : (studyUnitForKey(c.key || c.base_knob, res.value) || "unitless");
    const ev = (c.evidence && typeof c.evidence === "object") ? c.evidence : {};
    const rng = (bound.lo != null || bound.hi != null)
      ? `${_studyFmt(bound.lo, null)} – ${_studyFmt(bound.hi, null)}` : "–";
    return `<tr>
      <td class="mono">${esc(c.key || c.base_knob || "?")}</td>
      <td>${studyActivityBadge(c.category != null ? c.category : c.state)}</td>
      <td class="r mono">${_studyFmt(res.value, null)}</td>
      <td>${esc(unit)}</td>
      <td class="r mono">${rng}</td>
      <td>${esc(c.unit_transform || c.transform || "—")}</td>
      <td>${esc(ev.status || c.evidence_status || "—")}</td>
    </tr>`;
  }).join("");
  return `<h3>Controls — activity</h3>
    <div class="cap">B2 activity ledger: searched / fixed / derived / conditional / inactive / unresolved. Units are the control's own.</div>
    <div class="tbl-wrap"><table><thead><tr><th>Control</th><th>Activity</th><th class="r">Resolved value</th><th>Unit</th><th class="r">Bound</th><th>Transform</th><th>Evidence</th></tr></thead>
    <tbody>${rows}</tbody></table></div>`;
}

/** The S4 ``response_band_summary`` shape: observed band edges + median stats per metric. */
function _studyBandSummaryHtml(summary) {
  const bands = Array.isArray(summary.bands) ? summary.bands : [];
  if (!bands.length) {
    return summary.reason ? `<p class="muted">${esc(String(summary.reason))}</p>` : "";
  }
  const rows = bands.map(b => {
    const lo = Array.isArray(b.band_hz) ? b.band_hz[0] : null;
    const hi = Array.isArray(b.band_hz) ? b.band_hz[1] : null;
    const label = b.source_label != null ? String(b.source_label) : "";
    const cls = label.includes("above_source_caveat") ? "warn" : (label ? "good" : "");
    const stats = (b.stats && typeof b.stats === "object") ? b.stats : {};
    const chips = Object.keys(stats).sort().map(k => {
      const st = stats[k] || {};
      if (st.median == null) return "";
      const unit = studyUnitForKey(k, st.median) || "unitless";
      return `<span class="pill mono" title="median (min-max), n finite">${esc(k)} ${_studyFmt(st.median, unit)}</span>`;
    }).filter(Boolean).join(" ");
    return `<tr><td class="mono">${_studyFmt(lo, "Hz")} – ${_studyFmt(hi, "Hz")}</td>
      <td>${label ? pill(label.replace(/_/g, " "), cls) : "—"}</td>
      <td class="r">${esc(String(b.n_stored_bins != null ? b.n_stored_bins : "–"))} bins</td>
      <td>${chips || `<span class="muted">no stored stats</span>`}</td></tr>`;
  }).join("");
  const meta = [];
  if (summary.stored_f11_hz != null) meta.push(`stored f11 ${_studyFmt(summary.stored_f11_hz, "Hz")}`);
  if (summary.note) meta.push(esc(String(summary.note)));
  return `<div class="cap">Observed stored-array summary; median in each metric's units (not a prediction).</div>
    <div class="tbl-wrap"><table><thead><tr><th>Band</th><th>Source label</th><th class="r">Stored bins</th><th>Median by metric</th></tr></thead>
    <tbody>${rows}</tbody></table></div>
    ${meta.length ? `<p class="cap">${meta.join(" · ")}</p>` : ""}`;
}

function _studyBandsHtml(bands) {
  if (bands == null) return "";
  if (typeof bands === "object" && !Array.isArray(bands) && Array.isArray(bands.bands)) {
    return _studyBandSummaryHtml(bands);
  }
  let entries = [];
  if (Array.isArray(bands)) {
    entries = bands.map((b, i) => [String((b && (b.metric || b.label || b.plane)) || ("band " + (i + 1))), b]);
  } else if (typeof bands === "object") {
    entries = Object.entries(bands);
  }
  if (!entries.length) return "";
  const rows = entries.map(([label, b]) => {
    let value = "–", unit = "—", note = "";
    if (Array.isArray(b) && b.length >= 2) {
      value = `${_studyBareValue(b[0])} – ${_studyBareValue(b[1])}`;
      unit = "Hz";
    } else if (b && typeof b === "object") {
      const band = Array.isArray(b.band_hz) ? b.band_hz : null;
      const lo = b.lo_hz != null ? b.lo_hz : (b.low_hz != null ? b.low_hz : (b.lo != null ? b.lo : (band ? band[0] : null)));
      const hi = b.hi_hz != null ? b.hi_hz : (b.high_hz != null ? b.high_hz : (b.hi != null ? b.hi : (band ? band[1] : null)));
      if (lo != null || hi != null) {
        value = `${_studyBareValue(lo)} – ${_studyBareValue(hi)}`;
        unit = "Hz";
      } else if (b.hz != null) {
        value = _studyBareValue(b.hz);
        unit = "Hz";
      } else {
        value = `<span class="mono">${esc(JSON.stringify(b).slice(0, 160))}</span>`;
      }
      note = [b.status, b.note].filter(x => x != null && x !== "").map(x => esc(String(x))).join(" · ");
    } else if (typeof b === "number" || (typeof b === "string" && b.trim() !== "" && isFinite(Number(b)))) {
      value = _studyBareValue(b);
      unit = "Hz";
    } else if (b != null) {
      value = esc(String(b));
    }
    return `<tr><td class="mono">${esc(label)}</td><td class="r mono">${value}</td><td>${esc(unit)}</td><td class="cap">${note}</td></tr>`;
  }).join("");
  return `<div class="cap">Observed response bands from stored solves (not predictions).</div>
    <div class="tbl-wrap"><table><thead><tr><th>Band</th><th class="r">Covered</th><th>Unit</th><th>Note</th></tr></thead>
    <tbody>${rows}</tbody></table></div>`;
}

function _studyScoreHtml(st, objectiveVersion) {
  if (!st || typeof st !== "object" || Array.isArray(st)) return "";
  const ver = objectiveVersion != null ? "J v" + objectiveVersion : "J (objective version not recorded)";
  const semantics = st.term_semantics != null ? `<div class="cap">${esc(String(st.term_semantics))}</div>` : "";
  const check = st.total_matches_replay_j === true ? `<span class="pill good">total matches replay J</span>`
    : (st.total_matches_replay_j === false ? `<span class="pill bad">total does not match replay J</span>`
    : `<span class="pill">replay-J check not recorded</span>`);
  const parts = ["raw", "normalized", "weighted"];
  const isObj = k => st[k] && typeof st[k] === "object" && !Array.isArray(st[k]);
  if (!parts.some(isObj)) {
    const chips = parts.filter(k => st[k] != null)
      .map(k => `<span class="pill">${esc(k)} ${_studyFmt(st[k], "J")}</span>`).join(" ");
    if (!chips && st.total == null) return "";
    return `<div class="cap">${esc(ver)} — observed (lower is better; never rank J across versions).</div>
      ${semantics}
      <p style="margin:4px 0">${chips}${st.total != null ? ` <span class="pill good">total ${_studyFmt(st.total, "J")}</span>` : ""} ${check}</p>`;
  }
  const terms = [...new Set(parts.flatMap(k => isObj(k) ? Object.keys(st[k]) : []))].sort();
  if (!terms.length && st.total == null) return "";
  const cell = (k, t) => isObj(k)
    ? (st[k][t] != null ? _studyFmt(st[k][t], null) : "–")
    : "–";
  const rows = terms.map(t => `<tr><td class="mono">${esc(t)}</td>${parts.map(k => `<td class="r">${cell(k, t)}</td>`).join("")}</tr>`).join("");
  const total = st.total != null
    ? `<tr><td><b>total</b></td><td class="r">–</td><td class="r">–</td><td class="r"><b>${_studyFmt(st.total, null)}</b></td></tr>` : "";
  return `<div class="cap">${esc(ver)} — exact observed J terms, raw / normalized / weighted (unit: J). Lower is better; no cross-version ranking.</div>
    ${semantics}
    <div class="tbl-wrap"><table><thead><tr><th>Term</th><th class="r">raw (J)</th><th class="r">normalized (J)</th><th class="r">weighted (J)</th></tr></thead>
    <tbody>${rows}${total}</tbody></table></div>
    <p style="margin:6px 0 0">${check}</p>`;
}

function _studyIdentitiesHtml(idn) {
  if (!idn || typeof idn !== "object" || Array.isArray(idn)) return "";
  const defs = [["physical_id", "physical"], ["metric_id", "metric"], ["score_id", "score"]];
  const chips = defs.filter(([k]) => idn[k] != null && String(idn[k]) !== "").map(([k, label]) => {
    const full = String(idn[k]);
    return `<span class="pill mono" title="${esc(full)}">${esc(label)} ${esc(full.slice(0, 12))}${full.length > 12 ? "…" : ""}</span>`;
  });
  if (!chips.length) return "";
  return `<h3>Identities (immutable)</h3><p style="margin:4px 0">${chips.join(" ")}</p>
    <div class="cap">Physical / metric / score identities, truncated here; the artifact stores the full hashes.</div>`;
}

function _studyRawPairsHtml(obj) {
  if (!obj || typeof obj !== "object" || Array.isArray(obj)) return "";
  const entries = Object.entries(obj).filter(([, v]) => v != null);
  if (!entries.length) return "";
  const rows = entries.map(([k, v]) => {
    let text;
    if (v && typeof v === "object") text = `<span class="mono">${esc(JSON.stringify(v).slice(0, 200))}</span>`;
    else text = esc(String(v));
    return `<tr><td class="mono">${esc(k)}</td><td class="r mono">${text}</td></tr>`;
  }).join("");
  return `<div class="tbl-wrap"><table><thead><tr><th>Field (as recorded)</th><th class="r">Value (artifact units)</th></tr></thead><tbody>${rows}</tbody></table></div>`;
}

function _studyEvidenceHtml(ev) {
  if (!ev || typeof ev !== "object" || Array.isArray(ev)) return "";
  const pieces = [];
  if (ev.support != null) pieces.push(`<p style="margin:4px 0">${esc(String(ev.support))}</p>`);
  if (ev.parity && typeof ev.parity === "object") {
    pieces.push(`<h4 style="margin:8px 0 4px">Parity — observed replay comparison</h4>${_studyRawPairsHtml(ev.parity)}`);
  }
  if (ev.heldout && typeof ev.heldout === "object") {
    pieces.push(`<h4 style="margin:8px 0 4px">Held-out — predictive error</h4>${_studyRawPairsHtml(ev.heldout)}`);
  }
  if (!pieces.length) return "";
  return `<h3>Evidence</h3>${pieces.join("")}`;
}

function _studyLimitationsHtml(lim) {
  const arr = Array.isArray(lim) ? lim.filter(x => x != null) : [];
  if (!arr.length) return "";
  return `<h3>Limitations</h3><ul class="guide-steps" style="margin:4px 0">${arr.map(x =>
    `<li>${esc(typeof x === "string" ? x : JSON.stringify(x))}</li>`).join("")}</ul>`;
}

/** Run provenance is only a link when the artifact actually recorded a run id. */
function _studyProvenanceHtml(prov) {
  const p = (prov && typeof prov === "object") ? prov : {};
  const bits = [];
  if (p.shard != null) bits.push(`shard <span class="mono">${esc(p.shard)}</span>`);
  if (p.row != null) bits.push(`row <span class="mono">${esc(p.row)}</span>`);
  const runId = (p.run_id != null && String(p.run_id).trim() !== "") ? String(p.run_id) : null;
  const link = runId
    ? `<a href="#/run/${esc(runId)}" style="font-size:0.8rem">open run →</a>`
    : `<span class="muted">no run id recorded</span>`;
  return `${bits.length ? bits.join(" · ") : `<span class="muted">not recorded</span>`} · ${link}`;
}

function studyCaveatNoteHtml(hz) {
  if (hz == null || !isFinite(Number(hz))) return "";
  return `<p class="cap" role="note" style="margin:6px 0 0"><span class="warn-text">Source caveat:</span>
    2-inch uniform piston, f11 ${Math.round(Number(hz))} Hz — above it results compare geometry under that excitation.
    Loading weight is 0: no loading/efficiency/distortion claims.</p>`;
}

function _studyCaveatBannerHtml(hz, text) {
  const hasHz = hz != null && isFinite(Number(hz));
  const hasText = text != null && String(text).trim() !== "";
  if (!hasHz && !hasText) return "";
  let body;
  if (hasText) {
    body = esc(String(text));
    if (hasHz) body += ` <span class="muted">(source_caveat_hz = ${Math.round(Number(hz))} Hz)</span>`;
  } else {
    body = `2-inch uniform piston, f11 ${Math.round(Number(hz))} Hz — above it results compare geometry under that excitation. Loading weight is 0: no loading/efficiency/distortion claims.`;
  }
  return `<div class="alert info" role="note" style="margin:8px 0"><b>Source caveat:</b> ${body}</div>`;
}

function studyCaveatHz(ps) {
  if (!ps || typeof ps !== "object") return null;
  if (ps.source_caveat_hz != null && isFinite(Number(ps.source_caveat_hz))) return Number(ps.source_caveat_hz);
  const designs = Array.isArray(ps.designs) ? ps.designs : [];
  for (const d of designs) {
    if (d && d.source_caveat_hz != null && isFinite(Number(d.source_caveat_hz))) return Number(d.source_caveat_hz);
  }
  return null;
}

/** S4 geometry block: a sampling status + nested ``descriptors`` (units from the sample). */
function _studyGeometryHtml(geom) {
  if (!geom || typeof geom !== "object" || Array.isArray(geom)) return "";
  const status = geom.status != null ? String(geom.status) : null;
  if (status && status !== "ok") {
    const why = geom.reason != null ? geom.reason : geom.error;
    return `<p class="muted">Geometry descriptors ${esc(status)}${why ? " — " + esc(String(why)) : ""}</p>`;
  }
  const desc = (geom.descriptors && typeof geom.descriptors === "object") ? geom.descriptors : geom;
  const rows = _studyObjectRowsHtml(desc, "Descriptor");
  if (!rows) return "";
  const meta = [];
  if (geom.units) meta.push(`sample units ${esc(String(geom.units))}`);
  if (geom.convergence && typeof geom.convergence === "object" && geom.convergence.converged != null) {
    meta.push(geom.convergence.converged
      ? `<span class="pill good">sampling converged</span>`
      : `<span class="pill warn">sampling not converged</span>`);
  }
  if (geom.sampling_note) meta.push(esc(String(geom.sampling_note)));
  return `${rows}${meta.length ? `<p class="cap">${meta.join(" · ")}</p>` : ""}`;
}

function _studySelectionReasonHtml(v) {
  if (v == null) return "";
  if (typeof v !== "object" || Array.isArray(v)) {
    return `<p class="cap" style="margin:4px 0">Selection reason: ${esc(String(v))}</p>`;
  }
  const bits = Object.entries(v).filter(([, x]) => x != null && x !== "").map(([k, x]) => {
    if (x && typeof x === "object") {
      return `<span class="pill mono">${esc(k)} ${esc(JSON.stringify(x).slice(0, 80))}</span>`;
    }
    const unit = k === "frozen_j" ? "J" : null;
    const shown = (typeof x === "number" || (typeof x === "string" && isFinite(Number(x))))
      ? _studyFmt(x, unit) : esc(String(x));
    return `<span class="pill mono">${esc(k)} ${shown}</span>`;
  });
  return bits.length ? `<p class="cap" style="margin:4px 0">Selection reason: ${bits.join(" ")}</p>` : "";
}

function _studyDesignBlockHtml(d, i, n, ti) {
  if (!d || typeof d !== "object") return "";
  const hash = d.design_hash != null ? String(d.design_hash) : null;
  const params = _studyObjectRowsHtml(d.params, "Knob");
  const gd = d.geometry_descriptors;
  const geom = (gd && typeof gd === "object" && !Array.isArray(gd) && (gd.descriptors || gd.status))
    ? _studyGeometryHtml(gd)
    : _studyObjectRowsHtml(gd, "Descriptor");
  const bands = _studyBandsHtml(d.response_bands_hz);
  const objV = d.objective_version != null ? d.objective_version
    : (ti && ti.objective_version != null ? ti.objective_version : null);
  const score = _studyScoreHtml(d.score_terms, objV);
  const identities = _studyIdentitiesHtml(d.identities);
  const caveat = (d.source_caveat_hz != null && isFinite(Number(d.source_caveat_hz)))
    ? ` <span class="pill warn">source caveat ≥ ${Math.round(Number(d.source_caveat_hz))} Hz</span>` : "";
  return `<div style="border:1px solid var(--rule);border-radius:6px;padding:10px;margin-top:10px">
    <div class="eyebrow">Design ${i + 1}/${n}${hash ? ` · <span class="mono">${esc(hash.slice(0, 12))}</span>` : ""} · <span class="pill">observed</span></div>
    ${_studySelectionReasonHtml(d.selection_reason)}
    ${params ? `<h3>Knobs</h3>${params}` : ""}
    ${geom ? `<h3>Geometry descriptors</h3>${geom}` : ""}
    ${bands ? `<h3>Response bands (observed)</h3>${bands}` : ""}
    ${score ? `<h3>J decomposition</h3>${score}` : ""}
    ${identities}
    <p class="cap" style="margin:6px 0 0">Provenance: ${_studyProvenanceHtml(d.provenance)}${caveat}</p>
  </div>`;
}

/** "Parameter study" tool card: task identity, controls, 3-5 observed designs, evidence. */
function analysisParameterStudyHtml(ps) {
  const gate = studySchemaGate(ps, "parameter_study");
  if (!gate.ok) return gate.html;
  const ti = (ps.task_identity && typeof ps.task_identity === "object") ? ps.task_identity : {};
  const co = (ps.cohort && typeof ps.cohort === "object") ? ps.cohort : {};
  const tiHtml = _studyTaskIdentityHtml(ti);
  const coHtml = _studyCohortHtml(co);
  const ctlHtml = _studyControlsHtml(ps.controls);
  const evHtml = _studyEvidenceHtml(ps.evidence);
  const limHtml = _studyLimitationsHtml(ps.limitations);
  const designs = Array.isArray(ps.designs) ? ps.designs.filter(d => d && typeof d === "object") : [];
  if (!tiHtml && !coHtml && !ctlHtml && !designs.length && !evHtml && !limHtml) return "";
  const protocol = ps.protocol ? `<span class="pill">${esc(ps.protocol)}</span>` : "";
  return `<div class="card">
    <div class="eyebrow">Parameter study ${protocol} <span class="pill">schema v${esc(String(ps.schema_version))}</span></div>
    <div class="cap">Observed cohort and exact stored score terms. "Predictive" appears only on held-out evidence; no predicted horn response is shown as measured.</div>
    ${tiHtml}${coHtml}${ctlHtml}
    ${designs.length ? `<h3>Designs (${designs.length}) — observed</h3>${designs.map((d, i) => _studyDesignBlockHtml(d, i, designs.length, ti)).join("")}` : ""}
    ${evHtml}${limHtml}
  </div>`;
}

function _diSourceRowHtml(v) {
  if (v == null) return "";
  let used = null, note = "";
  if (typeof v === "string") used = v;
  else if (typeof v === "object") {
    used = v.used != null ? v.used : (v.source != null ? v.source : (v.value != null ? v.value : v.status));
    note = [v.note, v.declared != null ? "declared " + v.declared : null].filter(Boolean).join(" · ");
  }
  if (used == null) return "";
  const s = String(used);
  const cls = s === "balloon" ? "good" : (s === "cuts_estimate" ? "warn" : "");
  const label = s === "cuts_estimate" ? "cuts estimate (not real DI)" : s;
  return `<tr><td>DI source (observed)</td><td>${pill(label, cls)}${note ? ` <span class="muted">${esc(note)}</span>` : ""}</td></tr>`;
}

function _balloonVsCutsRowHtml(v) {
  if (v == null) return "";
  if (typeof v !== "object") return `<tr><td>Balloon vs cuts (observed)</td><td>${esc(String(v))}</td></tr>`;
  const b = v.balloon_di_db != null ? v.balloon_di_db : v.balloon_db;
  const c = v.cuts_estimate_di_db != null ? v.cuts_estimate_di_db
    : (v.cuts_di_db != null ? v.cuts_di_db : v.cuts_db);
  const d = v.delta_db != null ? v.delta_db : v.diff_db;
  const status = v.status != null ? String(v.status) : "";
  const bits = [];
  if (b != null) bits.push(`balloon ${_studyFmt(b, "dB")}`);
  if (c != null) bits.push(`cuts ${_studyFmt(c, "dB")}`);
  if (d != null) bits.push(`Δ ${_studyFmt(d, "dB")}`);
  if (!bits.length && !status) return "";
  return `<tr><td>Balloon vs cuts (observed)</td><td>${status ? pill(status, "") + " " : ""}${bits.join(" · ")}</td></tr>`;
}

function _diSourceEvidenceRowHtml(v) {
  if (!v || typeof v !== "object" || Array.isArray(v)) return "";
  const bits = [];
  if (v.stored_field != null) bits.push(`field ${esc(String(v.stored_field))}`);
  if (v.stored_value != null) bits.push(`stored ${esc(String(v.stored_value))}`);
  if (v.di_estimated_term === true) bits.push(`<span class="pill warn">DI estimated term</span>`);
  if (v.reason != null) bits.push(`<span class="muted">${esc(String(v.reason))}</span>`);
  if (!bits.length) return "";
  return `<tr><td>DI evidence (observed)</td><td>${bits.join(" · ")}</td></tr>`;
}

function _verifyPairingRowHtml(v) {
  if (v == null) return "";
  if (typeof v !== "object") return `<tr><td>Verify pairing (observed)</td><td>${esc(String(v))}</td></tr>`;
  let status = v.status != null ? String(v.status) : "";
  if (!status && typeof v.paired === "boolean") status = v.paired ? "paired" : "unpaired";
  if (!status) return "";
  const cls = status === "paired" ? "good"
    : (/unpaired|unavailable|no_verify|missing/.test(status) ? "warn" : "");
  const bits = [];
  if (v.delta_j != null) bits.push(`ΔJ ${_studyFmt(v.delta_j, "J")}`);
  if (v.verify_design_hash != null) bits.push(`verify design ${esc(String(v.verify_design_hash).slice(0, 12))}`);
  if (v.paired_design_hash != null) bits.push(`paired design ${esc(String(v.paired_design_hash).slice(0, 12))}`);
  if (v.paired_fidelity != null) bits.push(`paired ${esc(String(v.paired_fidelity))} row`);
  if (Array.isArray(v.reasons) && v.reasons.length) bits.push(`reasons: ${v.reasons.map(r => esc(String(r))).join(", ")}`);
  if (v.note != null) bits.push(esc(String(v.note)));
  return `<tr><td>Verify pairing (observed)</td><td>${pill(status, cls)}${bits.length ? ` <span class="muted">${bits.join(" · ")}</span>` : ""}</td></tr>`;
}

function _physicalSizeRowHtml(v) {
  if (v == null) return "";
  if (typeof v !== "object" || Array.isArray(v)) {
    return `<tr><td>Physical size (observed)</td><td>${esc(String(v))}</td></tr>`;
  }
  const keys = Object.keys(v).filter(k => v[k] != null);
  if (!keys.length) return "";
  const chips = [], extras = [];
  for (const k of keys) {
    const x = v[k];
    const unit = studyUnitForKey(k, x);
    const numeric = typeof x === "number" || (x && typeof x === "object" && x.value != null);
    if (numeric && (unit || k !== "value")) {
      chips.push(`<span class="pill mono">${esc(k)} ${_studyFmt(x && x.value != null ? x.value : x, unit || "unitless")}</span>`);
    } else if (k === "note" || k === "source") {
      extras.push(`${esc(k)}: ${esc(String(x))}`);
    } else if (k === "b2_geometry_descriptors" && x && typeof x === "object") {
      if (x.joinable === false) extras.push(`B2 per-design descriptors: not joinable${x.reason ? " — " + esc(String(x.reason)) : ""}`);
    }
  }
  if (!chips.length && !extras.length) return "";
  return `<tr><td>Physical size (observed)</td><td>${chips.join(" ")}${extras.length ? ` <span class="muted">${extras.join(" · ")}</span>` : ""}</td></tr>`;
}

function _missingnessRowHtml(v) {
  if (v == null) return "";
  if (Array.isArray(v)) {
    if (!v.length) return `<tr><td>Missingness (observed)</td><td><span class="muted">none recorded</span></td></tr>`;
    return `<tr><td>Missingness (observed)</td><td>${v.map(x => pill(typeof x === "string" ? x : JSON.stringify(x), "")).join(" ")}</td></tr>`;
  }
  if (typeof v !== "object") return `<tr><td>Missingness (observed)</td><td>${esc(String(v))}</td></tr>`;
  const chips = [];
  if (typeof v.npz_readable === "boolean") {
    chips.push(`<span class="pill ${v.npz_readable ? "good" : "bad"}">npz ${v.npz_readable ? "readable" : "unreadable"}</span>`);
  }
  for (const k of ["balloon", "cuts", "z"]) {
    const x = v[k];
    if (!x || typeof x !== "object") continue;
    const present = x.present === true;
    const missing = Array.isArray(x.missing_arrays) ? x.missing_arrays : [];
    chips.push(`<span class="pill ${present ? "good" : "warn"}">${esc(k)} ${present ? "present" : "missing"}` +
      `${!present && missing.length ? ` (${missing.map(m => esc(String(m))).join(", ")})` : ""}</span>`);
  }
  if (Array.isArray(v.stored_npz_keys)) {
    chips.push(`<span class="pill mono">${esc(String(v.stored_npz_keys.length))} stored arrays</span>`);
  }
  const known = new Set(["npz_readable", "balloon", "cuts", "z", "stored_npz_keys"]);
  for (const [k, x] of Object.entries(v)) {
    if (known.has(k) || x == null) continue;
    chips.push(`<span class="pill mono">${esc(k)} ${esc(typeof x === "object" ? JSON.stringify(x).slice(0, 80) : String(x))}</span>`);
  }
  if (!chips.length) return "";
  return `<tr><td>Missingness (observed)</td><td>${chips.join(" ")}</td></tr>`;
}

/** Source cards carry provenance at the top level plus a recovered run_provenance block. */
function _sourceProvenanceHtml(d) {
  const p = (d.provenance && typeof d.provenance === "object") ? d.provenance : {};
  const bits = [];
  const shard = p.shard != null ? p.shard : d.shard;
  const row = p.row != null ? p.row : d.row;
  if (shard != null) bits.push(`shard <span class="mono">${esc(String(shard))}</span>`);
  if (row != null) bits.push(`row <span class="mono">${esc(String(row))}</span>`);
  const rp = (d.run_provenance && typeof d.run_provenance === "object") ? d.run_provenance : null;
  let runId = null;
  if (rp && rp.status === "resolved" && Array.isArray(rp.run_ids) && rp.run_ids.length === 1) {
    runId = String(rp.run_ids[0]);
  } else if (d.catalog_run_id != null && String(d.catalog_run_id).trim() !== "") {
    runId = String(d.catalog_run_id);
  } else if (p.run_id != null && String(p.run_id).trim() !== "") {
    runId = String(p.run_id);
  }
  const link = runId
    ? `<a href="#/run/${esc(runId)}" style="font-size:0.8rem">open run →</a>`
    : `<span class="muted">no run id recorded</span>`;
  const rpNote = (rp && rp.status && rp.status !== "resolved")
    ? ` · <span class="pill warn">run provenance ${esc(String(rp.status))}</span>`
      + (Array.isArray(rp.reasons) && rp.reasons.length
         ? ` <span class="muted">${rp.reasons.map(x => esc(String(x))).join(", ")}</span>` : "")
    : "";
  return `${bits.length ? bits.join(" · ") : `<span class="muted">location not recorded</span>`} · ${link}${rpNote}`;
}

function _sourceDesignHtml(d, i, n) {
  if (!d || typeof d !== "object") return "";
  const hash = d.design_hash != null ? String(d.design_hash) : null;
  const rows = [
    _diSourceRowHtml(d.di_source != null ? d.di_source : d.di),
    _diSourceEvidenceRowHtml(d.di_source_evidence),
    _balloonVsCutsRowHtml(d.balloon_vs_cuts != null ? d.balloon_vs_cuts : d.balloon_vs_cuts_di),
    _verifyPairingRowHtml(d.verify_pairing != null ? d.verify_pairing : d.verify),
    _physicalSizeRowHtml(d.physical_size != null ? d.physical_size : d.size),
    _missingnessRowHtml(d.missingness != null ? d.missingness : d.missing),
  ].filter(Boolean).join("");
  return `<div style="border:1px solid var(--rule);border-radius:6px;padding:10px;margin-top:10px">
    <div class="eyebrow">Design ${i + 1}/${n}${hash ? ` · <span class="mono">${esc(hash.slice(0, 12))}</span>` : ""} · <span class="pill">observed</span></div>
    ${rows ? `<div class="tbl-wrap"><table><thead><tr><th>Field</th><th>Recorded source / fidelity</th></tr></thead><tbody>${rows}</tbody></table></div>`
           : `<p class="muted">no per-design source fields recorded</p>`}
    <p class="cap" style="margin:6px 0 0">Provenance: ${_sourceProvenanceHtml(d)}</p>
  </div>`;
}

/** "Source & fidelity" tool card: DI source honesty, verify pairing, size, missingness, caveat. */
function analysisSourceFidelityHtml(sf, fallbackCaveatHz) {
  const gate = studySchemaGate(sf, "source_fidelity");
  if (!gate.ok) return gate.html;
  const co = (sf.cohort && typeof sf.cohort === "object") ? sf.cohort : {};
  const coHtml = _studyCohortHtml(co);
  const tiHtml = _studyTaskIdentityHtml(sf.task_identity);
  const limHtml = _studyLimitationsHtml(sf.limitations);
  const ctx = (sf.source_assumption_context && typeof sf.source_assumption_context === "object")
    ? sf.source_assumption_context : {};
  const hz = sf.source_caveat_hz != null ? sf.source_caveat_hz
    : (ctx.f11_hz != null ? ctx.f11_hz : fallbackCaveatHz);
  const caveatText = sf.source_caveat != null ? sf.source_caveat
    : (ctx.f11_statement != null ? ctx.f11_statement : null);
  const banner = _studyCaveatBannerHtml(hz, caveatText);
  const designs = Array.isArray(sf.designs) ? sf.designs.filter(d => d && typeof d === "object") : [];
  if (!designs.length && !coHtml && !tiHtml && !limHtml && !banner) return "";
  const protocol = sf.protocol ? `<span class="pill">${esc(sf.protocol)}</span>` : "";
  return `<div class="card" id="source-fidelity-card">
    <div class="eyebrow">Source &amp; fidelity ${protocol} <span class="pill">schema v${esc(String(sf.schema_version))}</span></div>
    ${banner}
    ${tiHtml}${coHtml}
    ${designs.length ? `<h3>Per-design source and fidelity (observed)</h3>${designs.map((d, i) => _sourceDesignHtml(d, i, designs.length)).join("")}` : ""}
    ${limHtml}
  </div>`;
}



async function viewAnalysis(setId) {
  const ROOT = currentRoot();
  skel("Loading analysis…");
  let data;
  try {
    data = await api("/api/analysis" + (setId ? "/" + encodeURIComponent(setId) : ""));
  } catch (e) {
    ROOT.innerHTML = errBanner("Could not load analysis: " + e.message);
    return;
  }
  if (ROOT !== currentRoot()) return;
  if (!setId) {
    ROOT.innerHTML = analysisIndexHtml(data);
    return;
  }
  const d = data || {};
  ROOT.innerHTML = `<div class="stack" style="gap:22px">
    <p><a href="#/analysis">← Analysis outputs</a></p>
    ${analysisPageHtml(d)}
  </div>`;
  requestAnimationFrame(() => { if (ROOT === currentRoot()) _anDrawCharts(); });
}

// ── E.3: elites catalog (#/elites) ─────────────────────────────────

function eliteGateChips(c, labels) {
  const entries = Object.entries(c.gates || {});
  if (!entries.length) return "";
  return entries.map(([k, v]) => v === true
    ? `<span class="pill good">${esc(labels[k] || k)}</span>`
    : `<span class="pill bad">${esc(labels[k] || k)} fail</span>`).join(" ");
}

// Owner redesign (2026-11-13): a non-technical reader sees the horn, the brief it came from and
// its typology first. The audit plumbing (CSV paths, coverage cells) stays off the card. The whole
// page is client-side over ONE /api/elites payload; horn thumbnails stream in from
// /api/design/<run>/<hash> only for cards that actually reach the viewport.

const ELITE_PAGE = 24;
const ELITE_THUMB_CONCURRENCY = 1;    // one WebGL render at a time (shared offscreen renderer)
const ELITE_THUMB_CACHE_MAX = 600;

function _eliteText(v) {
  return v == null ? "" : String(v).trim();
}

function _eliteHz(v) {
  const x = Number(v);
  if (!Number.isFinite(x)) return "";
  if (x >= 1000) return `${(x / 1000).toFixed(x >= 10000 ? 0 : 1)} kHz`;
  return `${Math.round(x)} Hz`;
}

/** Card title: typology label first, then the horn's size limit when the brief carries one. */
function eliteHeadline(c) {
  const card = c || {};
  const family = _eliteText(card.family) || "Typology not recorded";
  const t = card.brief_target || null;
  const mm = t && t.max_mm != null && Number.isFinite(Number(t.max_mm)) ? Math.round(Number(t.max_mm)) : null;
  return mm == null ? family : `${family} · ≤ ${mm} mm`;
}

/** The brief's design constraints, in the order a reader needs them: name, coverage, band. */
function eliteConstraintLine(c) {
  const card = c || {};
  const t = card.brief_target || null;
  const bits = [];
  const brief = _eliteText(card.brief);
  if (brief) bits.push(brief);
  if (t) {
    const h = Number(t.h_deg), v = Number(t.v_deg);
    const hs = t.h_deg != null && Number.isFinite(h) ? `${Math.round(h)}°` : "";
    const vs = t.v_deg != null && Number.isFinite(v) ? `${Math.round(v)}°` : "";
    if (hs && vs) bits.push(`${hs}×${vs} H×V`);
    else if (hs) bits.push(`${hs} H`);
    else if (vs) bits.push(`${vs} V`);
    const lo = _eliteHz(t.f_lo_hz), hi = _eliteHz(t.f_hi_hz);
    if (lo && hi) bits.push(`${lo}–${hi}`);
    else if (lo) bits.push(`from ${lo}`);
    else if (hi) bits.push(`up to ${hi}`);
  }
  return bits.length ? bits.join(" · ") : "No brief recorded";
}

function _eliteOrder(a, b) {
  const ja = Number(a && a.J), jb = Number(b && b.J);
  const va = Number.isFinite(ja) ? ja : Infinity;
  const vb = Number.isFinite(jb) ? jb : Infinity;
  return va === vb ? 0 : va - vb;
}

/** The ACTIVE favorite for an elite card (by design hash; hashes may be stored shortened) or null. */
function eliteFavorite(card, favs) {
  const h = card && card.hash != null ? String(card.hash) : "";
  if (!h || !favs || !favs.by_hash) return null;
  const key = Object.keys(favs.by_hash).find(k => k && (h.startsWith(k) || k.startsWith(h)));
  return key ? ((favs.favorites || []).find(f => f.id === favs.by_hash[key]) || null) : null;
}

/** The cards the Elites filters see: all, or only owner favorites when the star toggle is on. */
function _eliteCards(state) {
  const cards = (state && state.data && state.data.cards) || [];
  return state && state.favOnly ? cards.filter(c => eliteFavorite(c, state.favs)) : cards;
}

function _eliteFilterArgs(state) {
  const data = (state && state.data) || {};
  return {
    brief: (state && state.brief) || "",
    family: (state && state.family) || "",
    mode: (state && state.mode) === "all" ? "all" : "best",
    knownBriefs: data.briefs || [],
    knownFamilies: data.families || [],
  };
}

/** Option names for a filter. Only values that actually have a browsable design are offered
 *  (39 briefs with "(0)" would be exactly the noise the redesign removes); the payload's own
 *  name lists are the fallback for a catalog whose designs carry no counts at all. */
function _eliteNames(counts, extra) {
  const names = Object.keys(counts).sort((a, b) => a.localeCompare(b));
  if (names.length) return names;
  const out = new Set();
  for (const name of (Array.isArray(extra) ? extra : [])) {
    const s = _eliteText(name);
    if (s) out.add(s);
  }
  return [...out].sort((a, b) => a.localeCompare(b));
}

/** Client-side catalog filter + grouping. Pure: cards + filters in, ordered rows + counts out.
 *  mode "best": a brief (no typology) shows the best design per typology, a typology (no brief)
 *  the best per brief, and neither/both keep the plain best-first list. mode "all": every match,
 *  best first. Only all-gate-pass rows are browsable (the whole audited set is the fallback when
 *  an audit records no pass_all column at all). */
function elitesFilter(cards, opts = {}) {
  const all = Array.isArray(cards) ? cards : [];
  const brief = _eliteText(opts.brief);
  const family = _eliteText(opts.family);
  const mode = opts.mode === "all" ? "all" : "best";
  const passing = all.filter(c => c && c.pass_all === true);
  const base = (passing.length ? passing : all.slice()).slice().sort(_eliteOrder);
  const byBrief = {};
  const byFamily = {};
  const catalogFamilies = new Set();
  for (const c of all) {
    const f = _eliteText(c && c.family);
    if (f) catalogFamilies.add(f);
  }
  for (const c of base) {
    const b = _eliteText(c.brief);
    const f = _eliteText(c.family);
    if (b) byBrief[b] = (byBrief[b] || 0) + 1;
    if (f) byFamily[f] = (byFamily[f] || 0) + 1;
  }
  const matched = base.filter(c =>
    (!brief || _eliteText(c.brief) === brief) && (!family || _eliteText(c.family) === family));
  const group = mode === "best" && brief && !family ? "family"
              : mode === "best" && family && !brief ? "brief" : null;
  let rows = matched;
  if (group) {
    const seen = new Set();
    rows = [];
    for (const c of matched) {
      const key = _eliteText(c[group]) || "(none)";
      if (seen.has(key)) continue;
      seen.add(key);
      rows.push(c);
    }
  }
  return {
    rows, matched: matched.length, group, mode,
    total: all.length, pool: base.length, pass: passing.length,
    briefs: _eliteNames(byBrief, opts.knownBriefs),
    families: _eliteNames(byFamily, opts.knownFamilies),
    catalogFamilies: catalogFamilies.size,
    byBrief, byFamily,
  };
}

function eliteCountsText(r) {
  if (!r) return "";
  const n = v => Number(v || 0).toLocaleString();
  const k = Number(r.catalogFamilies != null ? r.catalogFamilies : (r.families || []).length);
  let s;
  if (r.pass > 0) {
    s = `${n(r.pass)} passing ${r.pass === 1 ? "design" : "designs"} · ` +
        `${n(r.total)} audited across ${n(k)} ${k === 1 ? "typology" : "typologies"}`;
  } else {
    s = `${n(r.total)} audited ${r.total === 1 ? "design" : "designs"} · no all-gate pass recorded`;
  }
  if (r.rows && r.rows.length !== r.pool) s += ` · showing ${n(r.rows.length)}`;
  else if (r.matched != null && r.matched !== r.pool) s += ` · ${n(r.matched)} match`;
  return s;
}

function elitesNoteText(state, r) {
  if (!r) return "";
  const n = v => Number(v || 0).toLocaleString();
  if (!r.rows.length) return "";
  if (r.group === "family") {
    const k = r.rows.length;
    const head = `Best design in each typology for this brief — ${n(k)} ` +
                 `${k === 1 ? "typology" : "typologies"}`;
    return k === r.matched ? `${head}.` : `${head}, chosen from ${n(r.matched)} passing designs.`;
  }
  if (r.group === "brief") {
    const k = r.rows.length;
    const head = `Best design for each brief — ${n(k)} ${k === 1 ? "brief" : "briefs"}`;
    return k === r.matched ? `${head}.` : `${head}, chosen from ${n(r.matched)} passing designs.`;
  }
  const page = Math.max(ELITE_PAGE, Number((state && state.page) || ELITE_PAGE));
  if (r.rows.length > page) return `Showing ${n(page)} of ${n(r.rows.length)} designs, best first.`;
  if (r.rows.length !== r.pool || (state && (state.brief || state.family))) {
    return `${n(r.rows.length)} designs match, best first.`;
  }
  return `${n(r.rows.length)} designs, best first.`;
}

function _eliteCoverageTitle(c) {
  const cell = c && c.coverage_cell;
  if (!cell || typeof cell !== "object") return "";
  const h = Number(cell.h_center), v = Number(cell.v_center);
  const hs = Number.isFinite(h) ? `${Math.round(h)}°` : "";
  const vs = Number.isFinite(v) ? `${Math.round(v)}°` : "";
  if (!hs && !vs) return "";
  return `coverage cell ${hs || "–"} × ${vs || "–"}`;
}

// ── Horn thumbnails: isometric outline from the design's own wall profiles ────────────────

/** One profile ([[z_mm, r_mm]...]) → n radius samples ordered throat → mouth. Full-mesh
 *  profiles list nodes from both wall sides, so the radius is the absolute wall distance. */
function _eliteProfileSeries(arr, n = 24) {
  // /api/design's profile is a CLOSED 2-D outline: it walks out along the outer wall to the
  // mouth rim and back along the axis/inner side. Binning every point by z and averaging the
  // two branches therefore melts the wall into a midpoint (the old "flat lollipop" thumbnail).
  // Split the outline at its widest point (the mouth rim), bin each branch separately, and keep
  // the OUTER branch (per-z max) — that is the silhouette a horn actually has.
  const raw = [];
  if (Array.isArray(arr)) {
    for (const p of arr) {
      if (!p || p.length < 2) continue;
      const z = Number(p[0]), r = Number(p[1]);
      if (!Number.isFinite(z) || !Number.isFinite(r)) continue;
      raw.push([z, Math.abs(r)]);
    }
  }
  if (raw.length < 2) return null;
  const z0 = Math.min(...raw.map(p => p[0])), z1 = Math.max(...raw.map(p => p[0]));
  if (!(z1 > z0)) return null;
  // Split in the OUTLINE'S OWN ORDER (sorting first would put every mouth-rim point last and
  // collapse one branch to a single point — the series then reads as a constant).
  let imax = 0;
  for (let i = 1; i < raw.length; i++) if (raw[i][1] > raw[imax][1]) imax = i;
  const outer = raw.slice(0, imax + 1);      // throat -> mouth rim (one side)
  const back = raw.slice(imax);              // mouth rim -> throat (other side / axis)
  const binNearest = (pts) => {
    const out = new Array(n).fill(null);
    for (let i = 0; i < n; i++) {
      const z = z0 + (z1 - z0) * i / (n - 1);
      let best = null, bestD = Infinity;
      for (const [rz, rr] of pts) {
        const d = Math.abs(rz - z);
        if (d < bestD) { bestD = d; best = rr; }
      }
      out[i] = best;
    }
    return out;
  };
  const a = binNearest(outer), b = binNearest(back);
  const out = [];
  for (let i = 0; i < n; i++) {
    const va = a[i] == null ? 0 : a[i], vb = b[i] == null ? 0 : b[i];
    out.push(Math.max(va, vb));
  }
  // Orient throat -> mouth: the mouth is the wide end.
  if (out[0] > out[n - 1]) out.reverse();
  return out;
}

/** Simple horn glyph for a design with no stored geometry (or an unreadable one). */
function eliteThumbPlaceholder(opts = {}) {
  const W = Math.max(80, Math.round(Number(opts.w) || 220));
  const H = Math.max(60, Math.round(Number(opts.h) || 140));
  const mx = W * 0.68, my = H * 0.62, depth = W * 0.42;
  const dx = depth * Math.cos(Math.PI / 6), dy = depth * Math.sin(Math.PI / 6);
  const tx = mx - dx, ty = my - dy;
  const rx = W * 0.12, ry = H * 0.22;
  return `<svg class="elite-horn elite-horn-empty" viewBox="0 0 ${W} ${H}"
      preserveAspectRatio="xMidYMid meet" aria-hidden="true" focusable="false">
    <ellipse class="elite-svg-glyph" cx="${mx.toFixed(1)}" cy="${my.toFixed(1)}"
      rx="${rx.toFixed(1)}" ry="${ry.toFixed(1)}" />
    <path class="elite-svg-glyph" d="M${(mx - rx).toFixed(1)} ${(my - ry).toFixed(1)}
      L${tx.toFixed(1)} ${ty.toFixed(1)} M${(mx - rx).toFixed(1)} ${(my + ry).toFixed(1)}
      L${tx.toFixed(1)} ${ty.toFixed(1)}" />
    <text class="elite-svg-note" x="${(W / 2).toFixed(1)}" y="${(H - 12).toFixed(1)}"
      text-anchor="middle">no geometry stored</text>
  </svg>`;
}

/** Isometric horn from the profile: mouth ellipse + silhouette + a few interior ribs.
 *  `profile` is /api/design's `profile` ({h:[[z_mm,r_mm]...], v:[...], kind}). Pure. */
function eliteThumbSvg(profile, opts = {}) {
  const W = Math.max(80, Math.round(Number(opts.w) || 220));
  const H = Math.max(60, Math.round(Number(opts.h) || 140));
  const p = profile || {};
  const hs = _eliteProfileSeries(p.h);
  const vs = _eliteProfileSeries(p.v);
  if (!hs && !vs) return eliteThumbPlaceholder({ w: W, h: H });
  const hN = (hs || vs).slice();
  const vN = (vs || hs).slice();
  const n = Math.min(hN.length, vN.length);
  let rmax = 0;
  for (let i = 0; i < n; i++) rmax = Math.max(rmax, hN[i], vN[i]);
  if (!(rmax > 0)) return eliteThumbPlaceholder({ w: W, h: H });
  // A horn is widest at its mouth: flip the series when the mesh stores z the other way round.
  const head = hN[0] + hN[1] + hN[2] + vN[0] + vN[1] + vN[2];
  const tail = hN[n - 1] + hN[n - 2] + hN[n - 3] + vN[n - 1] + vN[n - 2] + vN[n - 3];
  if (head > tail) { hN.reverse(); vN.reverse(); }
  const mx = W * 0.66, my = H * 0.66;
  const depth = W * 0.44;
  const dx = depth * Math.cos(Math.PI / 6);      // isometric 30° skew
  const dy = depth * Math.sin(Math.PI / 6);
  const sx = W * 0.245, sy = H * 0.265;
  const ring = i => {
    const t = i / (n - 1);
    return {
      cx: mx - dx * (1 - t), cy: my - dy * (1 - t),
      rx: Math.max(1.5, (Math.max(0, hN[i]) / rmax) * sx),
      ry: Math.max(1.5, (Math.max(0, vN[i]) / rmax) * sy),
    };
  };
  const top = [], bot = [];
  for (let i = 0; i < n; i++) {
    const r = ring(i);
    top.push(`${i ? "L" : "M"}${r.cx.toFixed(1)} ${(r.cy - r.ry).toFixed(1)}`);
    bot.push(`${r.cx.toFixed(1)} ${(r.cy + r.ry).toFixed(1)}`);
  }
  const body = `${top.join(" ")} ${bot.reverse().map(q => `L${q}`).join(" ")} Z`;
  const throat = ring(0);
  const mouth = ring(n - 1);
  const ribs = [0.28, 0.55, 0.78].map(t => {
    const r = ring(Math.max(0, Math.min(n - 1, Math.round(t * (n - 1)))));
    return `<ellipse class="elite-svg-rib" cx="${r.cx.toFixed(1)}" cy="${r.cy.toFixed(1)}" ` +
           `rx="${r.rx.toFixed(1)}" ry="${r.ry.toFixed(1)}" />`;
  }).join("");
  return `<svg class="elite-horn" viewBox="0 0 ${W} ${H}"
      preserveAspectRatio="xMidYMid meet" aria-hidden="true" focusable="false">
    <path class="elite-svg-body" d="${body}" />
    <ellipse class="elite-svg-throat" cx="${throat.cx.toFixed(1)}" cy="${throat.cy.toFixed(1)}"
      rx="${throat.rx.toFixed(1)}" ry="${throat.ry.toFixed(1)}" />
    ${ribs}
    <ellipse class="elite-svg-mouth" cx="${mouth.cx.toFixed(1)}" cy="${mouth.cy.toFixed(1)}"
      rx="${mouth.rx.toFixed(1)}" ry="${mouth.ry.toFixed(1)}" />
    <ellipse class="elite-svg-rim" cx="${mouth.cx.toFixed(1)}" cy="${mouth.cy.toFixed(1)}"
      rx="${(mouth.rx * 0.82).toFixed(1)}" ry="${(mouth.ry * 0.82).toFixed(1)}" />
  </svg>`;
}

/** Pure: the outer-wall axis profile for BOTH section series on one shared z grid.
 *  /api/design's profile is a CLOSED outline (wall out to the mouth rim, back along the axis):
 *  split each series in its OWN order at the widest point, bin each branch on the shared grid and
 *  keep the per-z outer wall (the wall a surface of revolution actually has). Returns
 *  {z0, z1, rh[i], rv[i]} both oriented throat -> mouth, or null. */
function _eliteProfileAxis(arrH, arrV, n = 24) {
  const parse = (arr) => {
    const raw = [];
    if (Array.isArray(arr)) {
      for (const p of arr) {
        if (!p || p.length < 2) continue;
        const z = Number(p[0]), r = Number(p[1]);
        if (!Number.isFinite(z) || !Number.isFinite(r)) continue;
        raw.push([z, Math.abs(r)]);
      }
    }
    return raw.length >= 2 ? raw : null;
  };
  const H = parse(arrH), V = parse(arrV);
  const Hf = H || V, Vf = V || H;
  if (!Hf || !Vf) return null;
  const z0 = Math.min(...Hf.map(p => p[0]), ...Vf.map(p => p[0]));
  const z1 = Math.max(...Hf.map(p => p[0]), ...Vf.map(p => p[0]));
  if (!(z1 > z0)) return null;
  const axisOf = (raw) => {
    let imax = 0;
    for (let i = 1; i < raw.length; i++) if (raw[i][1] > raw[imax][1]) imax = i;
    return [raw.slice(0, imax + 1), raw.slice(imax)];   // wall out / back, outline order
  };
  const [hOut, hBack] = axisOf(Hf), [vOut, vBack] = axisOf(Vf);
  const binNearest = (pts) => {
    const out = new Array(n).fill(0);
    for (let i = 0; i < n; i++) {
      const z = z0 + (z1 - z0) * i / (n - 1);
      let best = 0, bestD = Infinity;
      for (const [rz, rr] of pts) {
        const d = Math.abs(rz - z);
        if (d < bestD) { bestD = d; best = rr; }
      }
      out[i] = best;
    }
    return out;
  };
  const wall = (outA, backA) => {
    const a = binNearest(outA), b = binNearest(backA);
    return a.map((v, i) => Math.max(v, b[i]));
  };
  let rh = wall(hOut, hBack), rv = wall(vOut, vBack);
  if (rh[0] + rv[0] > rh[n - 1] + rv[n - 1]) { rh.reverse(); rv.reverse(); }
  return { z0, z1, rh, rv };
}

/** Pure: a lofted superellipse horn solid from the stored profile + design params.
 *  `params.n` is the section's superellipse exponent (2 = ellipse, higher = squarer) — the same
 *  law the mesher used, so a square-mouth morph renders square. Returns
 *  {positions: number[], indices: number[], rMax, zEye}, or null without geometry. Positions are
 *  centred on the axis mid-depth with the mouth rim at +z (zEye = the rim's z, for the camera). */
function eliteHornGeometry(profile, params, opts = {}) {
  const L = Math.max(8, Math.min(48, Math.round(Number(opts.levels) || 24)));
  const S = Math.max(8, Math.min(64, Math.round(Number(opts.segments) || 32)));
  const ax = _eliteProfileAxis(profile && profile.h, profile && profile.v, L);
  if (!ax) return null;
  let n = Number(params && (params.n != null ? params.n : params.exponent));
  n = Number.isFinite(n) ? Math.min(12, Math.max(1.05, n)) : 2;
  const pow2n = 2 / n;
  const zMid = (ax.z0 + ax.z1) / 2;
  let rMax = 0;
  for (let i = 0; i < L; i++) rMax = Math.max(rMax, ax.rh[i], ax.rv[i]);
  if (!(rMax > 0)) return null;
  const positions = new Array(L * S * 3);
  const indices = [];
  let pi = 0;
  for (let li = 0; li < L; li++) {
    const z = (ax.z0 + (ax.z1 - ax.z0) * li / (L - 1)) - zMid;
    for (let si = 0; si < S; si++) {
      const th = 2 * Math.PI * si / S;
      const c = Math.cos(th), s = Math.sin(th);
      const xd = Math.sign(c) * Math.pow(Math.abs(c), pow2n);
      const yd = Math.sign(s) * Math.pow(Math.abs(s), pow2n);
      positions[pi++] = ax.rh[li] * xd;
      positions[pi++] = ax.rv[li] * yd;
      positions[pi++] = z;
    }
  }
  for (let li = 0; li < L - 1; li++) {
    for (let si = 0; si < S; si++) {
      const sn = (si + 1) % S;
      const a = li * S + si, b = (li + 1) * S + si, c2 = (li + 1) * S + sn, d = li * S + sn;
      indices.push(a, b, c2, a, c2, d);
    }
  }
  return { positions, indices, rMax, zEye: ax.z1 - zMid };
}

// ── Shared offscreen WebGL renderer: one context, one frozen frame per thumbnail ──
let _eliteGL = null;

function _eliteGLDispose() {
  if (!_eliteGL) return;
  try { _eliteGL.renderer.dispose(); } catch {}
  try { _eliteGL.renderer.forceContextLoss(); } catch {}
  if (_eliteGL.canvas && _eliteGL.canvas.remove) _eliteGL.canvas.remove();
  _eliteGL = null;
}

async function _eliteGLRender(geom, W, H) {
  const THREE = await loadThree();
  if (!THREE || !geom) return null;
  let gl = _eliteGL;
  if (!gl) {
    try {
      const canvas = document.createElement("canvas");
      canvas.width = W; canvas.height = H;
      canvas.className = "elite-gl-offscreen";
      canvas.setAttribute("aria-hidden", "true");
      document.body.appendChild(canvas);
      const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true,
                                                 preserveDrawingBuffer: true });
      renderer.setSize(W, H, false);
      renderer.setClearColor(0x000000, 0);       // transparent: the card's own background shows
      const scene = new THREE.Scene();
      const hemi = new THREE.HemisphereLight(0xffffff, 0x37414a, 0.95);
      const key = new THREE.DirectionalLight(0xffffff, 1.35);
      const fill = new THREE.DirectionalLight(0xdde7ef, 0.5);
      scene.add(hemi, key, fill);
      const camera = new THREE.PerspectiveCamera(33, W / H, 1, 20000);
      gl = _eliteGL = { renderer, scene, camera, hemi, key, fill, mesh: null, canvas };
    } catch (e) {
      _eliteGL = null;
      return null;
    }
  }
  const { renderer, scene, camera } = gl;
  renderer.setSize(W, H, false);
  if (gl.mesh) {
    scene.remove(gl.mesh);
    if (gl.mesh.geometry) gl.mesh.geometry.dispose();
    gl.mesh = null;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(geom.positions), 3));
  geo.setIndex(geom.indices);
  geo.computeVertexNormals();
  const mat = new THREE.MeshStandardMaterial({ color: 0xb7bfc6, metalness: 0.06, roughness: 0.58,
                                               side: THREE.DoubleSide });
  gl.mesh = new THREE.Mesh(geo, mat);
  scene.add(gl.mesh);
  // Look INTO the mouth (the reference render): camera sits past the mouth rim, slightly off-axis.
  const d = geom.rMax / Math.tan(camera.fov * Math.PI / 360) * 1.22;
  camera.position.set(d * 0.30, d * 0.22, geom.zEye + d);
  camera.lookAt(0, 0, geom.zEye);
  gl.key.position.set(geom.rMax * 0.9, geom.rMax * 1.3, d * 0.5);
  gl.fill.position.set(-geom.rMax * 1.2, -geom.rMax * 0.6, d * 0.35);
  gl.hemi.position.set(0, d, 0);
  renderer.render(scene, camera);
  return renderer.domElement.toDataURL("image/png");
}

const _eliteThumbCache = new Map();     // "run/hash" -> svg markup
const _eliteThumbWaiters = new Map();   // "run/hash" -> [elements awaiting that thumbnail]
const _eliteThumbQueue = [];
let _eliteThumbActive = 0;
let _eliteThumbObserver = null;

function _eliteThumbKey(run, hash) { return `${run}/${hash}`; }

function _eliteThumbRemember(run, hash, svg) {
  const key = _eliteThumbKey(run, hash);
  if (_eliteThumbCache.size >= ELITE_THUMB_CACHE_MAX && !_eliteThumbCache.has(key)) {
    const oldest = _eliteThumbCache.keys().next().value;
    if (oldest != null) _eliteThumbCache.delete(oldest);
  }
  _eliteThumbCache.set(key, svg);
}

function _eliteThumbPaint(el, svg, failed) {
  if (!el || el.isConnected === false) return;
  if (el.classList) {
    el.classList.remove("is-loading");
    el.classList.add(failed ? "is-failed" : "is-ready");
  }
  if (el.setAttribute) {
    el.setAttribute("aria-busy", "false");
    el.setAttribute("aria-label", failed ? "no geometry stored" : "isometric horn outline");
  }
  el.innerHTML = svg;
}

function _eliteThumbFlush(key, svg, failed) {
  const els = _eliteThumbWaiters.get(key) || [];
  _eliteThumbWaiters.delete(key);
  for (const el of els) _eliteThumbPaint(el, svg, failed);
}

function _eliteThumbPump() {
  while (_eliteThumbActive < ELITE_THUMB_CONCURRENCY && _eliteThumbQueue.length) {
    const job = _eliteThumbQueue.shift();
    _eliteThumbActive++;
    const url = `/api/design/${encodeURIComponent(job.run)}/${encodeURIComponent(job.hash)}?tier=screen`;
    const finish = (markup, failed) => {
      _eliteThumbRemember(job.run, job.hash, markup);
      _eliteThumbFlush(job.key, markup, failed);
      _eliteThumbActive = Math.max(0, _eliteThumbActive - 1);
      _eliteThumbPump();
    };
    api(url)
      .then(d => { return _eliteThumbBuild(d); })
      .then(markup => { finish(markup, !markup); })
      .catch(() => { finish(eliteThumbPlaceholder(), true); });
  }
}

/** Frozen 3D render of one design (async): superellipse loft from the stored profile, shaded by
 *  the shared offscreen renderer, returned as an <img> data-url. Falls back to the SVG outline
 *  when WebGL/three.js is unavailable. Pure output given the payload; never throws. */
async function _eliteThumbBuild(d) {
  const prof = d && d.profile;
  if (!prof || !(Array.isArray(prof.h) || Array.isArray(prof.v))) return eliteThumbPlaceholder();
  const geom = eliteHornGeometry(prof, d.params);
  if (geom) {
    const url = await _eliteGLRender(geom, 340, 212);
    if (url) return `<img class="elite-thumb-img" src="${url}" alt="" aria-hidden="true" draggable="false">`;
  }
  return eliteThumbSvg(prof) || eliteThumbPlaceholder();
}

function _eliteThumbRequest(el, run, hash) {
  const key = _eliteThumbKey(run, hash);
  const hit = _eliteThumbCache.get(key);
  if (hit) { _eliteThumbPaint(el, hit, false); return; }
  const waiting = _eliteThumbWaiters.get(key);
  if (waiting) { waiting.push(el); return; }
  _eliteThumbWaiters.set(key, [el]);
  _eliteThumbQueue.push({ key, run, hash });
  _eliteThumbPump();
}

/** Re-arm the lazy loader after every render/page: cached thumbnails paint at once, the rest
 *  wait for the IntersectionObserver (or load immediately where it does not exist). */
function armEliteThumbs(scope) {
  if (_eliteThumbObserver) {
    try { _eliteThumbObserver.disconnect(); } catch { /* detached document */ }
  }
  if (!scope || !scope.querySelectorAll) return;
  const pending = [];
  for (const el of scope.querySelectorAll("[data-elite-thumb]")) {
    const run = el.getAttribute ? el.getAttribute("data-run") : null;
    const hash = el.getAttribute ? el.getAttribute("data-hash") : null;
    if (!run || !hash) continue;
    const hit = _eliteThumbCache.get(_eliteThumbKey(run, hash));
    if (hit) { _eliteThumbPaint(el, hit, false); continue; }
    pending.push([el, run, hash]);
  }
  if (!pending.length) return;
  if (typeof IntersectionObserver === "undefined") {
    for (const [el, run, hash] of pending) _eliteThumbRequest(el, run, hash);
    return;
  }
  if (!_eliteThumbObserver) {
    _eliteThumbObserver = new IntersectionObserver((entries, obs) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        obs.unobserve(entry.target);
        const el = entry.target;
        _eliteThumbRequest(el, el.getAttribute("data-run"), el.getAttribute("data-hash"));
      }
    }, { rootMargin: "240px 0px" });
  }
  for (const [el] of pending) _eliteThumbObserver.observe(el);
}

// ── Card / page markup ───────────────────────────────────────────────────

function eliteCardHtml(c, labels, fav = null) {
  const card = c || {};
  const title = eliteHeadline(card);
  const constraint = eliteConstraintLine(card);
  const hash = card.hash == null ? "" : String(card.hash);
  const drawable = !!(card.run_linked && card.run && card.has_mesh);
  const cellNote = _eliteCoverageTitle(card);
  const chips = eliteGateChips(card, labels || {})
    || (card.pass_all === true ? pill("all gates pass", "good") : "");
  const j = card.J != null ? `<span class="elite-j">J ${fmt(card.J, 3)}</span>` : "";
  const jver = card.run_linked && card.objective_version != null
    ? ` <small class="elite-jver">${esc(jVersionLabel(card))}</small>` : "";
  const open = card.run_linked && card.run
    ? `<a class="btn elite-open" href="#/run/${esc(card.run)}">Open run →</a>` : "";
  // Deep-link the EXACT starred design + its run into a system draft. hw_new.js resolves by
  // design hash AND run id; it never falls back to the newest run or an arbitrary favorite.
  const useInSystem = hash && card.run_linked && card.run
    ? `<a class="btn elite-open" href="#/hw/new?design=${encodeURIComponent(hash)}&run=${encodeURIComponent(card.run)}"
         title="${card.has_mesh
           ? "Use this exact horn mesh in a new system draft"
           : "No stored full-domain mesh for this design; the draft will say so"}">Use in system →</a>`
    : "";
  const thumb = drawable
    ? `<div class="elite-thumb is-loading" data-elite-thumb data-run="${esc(card.run)}"
         data-hash="${esc(hash)}" role="img" aria-busy="true" aria-label="horn outline, loading"></div>`
    : `<div class="elite-thumb is-empty" role="img" aria-label="no geometry stored">${eliteThumbPlaceholder()}</div>`;
  return `<article class="card elite-card">
    ${thumb}
    <div class="elite-copy">
      <h3 class="elite-title">${esc(title)}${favoriteMarkHtml(fav)}</h3>
      <p class="elite-constraints"><span class="elite-lab">Constraints</span>${esc(constraint)}</p>
      <div class="pill-row elite-gates">${chips}</div>
      <div class="elite-foot">
        <span class="elite-hash mono" title="design id${cellNote ? " · " + esc(cellNote) : ""}">${esc(hash.slice(0, 8))}</span>
        ${j}${jver}
        ${open}${useInSystem}
      </div>
    </div>
  </article>`;
}

function elitesResultsHtml(state, r) {
  const res = r || { rows: [], total: 0, pool: 0, matched: 0 };
  if (!state.data || state.data.available !== true) return "";
  if (!res.rows.length) {
    const favNone = state.favOnly && !_eliteCards(state).length;
    const msg = favNone
      ? "None of the owner's starred designs is in these audits. Star a horn on its run page; turn off ★ Favorites to see every design."
      : res.pool === 0
      ? "These audits recorded no designs yet."
      : (state.brief || state.family || state.favOnly)
        ? "No designs match these filters — clear one to see more."
        : "None of these designs passed every gate.";
    return `<div class="card elites-empty"><p class="muted" style="margin:0">${esc(msg)}</p></div>`;
  }
  const shown = res.rows.slice(0, Math.max(ELITE_PAGE, Number(state.page) || ELITE_PAGE));
  const labels = (state.data && state.data.labels) || {};
  const more = res.rows.length > shown.length
    ? `<div class="elites-more"><button type="button" id="elites-showmore">Show more designs ` +
      `(${shown.length} of ${res.rows.length})</button></div>`
    : "";
  return `<div class="elites-grid">${shown.map(c => eliteCardHtml(c, labels, eliteFavorite(c, state.favs))).join("")}</div>${more}`;
}

function elitesHeadHtml(state) {
  const r = state && state.result;
  return `<header class="elites-head">
    <div class="eyebrow">Horn designs</div>
    <h2>Elites</h2>
    <p class="lede">Designs that passed every gate in the latest audits — best first.</p>
    <div class="elites-counts" id="elites-counts">${r ? esc(eliteCountsText(r)) : ""}</div>
  </header>`;
}

function elitesBarHtml(state) {
  const r = state.result || { briefs: [], families: [], byBrief: {}, byFamily: {}, pool: 0 };
  const n = v => Number(v || 0).toLocaleString();
  const briefOpts = r.briefs.map(b =>
    `<option value="${esc(b)}"${state.brief === b ? " selected" : ""}>${esc(b)} (${n(r.byBrief[b])})</option>`).join("");
  const familyOpts = r.families.map(f =>
    `<option value="${esc(f)}"${state.family === f ? " selected" : ""}>${esc(f)} (${n(r.byFamily[f])})</option>`).join("");
  const briefOff = r.briefs.length ? "" : ` disabled title="No brief names were recorded for these designs"`;
  const familyOff = r.families.length ? "" : ` disabled title="No typology names were recorded for these designs"`;
  const best = state.mode !== "all";
  return `<div class="filter-bar elites-bar">
    <label class="filter-label" for="elites-brief">Brief</label>
    <select id="elites-brief" aria-label="filter designs by brief"${briefOff}>
      <option value="">All briefs (${n(r.pool)})</option>${briefOpts}
    </select>
    <label class="filter-label" for="elites-family">Typology</label>
    <select id="elites-family" aria-label="filter designs by typology"${familyOff}>
      <option value="">All typologies (${n(r.pool)})</option>${familyOpts}
    </select>
    <div class="elites-mode" role="group" aria-label="which designs to show">
      <button type="button" data-elite-mode="best" aria-pressed="${best ? "true" : "false"}"
        title="One best design per typology (per brief when a typology is picked)">Best picks</button>
      <button type="button" data-elite-mode="all" aria-pressed="${best ? "false" : "true"}"
        title="Every passing design, best first">All passing</button>
    </div>
    <button type="button" id="elites-fav" aria-pressed="${state.favOnly ? "true" : "false"}"
      title="Only designs starred in docs/favorites/FAVORITES.yaml"><span class="fav-mark" style="margin:0">★</span> Favorites (${n(((state.data && state.data.cards) || []).filter(c => eliteFavorite(c, state.favs)).length)})</button>
    <button type="button" id="elites-refresh" aria-label="reload the designs from the latest audits">Refresh</button>
    <button type="button" id="elites-clear" aria-label="clear the brief and typology filters"${state.brief || state.family || state.mode === "all" || state.favOnly ? "" : " hidden"}>Clear</button>
  </div>`;
}

/** The whole Elites page as HTML (plain unavailable state, or header + filters + first page).
 *  Pure: one payload in, one string out. `opts` doubles as the live view state (result cached). */
function renderElitesHtml(data, opts = {}) {
  if (!data || data.available !== true) {
    return `<div class="stack elites-view" style="gap:14px">
      ${elitesHeadHtml({ data: data || {} })}
      <div class="card"><p class="muted" style="margin:0">No gate audit has been recorded yet, so
        there are no elite designs to show. They appear once an audit of a search run exists.</p></div>
    </div>`;
  }
  const state = {
    data,
    brief: _eliteText(opts.brief),
    family: _eliteText(opts.family),
    mode: opts.mode === "all" ? "all" : "best",
    page: Math.max(ELITE_PAGE, Number(opts.page) || ELITE_PAGE),
    busy: false,
    favs: opts.favs || null,
    favOnly: !!opts.favOnly,
  };
  state.result = elitesFilter(_eliteCards(state), _eliteFilterArgs(state));
  if (opts && typeof opts === "object") opts.result = state.result;
  return `<div class="stack elites-view" style="gap:14px">
    ${elitesHeadHtml(state)}
    ${elitesBarHtml(state)}
    <p class="elites-note" id="elites-note" role="status" aria-live="polite">${esc(elitesNoteText(state, state.result))}</p>
    <div id="elites-results">${elitesResultsHtml(state, state.result)}</div>
  </div>`;
}

function _paintEliteResults(ROOT, state) {
  state.result = elitesFilter(_eliteCards(state), _eliteFilterArgs(state));
  const q = sel => (ROOT.querySelector ? ROOT.querySelector(sel) : null);
  const results = q("#elites-results");
  const note = q("#elites-note");
  const counts = q("#elites-counts");
  const clear = q("#elites-clear");
  if (results) results.innerHTML = elitesResultsHtml(state, state.result);
  if (note) note.textContent = elitesNoteText(state, state.result);
  if (counts) counts.textContent = eliteCountsText(state.result);
  if (clear) clear.hidden = !(state.brief || state.family || state.mode === "all" || state.favOnly);
  const favBtn = q("#elites-fav");
  if (favBtn) favBtn.setAttribute("aria-pressed", state.favOnly ? "true" : "false");
  armEliteThumbs(results);
}

function _wireEliteControls(ROOT, state) {
  const q = sel => (ROOT.querySelector ? ROOT.querySelector(sel) : null);
  const selBrief = q("#elites-brief");
  const selFamily = q("#elites-family");
  const btnBest = q('[data-elite-mode="best"]');
  const btnAll = q('[data-elite-mode="all"]');
  const btnClear = q("#elites-clear");
  const btnRefresh = q("#elites-refresh");
  const results = q("#elites-results");
  const pageNow = () => Math.max(ELITE_PAGE, Number(state.page) || ELITE_PAGE);

  if (selBrief) selBrief.addEventListener("change", () => {
    state.brief = selBrief.value || "";
    state.page = ELITE_PAGE;
    _paintEliteResults(ROOT, state);
  });
  if (selFamily) selFamily.addEventListener("change", () => {
    state.family = selFamily.value || "";
    state.page = ELITE_PAGE;
    _paintEliteResults(ROOT, state);
  });
  const setMode = mode => {
    if (state.mode === mode) return;
    state.mode = mode;
    state.page = ELITE_PAGE;
    if (btnBest) btnBest.setAttribute("aria-pressed", mode === "best" ? "true" : "false");
    if (btnAll) btnAll.setAttribute("aria-pressed", mode === "all" ? "true" : "false");
    _paintEliteResults(ROOT, state);
  };
  const btnFav = q("#elites-fav");
  if (btnFav) btnFav.addEventListener("click", () => {
    state.favOnly = !state.favOnly;
    state.page = ELITE_PAGE;
    _paintEliteResults(ROOT, state);
  });
  if (btnBest) btnBest.addEventListener("click", () => setMode("best"));
  if (btnAll) btnAll.addEventListener("click", () => setMode("all"));
  if (btnClear) btnClear.addEventListener("click", () => {
    state.brief = "";
    state.family = "";
    state.favOnly = false;
    state.mode = "best";
    state.page = ELITE_PAGE;
    if (selBrief) selBrief.value = "";
    if (selFamily) selFamily.value = "";
    if (btnBest) btnBest.setAttribute("aria-pressed", "true");
    if (btnAll) btnAll.setAttribute("aria-pressed", "false");
    _paintEliteResults(ROOT, state);
  });
  if (results) results.addEventListener("click", e => {
    const target = e.target;
    const more = target && target.closest ? target.closest("#elites-showmore") : null;
    if (!more) return;
    state.page = pageNow() + ELITE_PAGE;
    _paintEliteResults(ROOT, state);
    const again = q("#elites-showmore");
    if (again) again.focus();
  });
  if (btnRefresh) btnRefresh.addEventListener("click", async () => {
    if (state.busy) return;
    state.busy = true;
    btnRefresh.disabled = true;
    btnRefresh.textContent = "Refreshing…";
    btnRefresh.setAttribute("aria-busy", "true");
    try {
      const data = await api("/api/elites");
      if (ROOT !== currentRoot()) return;
      state.data = data;
      const probe = elitesFilter((data && data.cards) || [], _eliteFilterArgs(state));
      if (state.brief && !probe.briefs.includes(state.brief)) state.brief = "";
      if (state.family && !probe.families.includes(state.family)) state.family = "";
      state.page = ELITE_PAGE;
      mountElites(ROOT, state);
      showToast("Elite designs refreshed");
    } catch (e) {
      showToast("Could not refresh elites: " + e.message, "error");
    } finally {
      state.busy = false;
      if (btnRefresh.isConnected !== false) {
        btnRefresh.disabled = false;
        btnRefresh.textContent = "Refresh";
        btnRefresh.removeAttribute("aria-busy");
      }
    }
  });
}

function mountElites(ROOT, state) {
  ROOT.innerHTML = renderElitesHtml(state.data, state);
  if (!state.data || state.data.available !== true) return;
  _wireEliteControls(ROOT, state);
  armEliteThumbs(ROOT.querySelector ? ROOT.querySelector("#elites-results") : null);
}

async function viewElites() {
  const ROOT = currentRoot();
  _eliteGLDispose();          // one WebGL context per page visit (never leak scenes)
  skel("Loading elites…");
  let data, favs;
  try {
    [data, favs] = await Promise.all([api("/api/elites"), api("/api/favorites").catch(() => null)]);
  } catch (e) {
    ROOT.innerHTML = errBanner("Could not load elites: " + e.message);
    return;
  }
  if (ROOT !== currentRoot()) return;
  const state = { data, brief: "", family: "", mode: "best", page: ELITE_PAGE, busy: false,
                  favs, favOnly: false };
  mountElites(ROOT, state);
}

// Exported pure helpers for offline node tests (tests/test_gui_brief_authoring.py) — the
// view3d.js::mirrorMesh precedent; unused by the browser module graph.
export { runProvenanceGroup, renderProvenanceBadges, restartScheduleHtml, stepChipHtml,
         stepInvByName, qdProvenanceCaption, f11CaveatHtml,
         stopAffordanceFor, stopRegionHtml, currentRunCard,
         cpuRunningCardHtml, cpuLaneCardHtml,
         toolbarPillFor, toolbarPillHtml, resumeArgsFor, resumeableSearchJob };


export { f0KpiHtml, mountingRankWarnHtml, seedDerivationHtml, objectiveVersionOptionsHtml,
         objectiveVersionOf, jVersionLabel, objectiveVersions, objectiveVersionBannerHtml,
         objectiveVersionCounts, verifyBlockHtml, sortRunsForTable, gateAuditHtml, J_VERSION_BANNER, gateAuditSplit, budgetKpi,
         runIsLive, runModeMatches, runModeBadgesHtml, runParentLineHtml, laneChipsHtml, compareOptionsHtml, homeLeadersFilter, homeLeadersHtml, verificationCardHtml, betterPct, solvesProgressHtml };

export { lanesPanelHtml, verdictChipHtml, eliteGateChips, elitesFilter, eliteHeadline,
         eliteConstraintLine, eliteThumbSvg, eliteThumbPlaceholder, eliteCountsText,
         elitesNoteText, eliteCardHtml, elitesResultsHtml, renderElitesHtml,
         _eliteProfileAxis, eliteHornGeometry };

export { analysisParameterStudyHtml, analysisSourceFidelityHtml, studyCaveatHz };
// Lane B visual-report builders (offline render checks; pure HTML, no DOM).
export { analysisPageHtml, analysisIndexHtml, analysisSectionsOf, analysisErrorsOf, _anDrawCharts,
         analysisGeometrySectionHtml, analysisHypothesisSectionHtml, analysisQdSectionHtml,
         analysisSurrogateSectionHtml, _anDrawGeometryNavigation, _anDrawQdFront };

export { continueRunAvailable, continueRunArgs, runIsVerify };
export { scoreBreakdownRows, favoriteForRun, favoritesOfRun, favoriteMarkHtml, eliteFavorite };
export { orderRuns, runMatchesText, runRowHtml, whenText, RUN_SORTS };


/** Compact run-detail card: top up an opened search run with N NEW evaluations while reusing the
 *  run's stored configuration. Rendered only when continueRunAvailable(d); validation, the POST and
 *  the job poll live in viewRunDetail's wiring below. Pure; returns HTML ("" when not available). */
function continueRunCardHtml(d, sum) {
  if (!continueRunAvailable(d)) return "";
  const total = sum && sum.n != null ? Number(sum.n).toLocaleString() : "–";
  const reason = d && d.stop_reason != null ? String(d.stop_reason) : "";
  const doubtful = !!reason && reason !== "budget" && reason !== "interrupted";
  const warn = doubtful
    ? `<p class="muted" role="note" style="font-size:0.78rem;margin:6px 0 0">This run stopped on ` +
      `<span class="mono">${esc(reason)}</span> — a top-up may add no new work.</p>`
    : "";
  return `<div class="card" id="continue-run-card" style="margin-top:-8px">
    <div class="eyebrow">Run control</div>
    <h3 style="margin:4px 0 0">Continue this run</h3>
    <p class="muted" style="font-size:0.85rem;margin:6px 0 0">${esc(total)} evaluations so far.
      Continuing uses this run's saved configuration.</p>
    <div class="btn-row continue-run-row">
      <label for="continue-run-n">Additional evaluations</label>
      <input id="continue-run-n" type="number" min="1" max="5000" step="1" inputmode="numeric"
             placeholder="50" aria-describedby="continue-run-help">
      <button class="primary" id="continue-run-btn">Continue run</button>
      <button class="btn" id="continue-run-cancel" hidden
              title="Removes this request from the queue — nothing has started yet">Cancel queued request</button>
    </div>
    <p class="muted" id="continue-run-help" style="font-size:0.78rem;margin:6px 0 0">
      Adds N new evaluations — one candidate solve each, the search's iteration unit.
      Candidates already solved replay free; the run keeps its saved configuration.</p>
    ${warn}
    <span class="muted" id="continue-run-status" role="status" style="display:block;font-size:0.8rem;margin:4px 0 0"></span>
  </div>`;
}


// ── Owner favorites (docs/favorites/FAVORITES.yaml, schema hornlab-favorites-v1) ──────────────
// Read via GET /api/favorites; star = POST {action:"star"} (appends an entry built from the run's
// best.json/config/brief), un-star = POST {action:"retire"} (status: retired, never deleted).

/** Pure: the ACTIVE favorite entry for a run (by run id, else by its best design hash) or null. */
function favoriteForRun(favs, runId, bestHash) {
  if (!favs || !Array.isArray(favs.favorites)) return null;
  const ids = (favs.by_run && favs.by_run[runId]) || [];
  const id = ids[0] || (bestHash && favs.by_hash ? favs.by_hash[bestHash] : null);
  return id ? (favs.favorites.find(f => f.id === id) || null) : null;
}

/** Pure: this run's active stars, split by the horn they name. `mine` is the star on the run's best design (or an
 *  entry that names only the run); `others` are stars on other horns of the run, which its best design does not own. */
function favoritesOfRun(favs, runId, bestHash) {
  const list = (favs && Array.isArray(favs.favorites) && favs.favorites) || [], byId = id => list.find(f => f.id === id);
  const all = [...((favs && favs.by_run && favs.by_run[runId]) || []), bestHash && favs && favs.by_hash && favs.by_hash[bestHash]].filter(Boolean).map(byId).filter(Boolean);
  const here = [...new Set(all)], mine = here.find(f => bestHash && f.design_hash === bestHash) || here.find(f => !f.design_hash) || null;
  return { mine, others: here.filter(f => f !== mine && f.design_hash) };
}

/** Pure: the star marker shown next to a run / elite name ("" when not a favorite). */
function favoriteMarkHtml(fav) {
  if (!fav) return "";
  return `<span class="fav-mark" title="${esc(fav.id)} — owner favorite${fav.title ? ": " + esc(fav.title) : ""}" aria-label="favorite ${esc(fav.id)}">★</span>`;
}

async function wireFavoriteStar(runId, bestHash, root) {
  const slot = root.querySelector("#fav-slot");
  if (!slot) return;
  let favs;
  try { favs = await api("/api/favorites"); }
  catch (e) { slot.innerHTML = `<span class="muted" style="font-size:0.78rem">favorites unavailable: ${esc(e.message)}</span>`; return; }
  if (root !== currentRoot()) return;
  const { mine: fav, others } = favoritesOfRun(favs, runId, bestHash);
  // A star on another horn of this run must not read as a star on the horn shown here.
  const also = others.map(f => `<a class="fav-other" href="${esc(hornLink(runId, f.design_hash))}" title="${esc(f.title || "")} — ${esc(f.owner_note || "")}">★ ${esc(f.id)} is another horn of this run (${esc(String(f.design_hash).slice(0, 12))}) →</a>`).join("");
  const err = favs.error ? `<div class="warn-text" style="font-size:0.78rem">FAVORITES.yaml: ${esc(favs.error)}</div>` : "";
  if (fav) {
    slot.innerHTML = `${err}<div class="fav-row">
        <span class="fav-badge on" title="Starred in ${esc(favs.path)}">★ ${esc(fav.id)}</span>
        <span class="fav-title">${esc(fav.title || "")}</span>
        <button class="btn-sm" id="fav-unstar" title="Retires the entry (status: retired); the registry never deletes">Un-star…</button>${also}
      </div>
      ${fav.owner_note ? `<blockquote class="fav-note">${esc(fav.owner_note)}</blockquote>` : ""}
      <div class="fav-form" id="fav-form" hidden>
        <label for="fav-note-in">Why remove the star? (saved as <code>retired_note</code>)</label>
        <textarea id="fav-note-in" rows="2"></textarea>
        <div class="fav-actions"><button class="btn-sm primary" id="fav-save">Retire ${esc(fav.id)}</button>
          <button class="btn-sm" id="fav-cancel">Cancel</button><span class="hint" id="fav-msg" role="status"></span></div>
      </div>`;
  } else {
    slot.innerHTML = `${err}<div class="fav-row">
        <button class="fav-badge" id="fav-star" title="Add this run's best design to ${esc(favs.path)}">☆ Star this horn</button>${also}
      </div>
      <div class="fav-form" id="fav-form" hidden>
        <label for="fav-note-in">Owner note — why this horn? (saved as <code>owner_note</code>)</label>
        <textarea id="fav-note-in" rows="3" placeholder="e.g. best directivity plots I've seen; H and V clearly distinct"></textarea>
        <label for="fav-title-in">Title (optional)</label>
        <input id="fav-title-in" type="text" placeholder="defaults to config name + design hash">
        <div class="fav-actions"><button class="btn-sm primary" id="fav-save">Star ${esc(bestHash || "best design")}</button>
          <button class="btn-sm" id="fav-cancel">Cancel</button><span class="hint" id="fav-msg" role="status"></span></div>
      </div>`;
  }
  const form = slot.querySelector("#fav-form");
  const opener = slot.querySelector(fav ? "#fav-unstar" : "#fav-star");
  opener.addEventListener("click", () => { form.hidden = false; slot.querySelector("#fav-note-in").focus(); });
  slot.querySelector("#fav-cancel").addEventListener("click", () => { form.hidden = true; });
  slot.querySelector("#fav-save").addEventListener("click", async () => {
    const msg = slot.querySelector("#fav-msg");
    const note = slot.querySelector("#fav-note-in").value.trim();
    if (!note) { msg.textContent = "A note is required."; return; }
    msg.textContent = "Saving…";
    const titleIn = slot.querySelector("#fav-title-in");
    const body = fav ? { action: "retire", id: fav.id, note }
                     : { action: "star", run_id: runId, owner_note: note, title: titleIn ? titleIn.value.trim() : "" };
    const r = await post("/api/favorites", body);
    if (r && r.ok) { wireFavoriteStar(runId, bestHash, root); }
    else msg.textContent = (r && r.error) || "Save failed.";
  });
}

/** The one breakdown row that is not a scoring term; every other label comes from the glossary. */
const BREAKDOWN_LABELS = { unattributed: "Penalty / other" };

/** Pure: the run page's score-breakdown rows. Uses the server's per-version breakdown
 *  (data_breakdown.py: every weighted term, weights as the objective resolves them, bars sum to
 *  the stored total) and falls back to the legacy six-term list for an older server. */
function scoreBreakdownRows(d, w) {
  const sb = d && d.score_breakdown;
  const label = k => (GLOSSARY[k] && GLOSSARY[k].label) || BREAKDOWN_LABELS[k] || k;
  const wLabel = wt => wt == null ? "not a term" : (wt ? `×${wt}` : "(w=0)");
  let rows, sumLine;
  if (sb && sb.available && Array.isArray(sb.rows)) {
    rows = sb.rows.map(r => ({ key: r.key, label: label(r.key), wLabel: wLabel(r.weight),
                               seed: r.seed, best: r.best }));
    const side = (name, s) => s ? `${name} Σ ${s.sum.toFixed(4)}${s.total != null ? ` (stored J ${s.total.toFixed(4)})` : ""}` : "";
    // e.g. "start Σ 5.2952 (stored J 5.2952) · best Σ 4.9965 (stored J 4.9965) · 11 weighted terms, J v11"
    sumLine = [side("start", sb.seed), side("best", sb.best)].filter(Boolean).join(" · ")
      + ` · ${sb.keys.length} weighted terms, J v${sb.version}`;
  } else {
    const ts = d.terms_seed || {}, tb = d.terms_best || {};
    rows = TERM_ORDER.map(k => ({ key: k, label: label(k), wLabel: wLabel(w[k] || 0),
                                  seed: d.terms_seed ? (w[k] || 0) * (ts[k] || 0) : null,
                                  best: d.terms_best ? (w[k] || 0) * (tb[k] || 0) : null }));
    sumLine = sb && sb.reason ? `legacy six-term view (breakdown unavailable: ${sb.reason})` : "legacy six-term view";
  }
  // The unattributed (penalty / gap) row always stays last; the rest sort by best contribution.
  const tail = rows.filter(r => r.key === "unattributed");
  rows = rows.filter(r => r.key !== "unattributed").sort((a, b) => (b.best || 0) - (a.best || 0)).concat(tail);
  // Reference runs scored by tools/ath_benchmark/score_reference_runs.py carry the regenerated
  // production record; the stored solve-time row stays visible in the note (never hidden).
  if (d && d.score_source === "production_regenerated") {
    const ps = d.production_score || {};
    const stored = d.stored_terms_best && Number.isFinite(Number(d.stored_terms_best.total))
      ? `; stored-metric J ${Number(d.stored_terms_best.total).toFixed(4)}` : "";
    const ident = ps.identity ? ` · ${ps.identity}` : "";
    const mount = ps.mounting && ps.mounting.kind ? ` · ${ps.mounting.kind}` : "";
    sumLine += ` · production regeneration, metric source ${ps.metric_source || "regenerated"}${stored}${ident}${mount}`;
  }
  return { rows, sumLine };
}

async function viewRunDetail(id) {
  const ROOT = currentRoot();     // this view's own container (see route())
  skel();
  let d;
  try { d = await api("/api/run/" + id); }
  catch (e) { ROOT.innerHTML = errBanner(e.message); return; }
  await loadParamCatalog();       // P9: catalog-grounded geometry-knob hover docs; failure degrades to raw keys

  const sum = d.summary || d;
  // Verify runs re-solve designs from a screen run: search history does not apply (WP4 item 5).
  const isVerify = runIsVerify(sum, d);
  const t = d.target || {};
  const S = d.seed || {};
  const B = d.best || {};
  const w = Object.assign({}, DEFW, d.weights || {});

  const nf = sum.n - sum.n_ok;
  const failPct = sum.n > 0 ? ((nf / sum.n) * 100).toFixed(1) : "–";
  const ch = betterPct(sum.seed_j, sum.best_j);
  const pinnedSens = (d.sens || []).filter(s => Math.max(s.at_lo, s.at_hi) >= 4);
  const coverTarget = t.coverage_h_deg || t.coverage_v_deg ? `${fmtDeg(t.coverage_h_deg)} × ${fmtDeg(t.coverage_v_deg)}` : "not stored";
  const bandStr = t.band_lo_hz && t.band_hi_hz ? `${fmtHz(t.band_lo_hz)} – ${fmtHz(t.band_hi_hz)}` : "not stored";
  const dimsStr = sum.dims ? dimStr(sum.dims) : "–";

  // G1 provenance strip (plan §7, re-read from the reader's solve_group): the identity baseline
  // (backend + grid) always shows, plus every non-default key the run carries — read-and-show
  // straight from run_detail, tooltip naming solve_group.<key>.
  const prov = runProvenanceGroup(d);
  if (sum.algorithm) delete prov.group.qd_algorithm;       // the badge beside the name already says it
  const provBadges = renderProvenanceBadges(prov.group, "", prov.tips);

  const best = sum.best_hash;
  const facts = [`<span class="mono">${esc(id)}</span>`, sum.brief ? `brief ${esc(sum.brief)}` : "", sum.family ? `${esc(sum.family)} mesh` : "",
    sum.mode ? `${esc(sum.mode)} fidelity` : "", sum.cma_seed != null ? `random seed ${esc(sum.cma_seed)}` : "",
    !sum.source_study ? "" : sum.study_href ? `<a href="${esc(sum.study_href)}">the study that proposed it →</a>` : `study <span class="mono">${esc(sum.source_study)}</span>`].filter(Boolean).join(" · ");

  // Nothing solved: no angle, shape, chart or score to show. One sentence says so instead of a page of empty boxes.
  const unsolved = !(B.freqs || []).length;
  const noHorn = !unsolved ? "" : runIsLive(sum) ? "This run is still working on its first designs. Nothing has solved yet; reload the page in a minute."
    : !sum.n ? "This run stopped before it tried a design, so there is no horn to show."
    : nf === sum.n ? `None of its ${sum.n} designs solved, so there is no horn to show. The reasons are under Failures below.`
    : "The stored response of its best design is not in this runs folder, so it cannot be drawn.";
  ROOT.innerHTML = `
    <div class="stack run-page${unsolved ? " is-unsolved" : ""}">
      <div class="run-head">
        <h2>${esc(sum.name || id)}</h2>
        <span class="run-head-tags">${runModeBadgesHtml(sum, runIsLive(sum))}</span>
        <div id="fav-slot" class="fav-slot"></div>
        <p class="run-head-meta">${facts} ${provBadges}</p>
        ${runParentLineHtml(sum).replace(/^<br>/, "")}
      </div>

      <!-- Verdict first: the angle each plane holds, then size and score; the brief's own facts follow -->
      <div class="kpis run-kpis" id="kpi-strip"></div>
      <div class="run-facts" id="run-facts"></div>
      ${noHorn ? `<p class="card run-next" role="note">${noHorn}</p>` : ""}
      ${f11CaveatHtml(d)}

      <!-- Verification card + next step (GUI plan WP4): filled from /api/verify/<id> after paint -->
      <div id="verify-card"></div>

      <!-- View tabs (pages about this run) + the run's actions, kept apart -->
      <div class="run-toolbar">
        <nav class="run-tabs" aria-label="Views of this run">
          <a class="run-tab-link" aria-current="page" href="#/run/${esc(id)}">Overview</a>
          <a class="run-tab-link" href="#/run/${esc(id)}/3d">3D</a>
          ${best ? `<a class="run-tab-link" href="/acoustic-fields.html?run=${encodeURIComponent(id)}&amp;design=${encodeURIComponent(best)}" title="Open the best design from this exact run if its boundary trace was archived">Acoustic field (best)</a>` : ""}
          <a class="run-tab-link" href="#/run/${esc(id)}/balloon" title="The stored directivity balloon in 3D — shape + colour = SPL, isobar rings, radar slicer, freq × angle slice">Balloon</a>
          ${isVerify ? "" : `<a class="run-tab-link" href="#/run/${esc(id)}/evolution">Evolution</a>
          <a class="run-tab-link" href="#/run/${esc(id)}/umap" title="2-D cloud of OK designs in the searchable unit box (UMAP if installed, else PCA); color by param quartiles or total J">Design cloud</a>
          ${d.has_atlas ? `<a class="run-tab-link" href="#/run/${esc(id)}/archive" title="Quality-diversity atlas: objective per descriptor bin (CMA-ME runs only)">QD atlas</a>` : ""}`}
          <a class="run-tab-link" href="#/compare?a=${esc(id)}">Compare…</a>
        </nav>
        <div class="run-actions">
          ${best ? `<a class="btn btn-sm" href="${esc(hornLink(id, best, "improve"))}" title="Prepare a follow-up search that starts from this run's best horn">Improve this horn →</a>
          <a class="btn btn-sm" href="#/hw/new?design=${encodeURIComponent(best)}&run=${encodeURIComponent(id)}"
            title="Use this run's exact best design in a system draft; identity is rechecked there">Use in system →</a>` : ""}
          <span id="report-slot">${sum.has_report
            ? `<a class="btn btn-sm" href="/runs/${esc(id)}/report.html" target="_blank" rel="noopener">Full report ↗</a>`
            : `<button id="btn-gen-report" class="btn-sm" title="Builds the detailed HTML report (about 30 s)">Make full report</button>`}</span>
          <button id="btn-step" class="primary btn-sm" title="Writes closed STEP solids (mm) of the 3 best designs for CAD or 3D printing">Export STEP (top 3)</button>
        </div>
      </div>
      <div id="run-files" class="run-files"></div>

      <!-- The horn: its shape beside its isobars. A runs folder copied without its meshes has no shape to draw:
           say so in one line and give the maps the width. -->
      ${best && !B.profile?.h ? `<p class="muted run-noshape" role="note">The mesh of this horn is not in this runs folder, so its shape cannot be drawn. Everything below is its stored solve.</p>` : ""}
      <div class="run-top${best && !B.profile?.h ? " no-shape" : ""}">
        <div class="fig run-shape">
          <div class="fig-head"><h3>Shape</h3><span class="cap" id="inline3d-note" role="status"></span>
            <label class="evo-opt"><input type="checkbox" id="inline3d-shadows"> shadows</label><a href="#/run/${esc(id)}/3d">Full 3D view →</a></div>
          <div id="inline-3d" data-v3d class="run-3d-box" title="Drag to orbit, scroll to zoom, right-drag to pan"><div class="view3d-fallback">Loading 3D…</div></div>
          <svg id="c-prof"></svg>
          <div class="legend" title="Full horizontal and vertical cuts through the solved mesh, same mm scale, throat at the bottom; outer shell and rear included">
            <span><i style="color:var(--best)"></i>best, cut through the wall</span>
            <span><i style="color:var(--seed)" class="dash"></i>start</span>
          </div>
        </div>
        <div class="fig run-iso">
          <div class="fig-head"><h3>${tip("polar", "Directivity (isobars)")}</h3>
            <div class="run-iso-opts">
              ${S.polar_h ? `<label class="evo-opt"><input type="checkbox" id="iso-start"> starting design too</label>` : ""}
              <div class="seg-toggle" role="group" aria-label="Directivity view">
                <button type="button" data-isoview="rect" aria-pressed="true">Rectangular</button>
                <button type="button" data-isoview="globe" aria-pressed="false">Globe</button>
                <button type="button" data-isoview="globe360" aria-pressed="false">Full globe</button>
              </div></div></div>
          <div class="maps iso-maps" id="polar-maps"></div>
          <details class="cap-more"><summary>How to read these maps</summary><div id="polar-legend"></div>
          <div class="cap" id="cap-polar">Level relative to on-axis at 2 m, in 3 dB colour bands (thin lines every 3 dB; the heavier line is the −6 dB beamwidth edge). A good design keeps its −6 dB edge on the coverage-target guides. Hover for values. Interpolated between the ${((d.best || {}).freqs || []).length} solved frequencies (screen fidelity), ticked below the frequency axis. Globe view: the cut data wrapped into a half-circle (front at the bottom, frequency rising outward from the centre). Full globe: the stored balloon sampled right around the circle (front at the bottom, ±180° at the top) — no extra solves, just a different slice of the same data. Axis spans the brief band; the colour map is drawn only across the solved frequencies. The 45° diagonal is sampled from the stored balloon (positive toward +X/+Y, negative toward −X/−Y); it is diagnostic, with no H/V target guides. Angular interpolation cannot recover unsampled lobes.</div></details>
        </div>
      </div>

      <!-- What else the search found: filled from /api/run/<id>/designs after paint -->
      <div class="fig run-others" id="run-others"${sum.n_ok > 1 ? "" : " hidden"}>
        <div class="fig-head"><h3>${isVerify ? "Designs in this run" : "Different horns in this run"}</h3>
          <a href="#/explorer?${esc(String(new URLSearchParams({ run: id, sort: "home_fit_deg", one_per: "kind" })))}">Filter and compare them in Explorer →</a></div>
        <div id="run-designs"><p class="muted">Reading this run's designs…</p></div>
        <div class="cap" id="run-designs-note"></div>
      </div>

      <!-- Response charts, in the C11 order: beamwidth H/V → DI → on-axis → impedance → off-axis -->
      <div class="fig-head run-curves-head"><h3>Response of the best design</h3>
        ${S.bw_h ? `<label class="evo-opt"><input type="checkbox" id="show-start" checked> show starting design</label>` : ""}</div>
      <div class="grid2">
        <div class="fig">
          <h3>${tip("bw", "Beamwidth (−6 dB)")} — horizontal</h3>
          <p class="fig-lead" id="lead-bwh"></p>
          <div class="legend" id="leg-bwh"></div>
          <svg id="c-bwh"></svg>
          <details class="cap-more"><summary>How to read this</summary><div class="cap" id="cap-bwh">Total angle between the −6 dB points. Panel: the brief band. Dashed marker: the scoring floor f0. Shaded band: target ±10 %. Dotted line: target. Markers at solved frequencies.</div></details>
        </div>
        <div class="fig">
          <h3>${tip("bw", "Beamwidth (−6 dB)")} — vertical</h3>
          <p class="fig-lead" id="lead-bwv"></p>
          <div class="legend" id="leg-bwv"></div>
          <svg id="c-bwv"></svg>
          <details class="cap-more"><summary>How to read this</summary><div class="cap" id="cap-bwv">Total angle between the −6 dB points. Shaded band: target ±10 %. Dotted line: target. Markers at solved frequencies.</div></details>
        </div>
      </div>

      <div class="run-curves">
        <div class="fig">
          <h3>${tip("di_db", "Directivity index")} vs target</h3>
          <div class="cap" id="cap-di"></div>
          <svg id="c-di"></svg>
        </div>
        <div class="fig">
          <h3>${tip("on_axis", "On-axis response")} (mean removed)</h3>
          <div class="cap">Relative level at 2 m, not calibrated SPL. Hatched: not scored.</div>
          <svg id="c-axis"></svg>
        </div>
        <div class="fig">
          <h3>${tip("z_re", "Throat impedance")}</h3>
          <div class="cap">Solid: resistance, near 1 ρc loads the driver well, below 0.7 poorly. Dashed: reactance, + is mass-like.</div>
          <svg id="c-zre"></svg>
        </div>
        <!-- Off-axis response family (C13) -->
        <div class="fig">
          <h3>Off-axis responses — horizontal (normalised)</h3>
          <div id="c-offaxis-legend" class="legend"></div>
          <svg id="c-offaxis"></svg>
        </div>
      </div>

      ${isVerify ? "" : `<!-- Search history -->
      <div class="fig-head run-curves-head"><h3>How the search went</h3></div>`}
      <div class="run-search">
        ${isVerify ? "" : `<div class="fig">
          <h3>${tip("J", "Score")}: what costs points</h3>
          <p class="fig-lead" id="terms-lead"></p>
          <div id="c-terms"></div>
          <div class="cap" id="c-terms-sum"></div>
        </div>
        <div class="fig"><h3>Convergence</h3>
          <div class="cap" id="conv-cap">Every eval (dots) and running best (line); dashed: the starting design. Below the axis: evals above the range (▲) and failures (×).</div>
          <svg id="c-conv"></svg>
          <div class="cap" id="conv-cap2"></div>
        </div>`}
        <div class="fig"${isVerify && !(d.sens || []).length ? " hidden" : ""}>
          <h3>${tip("knob", "Shape parameters")}</h3>
          <div class="cap">Most influential first. ${tip("rho", "Influence")} is a rank correlation with the score: a negative number means larger values scored better.</div>
          <div id="sens-table"></div>
        </div>
      </div>

      <!-- Reference, not the result: opened on demand -->
      ${isVerify ? "" : `<details class="fig run-more" id="run-internals"><summary><b>Optimizer internals</b> <span class="muted" id="run-internals-note"></span></summary>
      <!-- Search dynamics (H5): CMA internals from cma/*.dat; hidden when absent -->
      <div id="cma-dynamics-block" style="display:none">
        <h3>${tip("cma_cov", "Search dynamics")}</h3>
        <div class="cap">σ shrinking = the search is narrowing in; axis ratio growing = some knobs matter much more than others; a flat σ late = still exploring.</div>
        <div class="grid2" style="gap:8px">
          <div><div class="cap" style="font-weight:600">Step size σ (log)</div><svg id="c-dyn-sigma"></svg></div>
          <div><div class="cap" style="font-weight:600">Axis ratio (log)</div><svg id="c-dyn-axratio"></svg></div>
        </div>
        <div style="margin-top:8px"><div class="cap" style="font-weight:600">Per-parameter σ (normalised to bound width)</div><div class="cap" style="font-size:0.74rem">Bar = final σ; band = min–max over generations. Shared σ scale; params with no data are labelled.</div><svg id="c-dyn-stddev" style="width:100%"></svg></div>
      </div>
      ${isVerify ? "" : `<!-- CMA covariance (search distribution; absent on older runs) -->
      <div id="cma-cov-block" style="display:none">
        <h3>${tip("cma_cov", "CMA covariance")}</h3>
        <div class="cap" id="cma-cov-cap">Unit-box search scales from the final ES. Large ${tip("cma_std", "σ√Cᵢᵢ")} ⇒ still exploring that knob; eigenvectors are coupled J-directions, not acoustic Sobol indices.</div>
        <div class="tbl-wrap"><table id="cma-cov-table"></table></div>
        <div id="cma-eig-wrap" class="stack" style="gap:8px;margin-top:10px"></div>
        <div id="pin-plan-wrap" style="display:none;margin-top:14px">
          <h3 style="margin:0 0 6px">${tip("pin_plan", "Pin plan")}</h3>
          <div class="cap">Recommendations from CMA scales + Spearman guard. Does not change the config — run <code>hornlab-search pin-plan --run ${esc(sum.id || id)}</code> to write <code>PIN_PLAN.md</code> / a patched YAML.</div>
          <div class="tbl-wrap"><table id="pin-plan-table"></table></div>
        </div>
      </div>`}
      </details>`}

      ${d.verify?.rows?.length ? `<details class="run-more run-more-plain"><summary class="card"><b>Verify re-solves in this folder</b> <span class="muted">${d.verify.rows.length} rows, by solver backend</span></summary>${verifyBlockHtml(d.verify)}</details>` : ""}

      <!-- Setup & controls: how this run was configured, and continuing it — reference, not the result -->
      <details class="card run-setup" id="run-setup"${unsolved ? " open" : ""}>
        <summary><b>Run setup &amp; controls</b> <span class="muted">— ${isVerify ? "" : "continue this run, "}seed derivation, restart schedule, failures, command</span></summary>
        <div class="stack" style="gap:16px;margin-top:12px">
      ${restartScheduleHtml(d, id)}

      ${seedDerivationHtml(d.feasibility, d.objective, d.seed_policy)}

      ${isVerify ? "" : continueRunCardHtml(d, sum)}
          <div class="stack" style="gap:6px"><h3>${tip("failures", "Failures")}</h3><div class="pill-row">${failurePills(sum.failures)}</div></div>
          ${d.command ? `<div class="stack" style="gap:6px"><h3>Command</h3><div class="log-tail" style="max-height:60px">${esc(d.command)}</div></div>` : ""}
        </div>
      </details>

      <!-- Gate audit: last, it can list hundreds of designs (see gateAuditSplit) -->
      ${gateAuditHtml(d.gate_audit)}
    </div>`;

  wireScrollHints(ROOT);   // gate-audit tables: reveal the scroll hint when clipped
  if (best) wireFavoriteStar(id, best, ROOT);   // owner star toggle (docs/favorites/FAVORITES.yaml)

  // KPI strip: what the best horn does, then what was asked of it and how the search ran.
  // Name the fidelity on every score: a screen "best" is not a verified best (GUI plan G12/F6).
  const tierWord = (sum.mode || d.mode) === "verify" ? "verify" : "screen";
  const inSmall = html => `<small style="font-family:var(--f-mono);font-size:0.6rem;color:var(--muted)">${html}</small>`;
  const kpiHtml = ([k, v, cls, key]) => `<div class="kpi${key ? " kpi-key" : ""}"><span>${k}</span><b${cls ? ` class="${cls}"` : ""}>${v}</b></div>`;
  const lead = [
    [`${tip("dims", "Size")} ${inSmall("W×H×D mm")}`, sum.dims ? esc(dimsStr.replaceAll(" mm", "")) : "–"],
    [`${tip("J", tierWord === "verify" ? "Verified score" : "Screen score")} ${inSmall(esc(jVersionLabel(d)))}`, fmt(sum.best_j), "", "key"],
    ...(isVerify ? [] : [
      ["Change vs start", ch, ch.endsWith("better") ? "good" : "", "key"],
      [`${tip("J", "Start score")} ${inSmall(esc(jVersionLabel(d)))}`, fmt(sum.seed_j && sum.seed_j < 900 ? sum.seed_j : null)],
    ]),
  ].map(kpiHtml);
  const kpis = [
    [`${tip("bw", "Coverage target")}`, coverTarget],
    [`${tip("band", "Band")}`, bandStr],
    ...(isVerify ? [] : [
      [`${tip("budget", "Budget used")}`, budgetKpi(sum.n, sum.budget, d.command).text, budgetKpi(sum.n, sum.budget, d.command).cls],
    ]),
    [`${tip("failures", "Failures")}`, sum.n ? `${nf} (${failPct}%)` : "none"],
    [`${tip("pinned", "At limit")}`, !(d.sens || []).length ? "not stored" : pinnedSens.length ? `${pinnedSens.length} of ${(d.sens || []).length} parameters` : "none", pinnedSens.length ? "bad" : ""],
  ].map(kpiHtml);
  kpis.splice(2, 0, f0KpiHtml(t));          // right after Band; "" when the brief carries no f0
  {
    const card = document.getElementById("verify-card"), here = currentRoot();
    if (card) api(`/api/verify/${encodeURIComponent(id)}`)
      .then(rep => { if (here === currentRoot() && card.isConnected) card.innerHTML = verificationCardHtml(rep, id); })
      .catch(() => {});   // an older server without /api/verify: the card stays absent
  }

  const F = S.freqs || B.freqs || [];
  const band = t.band_lo_hz && t.band_hi_hz ? [t.band_lo_hz, t.band_hi_hz] : null;      // no stored brief: no band is shaded
  const xlim = freqAxisLimits(band, F);            // full brief band, unioned with the solved grid
  const f0 = Number(t.f0_hz);
  const f0Finite = isFinite(f0) && f0 > 0 ? f0 : null;

  // One convention on every chart: best teal, start amber; markers at solved frequencies; fixed ranges.
  // The shared "show starting design" toggle (C5/C6) gates all start/seed series.
  const showStartBox = document.getElementById("show-start");
  function showStart() { return !showStartBox || showStartBox.checked; }
  if (showStartBox) showStartBox.onchange = () => redrawCharts();
  document.getElementById("iso-start")?.addEventListener("change", () => drawIsobars());

  // Build a standard vlines array: f0 marker line
  const f0vline = f0Finite ? [{ x: f0Finite, color: css("--warn"), dash: true, label: "f0 " + fmtHz(f0Finite) }] : [];

  // Per-chart helper: n solved frequencies chip for caption
  const freqChip = F.length ? ` ${F.length} solved freq${F.length !== 1 ? "s" : ""}.` : "";

  // C10: unscored hatch region (below f0, the unscored prefix)
  const unscored = f0Finite ? [{ x0: xlim[0], x1: f0Finite, label: "not scored" }] : [];

  // ── P0 scoring truth (2026-11-16) ─────────────────────────────────────────────────────────────
  // The run's immutable config implies a per-plane scored window, target status, DI level/slope
  // scoring and the v7 8 kHz floor. Every helper below is OPTIONAL: an older run without the
  // additive payloads (scoring_view / score_window / di_slope_scored) renders EXACTLY as today.
  const sv = d.scoring_view || null;
  const svCov = sv && sv.coverage ? sv.coverage : null;
  const svDi = sv && sv.di ? sv.di : null;
  const svFloor = sv && sv.bw8k_floor ? sv.bw8k_floor : null;
  const svNotes = sv && sv.notes ? sv.notes : null;
  const wideBelow = svCov ? svCov.below_mode : null;
  // The scored lower onset per plane: best design's design-specific window wins, then the start's,
  // then the run-level scoring_view coverage. Null keeps today's full-width behaviour.
  function scoreLoFor(plane) {
    const key = plane === "v" ? "v_lo_hz" : "h_lo_hz";
    const bsw = B.score_window || {}, ssw = S.score_window || {};
    const v = (bsw[key] != null ? bsw[key] : (ssw[key] != null ? ssw[key] : (svCov ? svCov[key] : null)));
    return (typeof v === "number" && isFinite(v) && v > 0) ? v : null;
  }
  // Scored-range target line (a two-point polyline on log-x is exact); null when the onset is
  // unknown so the caller keeps the historical horizontal reference line.
  function scoredTargetRef(scoreLo, tgtDeg, label) {
    if (scoreLo == null || tgtDeg == null) return null;
    return { pts: [[scoreLo, tgtDeg], [xlim[1], tgtDeg]], label: label };
  }
  // Mean measured DI over the scored band — the declared display-only intercept of the slope guide.
  function meanDiScored(lo) {
    const src = (B.di && B.di.some(v => v != null)) ? B.di : (S.di || []);
    const pairs = F.map((f, i) => [f, src[i]]).filter(([f, v]) => v != null && isFinite(v) && (lo == null || f >= lo));
    if (!pairs.length) return null;
    return pairs.reduce((a, [, v]) => a + v, 0) / pairs.length;
  }

  // The band this brief scores one plane over: its corridor's first scored frequency, else the plane's onset.
  function scoredFrom(plane) {
    const pref = sv && sv.profile ? sv.profile[plane + "_pref"] : null, first = Array.isArray(pref) ? pref.findIndex(v => v != null) : -1;
    return first >= 0 ? sv.profile.freqs_hz[first] : scoreLoFor(plane) ?? t.band_lo_hz ?? null;
  }
  // Without a stored brief there is only the reading every page shares, so it is that number and not a second one.
  function heldBy(plane) {
    const from = scoredFrom(plane), hold = sum.hold || {}, to = t.band_hi_hz || HOLD_TO_HZ;      // a verify solve runs past the scored band
    return from == null && hold[plane + "_deg"] != null
      ? { deg: hold[plane + "_deg"], wobble: hold[plane + "_wobble"], from: plane === "h" ? 900 : 1600, to: 8000, gaps: 0 }
      : scoredHold(F, B["bw_" + plane], from ?? HOLD_FROM_HZ[plane], to);
  }
  const held = { h: heldBy("h"), v: heldBy("v") };
  const askedWindow = runWindow(sv && sv.profile);
  document.getElementById("kpi-strip").innerHTML = holdTilesHtml(sum.hold, held, askedWindow) + lead.join("");
  document.getElementById("run-facts").innerHTML = kpis.filter(Boolean).join("");
  {
    const here = currentRoot(), box = document.getElementById("run-designs"), note = document.getElementById("run-designs-note");
    const favs = api("/api/favorites").catch(() => ({}));       // the star is a mark on a row, never a reason to hide the list
    api(`/api/run/${encodeURIComponent(id)}/designs?limit=8`).then(async rep => {
      const starred = (await favs).by_hash || {};
      if (here !== currentRoot() || !box.isConnected) return;
      box.innerHTML = runDesignsHtml(rep, { runId: id, bestHash: best, starred, window: askedWindow });
      note.innerHTML = runDesignsNote(rep, askedWindow);
      box.addEventListener("click", ev => {
        const row = ev.target.closest("tr[data-href]");
        if (row && !ev.target.closest("a") && !String(getSelection())) location.hash = row.dataset.href;
      });
      wireBeamHover(box);
    }).catch(e => { if (box.isConnected) box.innerHTML = `<p class="muted">This run's designs could not be read: ${esc(e.message)}</p>`; });
  }

  // C7 helpers: yticks for fixed axes
  function bwTicks(lo, hi, major) { const t = []; for (let v = lo; v <= hi + 1e-9; v += major) t.push(+v.toFixed(4)); return t; }

  // ── Isobars (Boundary Lab style): best design H and V; start on request ───────────────────────
  function drawIsobars() {
    const mapsEl = document.getElementById("polar-maps");
    if (!mapsEl) return;
    mapsEl.innerHTML = "";
    const withStart = !!(S.polar_h && document.getElementById("iso-start")?.checked);
    const profile = sv && sv.profile ? sv.profile : null;
    // v9 corridor edge spirals from the SAME per-plane arrays, converted to half-angles (/2)
    // exactly like the scored ±half target. Null (below-onset) samples are dropped.
    const corridorEdgeCurvesFor = plane => {
      if (!profile || !Array.isArray(profile.freqs_hz)) return null;
      const k = plane === "v" ? "v" : "h";
      const halfCurve = arr => {
        if (!Array.isArray(arr)) return null;
        const out = [];
        profile.freqs_hz.forEach((f, i) => {
          const v = arr[i];
          if (v == null || !isFinite(v)) return;
          out.push([f, v / 2]);
        });
        return out.length >= 2 ? out : null;
      };
      const out = {
        pref_plus: halfCurve(profile[k + "_pref"]),
        pref_minus: halfCurve(profile[k + "_pref"]),   // same centre magnitudes; charts negates
        min_plus: halfCurve(profile[k + "_min"]),
        max_plus: halfCurve(profile[k + "_max"]),
      };
      return (out.pref_plus || out.min_plus || out.max_plus) ? out : null;
    };
    // what each line on the maps means; every map carries its own colour bar
    const legEl = document.getElementById("polar-legend");
    const anyOver = [B.polar_h, B.polar_v, B.polar_d45, withStart ? S.polar_h : null, withStart ? S.polar_v : null, withStart ? S.polar_d45 : null]
      .some(r => Array.isArray(r) && r.some(row => Array.isArray(row) && row.some(v => v != null && v > 1)));
    if (legEl) legEl.innerHTML = isobarLegendHtml({ target: !!(t.coverage_h_deg || t.coverage_v_deg), f0: !!f0Finite, over: anyOver, below: wideBelow, floor: !!svFloor, illustrative: false,
      corridor: !!profile, preferred: !!profile });
    // Truthful isobar caption (additive; absent payload = byte-identical old caption).
    const capPolar = document.getElementById("cap-polar");
    if (sv && capPolar && !capPolar.dataset.scoringNote) {
      capPolar.innerHTML += " White dashes: scored coverage target, drawn from the scoring floor only. Amber f0 line marks the mask boundary.";
      capPolar.dataset.scoringNote = "1";
    }
    const plots = [["Best design · horizontal", B.polar_h, B], ["Best design · vertical", B.polar_v, B], ["Best design · 45° diagonal", B.polar_d45, B, true]];
    if (withStart) plots.push(["Starting design · horizontal", S.polar_h, S], ["Starting design · vertical", S.polar_v, S], ["Starting design · 45° diagonal", S.polar_d45, S, true]);
    // view: rectangular map (frequency x angle), half globe (cut data) or full globe (balloon data)
    let view = "rect";
    try { const v = localStorage.getItem("hl.isoView"); view = (v === "globe" || v === "globe360") ? v : "rect"; } catch (_) { /* storage blocked */ }
    document.querySelectorAll("[data-isoview]").forEach(b => {
      b.setAttribute("aria-pressed", String(b.dataset.isoview === view));
      b.onclick = () => { try { localStorage.setItem("hl.isoView", b.dataset.isoview); } catch (_) { /* ignore */ } drawIsobars(); };
    });
    mapsEl.classList.toggle("iso-globes", view !== "rect");
    const mapH = mapsEl.clientWidth > 1250 ? 480 : 320;      // beside the shape panel on a wide screen: as tall as it is
    if (!B.polar_h && !B.polar_v) {
      mapsEl.innerHTML = `<p class="muted">The polar response of this design is not in this runs folder, so its maps cannot be drawn. The beamwidth curves below come from its stored metrics.</p>`;
      return;
    }
    for (const [lbl, rows, D2, diagonal = false] of plots) {
      const vert = /vertical/.test(lbl);
      const angles = diagonal ? D2.angles_d45 : D2.angles;
      if (diagonal && (!rows || !angles || (view === "globe360" && !D2.polar_d45_360))) {
        const note = document.createElement("div");
        note.className = "cap";
        note.textContent = lbl + ": unavailable (no usable stored balloon).";
        mapsEl.appendChild(note);
        continue;
      }
      // Scored-coverage onset per plane + the v7 floor rays (both optional, both default-off).
      const tgtLoHz = diagonal ? null : scoreLoFor(vert ? "v" : "h");
      const floorRays = !diagonal && svFloor ? { h_deg: svFloor.floor_h_deg, v_deg: svFloor.floor_v_deg } : null;
      const corridorEdgeCurves = diagonal ? null : corridorEdgeCurvesFor(vert ? "v" : "h");
      if (view === "globe360") {
        // full circle needs the stored balloon; older runs without one simply skip this view
        const r360 = diagonal ? D2.polar_d45_360 : (vert ? D2.polar_v360 : D2.polar_h360);
        if (!r360 || !D2.angles360) continue;
        const svgEl = document.createElementNS(NS, "svg"); svgEl.setAttribute("class", "polar");
        svgEl.setAttribute("role", "img"); svgEl.setAttribute("aria-label", lbl + " full globe plot");
        mapsEl.appendChild(svgEl);
        const tgt = diagonal ? null : (vert ? t.coverage_v_deg : t.coverage_h_deg);
        requestAnimationFrame(() => globePlot(svgEl, r360, D2.angles360, D2.freqs || F, { title: lbl, H: 360, f0: f0Finite, target: tgt, targetLoHz: tgtLoHz, belowMode: wideBelow, illustrativeCurve: null, floorRays: floorRays, corridorEdgeCurves }));
        continue;
      }
      if (!rows) continue;
      const svgEl = document.createElementNS(NS, "svg"); svgEl.setAttribute("class", "polar");
      svgEl.setAttribute("role", "img"); svgEl.setAttribute("aria-label", lbl + (view === "globe" ? " globe plot" : " isobar plot"));
      mapsEl.appendChild(svgEl);
      const tgt = diagonal ? null : (vert ? t.coverage_v_deg : t.coverage_h_deg);
      if (view === "globe") {
        requestAnimationFrame(() => globePlot(svgEl, rows, angles || [], D2.freqs || F, { title: lbl, H: 320, f0: f0Finite, target: tgt, targetLoHz: tgtLoHz, belowMode: wideBelow, illustrativeCurve: null, floorRays: floorRays, corridorEdgeCurves }));
      } else if (corridorEdgeCurves) {
        // v9 profile run: add the scored corridor spirals; the legacy call below stays byte-identical.
        requestAnimationFrame(() => isobarMap(svgEl, rows, angles || [], D2.freqs || F, { title: lbl, H: mapH, xlim, f0: f0Finite, target: tgt, targetLoHz: tgtLoHz, belowMode: wideBelow, illustrativeCurve: null, floorRays: floorRays, corridorEdgeCurves }));
      } else {
        requestAnimationFrame(() => isobarMap(svgEl, rows, angles || [], D2.freqs || F, { title: lbl, H: mapH, xlim, f0: f0Finite, target: tgt, targetLoHz: tgtLoHz, belowMode: wideBelow, illustrativeCurve: null, floorRays: floorRays }));
      }
    }
  }

  // ── Beamwidth H/V small multiples (C6) ──────────────────────────────────────────────────────
  function drawBwCharts() {
    // Owner goal: the horn must hold ONE constant angle. Say whether this brief scores that, and how steady the best is.
    const steady = !!(d.objective && d.objective.constancy);
    // The sentence above each chart, over the band this brief scores (the tiles at the top use one fixed band).
    function leadHtml(plane) {
      const x = held[plane], w = askedWindow && askedWindow[plane];
      if (!x) return B.bw_h ? `Too few solved points in the scored band to say what angle it holds.` : "";
      const miss = windowMiss(plane, x.deg, askedWindow);
      return `Averages <b>${x.deg.toFixed(0)}°</b> and wobbles <b>±${x.wobble.toFixed(1)}°</b> from ${fmtHz(x.from)} to ${fmtHz(x.to)}`
        + (w ? `; this brief allows ${w[0]}–${w[1]}°${miss ? `, so it sits <b>${miss}</b>` : ""}` : "")
        + (x.gaps ? ` (${x.gaps} solved point${x.gaps === 1 ? "" : "s"} there had no measurable width)` : "") + ".";
    }
    const th = t.coverage_h_deg, tv = t.coverage_v_deg;
    // Caption text: the historical wording for runs without the additive payload; the truthful
    // scored-target wording (P0) whenever scoring_view is present.  Old runs render unchanged.
    function bwCaption(plane, tgtDeg, scoreLo) {
      if (!sv) {
        return plane === "h"
          ? "Total angle between the −6 dB points. Panel: the brief band. Dashed marker: the scoring floor f0. Shaded band: target ±10 %. Dotted line: target. Markers at solved frequencies."
          : "Total angle between the −6 dB points. Shaded band: target ±10 %. Dotted line: target. Markers at solved frequencies.";
      }
      const parts = ["Total angle between the −6 dB points."];
      if (plane === "h") parts.push("Panel: the brief band. Dashed marker: the scoring floor f0.");
      const profileCaption = sv && sv.profile;
      if (profileCaption) {
        // v9: the corridor IS the scored region; the ±10 % guide is not drawn at all.
        parts.push(steady ? "Shaded: allowed angles. The horn must hold one constant angle in there; wobble costs points even inside it."
                          : "Shaded: the scored corridor. OLD RULE: this brief has no steadiness term, so beam width can wander inside the corridor without a coverage penalty.");
      } else if (tgtDeg != null) {
        parts.push("Dotted line: scored coverage target (constant; drawn only where cov scores). Shaded ±10%: visual guide, NOT the scoring tolerance.");
      }
      if (tgtDeg != null && scoreLo != null) {
        if (wideBelow === "one_sided") parts.push("wide free below f0 (one-sided).");
        else if (wideBelow === "mask") parts.push("Below f0: masked (unscored).");
      }
      const ratio = svCov ? svCov.narrow_ratio : null;
      if (ratio != null && ratio !== 1) parts.push(`Narrow side ×${ratio}.`);
      if (svNotes && svNotes.illustrative_corridor) parts.push("Hypothetical narrowing corridor (if shown) is display-only and may violate the 8 kHz floor.");
      parts.push("Markers at solved frequencies.");
      return parts.join(" ");
    }
    function drawOneBw(svgId, key, tgtDeg, label, plane) {
      const svg = document.getElementById(svgId);
      if (!svg) return;
      // Owner request: the H/V beamwidth plots were too short — 2.5x the chart() default (240).
      const BW_CHART_H = 600;
      const dataSets = [...(B[key] || []), ...(S[key] || [])].filter(v => v != null);
      const profile = sv && sv.profile ? sv.profile : null;
      if (!dataSets.length && !tgtDeg && !profile) return;
      // Scored-range truth: the target + its ±10% guide only where cov actually scores.
      const scoreLo = scoreLoFor(plane);
      const floorDeg = svFloor ? (plane === "v" ? svFloor.floor_v_deg : svFloor.floor_h_deg) : null;
      const refLines = [], area = [];
      let fill = [], corridorBand = null;
      const profileVals = [];
      if (profile && Array.isArray(profile.freqs_hz)
          && Array.isArray(profile[plane === "v" ? "v_pref" : "h_pref"])) {
        // v9 corridor display: geometry is the scorer's OWN arrays on the shared 32-point grid.
        // Null entries below this plane's onset are skipped entirely, so band and edges span the
        // scored onset..band_hi range exactly as the scorer does.
        const pFreqs = profile.freqs_hz;
        const pPref = profile[plane === "v" ? "v_pref" : "h_pref"];
        const pMin = profile[plane === "v" ? "v_min" : "h_min"];
        const pMax = profile[plane === "v" ? "v_max" : "h_max"];
        const top = [], bottom = [];
        const pushRef = (arr, refLabel, extra) => {
          if (!Array.isArray(arr)) return;
          const pts = [];
          pFreqs.forEach((f, i) => {
            const v = arr[i];
            if (v == null || !isFinite(v)) return;
            pts.push([f, v]);
            profileVals.push(v);
          });
          if (pts.length >= 2) refLines.push({ pts, label: refLabel, ...extra });
        };
        pFreqs.forEach((f, i) => {
          const mn = pMin ? pMin[i] : null;
          const mx = pMax ? pMax[i] : null;
          const pf = pPref ? pPref[i] : null;
          const topV = (mx != null && isFinite(mx)) ? mx : pf;   // target mode: max is null
          if (mn == null || !isFinite(mn) || topV == null || !isFinite(topV)) return;   // unscored
          top.push([f, topV]);
          bottom.push([f, mn]);
        });
        if (top.length >= 2) corridorBand = { top, bottom, color: css("--best"), opacity: 0.10 };
        pushRef(pMax, "corridor max", { dash: "4 3" });     // scored upper edge
        pushRef(pMin, "corridor min", { dash: "4 3" });     // scored lower edge
        pushRef(pPref, steady ? "target centre" : "old rule: no cost inside", { style: "preferred" });
        // Explicit v9 HF floor: its own weighted term, always labelled with its weight.
        const hf = d.objective && d.objective.hf_floor ? d.objective.hf_floor : null;
        if (hf) {
          const fdv = plane === "v" ? Number(hf.v_deg) : Number(hf.h_deg);
          if (isFinite(fdv)) {
            refLines.push({ y: fdv, label: `hf floor ${fdv}° (w ${hf.weight})` });
            profileVals.push(fdv);
          }
        }
      } else if (tgtDeg != null) {
        // Legacy (non-profile) path: unchanged scored-range target + the ±10 % visual guide.
        const poly = scoredTargetRef(scoreLo, tgtDeg, label + " " + tgtDeg + "°");
        if (poly) {
          refLines.push(poly);
          area.push({ top: [[scoreLo, tgtDeg * 1.1], [xlim[1], tgtDeg * 1.1]],
                      bottom: [[scoreLo, tgtDeg * 0.9], [xlim[1], tgtDeg * 0.9]],
                      color: css("--best"), opacity: 0.10 });
          if (wideBelow === "one_sided") {
            // Allowed widening below the onset: everything above the flat target is free.
            area.push({ top: [[xlim[0], 180], [scoreLo, 180]],
                        bottom: [[xlim[0], tgtDeg], [scoreLo, tgtDeg]],
                        color: css("--best"), opacity: 0.08 });
          }
          // "mask" draws nothing left of scoreLo — the unscored hatch already covers that span.
        } else {
          fill = [{ y0: tgtDeg * 0.9, y1: tgtDeg * 1.1, color: css("--best"), opacity: 0.10 }];
          refLines.push({ y: tgtDeg, label: label + " " + tgtDeg + "°" });
        }
      }
      if (floorDeg != null && !profile) refLines.push({ y: floorDeg, label: "8k floor " + floorDeg + "°" });
      const allVals = [...dataSets, tgtDeg, floorDeg, ...profileVals].filter(v => v != null);
      const spec = { ...AXES.beamwidth };
      const range = fixedRange(spec, allVals);
      const ticks = bwTicks(range.lo, range.hi, spec.major);
      const yMinorBw = bwTicks(range.lo, range.hi, spec.minor || 15);
      const seriesList = [
        ...(showStart() && S[key] ? [{ pts: F.map((f, i) => [f, S[key][i] ?? null]), color: css("--seed"), w: 1.7, name: "start" }] : []),
        ...(B[key] ? [{ pts: F.map((f, i) => [f, B[key][i] ?? null]), color: css("--best"), w: 2.2, name: "best" }] : []),
      ];
      // Its own average as one level line: the eye sees the wobble as the distance from it.
      const own = held[plane];
      if (own && B[key]) seriesList.push({ pts: [[own.from, own.deg], [own.to, own.deg]], color: css("--best"), w: 1, dash: true, markers: false, hover: false });
      document.getElementById(plane === "h" ? "lead-bwh" : "lead-bwv").innerHTML = leadHtml(plane);
      document.getElementById(plane === "h" ? "leg-bwh" : "leg-bwv").innerHTML = `<span><i style="color:var(--best)"></i>best</span>`
        + (own ? `<span><i style="color:var(--best)" class="dash"></i>its own average, ${own.deg.toFixed(0)}°</span>` : "")
        + (showStart() && S[key] ? `<span><i style="color:var(--seed)"></i>start</span>` : "");
      chart(svg, {
        xlog: true, xlim, ylim: [range.lo, range.hi], fill, area, corridorBand,
        yticks: ticks, yMinor: yMinorBw, xlabel: "Hz", ylabel: "deg", band, refLines,
        vlines: f0Finite ? [{ x: f0Finite, color: css("--warn"), dash: true, label: "f0 " + fmtHz(f0Finite) }] : [],
        series: seriesList, markers: true, unscored,
        ariaLabel: "Beamwidth −6 dB " + label,
        H: BW_CHART_H,
      });
      const capEl = document.getElementById(plane === "h" ? "cap-bwh" : "cap-bwv");
      if (capEl) capEl.innerHTML = bwCaption(plane, tgtDeg, scoreLo) + (svFloor ? ` narrow-only 8 kHz floor ${svFloor.floor_h_deg}° × ${svFloor.floor_v_deg}° (pen ${fmt(svFloor.penalty_raw, 2)}).` : "");
    }
    drawOneBw("c-bwh", "bw_h", th, "target H", "h");
    drawOneBw("c-bwv", "bw_v", tv, "target V", "v");
  }

  // ── DI vs target (C3: fixed 0..15 dB) ───────────────────────────────────────────────────────
  function drawDiChart() {
    const svg = document.getElementById("c-di");
    if (!svg || !F.length || (!S.di && !B.di)) return;
    const dit = t.di_target_db ?? (t.coverage_h_deg && t.coverage_v_deg ? diFromCuts(t.coverage_h_deg, t.coverage_v_deg) : null);
    const allDi = [...(S.di || []), ...(B.di || []), ...(svDi ? [] : [dit])].filter(v => v != null);
    // DI level line ONLY when that term is scored; the level is otherwise not a scored anchor.
    const refLines = [];
    if (svDi) {
      if (svDi.level_scored && svDi.level_db != null) {
        refLines.push({ y: svDi.level_db, label: "DI level target " + fmt(svDi.level_db, 2) + " dB" });
      }
    } else if (dit != null) {
      refLines.push({ y: dit, label: "DI target" });
    }
    // Slope guide: the slope IS scored, the intercept is NOT (translation-invariant).  The guide is
    // anchored at the measured mean DI over the scored band and labelled display-only.
    if (svDi && svDi.slope_scored && Number.isFinite(svDi.slope_db_per_dec)) {
      const scoreLo = scoreLoFor("h");
      const mean = scoreLo != null ? meanDiScored(scoreLo) : null;
      if (scoreLo != null && mean != null) {
        const slope = svDi.slope_db_per_dec;
        const endY = mean + slope * (Math.log10(xlim[1]) - Math.log10(scoreLo));
        if (!(slope === 0 && svDi.level_scored && svDi.level_db != null)) {
          refLines.push({ pts: [[scoreLo, mean], [xlim[1], endY]],
                          label: "slope guide " + fmt(slope, 2) + " dB/dec", dash: true });
          allDi.push(endY);
        }
      }
    }
    const spec = { ...AXES.di };
    const range = fixedRange(spec, allDi);
    const ticks = bwTicks(range.lo, range.hi, spec.major);
    chart(svg, {
      xlog: true, xlim, ylim: [range.lo, range.hi],
      yticks: ticks, xlabel: "Hz", ylabel: "dB", band,
      refLines,
      vlines: f0Finite ? [{ x: f0Finite, color: css("--warn"), dash: true, label: "f0 " + fmtHz(f0Finite) }] : [],
      series: [
        ...(showStart() && S.di ? [{ pts: F.map((f, i) => [f, S.di[i] ?? null]), color: css("--seed"), w: 1.7, name: "start" }] : []),
        ...(B.di ? [{ pts: F.map((f, i) => [f, B.di[i] ?? null]), color: css("--best"), w: 2.2, name: "best" }] : []),
      ],
      markers: true, unscored, ariaLabel: "Directivity index vs target",
    });
    // DI caption: only rewritten when the additive payload exists; old runs keep the static text.
    const capEl = document.getElementById("cap-di");
    if (capEl && sv) {
      const segs = [];
      const bs = B.di_slope_scored && B.di_slope_scored.slope;
      const ss = S.di_slope_scored && S.di_slope_scored.slope;
      const tgtSlope = svDi ? svDi.slope_db_per_dec : null;
      if (bs != null) segs.push("best " + fmt(bs, 2));
      if (ss != null) segs.push("start " + fmt(ss, 2));
      if (tgtSlope != null) segs.push("target " + fmt(tgtSlope, 2) + " dB/dec");
      capEl.innerHTML = "Fitted DI slope over scored band" + (segs.length ? ": " + segs.join(" · ") : "")
        + " — slope is scored; when di weight is 0 the intercept is NOT (translation-invariant).";
    } else if (capEl) capEl.textContent = dit != null ? "Dotted line: the directivity index this brief asks for." : "No brief is stored with this run, so there is no target to draw.";
  }

  // ── On-axis response (C2: fixed −15..+10 dB) ────────────────────────────────────────────────
  function drawAxisChart() {
    const svg = document.getElementById("c-axis");
    if (!svg || !F.length || (!S.on_axis && !B.on_axis)) return;
    const allAx = [...(S.on_axis || []), ...(B.on_axis || [])].filter(v => v != null);
    const spec = { ...AXES.onAxis };
    const range = fixedRange(spec, allAx);
    const ticks = bwTicks(range.lo, range.hi, spec.major);
    const yMinorAx = spec.minor ? bwTicks(range.lo, range.hi, spec.minor) : [];
    chart(svg, {
      xlog: true, xlim, ylim: [range.lo, range.hi],
      yticks: ticks, yMinor: yMinorAx, xlabel: "Hz", ylabel: "dB", band,
      refLines: [{ y: 0, label: "0 dB" }],
      vlines: f0vline,
      series: [
        ...(showStart() && S.on_axis ? [{ pts: F.map((f, i) => [f, S.on_axis[i] ?? null]), color: css("--seed"), w: 1.7, name: "start" }] : []),
        ...(B.on_axis ? [{ pts: F.map((f, i) => [f, B.on_axis[i] ?? null]), color: css("--best"), w: 2.2, name: "best" }] : []),
      ],
      markers: true, unscored, ariaLabel: "On-axis response mean removed",
    });
  }

  // ── Throat impedance (C14: allow y < 0 for negative reactance) ──────────────────────────────
  function drawZreChart() {
    const svg = document.getElementById("c-zre");
    if (!svg || !F.length || (!S.z_re && !B.z_re)) return;
    const Xreact = src => (src.z_im || []).map(v => v == null ? null : -v);
    const zall = [...(S.z_re || []), ...(B.z_re || []), ...Xreact(B), ...Xreact(S)].filter(v => v != null);
    const spec = { ...AXES.zrho };
    const range = fixedRange(spec, zall);
    // allow below 0 when reactance dips negative (C14 fix)
    const zlo = Math.min(range.lo, Math.min(0, Math.floor(Math.min(...Xreact(B).filter(v => v != null), 0) * 10) / 10));
    const zhi = range.hi;
    let ticks = bwTicks(zlo, zhi, spec.major);
    if (ticks.length > 8) ticks = niceTicks(zlo, zhi, 6);   // wide reactance range: keep labels apart
    chart(svg, {
      xlog: true, xlim, ylim: [zlo, zhi],
      yticks: ticks, xlabel: "Hz", ylabel: "×ρc", band,
      refLines: [{ y: 1.0, label: "1 ρc" }, { y: 0.7, label: "0.7 ρc" }],
      hlines: [{ y: 0, color: css("--label") }],
      vlines: f0vline,
      series: [
        ...(showStart() && S.z_re ? [
          { pts: F.map((f, i) => [f, S.z_re[i] ?? null]), color: css("--seed"), w: 1.7, name: "start, resistance" },
          { pts: F.map((f, i) => [f, Xreact(S)[i] ?? null]), color: css("--seed"), w: 1.4, dash: true, name: "start, reactance" },
        ] : []),
        ...(B.z_re ? [
          { pts: F.map((f, i) => [f, B.z_re[i] ?? null]), color: css("--best"), w: 2.2, name: "best, resistance" },
          { pts: F.map((f, i) => [f, Xreact(B)[i] ?? null]), color: css("--best"), w: 1.8, dash: true, name: "best, reactance" },
        ] : []),
      ],
      markers: true, unscored, ariaLabel: "Throat impedance normalised to rho c",
    });
  }

  // ── Off-axis response family (C13) ──────────────────────────────────────────────────────────
  // One curve per angle 0°/15°/30°/45°/60°/75°/90°, normalised to on-axis (column at 0°).
  function drawOffAxisChart() {
    const svg = document.getElementById("c-offaxis");
    const legDiv = document.getElementById("c-offaxis-legend");
    if (!svg || !B.polar_h || !B.angles || !F.length) {
      if (svg) svg.innerHTML = "";
      if (legDiv) legDiv.innerHTML = B.polar_h ? "" : `<span class="muted">Not stored in this runs folder.</span>`;
      return;
    }
    const angles = B.angles;
    const rows = B.polar_h;         // [nf][na]
    const targetAngles = [0, 15, 30, 45, 60, 75, 90];
    // one hue, strongest on axis and fading with angle; the steps are chosen per theme so 90° stays visible
    const rampColors = targetAngles.map((_, i) => css(`--ramp-${i}`));
    // find nearest angle index
    const nearestIdx = (a) => {
      let best = 0, bestD = Infinity;
      for (let i = 0; i < angles.length; i++) {
        const d = Math.abs(angles[i] - a);
        if (d < bestD) { best = i; bestD = d; }
      }
      return best;
    };
    // on-axis column (angle = 0)
    const axIdx = nearestIdx(0);
    const seriesList = [];
    const legendItems = [];
    for (let ai = 0; ai < targetAngles.length; ai++) {
      const tgtA = targetAngles[ai];
      const ci = nearestIdx(tgtA);
      const realA = angles[ci];
      // normalise each row to on-axis value at that frequency
      const pts = F.map((f, fi) => {
        const rowI = fi < rows.length ? fi : null;
        if (rowI === null || !rows[rowI]) return [f, null];
        const v = rows[rowI][ci];
        const ref = rows[rowI][axIdx];
        if (v == null || ref == null) return [f, null];
        return [f, v - ref];
      });
      seriesList.push({ pts, color: rampColors[ai], w: 1.5 + (ai === 0 ? 0.5 : 0), name: `${realA}°` });
      legendItems.push(`<span><i style="color:${rampColors[ai]};border-top-color:${rampColors[ai]}"></i>${realA}°</span>`);
    }
    if (legDiv) legDiv.innerHTML = legendItems.join("");
    const allV = seriesList.flatMap(s => s.pts.map(p => p[1])).filter(v => v != null && isFinite(v));
    const spec = { lo: -30, hi: 0, major: 6 };
    const range = fixedRange(spec, allV);
    const ticks = bwTicks(range.lo, range.hi, spec.major);
    chart(svg, {
      xlog: true, xlim, ylim: [range.lo, range.hi],
      yticks: ticks, xlabel: "Hz", ylabel: "dB", band,
      refLines: [{ y: 0, label: "0 dB (on-axis)" }],
      vlines: f0vline, series: seriesList, markers: true, unscored,
      ariaLabel: "Off-axis responses horizontal normalised to on-axis",
    });
  }

  // Single redraw function for the shared show-start toggle
  function redrawCharts() {
    drawIsobars();
    drawBwCharts();
    drawDiChart();
    drawAxisChart();
    drawZreChart();
    drawOffAxisChart();
  }

  // Initial draw
  redrawCharts();

  // Wall cross-section (true aspect): best filled, start as an outline
  if (!document.querySelector(".run-top.no-shape")) wallSection(document.getElementById("c-prof"), [
    ...(S.profile ? [{ profile: S.profile, color: css("--seed"), dash: true }] : []),
    ...(B.profile ? [{ profile: B.profile, color: css("--best"), filled: true }] : []),
  ], { H: 190, split: true });

  // Inline 3D for the best design (no tab click needed). Lazy by design: the page has rendered,
  // only now does the mesh fetch start — and if the user navigated away in the meantime the build
  // is skipped, because route() disposes [data-v3d] containers while they are still attached and
  // a scene must never start inside a detached container (that is how renderers leak). The inline
  // viewer is the only AUTO-loaded 3D scene for this design; the dedicated 3D page stays click-only.
  const inline3d = document.querySelector(".run-top:not(.no-shape) #inline-3d");
  const inlineNote = document.getElementById("inline3d-note");
  if (inline3d) {
    const inlineHash = B.hash || sum.best_hash;
    const shBox = document.getElementById("inline3d-shadows");
    let inlineShadows = true;
    try { inlineShadows = localStorage.getItem("hl-v3d-shadows") !== "0"; } catch {}   // same toggle as the 3D page
    if (shBox) shBox.checked = inlineShadows;
    if (!inlineHash) {
      inline3d.innerHTML = `<div class="view3d-fallback">No best design hashed yet — nothing to render in 3D.</div>`;
    } else {
      // mesh_kind now rides on the base mesh payload, so the solved/stored label and the display
      // decimation disclosure need no second request and no density edge array.
      let inlineTri = null, inlineQNote = "", inlineKind = "", inlineDecimated = "";
      const paintInlineNote = () => {
        if (!inlineNote) return;
        if (inlineTri == null) { inlineNote.textContent = ""; return; }
        inlineNote.textContent = [inlineKind || "mesh", inlineDecimated].filter(Boolean).join(" · ");
        inlineNote.title = `${inlineTri} triangles in the meshed domain (${inlineQNote})`;
      };
      api("/api/mesh/" + id + "/" + inlineHash).then(meshD => {
        if (!inline3d.isConnected) return;               // navigated away while the mesh was loading
        const qNote = String((meshD || {}).quadrants || "") === "1" ? "quarter model mirrored to the full horn"
          : ((meshD || {}).quadrants === "14" || (meshD || {}).quadrants === "12") ? "half model mirrored to the full horn"
          : "full model, no mirroring";
        inlineTri = (meshD || {}).n_tris != null ? meshD.n_tris : "?";
        inlineQNote = qNote;
        inlineKind = meshD && meshD.mesh_kind === "solved_mesh" ? "solved mesh"
                   : meshD && meshD.mesh_kind === "stored_mesh" ? "stored mesh"
                   : (meshD && meshD.solved === true ? "solved mesh" : "stored mesh");
        inlineDecimated = meshD && meshD.decimated === true
          ? `display decimated to ${Math.floor((((meshD && meshD.tris) || []).length) / 3)} of ${meshD.n_tris != null ? meshD.n_tris : "?"} triangles`
          : "";
        paintInlineNote();
        const start = () => init3d(inline3d, meshD, B.profile, S.profile, shBox.checked, { fill: true, controls: false }).catch(() => {
          if (inline3d.isConnected && inlineNote) inlineNote.textContent =
            "3D could not start (three.js did not load): the wall section below shows the shape.";
        });
        start();
        if (shBox) shBox.onchange = () => {
          try { localStorage.setItem("hl-v3d-shadows", shBox.checked ? "1" : "0"); } catch {}
          if (inline3d._dispose3d) inline3d._dispose3d();
          start();
        };
      }).catch(() => {
        if (inline3d.isConnected) inline3d.innerHTML =
          `<div class="view3d-fallback">Could not load the mesh for this design. The wall section below shows the shape.</div>`;
        if (inline3d.isConnected && inlineNote) inlineNote.textContent = "";
      });
    }
  }

  // ── Convergence (H1-H4) ─────────────────────────────────────────────────────────────────────
  if (d.J) {
    const rawJ = d.J || [];
    const nTotal = sum.n || rawJ.length;
    const svg = document.getElementById("c-conv");
    const FAIL_THRESH = 999.0;
    // H1: separate out failures. data.py writes a null J for a failed row (999 only on older
    // payloads), so counting just >= 999 hid every failure from the footer while the KPI strip
    // (n - n_ok) counted them. Count the FULL history, resumed segments included.
    const { ok: okPts, failed: failures } = convergenceCounts(rawJ, FAIL_THRESH);
    // H1: determine y clip range so out-of-range dots are shown as ▲ markers
    const okVals = okPts.map(p => p[1]);
    const rawYmax = Math.max((sum.seed_j || 0) * 1.6, (sum.best_j || 0) * 2, 1);
    const nAbove = (clipY => okVals.filter(v => v > clipY).length)(rawYmax);
    const ymax = rawYmax;
    // H3: per-generation band from cma_dynamics
    const dyn = d.cma_dynamics || {};
    const fillBand = [];
    const medianLine = [];
    const hatchGens = []; // generations where < 50% succeeded
    if (dyn.available && dyn.gens && Array.isArray(dyn.gens)) {
      const lam = Math.round(nTotal / Math.max(dyn.gens.length, 1));
      dyn.gens.forEach((g, gi) => {
        const e0 = gi * lam, e1 = e0 + lam;
        const genPts = okPts.filter(p => p[0] >= e0 && p[0] < e1).map(p => p[1]);
        const genFails = failures.filter(p => p[0] >= e0 && p[0] < e1).length;
        const genTotal = genPts.length + genFails;
        if (genTotal === 0) return;
        const sorted = genPts.slice().sort((a, b) => a - b);
        const q = (pct) => { const i = pct * (sorted.length - 1); const lo = Math.floor(i), hi = Math.ceil(i); return sorted[lo] + (sorted[hi] - sorted[lo]) * (i - lo); };
        if (sorted.length >= 2) {
          const p25 = q(0.25), p75 = q(0.75), med = q(0.5);
          fillBand.push({ x0: e0, x1: e1, y0: Math.min(p25, ymax), y1: Math.min(p75, ymax) });
          medianLine.push([e0 + lam / 2, Math.min(med, ymax)]);
          if (genFails / genTotal > 0.5) hatchGens.push({ x0: e0, x1: e1 });
        }
      });
    }
    // H4: resume lines from run.json history (created_utc gaps → eval index boundaries)
    const resumeLines = [];
    if (d.history && Array.isArray(d.history) && d.history.length > 1) {
      let evalOffset = 0;
      for (let hi2 = 0; hi2 < d.history.length - 1; hi2++) {
        const seg = d.history[hi2];
        evalOffset += seg.n || 0;
        if (evalOffset > 0 && evalOffset < nTotal)
          resumeLines.push({ x: evalOffset, label: "resumed" });
      }
    }
    // best-so-far line from ok pts only
    let rb = Infinity;
    const runBest = okPts.map(p => [p[0], (rb = Math.min(rb, p[1]))]);
    if (svg) {
      // compute IQR band fill & median as extra series
      const bandSeries = fillBand.length ? [{ pts: medianLine, color: css("--accent"), w: 1.5 }] : [];
      const unkeyedHatch = hatchGens.map(g => ({ ...g, label: "mostly failed" }));
      const allVlines = [
        ...(sum.seed_j != null && isFinite(sum.seed_j) ? [] : []),
        ...resumeLines.map(r => ({ x: r.x, color: css("--muted"), dash: true, label: r.label })),
      ];
      // draw convergence: dots for ok evals, running best line, IQR band fill, median
      const svgEl = svg;
      svgEl.innerHTML = "";
      const cW = svgEl.clientWidth || 500, cH = 300;
      svgEl.setAttribute("viewBox", `0 0 ${cW} ${cH}`);
      const PAD = { l: 46, r: 20, t: 14, b: 48 };
      const xScale = v => PAD.l + (v / nTotal) * (cW - PAD.l - PAD.r);
      const yScale = v => PAD.t + (1 - Math.min(v, ymax) / ymax) * (cH - PAD.t - PAD.b);
      // H3: IQR band behind dots
      fillBand.forEach(fb => {
        el("rect", { x: xScale(fb.x0), y: yScale(fb.y1), width: xScale(fb.x1) - xScale(fb.x0),
          height: yScale(fb.y0) - yScale(fb.y1), fill: css("--band"), opacity: "0.5" }, svgEl);
      });
      // H3: mostly-failed hatch
      unkeyedHatch.forEach(hg => {
        el("rect", { x: xScale(hg.x0), y: PAD.t, width: xScale(hg.x1) - xScale(hg.x0),
          height: cH - PAD.t - PAD.b, fill: "url(#conv-hatch)", opacity: "0.3" }, svgEl);
      });
      // Define hatch pattern once
      const defs = el("defs", {}, svgEl);
      const pat = el("pattern", { id: "conv-hatch", patternUnits: "userSpaceOnUse", width: "6", height: "6",
        patternTransform: "rotate(45)" }, defs);
      el("line", { x1: "0", y1: "0", x2: "0", y2: "6", stroke: css("--warn"), "stroke-width": "1" }, pat);
      // H4: resume vertical lines
      resumeLines.forEach(r => {
        const rx = xScale(r.x);
        const ln = el("line", { x1: rx, y1: PAD.t, x2: rx, y2: cH - PAD.b, stroke: css("--muted"),
          "stroke-dasharray": "3 3", "stroke-width": "1" }, svgEl);
        const lt = el("text", { x: rx + 3, y: PAD.t + 10, fill: css("--label"), "font-size": "9" }, svgEl);
        lt.textContent = "resumed";
      });
      // ok eval dots
      const dotsG = el("g", { opacity: "0.6" }, svgEl);
      const MAXDOTS = 2000;
      const step = Math.max(1, Math.floor(okPts.length / MAXDOTS));
      for (let oi = 0; oi < okPts.length; oi += step) {
        const [ei, jv] = okPts[oi];
        if (jv <= ymax) {
          el("circle", { cx: xScale(ei), cy: yScale(jv), r: "1.5", fill: css("--muted") }, dotsG);
        }
      }
      // H1: out-of-range ▲ markers in the bottom strip (never at the top above the line)
      let aboveCount = 0;
      const aboveY = cH - PAD.b + 26;
      for (const [ei, jv] of okPts) { if (jv > ymax) { aboveCount++; const ax = xScale(ei); el("polygon", { points: `${ax},${aboveY - 7} ${ax - 4},${aboveY} ${ax + 4},${aboveY}`, fill: css("--warn") }, svgEl); } }
      // H2: failure strip (grey × marks below axis, below the out-of-range row)
      if (failures.length) {
        const stripY = cH - PAD.b + 38;
        const fstep = Math.max(1, Math.floor(failures.length / 500));
        for (let fi = 0; fi < failures.length; fi += fstep) {
          const [ei] = failures[fi];
          const fx = xScale(ei);
          el("text", { x: fx, y: stripY, "text-anchor": "middle", fill: css("--muted"), "font-size": "7" }, svgEl).textContent = "×";
        }
      }
      // IQR median line
      if (medianLine.length > 1) {
        const pts2 = medianLine.map(([xi, yi]) => `${xScale(xi)},${yScale(yi)}`).join(" ");
        el("polyline", { points: pts2, stroke: css("--accent"), fill: "none", "stroke-width": "1.5", "stroke-linejoin": "round" }, svgEl);
      }
      // best-so-far line
      if (runBest.length > 1) {
        const rpts = runBest.map(([xi, yi]) => `${xScale(xi)},${yScale(yi)}`).join(" ");
        el("polyline", { points: rpts, stroke: css("--best"), fill: "none", "stroke-width": "2.2", "stroke-linejoin": "round" }, svgEl);
      }
      // seed_j dashed reference
      if (sum.seed_j != null && isFinite(sum.seed_j) && sum.seed_j < ymax) {
        const sy = yScale(sum.seed_j);
        el("line", { x1: PAD.l, y1: sy, x2: cW - PAD.r, y2: sy, stroke: css("--seed"), "stroke-dasharray": "4 3", "stroke-width": "1.2" }, svgEl);
      }
      // y axis ticks
      niceTicks(0, ymax, 5).forEach(tv => {
        const ty = yScale(tv); if (ty < PAD.t || ty > cH - PAD.b) return;
        el("line", { x1: PAD.l - 3, y1: ty, x2: PAD.l, y2: ty, stroke: css("--rule") }, svgEl);
        const lbl = el("text", { x: PAD.l - 5, y: ty + 4, "text-anchor": "end", fill: css("--label"), "font-size": "10" }, svgEl);
        lbl.textContent = tv.toFixed(tv < 10 ? 2 : 1);
      });
      // x axis ticks
      niceTicks(0, nTotal, 5).forEach(tv => {
        const tx = xScale(tv); if (tx < PAD.l || tx > cW - PAD.r) return;
        el("line", { x1: tx, y1: cH - PAD.b, x2: tx, y2: cH - PAD.b + 3, stroke: css("--rule") }, svgEl);
        const lbl = el("text", { x: tx, y: cH - PAD.b + 13, "text-anchor": "middle", fill: css("--label"), "font-size": "10" }, svgEl);
        lbl.textContent = String(Math.round(tv));
      });
      el("line", { x1: PAD.l, y1: PAD.t, x2: PAD.l, y2: cH - PAD.b, stroke: css("--rule"), "stroke-width": "0.8" }, svgEl);
      el("line", { x1: PAD.l, y1: cH - PAD.b, x2: cW - PAD.r, y2: cH - PAD.b, stroke: css("--rule"), "stroke-width": "0.8" }, svgEl);
      const cap2 = document.getElementById("conv-cap2");
      if (cap2) {
        const pct = failures.length ? (100 * failures.length / Math.max(1, nTotal)) : 0;
        const pctText = failures.length && pct < 0.1 ? "<0.1" : pct.toFixed(1);
        const aboveNote = aboveCount ? ` · ${aboveCount} above axis range` : "";
        cap2.textContent = `${okPts.length} evals ok, ${failures.length} failed (${pctText}%)${aboveNote}.`;
      }
    }
  }

  // ── H9: score breakdown with weights, and the shape numbers behind it ─────────────────────────
  const termsBox = document.getElementById("c-terms");
  if (termsBox) {
    const bd = d.terms_seed || d.terms_best ? scoreBreakdownRows(d, w) : null;
    termsBox.innerHTML = bd ? scoreTableHtml(bd.rows) : `<p class="muted">No scored design is stored for this run.</p>`;
    document.getElementById("terms-lead").textContent = bd ? costSentence(bd.rows) : "";
    document.getElementById("c-terms-sum").textContent = bd ? bd.sumLine : "";
  }
  document.getElementById("sens-table").innerHTML = paramTableHtml(d.sens, key => paramTipHtml(sum.name, key, key));

  // ── H5: Search dynamics card ──────────────────────────────────────────────────────────────────
  // Drawn when the section is first opened: a chart in a closed section has no width to draw into.
  const dynBlock = document.getElementById("cma-dynamics-block"), internals = document.getElementById("run-internals");
  const dyn2 = d.cma_dynamics || {};
  if (internals) {
    const has = [dyn2.available ? "step size and axis ratio over the search" : "", (d.cma_covariance?.coordinates || []).length ? "which knobs were still open when it stopped, pin plan" : ""].filter(Boolean);
    document.getElementById("run-internals-note").textContent = has.length ? has.join("; ")
      : isBoRun(sum) ? `none: this run's designs were proposed by ${optimizerLabel(sum.algorithm)}, not CMA-ES. Its model diagnostics are on its study's page`
      : "none stored for this run (no cma/ diagnostic files)";
    internals.classList.toggle("is-empty", !has.length);
    internals.addEventListener("toggle", () => { if (internals.open) drawDynamics(); }, { once: true });
  }
  function drawDynamics() {
    if (dynBlock && dyn2.available) {
      dynBlock.style.display = "";
      const gens = dyn2.gens || [];
      const nG = gens.length;
      if (nG > 1) {
        const evalIdxs = gens.map((g, i) => i * Math.round((sum.n || nG * 10) / nG));
        // (a) Step size σ (log y)
        const sigmaVals = gens.map(g => g.sigma != null && g.sigma > 0 ? g.sigma : null);
        const svgSig = document.getElementById("c-dyn-sigma");
        if (svgSig && sigmaVals.some(v => v != null)) {
          const spts = evalIdxs.map((e, i) => [e, sigmaVals[i]]);
          const finSig = sigmaVals.filter(v => v != null);
          const sigLo = Math.pow(10, Math.floor(Math.log10(Math.min(...finSig))));
          const sigHi = Math.pow(10, Math.ceil(Math.log10(Math.max(...finSig))));
          chart(svgSig, { xlim: [0, sum.n || evalIdxs[nG - 1]], ylim: [sigLo, sigHi], ylog: true,
            yticks: logTicks(sigLo, sigHi), xlabel: "eval", ylabel: "σ",
            series: [{ pts: spts, color: css("--best"), w: 2 }], ariaLabel: "CMA step size sigma over evaluations" });
        }
        // (b) Axis ratio (log y)
        const axRatioVals = gens.map(g => g.axis_ratio != null && g.axis_ratio > 0 ? g.axis_ratio : null);
        const svgAx = document.getElementById("c-dyn-axratio");
        if (svgAx && axRatioVals.some(v => v != null)) {
          const apts = evalIdxs.map((e, i) => [e, axRatioVals[i]]);
          const finAx = axRatioVals.filter(v => v != null);
          const axLo = Math.pow(10, Math.floor(Math.log10(Math.min(...finAx))));
          const axHi = Math.pow(10, Math.ceil(Math.log10(Math.max(...finAx))));
          chart(svgAx, { xlim: [0, sum.n || evalIdxs[nG - 1]], ylim: [axLo, axHi], ylog: true,
            yticks: logTicks(axLo, axHi), xlabel: "eval", ylabel: "axis ratio",
            series: [{ pts: apts, color: css("--accent"), w: 2 }], ariaLabel: "CMA axis ratio over evaluations" });
        }
        // (c) Per-param σ as horizontal bars (stddev normalised to bound width), shared σ axis.
        // The old heat strip encoded value as opacity, so a parameter with a small normalised σ
        // (e.g. a wide bound) rendered effectively blank even though the data was present.
        const svgStd = document.getElementById("c-dyn-stddev");
        const paramNames = dyn2.param_names || [];
        const stddevByGen = dyn2.stddev || [];   // [nG][nP]
        if (svgStd && paramNames.length && stddevByGen.length) {
          svgStd.innerHTML = "";
          const barRows = stddevBars(stddevByGen, paramNames, d.sens || []);
          const withData = barRows.filter(r => r.final != null);
          const noData = barRows.filter(r => r.final == null);
          const allVals = withData.flatMap(r => [r.lo, r.hi, r.final]).filter(v => v != null);
          const svgW = Math.max(360, Math.round(svgStd.clientWidth || (svgStd.parentElement && svgStd.parentElement.clientWidth) || 500));
          // Reserve a left margin proportional to the longest label; ellipsise anything longer.
          const labelW = Math.min(180, Math.max(56, Math.max(...paramNames.map(pn => String(pn).length)) * 6 + 12));
          const PAD2 = { l: labelW, r: 62, t: 12, b: 34 };
          const rowH = 16;
          const nRows = withData.length + noData.length;
          const plotH = Math.max(40, nRows * rowH);
          const svgH = plotH + PAD2.t + PAD2.b;
          svgStd.setAttribute("viewBox", `0 0 ${svgW} ${svgH}`);
          const xMax = Math.max(...allVals, 1e-6);
          const plotW = Math.max(20, svgW - PAD2.l - PAD2.r);
          const X = v => PAD2.l + (v / xMax) * plotW;
          const axisY = PAD2.t + plotH;
          const addLabel = (row, y) => {
            const lt = el("text", { x: PAD2.l - 6, y: y + rowH / 2 + 3, "text-anchor": "end", "font-size": "10", fill: css("--label") }, svgStd);
            lt.textContent = fitSvgLabel(row.key, PAD2.l - 10);
            el("title", {}, lt).textContent = String(row.key);
          };
          withData.forEach((row, i) => {
            const y = PAD2.t + i * rowH;
            el("line", { x1: PAD2.l, y1: y + rowH / 2, x2: svgW - PAD2.r, y2: y + rowH / 2, stroke: css("--rule"), "stroke-width": "0.5", opacity: "0.45" }, svgStd);
            // historical min–max band behind the final-σ bar
            if (row.lo != null && row.hi != null && row.hi > row.lo) {
              el("rect", { x: X(row.lo), y: y + rowH / 2 - 4, width: Math.max(0.6, X(row.hi) - X(row.lo)), height: 8, rx: 2, fill: css("--band"), opacity: "0.6" }, svgStd);
            }
            const barW = Math.max(2, X(row.final) - PAD2.l);
            const rect = el("rect", { x: PAD2.l, y: y + rowH / 2 - 4, width: barW, height: 8, rx: 2, fill: css("--best"), opacity: "0.85" }, svgStd);
            el("title", {}, rect).textContent = `${row.key}: final σ/bound = ${row.final.toPrecision(3)} (range ${row.lo.toPrecision(3)}–${row.hi.toPrecision(3)})`;
            const vt = el("text", { x: Math.min(svgW - PAD2.r + 4, X(row.final) + 4), y: y + rowH / 2 + 3, "font-size": "9", fill: css("--label") }, svgStd);
            vt.textContent = row.final.toPrecision(2);
            addLabel(row, y);
          });
          noData.forEach((row, i) => {
            const y = PAD2.t + (withData.length + i) * rowH;
            addLabel(row, y);
            const nt = el("text", { x: PAD2.l + 6, y: y + rowH / 2 + 3, "font-size": "9", fill: css("--muted") }, svgStd);
            nt.textContent = "no data";
          });
          // shared x axis in σ / bound-width units (same scale for every row)
          el("line", { x1: PAD2.l, y1: axisY, x2: svgW - PAD2.r, y2: axisY, stroke: css("--rule"), "stroke-width": "0.8" }, svgStd);
          niceTicks(0, xMax, 4).forEach(tv => {
            const tx = X(tv);
            if (tx < PAD2.l - 0.5 || tx > svgW - PAD2.r + 0.5) return;
            el("line", { x1: tx, y1: axisY, x2: tx, y2: axisY + 3, stroke: css("--rule") }, svgStd);
            const lbl = el("text", { x: tx, y: axisY + 13, "text-anchor": "middle", fill: css("--label"), "font-size": "9" }, svgStd);
            lbl.textContent = tv === 0 ? "0" : tv.toPrecision(2);
          });
          const xl = el("text", { x: svgW - PAD2.r, y: axisY + 26, "text-anchor": "end", fill: css("--muted"), "font-size": "9" }, svgStd);
          xl.textContent = "σ / bound width";
        }
      }
    }
  }

  // CMA covariance (final ES; from run.json cma_covariance)
  const cov = d.cma_covariance;
  const covBlock = document.getElementById("cma-cov-block");
  if (covBlock && cov && Array.isArray(cov.coordinates) && cov.coordinates.length) {
    covBlock.style.display = "";
    const cond = cov.condition_number != null ? Number(cov.condition_number).toFixed(1) : "–";
    const cap = document.getElementById("cma-cov-cap");
    if (cap) {
      cap.innerHTML = `σ=${esc(cov.sigma != null ? Number(cov.sigma).toFixed(3) : "–")} · cond(C)=${esc(cond)} · `
        + `large ${tip("cma_std", "σ√Cᵢᵢ")} ⇒ still exploring that knob; `
        + `eigenvectors are coupled J-directions, not acoustic Sobol indices.`;
    }
    const maxStd = Math.max(...cov.coordinates.map(r => Number(r.std_unit) || 0), 1e-12);
    let ct = `<thead><tr>
      <th>Parameter</th><th class="r">${tip("cma_Cii", "Cᵢᵢ")}</th>
      <th class="r">${tip("cma_std", "σ√Cᵢᵢ")}</th><th class="r">Share</th><th></th></tr></thead><tbody>`;
    for (const r of cov.coordinates) {
      const std = Number(r.std_unit) || 0;
      const share = r.share != null ? Number(r.share) : 0;
      const w = Math.max(0, Math.min(100, (std / maxStd) * 100));
      ct += `<tr><td class="mono">${paramTipHtml(sum.name, r.key, r.key)}</td>
        <td class="r">${fmt(r.C_ii, 4)}</td><td class="r">${fmt(std, 4)}</td>
        <td class="r">${(100 * share).toFixed(0)}%</td>
        <td><svg width="90" height="10" viewBox="0 0 90 10" aria-hidden="true">
          <rect x="0" y="2" width="${w * 0.9}" height="6" rx="1" fill="${css("--best")}"/></svg></td></tr>`;
    }
    const covT = document.getElementById("cma-cov-table");
    if (covT) covT.innerHTML = ct + "</tbody>";
    const eigWrap = document.getElementById("cma-eig-wrap");
    if (eigWrap && Array.isArray(cov.eigenpairs) && cov.eigenpairs.length) {
      eigWrap.innerHTML = cov.eigenpairs.map(ep => {
        const loads = (ep.top_loadings || []).slice(0, 5)
          .map(L => `<code>${esc(L.key)}</code>&nbsp;${Number(L.loading).toFixed(2)}`)
          .join(" · ");
        const frac = ep.fraction != null ? `${(100 * Number(ep.fraction)).toFixed(0)}%` : "–";
        return `<div class="cap"><b>Eigen ${esc(ep.rank)}</b> · λ=${esc(fmt(ep.eigenvalue, 4))} · `
          + `${esc(frac)} of trace · top loadings: ${loads || "–"}</div>`;
      }).join("");
    }
    const pinPlan = d.pin_plan;
    const pinWrap = document.getElementById("pin-plan-wrap");
    const pinT = document.getElementById("pin-plan-table");
    if (pinWrap && pinT && pinPlan && Array.isArray(pinPlan.decisions) && pinPlan.decisions.length) {
      pinWrap.style.display = "";
      let pt = `<thead><tr><th>Key</th><th>Action</th><th class="r">Value</th>
        <th class="r">share</th><th class="r">σ√Cᵢᵢ</th><th class="r">ρ</th><th>Reasons</th></tr></thead><tbody>`;
      for (const row of pinPlan.decisions) {
        const act = row.action === "pin"
          ? `<span class="pill warn">pin</span>`
          : `<span class="pill">keep</span>`;
        const rho = row.rho != null ? Number(row.rho).toFixed(2) : "–";
        pt += `<tr><td class="mono">${paramTipHtml(sum.name, row.key, row.key)}</td>
          <td>${act}</td><td class="r">${row.value != null ? fmt(row.value, 4) : "–"}</td>
          <td class="r">${fmt(row.share, 4)}</td><td class="r">${fmt(row.std_unit, 4)}</td>
          <td class="r">${rho}</td>
          <td class="muted" style="font-size:0.8rem">${esc((row.reasons || []).join("; "))}</td></tr>`;
      }
      pinT.innerHTML = pt + "</tbody>";
    }
  }

  // P9 (catalog hover docs): the seed-derivation call site is seedDerivationHtml(d.feasibility,
  // d.objective, d.seed_policy) — Fix D added seed_policy; the card's knob cells identify themselves via
  // data-seedknob and this pass attaches the catalog-grounded tooltip using sum.name. Missing docs
  // keep the raw cell.
  for (const td of ROOT.querySelectorAll(".seed-derivation-card td[data-seedknob]"))
    if (td.dataset.seedknob) td.innerHTML = paramTipHtml(sum.name, td.dataset.seedknob, td.dataset.seedknob);

  // Files the user can take away: STEP downloads (after an export) and the full report.
  // `step_files` is the unchanged name list; the C-1 `step_files_detail` sidecar data is matched
  // by name and each chip flows through stepChipHtml: with an inventory it gains the face/tool
  // provenance inline, without one it stays exactly the download pill it always was.
  function renderFiles(files, detail) {
    const box = document.getElementById("run-files");
    if (!box) return;
    const invOf = stepInvByName(detail);
    box.innerHTML = files && files.length
      ? `<span class="muted">STEP solids (mm, full horn, throat open; add the driver flange in CAD):</span> ` +
        files.map(f => stepChipHtml(f, invOf.get(String(typeof f === "object" ? (f && f.name) || "" : f)) || null, id)).join(" ")
      : "";
  }
  renderFiles(d.step_files, d.step_files_detail);

  // Run a CPU job (report / STEP export) in place: progress on the button, result on this page.
  async function runInline(btn, kind, args, busyLabel, onDone) {
    const label = btn.textContent;
    btn.disabled = true;
    const r = await post("/api/jobs", { kind, args });
    if (r.error) { btn.disabled = false; btn.textContent = label; showToast("Could not start: " + r.error, "error"); return; }
    const t0 = Date.now();
    while (ROOT === currentRoot()) {
      btn.textContent = `${busyLabel} ${Math.round((Date.now() - t0) / 1000)} s`;
      await new Promise(res => setTimeout(res, 1500));
      let j; try { j = await api("/api/job/" + r.id); } catch { continue; }
      if (j.status === "running") continue;
      btn.disabled = false; btn.textContent = label;
      if (j.status === "done") onDone(j); else showToast(`${kind} failed: ` + ((j.log_tail || []).slice(-1)[0] || j.status), "error");
      return;
    }
  }
  document.getElementById("btn-step").onclick = e => runInline(e.currentTarget, "export-step", { run: id, top: 3 }, "Exporting…",
    async () => { const dd = await api("/api/run/" + id); renderFiles(dd.step_files, dd.step_files_detail); showToast("STEP files ready: download them below the buttons.", "good"); });
  const rBtn = document.getElementById("btn-gen-report");
  if (rBtn) rBtn.onclick = e => runInline(e.currentTarget, "report", { run: id }, "Building report…", () => {
    document.getElementById("report-slot").innerHTML = `<a class="btn" href="/runs/${esc(id)}/report.html" target="_blank" rel="noopener">Open full report ↗</a>`;
    showToast("Report ready.", "good");
  });

  // Continue an opened search run: N NEW evaluations on the same stored configuration. The pure
  // helper owns validation/args; this block only touches the DOM and polls the job. A job that
  // queues behind the GPU's current run stays cancellable until it actually starts.
  const contBtn = document.getElementById("continue-run-btn");
  if (contBtn) {
    const contInput = document.getElementById("continue-run-n");
    const contStatus = document.getElementById("continue-run-status");
    const contCancel = document.getElementById("continue-run-cancel");
    const say = (msg, cls = "muted") => {
      if (!contStatus) return;
      contStatus.textContent = msg;
      contStatus.className = cls;
    };
    const setBusy = busy => {
      contBtn.disabled = busy;
      if (contInput) contInput.disabled = busy;
    };
    const showCancel = on => {
      if (contCancel) contCancel.hidden = !on;
    };
    let activeJobId = null;
    let queued = false;
    let stopped = false;         // set by Cancel queued request: the poll loop must not overwrite its message
    const startContinue = async () => {
      if (contBtn.disabled) return;
      const checked = continueRunArgs({ id, mode: d.mode || sum.mode }, contInput ? contInput.value : "");
      if (checked.error) {
        say(checked.error, "error-text");
        if (contInput) { contInput.setAttribute("aria-invalid", "true"); contInput.focus(); }
        return;
      }
      if (contInput) contInput.removeAttribute("aria-invalid");
      stopped = false;
      queued = false;
      activeJobId = null;
      showCancel(false);
      setBusy(true);
      say("Starting…");
      let r;
      try { r = await post("/api/jobs", { kind: "search", args: checked.args }); }
      catch (e) { setBusy(false); say("Could not start: " + e.message, "error-text"); return; }
      if (r.error) { setBusy(false); say("Could not start: " + r.error, "error-text"); return; }
      activeJobId = r.id;
      if (r.status === "queued") {
        queued = true;
        showCancel(true);
        say(`Queued behind the current run (position ${r.position}) — starts automatically when the GPU is free.`);
      } else {
        say(`Started job ${r.id} — ${checked.n} more evaluation${checked.n === 1 ? "" : "s"}.`);
      }
      while (ROOT === currentRoot() && !stopped) {
        await new Promise(res => setTimeout(res, 2000));
        if (ROOT !== currentRoot() || stopped) return;
        let j;
        try { j = await api("/api/job/" + r.id); }
        catch {
          if (stopped) return;
          say(queued
            ? "Still waiting in queue — starts automatically when the GPU is free."
            : `Running ${r.id}…`);
          continue;
        }
        if (stopped) return;         // a cancel landed while this poll was in flight
        if (j.status === "queued") {
          queued = true;
          showCancel(true);
          say(`Waiting in queue (position ${j.queue_position}) — starts automatically when the GPU is free.`);
          continue;
        }
        if (j.status === "running") {
          queued = false;
          showCancel(false);
          say(`Running ${r.id}…`);
          continue;
        }
        if (j.status === "done") {
          showCancel(false);
          say("Done — reloading this run.");
          await viewRunDetail(id);
          return;
        }
        setBusy(false);
        showCancel(false);
        queued = false;
        const tail = Array.isArray(j.log_tail) && j.log_tail.length ? j.log_tail[j.log_tail.length - 1] : "";
        say(`Job ${r.id} ${j.status}${tail ? " — " + tail : ""}.`, "error-text");
        return;
      }
    };
    contBtn.onclick = startContinue;
    if (contInput) contInput.addEventListener("keydown", e => {
      if (e.key === "Enter") { e.preventDefault(); startContinue(); }
    });
    if (contCancel) contCancel.onclick = async () => {
      if (!activeJobId || !queued) return;
      contCancel.disabled = true;
      let r;
      try { r = await post("/api/job/" + activeJobId + "/cancel", { only_queued: true }); }
      catch (e) { contCancel.disabled = false; say("Could not cancel: " + e.message, "error-text"); return; }
      if (r.error) {
        // The job auto-started between the poll and this click. Never kill it here: keep the poll
        // running (the next tick shows "Running…"), hide the queued-only affordance, and leave the
        // Continue input disabled.
        contCancel.disabled = false;
        say("Could not cancel: " + r.error, "error-text");
        queued = false;
        showCancel(false);
        return;
      }
      stopped = true;              // the queued request never started; leave its message in place
      queued = false;
      activeJobId = null;
      showCancel(false);
      contCancel.disabled = false;
      setBusy(false);
      say("Queued request cancelled.");
    };
  }
}

// ── View 3 / 7: 3D view ────────────────────────────────────────────

/** Number for the mesh-density readout: exact to 3 decimals (no "~25 mm" claims), n/a when absent. */
function densityNum(v, digits = 3) {
  const n = Number(v);
  if (v == null || !isFinite(n)) return "n/a";
  // Never round a tiny non-zero h/λ to "0" (a 1 Hz choice is legal): keep its magnitude.
  if (n !== 0 && Math.abs(n) < 0.001) return n.toExponential(2);
  return String(Number(n.toFixed(digits)));
}

/**
 * Readout under the dedicated 3D view when the density heatmap is on: mesh kind, triangle counts,
 * DOF, the policy that produced the mesh, the colour legend, the full-mesh edge percentiles and the
 * h/λ line. <b> values come straight from the density payload (stats keep 3 decimals); the legend
 * endpoints are the DISPLAYED triangle lengths. Any decimation is stated, never hidden.
 */
function densityPanelHTML(density, meshD, hz, range) {
  const d = density || {};
  const stats = d.stats || {};
  const policy = d.policy || {};
  const shown = stats.n_tris_shown != null ? stats.n_tris_shown
              : (Array.isArray(d.edge_mm) ? d.edge_mm.length : null);
  const full = stats.n_tris_full != null ? stats.n_tris_full : (meshD && meshD.n_tris);
  const kind = d.mesh_kind === "solved_mesh" ? "solved mesh" : "stored mesh";
  const decimated = d.decimated === true || d.edge_basis === "display_decimated";
  const basis = d.edge_basis === "display_decimated" ? "display-decimated mesh"
              : d.edge_basis === "solver_mesh" ? "solver mesh" : (d.edge_basis || "n/a");

  const chips = [
    `<span class="pill ${d.mesh_kind === "solved_mesh" ? "good" : "warn"}">${esc(kind)}</span>`,
    `<span>triangles <b>${esc(shown == null ? "n/a" : shown)}</b> shown / <b>${esc(full == null ? "n/a" : full)}</b> full</span>`,
  ];
  if (stats.dof_estimate != null) chips.push(`<span>DOF estimate <b>${esc(stats.dof_estimate)}</b></span>`);
  chips.push(`<span>edge basis: <b>${esc(basis)}</b></span>`);

  const policyBits = [];
  const res = policy.res_mm || {};
  const hasRes = res && (res.throat != null || res.mouth != null || res.rear != null);
  if (hasRes) {
    const bit = k => res[k] == null ? "n/a" : densityNum(res[k]);
    policyBits.push(`res mm throat <b>${bit("throat")}</b> / mouth <b>${bit("mouth")}</b> / rear <b>${bit("rear")}</b>`);
  }
  const mm = policy.mesher_mesh;
  if (!hasRes && mm && typeof mm === "object") {
    const flat = Object.entries(mm).filter(([, v]) => typeof v === "number" && isFinite(v));
    if (flat.length) {
      policyBits.push("mesher mesh: " +
        flat.map(([k, v]) => `${esc(k)} <b>${densityNum(v)}</b>`).join(" / "));
    }
  }
  if (policy.rear_res_factor != null) policyBits.push(`rear_res_factor <b>${densityNum(policy.rear_res_factor)}</b>`);
  if (policy.epw != null) policyBits.push(`epw <b>${densityNum(policy.epw)}</b>`);
  if (policy.curvature_npts != null) policyBits.push(`curvature_npts <b>${densityNum(policy.curvature_npts)}</b>`);
  if (policy.band_split != null) policyBits.push(`band_split <b>${densityNum(policy.band_split)}</b>`);

  const tags = d.tags && typeof d.tags === "object" ? Object.entries(d.tags) : [];
  let tagLine = "";
  if (tags.length) {
    const sortedTags = [...tags].sort((a, b) => Number(b[1]) - Number(a[1]));
    tagLine = "tags: " + sortedTags.map(([k, v]) => `tag ${esc(k)} × ${esc(v)}`).join(" / ");
    if (String(sortedTags[0][0]) === "1") {
      tagLine += " — tag 1 = rigid wall (inner bore + outer shell + rear cap combined)";
    }
  }

  const lambda_mm = hz > 0 ? 343000 / hz : null;
  const hOver = v => (v == null || !lambda_mm) ? null : v / lambda_mm;
  const h50 = hOver(stats.edge_mm_p50), h95 = hOver(stats.edge_mm_p95);

  const rangeMin = range && range.min != null ? range.min : stats.edge_mm_p05;
  const rangeMax = range && range.max != null ? range.max : stats.edge_mm_max;
  const rangeLo = range && range.lo != null ? range.lo : stats.edge_mm_p05;
  const rangeHi = range && range.hi != null ? range.hi : stats.edge_mm_p95;
  const legendAria = `Mesh density colour ramp: ${densityNum(rangeMin)} millimetres (cool) to ` +
    `${densityNum(rangeMax)} millimetres (warm)`;

  return `
    <div class="mesh-density-row">${chips.join("")}</div>
    ${policyBits.length ? `<div class="mesh-density-row">${policyBits.join(" / ")}</div>` : ""}
    ${tagLine ? `<div class="mesh-density-row">${esc(tagLine)}</div>` : ""}
    <div class="mesh-density-legend" role="img" aria-label="${esc(legendAria)}">
      <span class="mesh-density-ramp" style="background:${HEAT_RAMP_CSS}" aria-hidden="true"></span>
      <span class="mesh-density-scale"><b>${densityNum(rangeMin)}</b> mm (cool) → <b>${densityNum(rangeMax)}</b> mm (warm)</span>
    </div>
    <div class="mesh-density-stats">
      <span>ramp spans displayed p05 <b>${densityNum(rangeLo)}</b> → p95 <b>${densityNum(rangeHi)}</b> mm; values outside are clamped.</span>
      <span>full stored mesh edge stats: p05 <b>${densityNum(stats.edge_mm_p05)}</b> / p50 <b>${densityNum(stats.edge_mm_p50)}</b> / p95 <b>${densityNum(stats.edge_mm_p95)}</b> / max <b>${densityNum(stats.edge_mm_max)}</b> mm.</span>
      ${h50 != null ? `<span>full stored mesh h/λ at ${esc(hz)} Hz: p50 <b>${densityNum(h50, 3)}</b> / p95 <b>${densityNum(h95, 3)}</b> (λ ${densityNum(lambda_mm)} mm).</span>` : ""}
    </div>
    ${decimated
      ? `<div class="alert warn" role="alert"><b>Display decimated</b> to ${esc(shown == null ? "?" : shown)} of ${esc(full == null ? "?" : full)} triangles; edge lengths describe the displayed mesh, not the solver mesh. The original ${esc(full == null ? "?" : full)} triangles and ${stats.dof_estimate != null ? "a DOF estimate of " + esc(stats.dof_estimate) : "the DOF estimate when available"} remain stated above.</div>`
      : `<div class="mesh-density-hint">No display decimation: the displayed triangles are the stored solver mesh, so these lengths describe the solver mesh as displayed.</div>`}
  `;
}

async function viewRun3D(id) {
  const ROOT = currentRoot();     // this view's own container (see route())
  skel();
  let runD, meshD;
  try { runD = await api("/api/run/" + id); }
  catch (e) { ROOT.innerHTML = errBanner("Could not load run: " + e.message); return; }
  const hash = (runD.summary || runD).best_hash || ((runD.best || {}).hash);
  if (!hash) { ROOT.innerHTML = errBanner("No best design hash for this run."); return; }
  try { meshD = await api("/api/mesh/" + id + "/" + hash); }
  catch (e) { ROOT.innerHTML = errBanner("Could not load mesh: " + e.message); return; }

  const sum = runD.summary || runD;
  const qNote = (() => { const q = String(meshD.quadrants || "1234");
    if (q === "1") return "quarter model mirrored to the full horn";
    if (q === "14" || q === "12") return "half model mirrored to the full horn";
    return "full model, no mirroring"; })();
  // Always disclose what this surface is, and whether the display decimated it — independent of
  // the density heatmap, which stays lazy. Counts come from the payload: n_tris is the stored full
  // count, tris.length / 3 is what is actually drawn.
  const meshKind = meshD.mesh_kind === "solved_mesh" ? "solved mesh"
                 : meshD.mesh_kind === "stored_mesh" ? "stored mesh"
                 : (meshD.solved === true ? "solved mesh" : "stored mesh");
  const meshKindClass = meshKind === "solved mesh" ? "good" : "warn";
  const shownTris = Math.floor(((meshD.tris || []).length) / 3);
  const fullTris = meshD.n_tris != null ? meshD.n_tris : "?";
  const decimatedNote = meshD.decimated === true
    ? `display decimated to ${shownTris} of ${fullTris} triangles` : "";
  ROOT.innerHTML = `
    <div class="stack" style="gap:16px">
      <div>
        <div class="eyebrow">3D view</div>
        <h2>${esc(sum.name || id)}</h2>
        <p class="muted" style="font-size:0.82rem">Hash: <span class="mono">${esc(hash)}</span> · ${esc(meshD.n_tris || "?")} triangles in the meshed domain (${esc(qNote)}) <span class="pill ${meshKindClass}">${esc(meshKind)}</span>${decimatedNote ? ` · <span style="color:var(--warn)">${esc(decimatedNote)}</span>` : ""}</p>
      </div>
      <div class="btn-row">
        <a class="btn" href="#/run/${esc(id)}">← Back to run</a>
        <a class="btn" href="#/run/${esc(id)}/balloon">◉ Balloon 3D</a>
      </div>
      <div class="fig-head">
        <label class="evo-opt" style="color:var(--ink)"><input type="checkbox" id="v3d-shadows" ${(() => { try { return localStorage.getItem("hl-v3d-shadows") === "0" ? "" : "checked"; } catch { return "checked"; } })()}> wall shadows</label>
      </div>
      <section class="mesh-density" aria-labelledby="mesh-density-heading">
        <div class="mesh-density-head">
          <h3 id="mesh-density-heading">Mesh density</h3>
          <span class="mesh-density-hint">colours each displayed triangle by its longest edge</span>
        </div>
        <div class="mesh-density-controls" role="group" aria-label="mesh density heatmap controls">
          <label for="v3d-density-toggle"><input type="checkbox" id="v3d-density-toggle"> Show mesh density</label>
          <label for="v3d-density-freq">Frequency</label>
          <input type="number" id="v3d-density-freq" min="1" max="100000" step="100" value="12000"
                 inputmode="numeric" aria-describedby="v3d-density-freq-hint">
          <span class="mesh-density-unit">Hz</span>
          <button type="button" id="v3d-density-reset" class="btn" disabled>Reset</button>
          <span id="v3d-density-freq-hint" class="mesh-density-hint">h/λ uses λ = 343 m/s ÷ frequency</span>
        </div>
        <div id="v3d-density-panel" class="mesh-density-panel" aria-live="polite" hidden></div>
      </section>
      <div id="view3d-wrap" data-v3d><div class="view3d-fallback">Loading 3D…</div></div>
      <p class="muted" style="font-size:0.8rem">Drag to orbit · scroll to zoom · right-drag to pan.</p>
    </div>`;

  const wrap = document.getElementById("view3d-wrap");
  const profile = (runD.best || {}).profile;
  const seedProfile = (runD.seed || {}).profile;      // dashed under best in the 2D fallback
  const shadowsBox = document.getElementById("v3d-shadows");
  const densityToggle = document.getElementById("v3d-density-toggle");
  const densityFreq = document.getElementById("v3d-density-freq");
  const densityReset = document.getElementById("v3d-density-reset");
  const densityPanel = document.getElementById("v3d-density-panel");
  let shadows = true;
  try { shadows = localStorage.getItem("hl-v3d-shadows") !== "0"; } catch {}
  if (shadowsBox) shadowsBox.checked = shadows;

  let activeDensity = null;      // the fetched density block; NEVER fetched before the user opts in
  let lastRange = null;          // {min,max,lo,hi,n} from the overlay build, reused for the legend

  await init3d(wrap, meshD, profile, seedProfile, shadows, { density: activeDensity });
  if (shadowsBox) shadowsBox.onchange = () => {
    try { localStorage.setItem("hl-v3d-shadows", shadowsBox.checked ? "1" : "0"); } catch {}
    if (wrap._dispose3d) wrap._dispose3d();
    init3d(wrap, meshD, profile, seedProfile, shadowsBox.checked, { density: activeDensity }).catch(() => {});
  };

  const clampFreq = raw => {
    if (raw == null || String(raw).trim() === "") return 12000;   // empty -> the documented default
    const n = Number(raw);
    if (!isFinite(n) || n <= 0) return 1;                         // clamp to > 0
    return Math.max(1, Math.min(100000, Math.round(n)));
  };
  const readFreq = () => {
    const hz = clampFreq(densityFreq.value);
    densityFreq.value = String(hz);
    return hz;
  };
  const paintPanel = hz => {
    if (!activeDensity) return;
    densityPanel.innerHTML = densityPanelHTML(activeDensity, meshD, hz, lastRange);
  };
  const setBusy = busy => {
    densityToggle.disabled = busy;
    densityFreq.disabled = busy;
    densityReset.disabled = busy || !activeDensity;
  };
  const turnOff = () => {
    activeDensity = null; lastRange = null;
    if (wrap._setMeshDensity) wrap._setMeshDensity(null);
    densityPanel.hidden = true;
    densityPanel.innerHTML = "";
    densityReset.disabled = true;
    densityToggle.disabled = false;
    densityFreq.disabled = false;
  };

  densityToggle.addEventListener("change", async () => {
    if (!densityToggle.checked) { turnOff(); return; }
    const hz = readFreq();
    densityReset.disabled = false;
    setBusy(true);
    densityPanel.hidden = false;
    densityPanel.innerHTML = `<p class="muted" role="status">Loading mesh density…</p>`;
    try {
      const payload = await api(`/api/mesh/${id}/${hash}?density=1&f=${hz}`);
      if (!wrap.isConnected) return;              // navigated away while the payload loaded
      const density = payload && payload.density;
      if (!density) throw new Error("the response carried no density block");
      activeDensity = density;
      const info = wrap._setMeshDensity ? wrap._setMeshDensity(density) : null;
      if (!info || info.ok !== true) {
        throw new Error(info && info.reason ? info.reason : "could not colour the displayed mesh");
      }
      lastRange = info;
      paintPanel(hz);
      setBusy(false);
    } catch (e) {
      activeDensity = null;
      if (wrap._setMeshDensity) wrap._setMeshDensity(null);
      densityToggle.checked = false;
      densityReset.disabled = true;
      setBusy(false);
      densityFreq.disabled = false;
      densityPanel.innerHTML = `<div class="alert warn" role="alert">Could not load mesh density: ${esc(e.message)}</div>`;
    }
  });

  densityFreq.addEventListener("change", () => {
    const hz = readFreq();
    paintPanel(hz);                               // h/λ is the only value that depends on f
  });
  densityFreq.addEventListener("keydown", e => {
    if (e.key === "Enter") { e.preventDefault(); densityFreq.blur(); }
  });

  densityReset.addEventListener("click", () => {
    densityToggle.checked = false;
    densityFreq.value = "12000";
    turnOff();
  });
}

// ── View 4: Compare ────────────────────────────────────────────────

async function viewCompare() {
  const ROOT = currentRoot();     // this view's own container (see route())
  skel();
  let allRuns = [];
  try { allRuns = await api("/api/runs"); } catch {}

  const hash = location.hash;
  const qaMatch = hash.match(/[?&]a=([^&]+)/);
  const qbMatch = hash.match(/[?&]b=([^&]+)/);
  const preA = qaMatch ? qaMatch[1] : "";
  const preB = qbMatch ? qbMatch[1] : "";

  const opts = compareOptionsHtml(allRuns, "", "");

  ROOT.innerHTML = `
    <div class="stack" style="gap:24px">
      <div>
        <div class="eyebrow">Compare two runs</div>
        <h2>Compare</h2>
        <p class="muted" style="font-size:0.85rem;max-width:70ch">Puts two runs' best designs side by side. Scores can only be ranked against each other when both runs use the same brief and objective version; otherwise the curves are still shown, without a verdict.</p>
      </div>
      <div class="filter-bar">
        <input id="cmp-filter" type="search" placeholder="Type to narrow both lists: name, family, brief, run id…" aria-label="filter the run lists">
        <label style="display:flex;gap:6px;align-items:center;font-size:0.85rem"><input type="checkbox" id="cmp-same-brief" checked> Run B: same brief as Run A</label>
      </div>
      <div class="compare-pickers">
        <div class="form-group">
          <label for="cmp-a">Run A</label>
          <select id="cmp-a" aria-label="run A">
            <option value="">— select —</option>${opts}
          </select>
        </div>
        <div class="form-group">
          <label for="cmp-b">Run B</label>
          <select id="cmp-b" aria-label="run B">
            <option value="">— select —</option>${opts}
          </select>
        </div>
      </div>
      <div><button id="btn-compare" class="primary">Compare</button></div>
      <div id="compare-result"></div>
    </div>`;

  if (preA) document.getElementById("cmp-a").value = preA;
  if (preB) document.getElementById("cmp-b").value = preB;
  // Narrowing keeps the current selections (an option list without the selected run re-adds it).
  const refill = () => {
    const q = document.getElementById("cmp-filter").value;
    const selA = document.getElementById("cmp-a"), selB = document.getElementById("cmp-b");
    const a = selA.value, b = selB.value;
    const runA = allRuns.find(r => r.id === a);
    const briefB = document.getElementById("cmp-same-brief").checked && runA ? (runA.brief || "") : "";
    selA.innerHTML = `<option value="">— select —</option>` + compareOptionsHtml(allRuns, q, "", a);
    selB.innerHTML = `<option value="">— select —</option>` + compareOptionsHtml(allRuns, q, briefB, b);
    selA.value = a; selB.value = b;
  };
  document.getElementById("cmp-filter").addEventListener("input", refill);
  document.getElementById("cmp-same-brief").addEventListener("change", refill);
  document.getElementById("cmp-a").addEventListener("change", refill);

  async function doCompare() {
    const a = document.getElementById("cmp-a").value;
    const b = document.getElementById("cmp-b").value;
    const res = document.getElementById("compare-result");
    if (!a || !b) { res.innerHTML = `<div class="alert warn">Select both runs.</div>`; return; }
    if (a === b) { res.innerHTML = `<div class="alert warn">Select two different runs.</div>`; return; }
    res.innerHTML = `<p class="muted">Loading…</p>`;
    let cmp;
    try { cmp = await api(`/api/compare?a=${encodeURIComponent(a)}&b=${encodeURIComponent(b)}`); }
    catch (e) { res.innerHTML = errBanner(e.message); return; }
    if (cmp.error) { res.innerHTML = errBanner(cmp.error); return; }

    const rowData = Object.entries(cmp.rows || {});
    const metricTable = rowData.length ? `
      <div class="tbl-wrap">
        <table>
          <thead><tr><th>Metric</th><th>Unit</th>
            <th class="r">max |A − B|</th><th class="r">mean |A − B|</th><th class="r">n freqs</th></tr></thead>
          <tbody>${rowData.map(([k, v]) => `<tr>
            <td>${esc(CMP_LABEL[k] || k)} <small class="mono muted">${esc(k)}</small></td><td class="mono muted">${esc(v.unit || "")}</td>
            <td class="r">${fmt(v.max, 3)}</td><td class="r">${fmt(v.mean, 3)}</td><td class="r">${esc(v.n ?? "")}</td>
          </tr>`).join("")}</tbody>
        </table>
      </div>` : "<p class='muted'>No metric data.</p>";

    const dA = cmp.a || {}, dB = cmp.b || {};
    const FA = dA.freqs || [], FB = dB.freqs || [];
    const F = FA.length ? FA : FB;
    // The brief band rides in each side's solve-group fingerprint (freqs_hz identity); fall back
    // to the historical default only when an older response carries no identity.
    const gIdent = (cmp.group_a && cmp.group_a.freqs_hz) || (cmp.group_b && cmp.group_b.freqs_hz) || {};
    const band = [gIdent.band_lo_hz ?? 700, gIdent.band_hi_hz ?? 5500];
    const xlim = freqAxisLimits(band, F);          // same full-band axis as run detail
    const f0c = Number(cmp.f0_hz ?? (cmp.target || {}).f0_hz ?? dA.f0_hz ?? dB.f0_hz);
    const f0Compare = isFinite(f0c) && f0c > 0 ? f0c : null;
    const vlines = f0Compare ? [{ x: f0Compare, color: css("--warn"), dash: true, label: "f0 " + fmtHz(f0Compare) }] : [];

    // P0 scoring truth per side (additive; absent = today's targetless compare charts). Each side
    // keeps its OWN scored target — never one run's target overlaid as if the other shared it.
    const svA = cmp.scoring_view_a || null, svB = cmp.scoring_view_b || null;
    const covA = svA && svA.coverage ? svA.coverage : null;
    const covB = svB && svB.coverage ? svB.coverage : null;
    const diA = svA && svA.di ? svA.di : null;
    const diB = svB && svB.di ? svB.di : null;
    const briefsDiffer = !!(covA && covB) && (
      covA.h_deg !== covB.h_deg || covA.v_deg !== covB.v_deg ||
      covA.below_mode !== covB.below_mode || covA.h_lo_hz !== covB.h_lo_hz ||
      covA.v_lo_hz !== covB.v_lo_hz);
    const diffBriefBanner = briefsDiffer
      ? `<div class="alert warn" role="alert">Different scored briefs — targets shown per side, never as one shared target.</div>` : "";
    // Scored target reference polylines for one plane: per-side A/B when the briefs differ, else one
    // shared scored target. Null cov on both sides -> no target lines at all (old runs unchanged).
    function cmpTargetRefs(plane) {
      const keyDeg = plane === "v" ? "v_deg" : "h_deg";
      const keyLo = plane === "v" ? "v_lo_hz" : "h_lo_hz";
      const refs = [];
      if (covA && covB && briefsDiffer) {
        if (covA[keyDeg] != null) refs.push({ pts: [[covA[keyLo] ?? xlim[0], covA[keyDeg]], [xlim[1], covA[keyDeg]]], label: "A " + covA[keyDeg] + "°" });
        if (covB[keyDeg] != null) refs.push({ pts: [[covB[keyLo] ?? xlim[0], covB[keyDeg]], [xlim[1], covB[keyDeg]]], label: "B " + covB[keyDeg] + "°" });
      } else {
        const cov = covA || covB;
        if (cov && cov[keyDeg] != null) {
          const lo = cov[keyLo] ?? xlim[0];
          refs.push({ pts: [[lo, cov[keyDeg]], [xlim[1], cov[keyDeg]]], label: "target " + (plane === "v" ? "V" : "H") + " " + cov[keyDeg] + "°" });
        }
      }
      return refs;
    }
    const sideMeanDi = (arr, lo) => {
      const vals = F.map((f, i) => [f, (arr || [])[i]]).filter(([f, v]) => v != null && isFinite(v) && f >= lo).map(([, v]) => v);
      return vals.length ? vals.reduce((a, v) => a + v, 0) / vals.length : null;
    };
    // DI level only where that side scored it; slope guides are display-only (translation-invariant).
    function cmpDiRefs() {
      const refs = [], values = [];
      const sides = [];
      if (diA) sides.push({ tag: "A", di: diA, cov: covA, arr: dA.di });
      if (diB) sides.push({ tag: "B", di: diB, cov: covB, arr: dB.di });
      // A shared brief draws one scored DI level target; differing briefs label each side's own.
      const perSideLevel = briefsDiffer;
      const levelSeen = new Set();
      for (const s of sides) {
        if (s.di.level_scored && s.di.level_db != null) {
          const key = s.di.level_db;
          if (!perSideLevel && levelSeen.has(key)) { /* shared brief: one line is enough */ }
          else {
            refs.push({ y: s.di.level_db, label: (perSideLevel ? s.tag + " " : "") + "DI level target " + fmt(s.di.level_db, 2) + " dB" });
            levelSeen.add(key);
          }
        }
        if (s.di.slope_scored && Number.isFinite(s.di.slope_db_per_dec) && s.cov && s.cov.h_lo_hz != null) {
          const lo = s.cov.h_lo_hz;
          const mean = sideMeanDi(s.arr, lo);
          if (mean != null) {
            const slope = s.di.slope_db_per_dec;
            const endY = mean + slope * (Math.log10(xlim[1]) - Math.log10(lo));
            if (!(slope === 0 && s.di.level_scored && s.di.level_db != null)) {
              refs.push({ pts: [[lo, mean], [xlim[1], endY]],
                          label: (sides.length > 1 ? s.tag + " " : "") + "slope guide " + fmt(slope, 2) + " dB/dec", dash: true });
              values.push(endY);
            }
          }
        }
      }
      return { refs, values };
    }

    // G3: solve-group distinction (C-2 additive keys). group_a/group_b carry the non-default
    // fingerprint keys (backend always included); mixed_keys lists where the sides differ — when
    // empty, no banner renders (absence = clean). The DI guard twin (plan §3.9; the CLI's own
    // refusal lives at cli.py:1065-1068): a side whose DI is not balloon-verified prints the
    // estimate note instead of implying a real balloon DI. Older responses without C-2/G-2 keys
    // simply render no group rows.
    const gA = (cmp.group_a && typeof cmp.group_a === "object") ? cmp.group_a : null;
    const gB = (cmp.group_b && typeof cmp.group_b === "object") ? cmp.group_b : null;
    const mixed = Array.isArray(cmp.mixed_keys) ? cmp.mixed_keys : [];
    const sideBadgeRow = (label, grp, prefix) => grp
      ? `<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap"><span style="font-family:var(--f-mono);font-size:0.78rem;color:var(--muted);min-width:1.2rem">${esc(label)}</span><span class="pill-row">${renderProvenanceBadges(grp, prefix)}</span></div>`
      : "";
    const badgeRows = (gA || gB)
      ? [sideBadgeRow("A", gA, "group_a."), sideBadgeRow("B", gB, "group_b.")].filter(Boolean).join("")
      : "";
    const mixedBanner = mixed.length
      ? `<div class="alert warn" role="alert"><b>These runs differ in: ${mixed.map(k => `<code class="mono">${esc(k)}</code>`).join(", ")}.</b> The J values below are shown as-is, but ranking one run over the other is not comparable when the solve groups differ.</div>`
      : "";
    const dsA = dA.di_source, dsB = dB.di_source;
    const diNote = (dsA === "cuts_estimate" || dsB === "cuts_estimate")
      ? `<p class="hint" role="note" style="margin:0"><span class="warn-text">DI: cuts estimate — not comparable</span></p>`
      : (dsA !== "balloon" || dsB !== "balloon")
        ? `<p class="hint" role="note" style="margin:0"><span class="warn-text">DI source unknown on at least one side — not comparable</span></p>`
        : "";
    // Version guard: each side names its objective definition; a cross-version pair gets the
    // explicit banner (the J values stay visible, their ranking does not travel across versions).
    const vA = cmp.objective_version_a, vB = cmp.objective_version_b;
    const versionsMixed = (typeof cmp.versions_mixed === "boolean")
      ? cmp.versions_mixed : objectiveVersionOf(vA) !== objectiveVersionOf(vB);
    const versionPills = `<div class="pill-row">
      <span class="pill">A · ${esc(jVersionLabel(vA))}</span>
      <span class="pill">B · ${esc(jVersionLabel(vB))}</span>
    </div>`;
    const versionBanner = versionsMixed
      ? `<div class="alert warn" role="alert">${J_VERSION_BANNER}</div>` : "";
    const provBlock = [versionBanner, versionPills].filter(Boolean).join("")
      + [badgeRows, mixedBanner, mountingRankWarnHtml(mixed), diNote, diffBriefBanner].filter(Boolean).join("");

    res.innerHTML = `
      <div class="stack" style="gap:20px">
        ${provBlock ? `<div class="stack" style="gap:8px" id="compare-provenance">${provBlock}</div>` : ""}
        <h3>Metric comparison</h3>
        <p class="muted" style="font-size:0.83rem">Per-frequency |A − B| on the shared grid.</p>
        ${metricTable}
        <div class="grid2">
          <div class="fig"><h3>${tip("bw", "Beamwidth")} H</h3>
            <div class="legend"><span><i style="color:var(--seed)"></i>A</span><span><i style="color:var(--best)"></i>B</span></div>
            <svg id="cmp-bwh"></svg></div>
          <div class="fig"><h3>${tip("bw", "Beamwidth")} V</h3>
            <div class="legend"><span><i style="color:var(--seed)"></i>A</span><span><i style="color:var(--best)"></i>B</span></div>
            <svg id="cmp-bwv"></svg></div>
          <div class="fig"><h3>${tip("di_db", "DI")}</h3>
            <div class="legend"><span><i style="color:var(--seed)"></i>A</span><span><i style="color:var(--best)"></i>B</span></div>
            <svg id="cmp-di"></svg></div>
          <div class="fig"><h3>${tip("on_axis", "On-axis")}</h3>
            <div class="legend"><span><i style="color:var(--seed)"></i>A</span><span><i style="color:var(--best)"></i>B</span></div>
            <svg id="cmp-axis"></svg></div>
        </div>
      </div>`;

    if (!F.length) return;

    function cmpChart(svgId, keyA, keyB, ylabel, axisSpec, extra) {
      const svg = document.getElementById(svgId);
      if (!svg) return;
      const ex = extra || {};
      const allV = [...(dA[keyA] || []), ...(dB[keyB] || []), ...(ex.values || [])].filter(v => v != null);
      if (!allV.length) return;
      const range = axisSpec ? fixedRange(axisSpec, allV) : { lo: Math.floor(Math.min(...allV) - 1), hi: Math.ceil(Math.max(...allV) + 1) };
      const ticks = axisSpec
        ? (() => { const t = []; for (let v = range.lo; v <= range.hi + 1e-9; v += axisSpec.major) t.push(+v.toFixed(4)); return t; })()
        : niceTicks(range.lo, range.hi, 5);
      chart(svg, {
        xlog: true, xlim, ylim: [range.lo, range.hi],
        yticks: ticks, xlabel: "Hz", ylabel, band, vlines,
        refLines: ex.refLines || [],
        series: [
          { pts: F.map((f, i) => [f, (dA[keyA] || [])[i] ?? null]), color: css("--seed"), w: 1.8 },
          { pts: F.map((f, i) => [f, (dB[keyB] || [])[i] ?? null]), color: css("--best"), w: 1.8 },
        ],
        markers: true,
      });
    }
    const diRefs = cmpDiRefs();
    cmpChart("cmp-bwh", "bw_h", "bw_h", "°", AXES.beamwidth, { refLines: cmpTargetRefs("h") });
    cmpChart("cmp-bwv", "bw_v", "bw_v", "°", AXES.beamwidth, { refLines: cmpTargetRefs("v") });
    cmpChart("cmp-di", "di", "di", "dB", AXES.di, diRefs);
    cmpChart("cmp-axis", "on_axis", "on_axis", "dB", AXES.onAxis);
  }

  document.getElementById("btn-compare").onclick = doCompare;
  if (preA && preB) doCompare();
}

// ── View 5: Briefs ─────────────────────────────────────────────────

// Catalog group labels, shared by the Briefs picker, the Compose wizard (step 1) and the
// Launch family picker so the same group is always capioned the same way.
const CATALOG_GROUP_LABEL = { classical: "Classical horns", hybrid: "Hybrids", organic: "Organic horns",
                              magnus: "Magnus mesher families", legacy: "Utility / legacy" };

/** "…/briefs/axi_90x90_1in.yaml" -> "axi_90x90_1in" (configs spell brief_file relative to their
 *  own directory, e.g. "../briefs/axi_90x90_1in.yaml", so matching goes by the file stem). */
function briefFileStem(f) {
  return String(f || "").replace(/\\/g, "/").split("/").pop().replace(/\.(yaml|yml)$/, "");
}

/** The /api/briefs entry a config's brief_file points at (stem match first, path fallback). */
function findBriefByFile(briefs, briefFile) {
  const stem = briefFileStem(briefFile);
  return briefs.find(x => x.name === stem) ||
         briefs.find(x => x.path === String(briefFile || "").replace(/\\/g, "/")) || null;
}

// Starting values for a brand-new brief. They mirror the shipped brief
// examples/briefs/axi_90x90_1in.yaml (coverage angles, scoring weights, 1-inch driver) with a
// wider-than-tall envelope; everything else is the schema default in config.py::load_brief.
const NEW_BRIEF_DEFAULTS = {
  target: { coverage_h_deg: 90, coverage_v_deg: 90, band_lo_hz: 500, band_hi_hz: 5500,
            di_target_db: null, di_slope_target: 0, z_min: 0 },
  weights: { cov: 1.0, rip: 1.0, di: 0.3, dislope: 0.5, flat: 0.5, load: 0.5 },
  envelope: { max_mouth_w_mm: 500, max_mouth_h_mm: 400, max_depth_mm: 250 },
  driver: { exit_radius_mm: 12.7, exit_angle_deg: 0, throat_angle_policy: "free" },
  symmetry: "hv", objective_version: 1, verify_only: false,
};

function newBriefDraft() {
  return { name: "", kind: "new", path: "", brief: {
    name: "", description: "",
    driver: { ...NEW_BRIEF_DEFAULTS.driver },
    envelope: { ...NEW_BRIEF_DEFAULTS.envelope },
    symmetry: NEW_BRIEF_DEFAULTS.symmetry,
    source: {},
    target: { ...NEW_BRIEF_DEFAULTS.target },
    weights: { ...NEW_BRIEF_DEFAULTS.weights },
    verify_only: NEW_BRIEF_DEFAULTS.verify_only,
    objective: { version: NEW_BRIEF_DEFAULTS.objective_version },
  } };
}

async function viewBriefs() {
  const ROOT = currentRoot();     // this view's own container (see route())
  skel();
  let briefs, configs = [];
  try {
    [briefs, configs] = await Promise.all([
      api("/api/briefs"),
      api("/api/configs").catch(() => []),   // the typology picker; its absence must not kill the page
    ]);
  } catch (e) { ROOT.innerHTML = errBanner(e.message); return; }
  if (ROOT !== currentRoot()) return;   // the user navigated away while the listing loaded

  if (!briefs.length) {
    ROOT.innerHTML = `<div class="stack" style="gap:20px">
      <div><div class="eyebrow">Briefs &amp; families</div><h2>Briefs</h2></div>
      <p class="muted">No briefs found.</p>
    </div>`;
    return;
  }

  // Typology picker options: grouped by catalog group, captioned with the family, disabled
  // entries kept visible (marker + disabled attribute) so their existence is never hidden.
  const byGroup = {};
  for (const c of configs) (byGroup[c.group || "Other"] = byGroup[c.group || "Other"] || []).push(c);
  let pickOpts = `<option value="">— pick a typology's brief —</option>`;
  for (const [grp, list] of Object.entries(byGroup)) {
    pickOpts += `<optgroup label="${esc(CATALOG_GROUP_LABEL[grp] || grp)}">`;
    for (const c of list) {
      const desc = c.description ? ` — ${c.description.slice(0, 60)}` : "";
      pickOpts += `<option value="${esc(c.path)}" ${c.disabled ? "disabled" : ""}>${esc(c.catalog_name || c.name)} · ${esc(c.family || "—")}${esc(desc)}${c.disabled ? " (disabled)" : ""}</option>`;
    }
    pickOpts += `</optgroup>`;
  }

  ROOT.innerHTML = `
    <div class="stack" style="gap:24px">
      <div id="briefs-seed-check">${seedCheckNoteHtml(configs)}</div>
      <div>
        <div class="eyebrow">Briefs &amp; families</div>
        <h2>Briefs</h2>
        <p class="muted" style="font-size:0.85rem">Select a brief to view or edit its parameters. Save a modified copy under a new name, start a new brief from scratch, or start from a typology's brief.</p>
      </div>
      <div style="display:flex;align-items:center;flex-wrap:wrap;gap:10px" role="toolbar" aria-label="Brief authoring">
        <button id="btn-new-brief" title="Open the editor with schema-safe defaults">New brief</button>
        <label for="typo-pick" class="form-label" style="font-family:var(--f-mono);font-size:0.8rem;color:var(--muted)">Start from typology</label>
        <select id="typo-pick" style="font:inherit;font-size:0.88rem;background:var(--bg);color:var(--ink);border:1px solid var(--rule);border-radius:5px;padding:6px 10px;min-width:260px;max-width:100%">${pickOpts}</select>
        <span id="typo-pick-msg" class="hint" role="status"></span>
      </div>
      ${configs.length ? "" : `<p class="hint">Typology list unavailable — New brief still works.</p>`}
      <input type="search" id="briefs-filter" class="briefs-filter" placeholder="Filter briefs by name or source…" aria-label="Filter briefs">
      <div id="briefs-list" class="briefs-groups"></div>
      <div id="brief-detail"></div>
    </div>`;

  wireSeedCheck("briefs-seed-check", configs, null);
  const listEl = document.getElementById("briefs-list");
  // Grouped by where the brief came from (your own first, then shipped, then dated sets newest
  // first), each group alphabetical; the filter narrows by name or source as you type.
  const kindRank = k => k === "user" ? 0 : k === "shipped" ? 1 : 2;
  const renderBriefTiles = () => {
    const q = (document.getElementById("briefs-filter")?.value || "").trim().toLowerCase();
    const groups = new Map();
    for (const b of briefs) {
      if (q && !String(b.name).toLowerCase().includes(q) && !String(b.kind || "").toLowerCase().includes(q)) continue;
      const k = String(b.kind || "other");
      if (!groups.has(k)) groups.set(k, []);
      groups.get(k).push(b);
    }
    const keys = [...groups.keys()].sort((a, b) => kindRank(a) - kindRank(b) || b.localeCompare(a));
    listEl.innerHTML = "";
    if (!keys.length) { listEl.innerHTML = `<p class="muted">No brief matches “${esc(q)}”.</p>`; return; }
    for (const k of keys) {
      const sec = document.createElement("section");
      sec.className = "briefs-group";
      const label = k === "user" ? "Your briefs" : k === "shipped" ? "Shipped with hornlab" : k;
      sec.innerHTML = `<h3 class="briefs-group-h">${esc(label)} <span class="muted mono">${groups.get(k).length}</span></h3><div class="briefs-grid"></div>`;
      const grid = sec.querySelector(".briefs-grid");
      groups.get(k).sort((a, b) => String(a.name).localeCompare(String(b.name))).forEach(b => {
        const btn = document.createElement("button");
        btn.className = "card brief-tile";
        btn.innerHTML = `<div class="brief-tile-name">${brk(b.name)}</div>`;
        btn.title = `${b.name} · ${b.kind}`;
        btn.onclick = () => showBriefDetail(b, briefs);
        grid.appendChild(btn);
      });
      listEl.appendChild(sec);
    }
  };
  renderBriefTiles();
  document.getElementById("briefs-filter")?.addEventListener("input", renderBriefTiles);

  document.getElementById("btn-new-brief").onclick = async () => {
    await showBriefDetail(newBriefDraft(), briefs, { mode: "new", scroll: true });
  };

  const pickSel = document.getElementById("typo-pick");
  const pickMsg = document.getElementById("typo-pick-msg");
  pickSel.onchange = async e => {
    pickMsg.textContent = "";
    const c = configs.find(c => c.path === e.target.value);
    if (!c) return;
    if (!c.brief_file) {
      pickMsg.textContent = `${c.catalog_name || c.name} has no brief_file configured — use New brief instead.`;
      e.target.value = "";
      return;
    }
    const br = findBriefByFile(briefs, c.brief_file);
    if (!br) {
      pickMsg.textContent = `Brief file ${c.brief_file} was not found among the briefs on this page.`;
      e.target.value = "";
      return;
    }
    await showBriefDetail(br, briefs, { mode: "typology", origin: c, scroll: true });
  };

  if (briefs.length) showBriefDetail(briefs[0], briefs);
}

async function showBriefDetail(b, allBriefs, opts = {}) {
  const isNew = opts.mode === "new";
  // Briefs page mounts into #brief-detail; the Compose wizard reuses this exact form via opts.mount.
  const det = opts.mount ? document.getElementById(opts.mount) : document.getElementById("brief-detail");
  if (!det) return;
  det.innerHTML = `<p class="muted">Loading…</p>`;
  const br = b.brief || {};
  const tgt = br.target || {};
  const wt = br.weights || {};
  const env = br.envelope || {};
  const drv = br.driver || {};

  // 5500 Hz is the search ceiling on the 8 GB RTX 4060 (mesh dof cap, TOOLCHAIN.md) — a practical
  // hardware note, NOT a schema rule: the schema accepts any band_hi above band_lo, and the
  // verify-only *_12k briefs run at 12000. Values are saved as typed, never clamped.
  const bandHiOver = (tgt.band_hi_hz || 0) > 5500;
  const bandHiWarn = bandHiOver
    ? `<span class="warn-text">⚠ band_hi above 5500 Hz — beyond the 8 GB GPU dof cap: verify-only territory (like the *_12k briefs), not search</span>` : "";

  const pol = drv.throat_angle_policy;                    // "pin" | "free" | absent
  const objVer = (br.objective || {}).version ?? 1;
  // band_hz must be an array of rows; a hand-edited brief may carry anything (list_briefs does no
  // validation) — a non-array is disclosed, never allowed to break the form mid-render.
  const fwRaw = (tgt.freq_weights || {}).band_hz;
  const fwRows = Array.isArray(fwRaw) ? fwRaw.filter(r => Array.isArray(r) && r.length >= 1).map(r => r.map(v => v == null ? "" : String(v))) : [];
  const fwBadNote = !Array.isArray(fwRaw) ? `<div class="hint" style="margin-bottom:6px"><span class="warn-text">⚠ this brief's target.freq_weights.band_hz is not a list of rows — not editable here (fix the YAML)</span></div>` : "";

  const headTitle = isNew ? "New brief" : esc(b.name);
  const kindLabel = isNew ? "new (unsaved)" : b.kind;
  const provenance = (opts.mode === "typology" && opts.origin)
    ? `<p class="hint" style="font-size:0.8rem;margin:4px 0 0" role="note">Starting point loaded: <b>${esc(opts.origin.catalog_name || opts.origin.name)}</b> names this brief as its brief_file — catalog group ${esc(opts.origin.group || "—")}, family ${esc(opts.origin.family || "—")}. The typology itself is unchanged; saving below writes your own copy.</p>`
    : "";

  const INPUT_CSS = "font:inherit;font-size:0.88rem;background:var(--bg);color:var(--ink);border:1px solid var(--rule);border-radius:5px;padding:6px 10px;max-width:100%";

  det.innerHTML = `
    <div class="stack" style="gap:20px">
      <hr class="sep">
      <div>
        <h3>${headTitle} <span class="pill" style="font-size:0.7rem;border-color:var(--muted);color:var(--muted)">${esc(kindLabel)}</span></h3>
        ${isNew ? "" : `<p class="muted" style="font-size:0.85rem">${esc(br.description || "")}</p>`}
        ${isNew ? "" : `<p class="muted mono" style="font-size:0.75rem">${esc(b.path || "")}</p>`}
        ${provenance}
      </div>
      <form id="brief-form" class="stack" style="gap:20px">

        <fieldset>
          <legend>Identity &amp; symmetry</legend>
          <div class="form-grid">
            <label for="brf-desc">Description</label>
            <div><input id="brf-desc" type="text" value="${esc(br.description || "")}" placeholder="what this brief is for"
              style="${INPUT_CSS};width:min(420px,100%)">
              <div class="hint">Stored in the brief YAML (free text, may be empty)</div></div>
            <label for="brf-sym">Symmetry</label>
            <div><select id="brf-sym" style="${INPUT_CSS};width:220px">
                <option value="hv" ${br.symmetry !== "axisymmetric" ? "selected" : ""}>hv — H and V may differ</option>
                <option value="axisymmetric" ${br.symmetry === "axisymmetric" ? "selected" : ""}>axisymmetric — body of revolution</option>
              </select>
              <div class="hint">The server refuses axisymmetric briefs with unequal coverage: "an axisymmetric brief needs coverage_h_deg == coverage_v_deg"</div></div>
            <label for="brf-verify-only">verify_only</label>
            <div><input id="brf-verify-only" type="checkbox" ${br.verify_only ? "checked" : ""}>
              <div class="hint">verify_only briefs are refused by search/run/campaign — only <code>verify --brief</code> uses them (the 12 kHz briefs work this way)</div></div>
            <label for="brf-obj">Objective version</label>
            <div><select id="brf-obj" style="${INPUT_CSS};width:220px">
                ${objectiveVersionOptionsHtml(objVer)}
              </select>
              <div class="hint">J is only comparable inside one version. v1 legacy; v2 detrended; v3 masks everything below the brief's scoring floor f0 (target.f0_hz); v4 tolerance-normalised; v5 MEH system; v6 loading_smooth (Le Cléac'h); v7 loading + CD gates (hi-fi/PA). The default for a new brief stays v1.</div></div>
          </div>
        </fieldset>

        <fieldset>
          <legend>Target</legend>
          <div class="form-grid">
            <label for="brf-cov-h">${tip("bw", "Coverage H")} °</label>
            <div><input id="brf-cov-h" type="number" step="1" min="5" max="180" value="${tgt.coverage_h_deg ?? 90}">
              <div class="hint">Horizontal −6 dB coverage angle in degrees (5–180)</div></div>
            <label for="brf-cov-v">${tip("bw", "Coverage V")} °</label>
            <div><input id="brf-cov-v" type="number" step="1" min="5" max="180" value="${tgt.coverage_v_deg ?? 90}">
              <div class="hint">Vertical −6 dB coverage angle in degrees</div></div>
            <label for="brf-blo">${tip("band", "Band low")} Hz</label>
            <div><input id="brf-blo" type="number" step="10" min="100" value="${tgt.band_lo_hz ?? 700}">
              <div class="hint">Lowest scored frequency</div></div>
            <label for="brf-bhi">${tip("band", "Band high")} Hz</label>
            <div>
              <input id="brf-bhi" type="number" step="100" value="${tgt.band_hi_hz ?? 5500}">
              <div class="hint" id="bhi-warn">${bandHiWarn || "5500 Hz is the practical search ceiling on the 8 GB RTX 4060; higher values are saved as typed and belong to verify-only passes"}</div>
            </div>
            <label for="brf-di">${tip("di_db", "DI target")} dB</label>
            <div><input id="brf-di" type="number" step="0.1" value="${tgt.di_target_db ?? ""}" placeholder="auto from coverage">
              <div class="hint">Leave blank to derive from coverage angles</div></div>
            <label for="brf-dislope">${tip("dislope", "DI slope target")}</label>
            <div><input id="brf-dislope" type="number" step="0.01" value="${tgt.di_slope_target ?? 0}">
              <div class="hint">0 = constant DI (dB/decade). This is a DI-shape target ONLY — H/V coverage targets stay constant. The scored low-frequency behaviour comes from cov_below_f0 (mask / one-sided) and v6 cov_pat, not from this slope. v9 briefs use target.coverage_profile (corridor or target mode) for the H/V envelope; the DI slope target stays a separate slope-only term.</div></div>
            <label for="brf-zmin">${tip("load", "Loading threshold")} z_min</label>
            <div><input id="brf-zmin" type="number" step="0.05" min="0" max="1" value="${tgt.z_min ?? 0}">
              <div class="hint">Lowest scored frequency loading threshold — the throat-impedance floor the load term scores below (classical briefs use 0.7, default 0)</div></div>
          </div>
        </fieldset>

        <fieldset>
          <legend>Weights <span class="muted" style="font-size:0.72rem;font-weight:400;text-transform:none;letter-spacing:0">(relative importance — 0 turns a term off)</span></legend>
          <div class="form-grid">
            ${TERM_ORDER.map(k => `<label for="brf-w-${k}">${tip(k)}</label>
              <div><input id="brf-w-${k}" type="number" step="0.1" min="0" value="${wt[k] ?? DEFW[k]}">
                <div class="hint" style="font-size:0.72rem">${GLOSSARY[k]?.short || ""}</div></div>`).join("")}
          </div>
        </fieldset>

        <fieldset>
          <legend>Size envelope</legend>
          <div class="form-grid">
            <label for="brf-mw">Max mouth width mm</label>
            <input id="brf-mw" type="number" step="1" value="${env.max_mouth_w_mm ?? 360}">
            <label for="brf-mh">Max mouth height mm</label>
            <input id="brf-mh" type="number" step="1" value="${env.max_mouth_h_mm ?? 360}">
            <label for="brf-md">Max depth mm</label>
            <input id="brf-md" type="number" step="1" value="${env.max_depth_mm ?? 220}">
            <span class="form-label" style="color:var(--muted)">Note</span>
            <div class="hint">Width and height are independent — a wider-than-tall mouth is legal for every symmetry value</div>
          </div>
        </fieldset>

        <fieldset>
          <legend>Driver</legend>
          <div class="form-grid">
            <label for="brf-er">Exit radius mm</label>
            <div><input id="brf-er" type="number" step="0.1" value="${drv.exit_radius_mm ?? 12.7}">
              <div class="hint">Radius of the driver's throat exit</div></div>
            <label for="brf-ea">Exit angle °</label>
            <div><input id="brf-ea" type="number" step="0.1" value="${drv.exit_angle_deg ?? 5.0}">
              <div class="hint">Half-angle of the exit cone</div></div>
            <label for="brf-pol">Throat angle policy</label>
            <div><select id="brf-pol" style="${INPUT_CSS};width:340px;max-width:100%">
                <option value="" ${pol == null ? "selected" : ""}>— not set (each family keeps its own throat behaviour) —</option>
                <option value="free" ${pol === "free" ? "selected" : ""}>free — throat angle stays searchable</option>
                <option value="pin" ${pol === "pin" ? "selected" : ""}>pin — throat angle pinned to the driver exit angle</option>
              </select>
              <div class="hint">pin exists so every family competes on the same throat; absent key = exactly the pre-pin behaviour</div></div>
          </div>
        </fieldset>

        <details id="brf-advanced" style="border:1px solid var(--rule);border-radius:6px;padding:10px 14px">
          <summary style="cursor:pointer;font-family:var(--f-mono);font-size:0.78rem;color:var(--accent)">Advanced — frequency weights${br.grid ? " · grid carried through" : ""}</summary>
          <div class="stack" style="gap:8px;margin-top:10px">
            <div>
              ${fwBadNote}
              <div class="hint" style="margin-bottom:6px"><code>target.freq_weights</code> — one row per frequency slice: lo_hz, hi_hz, weight. A frequency gets the product of every slice containing it; empty means no weighting. Checked here (non-negative numbers, lo &lt; hi), then re-validated by the server on save.</div>
              <div id="brf-fw-rows" class="stack" style="gap:6px"></div>
              <button type="button" id="brf-fw-add" style="margin-top:8px">+ Add frequency-weight row</button>
              <div id="brf-fw-msg" style="margin-top:6px"></div>
            </div>
            ${br.grid ? `<div class="hint">grid: verify_points_per_octave ${esc(String(br.grid.verify_points_per_octave ?? "—"))} — carried through unchanged (edit the YAML for another value)</div>` : ""}
            <div class="hint">source: cap ${esc(String((br.source || {}).cap ?? "auto"))} — carried through unchanged</div>
          </div>
        </details>

        <div>
          <div style="display:flex;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px">
            <input id="brf-save-name" type="text" placeholder="new-brief-name"
              pattern="[A-Za-z0-9_-]{1,64}" title="Letters, digits, _ and - only (max 64)"
              aria-label="save as name"
              style="${INPUT_CSS};width:180px">
            <button type="button" id="btn-save-brief" class="primary">Save as new brief</button>
          </div>
          <div class="hint">Name: letters, digits, _ and - only (max 64 characters)</div>
          <div id="brief-save-msg" style="margin-top:8px"></div>
        </div>

        ${isNew ? `<p class="hint" style="margin:0" role="note">Starting values follow the shipped brief <code>examples/briefs/axi_90x90_1in.yaml</code> (coverage angles, scoring weights, band top 5500); the 500 × 400 × 250 mm envelope is wider than tall like your own briefs and band low 500 Hz is the compose default; every other field is the schema default. All of it is editable.</p>` : ""}

      </form>

      ${(isNew || opts.hideFamilies) ? "" : `
      <div>
        <h4 style="margin-bottom:8px">Families compatible with this brief</h4>
        <button id="btn-families">Show compatible families</button>
        <pre class="families-out" id="families-out" style="display:none"></pre>
      </div>`}
    </div>`;

  // Frequency-weight rows (target.freq_weights). Collapsed by default; values persist as typed.
  const fwBox = document.getElementById("brf-fw-rows");
  function addFwRow(r = ["", "", ""]) {
    const div = document.createElement("div");
    div.className = "fw-row";
    div.style.cssText = "display:flex;gap:8px;align-items:center;flex-wrap:wrap";
    div.innerHTML = `
      <input type="number" class="fw-lo" min="0" step="1" aria-label="freq weight lo_hz" placeholder="lo_hz" style="${INPUT_CSS};width:104px" value="${esc(r[0] ?? "")}">
      <span class="muted" aria-hidden="true">–</span>
      <input type="number" class="fw-hi" min="0" step="1" aria-label="freq weight hi_hz" placeholder="hi_hz" style="${INPUT_CSS};width:104px" value="${esc(r[1] ?? "")}">
      <span class="muted" aria-hidden="true">×</span>
      <input type="number" class="fw-w" min="0" step="0.1" aria-label="freq weight weight" placeholder="weight" style="${INPUT_CSS};width:84px" value="${esc(r[2] ?? "")}">
      <button type="button" class="fw-del" aria-label="Remove this frequency-weight row" title="Remove this row">✕</button>`;
    div.querySelector(".fw-del").onclick = () => div.remove();
    fwBox.appendChild(div);
  }
  fwRows.forEach(r => addFwRow(r));
  document.getElementById("brf-fw-add").onclick = () => addFwRow();

  // Band-hi note (honest, no clamp): the value is saved exactly as typed.
  document.getElementById("brf-bhi").addEventListener("input", e => {
    const v = +e.target.value;
    const warnEl = document.getElementById("bhi-warn");
    if (v > 5500) {
      warnEl.innerHTML = `<span class="warn-text">⚠ band_hi above 5500 Hz — beyond the 8 GB GPU dof cap (verify-only territory); saved as typed, no clamp</span>`;
    } else {
      warnEl.textContent = "5500 Hz is the practical search ceiling on the 8 GB RTX 4060; higher values are saved as typed and belong to verify-only passes";
    }
  });

  // Save brief
  document.getElementById("btn-save-brief").onclick = async () => {
    const name = document.getElementById("brf-save-name").value.trim();
    const msg = document.getElementById("brief-save-msg");
    if (!name) { msg.innerHTML = `<div class="alert warn">Enter a brief name.</div>`; return; }
    if (!/^[A-Za-z0-9_-]{1,64}$/.test(name)) {
      msg.innerHTML = `<div class="alert error">Name must be letters, digits, _ and - only (max 64).</div>`; return;
    }
    // Frequency-weight rows: numbers, non-negative, lo < hi — client-side only; the server
    // (config.load_brief) re-validates for real and its error is shown verbatim below.
    const fw = [];
    let fwErr = "";
    for (const row of document.querySelectorAll("#brf-fw-rows .fw-row")) {
      const lo = row.querySelector(".fw-lo").value.trim(),
            hi = row.querySelector(".fw-hi").value.trim(),
            w  = row.querySelector(".fw-w").value.trim();
      if (lo === "" && hi === "" && w === "") continue;
      const L = +lo, H = +hi, W = +w;
      if (lo === "" || hi === "" || w === "" || !Number.isFinite(L) || !Number.isFinite(H) || !Number.isFinite(W))
        fwErr = "Every frequency-weight row needs numbers for lo_hz, hi_hz and weight.";
      else if (L < 0 || H < 0 || W < 0)
        fwErr = "Frequency-weight rows must be non-negative.";
      else if (L >= H)
        fwErr = "lo_hz must be below hi_hz in every frequency-weight row.";
      else fw.push([L, H, W]);
    }
    const fwMsg = document.getElementById("brf-fw-msg");
    if (fwErr) {
      fwMsg.innerHTML = `<span class="warn-text">⚠ ${esc(fwErr)}</span>`;
      msg.innerHTML = `<div class="alert warn">Fix the advanced frequency-weight rows before saving.</div>`;
      document.getElementById("brf-advanced").open = true;
      return;
    }
    fwMsg.textContent = "";
    const newBrief = {
      name,
      description: document.getElementById("brf-desc").value.trim(),
      driver: { exit_radius_mm: +document.getElementById("brf-er").value,
                exit_angle_deg: +document.getElementById("brf-ea").value,
                throat_angle_policy: document.getElementById("brf-pol").value || null },
      envelope: { max_mouth_w_mm: +document.getElementById("brf-mw").value,
                  max_mouth_h_mm: +document.getElementById("brf-mh").value,
                  max_depth_mm: +document.getElementById("brf-md").value },
      symmetry: document.getElementById("brf-sym").value,
      source: br.source || {},
      target: {
        coverage_h_deg: +document.getElementById("brf-cov-h").value,
        coverage_v_deg: +document.getElementById("brf-cov-v").value,
        band_lo_hz: +document.getElementById("brf-blo").value,
        band_hi_hz: +document.getElementById("brf-bhi").value,     // no clamp: the server validates for real
        di_target_db: document.getElementById("brf-di").value === "" ? null : +document.getElementById("brf-di").value,
        di_slope_target: +document.getElementById("brf-dislope").value,
        z_min: +document.getElementById("brf-zmin").value,
        ...(fw.length ? { freq_weights: { band_hz: fw } } : {}),   // absent = no weighting (schema default)
      },
      weights: Object.fromEntries(TERM_ORDER.map(k => [k, +document.getElementById(`brf-w-${k}`).value])),
      verify_only: document.getElementById("brf-verify-only").checked,
      objective: { version: +document.getElementById("brf-obj").value },
      ...(br.grid ? { grid: br.grid } : {}),                       // carried through, never silently dropped
    };
    const r = await post("/api/brief", { name, brief: newBrief });
    if (r.error) msg.innerHTML = `<div class="alert error">${esc(r.error)}</div>`;
    else {
      msg.innerHTML = `<div class="alert info">Saved to ${esc(r.path || name)}</div>`;
      if (opts.onSaved) opts.onSaved(r.path || "", name);   // Compose wizard holds the saved path
    }
  };

  if (!isNew && !opts.hideFamilies) {
    // Show families
    document.getElementById("btn-families").onclick = async () => {
      const pre = document.getElementById("families-out");
      pre.style.display = "block";
      pre.textContent = "Loading…";
      try {
        const r = await api("/api/families?brief=" + encodeURIComponent(b.name));
        pre.textContent = r.text || "(no output)";
      } catch (e) { pre.textContent = "Error: " + e.message; }
    };
  }

  if (opts.scroll) det.scrollIntoView({ behavior: "smooth", block: "start" });
}

// ── View 5b: Compose — typology-first run builder ──────────────────
// Owner UX direction (2026-10-25): pick the shapes first, then the brief constraints, then the
// run shape. The wizard never builds the argv itself — POST /api/preview returns the exact
// command jobs.py would run and POST /api/jobs launches it (both allow-listed server-side).

const COMPOSE_KIND_HINTS = {
  "dry-run": "Meshes the starting design only — no solve, no GPU. The cheap check that the brief + typology combo loads.",
  "run": "One GPU solve of the starting design — minutes.",
  "search": "CMA-ES optimization on the GPU — needs the GPU free. Blank budget = the engine default of 60 evaluations.",
};

const COMPOSE_TIER_HINTS = {
  "dry-run": "Meshes each picked family's starting design only — no solve, no GPU. Seconds.",
  "screen": "One search per family — budget max(40, 10×searchable knobs), 1 seed. Minutes.",
  "compare": "Two seeds per family — budget max(150, 25×searchable knobs). Needed to claim one family beats another. Hours.",
};

const EDITOR_SELECT_CSS = "font:inherit;font-size:0.88rem;background:var(--bg);color:var(--ink);border:1px solid var(--rule);border-radius:5px;padding:6px 10px;max-width:100%;min-width:280px";

// ── Compose hybrid disclosure + seed preview (owner ask 2026-10-25, display-only) ─────────────
// The additive /api/configs keys (gui/data.py list_configs, verbatim yaml passthroughs) are
//   generator_block — the config's real generator dict/list (absent when the config has none)
//   seed_params     — the config's seed geometry dict (absent when empty)
// Both are read defensively in the view and rendered DISPLAY-ONLY: the compose POST body keeps
// exactly the field set jobs.build_argv reads (config/brief/budget/cma_seed for single runs,
// brief/families/tier for campaigns) — the pairing pinned by
// tests/test_gui_brief_authoring.py::test_campaign_budget_and_seeds_are_not_gui_plumbed.
// Pure helpers, exported for offline node tests (same precedent as renderProvenanceBadges).

// Composite generator families, detected from the block's OWN generator name key — never from
// config names, catalog titles or descriptions.
const COMPOSITE_GENERATOR_NAMES = ["splice", "blend", "throat_blend", "hybrid"];

/** The distinct contributing generators a composite generator block names (["osse", "tractrix"],
 *  ["grid rows (lecleach)"]), or [] when the block is absent / an unexpected shape / one same-type
 *  profile. Reads SHAPES only; nothing derivable means nothing is captioned. Order of the
 *  contributors follows the block's own section order (H before V, base before blend). */
function hybridContributors(gb) {
  const isObj = x => !!x && typeof x === "object" && !Array.isArray(x);
  const typeOf = s => isObj(s) && typeof s.type === "string" ? s.type : "";
  if (!isObj(gb) && !Array.isArray(gb)) return "";                    // absent / unexpected shape: caption nothing

  const out = [];
  const push = t => { if (t && !out.includes(t)) out.push(t); };      // distinct + order-stable

  if (Array.isArray(gb)) {                     // generator given as a list: each entry is a section
    gb.forEach(e => { if (isObj(e)) push(typeof e.name === "string" ? e.name : typeOf(e)); });
    if (out.length >= 2 ||
        (out.length === 1 && COMPOSITE_GENERATOR_NAMES.includes(out[0])))
      return out;
    return [];                                 // one nondescript section: not a mix
  }

  const gname = typeof gb.name === "string" ? gb.name : "";
  const h = isObj(gb.profile_h) ? gb.profile_h : null;
  const v = isObj(gb.profile_v) ? gb.profile_v : null;
  const hType = typeOf(h), vType = typeOf(v);

  // grid rows block: the row definitions ARE the contributors
  if (gb.rows != null) {
    const parts = [];
    if (Array.isArray(gb.rows))
      gb.rows.forEach(r => { if (isObj(r)) { const t = typeof r.name === "string" ? r.name : typeOf(r); if (t && !parts.includes(t)) parts.push(t); } });
    else if (isObj(gb.rows) && typeof gb.rows.type === "string") parts.push(gb.rows.type);
    push(parts.length ? `grid rows (${parts.join(" + ")})` : "grid rows");
  }
  // splice profile: the spliced parents are named under first/second
  const sp = (hType === "splice" && h) || (vType === "splice" && v) || null;
  if (sp) {
    push(typeOf(sp.first)); push(typeOf(sp.second));
    if (!out.length) push("splice");               // splice named without parents: the profile itself
  }
  // blend section beside a profile: base profile + blend profile name the two mixed generators
  const blend = (isObj(gb.blend_h) ? gb.blend_h : null) || (isObj(gb.blend_v) ? gb.blend_v : null) || null;
  if (blend) {
    push(hType); push(typeOf(blend));
    if (!out.length) push(gname);                  // blend without a typed base: the name says it
  }
  // per-plane hybrid: two DIFFERENT profile laws; same-type planes are one construction, not a mix
  if (hType && vType && hType !== vType) { push(hType); push(vType); }

  // composite-family name with no other derivable contributor: prefer the profile it does name,
  // fall back to the family name itself — never caption nothing silently for a named composite
  if (!out.length && COMPOSITE_GENERATOR_NAMES.includes(gname)) push(hType || vType || gname);
  return out;
}

/** The step-1 row caption for a config whose generator block is a composite, or "" plainly
 *  (absent / unexpected block / single-profile construction keeps the row exactly as today). */
/**
 * The step-1 caption for one generator block, honest by construction: a real MIX
 * (splice parents / blend section / two different plane laws) captions "hybrid — A + B";
 * a single-construction rows kind captions "rows — {types}" (a rows kind is one
 * construction on shaped stations, not a hybrid of generators). Or [] when the block is
 * absent / an unexpected shape / one same-type construction — never invented wording. */
function hybridCaptionFromBlock(gb) {
  const c = hybridContributors(gb);
  if (!c.length) return "";
  if (typeof gb === "object" && gb && gb.rows != null) {
    // a grid rows kind is ONE construction on shaped stations, not a hybrid of generators —
    // caption it "rows — {types}"; strip the redundant "grid rows (...)" wrapper the
    // contributors push (the empty-rows case captions "rows — grid").
    const types = c.map(s => String(s).replace(/^grid rows(?: \((.+)\))?$/, "$1"))
      .filter(Boolean).join(" + ");
    return types ? `rows — ${types}` : "rows — grid";
  }
  return `hybrid — ${c.join(" + ")}`;
}

/** One seed-preview value: numbers through the house trim, scalars as text, nested values
 *  compacted to JSON — never "[object Object]". Pure. */
function seedPreviewValue(v) {
  if (typeof v === "number") return _trimNum(v);
  if (v == null || typeof v !== "object") return String(v);
  try { return JSON.stringify(v); } catch { return String(v); }
}

const SEED_PREVIEW_MAX_ROWS = 8;

/** The seed-preview knob rows for ONE config (pure; "" when the config carries no seed_params
 *  — the panel appears only when the config really has seed geometry). Caps the listing at
 *  SEED_PREVIEW_MAX_ROWS with a literal "+N more" honesty tail. */
function seedRowsHtml(config) {
  const cfg = (config && typeof config === "object" && !Array.isArray(config)) ? config : null;
  const sp = cfg ? cfg.seed_params : null;
  if (!sp || typeof sp !== "object" || Array.isArray(sp)) return "";
  const knobs = Object.keys(sp);
  if (!knobs.length) return "";
  // naming matches the panel heading (catalog_name wins); the raw key stays the visible cell
  // text, hover carries the catalog's label [unit], meaning and search range (P9).
  const nm = (typeof cfg.catalog_name === "string" && cfg.catalog_name) ||
             (typeof cfg.name === "string" ? cfg.name : "");
  return knobs.slice(0, SEED_PREVIEW_MAX_ROWS).map(k =>
    `<tr><td>${paramTipHtml(nm, k, k)}</td><td class="r">${esc(seedPreviewValue(sp[k]))}</td></tr>`
  ).join("") + (knobs.length > SEED_PREVIEW_MAX_ROWS
    ? `<tr><td colspan="2">+${knobs.length - SEED_PREVIEW_MAX_ROWS} more seed knobs — the config's own yaml carries them</td></tr>`
    : "");
}

/** The compose seed panel for ONE config (pure; "" when it carries no seed_params): knob/value
 *  table + the honest caption. Preview only — renders the config's own seed_params, alters no
 *  payload (see the display-only rule above). */
function seedPanelHtml(config) {
  const rows = seedRowsHtml(config);
  if (!rows) return "";
  const cfg = (config && typeof config === "object" && !Array.isArray(config)) ? config : {};
  const nm = (typeof cfg.catalog_name === "string" && cfg.catalog_name) ||
             (typeof cfg.name === "string" ? cfg.name : "");
  return `<div class="card" style="border:1px solid var(--rule);padding:8px 10px" role="note">
    <h4 style="margin:0 0 6px">Seed preview — ${esc(nm)}</h4>
    <table class="compact" aria-label="config seed geometry (preview only)"><thead><tr><th>seed knob</th><th class="r">value</th></tr></thead><tbody>${rows}</tbody></table>
    <p class="hint" style="margin:6px 0 0">the seed the search starts from — bounds stay the config's own. Preview from the config's own seed_params — display-only, nothing here is sent.</p>
  </div>`;
}

export { hybridContributors, hybridCaptionFromBlock, seedPreviewValue, seedRowsHtml, seedPanelHtml };

async function viewCompose() {
  const ROOT = currentRoot();     // this view's own container (see route())
  skel("Loading typologies and briefs…");
  let briefs = [], configs = [], statusData = null, configsOk = true;
  try {
    statusData = await api("/api/status");
    briefs = await api("/api/briefs");
    configs = await api("/api/configs").catch(() => (configsOk = false, []));
  } catch (e) { ROOT.innerHTML = errBanner(e.message); return; }
  if (ROOT !== currentRoot()) return;
  await loadParamCatalog();       // P9: seed-preview knob hover docs; failure degrades to raw keys
  const gpuLock = (statusData && statusData.gpu_lock) || null;
  const gpuBusy = !!(gpuLock && gpuLock.alive);

  const S = {
    picks: new Set(),              // config paths
    briefMode: null,               // null | "new" | "typology" | "existing"
    briefPath: null,               // repo-relative brief path or null until saved/chosen
    briefLabel: "",
    runKind: "dry-run",            // single-config run type
    tier: "dry-run",               // campaign tier
    busyReason: null,              // server's gpu_busy string from the latest preview
  };

  const FAM_RE = /^[a-z0-9_]+(,[a-z0-9_]+)*$/;   // jobs.py FAMILIES (client pre-check only)
  const symLabel = c => c.symmetry === "axisymmetric" ? "axisymmetric" : "H/V";

  ROOT.innerHTML = `
    <div class="stack" style="gap:24px">
      <div id="cmp-seed-check">${seedCheckNoteHtml(configs)}</div>
      <div>
        <div class="eyebrow">New run</div>
        <h2>Compose a run</h2>
        ${newRunModeHtml("compose")}
        <p style="font-size:0.9rem;margin:10px 0 4px"><b>Recommended way to start work.</b> Build a run step by step. Experienced users with a saved config can use <a href="#/launch">Quick launch</a> instead.</p>
        <p class="muted" style="font-size:0.85rem">Shape first (which typologies), then the brief (the objective they are scored against), then the run. Every choice shows its exact command before anything executes — nothing is launched from here without a preview.</p>
      </div>

      <fieldset>
        <legend>1 · Shape — pick the typologies</legend>
        <div class="stack" style="gap:10px">
          <div style="display:flex;align-items:center;flex-wrap:wrap;gap:10px">
            <span id="cmp-shape-summary" class="hint" role="status">0 picked — pick at least one typology.</span>
            <span id="cmp-shape-note" class="hint" role="status"></span>
            <button type="button" id="cmp-clear" hidden>Clear picks</button>
          </div>
          ${configsOk ? `<div id="cmp-shapes" class="fam-picker"></div><div id="cmp-seed-panel" class="stack" style="gap:10px" aria-live="polite"></div>`
                      : `<p class="muted">Typology list unavailable — compose on the Briefs page or reuse an existing brief in step 2.</p>`}
        </div>
      </fieldset>

      <fieldset>
        <legend>2 · Brief — the objective the shape is scored against</legend>
        <div class="stack" style="gap:12px">
          <div class="btn-row" role="radiogroup" aria-label="brief source">
            <button type="button" class="job-type-btn" data-src="new" aria-pressed="false">New from scratch</button>
            <button type="button" class="job-type-btn" data-src="typology" aria-pressed="false">From a typology's brief</button>
            <button type="button" class="job-type-btn" data-src="existing" aria-pressed="false">Reuse an existing brief</button>
          </div>
          <div class="form-grid" id="cmp-brief-picker"></div>
          <div id="compose-editor"></div>
          <div id="cmp-brief-status" class="hint" role="status"></div>
          <div class="hint">The brief does not name the typology — the run binds them: a single run gets <code>--config &lt;path&gt; --brief &lt;path&gt;</code>; a campaign gets <code>--brief</code> and resolves the families you picked in step 1.</div>
        </div>
      </fieldset>

      <fieldset>
        <legend>3 · Run — what will actually execute</legend>
        <div class="stack" style="gap:12px">
          <div id="cmp-run-mode"></div>
          <div class="gpu-busy-note" id="cmp-busy" style="display:none" role="status"></div>
          <pre id="cmp-cmd" style="white-space:pre-wrap;word-break:break-all;font-size:0.82rem;background:var(--bg);border:1px solid var(--rule);border-radius:6px;padding:10px 12px;color:var(--ink)">— fill steps 1 and 2 to see the exact command</pre>
          <div style="display:flex;align-items:center;flex-wrap:wrap;gap:8px">
            <button type="button" id="btn-cmp-launch" class="primary">Launch</button>
            <span id="cmp-launch-msg" class="hint" role="status"></span>
          </div>
          <div id="cmp-launch-error"></div>
        </div>
      </fieldset>
    </div>`;

  // ── Step 1: shape multi-select ─────────────────────────────────
  // Rules (stated, not hidden): disabled configs stay VISIBLE, marked and unselectable
  // (never pretend a capability does not exist). Uncatalogued configs (no catalog_name) are
  // selectable only as the SOLE pick — they launch as one --config run and cannot appear in a
  // campaign's --families (campaign resolves catalog names only); a second pick drops them with
  // the reason shown. Real family-vs-brief compatibility is NOT re-implemented here: the
  // campaign skips per-entry with the reason printed; the preview command is the truth.
  const shapesEl = document.getElementById("cmp-shapes");
  const shapeNote = document.getElementById("cmp-shape-note");

  function shapeNoteMsg(msg = "") {
    shapeNote.innerHTML = msg
      ? `<span class="warn-text">⚠ ${msg}</span>` : "";
  }

  function pickAllowed(c) {
    if (c.disabled) return false;                       // seed gate: never launchable
    if (!c.catalog_name) return S.picks.size === 0 || S.picks.has(c.path);
    return true;
  }

  function addPick(c, inputEl) {
    if (c.disabled) {
      if (inputEl) inputEl.checked = false;
      shapeNoteMsg(`${esc(c.name)} is disabled — the starting design does not materialize, so it cannot launch.`);
      return;
    }
    if (!pickAllowed(c)) {
      if (inputEl) inputEl.checked = false;
      shapeNoteMsg(`${esc(c.name)} is uncatalogued — campaign resolves catalog names only, so it launches alone: clear the other picks first.`);
      return;
    }
    if (!S.picks.has(c.path) && S.picks.size >= 1) {    // dropping a sole uncatalogued pick
      const sole = configs.find(x => x.path === [...S.picks][0]);
      if (sole && !sole.catalog_name) {
        S.picks.delete(sole.path);
        shapeNoteMsg(`${esc(sole.name)} deselected — campaign resolves catalog names only, so it cannot join the picks.`);
      }
    }
    S.picks.add(c.path);
  }

  function renderShapes() {
    const groups = {}, uncatalogued = [];
    for (const c of configs) {
      if (c.catalog_name) (groups[c.group || "Other"] = groups[c.group || "Other"] || []).push(c);
      else uncatalogued.push(c);
    }
    const row = c => {
      const stem = c.brief_file ? "brief: " + briefFileStem(c.brief_file) : "no brief_file";
      const off = c.disabled || (!c.catalog_name && S.picks.size >= 1 && !S.picks.has(c.path));
      const why = c.disabled ? "disabled — the starting design does not materialize (engine seed gate)"
                : off ? "campaign resolves catalog names only — pick this config alone (clear the other picks first)"
                : (c.description || "");
      // Composite disclosure: a caption ONLY when the additive generator_block really names a
      // mix (splice parents / blend section / per-plane laws / grid rows) — an absent or
      // unexpected block keeps the row byte-identical to before.
      const cap = hybridCaptionFromBlock(c.generator_block);
      return `<label class="fam-row ${off ? "off" : ""}" title="${esc(why)}">
        <input type="checkbox" value="${esc(c.path)}" ${off ? "disabled" : ""} ${S.picks.has(c.path) ? "checked" : ""}>
        <span class="fam-name">${esc(c.catalog_name || c.name)}${c.disabled ? ` <span class="pill bad" style="font-size:0.66rem">disabled</span>` : ""}</span>
        <span class="fam-meta">${esc(c.family || "—")} · ${symLabel(c)} · ${c.n_knobs} params${morphPill(c)}${cap ? `<br>${esc(cap)}` : ""}</span>
        <span class="fam-best">${esc(stem)}</span>
      </label>`;
    };
    let html = "";
    for (const [g, list] of Object.entries(groups)) {
      html += `<fieldset class="fam-group"><legend>${esc(CATALOG_GROUP_LABEL[g] || g)}
        <button type="button" class="linkish" data-all="${esc(g)}">select all in group</button></legend>
        ${list.map(row).join("")}</fieldset>`;
    }
    if (uncatalogued.length) {
      html += `<fieldset class="fam-group"><legend>Uncatalogued — single-config runs only</legend>
        <div class="hint" style="margin:0 0 6px 2px">No catalog entry: one <code>--config</code> dry-run/run/search, and a campaign cannot list them (--families resolves catalog names only). Selectable only when nothing else is picked.</div>
        ${uncatalogued.map(row).join("")}</fieldset>`;
    }
    shapesEl.innerHTML = html;

    shapesEl.querySelectorAll("[data-all]").forEach(b => b.onclick = () => {
      const grp = b.closest("fieldset");
      grp.querySelectorAll("input[type=checkbox]:not(:disabled)").forEach(cb => {
        const c = configs.find(x => x.path === cb.value);
        if (c) addPick(c, cb);
      });
      syncShapes(); refreshBriefAndRun();
    });

    shapesEl.onchange = e => {
      const input = e.target;
      if (input.type !== "checkbox") return;
      const c = configs.find(x => x.path === input.value);
      if (!c) return;
      if (input.checked) addPick(c, input);
      else S.picks.delete(c.path);
      syncShapes(); refreshBriefAndRun();
    };

    syncShapes();
  }

  function syncShapes() {
    shapesEl.querySelectorAll("input[type=checkbox]").forEach(cb => {
      const c = configs.find(x => x.path === cb.value);
      if (!c) return;
      const disallowed = !pickAllowed(c);
      cb.disabled = disallowed;
      cb.checked = S.picks.has(c.path);
      cb.closest(".fam-row")?.classList.toggle("off", disallowed || c.disabled);
    });
    document.getElementById("cmp-clear").hidden = S.picks.size === 0;
    document.getElementById("cmp-shape-summary").textContent = shapeSummary();
    // Seed preview: every picked config that carries seed_params gets one labelled panel —
    // each panel names its config, so a campaign's picks stay attributable. Display-only.
    const sp = document.getElementById("cmp-seed-panel");
    if (sp) sp.innerHTML = pickedConfigs().map(seedPanelHtml).filter(Boolean).join("");
  }

  function pickedConfigs() {
    return [...S.picks].map(p => configs.find(x => x.path === p)).filter(Boolean);
  }

  function familiesArg() {
    const names = pickedConfigs().filter(c => c.catalog_name).map(c => c.catalog_name);
    return [...new Set(names)].join(",");
  }

  function shapeSummary() {
    const n = S.picks.size;
    if (!n) return "0 picked — pick at least one typology.";
    if (n === 1) {
      const c = pickedConfigs()[0];
      return `1 picked · single-config run (${c.catalog_name || c.name}) — choose dry-run / run / search in step 3`;
    }
    const fams = familiesArg();
    return `${n} picked · campaign over ${fams ? fams.split(",").length : 0} catalog families — --families ${fams || "(none resolvable)"}`;
  }

  document.getElementById("cmp-clear").onclick = () => {
    S.picks.clear();
    shapeNoteMsg("");
    syncShapes(); refreshBriefAndRun();
  };

  function setLaunchMsg(html) {
    document.getElementById("cmp-launch-msg").innerHTML = html;
  }

  // ── Step 2: brief source ───────────────────────────────────────
  // (a) NEW from scratch — the schema-safe draft; (b) one typology's brief_file as the starting
  // point; (c) an existing brief used AS-IS (no copy needed). (a)/(b) only become launchable
  // after a save — a brief that was never saved has no path, and jobs.py resolves --brief to a
  // real file, so preview/launch honestly wait for the one-click save.
  const pickerEl = document.getElementById("cmp-brief-picker");
  const editorEl = document.getElementById("compose-editor");
  const statusEl = document.getElementById("cmp-brief-status");
  const srcBtns = [...document.querySelectorAll(".job-type-btn[data-src]")];
  srcBtns.forEach(btn => btn.onclick = () => setBriefSource(btn.dataset.src));

  async function setBriefSource(mode) {
    S.briefMode = mode;
    S.briefPath = null;
    S.briefLabel = "";
    srcBtns.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.src === mode)));
    if (mode === "typology") {
      const cands = configs.filter(c => c.brief_file && !c.disabled);
      pickerEl.innerHTML = cands.length ? `
        <label for="cmp-typo-brief">Typology</label>
        <select id="cmp-typo-brief" style="${EDITOR_SELECT_CSS}">
          <option value="">— pick a typology to load its brief_file —</option>
          ${cands.map(c => `<option value="${esc(c.path)}">${esc(c.catalog_name || c.name)} · ${esc(c.family || "—")} — brief_file ${esc(briefFileStem(c.brief_file))}</option>`).join("")}
        </select>
        <div class="hint">Loads the typology's own brief into the editor below as your starting point (provenance caption included); saving a copy under your name binds it to the run.</div>`
        : `<span class="form-label">Typology</span><div class="hint">No catalogued typology carries a brief_file.</div>`;
      document.getElementById("cmp-typo-brief")?.addEventListener("change", async e => {
        const c = configs.find(x => x.path === e.target.value);
        if (!c) return;
        const br = findBriefByFile(briefs, c.brief_file);
        if (!br) {
          editorEl.innerHTML = `<p class="hint">Brief file <code>${esc(c.brief_file)}</code> was not found among the briefs — it names no loadable brief.</p>`;
          return;
        }
        await showBriefDetail(br, briefs, { mode: "typology", origin: c, mount: "compose-editor",
                                            hideFamilies: true, onSaved: briefSaved });
      });
      editorEl.innerHTML = `<p class="muted">Pick a typology above — its brief loads here for editing.</p>`;
    } else if (mode === "existing") {
      pickerEl.innerHTML = `
        <label for="cmp-exist-brief">Existing brief</label>
        <select id="cmp-exist-brief" style="${EDITOR_SELECT_CSS}">
          <option value="">— pick a brief —</option>
          ${briefs.map(b => `<option value="${esc(b.path)}">${esc(b.name)} (${esc(b.kind)}) — ${esc(b.path)}${b.brief?.verify_only ? " · verify_only" : ""}</option>`).join("")}
        </select>
        <div class="hint">Used AS-IS for the run — campaigns don't require saving a copy. verify_only briefs are refused by run/campaign — only <code>verify --brief</code> uses them.</div>`;
      document.getElementById("cmp-exist-brief")?.addEventListener("change", e => {
        const br = briefs.find(x => x.path === e.target.value);
        if (!br) { S.briefPath = null; S.briefLabel = ""; editorEl.innerHTML = `<p class="muted">Pick a brief above.</p>`; }
        else {
          S.briefPath = br.path; S.briefLabel = br.name;
          editorEl.innerHTML = `<p class="hint">Using <code>${esc(br.path)}</code> as-is — no editor here. Copy and modify it on the <a href="#/briefs">Briefs page</a> if you want changes.</p>`;
        }
        refreshBriefStatus(); refreshRunMode(); updatePreview();
      });
      editorEl.innerHTML = `<p class="muted">Pick a brief above — it is used as-is, without editing.</p>`;
    } else {                                          // new from scratch
      pickerEl.innerHTML = "";
      await showBriefDetail(newBriefDraft(), briefs, { mode: "new", mount: "compose-editor",
                                                       hideFamilies: true, onSaved: briefSaved });
    }
    refreshBriefStatus(); refreshRunMode(); updatePreview();
  }

  function briefSaved(path, name) {
    S.briefPath = path;
    S.briefLabel = name;
    refreshBriefStatus(); refreshRunMode(); updatePreview();
  }

  function refreshBriefStatus() {
    if (!S.briefMode) { statusEl.textContent = "Pick a source above — the step-1 shapes are scored against the brief you settle on here."; return; }
    if (S.briefMode === "existing" && S.briefPath) {
      statusEl.innerHTML = `✓ using <code>${esc(S.briefPath)}</code> as-is — no copy needed.`;
    } else if (!S.briefPath) {
      statusEl.innerHTML = `<span class="warn-text">⚠ not saved yet — a run needs a real file path: set a name and press "Save as new brief" in the editor above.</span>`;
    } else {
      statusEl.innerHTML = `✓ saved to <code>${esc(S.briefPath)}</code> — the run uses this file as-is.`;
    }
  }

  // ── Step 3: run + launch ───────────────────────────────────────
  const busyEl = document.getElementById("cmp-busy");
  const cmdEl = document.getElementById("cmp-cmd");
  const errEl = document.getElementById("cmp-launch-error");
  const launchBtn = document.getElementById("btn-cmp-launch");

  function showBusy() {
    const reason = S.busyReason ||
      (gpuBusy ? `GPU busy: ${gpuLock.user || "?"} running ${gpuLock.command || "?"}` : null);
    busyEl.style.display = reason ? "" : "none";
    if (reason) busyEl.textContent = `⚠ ${reason} — GPU jobs are refused while a job runs; dry-run kinds stay available and the server re-checks on every launch.`;
  }

  function refreshBriefAndRun() {
    refreshBriefStatus(); refreshRunMode(); updatePreview();
  }

  function renderKindRow() {
    return `
      <div class="form-grid">
        <span class="form-label">Run</span>
        <div class="btn-row" role="radiogroup" aria-label="run type">
          ${["dry-run", "run", "search"].map(k =>
            `<button type="button" class="job-type-btn" data-kind="${k}" aria-pressed="${S.runKind === k}">${k}</button>`).join("")}
        </div>
        <span class="form-label">What it does</span>
        <div class="hint">${esc(COMPOSE_KIND_HINTS[S.runKind] || "")}</div>
        ${S.runKind === "search" ? `
          <label for="cmp-budget">Budget</label>
          <div><input id="cmp-budget" type="number" min="1" max="5000" placeholder="60" style="width:120px">
            <div class="hint" id="cmp-budget-hint">Suggested from Hansen ~100·N (blank = engine default 60)</div>
            <button type="button" class="linkish" id="cmp-budget-apply" style="display:none">Use suggested</button></div>
          <label for="cmp-seed">CMA seed</label>
          <div><input id="cmp-seed" type="number" min="0" step="1" placeholder="optional" style="width:120px">
            <div class="hint">Change for a different random search path; blank = engine default</div></div>
          <label for="cmp-restarts-mode">${tip("restarts", "CMA restarts")}</label>
          <div>
            <select id="cmp-restarts-mode">
              <option value="" selected>— config default —</option>
              <option value="off">off — single CMA-ES</option>
              <option value="ipop">IPOP</option>
              <option value="bipop">BIPOP</option>
            </select>
            <div class="hint">Fresh ES on leftover budget after an early stop; useful on longer searches</div>
          </div>
          <label for="cmp-restarts-max">${tip("restarts_max", "Max restarts")}</label>
          <div><input id="cmp-restarts-max" type="number" value="2" min="0" max="64" disabled style="width:120px">
            <div class="hint">0–64; ignored when mode is off / config default</div></div>` : ""}
      </div>`;
  }

  function renderTierRow() {
    const scr = c => Math.max(40, 10 * (c.n_knobs || 0));       // campaign.budget_for_tier
    const cmp = c => Math.max(150, 25 * (c.n_knobs || 0));
    const est = pickedConfigs().map(c =>
      `${esc(c.catalog_name || c.name)} · ${scr(c)} evals (screen) / 2 × ${cmp(c)} (compare)`).join(" · ") || "—";
    return `
      <div class="form-grid">
        <span class="form-label">Tier</span>
        <div class="btn-row" role="radiogroup" aria-label="campaign tier">
          ${["dry-run", "screen", "compare"].map(t =>
            `<button type="button" class="job-type-btn" data-tier="${t}" aria-pressed="${S.tier === t}">${t}</button>`).join("")}
        </div>
        <span class="form-label">What it does</span>
        <div class="hint">${esc(COMPOSE_TIER_HINTS[S.tier] || "")}</div>
        <span class="form-label">Families</span>
        <div><code>--families ${esc(familiesArg() || "")}</code>
          <div class="hint">The campaign resolves these catalog names; entries that don't fit the brief are skipped per-entry with the reason printed (the real compat gate lives engine-side). The per-entry skips show up in the campaign's results.</div></div>
        <span class="form-label">Budget</span>
        <div class="hint">Engine default per picked family (campaign <code>budget_for_tier</code>): ${est}</div>
      </div>`;
  }

  function currentJob() {
    if (!S.picks.size || !S.briefPath) return null;
    if (S.picks.size === 1) {
      const config = [...S.picks][0];
      const seedRaw = S.runKind === "dry-run" ? "" : String(document.getElementById("cmp-seed")?.value ?? "").trim();
      const seed = seedRaw === "" ? {} : { cma_seed: seedRaw };
      if (S.runKind === "search") {
        const budRaw = String(document.getElementById("cmp-budget")?.value ?? "").trim();
        const rmode = document.getElementById("cmp-restarts-mode")?.value || "";
        const rmaxEl = document.getElementById("cmp-restarts-max");
        const restarts = !rmode ? {}
          : rmode === "off" ? { restarts_mode: "off" }
          : { restarts_mode: rmode,
              restarts_max: rmaxEl && String(rmaxEl.value).trim() !== "" ? rmaxEl.value : "2" };
        return { kind: "search", args: { config, brief: S.briefPath,
                                         ...(budRaw === "" ? {} : { budget: budRaw }),
                                         ...seed, ...restarts } };
      }
      if (S.runKind === "run") return { kind: "run", args: { config, brief: S.briefPath, ...seed } };
      return { kind: "dry-run", args: { config, brief: S.briefPath } };
    }
    const fams = familiesArg();
    if (!fams || !FAM_RE.test(fams)) return null;
    return { kind: "campaign", args: { brief: S.briefPath, families: fams, tier: S.tier } };
  }

  function gateReason() {
    if (!S.picks.size) return "pick at least one typology in step 1";
    if (!S.briefPath) return "save the brief first (step 2) — a run needs a file path";
    if (S.picks.size > 1 && !FAM_RE.test(familiesArg()))
      return "the picked configs resolve no catalog family names for a campaign";
    if (S.picks.size === 1) {
      if (S.runKind !== "dry-run" && S.busyReason) return "GPU is busy — only dry-run is available";
    } else if (S.busyReason && S.tier !== "dry-run") {
      return "GPU is busy — only the dry-run tier is available";
    }
    return null;
  }

  function refreshRunMode() {
    const modeEl = document.getElementById("cmp-run-mode");
    const n = S.picks.size;
    if (!n) {
      modeEl.innerHTML = `<p class="hint" role="note">pick at least one typology in step 1 — nothing runs until one is picked.</p>`;
    } else if (n === 1) {
      const c = pickedConfigs()[0];
      modeEl.innerHTML = renderKindRow() +
        (c.catalog_name
          ? `<div class="hint">Single catalogued config — one <code>--config ${esc(c.path)}</code> run. Need several shapes at once? Pick more in step 1 to switch to a campaign.</div>`
          : `<div class="hint">Uncatalogued config — launches as a single <code>--config ${esc(c.path)}</code> run; it cannot join a campaign (campaign resolves catalog names only).</div>`);
    } else {
      modeEl.innerHTML = `<h4 style="margin:0 0 6px">Campaign across ${n} typologies</h4>` + renderTierRow();
    }
    modeEl.querySelectorAll("[data-kind]").forEach(b => b.onclick = () => {
      S.runKind = b.dataset.kind;
      refreshRunMode(); updatePreview();
    });
    modeEl.querySelectorAll("[data-tier]").forEach(b => b.onclick = () => {
      S.tier = b.dataset.tier;
      refreshRunMode(); updatePreview();
    });
    ["cmp-budget", "cmp-seed", "cmp-restarts-max"].forEach(id =>
      document.getElementById(id)?.addEventListener("input", updatePreview));
    const syncCmpRestarts = () => {
      const mode = document.getElementById("cmp-restarts-mode")?.value || "";
      const maxEl = document.getElementById("cmp-restarts-max");
      if (maxEl) maxEl.disabled = !(mode === "ipop" || mode === "bipop");
    };
    async function refreshCmpBudgetHint({ apply = false } = {}) {
      const hint = document.getElementById("cmp-budget-hint");
      const applyBtn = document.getElementById("cmp-budget-apply");
      const bud = document.getElementById("cmp-budget");
      if (!hint || S.runKind !== "search" || S.picks.size !== 1) return;
      const path = [...S.picks][0];
      const mode = document.getElementById("cmp-restarts-mode")?.value || "";
      const rmax = document.getElementById("cmp-restarts-max")?.value || "2";
      const q = new URLSearchParams({
        config: path,
        restarts_mode: mode || "config",
        restarts_max: rmax,
      });
      const h = await api("/api/budget-hint?" + q).catch(e => ({ error: String(e.message || e) }));
      if (h.error) {
        hint.textContent = "Could not suggest budget: " + h.error;
        if (applyBtn) applyBtn.style.display = "none";
        return;
      }
      hint.textContent =
        `Suggested ${h.recommended} · N=${h.n_knobs} · λ≈${h.popsize_default} · ` +
        `screen ${h.screen} / compare ${h.compare} (blank field still = engine 60)`;
      hint.title = h.rationale || "";
      if (applyBtn) {
        applyBtn.style.display = "";
        applyBtn.onclick = () => {
          if (bud) bud.value = h.recommended;
          updatePreview();
        };
      }
      if (apply && bud && String(bud.value || "").trim() === "") {
        bud.value = h.recommended;
        updatePreview();
      }
    }
    document.getElementById("cmp-restarts-mode")?.addEventListener("change", () => {
      syncCmpRestarts();
      refreshCmpBudgetHint({ apply: false });
      updatePreview();
    });
    document.getElementById("cmp-restarts-max")?.addEventListener("change", () => {
      refreshCmpBudgetHint({ apply: false });
    });
    syncCmpRestarts();
    refreshCmpBudgetHint({ apply: true });
    syncGate();
    showBusy();
  }

  function syncGate() {
    const gate = gateReason();
    launchBtn.disabled = !!gate;
    launchBtn.title = gate || "";
    setLaunchMsg(gate ? `⚠ ${esc(gate)}.` : "");
  }

  // Preview: asked from the server, which builds the exact argv a launch would run
  let _pvTimer = null;
  function updatePreview() {
    clearTimeout(_pvTimer);
    _pvTimer = setTimeout(async () => {
      const job = currentJob();
      if (!job) {
        cmdEl.textContent = S.picks.size
          ? "— save the brief first (step 2) — the run needs a file path"
          : "— fill steps 1 and 2 to see the exact command";
        return;
      }
      const r = await post("/api/preview", job);
      if (ROOT !== currentRoot()) return;
      cmdEl.textContent = r.error ? "— " + r.error : r.command;
      S.busyReason = (r.gpu && r.gpu_busy) ? r.gpu_busy : null;
      syncGate();
      showBusy();
    }, 150);
  }

  // Launch: POST /api/jobs — the wizard never builds solver commands itself
  launchBtn.onclick = async () => {
    errEl.innerHTML = "";
    const gate = gateReason();
    const job = currentJob();
    if (!job || gate) {
      errEl.innerHTML = `<div class="alert warn" role="status">⚠ ${esc(gate || "nothing to launch yet")}.</div>`;
      return;
    }
    if (S.busyReason) {
      errEl.innerHTML = `<div class="alert warn" role="status">⚠ ${esc(S.busyReason)} — a GPU launch is refused while a job runs. dry-run stays available.</div>`;
      return;
    }
    if (S.picks.size > 1 && S.tier === "compare" && !confirm("Compare tier takes hours. Run it now?")) return;
    const r = await post("/api/jobs", job);
    if (ROOT !== currentRoot()) return;
    if (r.error) {
      errEl.innerHTML = `<div class="alert error" role="alert"><b>Error:</b> ${esc(r.error)}</div>`;
    } else {
      errEl.innerHTML = `<div class="alert info">Job started: ${esc(r.id)} — follow it on the <a href="#/launch">Launch page</a> (its job monitor lives there).</div>`;
    }
  };

  renderShapes();
  // Cold cache: names rendered now; the ONE child check fills the disabled column. No re-render
  // here (it would clobber an open seed panel) — the banner says when it finished.
  wireSeedCheck("cmp-seed-check", configs, null);
  refreshBriefStatus();
  refreshRunMode();
}

// ── View 6: Launch ─────────────────────────────────────────────────

let _launchPollTimer = null;

async function viewLaunch() {
  const ROOT = currentRoot();     // this view's own container (see route())
  skel("Checking which saved configs can mesh… the first visit after starting the GUI can take about a minute; later visits are instant.");
  let briefs = [], jobs = [], configs = [], statusData = null;
  try {
    [briefs, jobs, configs, statusData] = await Promise.all([
      api("/api/briefs"),
      api("/api/jobs"),
      api("/api/configs").catch(() => []),
      api("/api/status").catch(() => null),
    ]);
  } catch (e) { ROOT.innerHTML = errBanner(e.message); return; }
  if (ROOT !== currentRoot()) return;   // the user navigated away while this loaded
  // Render the form now; the typology list (slow on a cold server) fills in when it arrives.
  // If the user already started filling the form, never re-render under them: offer a link instead.
  renderLaunch(briefs, jobs, configs, statusData, []);
  let touched = false;
  const touch = () => { touched = true; };
  ROOT.addEventListener("input", touch, { once: true });
  ROOT.addEventListener("change", touch, { once: true });
  // Cold cache: names already rendered above; the ONE child check fills the disabled column.
  wireSeedCheck("launch-seed-check", configs, () => { if (!touched) viewLaunch(); });
  const note = document.createElement("div");
  note.className = "hint"; note.id = "launch-typs-loading"; note.setAttribute("role", "status");
  note.textContent = "Loading the horn-family list for campaigns… (the rest of this page is ready)";
  ROOT.prepend(note);
  const typs = await api("/api/typologies").catch(() => null);
  if (ROOT !== currentRoot()) return;
  const n = document.getElementById("launch-typs-loading");
  if (!typs) { if (n) n.textContent = "Horn-family list unavailable; reload the page to retry."; return; }
  if (!touched) { renderLaunch(briefs, jobs, configs, statusData, typs); return; }
  if (n) {
    n.innerHTML = `Horn-family list ready. <a href="#" id="launch-typs-apply">Show it</a> (resets this form).`;
    document.getElementById("launch-typs-apply").onclick = (ev) => {
      ev.preventDefault(); renderLaunch(briefs, jobs, configs, statusData, typs);
    };
  }
}

function renderLaunch(briefs, jobs, configs, statusData, typs = []) {
  const lock = (statusData || {}).gpu_lock;
  // Live: re-read from /api/status while the page is open (the server re-checks on every launch).
  let gpuBusy = !!(lock && lock.alive);
  const ROOT_LAUNCH = currentRoot();
  const busyNoteHtml = (lk) => (lk && lk.alive)
    ? `<div class="gpu-busy-note" role="status">
        ⚠ GPU busy: ${esc(lk.user || "")} running <em>${esc(lk.command || "")}</em> since ${esc(timeSince(lk.start_time))}.
        GPU actions disabled. Dry-run always available.
      </div>` : "";
  const busyNote = busyNoteHtml(lock);

  // verify_only briefs (12 kHz, P2) are for `verify --brief` only: the CLI refuses them for search/campaign
  const briefOpts = briefs.filter(b => !(b.brief && b.brief.verify_only)).map(b => `<option value="${esc(b.path)}" data-name="${esc(b.name)}">${esc(b.name)}${b.kind === "user" ? " (yours)" : ""}</option>`).join("");
  const pre = new URLSearchParams((location.hash.split("?")[1]) || "");

  // Build config select options grouped by catalog group
  const byGroup = {};
  for (const c of configs) {
    const g = c.group || "Other";
    if (!byGroup[g]) byGroup[g] = [];
    byGroup[g].push(c);
  }
  let configSelectOpts = `<option value="">— select a config —</option>`;
  for (const [grp, cfgs] of Object.entries(byGroup)) {
    configSelectOpts += `<optgroup label="${esc(grp)}">`;
    for (const c of cfgs) {
      const desc = c.description ? ` — ${c.description.slice(0, 60)}` : "";
      const disabled = c.disabled ? "disabled" : "";
      configSelectOpts += `<option value="${esc(c.path)}" ${disabled}>${esc(c.catalog_name || c.name)}${esc(desc)}${c.disabled ? " (disabled)" : ""}</option>`;
    }
    configSelectOpts += `</optgroup>`;
  }

  ROOT.innerHTML = `
    <div class="stack" style="gap:24px">
      <div id="launch-seed-check">${seedCheckNoteHtml(configs)}</div>
      <div>
        <div class="eyebrow">New run</div>
        <h2>Quick launch</h2>
        ${newRunModeHtml("launch")}
        <p class="muted" style="font-size:0.85rem;margin:10px 0 6px">Launch from a saved config or brief, for experienced users. New to this? <a href="#/compose">Guided</a> walks through it step by step.</p>
        <div id="launch-busy">${busyNote}</div>
      </div>
      <div class="card stack" style="gap:16px">
        <h3>Job type</h3>
        <div class="btn-row" role="radiogroup" aria-label="job type">
          <button class="job-type-btn" data-type="campaign" aria-pressed="true">Campaign</button>
          <button class="job-type-btn" data-type="search" aria-pressed="false">Search</button>
          <button class="job-type-btn" data-type="dry-run" aria-pressed="false">Dry-run <span class="muted" style="font-size:0.75rem">(always available)</span></button>
        </div>

        <!-- Campaign form -->
        <div id="launch-form-campaign" class="launch-form stack" style="gap:12px">
          <div class="form-grid">
            <label for="lf-brief">Brief</label>
            <select id="lf-brief">${briefOpts}</select>

            <label for="lf-tier">${tip("tier", "Tier")}</label>
            <div>
              <select id="lf-tier">
                <option value="dry-run">dry-run — mesh only, seconds</option>
                <option value="screen" selected>screen — one search per family, minutes</option>
                <option value="compare">compare — two repeats, hours</option>
              </select>
              <div class="hint" id="tier-hint">One search per family; coarse first ranking.</div>
            </div>

            <span class="form-label">Families</span>
            <div>
              <div id="fam-picker" class="fam-picker" role="group" aria-label="Horn families"></div>
              <div class="hint" id="fam-summary"></div>
            </div>
          </div>
          <div class="alert warn" id="compare-warn" style="display:none" role="alert">
            ⚠ <b>Compare tier</b> takes hours. Never run during a live GPU session.
          </div>
        </div>

        <!-- Search form -->
        <div id="launch-form-search" class="launch-form stack" style="display:none;gap:12px" ${gpuBusy ? "aria-disabled='true'" : ""}>
          <div id="search-busy" class="alert warn" ${gpuBusy ? "" : "style='display:none'"}>GPU busy — search disabled while a job is running.</div>
          <div class="form-grid">
            <label for="lf-config">Config</label>
            <select id="lf-config">${configSelectOpts}</select>
            <label for="lf-budget">${tip("budget", "Budget")}</label>
            <div><input id="lf-budget" type="number" value="200" min="1" max="5000">
              <div class="hint" id="lf-budget-hint">Pick a config — suggested budget uses Hansen ~100·N (GUI cap 5000).</div>
              <button type="button" class="linkish" id="lf-budget-apply" style="display:none">Use suggested</button></div>
            <label for="lf-seed">${tip("cma_seed", "CMA seed")}</label>
            <div><input id="lf-seed" type="number" value="1234">
              <div class="hint">Change to get a different random search path</div></div>
            <label for="lf-restarts-mode">${tip("restarts", "CMA restarts")}</label>
            <div>
              <select id="lf-restarts-mode">
                <option value="" selected>— config default —</option>
                <option value="off">off — single CMA-ES</option>
                <option value="ipop">IPOP — larger population each restart</option>
                <option value="bipop">BIPOP — small-σ + large-pop mix</option>
              </select>
              <div class="hint">When CMA stops early, spend leftover budget on a fresh ES. Best on longer budgets.</div>
            </div>
            <label for="lf-restarts-max">${tip("restarts_max", "Max restarts")}</label>
            <div><input id="lf-restarts-max" type="number" value="2" min="0" max="64" disabled>
              <div class="hint">Restarts after the first run (0–64). Ignored when mode is off / config default.</div></div>
            <label for="lf-sbrief">Brief</label>
            <select id="lf-sbrief"><option value="">— use config default —</option>${briefOpts}</select>
          </div>
        </div>

        <!-- Dry-run form -->
        <div id="launch-form-dry-run" class="launch-form stack" style="display:none;gap:12px">
          <div class="form-grid">
            <label for="lf-drconfig">Config</label>
            <select id="lf-drconfig">${configSelectOpts}</select>
          </div>
        </div>

        <!-- Command preview -->
        <div class="card" style="background:var(--bg)">
          <div class="eyebrow" style="margin-bottom:6px">Command preview</div>
          <code id="cmd-preview" style="white-space:pre-wrap;word-break:break-all;font-size:0.82rem">hornlab-search campaign …</code>
        </div>
        <div class="btn-row">
          <button id="btn-launch" class="primary" ${gpuBusy && true ? "" : ""}>Start</button>
        </div>
        <div id="launch-error"></div>
      </div>

      <!-- Job list -->
      <div>
        <div class="section-header">
          <h3>Jobs</h3>
          <button id="btn-refresh-jobs">↻ Refresh</button>
        </div>
        <div id="jobs-list" class="stack" style="gap:8px"></div>
      </div>
    </div>`;

  const TIER_HINTS = {
    "dry-run": "Meshes each starting design only — no solving. Takes seconds.",
    "screen": "One search per family, budget max(40, 10×parameters). Coarse ranking in minutes.",
    "compare": "Two repeats, budget max(150, 25×parameters). Needed to claim one family beats another. Hours.",
  };

  // Type toggle
  let currentType = "campaign";
  document.querySelectorAll(".job-type-btn").forEach(btn => {
    btn.onclick = () => {
      currentType = btn.dataset.type;
      document.querySelectorAll(".job-type-btn").forEach(b => b.setAttribute("aria-pressed", "false"));
      btn.setAttribute("aria-pressed", "true");
      document.querySelectorAll(".launch-form").forEach(f => f.style.display = "none");
      document.getElementById(`launch-form-${currentType}`).style.display = "grid";
      // Disable launch if GPU busy and not dry-run
      const launchBtn = document.getElementById("btn-launch");
      launchBtn.disabled = gpuBusy && currentType !== "dry-run";
      if (launchBtn.disabled) launchBtn.title = "GPU busy — only dry-run is available";
      else launchBtn.title = "";
      if (currentType === "search") refreshBudgetHint({ apply: false });
      updatePreview();
    };
  });

  // Tier hint update
  const tierSel = document.getElementById("lf-tier");
  tierSel.addEventListener("change", () => {
    document.getElementById("tier-hint").textContent = TIER_HINTS[tierSel.value] || "";
    document.getElementById("compare-warn").style.display = tierSel.value === "compare" ? "" : "none";
    updatePreview();
  });

  // Family picker: grouped by kind, incompatible families disabled with the CLI's own reason
  const GROUP_LABEL = CATALOG_GROUP_LABEL;   // shared with the Briefs picker + Compose wizard
  const selected = new Set((pre.get("families") || "").split(",").filter(Boolean));
  if (pre.get("brief")) {
    const o = [...document.getElementById("lf-brief").options].find(x => x.dataset.name === pre.get("brief"));
    if (o) document.getElementById("lf-brief").value = o.value;
    else {
      // never silently fall back to the first brief: say the requested one is not a saved brief
      const sel = document.getElementById("lf-brief");
      const note = document.createElement("div");
      note.className = "alert warn"; note.setAttribute("role", "status"); note.style.marginTop = "6px";
      note.textContent = `“${pre.get("brief")}” is not a saved brief file (runs started from a typology config carry their own brief), so nothing is preselected. Pick a brief here, or re-run that config from its run page.`;
      sel.value = "";
      if (!sel.value && sel.options.length) sel.selectedIndex = -1;
      sel.insertAdjacentElement("afterend", note);
    }
  }
  if (pre.get("tier")) document.getElementById("lf-tier").value = pre.get("tier");
  const briefName = () => document.getElementById("lf-brief").selectedOptions[0]?.dataset.name || "";
  function estMinutes(t, tier) {
    // slowest measured campaign for this family: replayed (cached) campaigns run far faster than fresh
    // ones, so the maximum is the honest upper estimate; ignore near-zero all-cached campaigns
    const ms = (t.results || []).map(x => x.s_per_eval).filter(v => v != null && v >= 0.5);
    if (!ms.length) return null;
    const n = tier === "compare" ? 2 * t.budget.compare : tier === "screen" ? t.budget.screen : 0;
    return n * Math.max(...ms) / 60;
  }
  function renderFamPicker() {
    const bn = briefName(), tier = document.getElementById("lf-tier").value;
    const groups = {};
    for (const t of typs) (groups[t.group] = groups[t.group] || []).push(t);
    const box = document.getElementById("fam-picker");
    box.innerHTML = Object.entries(groups).map(([g, list]) => `
      <fieldset class="fam-group"><legend>${esc(GROUP_LABEL[g] || g)}
        <button type="button" class="linkish" data-all="${esc(g)}">select all that fit</button></legend>
        ${list.map(t => {
          const c = (t.compat || {})[bn] || { ok: true };
          const off = !c.ok || t.disabled;
          const best = (t.results || []).find(r => r.brief === bn);
          const est = estMinutes(t, tier);
          return `<label class="fam-row ${off ? "off" : ""}" title="${esc(off ? (c.reason || "disabled") : (t.description || ""))}">
            <input type="checkbox" value="${esc(t.name)}" ${off ? "disabled" : ""} ${selected.has(t.name) && !off ? "checked" : ""}>
            <span class="fam-name">${esc(t.name)}</span>
            <span class="fam-meta">${esc(t.symmetry === "axisymmetric" ? "axisymmetric" : "H/V")} · ${t.n_knobs} params ·
              ${tier === "compare" ? "2 × " + t.budget.compare : tier === "screen" ? t.budget.screen : "–"} evals${est != null && tier !== "dry-run" ? ` · ≈ ${est < 90 ? Math.round(est) + " min" : (est / 60).toFixed(1) + " h"}` : ""}</span>
            <span class="fam-best">${off ? `<em>${esc(t.disabled ? "disabled" : "does not fit this brief")}</em>` : !best ? "not run on this brief" : best.no_valid ? `<em class="warn-text">no valid design here (${esc(best.tier)})</em>` : `${esc(best.tier)} #${best.rank}/${best.of} · score ${fmt(best.median_j)}`}</span>
          </label>`;
        }).join("")}
      </fieldset>`).join("");
    box.querySelectorAll("input[type=checkbox]").forEach(cb => cb.onchange = () => {
      cb.checked ? selected.add(cb.value) : selected.delete(cb.value); summary(); updatePreview();
    });
    box.querySelectorAll("[data-all]").forEach(b => b.onclick = () => {
      box.querySelectorAll(`fieldset input:not(:disabled)`).forEach(cb => {
        if (cb.closest("fieldset").querySelector("[data-all]") === b) { cb.checked = true; selected.add(cb.value); }
      });
      summary(); updatePreview();
    });
    // drop selections that no longer fit the brief
    for (const n of [...selected]) {
      const cb = box.querySelector(`input[value="${CSS.escape(n)}"]`);
      if (!cb || cb.disabled) selected.delete(n);
    }
    summary();
  }
  function summary() {
    const tier = document.getElementById("lf-tier").value;
    const chosen = typs.filter(t => selected.has(t.name));
    const evals = chosen.reduce((a, t) => a + (tier === "compare" ? 2 * t.budget.compare : tier === "screen" ? t.budget.screen : 0), 0);
    const mins = chosen.map(t => estMinutes(t, tier));
    const known = mins.filter(m => m != null);
    document.getElementById("fam-summary").textContent = !chosen.length
      ? "Nothing selected = every family that fits the brief."
      : `${chosen.length} selected · ${evals.toLocaleString()} evaluations` +
        (tier !== "dry-run" && known.length ? ` · ≈ ${Math.round(known.reduce((a, b) => a + b, 0))} min measured on this machine` +
         (known.length < chosen.length ? ` (+ ${chosen.length - known.length} never timed)` : "") : "");
  }
  const famArg = () => [...selected].join(",");

  // Command preview: asked from the server, which builds the exact argv a launch would run
  let _pv = null;
  function currentJob() {
    if (currentType === "campaign")
      return { kind: "campaign", args: { brief: document.getElementById("lf-brief").value, families: famArg(),
                                         tier: document.getElementById("lf-tier").value } };
    if (currentType === "search") {
      const rmode = document.getElementById("lf-restarts-mode")?.value || "";
      const rmaxEl = document.getElementById("lf-restarts-max");
      const restarts = !rmode ? {}
        : rmode === "off" ? { restarts_mode: "off" }
        : { restarts_mode: rmode,
            restarts_max: rmaxEl && rmaxEl.value !== "" ? rmaxEl.value : "2" };
      return { kind: "search", args: { config: document.getElementById("lf-config").value,
                                       budget: +document.getElementById("lf-budget").value,
                                       cma_seed: document.getElementById("lf-seed").value,
                                       brief: document.getElementById("lf-sbrief").value || undefined,
                                       ...restarts } };
    }
    return { kind: "dry-run", args: { config: document.getElementById("lf-drconfig").value } };
  }
  function updatePreview() {
    clearTimeout(_pv);
    _pv = setTimeout(async () => {
      const out = document.getElementById("cmd-preview");
      if (!out) return;
      const r = await post("/api/preview", currentJob());
      out.textContent = r.error ? "— " + r.error : r.command;
      out.classList.toggle("muted", !!r.error);
    }, 150);
  }

  function syncRestartsMax() {
    const mode = document.getElementById("lf-restarts-mode")?.value || "";
    const maxEl = document.getElementById("lf-restarts-max");
    if (!maxEl) return;
    maxEl.disabled = !(mode === "ipop" || mode === "bipop");
  }

  // Hansen-grounded budget hint (/api/budget-hint). Auto-fills unless the user typed a budget.
  let _budgetManual = false;
  async function refreshBudgetHint({ apply = false } = {}) {
    const path = document.getElementById("lf-config")?.value || "";
    const hint = document.getElementById("lf-budget-hint");
    const applyBtn = document.getElementById("lf-budget-apply");
    const bud = document.getElementById("lf-budget");
    if (!hint) return;
    if (!path) {
      hint.textContent = "Pick a config — suggested budget uses Hansen ~100·N (GUI cap 5000).";
      if (applyBtn) applyBtn.style.display = "none";
      return;
    }
    const mode = document.getElementById("lf-restarts-mode")?.value || "";
    const rmax = document.getElementById("lf-restarts-max")?.value || "2";
    const q = new URLSearchParams({
      config: path,
      restarts_mode: mode || "config",
      restarts_max: rmax,
    });
    const h = await api("/api/budget-hint?" + q).catch(e => ({ error: String(e.message || e) }));
    if (ROOT_LAUNCH !== currentRoot()) return;
    if (h.error) {
      hint.textContent = "Could not suggest budget: " + h.error;
      if (applyBtn) applyBtn.style.display = "none";
      return;
    }
    const capNote = h.capped ? " (capped at 5000)" : "";
    hint.textContent =
      `Suggested ${h.recommended}${capNote} · N=${h.n_knobs} knobs · λ≈${h.popsize_default} · ` +
      `screen ${h.screen} / compare ${h.compare} / Hansen 100·N=${h.hansen_100n}`;
    hint.title = h.rationale || "";
    if (applyBtn) {
      applyBtn.style.display = "";
      applyBtn.onclick = () => {
        if (bud) bud.value = h.recommended;
        _budgetManual = false;
        updatePreview();
      };
    }
    if (apply && !_budgetManual && bud) {
      bud.value = h.recommended;
      updatePreview();
    }
  }

  document.getElementById("lf-restarts-mode")?.addEventListener("change", () => {
    syncRestartsMax();
    refreshBudgetHint({ apply: true });
    updatePreview();
  });
  syncRestartsMax();

  // Wire inputs to preview
  ["lf-brief", "lf-config", "lf-budget", "lf-seed", "lf-sbrief", "lf-drconfig",
   "lf-restarts-max"].forEach(id => {
    const el2 = document.getElementById(id);
    if (el2) el2.addEventListener("input", updatePreview);
    if (el2) el2.addEventListener("change", updatePreview);
  });
  document.getElementById("lf-budget")?.addEventListener("input", () => { _budgetManual = true; });
  document.getElementById("lf-config")?.addEventListener("change", () => {
    _budgetManual = false;
    refreshBudgetHint({ apply: true });
  });
  document.getElementById("lf-restarts-max")?.addEventListener("change", () => {
    refreshBudgetHint({ apply: true });
  });
  document.getElementById("lf-brief").addEventListener("change", renderFamPicker);
  document.getElementById("lf-tier").addEventListener("change", renderFamPicker);
  renderFamPicker();
  refreshBudgetHint({ apply: false });
  updatePreview();

  // Initial launch button state
  document.getElementById("btn-launch").disabled = false; // campaign is default, no GPU gate for dry-run tier

  // Launch
  document.getElementById("btn-launch").onclick = async () => {
    const errEl = document.getElementById("launch-error");
    errEl.innerHTML = "";
    let kind, args;
    if (currentType === "campaign") {
      const tier = document.getElementById("lf-tier").value;
      if (gpuBusy && tier !== "dry-run") {
        errEl.innerHTML = `<div class="alert error">GPU is busy. Only dry-run tier is available while a job is running.</div>`;
        return;
      }
      if (tier === "compare" && !confirm("Compare tier takes hours. Run it now?")) return;
      ({ kind, args } = currentJob());
    } else if (currentType === "search") {
      if (gpuBusy) { errEl.innerHTML = `<div class="alert error">GPU is busy. Wait for the current job to finish.</div>`; return; }
      ({ kind, args } = currentJob());
    } else {
      ({ kind, args } = currentJob());
    }
    const r = await post("/api/jobs", { kind, args });
    if (r.error) {
      errEl.innerHTML = `<div class="alert error" role="alert"><b>Error:</b> ${esc(r.error)}</div>`;
    } else {
      errEl.innerHTML = `<div class="alert info">Job started: ${esc(r.id)}</div>`;
      refreshJobs();
    }
  };

  renderJobs(jobs);

  document.getElementById("btn-refresh-jobs").onclick = refreshJobs;

  // Poll running jobs every 2s
  clearInterval(_launchPollTimer);
  let tick = 0;
  _launchPollTimer = setInterval(async () => {
    if (!location.hash.startsWith("#/launch")) { clearInterval(_launchPollTimer); _launchPollTimer = null; return; }
    refreshJobs();
    if (++tick % 3) return;                               // GPU state every ~6 s
    const st = await api("/api/status").catch(() => null);
    if (!st || ROOT_LAUNCH !== currentRoot()) return;
    const lk = st.gpu_lock, busy = !!(lk && lk.alive);
    if (busy === gpuBusy) return;
    gpuBusy = busy;
    const nb = document.getElementById("launch-busy");
    if (nb) nb.innerHTML = busyNoteHtml(lk);
    const sb = document.getElementById("search-busy");
    if (sb) sb.style.display = busy ? "" : "none";
    const lb = document.getElementById("btn-launch");
    if (lb) { lb.disabled = busy && currentType === "search"; lb.title = lb.disabled ? "GPU busy — only dry-run is available" : ""; }
    showToast(busy ? "GPU is now busy: GPU actions disabled" : "GPU is free: GPU actions available", busy ? "info" : "good");
  }, 2000);
}

async function refreshJobs() {
  let jobs;
  try { jobs = await api("/api/jobs"); } catch { return; }
  renderJobs(jobs);
}

function renderJobs(jobs) {
  const el2 = document.getElementById("jobs-list");
  if (!el2) return;
  if (!jobs.length) { el2.innerHTML = `<p class="muted">No jobs yet.</p>`; return; }

  el2.innerHTML = jobs.slice().reverse().map(j => {
    const sc = `job-status-${j.status || "done"}`;
    const qpos = Number(j.queue_position) > 0 ? Number(j.queue_position) : null;
    const dur = j.started && j.ended
      ? " · " + ((new Date(j.ended) - new Date(j.started)) / 60000).toFixed(1) + "m"
      : j.status === "running" ? " · running…"
      : j.status === "queued" ? (qpos ? ` · queued (position ${qpos})` : " · queued")
      : "";

    const logLines = (j.log_tail || []).join("\n");
    const cancelBtn = j.status === "running"
      ? `<button class="btn danger cancel-job-btn" data-job-id="${esc(j.id)}" title="Stops the run: the job's process tree is killed and a gpu-clean pass runs after GPU jobs">Stop run</button>`
      : j.status === "queued"
        ? `<button class="btn danger cancel-job-btn" data-job-id="${esc(j.id)}" data-queued="1" title="Removes this request from the queue — nothing has started yet">Cancel queued</button>`
        : "";

    // Try to extract run ID from log
    let runLink = "";
    if (j.log_tail) {
      const logText = j.log_tail.join(" ");
      const rm = logText.match(/runs[/\\]([0-9]{8}T[0-9]{6}Z-[a-z]+-[0-9a-f]{6})/);
      if (rm) runLink = `<a class="btn" href="#/run/${esc(rm[1])}" style="font-size:0.8rem">Open run →</a>`;
    }

    return `<div class="job-row">
      <div class="job-head">
        <div>
          <span class="job-title">${esc(j.kind || "")} · <span class="mono">${esc(j.id || "")}</span></span>
          <span class="${sc}"> ${esc(j.status || "")}${esc(dur)}</span>
        </div>
        <div class="btn-row" style="gap:6px">${cancelBtn}${runLink}</div>
      </div>
      <div class="mono muted" style="font-size:0.78rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc((j.command || j.argv || []).join?.(" ") || j.command || "")}</div>
      ${logLines ? `<div class="log-tail" style="max-height:100px">${esc(logLines)}</div>` : ""}
    </div>`;
  }).join("");

  // Attach cancel event via delegation (avoids XSS risk from inline onclick)
  el2.querySelectorAll(".cancel-job-btn").forEach(btn => {
    btn.onclick = async () => {
      const wasQueued = btn.dataset.queued === "1";
      if (!wasQueued && !confirm("Cancel this job?")) return;
      const r = await post("/api/job/" + btn.dataset.jobId + "/cancel",
                           wasQueued ? { only_queued: true } : {});
      if (r.error) showToast(r.error, "error");
      else if (wasQueued) showToast("Queued request cancelled — nothing had started.", "info");
      else showToast("Stop requested — the job is killed and a gpu-clean pass runs after GPU jobs.", "info");
      refreshJobs();
    };
  });
}

// ── View G: Glossary ───────────────────────────────────────────────

function viewGlossary() {
  const ROOT = currentRoot();     // this view's own container (see route())
  ROOT.innerHTML = `
    <div class="stack" style="gap:24px">
      <div>
        <div class="eyebrow">Reference</div>
        <h2>Glossary</h2>
        <p class="muted" style="font-size:0.85rem">Plain-language meaning of every number the GUI shows. Hover any underlined term in the app to see a tooltip.</p>
      </div>
      <div class="glossary-list">
        ${Object.entries(GLOSSARY).map(([key, t]) => `
          <div class="glossary-entry">
            <div style="display:flex;align-items:baseline;gap:12px;flex-wrap:wrap">
              <span class="g-key">${esc(key)}</span>
              <span class="g-label">${esc(t.label)}</span>
              ${t.unit ? `<span class="g-unit">[${esc(t.unit)}]</span>` : ""}
            </div>
            <div class="g-long">${esc(t.long)}</div>
          </div>
        `).join("")}
      </div>
    </div>`;
}

// ── Init ───────────────────────────────────────────────────────────

route();
// The nav pill's dedicated 10 s poll starts once the page has loaded. Modules run before
// DOMContentLoaded fires, so the event always lands after boot; the listener keeps the offline
// node import of this module timer-free (its shim's addEventListener is a no-op).
/** Any `<button data-copy="text">` copies its text and says so on the button itself. */
document.addEventListener("click", async ev => {
  const btn = ev.target && ev.target.closest ? ev.target.closest("button[data-copy]") : null;
  if (!btn) return;
  const was = btn.textContent;
  try { await navigator.clipboard.writeText(btn.dataset.copy); btn.textContent = "Copied"; }
  catch { btn.textContent = "Select the text and press Ctrl+C"; }      // no clipboard access in this browser
  setTimeout(() => { btn.textContent = was; }, 2000);
});
document.addEventListener("DOMContentLoaded", startNavRunPill, { once: true });
document.addEventListener("DOMContentLoaded", () => mountJump({ api }), { once: true });

// Redraw charts on theme change. route() replaces #view-root, so snapshot scroll and
// filter/form state, re-render, then restore once the async view has settled. The one
// requestAnimationFrame retry catches views that render in stages (wallSection cards).
function snapshotViewState() {
  const snap = { y: window.scrollY, fields: [] };
  document.querySelectorAll(".filter-bar input, .form-grid input, .form-grid select, textarea")
    .forEach(el => snap.fields.push([el, el.value]));
  return snap;
}

function restoreViewState(snap) {
  if (!snap) return;
  window.scrollTo(0, snap.y);
  snap.fields.forEach(([el, v]) => {
    if (el.isConnected && el.value !== v) el.value = v;
  });
}

async function routeAndRestore() {
  const snap = snapshotViewState();
  await route();
  restoreViewState(snap);
  requestAnimationFrame(() => restoreViewState(snap));
}

matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", () => {
  // A pinned preference (explicit data-theme) wins; re-rendering here is pure waste.
  if (document.documentElement.hasAttribute("data-theme")) return;
  routeAndRestore();
});
new MutationObserver(() => { routeAndRestore(); })
  .observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

// ── Keyboard access for clickable table rows (rows use onclick for navigation) ──────────────────
new MutationObserver(() => {
  document.querySelectorAll("tr.clickable:not([tabindex]), tr[onclick]:not([tabindex])")
    .forEach(tr => { tr.tabIndex = 0; tr.setAttribute("role", "link"); });
}).observe(document.body, { childList: true, subtree: true });
document.addEventListener("keydown", e => {
  const tr = e.target.closest && e.target.closest("tr[role=link]");
  if (tr && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); tr.click(); }
});

// ── Charts are drawn 1:1 at their measured width: re-render the view after a real width change ──
let _lastW = window.innerWidth, _rsz = null;
window.addEventListener("resize", () => {
  clearTimeout(_rsz);
  _rsz = setTimeout(() => {
    if (Math.abs(window.innerWidth - _lastW) < 40 || !document.querySelector("svg[data-chart]")) return;
    _lastW = window.innerWidth;
    const y = window.scrollY; route(); setTimeout(() => window.scrollTo(0, y), 600);
  }, 350);
});


// ── View: Typologies (every classical horn, hybrid and mesher family) ─────────────────────────────
const TYP_GROUP = {
  classical: ["Classical horns", "Textbook profiles (conical, exponential, hyperbolic-exponential, tractrix, OS) built from their formulas and handed to Magnus's FREEFORM mesher as exact wall anchors."],
  hybrid: ["Hybrids", "Combinations: a different profile in each plane (H/V), a convex blend of two profiles, or small monotone perturbations of a classical wall."],
  magnus: ["Magnus mesher families", "OSSE, R-OSSE, ICW and FREEFORM as Magnus's mesher defines them."],
  legacy: ["Utility / legacy", "Test and adapter configs, not meant for typology comparison."],
  home: ["Home landscape (2026-11-15)", "The landscape 80 H x 50 V / 700 Hz home-horn cells. Bridge cells (rolled rectangle, R-OSSE rectangle, Crowe sections) need their own CLI entry point, so they are listed disabled here."],
};

/** Morph status pill: "Morph searched" when the config searches Ath Morph knobs, "Morph" when it
 *  can take Morph (enable it in the shape sandbox), nothing for rows/grid typologies. */
function morphPill(c) {
  if (!c || !c.morph_capable) return "";
  return c.morph_searched
    ? ` <span class="pill good" style="font-size:0.66rem" title="this config searches Ath Morph knobs">Morph searched</span>`
    : ` <span class="pill" style="font-size:0.66rem" title="can take Ath Morph — turn it on in the shape sandbox (and tick search to add it to runs)">Morph</span>`;
}

async function viewTypologies() {
  const ROOT = currentRoot();     // this view's own container (see route())
  skel();
  let typs, briefs;
  try { [typs, briefs] = await Promise.all([api("/api/typologies"), api("/api/briefs")]); }
  catch (e) { ROOT.innerHTML = errBanner("Could not load typologies: " + e.message); return; }
  await loadParamCatalog();       // P9: typology descriptions + knob-name chips with hover docs
  const groups = {};
  for (const t of typs) (groups[t.group] = groups[t.group] || []).push(t);
  ROOT.innerHTML = `<div class="stack" style="gap:26px">
    <div id="typ-seed-check">${seedCheckNoteHtml(typs)}</div>
    <div>
      <div class="eyebrow">Horn families</div>
      <h2>Typologies</h2>
      <p class="muted prose">Every family the search can run. Pick one or more to screen against a brief; a family that cannot meet a brief (an axisymmetric horn on a 90 × 60° brief) is greyed out there. Results are the latest campaign of each tier per brief; the outline is that family's best design so far. Le Cléac'h is disabled until a verifiable published construction is available.</p>
    </div>
    ${Object.entries(groups).map(([g, list]) => `
      <section class="stack" style="gap:12px">
        <div><h3>${esc((TYP_GROUP[g] || [g])[0])}</h3><p class="muted" style="margin:2px 0 0">${esc((TYP_GROUP[g] || ["", ""])[1])}</p></div>
        <div class="typ-grid">${list.map(t => typCard(t, briefs)).join("")}</div>
      </section>`).join("")}
  </div>`;
  wireSeedCheck("typ-seed-check", typs, () => viewTypologies());
  requestAnimationFrame(() => {
    ROOT.querySelectorAll("svg.typ-prof").forEach(sv => {
      const t = typs.find(x => x.name === sv.dataset.name);
      const r = (t.results || []).find(x => x.profile);
      if (r) wallSection(sv, [{ profile: r.profile, color: css("--best"), filled: true }], { H: 120, compact: true });
    });
  });
  // Card-level sandbox navigation: a click anywhere on the card (or Enter/Space on the focused
  // card) opens #/typology/<name>, while every existing affordance inside — the screen-on pills,
  // run links, the open-sandbox link, tooltip terms — still receives its own event first.
  ROOT.querySelectorAll(".typ-card[data-open]").forEach(card => {
    const go = () => { location.hash = card.dataset.open; };
    card.addEventListener("click", e => {
      if (e.target.closest("a, button, input, select, label, .term")) return;
      go();
    });
    card.addEventListener("keydown", e => {
      if (e.target !== card) return;
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); }
    });
  });
}

function typCard(t, briefs) {
  const res = (t.results || []).map(r => r.no_valid
    ? `<tr><td>${brk(r.brief)}</td><td>${esc(r.tier)}</td><td colspan="3" class="warn-text">no valid design under this brief (starting design outside its size envelope)</td></tr>`
    : `<tr>
      <td>${brk(r.brief)}</td><td>${esc(r.tier)}</td>
      <td class="r">${r.rank}/${r.of}</td>
      <td class="r">${r.best_run_id ? `<a href="#/run/${esc(r.best_run_id)}" title="open the best run">${fmt(r.median_j)}</a>` : fmt(r.median_j)}</td>
      <td class="r">${r.dims ? esc(Math.round(r.dims.mouth_w_mm) + "×" + Math.round(r.dims.mouth_h_mm) + "×" + Math.round(r.dims.depth_mm)) : "–"}</td></tr>`).join("");
  const fits = briefs.map(b => {
    const c = (t.compat || {})[b.name] || { ok: true };
    return c.ok && !t.disabled
      ? `<a class="pill good" href="#/launch?brief=${encodeURIComponent(b.name)}&families=${encodeURIComponent(t.name)}&tier=screen" title="Screen ${esc(t.name)} on ${esc(b.name)}">▶ ${esc(b.name)}</a>`
      : `<span class="pill" title="${esc(c.reason || "disabled")}" style="opacity:0.55">${esc(b.name)}</span>`;
  }).join(" ");
  const fitCount = briefs.filter(b => ((t.compat || {})[b.name] || { ok: true }).ok && !t.disabled).length;
  const hasProf = (t.results || []).some(r => r.profile);
  const previewOnly = t.preview_only
    ? ` <span class="pill" style="font-size:0.66rem" title="bridge geometry: the sandbox preview runs through the cell's own CLI; a search must be launched there, not by the stock campaign path">preview only</span>`
    : "";
  // The whole card opens the typology's shape sandbox (owner ask 2). The affordance is an
  // honest small link (works without the click handler, keeps its own href); the card itself
  // is focusable + keyboard-activatable, and every existing link/button inside still wins.
  return `<article class="card typ-card" data-open="#/typology/${esc(t.name)}" tabindex="0"
      role="link" aria-label="open the ${esc(t.name)} shape sandbox">
    <div class="typ-head">
      <div><div class="typ-name">${typologyTipHtml(t)}</div>
        <a class="typ-open" href="#/typology/${esc(t.name)}" title="open the shape sandbox for this typology">open sandbox →</a>
        <div class="muted typ-meta">${esc(t.symmetry === "axisymmetric" ? "axisymmetric" : "H/V (different planes)")} · ${t.n_knobs} shape parameters · screen ${t.budget.screen} / compare 2 × ${t.budget.compare} evals${morphPill(t)}${previewOnly}</div></div>
      ${hasProf ? `<svg class="typ-prof" data-name="${esc(t.name)}" aria-label="best design cross-section"></svg>` : `<div class="typ-prof empty muted">${t.preview_only ? "no solved design yet - open the sandbox for the live seed preview" : "no solved design yet"}</div>`}
    </div>
    <p class="typ-desc">${esc(t.description || "")}</p>
    ${typologyChipsHtml(t.name)}
    ${res ? `<div class="tbl-wrap"><table class="compact"><thead><tr><th>Brief</th><th>Tier</th><th class="r">Rank</th><th class="r">Score</th><th class="r">W×H×D mm</th></tr></thead><tbody>${res}</tbody></table></div>`
          : `<p class="muted" style="margin:0">Not run in any campaign yet.</p>`}
    <details class="typ-fits-wrap"><summary class="muted">${t.preview_only ? "Preview / launch" : "Screen on a brief"} <span class="mono">${t.preview_only ? "preview only - launch via its own CLI" : `(${fitCount} of ${briefs.length} fit)`}</span></summary>
      <div class="typ-fits">${t.preview_only ? `<p class="muted" style="margin:0">This bridge cell is previewable in the sandbox; its search must be launched through its own geometry CLI (see the description).</p>` : fits}</div></details>
  </article>`;
}
