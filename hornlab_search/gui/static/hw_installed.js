// hw_installed.js — hornlab-search GUI   AGPL-3.0-or-later
//
// Horn + woofer · Installed (#/hw/installed).
//
// A read-only panel over the committed installed-session readers
// (hornlab_search/gui/data_installed.py). Three GETs, all of them reads:
//
//   GET /api/hw/installed-selection?case=<dir>
//        | run=<run>&design=<hash>&box=10in|12in&model=full|half&dz=<mm>&dy=<mm>&dx=<mm>
//        -> {ok, selection, claim, next}      or {ok:false, refusal:{code,message,remedy}}
//   GET /api/hw/installed-case?dir=<case dir>
//        -> {ok, case:{...}}                  or a typed refusal
//   GET /api/hw/installed-compare?a=<dir>&b=<dir>
//        -> {ok, ...compare_alignment}        or a typed refusal
//
// Nothing here builds, solves, dispatches, stages or writes; a refusal is a normal, visible
// answer and is rendered as one (code + message + remedy), never as a console error. No number
// on this page is computed here: every value is the API's own field, formatted only — not even a
// delta is subtracted locally. The panel therefore draws no curves (the committed API returns
// case/compare metadata only) and says so instead of inventing a plot.
//
// House style (hw_new.js / app.js): eyebrow + h2 + mono id, pill-row, form-grid, .hint and
// role=status, skeletons while a GET is in flight, state in the URL query, a visible reason for
// every disabled button, Esc closes the newest disclosure and returns focus. No <h1>.
// Every class introduced here is prefixed hwi- so nothing can collide with app.css.

import { tip } from "./glossary.js";

// ── Small local helpers (copied from hw_new.js, where they are not exported) ──

const MISSING = "—";

const esc = s => String(s == null ? "" : s)
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
  .replace(/"/g, "&quot;").replace(/'/g, "&#39;");

/** Break long ids and hash strings at _ - . / instead of widening the page. */
function brk(s) {
  return esc(s).replace(/([_\-./])/g, "$1<wbr>");
}

const num = (v, d = 0) => (v == null || !isFinite(Number(v))) ? MISSING : Number(v).toFixed(d);

const fmtHz = v => (v == null || !isFinite(Number(v))) ? MISSING
  : Number(v) >= 1000 ? (Number(v) / 1000).toFixed(1) + " kHz" : Math.round(Number(v)) + " Hz";

const fmtSec = v => (v == null || !isFinite(Number(v))) ? MISSING
  : Number(v) < 120 ? `${Number(v).toFixed(1)} s` : `${(Number(v) / 60).toFixed(1)} min`;

/** Last path segment of a case directory, for compact labels. */
function tailName(p) {
  const s = String(p == null ? "" : p).replace(/[\\/]+$/, "");
  const parts = s.split(/[\\/]/);
  return parts[parts.length - 1] || s;
}

/** A value typed into the URL is only kept when it really is a number. */
const numStr = v => (v != null && v !== "" && isFinite(Number(v))) ? String(Number(v)) : "";

/** The API's (dx, dy, dz) pose offset, in its own order. */
function offsetText(offset) {
  if (!Array.isArray(offset) || offset.length < 3) return MISSING;
  return `dx ${num(offset[0], 1)} · dy ${num(offset[1], 1)} · dz ${num(offset[2], 1)} mm`;
}

/** Skeleton while one GET is in flight; the rest of the view stays usable. */
function skelInto(host, msg) {
  host.setAttribute("aria-busy", "true");
  host.innerHTML = `<div class="hwi-skel" aria-hidden="true">
      <div class="skeleton-block" style="height:2rem;width:min(280px,70%)"></div>
      <div class="skeleton-block" style="height:0.9rem;width:min(430px,92%)"></div>
      <div class="skeleton-block" style="height:128px"></div>
    </div>
    <p class="sr-only" role="status">${esc(msg)}…</p>`;
}

const errBanner = msg => `<div class="alert error" role="alert"><b>Request failed:</b> ${esc(msg)}</div>`;

/** A typed refusal from the session, rendered as the answer it is (never console-red). */
function refusalHtml(ref, extraNote = "") {
  const code = String((ref && ref.code) || "REFUSED");
  const message = String((ref && ref.message) || "").trim();
  const remedy = String((ref && ref.remedy) || "").trim();
  return `<div class="hwi-refusal">
    <div class="hwi-refusal-head">
      <span class="hwi-code mono">${esc(code)}</span>
      <b>Refused by the session</b>
    </div>
    <p class="hwi-refusal-msg">${esc(message || "no message was returned")}</p>
    ${remedy ? `<p class="hwi-refusal-fix"><span>Remedy</span>${esc(remedy)}</p>` : ""}
    ${extraNote ? `<p class="hwi-note">${extraNote}</p>` : ""}
  </div>`;
}

const pill = (text, kind = "", title = "") =>
  `<span class="pill${kind ? " " + kind : ""}"${title ? ` title="${esc(title)}"` : ""}>${esc(text)}</span>`;

/** definition list; values are already-safe HTML. */
const kvHtml = rows => `<dl class="hwi-kv">${rows
  .filter(Boolean)
  .map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`)
  .join("")}</dl>`;

const CLEARANCE_TONE = { PASS: "good", VIOLATION: "bad", UNPROVEN: "warn" };
const GATE_TONE = { PASS: "good", FAIL: "bad", INSUFFICIENT_SUPPORT: "warn", NOT_APPLICABLE: "" };

// ── Scoped styles (this module only; app.css is untouched) ──────────────────

const STYLE_ID = "hwi-style";
const HWI_CSS = `
.hwi { display:block; min-width:0; }
.hwi [hidden] { display:none !important; }
.hwi .hwi-head { display:grid; gap:5px; min-width:0; }
.hwi .hwi-id { margin:0; font-size:0.76rem; overflow-wrap:anywhere; }

.hwi-shell { display:grid; gap:22px; margin-top:16px; min-width:0;
  grid-template-columns:minmax(0,1fr); align-items:start; }
@media (min-width:1100px) {
  .hwi-shell { grid-template-columns:minmax(0,1fr) minmax(248px,292px); gap:26px; }
}
.hwi-main { display:grid; gap:24px; min-width:0; }
.hwi-rail { display:grid; gap:12px; min-width:0; align-content:start; }

/* numbered sections: an editorial index and a hairline, not another bordered card */
.hwi-sec { display:grid; gap:11px; min-width:0; }
.hwi-sec-head { display:flex; align-items:baseline; gap:10px; min-width:0; }
.hwi-sec-head h3 { margin:0; font-family:var(--f-display); font-size:1.04rem; font-weight:600;
  letter-spacing:-0.01em; color:var(--ink); }
.hwi-sec-n { font-family:var(--f-mono); font-size:0.72rem; letter-spacing:0.16em;
  color:var(--accent); white-space:nowrap; }
.hwi-sec-head::after { content:""; flex:1 1 40px; height:1px; background:var(--rule);
  opacity:0.75; margin-left:2px; }
.hwi-sec-intro { margin:0; max-width:76ch; font-size:0.82rem; color:var(--muted);
  line-height:1.5; }

.hwi-card { background:var(--surface); border:1px solid var(--rule); border-radius:10px;
  padding:13px 16px 15px; display:grid; gap:12px; min-width:0; }
.hwi-card-head { display:flex; flex-wrap:wrap; gap:6px 16px; align-items:flex-start;
  justify-content:space-between; min-width:0; }
.hwi-kicker { display:block; font-family:var(--f-mono); font-size:0.66rem; letter-spacing:0.13em;
  text-transform:uppercase; color:var(--muted); margin-bottom:2px; }
.hwi-title { display:block; font-family:var(--f-mono); font-size:0.84rem; color:var(--ink);
  overflow-wrap:anywhere; line-height:1.35; }

.hwi-sheet { display:grid; gap:14px 26px; min-width:0;
  grid-template-columns:repeat(auto-fit,minmax(min(100%,248px),1fr)); }
.hwi-sheet > section { display:grid; gap:5px; min-width:0; align-content:start; }

.hwi-kv { display:grid; grid-template-columns:max-content minmax(0,1fr); gap:4px 12px;
  margin:0; font-size:0.83rem; line-height:1.4; }
.hwi-kv dt { color:var(--muted); font-family:var(--f-mono); font-size:0.67rem; padding-top:3px;
  letter-spacing:0.04em; text-transform:uppercase; white-space:nowrap; }
.hwi-kv dd { margin:0; min-width:0; overflow-wrap:anywhere; color:var(--ink); }
.hwi-kv dd .mono { font-family:var(--f-mono); font-size:0.76rem; }

.hwi-hashes { display:grid; gap:3px; margin:0; padding:7px 9px; background:var(--bg);
  border:1px solid var(--rule); border-radius:6px; min-width:0; }
.hwi-hashes > div { display:grid; grid-template-columns:max-content minmax(0,1fr); gap:8px;
  font-size:0.7rem; align-items:baseline; }
.hwi-hashes dt { font-family:var(--f-mono); color:var(--muted); white-space:nowrap; }
.hwi-hashes dd { margin:0; font-family:var(--f-mono); color:var(--label);
  overflow-wrap:anywhere; word-break:break-word; }

.hwi-form { gap:9px 16px; }
.hwi-form .hwi-field { display:grid; gap:3px; min-width:0; }
.hwi-form .hwi-field .hint { margin:0; font-size:0.75rem; line-height:1.4; }
/* paths, run ids and hashes read better in the mono face, and line up with the cards */
.hwi-form .hwi-field input[type="text"] { font-family:var(--f-mono); font-size:0.82rem; }
.hwi-form fieldset { grid-column:1 / -1; min-width:0; }
.hwi-form .hwi-trio { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:8px; }
.hwi-form .hwi-trio > label { display:grid; gap:2px; padding-top:0; white-space:normal;
  font-size:0.7rem; color:var(--muted); }
.hwi-form .hwi-trio input { width:100%; font-family:var(--f-mono); }
.hwi-form .hwi-actions { grid-column:1 / -1; }
.hwi-form .hwi-actions .hint { margin:0; }
@media (max-width:640px) {
  .hwi-form { grid-template-columns:minmax(0,1fr); }
  .hwi-form > label { padding-top:0; }
  .hwi-form .hwi-trio { grid-template-columns:minmax(0,1fr); }
}

.hwi-row { display:flex; flex-wrap:wrap; gap:8px; align-items:center; min-width:0;
  grid-column:1 / -1; }
.hwi-row > input[type="text"] { flex:1 1 260px; min-width:0; max-width:100%; font:inherit;
  font-size:0.86rem; font-family:var(--f-mono); background:var(--bg); color:var(--ink);
  border:1px solid var(--rule); border-radius:5px; padding:6px 10px; }
.hwi-row > input[type="text"]:focus { outline:2px solid var(--accent); border-color:var(--accent); }

.hwi-actions { display:flex; flex-wrap:wrap; gap:8px; align-items:center; min-width:0; }
.hwi-actions .hint { flex:1 1 220px; min-width:0; }

.hwi-out { display:grid; gap:10px; min-width:0; }
.hwi-out:empty { display:none; }
.hwi-skel { display:grid; gap:10px; opacity:0.6; }

.hwi-refusal { display:grid; gap:6px; border:1px solid var(--warn);
  border-left:4px solid var(--warn); background:var(--warn-soft); border-radius:8px;
  padding:11px 14px; min-width:0; }
.hwi-refusal-head { display:flex; flex-wrap:wrap; gap:8px; align-items:center;
  font-size:0.86rem; color:var(--ink); }
.hwi-code { font-size:0.7rem; letter-spacing:0.06em; padding:1px 7px; border-radius:4px;
  border:1px solid var(--warn); background:var(--surface); color:var(--warn); white-space:nowrap; }
.hwi-refusal-msg { margin:0; font-size:0.88rem; line-height:1.45; color:var(--ink); }
.hwi-refusal-fix { margin:0; font-size:0.8rem; line-height:1.45; color:var(--label); }
.hwi-refusal-fix span { font-family:var(--f-mono); font-size:0.66rem; letter-spacing:0.11em;
  text-transform:uppercase; color:var(--warn); margin-right:8px; }

.hwi-note { margin:0; font-size:0.77rem; line-height:1.5; color:var(--muted); }
.hwi-note b { color:var(--ink); font-weight:600; }
.hwi-note code { font-family:var(--f-mono); font-size:0.74rem; overflow-wrap:anywhere; }
.hwi-ro { border-top:1px dashed var(--rule); padding-top:7px; }
.hwi-warnline { margin:0; font-size:0.79rem; color:var(--warn); }
.hwi-inline-pills { display:inline-flex; flex-wrap:wrap; gap:4px; }

.hwi-modes { display:flex; flex-wrap:wrap; gap:6px; min-width:0; }
.hwi-modes button { font-size:0.79rem; padding:3px 11px; border-radius:999px; }
.hwi-modes button[aria-pressed="true"] { border-color:var(--accent); color:var(--ink);
  font-weight:600; background:color-mix(in srgb, var(--accent) 10%, var(--surface)); }
.hwi-modes button:focus-visible { outline:2px solid var(--accent); outline-offset:2px; }

.hwi-tbl-wrap { overflow-x:auto; max-width:100%; }
.hwi-table { width:100%; border-collapse:collapse; font-size:0.83rem; }
.hwi-table th, .hwi-table td { text-align:left; padding:5px 10px; vertical-align:top;
  border-bottom:1px solid var(--rule); }
.hwi-table thead th { font-family:var(--f-mono); font-size:0.66rem; letter-spacing:0.07em;
  text-transform:uppercase; color:var(--muted); font-weight:600; white-space:nowrap; }
.hwi-table tbody th { font-weight:500; color:var(--label); font-size:0.8rem; }
.hwi-table td { font-variant-numeric:tabular-nums; }
.hwi-table tr:last-child > * { border-bottom:0; }
.hwi-table .hwi-miss { color:var(--muted); }
.hwi-table .hwi-delta { font-family:var(--f-mono); font-size:0.78rem; }

.hwi-notes { margin:0; padding-left:18px; display:grid; gap:5px; font-size:0.8rem;
  color:var(--label); line-height:1.45; }
.hwi-sub { display:grid; gap:6px; min-width:0; }
.hwi-sub > .hwi-kicker { margin:0; }

.hwi-disc { border:1px solid var(--rule); border-radius:10px; padding:9px 13px;
  background:var(--surface); min-width:0; }
.hwi-disc > summary { cursor:pointer; font-family:var(--f-mono); font-size:0.75rem;
  color:var(--label); letter-spacing:0.04em; }
.hwi-disc > summary:focus-visible { outline:2px solid var(--accent); outline-offset:3px;
  border-radius:4px; }
.hwi-disc ul { margin:8px 0 0; padding-left:18px; display:grid; gap:5px; font-size:0.79rem;
  color:var(--label); line-height:1.45; }
.hwi-disc .hwi-note { margin-top:8px; }

.hwi-pre { margin:0; max-height:15rem; overflow:auto; font-family:var(--f-mono);
  font-size:0.71rem; line-height:1.45; background:var(--bg); border:1px solid var(--rule);
  border-radius:6px; padding:8px 10px; color:var(--label); white-space:pre-wrap;
  word-break:break-word; }

.hwi-rail-card { background:color-mix(in srgb, var(--accent) 5%, var(--surface));
  border:1px solid var(--rule); border-radius:10px; padding:11px 13px; display:grid; gap:7px;
  min-width:0; }
.hwi-rail-card p { margin:0; font-size:0.79rem; line-height:1.5; color:var(--label); }

.hwi-log { list-style:none; margin:0; padding:0; display:grid; gap:3px; min-width:0;
  font-family:var(--f-mono); font-size:0.68rem; line-height:1.4; }
.hwi-log li { display:grid; grid-template-columns:3.7em minmax(0,1fr) auto; gap:6px;
  align-items:baseline; }
.hwi-log .hwi-log-t { color:var(--muted); font-variant-numeric:tabular-nums;
  white-space:nowrap; }
.hwi-log .hwi-log-p { color:var(--label); overflow-wrap:anywhere; }
.hwi-log .hwi-log-s { white-space:nowrap; }
.hwi-log .hwi-ok { color:var(--good); }
.hwi-log .hwi-bad { color:var(--warn); }

.hwi-claim { margin:0; font-family:var(--f-mono); font-size:0.78rem; line-height:1.55;
  color:var(--ink); padding:9px 11px; border-left:3px solid var(--accent);
  background:color-mix(in srgb, var(--accent) 6%, var(--surface)); border-radius:0 6px 6px 0;
  overflow-wrap:anywhere; }

.hwi-plot { position:relative; border:1px solid var(--rule); border-radius:8px;
  overflow:hidden; background:var(--surface); }
.hwi-plot-hatch { position:absolute; inset:0; opacity:0.5;
  background-image:repeating-linear-gradient(45deg, var(--rule) 0 1px, transparent 1px 10px); }
.hwi-plot-body { position:relative; padding:14px 16px; display:grid; gap:6px;
  background:var(--surface); max-width:min(100%,64ch); border-right:1px solid var(--rule); }
.hwi-plot-body p { margin:0; font-size:0.81rem; line-height:1.5; color:var(--label); }
.hwi-plot-body p b { color:var(--ink); }

@media (max-width:700px) {
  .hwi-kv { grid-template-columns:minmax(0,1fr); }
  .hwi-kv dt { padding-top:5px; }
  .hwi-hashes > div { grid-template-columns:minmax(0,1fr); gap:1px; }
  .hwi-plot-body { max-width:100%; border-right:0; }
}
`;

function ensureStyles() {
  if (typeof document === "undefined" || document.getElementById(STYLE_ID)) return;
  const s = document.createElement("style");
  s.id = STYLE_ID;
  s.textContent = HWI_CSS;
  document.head.appendChild(s);
}

// ── Constants ───────────────────────────────────────────────────────────────

const ROUTE = "#/hw/installed";

/** The stored case the brief names as the refusal-on-a-miss demonstration. */
const PRE_MANIFEST_CASE = "system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in";

const BOXES = [["12in", "12in cabinet"], ["10in", "10in cabinet"]];
const MODELS = [
  ["full", "full — mirrored, allows a lateral offset"],
  ["half", "half — x = 0 mirror only"],
];

const COMPARE_MODES = [
  ["fixed", "Fixed crossover"],
  ["fixed_at_900", "Fixed @ 900 Hz"],
  ["constrained", "Constrained search"],
  ["free", "Free bound"],
];

/**
 * Rows for the compare table. `delta` names only the fields the API reports a real difference
 * for (l_spk, on-axis ripple, seated cancellation floor); the other Δ cells stay blank on
 * purpose, because the payload's fc/slope/delay entries repeat the variant's setting rather than
 * a difference. Nothing is subtracted in the browser.
 */
const COMPARE_ROWS = [
  { key: "fc_hz", label: "Crossover", fmt: v => fmtHz(v) },
  { key: "slope", label: "Slope", fmt: v => esc(v) },
  { key: "woofer_delay_ms", label: "Woofer delay", fmt: v => `${num(v, 2)} ms` },
  { key: "horn_gain_db", label: "Horn gain", fmt: v => `${num(v, 1)} dB` },
  { key: "l_spk", label: "L_spk (research)", fmt: v => num(v, 3), delta: "l_spk" },
  {
    key: "cancellation_floor_db", label: "Cancellation floor (seated)",
    fmt: v => (v && v.seated != null) ? `${num(v.seated, 1)} dB` : null,
    delta: "seated_cancellation_db",
  },
  {
    key: "on_axis_ripple_db", label: "On-axis ripple",
    fmt: v => `${num(v, 2)} dB`, delta: "on_axis_ripple_db",
  },
  { key: "support_gate", label: "Support gate", fmt: v => gateChips(v) },
];

// ── Field renderers ─────────────────────────────────────────────────────────

/** Clearance reading: a bounded search that saturated at its cutoff is never printed as exact. */
function clearanceCell(sel) {
  const c = sel && sel.clearance;
  if (!c) return `<span class="muted">not read — no pose was requested</span>`;
  if (c.status === "unmeasured") return `<span class="muted">unmeasured</span>`;
  const value = `${num(c.at_least_mm, 1)} mm`;
  if (c.status === "at_least") {
    return `<b>at least ${value}</b> <span class="muted">— the search saturated at its `
      + `${num(c.cutoff_mm, 0)} mm cutoff, so the true gap is larger</span>`;
  }
  return `<b>${value}</b> <span class="muted">measured</span>`;
}

function supportCell(sel) {
  const s = sel && sel.support;
  if (!s) return `<span class="muted">not recorded for this pose</span>`;
  if (s === "seated_on_cabinet_top") return `seated on the cabinet top`;
  if (s === "unmodeled_cantilever") {
    return `<span class="warn-text">unmodeled cantilever</span>
      <span class="muted">— a bracket carries this pose; it is never assumed free</span>`;
  }
  return `<span class="mono">${esc(s)}</span>`;
}

function poseSourceText(sel) {
  const s = String((sel && sel.pose_source) || "");
  if (s === "verified_pose") return "verified pose (resolved here, with policy)";
  if (s === "manual_offset") return "manual offset stored with the design";
  if (s === "nominal") return "nominal placement (no offset requested)";
  return s ? esc(s) : MISSING;
}

/** One support-gate entry as a chip; verdicts are the API's own tokens. */
function gateChips(g) {
  if (!g || typeof g !== "object") return null;
  const one = key => {
    const e = g[key];
    if (!e || typeof e !== "object") return "";
    const verdict = String(e.verdict || "");
    const support = String(e.support || "");
    const dirs = e.direction_map && typeof e.direction_map === "object"
      ? Object.keys(e.direction_map).length : 0;
    const title = [
      Array.isArray(e.band_hz) && e.band_hz.length
        ? `band ${e.band_hz.map(v => num(v, 0)).join("–")} Hz` : "",
      support ? `angular support ${support}` : "",
      dirs ? `${dirs} direction${dirs === 1 ? "" : "s"} checked` : "",
    ].filter(Boolean).join(" · ");
    const name = key === "sys18_20" ? "20°" : key === "sys18_40" ? "40°" : key;
    return `<span class="pill ${GATE_TONE[verdict] || ""}"${title ? ` title="${esc(title)}"` : ""}>`
      + `${esc(name)}: ${esc(verdict || MISSING)}</span>`;
  };
  const chips = [one("sys18_20"), one("sys18_40")].filter(Boolean).join(" ");
  if (!chips) return null;
  return `<span class="hwi-inline-pills">${chips}</span>`;
}

// ── The view ────────────────────────────────────────────────────────────────

export async function viewInstalled(root, query = "") {
  ensureStyles();

  const q = new URLSearchParams(String(query || "").replace(/^[#/]+/, "").replace(/^\?/, ""));

  const state = {
    sel: {
      case: String(q.get("case") || ""),
      run: String(q.get("run") || ""),
      design: String(q.get("design") || ""),
      box: BOXES.some(([b]) => b === q.get("box")) ? String(q.get("box")) : "12in",
      model: MODELS.some(([m]) => m === q.get("model")) ? String(q.get("model")) : "full",
      dz: numStr(q.get("dz")),
      dy: numStr(q.get("dy")),
      dx: numStr(q.get("dx")),
    },
    open: String(q.get("open") || ""),
    cmp: { a: String(q.get("a") || ""), b: String(q.get("b") || "") },
    cmpMode: String(q.get("mode") || ""),

    selPay: null, selErr: null, selBusy: false,
    casePay: null, caseErr: null, caseBusy: false,
    cmpPay: null, cmpErr: null, cmpBusy: false,

    lastOpen: null,          // { dir, path, attempt } of the last attempted open
    openCount: 0,
    claim: "",
    claimFrom: "",
    scorePresent: null,      // null until a case verifies; kept across a later refusal
    scoreFrom: "",
    log: [],
  };

  // ── request helper: every call is one read-only GET, and it is logged ─────
  const nowMs = () => (typeof performance !== "undefined" && performance.now
    ? performance.now() : Date.now());

  async function api(path) {
    const t0 = nowMs();
    let ok = false;
    try {
      const r = await fetch(path);
      ok = r.ok;
      if (!r.ok) {
        let msg = String(r.status);
        try {
          const body = await r.json();
          if (body && body.error) msg += " " + body.error;
        } catch { /* not JSON */ }
        throw new Error(msg);
      }
      return await r.json();
    } finally {
      state.log.unshift({
        at: new Date().toLocaleTimeString(),
        path,
        ok,
        ms: Math.max(0, Math.round(nowMs() - t0)),
      });
      state.log = state.log.slice(0, 8);
      renderLog();
    }
  }

  // ── shell ────────────────────────────────────────────────────────────────
  const headPills = [
    pill("read-only", "good", "Every card comes from one GET; nothing is built, solved or written."),
    pill("no solver called", "", "No BEM job, GPU lock, worker or build is touched by this panel."),
    pill("no writes", "", "No case, score, pose or session file is created or replaced."),
    pill("claim: conditional", "", "The API's own claim, quoted in full under Confidence."),
  ].join("");

  const secHead = (n, id, title) => `<div class="hwi-sec-head">
      <span class="hwi-sec-n" aria-hidden="true">${n}</span>
      <h3 id="${id}">${esc(title)}</h3>
    </div>`;

  root.innerHTML = `<div class="hwi" id="hwi-root">
    <header class="hwi-head">
      <div class="eyebrow">Horn + woofer · Installed</div>
      <h2 style="margin:0">Installed</h2>
      <p class="hwi-id mono muted" id="hwi-id">no case resolved yet</p>
      <div class="pill-row" style="margin-top:3px">${headPills}</div>
    </header>

    <div class="hwi-shell">
      <main class="hwi-main">

        <section class="hwi-sec" aria-labelledby="hwi-h-sel">
          ${secHead("01", "hwi-h-sel", "Resolve a selection")}
          <p class="hwi-sec-intro">One exact assembly at one pose. A saved design is resolved from
            its case path, or from a run id and a design hash; a pose offset is optional. This reads
            the design and its placement — it never meshes or solves.</p>

          <form class="hwi-form form-grid" id="hwi-sel-form" novalidate>
            <label for="hwi-case">Saved case path</label>
            <div class="hwi-field">
              <input id="hwi-case" name="case" type="text" spellcheck="false" autocomplete="off"
                placeholder="runs/&lt;run&gt;/designs/&lt;hash&gt; — or an absolute path"
                value="${esc(state.sel.case)}">
              <p class="hint">A resolved design directory. Leave blank to use run + design below.</p>
            </div>

            <label for="hwi-run">or run id</label>
            <div class="hwi-field">
              <input id="hwi-run" name="run" type="text" spellcheck="false" autocomplete="off"
                placeholder="2026-12-11_epw8_..." value="${esc(state.sel.run)}">
            </div>

            <label for="hwi-design">or design hash</label>
            <div class="hwi-field">
              <input id="hwi-design" name="design" type="text" spellcheck="false" autocomplete="off"
                placeholder="3c0e..." value="${esc(state.sel.design)}">
              <p class="hint">A hash alone must match exactly one saved run.</p>
            </div>

            <label for="hwi-box">Box</label>
            <div class="hwi-field">
              <select id="hwi-box" name="box">
                ${BOXES.map(([v, t]) => `<option value="${esc(v)}"${state.sel.box === v ? " selected" : ""}>${esc(t)}</option>`).join("")}
              </select>
            </div>

            <label for="hwi-model">Model</label>
            <div class="hwi-field">
              <select id="hwi-model" name="model">
                ${MODELS.map(([v, t]) => `<option value="${esc(v)}"${state.sel.model === v ? " selected" : ""}>${esc(t)}</option>`).join("")}
              </select>
            </div>

            <fieldset>
              <legend>Pose offset (optional)</legend>
              <div class="hwi-trio">
                <label for="hwi-dz">dz — vertical (mm)
                  <input id="hwi-dz" name="dz" type="number" step="any" inputmode="decimal"
                    placeholder="0" value="${esc(state.sel.dz)}"></label>
                <label for="hwi-dy">dy — forward (mm)
                  <input id="hwi-dy" name="dy" type="number" step="any" inputmode="decimal"
                    placeholder="derive" value="${esc(state.sel.dy)}"></label>
                <label for="hwi-dx">dx — lateral (mm)
                  <input id="hwi-dx" name="dx" type="number" step="any" inputmode="decimal"
                    placeholder="0" value="${esc(state.sel.dx)}"></label>
              </div>
              <p class="hint" style="margin:6px 0 0">Give dz or dy to resolve a real pose. A blank dy
                is derived as the closest legal height; dx stays 0 unless the full model is
                selected.</p>
            </fieldset>

            <div class="hwi-actions">
              <button class="primary" type="submit" id="hwi-sel-btn">Resolve selection</button>
              <button class="btn" type="button" id="hwi-sel-clear">Clear</button>
              <span class="hint" role="status" id="hwi-sel-why"></span>
            </div>
          </form>

          <div class="hwi-out" id="hwi-sel-out" role="region" aria-label="Resolved selection"></div>
        </section>

        <section class="hwi-sec" aria-labelledby="hwi-h-open">
          ${secHead("02", "hwi-h-open", "Open a verified case")}
          <p class="hwi-sec-intro">A stored installed case is read once and checked against its own
            recorded manifest. A case whose bytes no longer verify is refused, never shown as a
            result.</p>

          <form class="hwi-form form-grid" id="hwi-open-form" novalidate>
            <label for="hwi-open">Case directory</label>
            <div class="hwi-field">
              <input id="hwi-open" name="dir" type="text" spellcheck="false" autocomplete="off"
                placeholder="system_runs/.../cases/&lt;design&gt;__12in"
                value="${esc(state.open)}">
              <p class="hint">The directory that holds this case's <code>case.json</code>.</p>
            </div>
            <div class="hwi-row">
              <button class="primary" type="submit" id="hwi-open-btn">Open verified case</button>
              <button class="btn" type="button" id="hwi-control-btn"
                title="A stored case from before the physical-manifest era: the API refuses it as a historical import instead of serving it as a cache hit.">
                Try the pre-manifest control</button>
              <button class="btn" type="button" id="hwi-reopen-btn" disabled>Re-open same case</button>
              <span class="hint" role="status" id="hwi-open-why"></span>
            </div>
          </form>

          <div class="hwi-out" id="hwi-case-out" role="region" aria-label="Opened case"></div>
        </section>

        <section class="hwi-sec" aria-labelledby="hwi-h-cmp">
          ${secHead("03", "hwi-h-cmp", "Compare two stored cases")}
          <p class="hwi-sec-intro">Baseline against variant on two validated cases. The API checks
            the pair for a matched grid, frame, model and source basis before it reports any delta;
            an incompatible pair is a typed refusal.</p>

          <form class="hwi-form form-grid" id="hwi-cmp-form" novalidate>
            <label for="hwi-cmp-a">Baseline case</label>
            <div class="hwi-field">
              <input id="hwi-cmp-a" name="a" type="text" spellcheck="false" autocomplete="off"
                placeholder="a stored installed case directory" value="${esc(state.cmp.a)}">
            </div>
            <label for="hwi-cmp-b">Variant case</label>
            <div class="hwi-field">
              <input id="hwi-cmp-b" name="b" type="text" spellcheck="false" autocomplete="off"
                placeholder="a stored installed case directory" value="${esc(state.cmp.b)}">
            </div>
            <div class="hwi-actions">
              <button class="primary" type="submit" id="hwi-cmp-btn">Compare</button>
              <button class="btn" type="button" id="hwi-cmp-clear">Clear</button>
              <span class="hint" role="status" id="hwi-cmp-why"></span>
            </div>
          </form>

          <div class="hwi-out" id="hwi-cmp-out" role="region" aria-label="Case comparison"></div>
        </section>

        <section class="hwi-sec" aria-labelledby="hwi-h-conf">
          ${secHead("04", "hwi-h-conf", "Confidence and plots")}
          <div id="hwi-conf"></div>
        </section>

      </main>

      <aside class="hwi-rail" aria-label="About this panel">
        <section class="hwi-rail-card">
          <div class="eyebrow">This panel</div>
          <p><b style="color:var(--ink)">Read-only.</b> Each card is one GET. Nothing here builds a
            mesh, starts a solve, takes the GPU lock, stages a plan or writes a file.</p>
        </section>

        <details class="hwi-disc" id="hwi-notdo">
          <summary>What this does not do</summary>
          <ul>
            <li><b>No solve authorization.</b> Nothing here grants reuse, approves a build or
              queues a job; a stored case is evidence that already existed.</li>
            <li><b>No DSP replay.</b> Delays and gains are research values with the historical
              sign; none of them is a filter setting to load into hardware.</li>
            <li><b>No score promotion.</b> Case and compare metadata are not a product,
              hardware-delay or preference claim.</li>
            <li><b>No writes.</b> No case, pose, score or session file is created, rebuilt or
              replaced, and no directory is created.</li>
          </ul>
          <p class="hwi-note">A refusal here is the session's own answer carrying its own code; it
            is not a crash, and retrying it will not repair it.</p>
        </details>

        <section class="hwi-rail-card">
          <div class="eyebrow">Requests made</div>
          <ul class="hwi-log" id="hwi-log"></ul>
          <p class="hwi-note">Each row is one GET this panel issued. A repeat is a repeat: the same
            address, read again.</p>
        </section>

        <section class="hwi-rail-card">
          <div class="eyebrow">Other read-only views</div>
          <div class="btn-row">
            <a class="btn" href="#/hw/cases">Cases</a>
            <a class="btn" href="#/hw/compare">Compare</a>
          </div>
          <p class="hwi-note">Those views read the run store's own cases; this panel reads installed
            cases through the session reader.</p>
        </section>
      </aside>
    </div>
  </div>`;

  const el = {
    shell: root.querySelector("#hwi-root"),
    id: root.querySelector("#hwi-id"),
    selForm: root.querySelector("#hwi-sel-form"),
    selOut: root.querySelector("#hwi-sel-out"),
    selWhy: root.querySelector("#hwi-sel-why"),
    selBtn: root.querySelector("#hwi-sel-btn"),
    openForm: root.querySelector("#hwi-open-form"),
    openIn: root.querySelector("#hwi-open"),
    openOut: root.querySelector("#hwi-case-out"),
    openWhy: root.querySelector("#hwi-open-why"),
    openBtn: root.querySelector("#hwi-open-btn"),
    reopenBtn: root.querySelector("#hwi-reopen-btn"),
    cmpForm: root.querySelector("#hwi-cmp-form"),
    cmpA: root.querySelector("#hwi-cmp-a"),
    cmpB: root.querySelector("#hwi-cmp-b"),
    cmpOut: root.querySelector("#hwi-cmp-out"),
    cmpWhy: root.querySelector("#hwi-cmp-why"),
    cmpBtn: root.querySelector("#hwi-cmp-btn"),
    conf: root.querySelector("#hwi-conf"),
    log: root.querySelector("#hwi-log"),
  };

  // ── URL state ─────────────────────────────────────────────────────────────
  function syncUrl() {
    const p = new URLSearchParams();
    if (state.sel.case) p.set("case", state.sel.case);
    if (state.sel.run) p.set("run", state.sel.run);
    if (state.sel.design) p.set("design", state.sel.design);
    p.set("box", state.sel.box);
    p.set("model", state.sel.model);
    for (const k of ["dz", "dy", "dx"]) if (state.sel[k] !== "") p.set(k, state.sel[k]);
    if (state.open) p.set("open", state.open);
    if (state.cmp.a) p.set("a", state.cmp.a);
    if (state.cmp.b) p.set("b", state.cmp.b);
    if (state.cmpMode) p.set("mode", state.cmpMode);
    const qs = p.toString();
    try {
      history.replaceState(null, "", ROUTE + (qs ? "?" + qs : ""));
    } catch { /* a detached history is not worth failing the panel for */ }
  }

  // ── header id line + request log ──────────────────────────────────────────
  function subjectLine() {
    const bits = [];
    if (state.selPay && state.selPay.ok && state.selPay.selection) {
      const s = state.selPay.selection;
      bits.push(`design ${s.design_hash} · ${s.box} · ${s.model}`);
    } else if (state.casePay && state.casePay.ok && state.casePay.case) {
      bits.push(`case ${tailName(state.casePay.case.case_dir)}`);
    }
    if (state.cmpPay && state.cmpPay.ok) {
      bits.push(`compare ${tailName(state.cmpPay.control && state.cmpPay.control.case)}`
        + ` vs ${tailName(state.cmpPay.variant && state.cmpPay.variant.case)}`);
    }
    return bits.length ? bits.join("  ·  ") : "no case resolved yet";
  }

  function renderHead() {
    if (el.id) el.id.innerHTML = brk(subjectLine());
  }

  function renderLog() {
    if (!el.log || !root.isConnected) return;
    el.log.innerHTML = state.log.length
      ? state.log.map(r => `<li>
          <span class="hwi-log-t">${esc(r.at)}</span>
          <span class="hwi-log-p">${esc(r.path)}</span>
          <span class="hwi-log-s ${r.ok ? "hwi-ok" : "hwi-bad"}">${r.ok ? "read" : "error"}`
          + `${r.ms != null ? ` · ${r.ms} ms` : ""}</span>
        </li>`).join("")
      : `<li><span class="hwi-log-t"></span><span class="hwi-log-p muted">no request yet</span>`
        + `<span class="hwi-log-s"></span></li>`;
  }

  // ── section 4: claim, score presence, honest plot placeholder ────────────
  function confidenceHtml() {
    const claim = state.claim
      ? `<p class="hwi-claim">${esc(state.claim)}</p>
         <p class="hwi-note">Quoted from the ${esc(state.claimFrom || "API")} response. This panel
           states no claim of its own.</p>`
      : `<p class="hwi-note">No claim has been read yet. Resolve a selection or run a comparison;
         the session's own claim arrives with that response and is quoted here unchanged.</p>`;

    let score;
    if (state.scorePresent === true) {
      score = `<p>${pill("score present", "good")}</p>
        <p class="hwi-note">Read from <span class="mono">${brk(tailName(state.scoreFrom) || "the opened case")}</span>.
          A derived score is stored with the case; this panel only reports that it is there.</p>`;
    } else if (state.scorePresent === false) {
      score = `<p>${pill("no score stored", "warn")}</p>
        <p class="hwi-note">The stored field verifies for
          <span class="mono">${brk(tailName(state.scoreFrom) || "the opened case")}</span>, but no
          derived score is stored with it. This panel does not compute one.</p>`;
    } else {
      score = `<p class="hwi-note">Open a case in step 02 to read its <code>score_present</code>
        flag.</p>`;
    }

    return `<article class="hwi-card">
      <div class="hwi-sheet">
        <section class="hwi-sub">
          <div class="hwi-kicker">Claim this evidence can support</div>
          ${claim}
        </section>
        <section class="hwi-sub">
          <div class="hwi-kicker">Derived score</div>
          ${score}
        </section>
      </div>

      <div class="hwi-plot">
        <div class="hwi-plot-hatch" aria-hidden="true"></div>
        <div class="hwi-plot-body" role="note">
          <p><b>No H/V or signed-vertical plot is drawn here.</b> The committed installed API
            returns case and comparison metadata — identities, grids, hashes, the alignment
            summary — and no field curves or balloon slices. There is nothing honest to plot.</p>
          <p class="hwi-note">This panel fabricates no placeholder curve, and adding a plotting
            endpoint is outside this view. A real plot needs an installed solve plus a field
            reader that the installed API does not expose yet.</p>
        </div>
      </div>

      <div class="btn-row">
        <a class="btn" href="#/hw/cases">All stored cases</a>
        <a class="btn" href="#/hw/compare">Run-store comparison</a>
        <span class="hwi-note" style="flex:1 1 220px">The two views above are the existing
          read-only places to look at solved fields.</span>
      </div>
    </article>`;
  }

  function renderConfidence() {
    if (el.conf) el.conf.innerHTML = confidenceHtml();
  }

  function paint() {
    renderHead();
    renderConfidence();
    renderLog();
  }

  // ── selection ────────────────────────────────────────────────────────────
  function readSelForm() {
    const v = id => String((root.querySelector("#" + id) || {}).value || "").trim();
    state.sel = {
      case: v("hwi-case"),
      run: v("hwi-run"),
      design: v("hwi-design"),
      box: v("hwi-box") || "12in",
      model: v("hwi-model") || "full",
      dz: v("hwi-dz"),
      dy: v("hwi-dy"),
      dx: v("hwi-dx"),
    };
  }

  function selectionQuery() {
    const p = new URLSearchParams();
    if (state.sel.case) p.set("case", state.sel.case);
    if (state.sel.run) p.set("run", state.sel.run);
    if (state.sel.design) p.set("design", state.sel.design);
    p.set("box", state.sel.box);
    p.set("model", state.sel.model);
    for (const k of ["dz", "dy", "dx"]) if (state.sel[k] !== "") p.set(k, state.sel[k]);
    return p.toString();
  }

  function updateSelGate() {
    readSelForm();
    if (state.selBusy) {
      el.selBtn.disabled = true;
      syncUrl();
      return;
    }
    const bad = ["hwi-dz", "hwi-dy", "hwi-dx"].filter(id => {
      const input = root.querySelector("#" + id);
      return !!(input && input.validity && input.validity.badInput);
    });
    const hasTarget = !!state.sel.case || (!!state.sel.run && !!state.sel.design);
    let why = "";
    if (bad.length) {
      why = `${bad.map(id => id.replace("hwi-", "")).join(", ")} must be a number of millimetres.`;
    } else if (!hasTarget) {
      why = "Enter a case path, or both a run id and a design hash.";
    } else if (state.sel.case && (state.sel.run || state.sel.design)) {
      why = "The case path wins; the run id and design hash are ignored.";
    }
    el.selBtn.disabled = !hasTarget || bad.length > 0;
    el.selBtn.title = el.selBtn.disabled ? (why || "Give the API something to resolve.") : "";
    if (el.selWhy) el.selWhy.textContent = why;
    syncUrl();
  }

  function selectionCardHtml(pay) {
    const sel = pay.selection || {};
    const cl = sel.clearance;
    const tone = CLEARANCE_TONE[String(sel.clearance_status || "")] || "";
    const clearancePill = sel.clearance_status
      ? pill(`clearance ${sel.clearance_status}`, tone,
        "The pose's own clearance status: PASS, VIOLATION or UNPROVEN.")
      : pill("clearance not resolved", "", "No pose was requested, so no clearance test ran.");

    const assembly = kvHtml([
      ["Design", `<span class="mono">${brk(sel.design_hash || MISSING)}</span>`],
      ["Source", `<span class="mono">${brk(sel.design_source || MISSING)}</span>`],
      ["Run", `<span class="mono">${esc(sel.run_name || MISSING)}</span>`],
      ["Box", esc(sel.box || MISSING)],
      ["Model", esc(sel.model || MISSING)],
      ["Posed offset", `<span class="mono">${esc(offsetText(sel.pose_offset_mm))}</span>`],
      ["Pose source", esc(poseSourceText(sel))],
    ]);

    const evidence = kvHtml([
      [tip("clearance", "Clearance"), clearanceCell(sel)],
      ["Clearance status", sel.clearance_status
        ? esc(sel.clearance_status) : `<span class="muted">not tested</span>`],
      ["Support", supportCell(sel)],
      ["Placement policy", sel.placement_policy_id
        ? `<span class="mono">${brk(sel.placement_policy_id)}</span>`
        : `<span class="muted">not resolved</span>`],
      ["Policy digest", sel.placement_policy_digest
        ? `<span class="mono">${brk(sel.placement_policy_digest)}</span>`
        : `<span class="muted">not resolved</span>`],
      ["Geometry id", sel.geometry_id
        ? `<span class="mono">${brk(sel.geometry_id)}</span>`
        : `<span class="muted">not resolved</span>`],
      ["Driver frame", sel.driver_frame_checked
        ? pill("in the clearance test", "good",
          "A verified woofer frame solid was part of the clearance test.")
        : `<span class="muted">not part of the test</span>`],
    ]);

    const hashes = (sel.horn_mesh_sha256 || sel.cabinet_sha256)
      ? `<dl class="hwi-hashes">
          ${sel.horn_mesh_sha256 ? `<div><dt>horn mesh</dt><dd>${esc(sel.horn_mesh_sha256)}</dd></div>` : ""}
          ${sel.cabinet_sha256 ? `<div><dt>cabinet</dt><dd>${esc(sel.cabinet_sha256)}</dd></div>` : ""}
        </dl>`
      : "";

    const noPose = !cl
      ? `<p class="hwi-note">No pose offset was requested, so this record carries the stored
          placement only: the session returns no clearance reading, policy, geometry id or mesh
          hash for it. Add dz or dy above to resolve a real pose.</p>`
      : "";

    return `<article class="hwi-card" data-hwi-selection>
      <div class="hwi-card-head">
        <div style="min-width:0">
          <span class="hwi-kicker">Selection</span>
          <span class="hwi-title">${brk(sel.design_hash || MISSING)}</span>
        </div>
        <div class="pill-row" style="margin-top:2px">
          ${pill(`box ${sel.box || MISSING}`)}
          ${pill(`model ${sel.model || MISSING}`)}
          ${clearancePill}
        </div>
      </div>

      <div class="hwi-sheet">
        <section>
          <div class="hwi-kicker">Assembly</div>
          ${assembly}
        </section>
        <section>
          <div class="hwi-kicker">Placement evidence</div>
          ${evidence}
          ${hashes}
        </section>
      </div>

      ${noPose}
      ${pay.next ? `<p class="hwi-note"><b>Next:</b> ${esc(pay.next)}</p>` : ""}
      <p class="hwi-note hwi-ro">Read-only: this resolved a stored design and its placement. No
        mesh was built, no solve was requested and no file was written.</p>
    </article>`;
  }

  async function resolveSelection() {
    updateSelGate();
    if (el.selBtn.disabled) return;
    state.selBusy = true;
    el.selBtn.disabled = true;
    el.selBtn.textContent = "Resolving…";
    if (el.selWhy) el.selWhy.textContent = "Resolving the assembly and its pose…";
    skelInto(el.selOut, "Resolving the selection");

    const path = `/api/hw/installed-selection?${selectionQuery()}`;
    let pay = null;
    let err = null;
    try {
      pay = await api(path);
    } catch (e) {
      err = e;
    }
    state.selBusy = false;
    if (!root.isConnected) return;
    el.selBtn.textContent = "Resolve selection";
    el.selOut.removeAttribute("aria-busy");

    state.selPay = pay;
    state.selErr = err;
    if (err) {
      el.selOut.innerHTML = errBanner(err.message);
    } else if (pay && pay.ok === false) {
      el.selOut.innerHTML = refusalHtml(pay.refusal,
        "Nothing was built or solved; the request itself was refused.");
    } else if (pay && pay.selection) {
      if (pay.claim) { state.claim = String(pay.claim); state.claimFrom = "selection"; }
      el.selOut.innerHTML = selectionCardHtml(pay);
    } else {
      el.selOut.innerHTML = errBanner("the response carried neither a selection nor a refusal");
    }
    updateSelGate();
    paint();
  }

  // ── case opener ──────────────────────────────────────────────────────────
  function caseCardHtml(pay) {
    const c = pay.case || {};
    const score = c.score_present === true
      ? pill("score present", "good", "A derived score is stored with this case.")
      : c.score_present === false
        ? pill("no score stored", "warn",
          "The stored field verifies, but no derived score is stored with it.")
        : pill("score flag not reported");

    return `<article class="hwi-card" data-hwi-case>
      <div class="hwi-card-head">
        <div style="min-width:0">
          <span class="hwi-kicker">Verified case</span>
          <span class="hwi-title">${brk(c.case_dir || MISSING)}</span>
        </div>
        <div class="pill-row" style="margin-top:2px">
          ${pill(c.box ? `box ${c.box}` : "box not reported")}
          ${pill(c.model ? `model ${c.model}` : "model not reported")}
          ${pill(c.grid_id ? `grid ${c.grid_id}` : "grid not reported")}
          ${score}
        </div>
      </div>

      <div class="hwi-sheet">
        <section>
          <div class="hwi-kicker">Identity</div>
          ${kvHtml([
            ["Design", `<span class="mono">${brk(c.design_hash || MISSING)}</span>`],
            ["Physical identity", `<span class="mono">${brk(c.physical_identity || MISSING)}</span>`],
            ["Posed offset", `<span class="mono">${esc(offsetText(c.pose_offset_mm))}</span>`],
            ["Case directory", `<span class="mono">${brk(c.case_dir || MISSING)}</span>`],
          ])}
        </section>
        <section>
          <div class="hwi-kicker">Grid and cost</div>
          ${kvHtml([
            ["Grid id", `<span class="mono">${esc(c.grid_id || MISSING)}</span>`],
            ["Frequencies", num(c.n_frequencies, 0)],
            ["Angles", num(c.n_angles, 0)],
            ["Solve time", esc(fmtSec(c.seconds))],
            ["DOFs", num(c.dofs, 0)],
            ["Score stored", c.score_present === true ? "yes"
              : c.score_present === false ? "no" : MISSING],
          ])}
        </section>
      </div>

      <dl class="hwi-hashes">
        <div><dt>mesh sha256</dt><dd>${esc(c.mesh_sha256 || MISSING)}</dd></div>
        <div><dt>fields sha256</dt><dd>${esc(c.fields_sha256 || MISSING)}</dd></div>
      </dl>

      <div class="hwi-actions">
        <button class="btn" type="button" data-hwi-use="a">Use as baseline</button>
        <button class="btn" type="button" data-hwi-use="b">Use as variant</button>
      </div>

      <p class="hwi-note hwi-ro"><b>Read-only; no solver called.</b> This call read
        <code>case.json</code> and verified the stored mesh and field bytes against the case's own
        recorded physical identity. Nothing was built, re-solved or written.</p>
    </article>`;
  }

  async function openCase(dir, { reopen = false } = {}) {
    const target = String(dir || "").trim();
    if (!target) return;
    state.open = target;
    el.openIn.value = target;
    syncUrl();

    state.openCount += 1;
    const attempt = state.openCount;
    state.caseBusy = true;
    el.openBtn.disabled = true;
    el.openBtn.textContent = "Opening…";
    el.reopenBtn.disabled = true;
    if (el.openWhy) {
      el.openWhy.textContent = reopen
        ? `Reading the same case again (call ${attempt})…`
        : "Reading and verifying the stored case…";
    }
    skelInto(el.openOut, "Reading the stored case");

    const path = `/api/hw/installed-case?dir=${encodeURIComponent(target)}`;
    let pay = null;
    let err = null;
    try {
      pay = await api(path);
    } catch (e) {
      err = e;
    }
    state.caseBusy = false;
    if (!root.isConnected) return;

    state.lastOpen = { dir: target, path, attempt };
    el.openBtn.textContent = "Open verified case";
    el.openBtn.disabled = false;
    el.reopenBtn.disabled = false;
    el.reopenBtn.title = "";
    el.openOut.removeAttribute("aria-busy");

    let body;
    if (err) {
      body = errBanner(err.message);
    } else if (pay && pay.ok === false) {
      const ref = pay.refusal || {};
      const isPreManifest = String(ref.code || "") === "REFUSED_STORAGE" &&
        /pre-manifest|historical import/i.test(String(ref.message || ""));
      body = refusalHtml(ref, isPreManifest
        ? "This is the required miss: a stored case from before the physical-manifest era. The "
          + "API refuses it as a historical import instead of serving it as a cache hit. Nothing "
          + "was solved, promoted or rewritten."
        : "The stored case was refused, so it is not shown as a result.");
    } else if (pay && pay.case) {
      state.scorePresent = pay.case.score_present === true;
      state.scoreFrom = String(pay.case.case_dir || target);
      body = caseCardHtml(pay);
    } else {
      body = errBanner("the response carried neither a case nor a refusal");
    }

    const stamp = reopen
      ? `<p class="hwi-note"><b>Re-opened, same GET.</b> Call ${attempt} asked for the same
          address again and returned the same answer. No solver ran and nothing was rebuilt — a
          stored case is read-only evidence.</p>`
      : "";

    el.openOut.innerHTML = stamp + body;
    if (el.openWhy) {
      el.openWhy.textContent = reopen ? `Same GET, call ${attempt}: zero-solve reopen.` : "";
    }

    el.openOut.querySelectorAll("[data-hwi-use]").forEach(btn => {
      btn.addEventListener("click", () => {
        const which = btn.dataset.hwiUse === "b" ? "b" : "a";
        if (which === "a") { state.cmp.a = target; el.cmpA.value = target; }
        else { state.cmp.b = target; el.cmpB.value = target; }
        syncUrl();
        updateCmpGate();
        if (el.cmpWhy) {
          el.cmpWhy.innerHTML = `<span class="good-text">✓ Filled the `
            + `${which === "a" ? "baseline" : "variant"} case.</span>`;
        }
        el.cmpForm.scrollIntoView({ block: "nearest" });
        (which === "a" ? el.cmpA : el.cmpB).focus();
      });
    });

    paint();
  }

  // ── compare ──────────────────────────────────────────────────────────────
  function availableModes(pay) {
    const c = pay.control || {};
    const v = pay.variant || {};
    return COMPARE_MODES.filter(([key]) => c[key] && v[key]).map(([key]) => key);
  }

  function compareTableHtml(pay, mode) {
    const c = (pay.control || {})[mode] || null;
    const v = (pay.variant || {})[mode] || null;
    const delta = (pay.delta && pay.delta[mode]) || null;

    const rows = COMPARE_ROWS.map(row => {
      const cv = c ? c[row.key] : null;
      const vv = v ? v[row.key] : null;
      const hasC = cv != null;
      const hasV = vv != null;
      if (!hasC && !hasV) return "";
      const cell = (val, has) => {
        if (!has) return `<td class="hwi-miss">${MISSING}</td>`;
        const html = row.fmt(val);
        return html == null ? `<td class="hwi-miss">${MISSING}</td>` : `<td>${html}</td>`;
      };
      let dcell = `<td class="hwi-miss" title="the API reports no delta for this field">${MISSING}</td>`;
      if (row.delta && delta && delta[row.delta] != null) {
        const n = Number(delta[row.delta]);
        dcell = `<td class="hwi-delta">${n > 0 ? "+" : ""}${num(n, 3)}</td>`;
      }
      return `<tr><th scope="row">${esc(row.label)}</th>`
        + `${cell(cv, hasC)}${cell(vv, hasV)}${dcell}</tr>`;
    }).filter(Boolean);

    if (!rows.length) {
      return `<p class="hwi-note">The API returned no rows for this setting on either case.</p>`;
    }

    return `<div class="hwi-tbl-wrap"><table class="hwi-table">
      <caption class="sr-only">Baseline, variant and the API's reported delta for the
        ${esc(mode)} setting</caption>
      <thead><tr>
        <th scope="col">Field</th><th scope="col">Baseline</th><th scope="col">Variant</th>
        <th scope="col">Δ variant − baseline</th>
      </tr></thead>
      <tbody>${rows.join("")}</tbody>
    </table></div>`;
  }

  function compareCardHtml(pay) {
    const modes = availableModes(pay);
    if (!modes.includes(state.cmpMode)) state.cmpMode = modes[0] || "";
    const mode = state.cmpMode;
    const c = pay.control || {};
    const v = pay.variant || {};
    const comp = pay.compatibility || null;

    const modeChips = modes.map(key => `<button type="button" data-hwi-mode="${esc(key)}"
      aria-pressed="${key === mode}">${esc((COMPARE_MODES.find(([k]) => k === key) || [key, key])[1])}
      </button>`).join("");

    const compat = comp ? kvHtml([
      ["Design", `<span class="mono">${brk(comp.design_hash || MISSING)}</span>`],
      ["Box", esc(comp.box || MISSING)],
      ["Grid", `<span class="mono">${esc(comp.grid_id || MISSING)}</span>`
        + ` · ${num(comp.n_frequencies, 0)} frequencies`
        + ` · ${num(comp.n_angles, 0)} angles`],
      ["Band", Array.isArray(comp.frequencies_hz) && comp.frequencies_hz.length
        ? `${fmtHz(comp.frequencies_hz[0])} – `
          + `${fmtHz(comp.frequencies_hz[comp.frequencies_hz.length - 1])}`
        : MISSING],
      ["Frame origin", Array.isArray(comp.frame_origin_m)
        ? `<span class="mono">${comp.frame_origin_m.map(x => num(x, 3)).join(" / ")} m</span>`
        : MISSING],
      ["Distance", comp.distance_m == null ? MISSING : `${num(comp.distance_m, 2)} m`],
      ["Model", esc(comp.model || MISSING)],
      ["Mesh", `${num(comp.mesh_points, 0)} points · ${num(comp.mesh_triangles, 0)} triangles`],
      ["Channels", Array.isArray(comp.channel_tags)
        ? comp.channel_tags.map(t => `<span class="pill">${esc(t)}</span>`).join(" ")
        : MISSING],
    ]) : "";

    const phase = (c.phase_check && c.phase_check.err_deg_exp_minus_iwt != null)
      ? `<p class="hwi-note">Phase convention check, measured by the API:
          err(exp(−iωt)) ${num(c.phase_check.err_deg_exp_minus_iwt, 2)}°
          · err(exp(+iωt)) ${num(c.phase_check.err_deg_exp_plus_iwt, 2)}°.</p>`
      : "";

    const legacy = comp && Array.isArray(comp.legacy_missing_declarations)
      && comp.legacy_missing_declarations.length
      ? `<p class="hwi-warnline">The historical record omits
          ${esc(comp.legacy_missing_declarations.join(", "))}; the API accepted it only after
          identical grid, angle, frame, mesh and dof checks.</p>`
      : "";

    const notes = Array.isArray(pay.notes) && pay.notes.length
      ? `<section class="hwi-sub">
          <div class="hwi-kicker">Notes from the API</div>
          <ul class="hwi-notes">${pay.notes.map(n => `<li>${esc(n)}</li>`).join("")}</ul>
        </section>`
      : "";

    const admissible = `<p class="hwi-note">Admissible settings found by the API: baseline
      ${num(c.n_admissible, 0)}${c.n_grid != null ? ` of ${num(c.n_grid, 0)}` : ""}, variant
      ${num(v.n_admissible, 0)}${v.n_grid != null ? ` of ${num(v.n_grid, 0)}` : ""}.</p>`;

    return `<article class="hwi-card" data-hwi-compare>
      <div class="hwi-card-head">
        <div style="min-width:0">
          <span class="hwi-kicker">Comparison</span>
          <span class="hwi-title">${brk(c.case || MISSING)} → ${brk(v.case || MISSING)}</span>
        </div>
        <div class="pill-row" style="margin-top:2px">
          ${pay.study_id ? pill(`study ${pay.study_id}`) : ""}
          ${comp ? pill("compatible pair", "good",
            "The API checked grid, angles, frame, distance, model, mesh and source basis before any delta.")
            : pill("compatibility not reported", "warn")}
        </div>
      </div>

      <div class="hwi-sub">
        <div class="hwi-kicker">Setting</div>
        <div class="hwi-modes" role="group" aria-label="Crossover setting">${modeChips}</div>
      </div>

      <div id="hwi-cmp-table">${compareTableHtml(pay, mode)}</div>
      ${admissible}

      <p class="hwi-note">Each row is the API's own row for this setting on each case. A blank Δ
        means the API reports no delta for that field — this panel never subtracts two numbers
        itself.</p>

      ${compat ? `<details class="hwi-disc">
        <summary>Compatibility the API checked</summary>
        <div style="margin-top:8px">${compat}${phase}${legacy}</div>
      </details>` : ""}

      ${c.solver_meta ? `<details class="hwi-disc">
        <summary>Numerical identity (solver_meta)</summary>
        <pre class="hwi-pre" style="margin-top:8px">${esc(JSON.stringify(c.solver_meta, null, 1))}</pre>
        <p class="hwi-note">Recorded on the baseline case; the API required both cases to match
          before reporting a delta.</p>
      </details>` : ""}

      ${notes}

      <p class="hwi-note hwi-ro">Read-only: both cases were read and validated for compatibility.
        No solver ran, no case was rebuilt and no delta was written anywhere.</p>
    </article>`;
  }

  function updateCmpGate() {
    state.cmp.a = String(el.cmpA.value || "").trim();
    state.cmp.b = String(el.cmpB.value || "").trim();
    if (state.cmpBusy) {
      el.cmpBtn.disabled = true;
      syncUrl();
      return;
    }
    const missing = [];
    if (!state.cmp.a) missing.push("a baseline case");
    if (!state.cmp.b) missing.push("a variant case");
    el.cmpBtn.disabled = missing.length > 0;
    el.cmpBtn.title = missing.length ? `Enter ${missing.join(" and ")}.` : "";
    if (el.cmpWhy) el.cmpWhy.textContent = missing.length ? `Needs ${missing.join(" and ")}.` : "";
    syncUrl();
  }

  async function runCompare() {
    updateCmpGate();
    if (el.cmpBtn.disabled) return;
    state.cmpBusy = true;
    el.cmpBtn.disabled = true;
    el.cmpBtn.textContent = "Comparing…";
    if (el.cmpWhy) el.cmpWhy.textContent = "Reading both cases and checking the pair…";
    skelInto(el.cmpOut, "Comparing the two cases");

    const path = "/api/hw/installed-compare?a=" + encodeURIComponent(state.cmp.a)
      + "&b=" + encodeURIComponent(state.cmp.b);
    let pay = null;
    let err = null;
    try {
      pay = await api(path);
    } catch (e) {
      err = e;
    }
    state.cmpBusy = false;
    if (!root.isConnected) return;
    el.cmpBtn.textContent = "Compare";
    el.cmpOut.removeAttribute("aria-busy");

    state.cmpPay = pay;
    state.cmpErr = err;

    if (err) {
      el.cmpOut.innerHTML = errBanner(err.message);
    } else if (pay && pay.ok === false) {
      state.cmpPay = null;
      el.cmpOut.innerHTML = refusalHtml(pay.refusal,
        "The pair was refused before any delta was reported. That is the compatibility check "
        + "doing its job, not a missing feature.");
    } else if (pay && pay.control && pay.variant) {
      if (pay.claim) { state.claim = String(pay.claim); state.claimFrom = "compare"; }
      el.cmpOut.innerHTML = compareCardHtml(pay);
      wireCompareModes(pay);
    } else {
      el.cmpOut.innerHTML = errBanner("the response carried neither a comparison nor a refusal");
    }
    updateCmpGate();
    paint();
  }

  function wireCompareModes(pay) {
    const buttons = el.cmpOut.querySelectorAll("[data-hwi-mode]");
    buttons.forEach(btn => btn.addEventListener("click", () => {
      const key = String(btn.dataset.hwiMode || "");
      state.cmpMode = key;
      buttons.forEach(b => b.setAttribute("aria-pressed", String(b === btn)));
      const host = el.cmpOut.querySelector("#hwi-cmp-table");
      if (host) host.innerHTML = compareTableHtml(pay, key);
      syncUrl();
    }));
  }

  // ── Esc: close the newest disclosure and return focus to its summary ─────
  el.shell.addEventListener("keydown", e => {
    if (e.key !== "Escape") return;
    const open = [...el.shell.querySelectorAll("details[open]")];
    if (!open.length) return;
    e.preventDefault();
    const d = open[open.length - 1];
    d.open = false;
    const s = d.querySelector("summary");
    if (s) s.focus();
  });

  // ── wiring ──────────────────────────────────────────────────────────────
  el.selForm.addEventListener("submit", e => {
    e.preventDefault();
    resolveSelection();
  });
  ["hwi-case", "hwi-run", "hwi-design", "hwi-box", "hwi-model", "hwi-dz", "hwi-dy", "hwi-dx"]
    .forEach(id => {
      const node = root.querySelector("#" + id);
      if (!node) return;
      node.addEventListener("input", updateSelGate);
      node.addEventListener("change", updateSelGate);
    });
  root.querySelector("#hwi-sel-clear").addEventListener("click", () => {
    ["hwi-case", "hwi-run", "hwi-design", "hwi-dz", "hwi-dy", "hwi-dx"]
      .forEach(id => { const n = root.querySelector("#" + id); if (n) n.value = ""; });
    root.querySelector("#hwi-box").value = "12in";
    root.querySelector("#hwi-model").value = "full";
    state.selPay = null;
    state.selErr = null;
    el.selOut.innerHTML = "";
    updateSelGate();
    paint();
    root.querySelector("#hwi-case").focus();
  });

  el.openForm.addEventListener("submit", e => {
    e.preventDefault();
    openCase(el.openIn.value);
  });
  el.openIn.addEventListener("input", () => {
    state.open = String(el.openIn.value || "").trim();
    syncUrl();
    if (state.caseBusy) return;
    const empty = !state.open;
    el.openBtn.disabled = empty;
    el.openBtn.title = empty ? "Enter the case directory to open." : "";
    if (el.openWhy) el.openWhy.textContent = empty ? "Enter a case directory first." : "";
  });
  root.querySelector("#hwi-control-btn").addEventListener("click", () => {
    el.openIn.value = PRE_MANIFEST_CASE;
    state.open = PRE_MANIFEST_CASE;
    syncUrl();
    openCase(PRE_MANIFEST_CASE);
  });
  el.reopenBtn.addEventListener("click", () => {
    if (!state.lastOpen) return;
    openCase(state.lastOpen.dir, { reopen: true });
  });

  el.cmpForm.addEventListener("submit", e => {
    e.preventDefault();
    runCompare();
  });
  [el.cmpA, el.cmpB].forEach(input => input.addEventListener("input", updateCmpGate));
  root.querySelector("#hwi-cmp-clear").addEventListener("click", () => {
    el.cmpA.value = "";
    el.cmpB.value = "";
    state.cmpPay = null;
    state.cmpErr = null;
    el.cmpOut.innerHTML = "";
    updateCmpGate();
    paint();
    el.cmpA.focus();
  });

  // ── first paint, then honour the URL so a refresh keeps the panel ────────
  updateSelGate();
  updateCmpGate();
  el.reopenBtn.disabled = true;
  el.reopenBtn.title = "Open a case first; then this repeats the same GET.";
  el.openBtn.disabled = !state.open;
  el.openBtn.title = state.open ? "" : "Enter the case directory to open.";
  if (el.openWhy && !state.open) el.openWhy.textContent = "Enter a case directory first.";
  paint();

  const jobs = [];
  if (state.sel.case || (state.sel.run && state.sel.design)) jobs.push(resolveSelection());
  if (state.open) jobs.push(openCase(state.open));
  if (state.cmp.a && state.cmp.b) jobs.push(runCompare());
  if (jobs.length) await Promise.allSettled(jobs);
}
