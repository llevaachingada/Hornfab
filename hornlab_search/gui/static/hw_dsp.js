// hw_dsp.js — hornlab-search GUI   AGPL-3.0-or-later
//
// Horn + woofer · crossover preview (P7 —
// docs/research/system_woofer_2026-11-18/GUI_COMPLETION_HANDOFF_2026-11-19.md §5.9;
// GUI_SENIOR_REVIEW_2026-11-20.md §4 step 13):
//   #/hw/case/<exp>/<case>/crossover
//
// POST /api/hw/dsp-preview {case:"<exp>/<case>"} is the only data source. The response carries the
// committed spec's DSP point/ranges, per-channel filtered SPL and phase bases, the
// validate_dsp_point verdicts, the locked "System sum" record and the permanent captions.
//
// The page applies no acoustics in JS: it formats and plots. Per-channel charts stay on their own
// axes and are never overlaid. A combined curve is drawn ONLY when the server admits the case with
// a validated CalibrationRecord (`admission.admitted`), and it is labelled with the record's
// quality, observed band, distance, model and numerical uncertainty. Editing the bounded DSP
// re-posts the same record; the server recomputes on the CPU and never starts a solver.
//
// Native redesign §4 / correction §3C: the raw per-channel curves and a RAW / stored-record
// picker paint first, so the page is useful on load instead of a refusal screen. Sample support
// (count, band, maximum adjacent spacing) and the RAW plotted peak-to-peak are shown before any
// masked/diagnostic number; no "optimum", "pass" or "measured" wording is applied to a synthetic
// or sparse result. When the run carries a polar observation domain, compact H/V cuts come from
// the existing /api/hw/basis payload (angles_deg + rel_db, signed angles, stored sample markers);
// no angle is invented and no full-sphere map is drawn.

import { chart, niceTicks, css, NS } from "./charts.js";
import { tip } from "./glossary.js";

const esc = s => (s == null ? "—" : String(s))
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
  .replace(/"/g, "&quot;").replace(/'/g, "&#39;");

function brk(s) {
  return esc(s).replace(/([_\-./])/g, "$1<wbr>");
}

const num = (v, d = 2) => (v == null || !isFinite(v)) ? "—" : Number(v).toFixed(d);
const isFiniteNum = v => v != null && isFinite(Number(v));

const encKey = key => String(key).split("/").map(encodeURIComponent).join("/");
const caseHref = key => "#/hw/case/" + encKey(key);

const hashQuery = () => new URLSearchParams((location.hash.split("?")[1] || ""));
const readQuery = (q) => {
  if (typeof q !== "string" || !q) return hashQuery();
  return new URLSearchParams(q.replace(/^[#/]+/, "").replace(/^\?/, ""));
};

function skel(root, msg = "") {
  root.setAttribute("aria-busy", "true");
  root.innerHTML = `<div class="stack" style="gap:18px;opacity:0.6" aria-hidden="true">
    <div class="skeleton-block" style="height:2.2rem;width:min(260px,60%)"></div>
    <div class="skeleton-block" style="height:1rem;width:min(400px,80%)"></div>
    <div class="skeleton-block" style="height:180px"></div>
  </div>${msg ? `<p class="sr-only" role="status">${esc(msg)}…</p>` : ""}`;
}
const busyDone = root => root.removeAttribute("aria-busy");

async function apiPost(path, body) {
  const r = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) {
    let msg = r.status + "";
    try { msg += " " + ((await r.json()).error || ""); } catch { /* not JSON */ }
    throw new Error(msg);
  }
  return r.json();
}

async function apiGet(path) {
  const r = await fetch(path);
  if (!r.ok) {
    let msg = r.status + "";
    try { msg += " " + ((await r.json()).error || ""); } catch { /* not JSON */ }
    throw new Error(msg);
  }
  return r.json();
}

const errBanner = msg => `<div class="alert error" role="alert"><b>Error:</b> ${esc(msg)}</div>`;

function pageHead({ eyebrow, title, id, pills = "" }) {
  return `<div>
    <div class="eyebrow">${esc(eyebrow)}</div>
    <h2>${esc(title)}</h2>
    <p id="hwd-head-id" class="mono muted" style="font-size:0.78rem;overflow-wrap:anywhere">${brk(id || "")}</p>
    ${pills ? `<div class="pill-row" style="margin:8px 0 0">${pills}</div>` : ""}
  </div>`;
}

const CHANNEL_NAME = { woofer: "Woofer", horn: "Horn" };
const CHANNEL_REF = {
  woofer: "Pa per 2.83 V",
  horn: "Pa per 1 m/s",
};

// ── Scoped layout styles (this module only; app.css untouched) ──────────────

const STYLE_ID = "hw-dsp-style";
const DSP_CSS = `
#hw-dsp-view { min-width:0; }
#hw-dsp-view [hidden] { display:none !important; }
#hw-dsp-view .hint { font-size:0.8rem; color:var(--muted); line-height:1.45; }
#hw-dsp-view code { overflow-wrap:anywhere; }
#hw-dsp-view .form-grid > * { min-width:0; }
#hw-dsp-view .form-grid input, #hw-dsp-view .form-grid select {
  min-width:0; max-width:100%; }
#hw-dsp-view input:disabled, #hw-dsp-view select:disabled {
  background:var(--bg); color:var(--label); }
#hw-dsp-view .form-grid label { white-space:normal; }

.hwd-phase-row { display:flex; flex-wrap:wrap; gap:8px 12px; align-items:center; min-width:0; }
.hwd-phase-row .form-label { margin:0; }
#hw-dsp-view [data-phase][aria-pressed="true"] {
  background:var(--accent-soft); color:var(--accent); border-color:var(--accent); font-weight:600; }

.hwd-chart { min-width:0; }
.hwd-chart svg { max-width:100%; height:auto; }

.hwd-peq { display:grid; grid-template-columns:max-content repeat(3,minmax(0,1fr));
  gap:6px 8px; align-items:center; min-width:0; }
.hwd-peq .hwd-peq-h { font-family:var(--f-mono); font-size:0.68rem; color:var(--label);
  text-transform:uppercase; letter-spacing:0.04em; overflow-wrap:anywhere; }
.hwd-peq input { width:100%; min-width:0; max-width:100%; }

.hwd-table { width:100%; border-collapse:collapse; font-size:0.8rem; min-width:560px; }
.hwd-table th, .hwd-table td {
  padding:4px 6px; border-bottom:1px solid var(--rule); text-align:left; vertical-align:top;
  overflow-wrap:anywhere; }
.hwd-table th { font-family:var(--f-mono); font-size:0.68rem; color:var(--label);
  text-transform:uppercase; letter-spacing:0.04em; background:var(--surface); position:sticky; top:0; z-index:1; }
.hwd-table td.n, .hwd-table th.n { text-align:right; font-variant-numeric:tabular-nums; }

@media (max-width:700px) {
  .hwd-peq { grid-template-columns:max-content repeat(3,minmax(0,1fr)); }
}
`;

function ensureStyles() {
  if (typeof document === "undefined" || document.getElementById(STYLE_ID)) return;
  const s = document.createElement("style");
  s.id = STYLE_ID;
  s.textContent = DSP_CSS;
  document.head.appendChild(s);
}

// ── chart helpers (plot only; all values arrive from the API) ──────────────

function paddedRange(values) {
  const nums = values.filter(v => v != null && isFinite(Number(v))).map(Number);
  if (!nums.length) return [-1, 1];
  let lo = Math.min(...nums), hi = Math.max(...nums);
  if (hi === lo) { hi = lo + 1; lo -= 1; }
  const pad = (hi - lo) * 0.1;
  return [lo - pad, hi + pad];
}

function drawChart(host, opts) {
  if (!host) return;
  host.innerHTML = "";
  const svg = document.createElementNS(NS, "svg");
  svg.style.width = "100%";
  host.appendChild(svg);
  chart(svg, opts);
}

function channelLabel(c) {
  return CHANNEL_NAME[c.channel] || String(c.channel || "channel");
}

// ── data quality / scenario helpers (format only; every value is the API's) ──

/** Sample support of the plotted grid: count, band and the largest adjacent frequency ratio. */
function sampleSupport(freqs) {
  const f = (Array.isArray(freqs) ? freqs : []).filter(isFiniteNum).map(Number)
    .sort((a, b) => a - b);
  let maxRatio = null;
  for (let i = 1; i < f.length; i += 1) {
    if (!(f[i - 1] > 0)) continue;
    const r = f[i] / f[i - 1];
    if (maxRatio == null || r > maxRatio) maxRatio = r;
  }
  return { n: f.length, lo: f.length ? f[0] : null, hi: f.length ? f[f.length - 1] : null, maxRatio };
}

/** Peak-to-peak of one plotted curve, over its own finite samples. Raw: no masking is applied. */
function peakToPeakDb(values) {
  const v = (Array.isArray(values) ? values : []).filter(isFiniteNum).map(Number);
  if (v.length < 2) return null;
  return Math.max(...v) - Math.min(...v);
}

const signed = (v, d = 2, unit = "") =>
  !isFiniteNum(v) ? "—" : `${Number(v) > 0 ? "+" : ""}${Number(v).toFixed(d)}${unit}`;

/** Path length of a relative delay in air at 343 m/s (display conversion only). */
const delayMm = ms => !isFiniteNum(ms) ? null : Math.abs(Number(ms)) * 343;

function splChartOpts(c, freqs) {
  const vals = Array.isArray(c.spl_db) ? c.spl_db : [];
  const pts = freqs.map((f, i) => [f, vals[i] == null || !isFinite(vals[i]) ? null : vals[i]]);
  const [lo, hi] = paddedRange(vals);
  const name = channelLabel(c);
  return {
    H: 240, xlog: true,
    xlim: [freqs[0], freqs[freqs.length - 1]],
    ylim: [lo, hi], yticks: niceTicks(lo, hi, 5),
    xlabel: "Hz", ylabel: "dB SPL",
    series: [{ pts, color: css("--accent"), w: 2 }],
    markers: freqs.length <= 40,
    ariaLabel: `${name} filtered SPL in dB SPL per ${c.per_input || "its declared input"}; one channel, not summed.`,
  };
}

function phaseChartOpts(c, freqs, mode) {
  const raw = mode === "unwrapped" ? c.phase_unwrapped_deg : c.phase_deg;
  const vals = Array.isArray(raw) ? raw : [];
  const pts = freqs.map((f, i) => [f, vals[i] == null || !isFinite(vals[i]) ? null : vals[i]]);
  const name = channelLabel(c);
  let lo = -180, hi = 180;
  let yticks = [-180, -90, 0, 90, 180];
  if (mode === "unwrapped") {
    [lo, hi] = paddedRange(vals);
    yticks = niceTicks(lo, hi, 5);
  }
  return {
    H: 240, xlog: true,
    xlim: [freqs[0], freqs[freqs.length - 1]],
    ylim: [lo, hi], yticks,
    xlabel: "Hz", ylabel: "phase (deg)",
    series: [{ pts, color: css("--best"), w: 2 }],
    hlines: [{ y: 0, color: css("--rule"), dash: true }],
    markers: freqs.length <= 40,
    ariaLabel: `${name} filtered phase (${mode}) in degrees; one channel, not summed.`,
  };
}

function totalChartOpts(total, freqs, mode) {
  const raw = mode === "unwrapped" ? total.phase_unwrapped_deg : total.phase_deg;
  const vals = Array.isArray(raw) ? raw : [];
  const pts = freqs.map((f, i) => [f, vals[i] == null || !isFinite(vals[i]) ? null : vals[i]]);
  let lo = -180, hi = 180;
  let yticks = [-180, -90, 0, 90, 180];
  if (mode === "unwrapped") {
    [lo, hi] = paddedRange(vals);
    yticks = niceTicks(lo, hi, 5);
  }
  return {
    H: 240, xlog: true,
    xlim: [freqs[0], freqs[freqs.length - 1]],
    ylim: [lo, hi], yticks,
    xlabel: "Hz", ylabel: "phase (deg)",
    series: [{ pts, color: css("--best"), w: 2 }],
    hlines: [{ y: 0, color: css("--rule"), dash: true }],
    markers: freqs.length <= 40,
    ariaLabel: "Combined calibrated phase (unwrapped/wrapped) in degrees; a model result.",
  };
}

function totalLevelChartOpts(total, freqs) {
  const vals = Array.isArray(total.level_db) ? total.level_db : [];
  const pts = freqs.map((f, i) => [f, vals[i] == null || !isFinite(vals[i]) ? null : vals[i]]);
  const [lo, hi] = paddedRange(vals);
  return {
    H: 240, xlog: true,
    xlim: [freqs[0], freqs[freqs.length - 1]],
    ylim: [lo, hi], yticks: niceTicks(lo, hi, 5),
    xlabel: "Hz", ylabel: "dB SPL (model)",
    series: [{ pts, color: css("--accent"), w: 2 }],
    markers: freqs.length <= 40,
    ariaLabel: "Combined calibrated level in dB SPL re 20 uPa at the record's declared " +
      "reference; a model result under the record's assumptions, not a measurement.",
  };
}

// ════════════════════════════════════════════════════════════════════════════
// Crossover preview — #/hw/case/<exp>/<case>/crossover
// ════════════════════════════════════════════════════════════════════════════

export async function viewHwDsp(root, exp, caseName, query = "") {
  const key = `${exp}/${caseName}`;
  const route = "#/hw/case/" + encKey(key) + "/crossover";
  const q = readQuery(query);
  const state = {
    phase: q.get("phase") === "unwrapped" ? "unwrapped" : "wrapped",
    // A selection travels as a record id in the URL, so a reopened page reproduces the same
    // calibrated view without ever carrying a record body or a path.
    calibrationId: q.get("cal") || null,
    catalogue: null,
    defaults: null,
    record: null,
    seq: 0,
    polarDomains: null,
    cuts: null,
    cutFreq: null,
    cutsBusy: false,
    exp, caseName, key, route,
  };
  skel(root, "Loading the crossover preview");
  let r;
  let catalogue = null;
  try {
    const body = { case: key };
    if (state.calibrationId) body.calibration_id = state.calibrationId;
    [r, catalogue] = await Promise.all([
      apiPost("/api/hw/dsp-preview", body),
      apiGet("/api/hw/calibrations?case=" + encodeURIComponent(key)).catch(e => ({ error: e.message })),
    ]);
  } catch (e) {
    busyDone(root);
    root.innerHTML = `<div class="stack" style="gap:14px">
      ${pageHead({
        eyebrow: "Horn + woofer · Case · crossover preview",
        title: "Crossover preview",
        id: key,
        pills: `<span class="pill">per-channel only</span><span class="pill">no system sum</span>`,
      })}
      ${errBanner(e.message)}
      <div class="btn-row"><a class="btn" href="${caseHref(key)}">← Back to the case</a></div>
    </div>`;
    return;
  }
  busyDone(root);
  if (!root.isConnected) return;
  ensureStyles();
  state.catalogue = catalogue;
  state.defaults = r && r.dsp && r.dsp.point ? { ...r.dsp.point } : null;
  state.record = (r && typeof r.calibration_record === "object") ? r.calibration_record : null;
  if (r && r.admission && r.admission.admitted && r.calibration && r.calibration.calibration_id) {
    state.calibrationId = r.calibration.calibration_id;
  }
  renderView(root, state, r, state.calibrationId && !(r && r.editable)
    ? "The stored record named in the URL was not admitted for this case; the sum stays locked."
    : null);
}

/** Re-post the preview for one DSP point / calibration selection, with a stale-response guard. */
async function loadPreview(state, point, notice) {
  const body = { case: state.key };
  if (point) body.point = point;
  if (state.calibrationId) body.calibration_id = state.calibrationId;
  else if (state.record) body.calibration = state.record;
  const my = ++state.seq;
  const next = await apiPost("/api/hw/dsp-preview", body);
  if (my !== state.seq) return null;             // a newer request already answered
  if (next && typeof next.calibration_record === "object") state.record = next.calibration_record;
  if (next && next.admission && next.admission.admitted && next.calibration) {
    state.calibrationId = next.calibration.calibration_id || state.calibrationId;
  }
  if (!next || !next.admission || !next.admission.admitted) state.calibrationId = state.calibrationId;
  return { next, notice };
}

function setCalParam(state, id) {
  const p = new URLSearchParams(location.hash.split("?")[1] || "");
  if (id) p.set("cal", id); else p.delete("cal");
  if (state.phase === "unwrapped") p.set("phase", "unwrapped"); else p.delete("phase");
  const suffix = p.toString();
  history.replaceState(null, "", state.route + (suffix ? "?" + suffix : ""));
}

/** The DSP point currently in the form, or null when the form is absent/locked. */
function currentPoint(root) {
  const form = root.querySelector("#hwd-form");
  if (!form) return null;
  const data = new FormData(form);
  const point = {
    crossover_type: String(data.get("crossover_type") || ""),
    xo_hz: Number(data.get("xo_hz")),
    gain_db_woofer: Number(data.get("gain_db_woofer")),
    gain_db_horn: Number(data.get("gain_db_horn")),
    relative_delay_ms: Number(data.get("relative_delay_ms")),
    polarity_woofer: Number(data.get("polarity_woofer")),
    peq_bands_woofer: [],
  };
  for (let i = 0; i < 2; i += 1) {
    const fc = data.get(`peq_fc_${i}`);
    if (fc == null || String(fc).trim() === "") continue;
    point.peq_bands_woofer.push([Number(fc), Number(data.get(`peq_gain_${i}`)),
                                 Number(data.get(`peq_q_${i}`))]);
  }
  // A locked form still has a disabled `select`, so FormData can yield ""/NaN.  Never post that:
  // a NaN becomes `null` in JSON and the server would have to guess.
  const numbers = [point.xo_hz, point.gain_db_woofer, point.gain_db_horn,
                   point.relative_delay_ms, point.polarity_woofer];
  if (numbers.some(v => !isFiniteNum(v)) || !point.crossover_type) return null;
  return point;
}

/** Recompute one point on the CPU and re-render; a stale answer is dropped by the guard. */
async function applyPoint(root, state, point, notice) {
  if (!point) return;
  try {
    const out = await loadPreview(state, point, notice);
    if (!out || !root.isConnected) return;
    renderView(root, state, out.next, out.notice);
  } catch (e) {
    if (!root.isConnected) return;
    const host = root.querySelector("#hwd-form")?.closest("section")
      || root.querySelector("#hwd-calibration");
    if (host) host.insertAdjacentHTML("beforeend", errBanner(e.message));
  }
}

const PRESET_PREFIX = "hw_dsp_presets:";

function readPresets(key) {
  try {
    const raw = localStorage.getItem(PRESET_PREFIX + key);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed)
      ? parsed.filter(p => p && typeof p.name === "string" && p.point && typeof p.point === "object")
      : [];
  } catch { return []; }
}

function writePresets(key, list) {
  try { localStorage.setItem(PRESET_PREFIX + key, JSON.stringify(list.slice(0, 24))); }
  catch { /* a blocked storage must not break the workbench */ }
}

function savePreset(key, name, point) {
  const list = readPresets(key).filter(p => p.name !== name);
  list.push({ name, point });
  writePresets(key, list);
}

function deletePreset(key, name) {
  writePresets(key, readPresets(key).filter(p => p.name !== name));
}

function renderView(root, state, r, notice) {
  const key = state.key;
  const locked = r && typeof r.locked === "object" ? r.locked : null;
  const dsp = r && r.dsp && typeof r.dsp === "object" ? r.dsp : null;
  const channels = r && Array.isArray(r.channels) ? r.channels : [];
  const freqs = r && Array.isArray(r.frequencies_hz) ? r.frequencies_hz : [];
  const verdicts = r && Array.isArray(r.verdicts) ? r.verdicts : [];
  const captions = r && Array.isArray(r.captions) ? r.captions : [];
  const admission = r && r.admission ? r.admission : null;
  const labels = r && r.labels ? r.labels : null;
  const total = r && r.calibrated_total ? r.calibrated_total : null;
  const editable = !!(r && r.editable) && !!total;
  const chartSpecs = [];

  const dec = locked && locked.decision != null ? locked.decision : 3;
  const risk = locked && locked.risk ? locked.risk : "R1";
  const admitted = !!(admission && admission.admitted);
  const pills = [
    `<span class="pill">per-channel curves</span>`,
    admitted
      ? `<span class="pill good">calibration admitted · decision ${esc(dec)}</span>`
      : `<span class="pill warn">sum locked · decision ${esc(dec)} · ${esc(risk)}</span>`,
  ].join("");

  function rangeAttr(rng, which) {
    if (!Array.isArray(rng) || rng.length < 2 || !isFiniteNum(rng[which])) return "";
    return which === 0 ? ` min="${esc(rng[0])}"` : ` max="${esc(rng[1])}"`;
  }

  function disabledAttr() { return editable ? "" : " disabled"; }

  function controlsHtml(d) {
    const p = d.point || {};
    const rng = d.ranges || {};
    const types = Array.isArray(rng.crossover_types) && rng.crossover_types.length
      ? rng.crossover_types.slice() : (p.crossover_type ? [p.crossover_type] : []);
    if (p.crossover_type && types.indexOf(p.crossover_type) < 0) types.push(p.crossover_type);
    const typeOpts = types.map(t => `<option value="${esc(t)}"${String(t) === String(p.crossover_type) ? " selected" : ""}>${esc(t)}</option>`).join("");
    const pol = Number(p.polarity_woofer) === -1 ? "-1" : "1";
    const peqBands = Array.isArray(p.peq_bands_woofer) ? p.peq_bands_woofer : [];
    const nPeq = Math.max(0, Math.min(2, Number(rng.peq_max_bands) || 2));
    const peqRows = Array.from({ length: nPeq }).map((_, i) => {
      const b = Array.isArray(peqBands[i]) ? peqBands[i] : [];
      const boostMax = isFiniteNum(rng.peq_max_boost_db) ? ` max="${esc(rng.peq_max_boost_db)}"` : "";
      return `<span class="hwd-peq-h">Band ${i + 1}</span>
        <input type="number" name="peq_fc_${i}"${disabledAttr()} value="${esc(b[0] == null ? "" : b[0])}" placeholder="—"
          aria-label="PEQ band ${i + 1} fc (Hz)"${editable ? "" : ` title="Locked: no validated CalibrationRecord."`}>
        <input type="number" name="peq_gain_${i}"${disabledAttr()} value="${esc(b[1] == null ? "" : b[1])}" placeholder="—"${boostMax}
          aria-label="PEQ band ${i + 1} gain (dB)"${editable ? "" : ` title="Locked: no validated CalibrationRecord."`}>
        <input type="number" name="peq_q_${i}"${disabledAttr()} value="${esc(b[2] == null ? "" : b[2])}" placeholder="—"
          aria-label="PEQ band ${i + 1} Q"${editable ? "" : ` title="Locked: no validated CalibrationRecord."`}>`;
    }).join("");

    return `<section class="card stack" style="gap:12px">
      <div class="fig-head"><h3 style="margin:0;font-size:1rem">DSP point</h3>
        ${editable
          ? `<span class="pill good">editable · admitted case</span>`
          : `<span class="pill warn">locked · decision ${esc(dec)} · ${esc(risk)}</span>`}</div>
      <p class="hint" role="status">Defaults come from <code>${esc(d.source || "the committed example spec")}</code>.
        ${editable
          ? `Every control is bounded by those ranges and validated again on the server.`
          : `Every control is disabled: editing needs a validated CalibrationRecord
             (${tip("calibration_policy", "calibration policy")}, risk ${esc(risk)}).`}</p>
      ${pointSummaryHtml(d)}
      <p class="hint" role="status">Same physical identity: case <code>${esc(key)}</code>${
        r && r.probe_id ? ` · probe <code>${esc(r.probe_id)}</code>` : ""}${
        r && r.distance_m != null ? ` · ${num(r.distance_m, 2)} m` : ""}. Changing DSP re-posts these
        stored complex fields; it never re-meshes, re-solves or changes the geometry.</p>
      <form id="hwd-form" class="form-grid">
        <label for="hwd-type">Crossover type</label>
        <div><select id="hwd-type" name="crossover_type"${disabledAttr()}>${typeOpts}</select></div>

        <label for="hwd-xo">XO frequency (Hz)</label>
        <div><input id="hwd-xo" name="xo_hz" type="number"${disabledAttr()} value="${esc(p.xo_hz)}"
          ${rangeAttr(rng.xo_hz_range, 0)}${rangeAttr(rng.xo_hz_range, 1)} step="1"></div>

        <label for="hwd-gain-w">Woofer gain (dB)</label>
        <div><input id="hwd-gain-w" name="gain_db_woofer" type="number"${disabledAttr()} value="${esc(p.gain_db_woofer)}"
          ${rangeAttr(rng.gain_db_range, 0)}${rangeAttr(rng.gain_db_range, 1)} step="0.1"></div>

        <label for="hwd-gain-h">Horn gain (dB)</label>
        <div><input id="hwd-gain-h" name="gain_db_horn" type="number"${disabledAttr()} value="${esc(p.gain_db_horn)}"
          ${rangeAttr(rng.gain_db_range, 0)}${rangeAttr(rng.gain_db_range, 1)} step="0.1"></div>

        <label for="hwd-delay">Horn delay (ms, relative to woofer)</label>
        <div><input id="hwd-delay" name="relative_delay_ms" type="number"${disabledAttr()} value="${esc(p.relative_delay_ms)}"
          ${rangeAttr(rng.relative_delay_ms_range, 0)}${rangeAttr(rng.relative_delay_ms_range, 1)} step="0.1"></div>

        <label for="hwd-polarity">Woofer polarity</label>
        <div><select id="hwd-polarity" name="polarity_woofer"${disabledAttr()}>
          <option value="1"${pol === "1" ? " selected" : ""}>Normal (+1)</option>
          <option value="-1"${pol === "-1" ? " selected" : ""}>Inverted (−1)</option>
        </select></div>

        <span class="form-label">PEQ bands</span>
        <div>
          <div class="hwd-peq">
            <span class="hwd-peq-h">Band</span><span class="hwd-peq-h">fc (Hz)</span>
            <span class="hwd-peq-h">Gain (dB)</span><span class="hwd-peq-h">Q</span>
            ${peqRows || `<span class="hint">No PEQ bands allowed by this spec.</span>`}
          </div>
          <p class="hint" id="hwd-locked-note" role="status">Up to ${esc(nPeq)} band(s); the default
            point uses ${esc(peqBands.length)}.</p>
        </div>
        ${editable ? `<span class="form-label">Apply</span>
          <div><div class="btn-row">
            <button type="submit" class="btn btn-sm">Recompute (CPU only)</button>
            <span class="hint" role="status">Same stored fields, new DSP; no solver runs.</span>
          </div></div>` : ""}
      </form>
    </section>`;
  }

  function admissionHtml(a, lab) {
    if (!a) return "";
    const cls = a.admitted ? "good" : "warn";
    return `<section class="card stack" style="gap:8px">
      <div class="fig-head"><h3 style="margin:0;font-size:1rem">Calibration admission</h3>
        <span class="pill ${cls}">${a.admitted ? "admitted" : "refused"}</span></div>
      <div class="${a.admitted ? "alert info" : "alert warn"}" role="status">${esc(a.reason)}</div>
      <p class="hint">Requires: ${esc(a.requires)}. Reason code: <code>${esc(a.reason_code)}</code>${
        a.detail ? ` · ${esc(a.detail)}` : ""}.</p>
      ${lab ? `<div class="tbl-wrap"><table class="hwd-table">
        <thead><tr><th>label</th><th>value</th></tr></thead><tbody>
          <tr><td>calibration state</td><td>${esc(lab.calibration_state)}</td></tr>
          <tr><td>calibration quality</td><td>${esc(lab.calibration_quality)}</td></tr>
          <tr><td>observed band</td><td>${Array.isArray(lab.observed_band_hz)
            ? `${num(lab.observed_band_hz[0], 1)} .. ${num(lab.observed_band_hz[1], 1)} Hz`
            : "—"}</td></tr>
          <tr><td>distance</td><td>${lab.distance_m == null ? "—" : `${num(lab.distance_m, 2)} m`}</td></tr>
          <tr><td>model fidelity</td><td>${esc(lab.model_fidelity)}</td></tr>
          <tr><td>numerical uncertainty</td><td>${esc((lab.numerical_uncertainty || {}).status)} —
            ${esc((lab.numerical_uncertainty || {}).reason)}</td></tr>
          <tr><td>level reference</td><td>${esc(lab.level_reference)}</td></tr>
        </tbody></table></div>` : ""}
    </section>`;
  }

  // ── scenario bar: RAW per-channel basis or one stored record, above the charts ──
  function scenarioBarHtml(cat, lab, adm) {
    const records = cat && Array.isArray(cat.records) ? cat.records : [];
    const admittedRows = records.filter(x => x.admitted);
    const current = state.calibrationId || "";
    const currentOpt = current && !admittedRows.some(x => String(x.calibration_id) === String(current))
      ? `<option value="${esc(current)}" selected>scenario · ${esc(current)}</option>` : "";
    const opts = [
      `<option value=""${current ? "" : " selected"}>RAW · per-channel basis (never summed)</option>`,
      currentOpt,
      ...admittedRows.map(x => {
        const band = Array.isArray(x.validity_band_hz)
          ? ` · ${num(x.validity_band_hz[0], 1)}–${num(x.validity_band_hz[1], 1)} Hz` : "";
        return `<option value="${esc(x.calibration_id)}"${String(x.calibration_id) === String(current) ? " selected" : ""}>`
          + `scenario · ${esc(x.calibration_id)} · ${esc(x.quality || "?")} · ${esc(x.kind || "?")}${esc(band)}</option>`;
      }),
    ].join("");
    const stateText = adm && adm.admitted
      ? `Scenario applied: ${esc((lab || {}).calibration_quality || "record")}${Array.isArray((lab || {}).observed_band_hz)
        ? ` · ${num(lab.observed_band_hz[0], 1)}–${num(lab.observed_band_hz[1], 1)} Hz` : ""}. The two channels share one declared basis; the sum is a model under that record's assumptions.`
      : admittedRows.length
        ? "RAW: separate per-input bases, never summed. Pick a stored scenario only if you want one declared basis."
        : "RAW: separate per-input bases, never summed; no stored record applies to this case. Per-channel curves remain fully usable.";
    return `<section class="card stack" style="gap:8px" id="hwd-scenario-card">
      <div class="fig-head"><h3 style="margin:0;font-size:1rem">Scenario</h3>
        <span class="pill ${adm && adm.admitted ? "good" : "warn"}">${adm && adm.admitted ? "scenario applied" : "RAW"}</span>
        <span class="pill">${esc(admittedRows.length)} stored record(s) apply</span></div>
      <div class="form-grid">
        <label for="hwd-scenario">Basis</label>
        <div>
          <select id="hwd-scenario">${opts}</select>
          <span class="hint" role="status">Nothing is applied silently.</span>
        </div>
      </div>
      <p class="hint" role="status">${stateText}</p>
    </section>`;
  }

  // ── sample support + RAW ripple first, masked/diagnostic second ──
  function dataQualityHtml(list, gridFreqs, lab) {
    const sup = sampleSupport(gridFreqs);
    if (!sup.n) return "";
    const rows = list.map(c => `<tr>
      <td>${esc(channelLabel(c))}</td>
      <td class="n">${esc(c.per_input || "—")}</td>
      <td class="n">${esc((Array.isArray(c.spl_db) ? c.spl_db : []).filter(isFiniteNum).length)}</td>
      <td class="n">${isFiniteNum(peakToPeakDb(c.spl_db)) ? `${num(peakToPeakDb(c.spl_db), 2)} dB` : "—"}</td>
    </tr>`).join("");
    const br = lab && lab.band_restriction ? lab.band_restriction : null;
    const sparse = sup.n <= 3;
    return `<section class="card stack" style="gap:8px" id="hwd-quality">
      <div class="fig-head"><h3 style="margin:0;font-size:1rem">Data quality</h3>
        <span class="pill ${sparse ? "warn" : ""}">${esc(sup.n)} sample${sup.n === 1 ? "" : "s"}</span>
        ${sup.maxRatio != null ? `<span class="pill" title="Largest ratio between adjacent stored samples; nothing is interpolated">max spacing ${esc(sup.maxRatio.toFixed(2))}×</span>` : ""}</div>
      <p class="hint" role="status">Band ${num(sup.lo, 1)}–${num(sup.hi, 1)} Hz · ${esc(sup.n)} stored
        sample${sup.n === 1 ? "" : "s"}${sup.maxRatio != null ? ` · largest adjacent spacing ${esc(sup.maxRatio.toFixed(2))}×` : ""}.
        ${sparse ? `<b>Sparse:</b> ${esc(sup.n)} points cannot support a crossover verdict; no admissible
          point is claimed from this grid.` : ""}</p>
      <div class="tbl-wrap"><table class="hwd-table">
        <thead><tr><th>channel</th><th class="n">reference</th><th class="n">samples</th>
          <th class="n">RAW plotted peak-to-peak</th></tr></thead>
        <tbody>${rows}</tbody></table></div>
      <p class="hint">Raw is primary: the peak-to-peak above is taken from the plotted stored samples and
        no null is masked. ${br
          ? `Diagnostic (secondary): the record's declared band drops
             ${esc((br.dropped_frequencies_hz || []).length)} stored sample(s)
             (${(br.dropped_frequencies_hz || []).map(f => num(f, 1)).join(", ") || "none"}); nothing is
             interpolated to widen the band.`
          : `This preview payload carries no masked metric, so none is shown — a masked value never
             replaces the raw spread.`}</p>
    </section>`;
  }

  // ── the DSP point itself, with signs spelled out (the form keeps the raw numbers) ──
  function pointSummaryHtml(d) {
    const p = (d && d.point) || null;
    if (!p) return "";
    const pol = Number(p.polarity_woofer) === -1 ? "inverted (−1)" : "normal (+1)";
    const dm = delayMm(p.relative_delay_ms);
    const peq = Array.isArray(p.peq_bands_woofer) ? p.peq_bands_woofer.length : 0;
    const maxPeq = Number((d.ranges || {}).peq_max_bands);
    return `<p class="hint" role="status" data-hwd-point-summary>
      Woofer gain <b>${esc(signed(p.gain_db_woofer, 2, " dB"))}</b> ·
      horn gain <b>${esc(signed(p.gain_db_horn, 2, " dB"))}</b> ·
      horn delay <b>${esc(signed(p.relative_delay_ms, 2, " ms"))}</b>${
        dm == null ? "" : ` (≈ ${num(dm, 0)} mm path in air at 343 m/s, sign as entered)`} ·
      woofer polarity <b>${esc(pol)}</b> ·
      crossover <b>${esc(p.crossover_type || "—")}</b> @ ${num(p.xo_hz, 0)} Hz ·
      PEQ ${esc(peq)}${isFinite(maxPeq) ? ` of ${esc(maxPeq)}` : ""} band${peq === 1 ? "" : "s"}.</p>`;
  }

  function phaseToggleHtml() {    return `<section class="card stack" style="gap:8px">
      <div class="hwd-phase-row">
        <span class="form-label">Phase display</span>
        <div class="btn-row" role="group" aria-label="Phase display">
          <button type="button" class="btn btn-sm" data-phase="wrapped"
            aria-pressed="${state.phase === "wrapped"}">Wrapped</button>
          <button type="button" class="btn btn-sm" data-phase="unwrapped"
            aria-pressed="${state.phase === "unwrapped"}">Unwrapped</button>
        </div>
        <span class="hint" role="status">Applies to every phase chart only.</span>
      </div>
    </section>`;
  }

  function channelsHtml(list, gridFreqs) {
    return list.map((c, idx) => {
      const splHost = `hwd-spl-${idx}`;
      const phaseHost = `hwd-phase-${idx}`;
      chartSpecs.push({ id: splHost, kind: "spl", channel: c, freqs: gridFreqs });
      chartSpecs.push({ id: phaseHost, kind: "phase", channel: c, freqs: gridFreqs });
      const pref = c.per_input || "—";
      const refKnown = CHANNEL_REF[c.channel] || "";
      return `<section class="card stack" style="gap:10px">
        <div class="fig-head"><h3 style="margin:0;font-size:1rem">${esc(channelLabel(c))}</h3>
          <span class="pill">${tip("per_input_ref", "per-input reference")}: ${esc(pref)}</span>
          ${c.channel === "horn" ? `<span class="pill">${tip("ideal_horn_source", "ideal horn source")}</span>` : ""}</div>
        <p class="hint" role="status">${esc(refKnown)}${c.reference ? ` · reference ${esc(c.reference)}` : ""}.
          One channel per chart; not summed.</p>
        <div class="grid2">
          <div class="fig">
            <div class="fig-head"><h3>Filtered SPL</h3><span class="muted">${esc(pref)}</span></div>
            <div class="hwd-chart" data-dsp-chart="${splHost}">
              <div class="skeleton-block" style="height:150px"></div>
              <p class="sr-only" role="status">Drawing the SPL chart…</p>
            </div>
            <p class="cap">dB SPL from the API's filtered channel basis; one channel, not summed.</p>
          </div>
          <div class="fig">
            <div class="fig-head"><h3>Filtered phase (<span data-phase-title>${esc(state.phase)}</span>)</h3>
              <span class="muted">${esc(pref)}</span></div>
            <div class="hwd-chart" data-dsp-chart="${phaseHost}">
              <div class="skeleton-block" style="height:150px"></div>
              <p class="sr-only" role="status">Drawing the phase chart…</p>
            </div>
            <p class="cap">Phase in degrees from the API; one channel, not summed.</p>
          </div>
        </div>
      </section>`;
    }).join("");
  }

  function totalHtml(t, lab) {
    if (!t) return "";
    const levelHost = "hwd-total-level";
    const phaseHost = "hwd-total-phase";
    chartSpecs.push({ id: levelHost, kind: "total-level", total: t, freqs });
    chartSpecs.push({ id: phaseHost, kind: "total-phase", total: t, freqs });
    return `<section class="card stack" style="gap:10px">
      <div class="fig-head"><h3 style="margin:0;font-size:1rem">Calibrated system sum</h3>
        <span class="pill good">admitted</span>
        <span class="pill">${esc((lab || {}).calibration_quality || "UNKNOWN")}</span></div>
      <p class="cap">${esc(t.basis)}. dB SPL re 20 uPa at the record's declared reference —
        a model under the record's declared assumptions, never a measurement, sensitivity or dB/W
        figure.</p>
      <p class="hint" role="status">CPU-only recombination (${t.solver_invoked ? "solver invoked" : "no solver invoked"}).</p>
      <div class="grid2">
        <div class="fig">
          <div class="fig-head"><h3>Combined level</h3></div>
          <div class="hwd-chart" data-dsp-chart="${levelHost}"></div>
          <p class="cap">One coherent sum of the calibrated channels at this DSP point.</p>
        </div>
        <div class="fig">
          <div class="fig-head"><h3>Combined phase (<span data-phase-title>${esc(state.phase)}</span>)</h3></div>
          <div class="hwd-chart" data-dsp-chart="${phaseHost}"></div>
          <p class="cap">Unwrapped/wrapped phase of the same coherent sum.</p>
        </div>
      </div>
    </section>`;
  }

  function calibrationHtml(cat, lab, adm) {
    const records = cat && Array.isArray(cat.records) ? cat.records : [];
    const admitted = records.filter(x => x.admitted);
    const refused = records.filter(x => !x.admitted);
    const current = state.calibrationId
      || (adm && adm.admitted ? (r.calibration || {}).calibration_id : null);
    const opts = [
      `<option value=""${current ? "" : " selected"}>— no record (per-channel only) —</option>`,
      ...admitted.map(x => {
        const band = Array.isArray(x.validity_band_hz)
          ? ` · ${num(x.validity_band_hz[0], 1)}–${num(x.validity_band_hz[1], 1)} Hz` : "";
        return `<option value="${esc(x.calibration_id)}"${String(x.calibration_id) === String(current) ? " selected" : ""}>`
          + `${esc(x.calibration_id)} · ${esc(x.quality || "?")} · ${esc(x.kind || "?")}${esc(band)}</option>`;
      }),
    ].join("");
    const chosen = admitted.find(x => String(x.calibration_id) === String(current)) || null;
    const nextAction = (!admitted.length && cat && !cat.error)
      ? `<div class="alert warn" role="status"><b>No stored record applies to this case.</b>
          ${cat.refused_count
            ? `${esc(cat.refused_count)} record(s) in the store were refused by the calibration contract — open the list below for the exact reason.`
            : "The store holds no calibration record at all."}
          <br>Build one for this case (CPU only, no solve):
          <pre class="hw-verbatim mono" style="margin:6px 0 0">.venv\\Scripts\\python.exe tools\\system\\build_calibration_records.py --case ${esc(cat.case)}</pre>
          The per-channel curves below stay available while the sum is locked.</div>`
      : "";
    const channelTable = chosen && chosen.channels
      ? `<div class="tbl-wrap"><table class="hwd-table">
          <thead><tr><th>channel</th><th>stored basis</th><th>converted to</th><th>|T| range</th><th>samples</th></tr></thead>
          <tbody>${Object.entries(chosen.channels).map(([name, c]) => `<tr>
            <td><code>${esc(name)}</code></td>
            <td>${esc(c.input_unit)}</td>
            <td>${esc(c.target_per_input)} (${esc(c.output_unit)})</td>
            <td>${isFiniteNum(c.abs_min) ? `${num(c.abs_min, 4)} … ${num(c.abs_max, 4)}` : "—"}</td>
            <td>${esc(c.samples)}</td></tr>`).join("")}</tbody></table></div>`
      : "";
    const assumptionRows = chosen
      ? Object.entries(chosen.assumptions || {}).map(([k, v]) =>
        `<tr><td>${esc(k)}</td><td>${esc(typeof v === "string" ? v : JSON.stringify(v))}</td></tr>`).join("")
      : "";
    return `<section class="card stack" style="gap:10px" id="hwd-calibration">
      <div class="fig-head"><h3 style="margin:0;font-size:1rem">Channel calibration</h3>
        ${adm && adm.admitted
          ? `<span class="pill good">admitted · ${esc((lab || {}).calibration_quality || "?")}</span>`
          : `<span class="pill warn">sum locked</span>`}
        <span class="pill">${esc(admitted.length)} of ${esc(records.length)} record(s) apply</span></div>
      <p class="hint" role="status">The woofer is stored as Pa per 2.83 V and the horn as Pa per
        1 m/s. A calibration record converts both to one declared per-input basis; only then can a
        coherent sum exist. The server re-validates whatever is selected, and the record's own
        validity band limits the plotted samples.</p>
      ${cat && cat.error ? errBanner("Calibration catalogue: " + cat.error) : ""}
      <div class="form-grid">
        <label for="hwd-cal">Record</label>
        <div>
          <select id="hwd-cal"${records.length ? "" : " disabled"}>${opts}</select>
          <span class="hint">${cat && cat.domain
            ? `Scoped to domain <code>${esc(cat.domain)}</code>${cat.probe_id && cat.probe_id !== cat.domain ? ` (probe ${esc(cat.probe_id)})` : ""}${cat.distance_m != null ? ` at ${num(cat.distance_m, 2)} m` : ""}.`
            : "The catalogue could not be read."}
            ${admitted.length ? "Changing the selection re-validates on the server." : ""}</span>
        </div>
      </div>
      ${nextAction}
      ${chosen ? `<div class="stack" style="gap:8px">
        ${channelTable}
        ${assumptionRows ? `<details class="hw-refusal"><summary>Declared assumptions</summary>
          <div class="tbl-wrap"><table class="hwd-table"><tbody>${assumptionRows}</tbody></table></div>
        </details>` : ""}
        <p class="hint">Identities: ${Object.entries(chosen.identities || {}).map(([k, v]) =>
          `${esc(k)} <code>${esc(String(v).slice(0, 16))}</code>`).join(" · ") || "—"}.</p>
      </div>` : ""}
      ${lab && lab.band_restriction ? `<div class="alert info" role="status">Plotted band
        ${num((lab.band_restriction.band_hz || [])[0], 1)}–${num((lab.band_restriction.band_hz || [])[1], 1)} Hz
        (the record's declared validity band). Dropped stored samples:
        ${(lab.band_restriction.dropped_frequencies_hz || []).map(f => num(f, 1)).join(", ") || "none"}.
        Nothing is interpolated to widen it.</div>` : ""}
      ${refused.length ? `<details class="hw-refusal"><summary>${esc(refused.length)} stored record(s)
        refused for this case</summary>
        <div class="tbl-wrap"><table class="hwd-table">
          <thead><tr><th>record</th><th>quality</th><th>domain</th><th>reason</th></tr></thead>
          <tbody>${refused.slice(0, 40).map(x => `<tr>
            <td><code>${esc(x.calibration_id)}</code><br><span class="muted">${esc(x.file)}</span></td>
            <td>${esc(x.quality)}</td><td>${esc(x.domain_id)}</td>
            <td class="hw-wrap">${esc((x.refusal || {}).reason || "")}</td></tr>`).join("")}</tbody>
        </table></div>
        <p class="hint">A record applies only to the case/solve/source geometry/domain/grid it was
          built from; these are listed so the refusal is visible, never silently dropped.</p>
      </details>` : ""}
    </section>`;
  }

  function presetsHtml(dsp) {
    if (!dsp || !editable) return "";
    const presets = readPresets(state.key);
    return `<section class="card stack" style="gap:8px" id="hwd-presets">
      <div class="fig-head"><h3 style="margin:0;font-size:1rem">Saved DSP points</h3>
        <span class="pill">${esc(presets.length)} stored</span></div>
      <p class="hint">A preset is a named DSP point kept in this browser for this case. It is a UI
        convenience, not a server artifact: applying one re-validates it against the committed
        ranges, exactly like typing it.</p>
      <div class="btn-row" style="flex-wrap:wrap">
        <select id="hwd-preset-pick"${presets.length ? "" : " disabled"} aria-label="Saved DSP points">
          ${presets.length ? presets.map(p => `<option value="${esc(p.name)}">${esc(p.name)}</option>`).join("")
            : `<option value="">(none saved)</option>`}
        </select>
        <button type="button" class="btn btn-sm" id="hwd-preset-apply"${presets.length ? "" : " disabled"}>Apply</button>
        <button type="button" class="btn btn-sm" id="hwd-preset-save">Save current…</button>
        <button type="button" class="btn btn-sm" id="hwd-preset-delete"${presets.length ? "" : " disabled"}>Delete</button>
        <button type="button" class="btn btn-sm" id="hwd-reset">Reset to committed defaults</button>
      </div>
    </section>`;
  }

  root.innerHTML = `<div id="hw-dsp-view" class="stack" style="gap:18px">
    ${pageHead({
      eyebrow: "Horn + woofer · Case · crossover preview",
      title: admitted ? "Crossover preview (calibration admitted)" : "Crossover preview (sum locked)",
      id: key,
      pills,
    })}
    ${scenarioBarHtml(state.catalogue, labels, admission)}
    <p class="hint" role="status" style="margin:0"><b>Mode: ${admitted
      ? esc((labels || {}).calibration_quality ? `calibrated scenario (${(labels || {}).calibration_quality})` : "calibrated scenario")
      : "RAW — mixed per-input basis"}</b>. ${
      admitted
        ? "One declared basis; the sum is a model, not a measurement."
        : "Woofer Pa/2.83 V and horn Pa/(1 m/s) keep separate axes; never summed without a validated record."}</p>
    ${notice ? `<div class="alert info" role="status">${esc(notice)}</div>` : ""}
    ${r && r.probe_id ? `<p class="hint" role="status">Probe <code>${esc(r.probe_id)}</code>${
      r.distance_m != null ? ` · ${num(r.distance_m, 2)} m` : ""}${
      r.point_index != null ? ` · point ${esc(Number(r.point_index) + 1)}` : ""}.</p>` : ""}
    ${channels.length === 1
      ? `<div class="alert info" role="status">This run records only the
         ${esc(channelLabel(channels[0]))} excitation; no other channel is present, so none is drawn.</div>`
      : ""}
    ${r && r.ok === false && !channels.length
      ? errBanner("The preview is not ok; the per-channel curves are omitted. See the verdicts below.")
      : ""}
    ${channels.length ? phaseToggleHtml() + channelsHtml(channels, freqs)
      : `<section class="card"><h3>Per-channel filtered curves</h3>
         <div class="alert warn" role="status">No per-channel curves were returned for this case. The
           verdicts below are the server's.</div></section>`}
    ${channels.length ? dataQualityHtml(channels, freqs, labels) : ""}
    ${totalHtml(total, labels)}
    <section class="stack" id="hwd-cuts" hidden></section>
    ${calibrationHtml(state.catalogue, labels, admission)}
    ${dsp ? controlsHtml(dsp)
      : `<div class="alert warn" role="status">The payload carries no DSP point/ranges, so the controls
         cannot be shown. See the verdicts below.</div>`}
    ${presetsHtml(dsp)}
    ${admissionHtml(admission, labels)}
    ${verdictsHtml(verdicts)}
    ${lockedHtml(locked, dec, risk)}
    ${captionsHtml(captions)}
  </div>`;

  function drawCharts() {
    for (const s of chartSpecs) {
      const host = root.querySelector(`[data-dsp-chart="${s.id}"]`);
      if (!host) continue;
      if (!Array.isArray(s.freqs) || s.freqs.length < 2) {
        host.innerHTML = `<p class="hint" role="status">The payload carries no usable frequency array.</p>`;
        continue;
      }
      let opts;
      if (s.kind === "spl") opts = splChartOpts(s.channel, s.freqs);
      else if (s.kind === "phase") opts = phaseChartOpts(s.channel, s.freqs, state.phase);
      else if (s.kind === "total-level") opts = totalLevelChartOpts(s.total, s.freqs);
      else opts = totalChartOpts(s.total, s.freqs, state.phase);
      drawChart(host, opts);
    }
  }

  root.querySelectorAll("[data-phase]").forEach(btn => btn.addEventListener("click", () => {
    const mode = btn.dataset.phase === "unwrapped" ? "unwrapped" : "wrapped";
    if (mode === state.phase) return;
    state.phase = mode;
    root.querySelectorAll("[data-phase]").forEach(b =>
      b.setAttribute("aria-pressed", String(b.dataset.phase === mode)));
    root.querySelectorAll("[data-phase-title]").forEach(el => { el.textContent = mode; });
    setCalParam(state, state.calibrationId);
    drawCharts();
  }));

  // One selection path for both the compact scenario bar and the full record card.
  const selectRecord = async (id, sel) => {
    state.calibrationId = id || null;
    state.record = null;
    setCalParam(state, id);
    if (sel) sel.disabled = true;
    try {
      const out = await loadPreview(state, editable ? currentPoint(root) : null, id
        ? `Scenario ${id} selected: the server re-validated it for this case and domain.`
        : "Scenario cleared: only the RAW per-channel curves; nothing is summed.");
      if (!out || !root.isConnected) return;
      renderView(root, state, out.next, out.notice);
    } catch (e) {
      if (!root.isConnected) return;
      if (sel) sel.disabled = false;
      const card = root.querySelector("#hwd-calibration");
      if (card) card.insertAdjacentHTML("beforeend", errBanner(e.message));
    }
  };

  const calSel = root.querySelector("#hwd-cal");
  if (calSel) {
    calSel.addEventListener("change", () => selectRecord(calSel.value || null, calSel));
  }
  const scenarioSel = root.querySelector("#hwd-scenario");
  if (scenarioSel) {
    scenarioSel.addEventListener("change", () => selectRecord(scenarioSel.value || null, scenarioSel));
  }

  const presetPick = root.querySelector("#hwd-preset-pick");
  const presetApply = root.querySelector("#hwd-preset-apply");
  const presetSave = root.querySelector("#hwd-preset-save");
  const presetDelete = root.querySelector("#hwd-preset-delete");
  const resetBtn = root.querySelector("#hwd-reset");
  if (presetSave) {
    presetSave.addEventListener("click", () => {
      const point = currentPoint(root);
      if (!point) return;
      const name = (window.prompt("Name this DSP point", `xo${Math.round(Number(point.xo_hz))}`
        + `-${point.polarity_woofer === -1 ? "neg" : "pos"}`) || "").trim();
      if (!name) return;
      savePreset(state.key, name, point);
      renderView(root, state, r, `Saved the DSP point as “${name}”.`);
    });
  }
  if (presetApply) {
    presetApply.addEventListener("click", async () => {
      const point = readPresets(state.key).find(p => p.name === presetPick.value);
      if (!point) return;
      await applyPoint(root, state, point.point, `Applied the saved point “${point.name}”.`);
    });
  }
  if (presetDelete) {
    presetDelete.addEventListener("click", () => {
      deletePreset(state.key, presetPick.value);
      renderView(root, state, r, `Deleted the saved point “${presetPick.value}”.`);
    });
  }
  if (resetBtn) {
    resetBtn.addEventListener("click", async () => {
      if (!state.defaults) return;
      await applyPoint(root, state, state.defaults,
        "Restored the committed spec's default DSP point.");
    });
  }

  const form = root.querySelector("#hwd-form");
  if (form && editable) {
    form.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      await applyPoint(root, state, currentPoint(root), "Recomputed on the CPU from the same stored fields.");
    });
    // `change` (not `input`): a number field commits on blur/Enter, so a re-render never steals
    // focus mid-typing.  The sequence guard in loadPreview drops any out-of-order answer.
    form.addEventListener("change", async () => {
      const point = currentPoint(root);
      if (!point) return;
      await applyPoint(root, state, point, null);
    });
  }

  // ── H/V cuts from real polar domains (read-only; no angle is invented) ──
  function cutPlane(d) {
    const s = String((d && d.plane) || "").trim().toLowerCase();
    if (s === "h" || s.startsWith("hor")) return "H";
    if (s === "v" || s.startsWith("ver")) return "V";
    return null;
  }

  const cutFreqIndex = (freqs, want) => {
    let idx = Math.max(0, freqs.length >> 1);
    for (let i = 0; i < freqs.length; i += 1) {
      if (Math.abs(freqs[i] - want) < 1e-6) return i;
    }
    return idx;
  };

  function drawCuts() {
    const host = root.querySelector("#hwd-cuts");
    if (!host) return;
    const cuts = state.cuts || [];
    if (!cuts.length) { host.hidden = true; return; }
    const freqs = cuts[0].freqs;
    const xo = dsp && dsp.point ? Number(dsp.point.xo_hz) : NaN;
    if (state.cutFreq == null || !freqs.some(f => Math.abs(f - state.cutFreq) < 1e-6)) {
      let idx = freqs.length >> 1;
      if (isFiniteNum(xo)) {
        let best = Infinity;
        freqs.forEach((f, i) => { const gap = Math.abs(f - xo); if (gap < best) { best = gap; idx = i; } });
      }
      state.cutFreq = freqs[idx];
    }
    host.hidden = false;
    host.innerHTML = `<section class="card stack" style="gap:10px">
      <div class="fig-head"><h3 style="margin:0;font-size:1rem">H / V cuts</h3>
        <span class="pill">${esc(cuts.length)} polar domain${cuts.length === 1 ? "" : "s"}</span>
        <label class="form-label" for="hwd-cut-freq">at</label>
        <select id="hwd-cut-freq" aria-label="Cut frequency">${freqs.map(f =>
          `<option value="${f}"${Math.abs(f - state.cutFreq) < 1e-6 ? " selected" : ""}>${num(f, 1)} Hz</option>`).join("")}</select></div>
      <p class="hint" role="status">Level relative to each channel's own 0° sample at this frequency.
        Signed angles are the stored observation angles; the markers are the stored samples and the
        line only connects them. No angle is invented, nothing is mirrored and no full-sphere map is
        drawn.</p>
      <div class="grid2" id="hwd-cut-grid"></div>
    </section>`;
    const grid = host.querySelector("#hwd-cut-grid");
    for (const c of cuts) {
      const idx = cutFreqIndex(c.freqs, state.cutFreq);
      const row = Array.isArray(c.rows[idx]) ? c.rows[idx] : [];
      const vals = c.angles.map((a, i) => isFiniteNum(row[i]) ? Math.max(-40, Number(row[i])) : null);
      const finite = vals.filter(v => v != null);
      if (finite.length < 2) continue;
      const cell = document.createElement("div");
      cell.className = "hwd-chart";
      cell.innerHTML = `<div class="fig-head"><h3>${esc(c.plane || "cut")} · ${esc(c.domain)}</h3>
        <span class="muted">${esc(c.perInput || "—")}${c.distance != null ? ` · ${num(c.distance, 2)} m` : ""}</span></div>`;
      const svg = document.createElementNS(NS, "svg");
      svg.style.width = "100%";
      cell.appendChild(svg);
      grid.appendChild(cell);
      const lo = Math.floor(Math.min(-6, ...finite) / 6) * 6;
      chart(svg, {
        H: 200, xlog: false,
        xlim: [c.angles[0], c.angles[c.angles.length - 1]],
        ylim: [lo, 0], yticks: niceTicks(lo, 0, 4),
        xlabel: "signed angle (deg)", ylabel: "dB re own 0°",
        series: [{ pts: c.angles.map((a, i) => [a, vals[i]]), color: css("--best"), w: 1.8 }],
        hlines: [{ y: -6, color: css("--rule"), dash: true }],
        markers: true,
        ariaLabel: `${c.plane || c.domain} level relative to on-axis at ${num(state.cutFreq, 1)} Hz; stored sample angles only.`,
      });
    }
    const sel = host.querySelector("#hwd-cut-freq");
    if (sel) sel.addEventListener("change", () => {
      const v = Number(sel.value);
      if (!isFiniteNum(v)) return;
      state.cutFreq = v;
      drawCuts();
    });
  }

  async function ensureCuts() {
    if (state.cutsBusy) return;
    const host = root.querySelector("#hwd-cuts");
    if (!host) return;
    state.cutsBusy = true;
    try {
      if (!state.polarDomains) {
        let cd = null;
        try { cd = await apiGet(`/api/hw/case/${encKey(state.key)}`); } catch { cd = null; }
        if (!root.isConnected) return;
        const domains = cd && cd.run && Array.isArray(cd.run.domains) ? cd.run.domains : [];
        state.polarDomains = domains.filter(d => d && d.kind === "polar_observation" && d.id);
      }
      if (!state.polarDomains.length) { host.hidden = true; return; }
      if (!state.cuts) {
        const chosen = [], seen = new Set();
        for (const want of ["H", "V"]) {
          const d = state.polarDomains.find(x => cutPlane(x) === want);
          if (d && !seen.has(d.id)) { seen.add(d.id); chosen.push(d); }
        }
        for (const d of state.polarDomains) {
          if (chosen.length >= 2) break;
          if (!seen.has(d.id)) { seen.add(d.id); chosen.push(d); }
        }
        const cuts = [];
        for (const d of chosen) {
          let b = null;
          try { b = await apiGet(`/api/hw/basis/${encKey(state.key)}?domain=${encodeURIComponent(d.id)}`); }
          catch { continue; }
          if (!root.isConnected) return;
          const angles = Array.isArray(b && b.angles_deg) ? b.angles_deg : null;
          const freqsB = Array.isArray(b && b.frequencies_hz) ? b.frequencies_hz : null;
          if (!angles || angles.length < 2 || angles.some(a => !isFiniteNum(a))) continue;
          if (!freqsB || !freqsB.length) continue;
          if (Math.max(...angles) <= Math.min(...angles)) continue;
          const ex = (Array.isArray(b.excitations) ? b.excitations : []).find(e =>
            e && Array.isArray(e.rel_db) && e.rel_db.length === freqsB.length &&
            e.rel_db.every(r2 => Array.isArray(r2) && r2.length === angles.length));
          if (!ex) continue;
          cuts.push({ domain: d.id, plane: cutPlane(d), angles, freqs: freqsB, rows: ex.rel_db,
                      perInput: ex.per_input || null, distance: b.distance_m });
        }
        state.cuts = cuts;
      }
      drawCuts();
    } finally {
      state.cutsBusy = false;
    }
  }

  drawCharts();
  ensureCuts().catch(() => { /* no polar domain / no angles is a normal state */ });
}

// ── verdicts / locked sum / captions (payload text, verbatim) ───────────────

function verdictsHtml(verdicts) {
  const rows = Array.isArray(verdicts) ? verdicts : [];
  if (!rows.length) {
    return `<section class="card"><h3>DSP validation</h3>
      <p class="hint" role="status">No verdicts were returned.</p></section>`;
  }
  return `<section class="card">
    <div class="fig-head"><h3>DSP validation</h3>
      <span class="muted">validate_dsp_point + payload checks</span></div>
    <div class="tbl-wrap" style="margin-top:8px"><table class="hwd-table">
      <thead><tr><th>Check</th><th>Verdict</th><th>Detail</th></tr></thead>
      <tbody>${rows.map(v => `<tr>
        <td><code>${esc(v.check)}</code></td>
        <td><span class="pill ${v.ok ? "good" : "bad"}">${v.ok ? "ok" : "refused"}</span></td>
        <td>${esc(v.detail)}</td>
      </tr>`).join("")}</tbody></table></div>
  </section>`;
}

function lockedHtml(locked, dec, risk) {
  if (locked && locked.locked === false) {
    return `<section class="card stack" style="gap:8px" aria-labelledby="hwd-locked-sum">
      <div class="fig-head"><h3 id="hwd-locked-sum">System sum
        <span class="pill good">admitted</span></h3>
        <span class="muted">decision ${esc(dec)} · risk ${esc(risk)}</span></div>
      <div class="alert info" role="status">${esc(locked.reason || "")}</div>
      <p class="hint">The combined curve above is a CPU model result under the calibration
        record's declared assumptions; it is not a measurement, a sensitivity or a dB/W figure.</p>
    </section>`;
  }
  const reason = locked && locked.reason
    ? locked.reason : "The server did not return a locked-panel reason.";
  return `<section class="card stack" style="gap:8px" aria-labelledby="hwd-locked-sum">
    <div class="fig-head"><h3 id="hwd-locked-sum">System sum
      <span class="pill warn">locked</span></h3>
      <span class="muted">${esc(locked && locked.panel ? locked.panel : "system sum")} ·
        decision ${esc(dec)} · risk ${esc(risk)}</span></div>
    <div class="alert warn" role="status">${esc(reason)}</div>
    <p class="hint">No summed or combined field is computed or plotted on this page. The panel unlocks
      only for a case admitted by a validated CalibrationRecord, and never by a nominal per-input sum.
      ${locked && locked.reason_code ? `Reason code: <code>${esc(locked.reason_code)}</code>.` : ""}</p>
  </section>`;
}

function captionsHtml(captions) {
  const rows = Array.isArray(captions) ? captions : [];
  if (!rows.length) return "";
  return `<section class="card"><h3>Permanent captions</h3>
    ${rows.map(c => `<p class="cap">${esc(c)}</p>`).join("")}</section>`;
}
