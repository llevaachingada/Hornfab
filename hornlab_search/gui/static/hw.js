// hw.js — hornlab-search GUI   AGPL-3.0-or-later
//
// Horn + woofer system views (G0, house style P1 —
// docs/research/system_woofer_2026-11-18/GUI_COMPLETION_HANDOFF_2026-11-19.md §4, §5.5, §5.6, §8):
//   #/hw                      Overview: KPIs, the seven-step story, next step and recents (P8)
//   #/hw/cases                 ledger of every staged / solved / refused Boundary Lab case
//   #/hw/case/<exp>/<case>     one case: overview, per-channel bases, polars, provenance
//   #/hw/readiness             risk register R1-R17 + open owner decisions
//
// Read-only. Every number comes from /api/hw/* (Python readers); JS only formats and plots.
// Channels are never summed here: the woofer basis is Pa per 2.83 V, the horn basis Pa per 1 m/s,
// and no calibration policy exists yet (risk R1).
//
// P1 rules kept in this file: eyebrow + h2 + mono id + provenance pill-row (no top-level heading
// level 1, no header band component); run-detail toolbar for the case tabs; tips from glossary.js
// TERMS; skeletons while loading; view state in the URL; clearance is shown once per surface.

import { chart, polarMap, niceTicks, logTicks, cmap, css, el, NS, wireScrollHints } from "./charts.js";
import { TERMS, tip } from "./glossary.js";
import { mountHw3D } from "./hw3d.js";

// ── Helpers copied from app.js / verify.js (they are local there, not exported) ──

// One missing-value glyph everywhere (handoff §8, P1 polish): the em dash.
const MISSING = "—";

const esc = s => (s == null ? MISSING : String(s))
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
  .replace(/"/g, "&quot;").replace(/'/g, "&#39;");

/** Same as app.js: break long ids at _ - . / instead of widening the page. */
function brk(s) {
  return esc(s).replace(/([_\-./])/g, "$1<wbr>");
}

// Same formats as app.js's run pages (not exported from there).
const fmtHz = v => v == null || !isFinite(v) ? MISSING : v >= 1000 ? (v / 1000).toFixed(1) + " kHz" : Math.round(v) + " Hz";
const fmtDeg = v => v == null || !isFinite(v) ? MISSING : Number(v).toFixed(0) + "°";
const fmtMm = v => v == null || !isFinite(v) ? MISSING : Math.round(v) + " mm";
const fmtDb = v => v == null || !isFinite(v) ? MISSING : Number(v).toFixed(1) + " dB";

const num = (v, d = 0) => (v == null || !isFinite(v)) ? MISSING : Number(v).toFixed(d);
/** Readiness records use "-" for "none"; render that (and null) as the one missing glyph. */
const dash = v => (v == null || v === "" || v === "-" ? MISSING : String(v));

/** Skeleton while loading (same markup as verify.js's skel(), rooted on the view element). */
function skel(root, msg = "") {
  root.setAttribute("aria-busy", "true");
  root.innerHTML = `<div class="stack" style="gap:18px;opacity:0.6" aria-hidden="true">
    <div class="skeleton-block" style="height:2.2rem;width:min(260px,60%)"></div>
    <div class="skeleton-block" style="height:1rem;width:min(400px,80%)"></div>
    <div class="skeleton-block" style="height:180px"></div>
  </div>${msg ? `<p class="sr-only" role="status">${esc(msg)}…</p>` : ""}`;
}
const busyDone = root => root.removeAttribute("aria-busy");

async function api(path) {
  const r = await fetch(path);
  if (!r.ok) {
    let msg = r.status + "";
    try { msg += " " + ((await r.json()).error || ""); } catch { /* not JSON */ }
    throw new Error(msg);
  }
  return r.json();
}

/** POST JSON. Validation refusals come back as HTTP 200 {error}; both shapes are reported. */
async function postJson(path, body) {
  const r = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  let data = null;
  try { data = await r.json(); } catch { /* not JSON */ }
  if (!r.ok) throw new Error((data && data.error) || (r.status + ""));
  return data || {};
}

const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

const errBanner = msg => `<div class="alert error" role="alert"><b>Error:</b> ${esc(msg)}</div>`;
const encKey = key => String(key).split("/").map(encodeURIComponent).join("/");
const caseHref = key => "#/hw/case/" + encKey(key);

// ── Tokens: verbatim text + a plain-English gloss next to it ─────────────────
//
// Tokens that map onto a glossary term take their user-visible text from TERMS; the rest keep a
// local gloss (handoff §1.4: refusal tokens are never hidden, never rephrased away).
const TOKEN_TERM = {
  DEMO_MOTOR: "demo_motor",
  DEMO_TRANSDUCER_SHAPE: "demo_shape",
  IDEAL_HORN_SOURCE: "ideal_horn_source",
  LF_NOT_SOLVED: "lf_not_solved",
  LF_SOLVED_SEPARATELY: "lf_solved_separately",
  CONVERGENCE_UNCHECKED: "convergence",
  CONVERGENCE_SAMPLING: "frequency_sampling",
  CONVERGENCE_MESH: "mesh_refinement",
  WIDE_SOLVE_DECLARED: "wide_solve_declared",
  CONTROL_LINK_INVALID: "control_link",
  BODY_CLEARANCE_VIOLATION: "clearance",
  BODY_CLEARANCE_UNPROVEN: "clearance",
};
const GLOSS = {
  MANIFEST_INTEGRITY_FAILED: "The case's manifest no longer matches its own checksum.",
  UNDECLARED: "Not in the readiness registry, so no fidelity label is claimed.",
  NOT_CHECKED: "Clearance was not checked for this case.",
  BL_VALIDATE_FAILED: "Boundary Lab's own validate returned a non-zero exit code.",
  STAGE_FAILED: "The staging step recorded a failure (Boundary Lab refusal or adapter check). A separate solve may still exist for this case.",
};
const tokenKey = t => String(t).split(/[\[:]/)[0];
const isClearanceToken = t => tokenKey(t) === "BODY_CLEARANCE_VIOLATION" || tokenKey(t) === "BODY_CLEARANCE_UNPROVEN";
const termFor = t => TERMS[TOKEN_TERM[tokenKey(t)]];
const glossFor = t => (String(t).startsWith("STAGE_FAILED") ? GLOSS.STAGE_FAILED : (termFor(t) || {}).short
  || GLOSS[tokenKey(t)] || "");
const titleFor = t => (String(t).startsWith("STAGE_FAILED") ? GLOSS.STAGE_FAILED : (termFor(t) || {}).long
  || GLOSS[tokenKey(t)] || "");

/** Break an enum only BEFORE each underscore: a line can start with "_", never end with it. */
const enumText = s => esc(s).replace(/_/g, "<wbr>_");

// ── Shared markup helpers ───────────────────────────────────────────────────

/** House header (§4): eyebrow, h2, mono id, one compact story line, provenance pills. */
function pageHead({ eyebrow, title, id, pills = "", story = "", storyTitle = "" }) {
  return `<div>
    <div class="eyebrow">${esc(eyebrow)}</div>
    <h2>${esc(title)}</h2>
    ${id ? `<p class="mono muted" style="font-size:0.78rem;overflow-wrap:anywhere">${brk(id)}</p>` : ""}
    ${story ? `<p class="hw-story"${storyTitle ? ` title="${esc(storyTitle)}"` : ""}>${story}</p>` : ""}
    ${pills ? `<div class="pill-row" style="margin:8px 0 0">${pills}</div>` : ""}
  </div>`;
}

const kpi = (label, value, sub = "", cls = "") =>
  `<div class="kpi"><span>${label}</span><b class="${cls}">${esc(value)}</b>${sub
    ? `<small class="muted" style="font-size:0.72rem">${sub}</small>` : ""}</div>`;

const STATE_PILL = {
  solved: "good", staged: "", stage_failed: "bad", solve_failed: "bad", recorded: "", empty: "",
};
const STATE_LABEL = {
  solved: "solved", staged: "staged", stage_failed: "stage failed", solve_failed: "solve failed",
  recorded: "recorded", empty: "empty dir",
};

function statePill(r) {
  const s = r.state;
  let extra = "";
  if (s === "solved" && r.solve) extra = ` ${r.solve.done}/${r.solve.total}`;
  return `<span class="pill ${STATE_PILL[s] || ""}">${esc(STATE_LABEL[s] || s)}${esc(extra)}</span>`;
}

function fidelityBadge(f, status) {
  const cls = f === "UNDECLARED" ? "warn" : "";
  const title = f === "UNDECLARED" ? GLOSS.UNDECLARED : `${TERMS.hw_fidelity.label}: ${TERMS.hw_fidelity.long}`;
  const proposed = status === "proposed"
    ? ` <span class="pill warn" title="Proposed from the evidence queue; the owner's approval is gate H.">proposed</span>`
    : "";
  return `<span class="pill ${cls}${status === "proposed" ? " hw-proposed" : ""}" title="${esc(title)}">${enumText(f)}</span>${proposed}`;
}

function roleBadge(label, v) {
  if (!v) return "";
  const cls = v === "real" ? "good" : v === "demo" ? "warn" : "";
  const term = label === "motor" ? TERMS.demo_motor : TERMS.demo_shape;
  const title = term ? `${term.label}: ${term.long}` : label;
  return `<span class="pill ${cls}" title="${esc(title)}">${esc(label)}: ${esc(v)}</span>`;
}

function clearancePill(c) {
  if (!c) return `<span class="muted">${MISSING}</span>`;
  const cls = c.status === "PASS" ? "good" : c.status === "NOT_CHECKED" ? "" : "bad";
  const gap = c.aabb_gap_m != null ? ` ${num(c.aabb_gap_m * 1000, 1)} mm` : "";
  const src = c.source === "replay" ? " (replayed)" : c.source === "manifest" ? " (recorded)" : "";
  const title = c.status === "PASS"
    ? `Proven minimum gap (bounding-box lower bound)${src}. ${TERMS.clearance.long}`
    : `${GLOSS[c.status] || c.reason || TERMS.clearance.long}${src}`;
  return `<span class="pill ${cls}" title="${esc(title)}">${enumText(c.status === "PASS" ? "gap" : c.status)}${esc(c.status === "PASS" ? gap : "")}</span>`;
}

/** Token chips with the verbatim token, its plain-English gloss beside it, and no truncation. */
function tokenChips(tokens) {
  const list = (tokens || []).filter(t => !isClearanceToken(t));
  if (!list.length) return `<span class="muted">${MISSING}</span>`;
  return list.map(t => {
    const g = glossFor(t);
    return `<span class="hw-token"><span class="pill bad" title="${esc(titleFor(t))}">${esc(t)}</span>${g
      ? `<span class="muted">${esc(g)}</span>` : ""}</span>`;
  }).join("");
}

function boxText(b) {
  if (!b) return MISSING;
  return `${num(b.width_mm, 1)}×${num(b.height_mm, 1)}×${num(b.depth_mm, 1)} mm · port ${num(b.port_area_cm2, 0)} cm²`;
}

const bandText = f => (f && f.length ? `${fmtHz(Math.min(...f))}–${fmtHz(Math.max(...f))}` : MISSING);

// ── Cases ledger ────────────────────────────────────────────────────────────

const FILTERS = [
  ["bl", "Boundary Lab cases"], ["declared", "In registry"], ["solved", "Solved"],
  ["problems", "Problems"], ["all", "Everything"],
];
// Hidden by default (handoff §5.5): empty dirs and failed attempts are still counted in the KPIs.
const HIDDEN_STATES = new Set(["empty", "stage_failed", "solve_failed"]);

const matchFilter = (r, filter) =>
  filter === "all" ? true :
  filter === "bl" ? r.family === "bl_case" :
  filter === "declared" ? r.declared :
  filter === "solved" ? r.state === "solved" :
  filter === "problems" ? ((r.tokens || []).length > 0 || /failed/.test(r.state)) : true;

/** "20261119T013209Z-ref_case-11372-..." -> "ref_case-11372-...": the timestamp stays in the small id. */
const caseShort = name => String(name).replace(/^\d{8}T\d{6}Z-/, "");
/** A readable group name from the experiment id; the raw id is shown beside it in small mono. */
const expName = e => {
  const s = String(e).replace(/^bl_/, "").replace(/_/g, " ").trim();
  return s ? s.charAt(0).toUpperCase() + s.slice(1) : String(e);
};

export async function viewHwCases(root, query = "") {
  skel(root, "Loading cases");
  let data;
  try { data = await api("/api/hw/cases"); } catch (e) { busyDone(root); root.innerHTML = errBanner(e.message); return; }
  const params = new URLSearchParams(query || "");
  let filter = FILTERS.some(([k]) => k === params.get("f")) ? params.get("f") : "bl";
  let showAll = params.get("show") === "all";
  const c = data.counts || {};
  const declared = data.cases.filter(r => r.declared).length;
  const missing = (data.declared_missing || []).length;
  const pills = [
    `<span class="pill">${esc(data.cases.length)} case dirs on disk</span>`,
    `<span class="pill">${esc(declared)} in registry</span>`,
    missing ? `<span class="pill bad">${esc(missing)} registry entries missing on disk</span>` : "",
  ].filter(Boolean).join("");

  root.innerHTML = `<div class="stack" style="gap:18px">
    ${pageHead({
      eyebrow: "Horn + woofer · Cases · Boundary Lab ledger",
      title: "Boundary Lab cases",
      id: data.store,
      pills,
      story: "Story step 5–7 · every staged, solved or refused case on disk, grouped by experiment.",
      storyTitle: "Status, box and gap are read from the case files. Fidelity, motor and shape are declared in readiness.yaml; a case missing from it shows UNDECLARED. Empty dirs and failed attempts stay counted in the KPIs but are hidden unless you show them.",
    })}
    ${data.registry_error ? errBanner(data.registry_error) : ""}
    ${missing ? `<div class="alert warn" role="alert">Registry cases missing on disk:
      ${data.declared_missing.map(m => `<code>${esc(m.key)}</code>`).join(", ")}</div>` : ""}
    <div class="kpis">
      ${kpi(esc("Solved"), c.solved ?? 0, "", "good")}
      ${kpi(esc("Staged"), c.staged ?? 0)}
      ${kpi(esc("Stage failed"), c.stage_failed ?? 0, "", c.stage_failed ? "bad" : "")}
      ${kpi(esc("Solve failed"), c.solve_failed ?? 0, "", c.solve_failed ? "bad" : "")}
      ${kpi(esc("Recorded"), c.recorded ?? 0)}
      ${kpi(esc("Empty"), c.empty ?? 0)}
    </div>
    <div class="run-toolbar" style="align-items:center">
      <div class="btn-row" role="group" aria-label="Filter cases">
        ${FILTERS.map(([k, l]) => `<button class="btn btn-sm${k === filter ? " primary" : ""}" data-f="${k}" aria-pressed="${k === filter}">${esc(l)}</button>`).join("")}
      </div>
      <div class="run-actions" style="padding-bottom:0">
        <button class="btn btn-sm" id="hw-show-all" aria-pressed="${showAll}"
          title="Empty dirs and failed attempts stay counted in the KPIs above">Show superseded / empty</button>
        <a class="btn btn-sm" href="#/hw/readiness">Readiness →</a>
      </div>
    </div>
    <p class="hint" role="status" id="hw-cases-status" style="font-size:0.8rem"></p>
    <div id="hw-groups"></div>
    ${data.fidelity_note ? `<p class="muted" style="max-width:76ch;font-size:0.82rem">${esc(data.fidelity_note)}</p>` : ""}
  </div>`;
  busyDone(root);

  const host = root.querySelector("#hw-groups");
  const status = root.querySelector("#hw-cases-status");
  const openGroups = new Set();
  const seenGroups = new Set();

  const syncUrl = () => {
    const p = new URLSearchParams();
    if (filter !== "bl") p.set("f", filter);
    if (showAll) p.set("show", "all");
    const q = p.toString();
    history.replaceState(null, "", "#/hw/cases" + (q ? "?" + q : ""));
  };
  const syncControls = () => {
    root.querySelectorAll("button[data-f]").forEach(b => {
      b.classList.toggle("primary", b.dataset.f === filter);
      b.setAttribute("aria-pressed", String(b.dataset.f === filter));
    });
    const t = root.querySelector("#hw-show-all");
    if (t) t.setAttribute("aria-pressed", String(showAll));
  };

  const groupHtml = (exp, rows) => {
    const hidden = data.cases.filter(r => r.experiment === exp && matchFilter(r, filter)
      && HIDDEN_STATES.has(r.state)).length;
    const solved = rows.filter(r => r.state === "solved").length;
    const open = openGroups.has(exp);
    const body = rows.map(r => {
      const solve = r.solve && r.solve.fmin_hz != null
        ? `<span class="hw-ledger-band ${r.state === "solved" ? "good-text" : "muted"}">${num(r.solve.fmin_hz)}–${num(r.solve.fmax_hz)} Hz</span>`
        : `<span class="muted">${MISSING}</span>`;
      const horn = r.horn
        ? `<div>${num((r.horn.translation_mm || [])[2], 1)} mm</div>${clearancePill(r.clearance)}`
        : `<span class="muted">vented only</span>`;
      const ref = r.ref && r.ref !== "-" ? `${esc(r.ref)} · ` : "";
      const title = ref + esc(r.gate || caseShort(r.case));
      const tokens = (r.tokens || []).filter(t => !isClearanceToken(t));
      const note = r.note ? `<div class="hw-row-note">${esc(r.note)}</div>` : "";
      const tokenRow = tokens.length || note
        ? `<tr class="hw-tokens-row"><td colspan="7">${note}${tokens.length ? tokenChips(tokens) : ""}</td></tr>`
        : "";
      return `<tr class="clickable" data-key="${esc(r.key)}" tabindex="0">
        <td class="hw-ledger-case">
          <div class="hw-ledger-title">${title}</div>
          <div class="hw-ledger-id">${brk(r.case)}</div>
        </td>
        <td>${statePill(r)}</td>
        <td>${roleBadge("motor", r.motor)}<br>${roleBadge("shape", r.transducer_shape)}</td>
        <td style="white-space:normal">${esc(boxText(r.box))}</td>
        <td style="white-space:normal">${horn}</td>
        <td>${solve}</td>
        <td>${fidelityBadge(r.fidelity, r.status)}</td>
      </tr>${tokenRow}`;
    }).join("");
    return `<details class="hw-group" data-exp="${esc(exp)}"${open ? " open" : ""}>
      <summary aria-expanded="${open}"><span class="hw-group-name">${esc(expName(exp))}</span>
        <span class="hw-group-sep" aria-hidden="true">·&nbsp;</span><code class="hw-group-id">${esc(exp)}</code>
        <span class="pill">${esc(rows.length)} shown</span>
        ${solved ? `<span class="pill good">${esc(solved)} solved</span>` : ""}
        ${hidden && !showAll ? `<span class="pill warn">${esc(hidden)} hidden</span>` : ""}
      </summary>
      <div class="tbl-scroll hw-tbl-scroll">
        <p class="tbl-scroll-hint">scroll for all columns →</p>
        <div class="tbl-wrap"><table class="hw-ov-table hw-ov-cases">
          <colgroup><col style="width:23%"><col style="width:11%"><col style="width:14%">
            <col style="width:17%"><col style="width:12%"><col style="width:11%">
            <col style="width:12%"></colgroup>
          <thead><tr><th>Case</th><th>State</th><th>Motor / shape</th>
            <th>Box</th><th>${tip("clearance", "Gap / offset")}</th><th>Solved band</th>
            <th>${tip("hw_fidelity", "Fidelity")}</th></tr></thead>
          <tbody>${body}</tbody></table></div>
      </div>
    </details>`;
  };

  const draw = () => {
    const matching = data.cases.filter(r => matchFilter(r, filter));
    const visible = matching.filter(r => showAll || !HIDDEN_STATES.has(r.state));
    const groups = [];
    const index = new Map();
    for (const r of visible) {
      if (!index.has(r.experiment)) { index.set(r.experiment, groups.length); groups.push({ exp: r.experiment, rows: [] }); }
      groups[index.get(r.experiment)].rows.push(r);
    }
    // Every experiment group is open by default (§5.5 polish); a group the viewer collapses
    // stays collapsed across filter changes because openGroups records the click.
    for (const g of groups) if (!seenGroups.has(g.exp)) { seenGroups.add(g.exp); openGroups.add(g.exp); }
    const hidden = matching.length - visible.length;

    host.innerHTML = groups.length
      ? groups.map(g => groupHtml(g.exp, g.rows)).join("")
      : `<div class="alert info" role="status">No cases match this filter${hidden ? `; ${hidden} superseded or empty case(s) are hidden` : ""}.</div>
        <div class="btn-row" style="margin-top:8px">
          ${hidden && !showAll ? `<button class="btn btn-sm primary" data-empty="show">Show superseded / empty</button>` : ""}
          <button class="btn btn-sm" data-empty="all">Show everything</button>
          <a class="btn btn-sm" href="#/hw/readiness">Readiness →</a>
        </div>`;

    status.textContent = `Showing ${visible.length} of ${matching.length} case${matching.length === 1 ? "" : "s"}`
      + (hidden ? ` · ${hidden} hidden (superseded / empty)` : "") + ".";

    host.querySelectorAll("details.hw-group").forEach(det => {
      const exp = det.dataset.exp;
      const sum = det.querySelector("summary");
      if (det.open) openGroups.add(exp); else openGroups.delete(exp);
      sum.setAttribute("aria-expanded", String(det.open));
      det.addEventListener("toggle", () => {
        if (det.open) openGroups.add(exp); else openGroups.delete(exp);
        sum.setAttribute("aria-expanded", String(det.open));
      });
    });
    host.querySelectorAll("tr[data-key]").forEach(tr => {
      const go = () => { location.hash = caseHref(tr.dataset.key); };
      tr.addEventListener("click", e => { if (!e.target.closest("a")) go(); });
      tr.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); go(); } });
    });
    host.querySelectorAll("button[data-empty]").forEach(b => b.addEventListener("click", () => {
      if (b.dataset.empty === "all") filter = "all";
      showAll = true;
      syncUrl(); syncControls(); draw();
    }));
    wireScrollHints(root);
  };

  root.querySelectorAll("button[data-f]").forEach(b => b.addEventListener("click", () => {
    filter = b.dataset.f;
    if (filter === "problems" && !showAll) showAll = true;   // Problems means the failed rows too
    syncUrl(); syncControls(); draw();
  }));
  root.querySelector("#hw-show-all").addEventListener("click", () => {
    showAll = !showAll;
    syncUrl(); syncControls(); draw();
  });
  syncControls();
  draw();
}

// ── Overview ────────────────────────────────────────────────────────────────

/** P8 (handoff §5.1): verdict KPIs, the seven-step story, one server-computed next step,
 * recent screens and cases, and the readiness summary. Every count and tick comes from
 * /api/hw/overview; this view never guesses a step, a label or a number. */
export async function viewHwOverview(root) {
  skel(root, "Loading designs");
  let d, favs;
  try {
    [d, favs] = await Promise.all([
      api("/api/hw/designs"),
      api("/api/favorites").catch(() => null),   // owner stars; absence is not an error
    ]);
  } catch (e) { busyDone(root); root.innerHTML = errBanner(e.message); return; }
  busyDone(root);
  if (!root.isConnected) return;

  ensureDesignStyles();
  const designs = Array.isArray(d.designs) ? d.designs : [];
  const counts = d.counts || {};
  const state = { q: "", filter: "all", favOnly: false };
  // Match by the recorded design hash / asset id only — never by a fuzzy name or newest run.
  const favHashes = Object.keys((favs && favs.by_hash) || {}).map(h => String(h).toLowerCase());
  const isFav = row => {
    if (!favHashes.length) return false;
    const tokens = [row.horn && row.horn.detail, row.packet && row.packet.asset_id,
      row.packet && row.packet.horn_design_hash].filter(Boolean).map(v => String(v).toLowerCase());
    return tokens.some(t => favHashes.some(h => h.length >= 6 && (t === h || t.startsWith(h) || h.startsWith(t))));
  };
  // A small schematic from the RECORDED cabinet dimensions and driver y — not fabricated CAD.
  const figSvg = row => {
    const c = row.cabinet || {}, w = c.width_mm, h = c.height_mm;
    if (!(w > 0) || !(h > 0)) return `<span class="hwp-fig" aria-hidden="true"></span>`;
    const scale = 38 / Math.max(w, h), fw = w * scale, fh = h * scale;
    const cy = c.driver_y_mm == null ? null : fh / 2 - c.driver_y_mm * scale;
    const y = cy == null ? "" : `<circle cx="${(fw / 2).toFixed(1)}" cy="${cy.toFixed(1)}"
      r="${Math.min(fw / 5, 4).toFixed(1)}" fill="none" stroke="currentColor" stroke-width=".7"/>`;
    return `<svg class="hwp-fig" viewBox="0 0 38 52" role="img"
      aria-label="Recorded cabinet ${Math.round(w)} by ${Math.round(h)} millimetres">
      <rect x="${((38 - fw) / 2).toFixed(1)}" y="${((52 - fh) / 2).toFixed(1)}"
        width="${fw.toFixed(1)}" height="${fh.toFixed(1)}" fill="none" stroke="currentColor" stroke-width=".8"/>
      ${y}</svg>`;
  };

  const STATE_LABEL = {
    solved: "solved", staged: "staged", refused: "refused", failed: "failed",
  };
  const stateChip = row => {
    const s = String(row.state || "unknown");
    const cls = s === "solved" ? "good" : (s === "refused" || s === "failed") ? "bad" : "warn";
    return `<span class="pill ${cls}">${esc(STATE_LABEL[s] || s)}</span>`;
  };
  const scenarioChip = sc => {
    const key = String((sc || {}).key || "raw");
    const cls = key === "measured" ? "good" : key === "driver_informed" ? "good" : "warn";
    return `<span class="pill ${cls}" title="${esc((sc || {}).note || "")}">${esc((sc || {}).label || "RAW")}</span>`;
  };
  const bandCell = row => {
    const s = row.samples || {};
    if (!row.band_text) return `<span class="muted">no solve</span>`;
    const n = s.done != null && s.total != null ? `${s.done}/${s.total}` : "";
    return `<b>${esc(row.band_text)}</b>${n ? ` <span class="muted">· ${esc(n)} samples</span>` : ""}`;
  };

  function rowHtml(row) {
    const possible = Array.isArray(row.woofer.possible_models) ? row.woofer.possible_models : [];
    const readiness = row.readiness || {};
    const links = [
      `<a class="btn btn-sm" href="${caseHref(row.key)}" title="Open the design workspace">Open</a>`,
    ];
    if (row.state === "solved") {
      links.push(`<a class="btn btn-sm" href="${caseHref(row.key)}/crossover" title="Crossover workbench">Crossover</a>`);
      links.push(`<a class="btn btn-sm" href="#/hw/compare?a=${encodeURIComponent(row.key)}" title="Compare this design">Compare</a>`);
      const designMatch = String(row.key || "").match(/[0-9a-f]{12}/);
      if (designMatch) {
        links.push(`<a class="btn btn-sm" href="#/hw/installed?mode=library&horn=${designMatch[0]}" title="Open solved installed speakers for this horn">Open in Installed</a>`);
      }
    }
    return `<tr data-key="${esc(row.key)}">
      <td class="hwp-design"><div class="hwp-design-cell">${figSvg(row)}<div>
        <div class="hwp-title">${isFav(row) ? `<span class="hwp-star" title="Starred in FAVORITES.yaml">★</span>` : ""}${esc(row.title)}</div>
        <div class="hwp-sub"><span class="hwp-variant">${esc(row.variant)}</span>
          ${row.cabinet && row.cabinet.width_mm != null
            ? `<span class="muted" title="recorded cabinet, not a product recommendation">· ${num(row.cabinet.width_mm)}×${num(row.cabinet.height_mm)}×${num(row.cabinet.depth_mm)} mm${row.cabinet.tuning_hz != null ? ` · Fb ${num(row.cabinet.tuning_hz)} Hz` : ""}</span>` : ""}
          ${row.readiness && row.readiness.stage
            ? `<span class="pill" style="font-size:.66rem">${esc(row.readiness.stage)}</span>` : ""}
          ${row.packet ? `<span class="muted" title="stage packet">· packet <code>${esc(row.packet.plan_id)}</code></span>` : ""}
          ${possible.length
            ? `<span class="muted" title="area-equivalent cone diameter matches; the model is NOT declared for this case">· model not recorded — area-equivalent match: ${esc(possible.map(p => p.name).join(", "))}</span>`
            : ""}</div>
        <div class="hwp-sub mono muted">${esc(row.key)}</div>
      </div></div></td>
      <td>${bandCell(row)}</td>
      <td>${stateChip(row)}<div class="hwp-sub">${esc(readiness.stage || "")}</div></td>
      <td>${scenarioChip(row.scenario)}</td>
      <td class="hwp-block">${readiness.blocker
        ? `<span class="pill bad">blocker</span> ${esc(readiness.blocker)}`
        : `<span class="pill good">no blocker</span>`}
        <div class="hwp-sub">${esc(readiness.next || "")}</div></td>
      <td class="hwp-actions">${links.join(" ")}</td>
    </tr>`;
  }

  function visible() {
    const q = state.q.trim().toLowerCase();
    return designs.filter(row => {
      if (state.filter === "solved" && row.state !== "solved") return false;
      if (state.filter === "analysed" && !(row.analysis && row.analysis.has_study)) return false;
      if (state.filter === "blocked" && !(row.readiness && row.readiness.blocker)) return false;
      if (state.favOnly && !isFav(row)) return false;
      if (!q) return true;
      const hay = [row.title, row.variant, row.key, row.horn && row.horn.name,
                   row.woofer && row.woofer.display, row.woofer && row.woofer.name]
        .join(" ").toLowerCase();
      return hay.includes(q);
    });
  }

  root.innerHTML = `<div id="hw-designs-view" class="stack" style="gap:16px">
    ${pageHead({
      eyebrow: "Horn + woofer · designs",
      title: "Designs",
      id: `${counts.designs || 0} installed · ${counts.solved || 0} solved · ${counts.analysed || 0} analysed`,
      pills: [
        `<span class="pill">${esc(counts.designs || 0)} cases</span>`,
        `<span class="pill">${esc(counts.with_record || 0)} with a calibration record</span>`,
        counts.blocked ? `<span class="pill warn">${esc(counts.blocked)} blocked</span>` : "",
      ].filter(Boolean).join(" "),
    })}
    <div class="run-toolbar">
      <div class="run-actions" style="flex-wrap:wrap">
        <a class="btn primary btn-sm" href="#/hw/quick">Quick two-way check</a>
        <a class="btn btn-sm" href="#/hw/installed?mode=library">Open solved speakers</a>
        <a class="btn btn-sm" href="#/hw/installed?mode=build">New combination</a>
        <a class="btn btn-sm" href="#/hw/new">New system…</a>
        <a class="btn btn-sm" href="#/hw/screens">Screens</a>
        <a class="btn btn-sm" href="#/hw/readiness">Readiness &amp; governance</a>
      </div>
      <span class="hint" role="status">Every row is an installed assembly or a staged attempt. Readiness
        is artifact state, not a scientific admission.</span>
    </div>
    <section class="card stack" style="gap:10px">
      <div class="run-toolbar" style="align-items:end">
        <label class="hwp-search"><span class="sr-only">Filter designs</span>
          <input id="hwp-q" type="search" placeholder="Filter by horn, driver, variant or key…" autocomplete="off">
        </label>
        <label><span class="sr-only">Show</span>
          <select id="hwp-filter">
            <option value="all">All designs</option>
            <option value="solved">Solved only</option>
            <option value="analysed">With a crossover study</option>
            <option value="blocked">Blocked</option>
          </select>
        </label>
        <button type="button" class="btn btn-sm hwp-fav-toggle" id="hwp-fav" aria-pressed="false"
          title="Only designs whose recorded design hash or asset id is starred in FAVORITES.yaml">
          ★ Favorites (${designs.filter(isFav).length})</button>
        <span class="hint" role="status" id="hwp-count"></span>
      </div>
      <div class="tbl-wrap">
        <table class="hwp-table">
          <thead><tr>
            <th>Design</th><th>Solved band</th><th>State</th><th>Calibration scenario</th>
            <th>Blocker · next action</th><th>Open</th>
          </tr></thead>
          <tbody id="hwp-rows"></tbody>
        </table>
      </div>
      <p class="hint" role="status">A title comes from the recorded horn mesh and driver YAML. When the
        case never recorded a driver, the row says so and only offers an area-equivalent diameter match
        — it is not presented as the driver.</p>
    </section>
  </div>`;

  const tbody = root.querySelector("#hwp-rows");
  const counter = root.querySelector("#hwp-count");
  const draw = () => {
    const rows = visible();
    tbody.innerHTML = rows.length
      ? rows.map(rowHtml).join("")
      : `<tr><td colspan="6" class="muted">${state.favOnly
          ? `No installed design records one of the ${favHashes.length} owner-starred horn hashes.
             Starred horns are design candidates, not installed cases —
             <a href="#/elites">browse starred horns →</a> and choose “Use in system”.`
          : "No design matches this filter."}</td></tr>`;
    counter.textContent = `${rows.length} of ${designs.length} designs shown.`;
  };
  root.querySelector("#hwp-q").addEventListener("input", ev => {
    state.q = ev.target.value;
    draw();
  });
  root.querySelector("#hwp-filter").addEventListener("change", ev => {
    state.filter = ev.target.value;
    draw();
  });
  root.querySelector("#hwp-fav").addEventListener("click", ev => {
    state.favOnly = !state.favOnly;
    ev.currentTarget.setAttribute("aria-pressed", String(state.favOnly));
    draw();
  });
  draw();
  wireScrollHints(root);
}
function hwDialog({ title, subtitle = "" }) {
  const opener = document.activeElement;
  const dlg = document.createElement("dialog");
  const titleId = "hw-dialog-title-" + Math.random().toString(36).slice(2, 8);
  dlg.className = "hw-dialog";
  dlg.setAttribute("role", "dialog");
  dlg.setAttribute("aria-modal", "true");
  dlg.setAttribute("aria-labelledby", titleId);
  dlg.innerHTML = `<div class="hw-dialog-head">
      <div><h3 id="${titleId}">${esc(title)}</h3>${subtitle ? `<p class="muted">${esc(subtitle)}</p>` : ""}</div>
      <button type="button" class="btn btn-sm" data-dlg-close aria-label="Close dialog">Close ×</button>
    </div>
    <div class="hw-dialog-body"><p class="muted">Loading…</p></div>
    <div class="hw-dialog-foot"></div>`;
  document.body.appendChild(dlg);
  let closed = false;
  const close = () => {
    if (closed) return;
    closed = true;
    if (dlg.open && typeof dlg.close === "function") dlg.close();
    dlg.remove();
    if (opener && opener.isConnected && typeof opener.focus === "function") opener.focus();
  };
  const onHash = () => close();
  window.addEventListener("hashchange", onHash);
  dlg.addEventListener("close", () => window.removeEventListener("hashchange", onHash));
  dlg.addEventListener("click", event => {
    if (event.target.closest("[data-dlg-close]")) close();
  });
  dlg.addEventListener("cancel", event => { event.preventDefault(); close(); });   // native Esc
  dlg.addEventListener("keydown", event => {
    if (event.key === "Escape") { event.preventDefault(); event.stopPropagation(); close(); return; }
    if (event.key !== "Tab") return;
    // Keep Tab inside the dialog even where the browser would hand focus to its own chrome.
    const items = [...dlg.querySelectorAll(
      'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), ' +
      'textarea:not([disabled]), summary, [tabindex]:not([tabindex="-1"])')]
      .filter(el => el.getClientRects().length > 0);
    if (!items.length) return;
    const first = items[0];
    const last = items[items.length - 1];
    if (event.shiftKey && (document.activeElement === first || !dlg.contains(document.activeElement))) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && (document.activeElement === last || !dlg.contains(document.activeElement))) {
      event.preventDefault();
      first.focus();
    }
  });
  dlg.showModal();
  const body = dlg.querySelector(".hw-dialog-body");
  const foot = dlg.querySelector(".hw-dialog-foot");
  const focusFirst = () => {
    const first = dlg.querySelector("[autofocus]") || dlg.querySelector("select, input, button, a[href]");
    if (first) first.focus();
  };
  focusFirst();
  return { dlg, close, body, foot, focusFirst };
}

/** Verbatim failure block: the refusal token (when the log carries one) and the last log lines. */
function hwFailurePanel(job, what) {
  const lines = Array.isArray(job.log_tail) ? job.log_tail : [];
  const tokens = [...new Set((lines.join("\n").match(/\b(?:BL|STAGE|BODY|REFERENCE|CONTROL)_[A-Z0-9_]+\b/g) || []))];
  return `<div class="alert error" role="alert"><b>${esc(what)}</b> (${esc(job.status || "?")}).
    ${tokens.length ? `<div class="pill-row" style="margin:6px 0 0">${tokens.map(t => `<span class="pill bad">${esc(t)}</span>`).join("")}</div>` : ""}
    <pre class="log-tail" style="max-height:180px;margin:8px 0 0">${esc(lines.slice(-20).join("\n") || "(no log lines recorded)")}</pre></div>`;
}

/** P6 stage dialog: allow-listed mesh + its own groups, z-only translation, box overrides from a
 * shortlist row or a case, the server's exact command, then one CPU stage+validate job.
 * It never writes anything itself: POST /api/preview validates, POST /api/jobs launches. */
export async function openHwStageDialog(prefill = {}) {
  const sourceLine = prefill.source === "case" && prefill.caseKey
    ? `From case ${prefill.caseKey}`
    : prefill.source === "plan" && prefill.planId
      ? `From packet ${String(prefill.planId)}${prefill.driver ? ` · ${prefill.driver}` : ""}`
      : prefill.source === "shortlist"
        ? `From the picked row${prefill.driver ? ` · ${prefill.driver}` : ""}${prefill.candidateId ? ` · ${String(prefill.candidateId).slice(0, 8)}` : ""}`
        : "CPU staging; nothing runs until you press the button";
  const ui = hwDialog({ title: "Stage + validate in Boundary Lab", subtitle: sourceLine });
  let opts;
  let poseCatalogue = { poses: [], notes: [] };
  try { opts = await api("/api/hw/stage-options"); }
  catch (e) { ui.body.innerHTML = errBanner(e.message); return; }
  if (!ui.dlg.isConnected) return;
  try { poseCatalogue = await api("/api/hw/poses"); }
  catch (e) { poseCatalogue = { poses: [], notes: [], error: e.message }; }
  if (!ui.dlg.isConnected) return;

  const meshes = Array.isArray(opts.horn_meshes) ? opts.horn_meshes : [];
  if (!meshes.length) {
    ui.body.innerHTML = `<div class="alert warn" role="alert">No allow-listed full-domain horn mesh is
      available, so staging is unavailable.</div>
      ${(opts.notes || []).length ? `<ul class="hint">${opts.notes.map(n => `<li>${esc(n)}</li>`).join("")}</ul>` : ""}`;
    return;
  }

  const b = prefill.box && typeof prefill.box === "object" ? prefill.box : null;
  const pick = (...keys) => {
    for (const key of keys) if (b && b[key] != null && b[key] !== "") return Number(b[key]);
    return null;
  };
  const fieldText = v => v == null || !isFinite(v) ? "" : String(Math.round(v * 1000) / 1000);
  const width = pick("external_width_mm", "width_mm");
  const height = pick("external_height_mm", "height_mm");
  const depth = pick("external_depth_mm", "depth_mm");
  const wall = pick("wall_mm");
  const port = pick("port_throat_area_cm2", "port_area_cm2");
  const net = pick("net_volume_l");
  const tuning = pick("derived_tuning_hz", "requested_tuning_hz");
  const zStart = prefill.dzMm != null && isFinite(Number(prefill.dzMm)) ? Number(prefill.dzMm) : 0;
  const dxStart = prefill.dxMm != null && isFinite(Number(prefill.dxMm)) ? Number(prefill.dxMm) : 0;
  const dyStart = prefill.dyMm != null && isFinite(Number(prefill.dyMm)) ? Number(prefill.dyMm) : 0;
  const wanted = prefill.designHash
    ? meshes.find(m => String(m.dir || "").includes(String(prefill.designHash))) : null;
  const firstMesh = wanted || meshes[0];

  const notes = [];
  if (opts.defaults && opts.defaults.note) notes.push(opts.defaults.note);
  notes.push(...(opts.notes || []));

  ui.body.innerHTML = `<div id="hw-stage-result" aria-live="polite"></div>
    <form id="hw-stage-form" class="stack" style="gap:10px" novalidate>
      <div class="form-grid">
        <label for="hw-stage-mesh">Horn mesh</label>
        <div>
          <select id="hw-stage-mesh" autofocus>${meshes.map(m => `<option value="${esc(m.rel)}"${m === firstMesh ? " selected" : ""}>${esc(m.dir)}${m.triangles != null ? ` · ${esc(m.triangles)} triangles` : ""}</option>`).join("")}</select>
          <span class="hint">Only allow-listed full-domain horn meshes are offered; groups are read from the file.</span>
        </div>
        <label for="hw-stage-group">Source group</label>
        <div>
          <select id="hw-stage-group"></select>
          <span class="hint">The mesh's own 2D physical groups; the server re-checks the choice.</span>
        </div>
        <label for="hw-stage-mode">Placement</label>
        <div>
          <select id="hw-stage-mode">
            <option value="pose">Resolved pose from the store</option>
            <option value="explicit">Explicit x / y / z (mm)</option>
            <option value="legacy">Legacy z only (x = y = 0)</option>
          </select>
          <span class="hint">A resolved <code>AssemblyPose</code> is validated against this exact
            mesh, carries its own legality and clearance, and is forwarded as <code>--pose</code>.
            Explicit x/y/z and the legacy z form are alternative placements, never combined.</span>
        </div>
        <label for="hw-stage-pose">Resolved pose</label>
        <div id="hw-stage-pose-wrap">
          <select id="hw-stage-pose"></select>
          <div id="hw-stage-pose-detail" class="hint" role="status"></div>
        </div>
        <label for="hw-stage-x">Explicit translation</label>
        <div>
          <div class="hw-field-grid">
            <label>x (mm)<input id="hw-stage-x" type="number" step="0.001" value="${esc(fieldText(dxStart))}"></label>
            <label>y (mm)<input id="hw-stage-y" type="number" step="0.001" value="${esc(fieldText(dyStart))}"></label>
            <label>z (mm)<input id="hw-stage-z" type="number" step="0.001" value="${esc(fieldText(zStart))}"></label>
          </div>
          <span class="hint">Raw placement. Without a resolved pose the server records the
            translation verbatim and <b>no</b> clearance/legality verdict is claimed here: validate
            the staged case before trusting it.</span>
        </div>
        <label for="hw-stage-zlegacy">Legacy translation z</label>
        <div>
          <input id="hw-stage-zlegacy" type="number" step="0.1" min="-100" max="200" value="${esc(fieldText(zStart))}">
          <span class="muted" style="font-size:0.78rem">mm</span>
          <span class="hint">The pre-existing form: <code>0 0 z</code>. Keep it for byte-identical
            historical staging; it cannot express x or y.</span>
        </div>
        <label for="hw-stage-exp">Experiment id</label>
        <div>
          <input id="hw-stage-exp" type="text" autocomplete="off" spellcheck="false" value="${esc(opts.default_experiment_id || "")}">
          <span class="hint">Letters, digits, <code>_</code> <code>.</code> <code>-</code>; the stage job creates a new case under it.</span>
        </div>
        <label>Box overrides</label>
        <div>
          <div class="hw-field-grid">
            <label>Width (mm)<input data-box="width_mm" type="number" step="0.001" min="0.001" value="${esc(fieldText(width))}"></label>
            <label>Height (mm)<input data-box="height_mm" type="number" step="0.001" min="0.001" value="${esc(fieldText(height))}"></label>
            <label>Depth (mm)<input data-box="depth_mm" type="number" step="0.001" min="0.001" value="${esc(fieldText(depth))}"></label>
            <label>Wall (mm)<input data-box="wall_mm" type="number" step="0.001" min="0.001" value="${esc(fieldText(wall))}"></label>
            <label>Port area (cm²)<input data-box="port_area_cm2" type="number" step="0.001" min="0.001" value="${esc(fieldText(port))}"></label>
          </div>
          <span class="hint">Prefilled from ${prefill.source === "case" ? "the case" : "the picked row"}. An empty
            field keeps the provider default. Boundary Lab re-derives net volume and tuning.</span>
          ${net != null || tuning != null ? `<p class="hint" style="margin:4px 0 0">Recorded box:
            ${net != null ? `net ${esc(fieldText(net))} L` : ""}${net != null && tuning != null ? " · " : ""}${tuning != null ? `tuning ${esc(fieldText(tuning))} Hz` : ""}${port != null ? ` · port ${esc(fieldText(port))} cm²` : ""}.</p>` : ""}
        </div>
      </div>
      <h4>Resolved placement</h4>
      <div id="hw-stage-resolution" aria-live="polite" class="hint">— previewing…</div>
      <div id="hw-stage-packet"></div>
      <h4>Exact command</h4>
      <pre class="hw-verbatim mono" id="hw-stage-cmd" aria-live="polite">— previewing…</pre>
      <p class="hint">${esc(opts.clearance_note || "")}</p>
      ${notes.length ? `<details class="hw-refusal"><summary>Stage notes</summary>
        <ul class="hint" style="margin:6px 0 0;padding-left:1.2em">${notes.map(n => `<li>${esc(n)}</li>`).join("")}</ul>
      </details>` : ""}
      <div id="hw-stage-progress" aria-live="polite"></div>
    </form>`;
  ui.foot.innerHTML = `<span class="hint" role="status" id="hw-stage-msg">Previewing the exact command…</span>
    <span class="pill">CPU</span>
    <span class="muted" style="font-size:0.76rem">one system job at a time; a live CPU-lane holder refuses the launch</span>
    <button type="button" class="btn primary" id="hw-stage-run" disabled>Stage + validate</button>`;

  const form = ui.body.querySelector("#hw-stage-form");
  const result = ui.body.querySelector("#hw-stage-result");
  const cmd = ui.body.querySelector("#hw-stage-cmd");
  const resolutionEl = ui.body.querySelector("#hw-stage-resolution");
  const packetEl = ui.body.querySelector("#hw-stage-packet");
  const progress = ui.body.querySelector("#hw-stage-progress");
  const msg = ui.foot.querySelector("#hw-stage-msg");
  const runBtn = ui.foot.querySelector("#hw-stage-run");
  const meshSel = form.querySelector("#hw-stage-mesh");
  const groupSel = form.querySelector("#hw-stage-group");
  const modeSel = form.querySelector("#hw-stage-mode");
  const poseSel = form.querySelector("#hw-stage-pose");
  const poseWrap = form.querySelector("#hw-stage-pose-wrap");
  const poseDetail = form.querySelector("#hw-stage-pose-detail");
  const xInput = form.querySelector("#hw-stage-x");
  const yInput = form.querySelector("#hw-stage-y");
  const zInput = form.querySelector("#hw-stage-z");
  const legacyInput = form.querySelector("#hw-stage-zlegacy");
  const expInput = form.querySelector("#hw-stage-exp");
  const boxFields = [
    { key: "width_m", label: "Box width", scale: "mm", input: form.querySelector('[data-box="width_mm"]') },
    { key: "height_m", label: "Box height", scale: "mm", input: form.querySelector('[data-box="height_mm"]') },
    { key: "depth_m", label: "Box depth", scale: "mm", input: form.querySelector('[data-box="depth_mm"]') },
    { key: "wall_m", label: "Wall thickness", scale: "mm", input: form.querySelector('[data-box="wall_mm"]') },
    { key: "port_area_m2", label: "Port area", scale: "cm2", input: form.querySelector('[data-box="port_area_cm2"]') },
  ];

  const fillGroups = preferred => {
    const mesh = meshes.find(m => m.rel === meshSel.value) || meshes[0];
    const groups = Array.isArray(mesh.groups) ? mesh.groups : [];
    groupSel.innerHTML = groups.map(g => `<option value="${esc(g)}">${esc(g)}</option>`).join("");
    if (preferred && groups.includes(preferred)) groupSel.value = preferred;
    groupSel.disabled = !groups.length;
  };

  /** Only the poses resolved against the mesh currently chosen may be offered. */
  function fillPoses(preferredRel, preferredGeometryId) {
    const meshRel = meshSel.value;
    const usable = (poseCatalogue.poses || []).filter(
      p => Array.isArray(p.usable_for_meshes) && p.usable_for_meshes.includes(meshRel));
    poseSel.innerHTML = usable.length
      ? usable.map(p => {
        const t = Array.isArray(p.translation_mm)
          ? p.translation_mm.map(v => Number(v).toFixed(1)).join(", ") : "?";
        const gap = p.clearance_mm != null ? ` · ${Number(p.clearance_mm).toFixed(2)} mm` : "";
        return `<option value="${esc(p.rel)}">${esc(p.geometry_id)} · ${esc(p.layout || "layout?")} · `
          + `(${esc(t)}) mm${esc(gap)}</option>`;
      }).join("")
      : `<option value="">(no pose was resolved against this mesh)</option>`;
    if (preferredRel && usable.some(p => p.rel === preferredRel)) poseSel.value = preferredRel;
    else if (preferredGeometryId) {
      const hit = usable.find(p => String(p.geometry_id) === String(preferredGeometryId));
      if (hit) poseSel.value = hit.rel;
    }
    poseSel.disabled = !usable.length;
    if (modeSel.value === "pose" && !usable.length) modeSel.value = "explicit";
    syncMode();
    showPoseDetail();
    if (!usable.length) {
      const unusable = (poseCatalogue.poses || []).length;
      poseDetail.innerHTML = unusable
        ? `${unusable} stored pose(s) exist but none was resolved against `
          + `<code>${esc(meshRel)}</code>; a pose is never re-used on another mesh. `
          + `Pick the mesh it was resolved against, or use explicit x/y/z and validate the case.`
        : `No resolved pose is stored. Explicit x/y/z still stages, but without a legality or `
          + `clearance verdict of its own — validate the case afterwards.`;
    }
  }

  function showPoseDetail() {
    const pose = (poseCatalogue.poses || []).find(p => p.rel === poseSel.value);
    if (!pose) return;
    const frame = pose.driver_frame || {};
    const rows = [
      ["geometry id", pose.geometry_id],
      ["layout", pose.layout],
      ["legal", pose.legal ? "yes (recorded)" : "NO — recorded as illegal"],
      ["translation", Array.isArray(pose.translation_mm)
        ? pose.translation_mm.map(v => Number(v).toFixed(3)).join(", ") + " mm" : "—"],
      ["clearance achieved (≥)", pose.clearance_achieved_mm == null ? "not recorded"
        : `${Number(pose.clearance_achieved_mm).toFixed(3)} mm`],
      ["clearance required floor", pose.clearance_floor_mm == null ? "—"
        : `${Number(pose.clearance_floor_mm).toFixed(3)} mm`],
      ["clearance status", pose.clearance_status || "—"],
      ["support", pose.support || "—"],
      ["cabinet", Array.isArray(pose.cabinet_dims_mm)
        ? pose.cabinet_dims_mm.map(v => Number(v).toFixed(0)).join(" × ") + " mm" : "—"],
      ["driver frame", frame.frame_od_mm == null ? "—"
        : `${Number(frame.frame_od_mm).toFixed(1)} mm OD, centre y ${Number(frame.center_y_mm || 0).toFixed(1)} mm`],
    ];
    poseDetail.innerHTML = `<table class="hwd-table"><tbody>${rows.map(
      ([k, v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join("")}</tbody></table>
      <p class="hint" style="margin:6px 0 0">Legality and clearance are the pose's own recorded
        computation for this mesh and cabinet; the stage still re-validates them.</p>`;
  }

  function syncMode() {
    const mode = modeSel.value;
    poseWrap.hidden = mode !== "pose";
    for (const el of [xInput, yInput, zInput]) el.disabled = mode !== "explicit";
    legacyInput.disabled = mode !== "legacy";
  }

  fillGroups(prefill.sourceGroup || (firstMesh.groups || [])[0] || "");
  if (prefill.poseRel) modeSel.value = "pose";
  fillPoses(prefill.poseRel || null, prefill.poseGeometryId || null);
  if (prefill.layoutNote) {
    packetEl.innerHTML = `<div class="alert info" role="note">${esc(prefill.layoutNote)}</div>`;
  }

  meshSel.addEventListener("change", () => {
    fillPoses(null, prefill.poseGeometryId || null);
  });
  modeSel.addEventListener("change", () => syncMode());
  poseSel.addEventListener("change", () => showPoseDetail());

  const setMsg = text => { if (msg) msg.textContent = text; };
  const buildArgs = () => {
    const mesh = meshSel.value;
    const group = groupSel.value;
    if (!mesh || !group) return { error: "Choose a horn mesh and one of its source groups." };
    const experiment = expInput.value.trim();
    if (!/^[A-Za-z0-9][A-Za-z0-9_.-]{0,120}$/.test(experiment)) {
      return { error: "Experiment id: letters, digits, _ . - (max 121 chars), starting with a letter or digit." };
    }
    const mode = modeSel.value;
    const args = { horn_mesh: mesh, source_group: group, experiment_id: experiment };
    if (mode === "pose") {
      if (!poseSel.value) return { error: "No resolved pose is available for this mesh." };
      args.pose = poseSel.value;
    } else if (mode === "explicit") {
      const triple = [xInput, yInput, zInput].map(el => Number(el.value));
      if (triple.some(v => !isFinite(v))) {
        return { error: "Explicit x, y and z must each be a number (mm)." };
      }
      args.dx_mm = triple[0]; args.dy_mm = triple[1]; args.dz_mm = triple[2];
    } else {
      const z = Number(legacyInput.value);
      if (!isFinite(z) || z < -100 || z > 200) {
        return { error: "Legacy translation z must be a number between -100 and 200 mm." };
      }
      args.translation_z_mm = z;
    }
    const overrides = {};
    for (const field of boxFields) {
      const raw = field.input.value.trim();
      if (raw === "") continue;                         // empty keeps the provider default
      const n = Number(raw);
      if (!isFinite(n) || n <= 0) return { error: `${field.label} must be a positive number.` };
      const value = field.scale === "cm2" ? n / 10000 : n / 1000;
      overrides[field.key] = Math.round(value * 1e9) / 1e9;   // clean mm/m round-trip in the argv
    }
    if (Object.keys(overrides).length) args.overrides = overrides;
    return { args };
  };

  let timer = null;
  let seq = 0;
  let running = false;
  let lastJob = null;
  const schedule = (delay = 220) => {
    if (timer) clearTimeout(timer);
    timer = setTimeout(refreshPreview, delay);
  };

  async function refreshPreview() {
    const my = ++seq;
    const built = buildArgs();
    if (built.error) {
      cmd.textContent = "— " + built.error;
      cmd.classList.add("muted");
      resolutionEl.textContent = "— nothing to resolve yet";
      setMsg(built.error);
      runBtn.disabled = true;
      lastJob = null;
      return;
    }
    const job = { kind: "hw-stage", args: built.args };
    let r;
    let placement;
    try {
      [r, placement] = await Promise.all([
        postJson("/api/preview", job),
        postJson("/api/hw/stage-preview", built.args),
      ]);
    } catch (e) {
      if (my !== seq || !ui.dlg.isConnected) return;
      cmd.textContent = "— " + e.message;
      cmd.classList.add("muted");
      resolutionEl.textContent = "— " + e.message;
      setMsg("Preview failed: " + e.message);
      runBtn.disabled = true;
      lastJob = null;
      return;
    }
    if (my !== seq || !ui.dlg.isConnected) return;
    const bad = r.error || !r.command;
    const poseBad = placement && placement.error;
    cmd.textContent = bad ? "— " + (r.error || "the server returned no command") : r.command;
    cmd.classList.toggle("muted", !!bad);

    if (poseBad) {
      resolutionEl.innerHTML = `<span class="pill bad">placement refused</span> ${esc(placement.error)}`;
    } else if (placement && Array.isArray(placement.translation_mm)) {
      const source = placement.translation_source === "pose"
        ? `<span class="pill good">resolved pose</span>`
        : placement.translation_source === "explicit"
          ? `<span class="pill warn">explicit x/y/z — no pose verdict</span>`
          : `<span class="pill warn">legacy z only — x = y = 0</span>`;
      const t = placement.translation_mm.map(v => Number(v).toFixed(3)).join(", ");
      const known = (poseCatalogue.poses || []).find(p => p.rel === poseSel.value) || {};
      const extra = placement.translation_source === "pose"
        ? ` · pose <code>${esc(placement.pose_path || "")}</code>`
          + ` · geometry ${esc(known.geometry_id || "?")}`
          + ` · legal ${known.legal ? "yes" : "NO"}`
          + `${known.clearance_mm != null ? ` · clearance ${Number(known.clearance_mm).toFixed(3)} mm` : ""}`
          + `${known.support ? ` · support ${esc(known.support)}` : ""}`
        : "";
      resolutionEl.innerHTML = `${source} translation (${esc(t)}) mm${extra}${
        placement.legacy_translation_ignored
          ? ` · <b>the legacy z value is ignored beside a pose</b>` : ""}`;
    } else {
      resolutionEl.textContent = "— the server returned no placement detail";
    }

    runBtn.disabled = !!bad || !!poseBad || running;
    runBtn.title = (bad ? (r.error || "") : (poseBad ? placement.error : "")) ||
      "Stage + validate with the previewed command";
    lastJob = (bad || poseBad) ? null : job;
    setMsg(bad || poseBad
      ? "Fix the form: " + (r.error || placement.error || "no command")
      : "Ready. The server validated this exact command and placement.");
  }

  /** Identify the new case by diffing the experiment's cases before and after the job. */
  async function findNewCase(experiment, before) {
    let data;
    try { data = await api("/api/hw/cases"); } catch { return null; }
    const rows = (data && Array.isArray(data.cases) ? data.cases : [])
      .filter(c => c.experiment === experiment && (!before || !before.has(c.key)))
      .sort((a, b) => String(b.key).localeCompare(String(a.key)));
    return rows[0] || null;
  }

  async function showStageResult(job, experiment, before) {
    const row = await findNewCase(experiment, before);
    if (!ui.dlg.isConnected) return;
    progress.innerHTML = "";
    if (!row) {
      result.innerHTML = `<div class="alert warn" role="status"><b>The job finished, but no new case was
        found under <code>${esc(experiment)}</code>.</b> It may have failed before writing a case.
        <details class="hw-refusal" style="margin-top:6px"><summary>Last log lines</summary>
          <pre class="log-tail" style="max-height:180px">${esc((job.log_tail || []).slice(-20).join("\n") || "(no log lines recorded)")}</pre>
        </details></div>`;
      result.scrollIntoView({ block: "nearest" });
      return;
    }
    let caseData = null;
    try { caseData = await api("/api/hw/case/" + encKey(row.key)); } catch { /* shown as no verdict */ }
    if (!ui.dlg.isConnected) return;
    const r = (caseData && caseData.row) || row;
    const cl = r.clearance || {};
    const tokens = Array.isArray(r.tokens) ? r.tokens : [];
    const violation = tokens.find(t => String(t).startsWith("BODY_CLEARANCE_VIOLATION"));
    const unproven = tokens.find(t => String(t).startsWith("BODY_CLEARANCE_UNPROVEN"));
    const gap = cl.aabb_gap_m != null ? ` · gap ${num(cl.aabb_gap_m * 1000, 1)} mm` : "";
    let verdict;
    if (cl.status === "PASS") {
      verdict = `<span class="pill good">clearance PASS</span><span class="muted">${esc(gap)}</span>`;
    } else if (violation) {
      verdict = `<span class="pill bad">clearance violation</span><code style="white-space:normal;overflow-wrap:anywhere">${esc(violation)}</code>`;
    } else if (unproven) {
      verdict = `<span class="pill warn">clearance unproven</span><code style="white-space:normal;overflow-wrap:anywhere">${esc(unproven)}</code>`;
    } else {
      verdict = `<span class="pill warn">clearance not recorded</span>`;
    }
    const validate = caseData && caseData.validate
      ? `Boundary Lab validate: rc ${esc(caseData.validate.returncode)}, valid ${esc(caseData.validate.valid)}.`
      : "";
    result.innerHTML = `<div class="hw-result">
      <p style="margin:0 0 6px"><b>New case:</b> ${statePill(r)}
        <span class="mono" style="overflow-wrap:anywhere">${esc(row.key)}</span></p>
      <p class="hw-verdict">${verdict}</p>
      ${validate ? `<p class="muted" style="margin:4px 0">${esc(validate)}</p>` : ""}
      <div class="btn-row" style="margin-top:8px">
        <a class="btn primary" href="${caseHref(row.key)}">Open the new case →</a>
        <a class="btn" href="#/hw/cases">All cases</a>
      </div>
      <details class="hw-refusal" style="margin-top:6px"><summary>Job log (last 20 lines)</summary>
        <pre class="log-tail" style="max-height:160px">${esc((job.log_tail || []).slice(-20).join("\n") || "(no log lines recorded)")}</pre>
      </details>
    </div>`;
    result.scrollIntoView({ block: "nearest" });
    const link = result.querySelector("a.btn.primary");
    if (link) link.focus();
    setMsg("Staged. The clearance verdict is above.");
  }

  async function pollStage(id, experiment, before) {
    const t0 = Date.now();
    for (;;) {
      await sleep(1500);
      if (!ui.dlg.isConnected) return;                   // closing the dialog does not stop the job
      let job;
      try { job = await api("/api/job/" + encodeURIComponent(id)); } catch { continue; }
      const elapsed = Math.round((Date.now() - t0) / 1000);
      progress.innerHTML = `<div class="job-row">
        <div class="job-head"><div>
          <span class="job-title">hw-stage · <span class="mono">${esc(id)}</span></span>
          <span class="job-status-${esc(job.status || "done")}"> ${esc(job.status || "")} · ${elapsed} s</span>
        </div></div>
        ${Array.isArray(job.log_tail) && job.log_tail.length
          ? `<div class="log-tail" style="max-height:140px">${esc(job.log_tail.slice(-12).join("\n"))}</div>` : ""}
      </div>
      <p class="hint" style="margin:4px 0 0">Closing this dialog does not stop the job.</p>`;
      if (job.status === "running" || job.status === "queued") continue;
      running = false;
      runBtn.disabled = true;
      if (job.status !== "done") {
        progress.innerHTML = "";
        result.innerHTML = hwFailurePanel(job, "Staging failed");
        result.scrollIntoView({ block: "nearest" });
        setMsg("Staging failed — the refusal token and last log lines are above.");
        schedule(0);
        return;
      }
      await showStageResult(job, experiment, before);
      runBtn.disabled = false;                            // the form can stage another variant
      return;
    }
  }

  runBtn.addEventListener("click", async () => {
    if (running) return;
    const built = buildArgs();
    if (built.error) { setMsg(built.error); return; }
    const job = lastJob && lastJob.args ? lastJob : { kind: "hw-stage", args: built.args };
    running = true;
    runBtn.disabled = true;
    result.innerHTML = "";
    progress.innerHTML = "";
    setMsg("Starting the CPU stage job…");
    const experiment = job.args.experiment_id;
    let before = null;
    try {
      const data = await api("/api/hw/cases");
      before = new Set((data.cases || []).filter(c => c.experiment === experiment).map(c => c.key));
    } catch { /* the diff is optional; the newest case in the experiment is the fallback */ }
    if (!ui.dlg.isConnected) return;
    let res;
    try { res = await postJson("/api/jobs", job); }
    catch (e) {
      running = false;
      runBtn.disabled = false;
      result.innerHTML = errBanner(e.message);
      setMsg("Launch refused: " + e.message);
      schedule(0);
      return;
    }
    if (res.error) {
      running = false;
      runBtn.disabled = false;
      result.innerHTML = errBanner(res.error);
      setMsg("Launch refused: " + res.error);
      schedule(0);
      return;
    }
    await pollStage(res.id, experiment, before);
  });

  form.addEventListener("input", () => schedule());
  form.addEventListener("change", () => schedule(0));
  meshSel.addEventListener("change", () => { fillGroups(); schedule(0); });

  ui.focusFirst();
  refreshPreview();
}

/** P6 solve dialog. The request is inspectable and exportable; launching stays disabled because
 * owner decision 6 is open. The server's authorization state is shown, never overridden: the button
 * has no client-side enable path at all. */
export async function openHwSolveDialog(caseKey) {
  const ui = hwDialog({ title: "Solve in Boundary Lab", subtitle: caseKey ? `Case ${caseKey}` : "" });
  let presetsData, auth;
  try {
    [presetsData, auth] = await Promise.all([
      api("/api/hw/solve-presets"),
      api("/api/hw/authorization"),
    ]);
  } catch (e) {
    ui.body.innerHTML = errBanner(e.message);
    return;
  }
  if (!ui.dlg.isConnected) return;

  const presets = Array.isArray(presetsData.presets) ? presetsData.presets : [];
  const notes = Array.isArray(presetsData.notes) ? presetsData.notes : [];
  const reason = auth.reason || "needs owner approval for GUI-started Boundary Lab solves (decision 6)";
  const allowed = !!auth.allowed;

  const laneLine = (label, text) => text
    ? `<li><b>${esc(label)}</b>: <span class="pill warn">busy</span> ${esc(text)}</li>`
    : `<li><b>${esc(label)}</b>: <span class="pill good">free</span></li>`;

  ui.body.innerHTML = `<div class="stack" style="gap:12px">
    <div class="alert ${allowed ? "info" : "warn"}" role="note"><b>Solve is ${allowed ? "authorized" : "disabled"}.</b> ${esc(reason)}</div>
    <p class="hint" role="status">Nothing on this page starts a solve. It shows the exact request a
      launch would submit and lets you export it, so the work can be handed to an authorized
      operator or a CLI run without guessing.</p>
    <section>
      <h4>Intended task</h4>
      <label>Goal <select id="hw-mode" aria-label="Simulation task mode">
        ${[["diagnostic_smoke", "Diagnostic smoke (few points, not a design)"],
           ["crossover_development", "Crossover development (explicit XO, refine gaps)"],
           ["bass_alignment", "Bass alignment (LF model with overlap)"],
           ["wideband_verification", "Wideband installed verification (goal only)"]]
          .map(([v, l]) => `<option value="${v}">${esc(l)}</option>`).join("")}
      </select></label>
      <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:6px">
        <label>Band (Hz) <input id="hw-b-band" placeholder="400,2500" size="12"></label>
        <label>Exact XO (Hz) <input id="hw-b-xo" placeholder="800" size="7"></label>
        <label>Step (oct) <input id="hw-b-step" placeholder="0.0833" size="7"></label>
        <label>Mesh <input id="hw-b-mesh" placeholder="L0" size="6"></label>
        <label>Sources <input id="hw-b-sources" placeholder="vented/voltage,excitation:horn" size="26"></label>
      </div>
      <p class="hint" style="margin:6px 0 0">Optional fields. The backend uses only recorded data,
        reports missing mesh/source/frequency support and never starts a solve.</p>
    </section>
    <section>
      <h4>Preset</h4>
      <div class="hw-preset-list" role="radiogroup" aria-label="Solve preset">
        ${presets.map((p, i) => `<label class="hw-preset">
          <input type="radio" name="hw-solve-preset" value="${esc(p.id)}"${i === 0 ? " checked" : ""}>
          <span><b>${esc(p.label)}</b> <span class="mono muted">${esc(p.id)}</span><br>
            <span class="muted">${esc(p.estimate_text || "estimate unavailable")}</span><br>
            <small class="muted">${p.frequency_count == null ? "—" : esc(p.frequency_count)} frequencies${p.band_hz ? ` · ${esc(p.band_hz[0])}–${esc(p.band_hz[1])} Hz` : ""} · ${esc(p.frequencies_source || "")}</small></span>
        </label>`).join("") || `<p class="alert error" role="alert">The server returned no presets.</p>`}
      </div>
    </section>
    <section>
      <h4>Authorization</h4>
      <div class="hw-auth-state">
        ${allowed ? `<span class="pill good">authorized</span>` : `<span class="pill bad">not authorized</span>`}
        <ul class="hint" style="margin:6px 0 0;padding-left:1.2em">
          <li><code>${esc(auth.env_var || "HORNLAB_GUI_ALLOW_BL_SOLVE")}=1</code> is ${auth.env_set ? "set" : "not set"}.</li>
          <li>Owner decision 6 is ${auth.decision_recorded ? "recorded" : "not recorded"}${auth.decision_status ? ` (${esc(auth.decision_status)})` : ""}.</li>
          <li>The server repeats every check at launch; DOM state is not security.</li>
        </ul>
      </div>
    </section>
    <section>
      <h4>Exact request</h4>
      <div id="hw-solve-request" aria-live="polite"><p class="hint">Reading the request…</p></div>
    </section>
    <section>
      <label for="hw-solve-confirm" style="font-weight:600">Typed confirmation</label>
      <input id="hw-solve-confirm" type="text" autocomplete="off" spellcheck="false" placeholder="solve">
      <p class="hint" id="hw-solve-confirm-msg">Type <code>solve</code> to confirm. The button stays disabled until decision 6 is recorded.</p>
    </section>
    ${notes.length ? `<ul class="hint" style="margin:0;padding-left:1.2em">${notes.map(n => `<li>${esc(n)}</li>`).join("")}</ul>` : ""}
  </div>`;
  ui.foot.innerHTML = `<span class="hint" role="status">${allowed ? "Authorized on the server; no GUI override exists." : "Solve is unavailable until decision 6 is recorded; this button has no override."}</span>
    <button type="button" class="btn primary" id="hw-solve-run" disabled aria-disabled="true" data-locked="decision-6" title="${esc(reason)}">Solve</button>`;

  const host = ui.body.querySelector("#hw-solve-request");
  let latest = null;

  function builderHtml(data) {
    const cov = data.coverage || {}, req = data.request || {};
    const freqs = Array.isArray(req.frequencies_hz) ? req.frequencies_hz : [];
    const missing = Array.isArray(cov.missing_frequencies) ? cov.missing_frequencies : [];
    const warnings = Array.isArray(data.warnings) ? data.warnings : [];
    const json = JSON.stringify(req, null, 2);
    return `<div class="stack" style="gap:8px">
      <div class="tbl-wrap"><table class="hwd-table"><tbody>
        <tr><td>task mode</td><td><code>${esc(data.mode)}</code></td></tr>
        <tr><td>requested frequencies</td><td>${esc(cov.requested_frequencies ?? freqs.length)}
          ${freqs.length ? `· ${num(freqs[0], 1)}–${num(freqs[freqs.length - 1], 1)} Hz` : ""}</td></tr>
        <tr><td>supported / missing</td><td>${esc(cov.supported_frequencies ?? "—")} /
          <span class="${missing.length ? "warn-text" : ""}">${esc(missing.length)} missing</span></td></tr>
        <tr><td>excitations</td><td>${esc((req.excitation_port_ids || []).length)}</td></tr>
        <tr><td>backend / time budget</td><td>${esc(req.backend || "not specified")} ·
          ${esc(req.time_budget_s == null ? "no budget declared" : req.time_budget_s + " s")}</td></tr>
        <tr><td>estimate</td><td>${esc(data.estimate_text || "estimate unavailable")}</td></tr>
      </tbody></table></div>
      ${missing.length ? `<details class="hw-refusal"><summary>${missing.length} unsupported frequency points</summary>
        <p class="mono hw-wrap" style="margin:6px 0 0">${missing.map(f => num(f, 1)).join(", ")}</p></details>` : ""}
      ${warnings.length ? `<ul class="hint" style="margin:0;padding-left:1.2em">${warnings.map(w => `<li>${esc(w)}</li>`).join("")}</ul>` : ""}
      <div class="btn-row" style="flex-wrap:wrap">
        <button type="button" class="btn btn-sm" id="hw-build-copy">Copy request JSON</button>
        <button type="button" class="btn btn-sm" id="hw-build-download">Export request</button>
        <span class="hint" role="status" id="hw-build-msg"></span>
      </div>
      <details class="hw-refusal"><summary>Request overlay JSON</summary>
        <pre class="hw-verbatim mono" style="max-height:220px">${esc(json)}</pre></details>
      <p class="hint">Submit stays locked until typed, case-specific owner authorization is recorded
        and rechecked by the server. Export is always available.</p>
    </div>`;
  }

  let builderSeq = 0;
  async function loadBuilder() {
    const seq = ++builderSeq;                 // ignore a slower older request (debounce stale results)
    const modeSel = ui.body.querySelector("#hw-mode");
    const mode = modeSel ? modeSel.value : "diagnostic_smoke";
    const val = id => (ui.body.querySelector(id)?.value || "").trim();
    const qs = new URLSearchParams({ mode });
    if (val("#hw-b-band")) qs.set("band", val("#hw-b-band"));
    if (val("#hw-b-xo")) qs.set("xo", val("#hw-b-xo"));
    if (val("#hw-b-step")) qs.set("step", val("#hw-b-step"));
    if (val("#hw-b-mesh")) qs.set("mesh_level", val("#hw-b-mesh"));
    if (val("#hw-b-sources")) qs.set("sources", val("#hw-b-sources"));
    if (caseKey) qs.set("case", caseKey);
    host.innerHTML = `<p class="hint" role="status">Building an explicit request…</p>`;
    let data;
    try { data = await api("/api/hw/request-builder?" + qs.toString()); }
    catch (e) { if (seq === builderSeq) host.innerHTML = errBanner(e.message); return; }
    if (seq !== builderSeq || !ui.dlg.isConnected) return;
    host.innerHTML = builderHtml(data);
    const req = data.request || {};
    host.querySelector("#hw-build-copy")?.addEventListener("click", async () => {
      const msg = host.querySelector("#hw-build-msg");
      try { await navigator.clipboard.writeText(JSON.stringify(req, null, 2)); msg.textContent = "Copied."; }
      catch { msg.textContent = "Clipboard blocked; select the JSON above instead."; }
    });
    host.querySelector("#hw-build-download")?.addEventListener("click", () => {
      const blob = new Blob([JSON.stringify(req, null, 2) + "\n"], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = `${data.mode || "system"}_request.json`;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 2000);
    });
  }

  function requestHtml(data) {
    const freqs = Array.isArray(data.frequencies_hz) ? data.frequencies_hz : [];
    const ports = Array.isArray(data.excitation_port_ids) ? data.excitation_port_ids : [];
    const obs = Array.isArray(data.observations) ? data.observations : [];
    const lanes = data.lanes || {};
    const json = JSON.stringify(data.request || {}, null, 2);
    return `<div class="stack" style="gap:8px">
      <div class="tbl-wrap"><table class="hwd-table"><tbody>
        <tr><td>preset</td><td><code>${esc(data.preset)}</code></td></tr>
        <tr><td>case</td><td class="hw-wrap"><code>${esc(data.case || "(no case selected)")}</code></td></tr>
        <tr><td>case manifest sha256</td><td><code>${esc((data.case_manifest_sha256 || "—").slice(0, 24))}…</code></td></tr>
        <tr><td>frequencies</td><td>${esc(data.frequency_count)} ${freqs.length
          ? `· ${num(freqs[0], 1)}–${num(freqs[freqs.length - 1], 1)} Hz` : ""}
          · <span class="muted">${esc(data.frequencies_source || "")}</span></td></tr>
        <tr><td>excitations</td><td>${esc(data.excitation_count)}
          ${ports.length ? `· ${ports.map(p => `<code>${esc(p)}</code>`).join(" ")}` : ""}</td></tr>
        <tr><td>observations</td><td>${obs.length
          ? obs.map(o => `${esc(o.probe_id || "?")}${o.distance_m != null ? ` @ ${num(o.distance_m, 2)} m` : ""}`).join(" · ")
          : "no recorded probe set"}</td></tr>
        <tr><td>time estimate</td><td>${esc(data.estimate_text || "estimate unavailable")}</td></tr>
      </tbody></table></div>
      <h4 style="margin:2px 0 0">Lane occupancy</h4>
      <ul class="hint" style="margin:0;padding-left:1.2em">
        ${laneLine("GPU lane", lanes.gpu)}
        ${laneLine("CPU lane", lanes.cpu
          ? `${lanes.cpu.user || lanes.cpu.command || "a holder"} (pid ${lanes.cpu.pid}), `
            + `${lanes.cpu.alive ? "alive" : "stale"}`
          : null)}
      </ul>
      <details class="hw-refusal"><summary>Exact frequency list (${esc(data.frequency_count)})</summary>
        <p class="mono hw-wrap" style="margin:6px 0 0">${freqs.map(f => num(f, 1)).join(", ") || "—"}</p>
      </details>
      <details class="hw-refusal"><summary>Request overlay JSON</summary>
        <pre class="hw-verbatim mono" style="max-height:220px" id="hw-solve-json">${esc(json)}</pre>
      </details>
      <div class="btn-row" style="flex-wrap:wrap">
        <button type="button" class="btn btn-sm" id="hw-solve-copy">Copy the request JSON</button>
        <button type="button" class="btn btn-sm" id="hw-solve-download">Download ${esc(data.preset)}_request.json</button>
        <span class="hint" role="status" id="hw-solve-copy-msg"></span>
      </div>
      <p class="hint">Once a solve is authorized the job writes this overlay into the case directory
        as <code>${esc(data.preset)}_request.json</code>. The server never writes it.</p>
    </div>`;
  }

  async function loadRequest(preset) {
    ++builderSeq;
    host.innerHTML = `<p class="hint" role="status">Reading the request…</p>`;
    let data;
    try {
      const qs = new URLSearchParams({ preset });
      if (caseKey) qs.set("case", caseKey);
      data = await api("/api/hw/solve-request?" + qs.toString());
    } catch (e) {
      host.innerHTML = errBanner(e.message);
      latest = null;
      return;
    }
    if (!ui.dlg.isConnected) return;
    latest = data;
    host.innerHTML = requestHtml(data);
    host.querySelector("#hw-solve-copy")?.addEventListener("click", async () => {
      const text = JSON.stringify(data.request || {}, null, 2);
      const msg = host.querySelector("#hw-solve-copy-msg");
      try {
        await navigator.clipboard.writeText(text);
        if (msg) msg.textContent = "Copied.";
      } catch {
        if (msg) msg.textContent = "Clipboard blocked; select the JSON above instead.";
      }
    });
    host.querySelector("#hw-solve-download")?.addEventListener("click", () => {
      const blob = new Blob([JSON.stringify(data.request || {}, null, 2) + "\n"],
                            { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${data.preset}_request.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 2000);
    });
  }

  ui.body.querySelectorAll('input[name="hw-solve-preset"]').forEach(radio => {
    radio.addEventListener("change", () => {
      if (radio.checked) loadRequest(radio.value);
    });
  });
  ui.body.querySelector("#hw-mode")?.addEventListener("change", () => { loadBuilder(); });
  for (const id of ["#hw-b-band", "#hw-b-xo", "#hw-b-step", "#hw-b-mesh", "#hw-b-sources"]) {
    ui.body.querySelector(id)?.addEventListener("change", () => { loadBuilder(); });
  }

  const input = ui.body.querySelector("#hw-solve-confirm");
  const confirmMsg = ui.body.querySelector("#hw-solve-confirm-msg");
  input.addEventListener("input", () => {
    const ok = input.value.trim().toLowerCase() === "solve";
    confirmMsg.textContent = ok
      ? "Confirmation matches — solve remains disabled until owner decision 6 is recorded."
      : "Type solve exactly to confirm. The button stays disabled until decision 6 is recorded.";
  });

  ui.focusFirst();
  loadBuilder();   // default to the intended task; recorded presets stay available as an alternative
}

/** P6 validate: one click, one CPU job, then a fresh case read. */
export async function runHwValidate(root, key, button) {
  const host = root.querySelector("#hw-action-status") || root.querySelector(".stack");
  if (!host) return;
  const label = button.textContent;
  button.disabled = true;
  button.textContent = "Validating…";
  host.innerHTML = `<p class="hint" role="status">Starting Boundary Lab validate (CPU)…</p>`;
  let res;
  try { res = await postJson("/api/jobs", { kind: "hw-validate", args: { case: key } }); }
  catch (e) {
    host.innerHTML = errBanner(e.message);
    button.disabled = false;
    button.textContent = label;
    return;
  }
  if (res.error) {
    host.innerHTML = errBanner(res.error);
    button.disabled = false;
    button.textContent = label;
    return;
  }
  const t0 = Date.now();
  for (;;) {
    await sleep(1200);
    if (!root.isConnected) return;
    let job;
    try { job = await api("/api/job/" + encodeURIComponent(res.id)); } catch { continue; }
    const elapsed = Math.round((Date.now() - t0) / 1000);
    button.textContent = `Validating… ${elapsed} s`;
    host.innerHTML = `<div class="job-row">
      <div class="job-head"><div>
        <span class="job-title">hw-validate · <span class="mono">${esc(res.id)}</span></span>
        <span class="job-status-${esc(job.status || "done")}"> ${esc(job.status || "")}</span>
      </div></div>
      ${Array.isArray(job.log_tail) && job.log_tail.length
        ? `<div class="log-tail" style="max-height:140px">${esc(job.log_tail.slice(-12).join("\n"))}</div>` : ""}
    </div>`;
    if (job.status === "running" || job.status === "queued") continue;
    if (job.status === "done") {
      host.innerHTML = `<div class="alert info" role="status">Validate finished — refreshing the case…</div>`;
      await viewHwCase(root, key);
      return;
    }
    host.innerHTML = hwFailurePanel(job, "Validate failed");
    button.disabled = false;
    button.textContent = label;
    return;
  }
}

// ── Case detail ─────────────────────────────────────────────────────────────

// Main workbench navigation, matching the native run tab rail. Crossover and Compare are real
// routes (not in-page tabs) but live in the SAME rail so the selected design context is obvious.
const TABS = [["overview", "Overview"], ["geometry3d", "3D / Geometry"], ["response", "Response"],
  ["polars", "Directivity"]];

function tabHref(key, tab, probe, phase) {
  const p = new URLSearchParams();
  if (tab !== "overview") p.set("tab", tab);
  if (tab === "response") {
    if (probe) p.set("probe", probe);
    p.set("phase", phase === "unwrapped" ? "unwrapped" : "wrapped");
  }
  const q = p.toString();
  return caseHref(key) + (q ? "?" + q : "");
}

const hashQuery = () => new URLSearchParams((location.hash.split("?")[1] || ""));

const PH_KEY = "hw.placeholders.open";
const phOpen = () => {
  try { const v = localStorage.getItem(PH_KEY); return v === null ? true : v === "1"; } catch { return true; }
};
const phRemember = open => { try { localStorage.setItem(PH_KEY, open ? "1" : "0"); } catch { /* storage blocked */ } };

/** Collapsible but loud (handoff §5.6): open on first visit, choice remembered per viewer. */
function placeholderBlock(items) {
  if (!items || !items.length) return "";
  const open = phOpen();
  const lis = items.map(p => {
    const term = termFor(p.token);
    return `<li><code title="${esc(term ? term.long : "")}">${esc(p.token)}</code> ${esc(p.text)}</li>`;
  }).join("");
  return `<details id="hw-placeholders"${open ? " open" : ""}>
    <summary aria-expanded="${open}"><span class="pill warn">Placeholders</span> <b>${items.length}</b> limitation${items.length === 1 ? "" : "s"}
      qualify every number on this page — <span id="hw-ph-hint">${open ? "hide the list" : "open for the list"}</span></summary>
    <div class="alert warn" role="note" style="margin:8px 0 0">
      <b>These placeholders qualify every number below.</b>
      <ul style="margin:6px 0 0 18px;padding:0">${lis}</ul>
    </div>
  </details>`;
}

/** Recorded staging token, if any — kept verbatim wherever it is shown. */
const stageToken = r => (r.tokens || []).find(t => String(t).startsWith("STAGE_FAILED"));

/**
 * One reconciled status band above the KPIs (P1 fix): a solved case and a recorded staging
 * failure are both true facts and must not contradict each other in two red blocks. The error
 * itself is shown once, verbatim, inside <details>.
 */
function caseStatusBand(r, d) {
  const token = stageToken(r);
  const refusal = d.refusal;
  if (!token && !refusal) return "";
  const verbatim = token || `STAGE_FAILED[${(refusal && refusal.error_type) || "?"}]: ${(refusal && refusal.error) || ""}`;
  const validate = d.validate
    ? ` Boundary Lab validate: rc ${esc(d.validate.returncode)}, valid ${esc(d.validate.valid)}.` : "";
  const details = `<details class="hw-refusal"><summary>Recorded staging error — verbatim</summary><pre class="hw-verbatim mono">${esc(verbatim)}</pre></details>`;
  if (r.state === "solved" && r.solve) {
    return `<section class="alert info hw-status-band" role="status"><div>
      <b>Curves solved (${esc(r.solve.done)}/${esc(r.solve.total)}) from a separate run.</b>
      The staging step itself recorded a failure, so the project on disk is not a shippable stage.${validate}
      </div>${details}</section>`;
  }
  const runLine = r.solve
    ? "A run directory exists, but no complete solved run was produced for this case."
    : "No solved run was produced for this case.";
  return `<section class="alert error hw-status-band" role="alert"><div>
    <b>Staging failed${refusal && refusal.error_type ? ` (${esc(refusal.error_type)})` : ""}.</b>
    ${esc(runLine)}${validate}
    </div>${details}</section>`;
}

/** One plain line under the KPI strip when the run has no horn excitation (P1 fix). */
function channelNote(run) {
  if (!run || !run.excitations) return "";
  if (run.excitations.some(e => e.per_input === "normal_velocity_mps")) return "";
  return `<p class="muted hw-channel-note">horn channel: not in this run</p>`;
}

/**
 * The workflow ladder (WP GUI-3): one rung per real step, each either evidenced or explicitly
 * missing. No single green badge: a solved case with no calibration must look exactly like that.
 */
const HW_STEPS_STYLE_ID = "hw-steps-style";
const HW_STEPS_CSS = `
.hw-steps{list-style:none;margin:0;padding:0;display:grid;gap:6px}
.hw-step{display:grid;grid-template-columns:minmax(9rem,14rem) auto minmax(0,1fr);gap:8px;
  align-items:baseline;padding:6px 8px;border:1px solid var(--line,#2a2f3a);border-radius:8px}
.hw-step[data-state="not_recorded"]{opacity:.72}
.hw-step-name{font-weight:600}
.hw-step-detail{font-size:.82rem;opacity:.86;overflow-wrap:anywhere}
@media (max-width:640px){.hw-step{grid-template-columns:1fr;gap:3px}}
.hwp-table{width:100%;border-collapse:collapse;font-size:.86rem}
.hwp-table th{text-align:left;font-size:.72rem;text-transform:uppercase;letter-spacing:.04em;
  opacity:.7;padding:6px 8px;border-bottom:1px solid var(--line,#2a2f3a);white-space:nowrap}
.hwp-table td{padding:8px;border-bottom:1px solid var(--line,#2a2f3a);vertical-align:top}
.hwp-table tr:hover td{background:rgba(127,127,127,.06)}
.hwp-design{min-width:16rem}
.hwp-title{font-weight:650;line-height:1.25}
.hwp-sub{font-size:.76rem;opacity:.78;margin-top:2px;overflow-wrap:anywhere}
.hwp-variant{display:inline-block;padding:0 6px;border:1px solid var(--line,#2a2f3a);
  border-radius:999px;font-size:.72rem;opacity:.9}
.hwp-block{max-width:22rem;overflow-wrap:anywhere}
.hwp-actions{white-space:nowrap}
.hwp-actions .btn{margin:1px 0}
.hwp-search input{min-width:min(22rem,60vw)}
.hwp-design-cell{display:flex;gap:10px;align-items:flex-start}
.hwp-fig{flex:0 0 38px;width:38px;height:52px;border:1px solid var(--line,#2a2f3a);border-radius:4px;
  background:var(--surface,#fff)}
.hwp-star{color:#b8860b;font-size:1rem;line-height:1;margin-right:4px}
.hwp-fav-toggle[aria-pressed="true"]{border-color:#b8860b;color:#b8860b}
@media (max-width:900px){.hwp-table .hwp-block,.hwp-table th:nth-child(5){display:none}}
`;

function ensureHwStepsStyles() {
  if (document.getElementById(HW_STEPS_STYLE_ID)) return;
  const style = document.createElement("style");
  style.id = HW_STEPS_STYLE_ID;
  style.textContent = HW_STEPS_CSS;
  document.head.appendChild(style);
}

function ensureDesignStyles() {
  ensureHwStepsStyles();
}

function caseStepsHtml(data) {
  if (!data || !Array.isArray(data.steps) || !data.steps.length) return "";
  const statePill = state => state === "done"
    ? `<span class="pill good">done</span>`
    : state === "blocked"
      ? `<span class="pill bad">blocked</span>`
      : `<span class="pill warn">not recorded</span>`;
  const rows = data.steps.map(s => `<li class="hw-step" data-step="${esc(s.id)}" data-state="${esc(s.state)}">
      <span class="hw-step-name">${esc(s.label)}</span>
      ${statePill(s.state)}
      <span class="hw-step-detail">${esc(s.detail)}</span>
    </li>`).join("");
  const blockers = Array.isArray(data.blockers) ? data.blockers : [];
  ensureHwStepsStyles();
  return `<section class="card stack" style="gap:8px" id="hw-case-steps">
    <div class="fig-head"><h3 style="margin:0;font-size:1rem">Workflow</h3>
      <span class="pill">furthest: ${esc(data.furthest || "none")}</span>
      ${blockers.length ? `<span class="pill warn">${blockers.length} blocker${blockers.length === 1 ? "" : "s"}</span>` : ""}</div>
    <ol class="hw-steps">${rows}</ol>
    ${blockers.length ? `<details class="hw-refusal"><summary>What is blocking the next step</summary>
      <ul class="hint" style="margin:6px 0 0;padding-left:1.2em">${blockers.map(b => `<li>${esc(b)}</li>`).join("")}</ul>
    </details>` : ""}
  </section>`;
}

  function packetHtml(packet) {
    if (!packet) return "";
    if (packet.error) {
      return `<div class="alert warn" role="note">Packet join unavailable:
        ${esc(packet.error)}</div>`;
    }
    const driver = packet.driver || {};
    const cab = packet.cabinet || {};
    return `<section class="card stack" style="gap:8px" id="hw-case-packet">
      <div class="fig-head"><h3 style="margin:0;font-size:1rem">Candidate packet</h3>
        <span class="pill good">joined</span>
        <span class="pill">${esc(packet.plan_id || "?")}</span></div>
      <p class="hint" role="status">This case came from the packet below, joined on the exact pose
        geometry id, driver diameter and port area it recorded — not on a similar name.</p>
      <div class="tbl-wrap"><table class="hwd-table"><tbody>
        <tr><td>plan id</td><td><code>${esc(packet.plan_id)}</code></td></tr>
        <tr><td>candidate id</td><td><code>${esc(packet.candidate_id)}</code></td></tr>
        <tr><td>asset id</td><td><code>${esc(packet.asset_id)}</code> · design
          <code>${esc(packet.horn_design_hash)}</code></td></tr>
        <tr><td>horn physical solve</td><td><code>${esc(packet.horn_physical_solve_id)}</code></td></tr>
        <tr><td>spec id</td><td><code>${esc(packet.spec_id)}</code></td></tr>
        <tr><td>horn mesh</td><td class="hw-wrap">${esc(packet.mesh_rel || "not allow-listed")}
          · sha <code>${esc(String(packet.horn_mesh_sha256 || "").slice(0, 16))}…</code>
          · group <code>${esc(packet.source_group)}</code></td></tr>
        <tr><td>driver</td><td class="hw-wrap">${esc(driver.driver_yaml || "?")}
          · model ${esc(driver.model_fidelity || "?")}
          · Sd ${esc(driver.sd_cm2 == null ? "?" : driver.sd_cm2)} cm²
          · frame ${esc(driver.frame_od_mm == null ? "?" : driver.frame_od_mm)} mm
          ${driver.area_equivalent ? "· <b>area-equivalent cone, not CAD</b>" : ""}</td></tr>
        <tr><td>cabinet</td><td>${cab.external_width_mm == null ? "—"
          : `${esc(cab.external_width_mm)} × ${esc(cab.external_height_mm)} × ${esc(cab.external_depth_mm)} mm
             · ${esc(cab.net_volume_l)} L net · port ${esc(cab.port_length_mm)} mm`}</td></tr>
        <tr><td>pose geometry</td><td><code>${esc(packet.pose_geometry_id)}</code></td></tr>
        <tr><td>packet file</td><td class="mono hw-wrap">${esc(packet.file)}</td></tr>
      </tbody></table></div>
      ${(packet.blockers || []).length ? `<details class="hw-refusal"><summary>Packet limitations</summary>
        <ul class="hint" style="margin:6px 0 0;padding-left:1.2em">${packet.blockers.map(b => `<li>${esc(b)}</li>`).join("")}</ul>
      </details>` : ""}
    </section>`;
  }

/**
 * One line that says what the numbers on this page *are*: raw mixed-basis curves, or a scenario
 * conditional on an assumed transfer. Never a measurement, never absolute SPL.
 */
function scenarioBanner(scenario) {
  if (!scenario) return "";
  const raw = scenario.key === "raw";
  return `<section class="alert ${raw ? "warn" : "info"} hw-scenario" role="note">
    <b>${esc(scenario.label)}.</b> ${esc(scenario.note || "")}${
      raw ? "" : ` The result is conditional on that record; it is not a measurement and its level is
        not an absolute SPL.`}
    <span class="muted"> · ${esc(scenario.quality || "no record")}</span>
  </section>`;
}

export async function viewHwCase(root, key) {
  skel(root, "Loading case");
  let d;
  // Case and workflow ladder are independent; start both before awaiting either. The ladder is the
  // slower read (it joins studies and calibration), so serialising them made first paint wait twice.
  const caseReq = api("/api/hw/case/" + encKey(key));
  const stepsReq = api("/api/hw/steps?case=" + encodeURIComponent(key)).catch(() => null);
  try { d = await caseReq; }
  catch (e) { busyDone(root); root.innerHTML = `<p><a href="#/hw/cases">← All cases</a></p>` + errBanner(e.message); return; }
  const steps = await stepsReq;
  busyDone(root);
  const r = d.row;
  const run = d.run && !d.run.error ? d.run : null;
  const q = hashQuery();
  const tab = TABS.some(([k]) => k === q.get("tab")) ? q.get("tab") : "overview";
  const probe = q.get("probe");
  let phaseMode = q.get("phase") === "unwrapped" ? "unwrapped" : "wrapped";
  let probeMode = probe;
  const design = steps && steps.design ? steps.design : null;
  const scenario = steps && steps.scenario ? steps.scenario : null;
  const title = design
    ? design.title
    : `${r.ref && r.ref !== "-" ? r.ref + " · " : ""}${r.gate || r.experiment}`;

  const pills = [
    statePill(r), fidelityBadge(r.fidelity, r.status),
    roleBadge("motor", r.motor), roleBadge("shape", r.transducer_shape),
    design ? `<span class="pill">${esc(design.variant)}</span>` : "",
    scenario ? `<span class="pill ${scenario.key === "raw" ? "warn" : "good"}"
      title="${esc(scenario.note || "")}">${esc(scenario.label)}</span>` : "",
    r.horn ? clearancePill(r.clearance) : "",
    r.integrity !== "ok" ? `<span class="pill bad" title="${esc(r.integrity)}">manifest ${esc(r.integrity.split(":")[0])}</span>` : "",
    r.kind ? `<span class="pill">${esc(r.kind)}</span>` : `<span class="pill warn">no manifest</span>`,
  ].filter(Boolean).join(" ");

  // Tokens other than STAGE_FAILED (shown once inside the status band) keep their verbatim
  // chip + plain-English gloss; clearance has its own pill already.
  const otherTokens = (r.tokens || []).filter(t => !isClearanceToken(t) && !String(t).startsWith("STAGE_FAILED"));

  root.innerHTML = `<div class="stack" style="gap:14px">
    ${pageHead({
      eyebrow: `Horn + woofer · Case · ${r.experiment}`,
      title, id: r.key, pills,
      story: "Story step 7 · Read the results — geometry, per-channel curves, polars and provenance.",
      storyTitle: "The woofer (Pa per 2.83 V) and the horn (Pa per 1 m/s) are never summed: no channel-calibration policy exists yet (risk R1).",
    })}
    <div class="run-toolbar">
      <nav class="run-tabs" aria-label="Views of this case">
        ${TABS.map(([k, l]) => `<a class="run-tab-link" data-tab="${k}" href="${tabHref(key, k, probe, phaseMode)}"${k === tab ? ' aria-current="page"' : ""}>${esc(l)}</a>`).join("")}
        <a class="run-tab-link" href="${caseHref(r.key)}/crossover"
          title="Crossover workbench: raw channels, then an explicit scenario">Crossover</a>
        <a class="run-tab-link" href="#/hw/compare?a=${encodeURIComponent(r.key)}${r.pair_with ? `&b=${encodeURIComponent(r.pair_with)}` : ""}"
          title="Compare this case with another solved case (per probe, per excitation; never summed)">Compare</a>
      </nav>
      <div class="run-actions" style="flex-wrap:wrap">
        <button class="btn btn-sm" type="button" data-hw-stage
          title="Edit the physical design as a new draft variant">Edit design / Stage variant…</button>
        ${r.state === "staged" ? `<button class="btn btn-sm" type="button" data-hw-validate
          title="Run Boundary Lab's own validate on this staged case (CPU, seconds)">Validate</button>` : ""}
        ${(r.state === "staged" || r.state === "solved") ? `<button class="btn btn-sm" type="button" data-hw-solve
          title="Prepare a simulation request; running stays locked until typed owner authorization">Prepare simulation…</button>` : ""}
        <a class="btn btn-sm" href="#/hw/cases">← All cases</a>
      </div>
    </div>
    <div id="hw-action-status" class="stack" style="gap:8px" aria-live="polite"></div>
    ${d.run && d.run.error ? errBanner("Result reader refused: " + d.run.error) : ""}
    ${caseStatusBand(r, d)}
    ${scenarioBanner(scenario)}
    <div class="kpis hw-kpis-slim" id="hw-case-kpis"></div>
    ${channelNote(run)}
    ${otherTokens.length ? `<div class="pill-row" role="group" aria-label="Recorded tokens">${tokenChips(otherTokens)}</div>` : ""}
    <div id="hw-tab-body"></div>
    <details class="hw-provenance" id="hw-provenance">
      <summary aria-expanded="false"><span class="pill">Details</span> workflow, exact ids and limitations
        ${((steps && steps.blockers) || []).length ? `<span class="pill warn">${(steps.blockers || []).length} blocker(s)</span>` : ""}
        ${(d.placeholders || []).length ? `<span class="pill warn">${d.placeholders.length} limitations</span>` : ""}
        <span class="muted">— open for provenance; nothing here hides a blocker</span></summary>
      ${caseStepsHtml(steps)}
      ${packetHtml(steps && steps.packet)}
      ${r.note ? `<div class="alert warn" role="note">${esc(r.note)}</div>` : ""}
      ${placeholderBlock(d.placeholders)}
    </details>
  </div>`;

  root.querySelector("#hw-case-kpis").innerHTML = caseKpis(r, run);
  if (run) fillCaseLevels(root.querySelector("#hw-case-kpis"), key, run, probe);

  // P6 actions (CPU jobs). The dialogs are URL-independent; a hash change closes them.
  const stageCaseBtn = root.querySelector("[data-hw-stage]");
  if (stageCaseBtn) stageCaseBtn.addEventListener("click", () => openHwStageDialog({
    source: "case",
    caseKey: r.key,
    box: r.box || null,
    dzMm: r.horn && Array.isArray(r.horn.translation_mm) ? r.horn.translation_mm[2] : null,
    dxMm: r.horn && Array.isArray(r.horn.translation_mm) ? r.horn.translation_mm[0] : null,
    dyMm: r.horn && Array.isArray(r.horn.translation_mm) ? r.horn.translation_mm[1] : null,
    poseGeometryId: steps && steps.pose ? steps.pose.geometry_id || null : null,
    sourceGroup: steps ? steps.source_group || null : null,
    designHash: r.horn && r.horn.mesh ? (String(r.horn.mesh).match(/([0-9a-f]{8,})$/) || [])[1] : "",
    layoutNote: steps && steps.pose
      ? `This case's own placement is ${steps.pose.layout || "an unnamed layout"} at `
        + `(${(steps.pose.translation_mm || []).map(v => Number(v).toFixed(1)).join(", ")}) mm, `
        + `geometry ${steps.pose.geometry_id}. A variant is a NEW case with its own plan identity.`
      : "This case records no resolved pose, so its placement is a legacy translation only.",
  }));
  const validateBtn = root.querySelector("[data-hw-validate]");
  if (validateBtn) validateBtn.addEventListener("click", () => runHwValidate(root, r.key, validateBtn));
  const solveBtn = root.querySelector("[data-hw-solve]");
  if (solveBtn) solveBtn.addEventListener("click", () => openHwSolveDialog(r.key));

  const ph = root.querySelector("#hw-placeholders");
  if (ph) ph.addEventListener("toggle", () => {
    phRemember(ph.open);
    ph.querySelector("summary")?.setAttribute("aria-expanded", String(ph.open));
    const hint = ph.querySelector("#hw-ph-hint");
    if (hint) hint.textContent = ph.open ? "hide the list" : "open for the list";
  });

  const body = root.querySelector("#hw-tab-body");
  // Keep the URL and every tab link in step with the response-tab controls (probe + phase).
  const syncTabHrefs = () => root.querySelectorAll('nav.run-tabs a[data-tab]').forEach(a => {
    a.setAttribute("href", tabHref(key, a.dataset.tab, probeMode, phaseMode));
  });
  const syncResponseUrl = () => {
    const p = new URLSearchParams();
    p.set("tab", "response");
    if (probeMode) p.set("probe", probeMode);
    p.set("phase", phaseMode);
    history.replaceState(null, "", caseHref(key) + "?" + p.toString());
  };

  if (tab === "overview") {
    body.innerHTML = `<div class="stack" style="gap:18px">
      <section class="fig">
        <div class="fig-head"><h3>Geometry</h3></div>
        <div id="hw-geo"></div>
      </section>
      <div class="grid2" style="align-items:start">
        <section class="card"><h3>Box and horn</h3>${boxTable(r, d)}</section>
        <section class="card"><h3>Related</h3>${relatedBlock(r)}
          <p class="muted" style="font-size:0.8rem;margin-top:6px">Fidelity, motor and transducer shape are
            declared in <code>docs/research/system_woofer_2026-11-18/cases.d/</code> (registry v2); a case
            missing from it shows UNDECLARED. Nothing on this page infers them.</p>
        </section>
      </div>
    </div>`;
    drawGeometry(body.querySelector("#hw-geo"), d.geometry, r);
    wireScrollHints(root);
  } else if (tab === "geometry3d") {
    body.innerHTML = `<section class="card" id="hw-geo3d">
      <div class="fig-head"><h3>Geometry 3D</h3></div>
      <div id="hw-geo3d-host" data-v3d></div>
    </section>`;
    // Lazy: three.js and both mesh payloads are fetched only on this tab. The returned dispose is
    // also installed on the [data-v3d] host, which app.js's route() sweep calls before it replaces
    // the view, so a tab switch or route change frees the renderer, geometries and rAF loop.
    await mountHw3D(body.querySelector("#hw-geo3d-host"), key, {
      caseData: d,
      drawGeometry: el => drawGeometry(el, d.geometry, r),
    });
    wireScrollHints(root);
  } else if (tab === "response") {
    const runResponse = run || d.control_run;
    body.innerHTML = `<section class="card" id="hw-bases"><h3>${tip("per_input_ref", "Per-channel response")}</h3></section>`;
    if (!runResponse) {
      body.querySelector("#hw-bases").insertAdjacentHTML("beforeend", notSolvedHtml(r, d));
    } else {
      if (!run && d.control_run) {
        const wide = (d.controls && d.controls.valid && d.controls.valid.wide) || {};
        body.querySelector("#hw-bases").insertAdjacentHTML("beforeend",
          `<p class="alert info" role="note">Staged-only case: plotting its declared wide solve
            <code>${esc(wide.key || "")}</code>. The case itself has no run.</p>`);
      }
      await drawBases(body.querySelector("#hw-bases"), key, runResponse, d.observation_caption, probe, phaseMode,
        id => { probeMode = id; syncTabHrefs(); syncResponseUrl(); },
        mode => { phaseMode = mode; syncTabHrefs(); syncResponseUrl(); });
    }
    wireScrollHints(root);
  } else if (tab === "polars") {
    body.innerHTML = `<section class="card" id="hw-polars"><h3>${tip("polar", "Polar cuts")}</h3></section>`;
    if (!run) {
      body.querySelector("#hw-polars").insertAdjacentHTML("beforeend", notSolvedHtml(r, d));
    } else {
      await drawPolars(body.querySelector("#hw-polars"), key, run, d.observation_caption);
    }
    wireScrollHints(root);
  } else {
    body.innerHTML = `<section class="card"><h3>Provenance</h3>
      <p class="muted" style="font-size:0.82rem;max-width:76ch">Hashes are shown in full and in the record's
        own wording. Each has a Copy button; if the browser blocks the clipboard, the hash is placed in a
        selected field so it can be copied by hand.</p>
      <p class="hint" role="status" id="hw-copy-status" style="font-size:0.8rem;min-height:1.2em"></p>
      ${provenanceBlock(d)}</section>`;
    wireCopyButtons(body);
    wireScrollHints(root);
  }
}

/** What a not-yet-solved case can say, and the next action it needs (handoff §1.6, §5.7). */
function notSolvedHtml(r, d) {
  const text = r.state === "staged"
    ? "Staged and validated, not solved — this case has no per-channel data yet."
    : "No solved run in this case.";
  const validate = d && d.validate
    ? ` Boundary Lab validate: rc ${esc(d.validate.returncode)}, valid ${esc(d.validate.valid)}.`
    : "";
  return `<p class="muted">${esc(text)}</p>
    <p class="muted" style="font-size:0.82rem">Solve is the full simulation (CPU, about 2.5 minutes for 25
      frequencies on this machine) and needs an authorization record; owner decision 6 is still open.${validate}</p>`;
}

function relatedBlock(r) {
  const links = [];
  if (r.parent) links.push(`<a href="${caseHref(r.parent)}">Staged project ${brk(r.parent)}</a>`);
  if (r.pair_with) links.push(`<a href="${caseHref(r.pair_with)}">Paired case ${brk(r.pair_with)}</a>`);
  links.push(`<a href="#/hw/cases">All cases</a>`);
  return `<ul style="margin:6px 0 0 18px;padding:0">${links.map(l => `<li>${l}</li>`).join("")}</ul>`;
}

function caseKpis(r, run) {
  const out = [];
  if (run && run.frequencies_hz && run.frequencies_hz.length) {
    const exs = run.excitations || [];
    out.push(`<div class="kpi"><span>Frequencies</span><b>${esc(run.frequencies_hz.length)} freqs</b>
      <small class="muted" style="font-size:0.72rem">${esc(bandText(run.frequencies_hz))}</small></div>`);
    if (exs.some(e => e.per_input === "V_rms")) {
      out.push(`<div class="kpi" data-level="woofer"><span>${tip("per_input_ref", "On-axis woofer")}</span>
        <b>${MISSING}</b><small class="muted" style="font-size:0.72rem">loading…</small></div>`);
    }
    if (exs.some(e => e.per_input === "normal_velocity_mps")) {
      out.push(`<div class="kpi" data-level="horn"><span>${tip("per_input_ref", "On-axis horn")}</span>
        <b>${MISSING}</b><small class="muted" style="font-size:0.72rem">loading…</small></div>`);
    }
  } else {
    out.push(kpi(esc("State"), STATE_LABEL[r.state] || r.state,
      esc(r.validate_valid === true ? "Boundary Lab validate passed" : ""), STATE_PILL[r.state] || ""));
  }
  if (r.horn) {
    const c = r.clearance || {};
    const pass = c.status === "PASS" && c.aabb_gap_m != null;
    const value = pass ? `${num(c.aabb_gap_m * 1000, 1)} mm` : (c.status || "NOT_CHECKED");
    const src = c.source === "replay" ? "replayed by the GUI" : c.source === "manifest" ? "recorded at staging" : "";
    out.push(kpi(tip("clearance", "Gap"), value, esc(pass ? "bounding-box lower bound" : src),
      pass ? "good" : c.status && c.status !== "NOT_CHECKED" ? "bad" : ""));
  }
  const b = r.box;
  if (b) {
    // Same 0.1 mm precision as the Box table below (371.2 × 371.2 × 1078.8), never a second rounding.
    out.push(`<div class="kpi"><span>Box</span><b style="font-size:0.9rem">${esc(`${num(b.width_mm, 1)} × ${num(b.height_mm, 1)} × ${num(b.depth_mm, 1)}`)}</b>
      <small class="muted" style="font-size:0.72rem">mm W×H×D</small></div>`);
  }
  return out.join("");
}

/** The two channel levels at the sample nearest 1 kHz — a selected API sample, never an interpolation. */
async function fillCaseLevels(kpiEl, key, run, wantProbe) {
  const probes = run.domains.filter(x => x.kind === "point_probe");
  if (!probes.length) {
    kpiEl.querySelectorAll("[data-level]").forEach(cell => { cell.querySelector("small").textContent = "no point probe in this run"; });
    return;
  }
  const probe = probes.find(p => p.id === wantProbe) || probes[0];
  let b;
  try { b = await api(`/api/hw/basis/${encKey(key)}?domain=${encodeURIComponent(probe.id)}`); }
  catch {
    kpiEl.querySelectorAll("[data-level]").forEach(cell => { cell.querySelector("small").textContent = "level unavailable"; });
    return;
  }
  const f = b.frequencies_hz;
  if (!f || !f.length) return;
  let i = 0;
  for (let k = 1; k < f.length; k++) if (Math.abs(f[k] - 1000) < Math.abs(f[i] - 1000)) i = k;
  const where = `probe ${probe.probe_id || probe.id} · nearest solved ${fmtHz(f[i])}`;
  for (const ex of b.excitations || []) {
    const slot = ex.per_input === "V_rms" ? kpiEl.querySelector('[data-level="woofer"]')
      : ex.per_input === "normal_velocity_mps" ? kpiEl.querySelector('[data-level="horn"]') : null;
    if (!slot) continue;
    const v = (ex.spl_db || [])[i];
    slot.querySelector("b").textContent = v == null ? MISSING : fmtDb(v);
    slot.querySelector("small").textContent = `${unitLabel(ex)} · ${where}`;
  }
  kpiEl.querySelectorAll("[data-level]").forEach(cell => {
    const small = cell.querySelector("small");
    if (small.textContent === "loading…") small.textContent = "no matching channel in this run";
  });
}

function kvTable(pairs) {
  // Fixed layout + anywhere-wrapping: sha256 strings and file lists must never widen the page.
  return `<div class="tbl-wrap"><table style="table-layout:fixed"><tbody>${pairs.filter(([, v]) => v !== undefined).map(([k, v]) =>
    `<tr><th scope="row" style="width:34%;white-space:normal">${esc(k)}</th><td style="white-space:normal;overflow-wrap:anywhere">${v}</td></tr>`).join("")}</tbody></table></div>`;
}

function boxTable(r, d) {
  const b = r.box;
  const pairs = [];
  if (b) {
    pairs.push(["Box W×H×D", esc(`${num(b.width_mm, 1)} × ${num(b.height_mm, 1)} × ${num(b.depth_mm, 1)} mm (wall ${num(b.wall_mm)} mm)`)]);
    pairs.push(["Driver", esc(`Ø ${num(b.driver_diameter_mm)} mm at y ${num(b.driver_y_mm, 1)} mm`)]);
    pairs.push(["Port", esc(`${num(b.port_area_cm2, 1)} cm², length ${num(b.port_length_mm, 1)} mm, y ${num(b.port_y_mm, 1)} mm, flare ${b.port_nfr ?? MISSING}`)]);
    pairs.push(["Mesh size", esc(`${fmtMm(b.mesh_size_mm)} / detail ${fmtMm(b.detail_size_mm)}`)]);
  } else pairs.push(["Box", `<span class="muted">no source parameters recorded</span>`]);
  if (r.horn) {
    pairs.push(["Horn mesh", `<code>${esc(r.horn.mesh)}</code> (${esc(r.horn.mesh_role)})`]);
    pairs.push(["Horn offset", esc(`(${(r.horn.translation_mm || []).join(", ")}) mm`)]);
    pairs.push(["Horn source group", `<code>${esc(r.horn.source_group)}</code> driven at 1 m/s`]);
    const c = r.clearance || {};
    pairs.push(["Clearance", `${clearancePill(c)} <small class="muted">${esc(c.source === "replay"
      ? "replayed by the GUI from the stored meshes" : c.source === "manifest" ? "recorded at staging" : "")}${c.vertex_min_distance_m != null
      ? `; closest vertices ${num(c.vertex_min_distance_m * 1000, 2)} mm` : ""}</small>`]);
  }
  const h = d.highlights || {};
  if (h.motor_mapping) {
    const x = h.motor_mapping.cross_checks || {};
    pairs.push(["Motor", esc(`${h.motor_mapping.driver_id} · dry Mmd ${h.motor_mapping.dry_mass_kg} kg`)]);
    pairs.push(["Motor cross-checks", esc(`Fs ${num(x.fs_error_percent, 2)} % · Vas ${num(x.vas_error_percent, 2)} % · Mms ${num(x.mms_error_percent, 2)} %`)]);
  }
  if (h.transducer_geometry) {
    const g = h.transducer_geometry;
    pairs.push(["Real driver geometry", `${g.complete ? "complete" : `<span class="warn-text">incomplete</span>`}: ${esc(Object.keys(g.refusals || {}).join(", ") || MISSING)} unavailable`]);
  }
  return kvTable(pairs);
}

// Two to-scale elevations (front x-y, side z-y) in mm, drawn from the case's OWN mesh bboxes.
// The UNION of box + horn frames the viewport and fixes ONE shared scale; it is never used for a
// cabinet rectangle. G1 regression: the 420x620x420 box must not be drawn as the union
// 420x755.35x572.87. Front/side sit side-by-side on wide hosts and stack on narrow ones, with
// one y datum (aligned y zero) and labels outside the projections in reserved bands.
export function drawGeometry(host, g, r) {
  if (!g) { host.innerHTML = `<p class="muted">No staged meshes on disk for this case.</p>`; return; }
  const [blo, bhi] = g.box_bbox_mm;
  const hb = g.horn_bbox_mm || null;
  const lo = hb ? blo.map((v, i) => Math.min(v, hb[0][i])) : blo.slice();
  const hi = hb ? bhi.map((v, i) => Math.max(v, hb[1][i])) : bhi.slice();
  // Cabinet dimensions come ONLY from the box bbox; the union is framing-only.
  const boxW = bhi[0] - blo[0], boxH = bhi[1] - blo[1], boxD = bhi[2] - blo[2];
  const frameW = Math.max(hi[0] - lo[0], 1), frameD = Math.max(hi[2] - lo[2], 1);
  const frameH = Math.max(hi[1] - lo[1], 1);
  const W = Math.max(360, host.clientWidth || 720);
  const wide = W >= 660;
  const lpad = wide ? 48 : 54, rpad = wide ? 60 : 104, colW = wide ? W / 2 : W;
  const innerW = Math.max(120, colW - lpad - rpad);
  const s = Math.min(innerW / Math.max(frameW, frameD), 330 / frameH);
  const topF = 34, band = topF + frameH * s + 54;
  const topS = wide ? topF : band + 20;
  const H = wide ? band : band + 20 + frameH * s + 54;

  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("width", "100%");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label",
    `Cabinet ${num(boxW)} x ${num(boxH)} x ${num(boxD)} mm; front and side elevations at one shared scale`);
  const ink = css("--ink"), muted = css("--muted"), accent = css("--accent") || "currentColor";
  const origin = (colStart, extent) => colStart + lpad + (innerW - extent * s) / 2;
  const fx0 = origin(0, frameW), sx0 = origin(wide ? W / 2 : 0, frameD);
  const FX = x => fx0 + (x - lo[0]) * s;
  const SX = z => sx0 + (z - lo[2]) * s;
  const Y = (y, top) => top + (hi[1] - y) * s;   // one y datum for both views
  const label = (x, y, t, anchor = "start", col = muted, size = 11) => {
    const e = el("text", { x, y, "text-anchor": anchor, style: `fill:${col};font-size:${size}px` }, svg);
    e.textContent = t;
  };
  const dimW = (x0, x1, top, text) => {
    const yy = top - 9;
    el("line", { x1: x0, x2: x1, y1: yy, y2: yy, stroke: muted, "stroke-width": 1 }, svg);
    for (const x of [x0, x1]) el("line", { x1: x, x2: x, y1: yy - 3, y2: yy + 3, stroke: muted, "stroke-width": 1 }, svg);
    label((x0 + x1) / 2, yy - 3, text, "middle", ink);
  };

  label(12, 12, "Front (x–y) · mm");
  label(wide ? W / 2 + 12 : 12, wide ? 12 : band + 12, "Side (z–y) · mm");
  const b = r.box || {};
  const frontBottom = Y(blo[1], topF), sideBottom = Y(blo[1], topS);
  dimW(FX(blo[0]), FX(bhi[0]), topF, `W ${num(boxW)} mm`);
  dimW(SX(blo[2]), SX(bhi[2]), topS, `D ${num(boxD)} mm`);
  // Height dimension outside the front box, in the reserved left gutter.
  const hx = FX(blo[0]) - 10, fTop = Y(bhi[1], topF);
  el("line", { x1: hx, x2: hx, y1: fTop, y2: frontBottom, stroke: muted, "stroke-width": 1 }, svg);
  for (const y of [fTop, frontBottom]) el("line", { x1: hx - 3, x2: hx + 3, y1: y, y2: y, stroke: muted, "stroke-width": 1 }, svg);
  label(hx - 5, (fTop + frontBottom) / 2 + 3, `H ${num(boxH)} mm`, "end", ink);

  // The cabinet rectangles: width/depth/height from their OWN bbox, anchored at its lower x/z
  // and upper y. Never the union extents.
  el("rect", { x: FX(blo[0]), y: fTop, width: boxW * s, height: boxH * s,
    fill: "none", stroke: ink, "stroke-width": 1.6 }, svg);
  el("rect", { x: SX(blo[2]), y: Y(bhi[1], topS), width: boxD * s, height: boxH * s,
    fill: "none", stroke: ink, "stroke-width": 1.6 }, svg);

  // Source-derived circles: driver diameter is an AREA-EQUIVALENT radiating surface proxy, not a
  // verified outer frame; the port circle is an equal-area proxy from the recorded port area.
  if (b.driver_diameter_mm) el("circle", { cx: FX(0), cy: Y(b.driver_y_mm, topF),
    r: b.driver_diameter_mm / 2 * s, fill: "none", stroke: muted, "stroke-dasharray": "4 3" }, svg);
  if (b.port_area_cm2) el("circle", { cx: FX(0), cy: Y(b.port_y_mm, topF),
    r: Math.sqrt(b.port_area_cm2 * 100 / Math.PI) * s, fill: "none", stroke: muted, "stroke-dasharray": "2 2" }, svg);
  // Horn outline is a convex-hull ENVELOPE ONLY (not an engineering section or an aperture).
  const poly = (pts, X, Ymap) => el("polygon", {
    points: pts.map(p => `${X(p[0]).toFixed(1)},${Ymap(p[1]).toFixed(1)}`).join(" "),
    fill: accent, "fill-opacity": 0.10, stroke: accent, "stroke-width": 1.4,
    "stroke-dasharray": "4 2" }, svg);
  if (g.horn_front) poly(g.horn_front, FX, y => Y(y, topF));
  if (g.horn_side) poly(g.horn_side, SX, y => Y(y, topS));
  // Baffle plane on the side view (BL frame: z forward, front face at max z), with no invented tick.
  el("line", { x1: SX(bhi[2]), x2: SX(bhi[2]), y1: Y(bhi[1], topS) - 4, y2: sideBottom,
    stroke: accent, "stroke-width": 2, "stroke-dasharray": "5 3" }, svg);

  // 100 mm scale bar in BOTH views (one scale, directly comparable).
  for (const bottom of [frontBottom, sideBottom]) {
    el("line", { x1: 12, x2: 12 + 100 * s, y1: bottom + 16, y2: bottom + 16, stroke: muted, "stroke-width": 2 }, svg);
    label(12 + 100 * s + 5, bottom + 20, "100 mm", "start", muted, 10);
  }
  const c = r.clearance || {};
  const gapNote = hb && c.aabb_gap_m != null
    ? `bbox separation ≥${num(c.aabb_gap_m * 1000, 1)} mm (lower bound, not fitted clearance)`
    : "clearance: no exact points recorded";
  label(12, (wide ? H : band) - 8,
    `driver Ø${num(b.driver_diameter_mm)} mm area-equivalent · port ${num(b.port_area_cm2, 1)} cm²`, "start", muted, 10);
  label(wide ? W / 2 + 12 : 12, H - 8, `baffle z ${num(bhi[2])} · ${gapNote}`, "start", muted, 10);
  if (g.horn_missing) label(12, H - 22, g.horn_missing, "start", css("--bad"), 10);

  host.innerHTML = "";
  host.appendChild(svg);
  const hornDims = hb
    ? `Horn envelope only (convex hull, not a section): ${num(hb[1][0] - hb[0][0])} × ${num(hb[1][1] - hb[0][1])} × ${num(hb[1][2] - hb[0][2])} mm. `
    : "";
  const centreGap = hb && b.driver_y_mm != null
    ? `Geometric centre separation: ${num((hb[0][1] + hb[1][1]) / 2 - b.driver_y_mm, 1)} mm (geometric, not acoustic). ` : "";
  host.insertAdjacentHTML("beforeend", `<p class="cap" style="margin:6px 0 0">Cabinet ${num(boxW)} × ${num(boxH)} × ${num(boxD)} mm from
    its own mesh bbox; front and side at one shared scale with aligned y zero. ${hornDims}${centreGap}
    Horn fore-aft offset from the baffle plane (z ${num(bhi[2])}): ${hb ? `${num(hb[0][2] - bhi[2], 1)} mm` : MISSING}.
    Support/mounting: not modeled. The bbox lower bound is not a verified physical clearance.</p>
    ${!r.horn ? `<p class="cap hw-geo-note">vented only: no horn body in this run</p>` : ""}`);
}

function unitLabel(ex) {
  return ex.per_input === "V_rms" ? "dB SPL per 2.83 V" : ex.per_input === "normal_velocity_mps" ? "dB SPL per 1 m/s" : "dB SPL per " + (ex.per_input || "?");
}
function channelName(ex) {
  return ex.per_input === "V_rms" ? "Woofer (voltage port)" : ex.per_input === "normal_velocity_mps" ? "Horn (ideal velocity source)" : ex.id;
}

/** Break a wrapped phase trace at the ±180° jump. No dots are emitted, so no stray point survives. */
function breakWrapped(raw) {
  const segs = [];
  let cur = [];
  for (const p of raw) {
    if (p[1] == null || !isFinite(p[1])) { if (cur.length) segs.push(cur); cur = []; continue; }
    const prev = cur.length ? cur[cur.length - 1] : null;
    if (prev && Math.abs(p[1] - prev[1]) > 180) { segs.push(cur); cur = []; }
    cur.push(p);
  }
  if (cur.length) segs.push(cur);
  return segs;
}

async function drawBases(host, key, run, caption, initialProbe, initialPhase, onProbe, onPhase) {
  const probes = run.domains.filter(x => x.kind === "point_probe");
  if (!probes.length) {
    host.insertAdjacentHTML("beforeend", `<p class="muted">No point probes in this run, so there is nothing per-channel to plot here.</p>`);
    return;
  }
  if (!run.frequencies_hz || !run.frequencies_hz.length) {
    host.insertAdjacentHTML("beforeend", `<p class="muted">This run records no solved frequencies.</p>`);
    return;
  }
  const fmin = Math.min(...run.frequencies_hz), fmax = Math.max(...run.frequencies_hz);
  const selected = probes.some(p => p.id === initialProbe) ? initialProbe : probes[0].id;
  let phaseMode = initialPhase === "unwrapped" ? "unwrapped" : "wrapped";
  // Fit the SOLVED band by default: a 7-sample 700-1400 Hz case on a 20 Hz-1.75 kHz axis spends
  // 90 % of its width on frequencies that were never solved. "Full range" is an explicit opt-in and
  // keeps the not-solved tint, so the two views can never be mistaken for each other.
  let fitBand = true;
  const range = () => {
    if (fitBand) {
      const lo = fmin / 1.12, hi = Math.max(fmax * 1.12, fmin * 1.05);
      return { xlim: [lo, hi], xticks: logTicks(lo, hi), bandOpt: undefined, showNotSolved: false };
    }
    const lo = Math.min(20, fmin), hi = Math.max(fmax * 1.25, 25);
    return {
      xlim: [lo, hi],
      xticks: logTicks(lo, hi).filter(t => t <= fmax + 0.5),
      bandOpt: fmin > lo + 0.5 ? [lo, fmin] : undefined,
      showNotSolved: fmin > lo + 0.5,
    };
  };
  host.insertAdjacentHTML("beforeend", `
    <p class="cap" style="max-width:80ch">Each channel is plotted on its own axis, per its own reference input. They are
      <b>not summed</b>: the woofer is referenced to 2.83 V and the horn to 1 m/s, and there is no calibration policy yet (R1).</p>
    <div class="hw-chart-controls">
      <label>Probe <select id="hw-probe">${probes.map(p =>
        `<option value="${esc(p.id)}"${p.id === selected ? " selected" : ""}>${esc(p.probe_id || p.id)} (${num(p.distance_m, 2)} m)</option>`).join("")}</select></label>
      <div class="hw-phase-toggle" role="group" aria-label="Phase display">
        <button type="button" class="btn btn-sm" data-phase="wrapped" aria-pressed="${phaseMode === "wrapped"}">Phase: wrapped</button>
        <button type="button" class="btn btn-sm" data-phase="unwrapped" aria-pressed="${phaseMode === "unwrapped"}">Phase: unwrapped</button>
      </div>
      <div class="hw-phase-toggle" role="group" aria-label="Frequency range">
        <button type="button" class="btn btn-sm" data-range="fit" aria-pressed="true">Fit solved band</button>
        <button type="button" class="btn btn-sm" data-range="full" aria-pressed="false">Full range</button>
      </div>
    </div>
    <div class="grid2" id="hw-basis-charts" style="gap:12px;margin-top:10px"></div>
    <p class="legend hw-chart-legend" id="hw-range-legend"></p>
    <p class="cap" style="font-size:0.8rem">${esc(caption || "")}</p>`);
  host.querySelectorAll("button[data-phase]").forEach(btn => btn.addEventListener("click", () => {
    const mode = btn.dataset.phase === "unwrapped" ? "unwrapped" : "wrapped";
    if (mode === phaseMode) return;
    phaseMode = mode;
    host.querySelectorAll("button[data-phase]").forEach(b =>
      b.setAttribute("aria-pressed", String(b.dataset.phase === phaseMode)));
    if (onPhase) onPhase(phaseMode);
    draw();
  }));
  host.querySelectorAll("button[data-range]").forEach(btn => btn.addEventListener("click", () => {
    const mode = btn.dataset.range === "full" ? false : true;
    if (mode === fitBand) return;
    fitBand = mode;
    host.querySelectorAll("button[data-range]").forEach(b =>
      b.setAttribute("aria-pressed", String((b.dataset.range === "full") === !fitBand)));
    draw();
  }));
  const legend = host.querySelector("#hw-range-legend");
  const drawLegend = () => {
    if (!legend) return;
    const R = range();
    const n = Array.isArray(run.frequencies_hz) ? run.frequencies_hz.length : 0;
    legend.innerHTML = fitBand
      ? `<span class="hw-swatch"></span>fitted to the solved band ${fmtHz(fmin)}–${fmtHz(fmax)}
         · ${n} actual sample${n === 1 ? "" : "s"}; nothing outside it is drawn.`
      : `<span class="hw-swatch hw-swatch-band"></span>full range: the tinted region below
         ${fmtHz(fmin)} was <b>not solved</b> for this case.`;
  };
  const sel = host.querySelector("#hw-probe"), box = host.querySelector("#hw-basis-charts");
  const draw = async () => {
    box.innerHTML = `<p class="muted" role="status">Loading…</p>`;
    let b;
    try { b = await api(`/api/hw/basis/${encKey(key)}?domain=${encodeURIComponent(sel.value)}`); }
    catch (e) { box.innerHTML = errBanner(e.message); return; }
    box.innerHTML = "";
    b.excitations.forEach((ex, i) => {
      const cell = document.createElement("div");
      cell.innerHTML = `<h3 style="margin:0 0 4px;font-size:0.95rem">${esc(channelName(ex))}</h3>
        <p class="muted" style="margin:0 0 4px;font-size:0.78rem">${esc(ex.reference || "")} · <code>${esc(ex.id)}</code></p>`;
      const mag = document.createElementNS(NS, "svg"), ph = document.createElementNS(NS, "svg");
      cell.append(mag, ph); box.appendChild(cell);
      // Control overlays are separate series, never one concatenated grid (senior review §3.3):
      // the LF solve covers 20-200 Hz and the wide solve 200-2500 Hz, with a real gap at the seam.
      const overlays = [];
      for (const o of (b.overlays || [])) {
        if (o.refused) continue;
        const oe = (o.excitations || []).find(x => x.id === ex.id
          && x.per_input === ex.per_input && x.reference === ex.reference);
        if (oe) overlays.push({ label: o.label || o.kind, key: o.key, ex: oe, freqs: o.frequencies_hz || [] });
      }
      const allFreqs = [...b.frequencies_hz, ...overlays.flatMap(o => o.freqs)];
      const fLo = Math.min(...allFreqs), fHi = Math.max(...allFreqs);
      const R = range();
      const xlim2 = overlays.length ? [Math.min(20, fLo), Math.max(fHi * 1.25, 25)] : R.xlim;
      const xticks2 = overlays.length
        ? logTicks(xlim2[0], xlim2[1]).filter(t => t <= fHi + 0.5) : R.xticks;
      const band2 = overlays.length
        ? (fLo > xlim2[0] + 0.5 ? [xlim2[0], fLo] : undefined) : R.bandOpt;
      const pts = b.frequencies_hz.map((f, k) => [f, ex.spl_db[k]]);
      const overlayPts = overlays.flatMap(o => o.freqs.map((f, k) => [f, o.ex.spl_db[k]]));
      const ys = [...pts, ...overlayPts].map(p => p[1]).filter(v => v != null);
      const ylo = Math.floor((Math.min(...ys) - 3) / 5) * 5, yhi = Math.ceil((Math.max(...ys) + 3) / 5) * 5;
      const color = i ? css("--best") : css("--accent");
      const lfColor = css("--seed");
      const magSeries = [{ pts, color, w: 2 }, { pts, color, dots: true, r: 2.2 }];
      for (const o of overlays) {
        const op = o.freqs.map((f, k) => [f, o.ex.spl_db[k]]);
        magSeries.push({ pts: op, color: lfColor, w: 2 }, { pts: op, color: lfColor, dots: true, r: 2.2 });
      }
      chart(mag, { W: 420, H: 260, xlog: true, xlim: xlim2, ylim: [ylo, yhi], yticks: niceTicks(ylo, yhi, 5),
        xticks: xticks2, xlabel: "Frequency (Hz)", ylabel: `SPL (${unitLabel(ex)})`,
        series: magSeries, band: band2,
        ariaLabel: `${channelName(ex)} level at ${sel.value}${overlays.length ? ", with the declared LF solve as a separate series" : ""}` });
      // Phase is one connected line per solve. Wrapped mode breaks the stroke at ±180°; no dots are
      // drawn at those breaks. Unwrapped mode uses the Python-computed continuous series.
      const wrapped = b.frequencies_hz.map((f, k) => [f, ex.phase_deg[k]]);
      const unwrapped = Array.isArray(ex.phase_unwrapped_deg)
        ? b.frequencies_hz.map((f, k) => [f, ex.phase_unwrapped_deg[k]]) : null;
      const ovWrapped = overlays.map(o => ({ color: lfColor,
        pts: o.freqs.map((f, k) => [f, o.ex.phase_deg[k]]) }));
      const ovUnwrapped = overlays.map(o => Array.isArray(o.ex.phase_unwrapped_deg)
        ? ({ color: lfColor, pts: o.freqs.map((f, k) => [f, o.ex.phase_unwrapped_deg[k]]) }) : null);
      const useUnwrapped = phaseMode === "unwrapped" && !!unwrapped;
      let phaseSeries, ylim, yticks;
      if (useUnwrapped) {
        const vals = [...unwrapped, ...ovUnwrapped.filter(Boolean).flatMap(o => o.pts)]
          .map(p => p[1]).filter(v => v != null && isFinite(v));
        let lo = Math.min(...vals), hi = Math.max(...vals);
        const span = hi - lo;
        const step = span <= 540 ? 90 : span <= 1080 ? 180 : 270;
        let p0 = Math.floor((lo - 20) / step) * step, p1 = Math.ceil((hi + 20) / step) * step;
        if (!isFinite(p0) || !isFinite(p1) || p1 - p0 < 180) { p0 = Math.min(p0, -180); p1 = Math.max(p1, 180); }
        ylim = [p0, p1]; yticks = [];
        for (let v = p0; v <= p1 + 1e-9; v += step) yticks.push(v);
        phaseSeries = [{ pts: unwrapped, color, w: 2 },
          ...ovUnwrapped.filter(Boolean).map(o => ({ pts: o.pts, color: o.color, w: 2 }))];
      } else {
        ylim = [-180, 180]; yticks = [-180, -90, 0, 90, 180];
        phaseSeries = breakWrapped(wrapped).map(s => ({ pts: s, color, w: 2 }));
        for (const o of ovWrapped)
          phaseSeries.push(...breakWrapped(o.pts).map(s => ({ pts: s, color: o.color, w: 2 })));
      }
      chart(ph, { W: 420, H: 190, xlog: true, xlim: xlim2, ylim, yticks,
        xticks: xticks2, xlabel: "Frequency (Hz)", ylabel: "Phase (°)",
        series: phaseSeries, band: band2,
        ariaLabel: `${channelName(ex)} phase, ${phaseMode}, at ${sel.value}${overlays.length ? ", with the LF solve" : ""}` });
      if (overlays.length) {
        const lo = Math.min(...overlays[0].freqs), hi = Math.max(...overlays[0].freqs);
        cell.insertAdjacentHTML("beforeend", `<p class="legend hw-chart-legend">
          <span class="hw-swatch" style="background:${color}"></span>${esc(b.source_control ? "wide solve" : "solve")}
          <span class="hw-swatch" style="background:${lfColor}"></span>${esc(overlays[0].label)}</p>
          <p class="cap" style="font-size:0.78rem">Two separate solves of the same project on one axis:
          the ${esc(overlays[0].label)} covers ${fmtHz(lo)}-${fmtHz(hi)} and the
          ${b.source_control ? "declared wide solve" : "wide solve"} starts at ${fmtHz(Math.min(...b.frequencies_hz))}.
          They are never concatenated or summed.</p>`);
      }
      if (phaseMode === "unwrapped" && !unwrapped) {
        cell.insertAdjacentHTML("beforeend",
          `<p class="muted" style="font-size:0.78rem">unwrapped phase is not in this run; showing wrapped.</p>`);
      }
    });
    drawLegend();
  };
  sel.addEventListener("change", () => { draw(); if (onProbe) onProbe(sel.value); });
  await draw();
}

/** Small colour scale for polarMap's fixed −40…0 dB ramp (cmap in charts.js; nothing redefined here). */
function dbLegendHtml() {
  const W = 180, H = 12, n = 60;
  const rects = Array.from({ length: n }, (_, i) => {
    const c = cmap(i / (n - 1)).join(",");
    return `<rect x="${(i * W / n).toFixed(1)}" y="0" width="${(W / n + 0.5).toFixed(1)}" height="${H}" fill="rgb(${c})"/>`;
  }).join("");
  return `<div class="hw-db-legend">
    <span class="muted">−40 dB</span>
    <svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img"
      aria-label="Colour scale: 0 dB is pale yellow, -40 dB is dark navy">${rects}</svg>
    <span class="muted">0 dB</span><span class="muted">level relative to on-axis</span>
  </div>`;
}

async function drawPolars(host, key, run, caption) {
  const cuts = run.domains.filter(x => x.kind === "polar_observation");
  if (!cuts.length) {
    host.insertAdjacentHTML("beforeend", `<p class="muted">No polar cuts in this run.</p>`);
    return;
  }
  host.insertAdjacentHTML("beforeend", `<p class="cap" style="max-width:80ch">Level relative to each channel's own 0° value at each
    frequency. Frequency (Hz) runs up the y axis; ${fmtDeg(-90)} to ${fmtDeg(90)} across. Low frequencies at the bottom. ${esc(caption || "")}</p>
    ${dbLegendHtml()}
    <div class="grid2" id="hw-polar-grid" style="gap:12px"></div>`);
  const grid = host.querySelector("#hw-polar-grid");
  const key2 = encKey(key);
  // First build EVERY cell + SVG, then draw. polarMap measures its container once and never
  // redraws on resize; measuring while the grid still had one child made the first panel ~2× wide
  // and its tick labels tiny (the G0 polar bug). Same H and same column width now align both axes.
  const pending = [];
  // One round trip per cut, all in flight together. They were awaited one by one, so N polar cuts
  // cost N server reads before any panel could be drawn.
  const fetched = await Promise.all(cuts.map(async cut => {
    try { return { cut, b: await api(`/api/hw/basis/${key2}?domain=${encodeURIComponent(cut.id)}`) }; }
    catch (e) { return { cut, error: e }; }
  }));
  for (const { cut, b, error } of fetched) {
    if (error) { grid.insertAdjacentHTML("beforeend", errBanner(error.message)); continue; }
    const keep = b.angles_deg.map((a, i) => [a, i]).filter(([a]) => a >= -90 && a <= 90);
    const angles = keep.map(([a]) => a);
    for (const ex of b.excitations) {
      const cell = document.createElement("div");
      cell.innerHTML = `<h3 style="margin:0 0 4px;font-size:0.95rem">${esc(channelName(ex))} · ${esc(cut.plane || cut.id)}</h3>`;
      const svg = document.createElementNS(NS, "svg");
      svg.dataset.chart = "1"; svg.style.width = "100%";
      svg.setAttribute("role", "img");
      svg.setAttribute("aria-label", `${channelName(ex)} polar cut ${cut.plane || cut.id}, level relative to on-axis, in dB`);
      cell.appendChild(svg); grid.appendChild(cell);
      const rows = ex.rel_db.map(row => keep.map(([, i]) => row[i] == null ? null : Math.max(-40, Math.min(0, row[i]))));
      pending.push({ svg, rows, angles, freqs: b.frequencies_hz });
    }
  }
  for (const p of pending) {
    polarMap(p.svg, p.rows, p.angles, p.freqs, { H: 300 });
    // polarMap puts a standalone "Hz" at the top-left, where it collides with the top tick (Hz2.5k).
    // The unit is stated in the caption instead; drop the colliding text only.
    [...p.svg.querySelectorAll("text")].filter(t => t.textContent === "Hz").forEach(t => t.remove());
  }
}

// ── Provenance ──────────────────────────────────────────────────────────────

const hashCell = v => (v == null || v === ""
  ? `<span class="muted">${MISSING}</span>`
  : `<span class="hw-hash"><code>${esc(v)}</code><button type="button" class="btn btn-sm" data-copy="${esc(v)}">Copy</button></span>`);

function provenanceBlock(d) {
  const r = d.row, run = d.run, pairs = [];
  pairs.push(["Manifest integrity", r.integrity === "ok" ? `<span class="pill good">ok</span>` : `<span class="pill bad">${esc(r.integrity)}</span>`]);
  const h = d.highlights || {};
  if (h.authorized_by) pairs.push(["Authorized by", esc(h.authorized_by)]);
  if (h.project_sha256) pairs.push(["Project sha256", hashCell(h.project_sha256)]);
  if (h.configuration_patch_sha256) pairs.push(["Configuration patch sha256", hashCell(h.configuration_patch_sha256)]);
  if (h.spec_sha256) pairs.push(["Spec sha256", hashCell(h.spec_sha256)]);
  if (d.validate) pairs.push(["BL validate", esc(`rc ${d.validate.returncode} · valid ${d.validate.valid}`)]);
  if (d.bl_root) pairs.push(["Boundary Lab", esc(`${d.bl_root.version || "?"} @ ${(d.bl_root.git_head || "").slice(0, 12) || "?"} (${d.bl_root.path || ""})`)]);
  if (run && !run.error) {
    const p = run.provenance || {};
    pairs.push(["Solve", esc(`${p.backend_id} · ${p.solve_kind} · ${p.status} · ${(run.frequencies_hz || []).length} freqs`)]);
    pairs.push(["Phasor", esc(`${p.phasor_convention} → ${p.phasor_conversion}`)]);
    pairs.push(["Geometry identity", hashCell(p.source_geometry_hash)]);
    pairs.push(["Run manifest sha256", hashCell(p.manifest_sha256)]);
    if (run.solver_options) pairs.push(["Solver options", `<code style="white-space:pre-wrap">${esc(JSON.stringify(run.solver_options))}</code>`]);
    pairs.push(["Started / finished", esc(`${run.started_at_utc || "?"} → ${run.finished_at_utc || "?"}`)]);
    const dq = run.data_quality || {};
    pairs.push(["Claims allowed", esc((dq.claims_allowed || []).join(", "))]);
    pairs.push(["Claims refused", esc((dq.claims_refused || []).join(", "))]);
  }
  pairs.push(["Files", `<code style="white-space:normal">${esc((d.files || []).join("  "))}</code>`]);
  return kvTable(pairs);
}

function wireCopyButtons(host) {
  host.querySelectorAll("button[data-copy]").forEach(btn => btn.addEventListener("click", async () => {
    const status = document.getElementById("hw-copy-status");
    const text = btn.dataset.copy;
    try {
      if (!navigator.clipboard || !window.isSecureContext) throw new Error("clipboard unavailable");
      await navigator.clipboard.writeText(text);
      btn.textContent = "Copied";
      if (status) status.textContent = "Copied to the clipboard.";
      setTimeout(() => { btn.textContent = "Copy"; }, 1500);
    } catch {
      // Visible fallback (handoff §5.6): a selected, read-only field the user can copy by hand.
      const inp = document.createElement("input");
      inp.type = "text"; inp.value = text; inp.readOnly = true; inp.className = "mono";
      inp.style.cssText = "width:min(100%,28rem);padding:2px 6px;border:1px solid var(--control-border);border-radius:4px;background:var(--surface);color:var(--ink)";
      inp.setAttribute("aria-label", "Hash to copy by hand");
      btn.replaceWith(inp);
      inp.focus(); inp.select();
      if (status) status.textContent = "Copy is not available here — the hash is selected; press Ctrl+C.";
    }
  }));
}

// ── Readiness board ─────────────────────────────────────────────────────────

export async function viewHwReadiness(root) {
  skel(root, "Loading readiness");
  let d;
  try { d = await api("/api/hw/readiness"); } catch (e) { busyDone(root); root.innerHTML = errBanner(e.message); return; }
  busyDone(root);
  const risks = d.risks || [], decisions = d.decisions || [];
  const level = l => risks.filter(x => String(x.level || "").toUpperCase() === l).length;
  const openRisks = risks.filter(x => x.status !== "closed").length;
  const inProgress = risks.filter(x => x.status === "in_progress").length;
  const openDecisions = decisions.filter(x => x.status !== "closed").length;
  const c = d.counts || {};

  // Levels: CRITICAL bad, HIGH warn, MEDIUM accent, LOW muted — colour is never the only signal.
  const lvlClass = { CRITICAL: "bad", HIGH: "warn", MEDIUM: "hw-lvl-medium", LOW: "hw-lvl-low" };
  const statusBadge = x => {
    if (!x.status || x.status === "open") return "";
    const good = x.status === "closed";
    return `<span class="pill ${good ? "good" : "warn"}">${esc(String(x.status).replace(/_/g, " "))}</span>`;
  };
  // Evidence wraps at spaces; only a genuinely long identifier gets an anywhere-break span.
  const evidenceHtml = s => dash(s).split(/(\s+)/).map(part => {
    if (!part) return "";
    if (/^\s+$/.test(part)) return part;
    return part.length > 22 ? `<span class="hw-long-id">${esc(part)}</span>` : esc(part);
  }).join("");
  const caseLine = [
    `${c.solved ?? 0} solved`, `${c.staged ?? 0} staged`, `${c.stage_failed ?? 0} stage failed`,
    `${c.solve_failed ?? 0} solve failed`, `${c.recorded ?? 0} recorded`, `${c.empty ?? 0} empty`,
  ].join(" · ");

  root.innerHTML = `<div class="stack" style="gap:18px">
    ${pageHead({
      eyebrow: "Horn + woofer · Readiness · risk register",
      title: "Readiness",
      id: d.registry,
      story: "The risks and open owner decisions that gate steps 5–7 of the system story.",
      storyTitle: "Steps 5–7: Check in Boundary Lab → Solve → Read. Cases are counted live from disk; risks and decisions come from the readiness registry.",
      pills: `<span class="pill">updated ${esc(d.updated || MISSING)}</span>`,
    })}
    ${d.registry_error ? errBanner(d.registry_error) : ""}
    <div class="kpis">
      ${kpi(esc("Risks"), risks.length, esc(`${openRisks} open${inProgress ? ` · ${inProgress} in progress` : ""}`))}
      ${kpi(esc("Critical"), level("CRITICAL"), "", "bad")}
      ${kpi(esc("High"), level("HIGH"), "", "warn")}
      ${kpi(esc("Medium"), level("MEDIUM"), "", "hw-lvl-medium")}
      ${kpi(esc("Low"), level("LOW"), "", "hw-lvl-low")}
      ${kpi(esc("Open decisions"), openDecisions, esc(`of ${decisions.length} owner decisions`), openDecisions ? "warn" : "good")}
    </div>
    <p class="muted hw-case-count-line">Cases on disk: ${esc(caseLine)}.</p>
    <section class="card"><h3>Open owner decisions</h3>
      <div class="tbl-scroll hw-tbl-scroll">
        <p class="tbl-scroll-hint">scroll for all columns →</p>
        <div class="tbl-wrap"><table class="hw-readiness-table hw-decisions-table">
          <colgroup><col style="width:5%"><col style="width:40%"><col style="width:40%"><col style="width:15%"></colgroup>
          <thead><tr><th>#</th><th>Decision</th><th>Recommendation</th><th>Status</th></tr></thead><tbody>
          ${decisions.map(x => `<tr>
            <td>${esc(x.id)}</td>
            <td class="hw-wrap">${esc(x.question)}</td>
            <td class="hw-wrap">${esc(x.recommendation)}</td>
            <td>${x.status === "open" ? `<span class="muted">open</span>` : statusBadge(x)}</td></tr>`).join("")}
        </tbody></table></div>
      </div>
    </section>
    <section class="card"><h3>Risk register</h3>
      <div class="tbl-scroll hw-tbl-scroll">
        <p class="tbl-scroll-hint">scroll for all columns →</p>
        <div class="tbl-wrap"><table class="hw-readiness-table hw-risk-table">
          <colgroup><col style="width:12%"><col style="width:10%"><col style="width:28%">
            <col style="width:12%"><col style="width:16%"><col style="width:22%"></colgroup>
          <thead><tr><th>Risk</th><th>Level</th><th>What</th><th>Closes under</th><th>Blocked by</th><th>Evidence</th></tr></thead><tbody>
          ${risks.map(x => {
            const lv = String(x.level || "").toUpperCase();
            const st = statusBadge(x);
            return `<tr>
              <td class="hw-risk-id">${esc(x.id)}${st ? `<br>${st}` : ""}</td>
              <td><span class="pill ${lvlClass[lv] || ""}">${esc(lv || MISSING)}</span></td>
              <td class="hw-wrap">${esc(x.title)}</td>
              <td class="hw-nowrap">${esc(dash(x.wp))}</td>
              <td class="hw-wrap">${esc(dash(x.blocked_by))}</td>
              <td class="hw-wrap hw-evidence-cell">${evidenceHtml(x.evidence)}</td></tr>`;
          }).join("")}
        </tbody></table></div>
      </div>
    </section>
    <div class="btn-row"><a class="btn btn-sm" href="#/hw/cases">← All cases</a></div>
  </div>`;
  wireScrollHints(root);
}
