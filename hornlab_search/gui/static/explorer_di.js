import { esc, fmt, numIn, hornHref, isLiveGeneration } from "./explorer.js";
import { TRAY_MAX, trayAdd, trayHas, trayItems } from "./tray.js";

// ---------------------------------------------------------------- Design Intelligence (Improve / History)
// Render-only layer for /api/explorer/di/*. Every number comes from the server; nothing here
// diagnoses, scores or starts a job. Wording is fixed by 05_AGENT_C_GUI_BRIEF.md section 6, and no
// control appears unless the item's own `actions` flag AND the capabilities payload allow it.

const DI_STATUS = {
  observed: ["◆", "Observed in the simulation"],
  not_observed: ["○", "Not seen in the checked range"],
  incomplete: ["?", "Not enough data"],
  unsupported: ["–", "Can't check"],
  conflict: ["!", "Conflicting data"],
  not_applicable: ["·", "Not part of this goal"],
  findings_present: ["◆", "Findings present"],
  no_supported_findings: ["○", "Nothing we could check shows a problem"],
  insufficient_evidence: ["?", "Not enough to diagnose"],
  refused: ["!", "Refused before checking"],
};
const DI_SHORT = {observed: "observed", not_observed: "not seen", incomplete: "not enough data",
                  unsupported: "can't check", conflict: "conflicting", not_applicable: "not part of this goal"};
const DI_POSITION = {band_bottom: "bottom of the band", band_top: "top of the band",
                     whole_band: "whole band", interior: "inside the band"};
const DI_REVIEW = {reviewed: "reviewed", unreviewed: "not yet reviewed", superseded: "superseded",
                   unknown: "review status unknown"};
const DI_APP = {applies: "applies", unknown: "unknown", does_not_apply: "does not apply"};
const DI_TYPE = {verify_first: "Verify first", collect_data: "Get the missing data",
                 registered_knob: "Change one existing knob",
                 record_edit_preview: "Shape edit (preview only)",
                 cross_family_seed: "Try another family's construction",
                 two_parent_hybrid: "Combine two horns (experiment card)",
                 no_supported_action: "Nothing supported to try"};
const DI_GRADE = {P1: "controlled experiment", P2: "same-search pair (one knob moved)",
                  P3: "similar horn", P4: "analogy from another family"};
const DI_RELATION = {same_physical_response: "same physical response", response_variant: "response variant",
                     fidelity_pair: "fidelity pair", search_descendant: "search descendant",
                     warm_start_descendant: "warm start descendant", study_member: "study member",
                     controlled_arm: "controlled arm", hybrid_child: "hybrid child",
                     quasi_controlled_pair: "quasi-controlled pair",
                     observational_neighbor: "observational neighbour",
                     cross_family_analogy: "cross-family analogy"};
const DI_ROUTE = {exact_parent_refine: "can start a refine search from this horn",
                  changed_child_run: "can run a changed copy",
                  changed_child_preview_only: "preview only (cannot be solved safely yet)",
                  s8_hybrid_card: "experiment card (cannot be solved from this page)",
                  not_supported: "no supported way to build it"};
const DI_AUTHORITY = {active: "active", conditional: "conditional", weak: "weak", inactive: "inactive",
                      not_computed: "not measured", refused: "refused"};
const DI_DIRECTION = {toward_target: "moved toward the target", away_from_target: "moved away",
                      mixed: "mixed", inconclusive: "too small to tell", not_measured: "not measured"};
const DI_PREDICT = {two_sided_test: "two-sided test (no sign is assumed)",
                    unknown_sign: "sign of effect not known",
                    toward_target: "expectation: toward the target",
                    away_from_target: "expectation: away from the target"};
const DI_BIN_STATE = {pass: "inside the range", fail_narrow: "below the range", fail_wide: "above the range",
                      indeterminate: "lower bound only", missing: "not stored"};
const DI_GOAL_FIELDS = ["g_band_lo", "g_band_hi", "g_h_lo", "g_h_hi", "g_v_lo", "g_v_hi",
                        "g_max_gap_oct", "g_width_basis", "g_load_threshold", "g_di_slope", "g_di_slope_tol"];

const diUnit = u => u === "deg" ? "°" : u ? " " + u : "";
const diTrim = (v, d = 2) => String(+(+v).toFixed(d));
const diNum = (v, unit) => (v == null || !Number.isFinite(+v)) ? "—" : diTrim(v, 1) + diUnit(unit);

function diFreq(v) {
  const n = +v;
  if (v == null || !Number.isFinite(n)) return "?";
  return n >= 1000 ? diTrim(n / 1000, 2) + " kHz" : Math.round(n) + " Hz";
}
function diBand(b) {
  if (!Array.isArray(b) || b.length < 2 || b[0] == null || b[1] == null) return "band unknown";
  const lo = +b[0], hi = +b[1];
  if (!Number.isFinite(lo) || !Number.isFinite(hi)) return "band unknown";
  if (lo >= 1000) return `${diTrim(lo / 1000, 2)}–${diTrim(hi / 1000, 2)} kHz`;
  if (hi <= 9999) return `${Math.round(lo)}–${Math.round(hi)} Hz`;
  return `${Math.round(lo)} Hz–${diTrim(hi / 1000, 2)} kHz`;
}
const diSigned = (v, unit) => (v == null || !Number.isFinite(+v)) ? "—" : (v > 0 ? "+" : "") + diTrim(v, 2) + diUnit(unit);
const diDose = (v, unit) => (v == null || !Number.isFinite(+v)) ? "—" : (v > 0 ? "+" : "") + diTrim(v, 2) + diUnit(unit);

function diHref(q, key, gen) {
  const p = new URLSearchParams();
  if (q) for (const k of ["gen", "goal", ...DI_GOAL_FIELDS]) { const v = q.get(k); if (v) p.set(k, v); }
  p.set("horn", key);
  if (gen) p.set("gen", gen);
  return "#/explorer?" + p.toString();
}

export function statusPill(status) {
  const s = String(status ?? "");
  const hit = DI_STATUS[s];
  if (!hit) return `<span class="di-pill di-pill-unknown"><span class="di-ico" aria-hidden="true">·</span> ${esc(s)}</span>`;
  return `<span class="di-pill di-pill-${esc(s)}"><span class="di-ico" aria-hidden="true">${hit[0]}</span> ${hit[1]}</span>`;
}

export function diTabsHtml(active = "overview") {
  const tabs = [["overview", "Overview"], ["improve", "Improve"], ["history", "History"]];
  const cur = tabs.some(([id]) => id === active) ? active : "overview";
  return `<div class="di-tabs" role="tablist" aria-label="Horn page sections">${tabs.map(([id, label]) =>
    `<button type="button" class="di-tab" role="tab" id="di-tab-${id}" aria-controls="di-panel-${id}" aria-selected="${id === cur}" tabindex="${id === cur ? 0 : -1}" data-di-tab="${id}">${label}</button>`).join("")}</div>`;
}

// ---------------------------------------------------------------- goal bar and custom requirement form

function diPlaneSpan(p) {
  if (!p) return null;
  if (Array.isArray(p.anchors) && p.anchors.length) {
    const rows = p.anchors.filter(a => Array.isArray(a) && a.length >= 4 && a[2] != null && a[3] != null);
    if (!rows.length) return null;
    return [Math.min(...rows.map(a => +a[2])), Math.max(...rows.map(a => +a[3]))];
  }
  if (p.lo != null && p.hi != null) return [+p.lo, +p.hi];
  return null;
}

function diGoalChips(goal, url) {
  const out = [];
  if (Array.isArray(goal?.band_hz)) out.push(`<span class="di-chip">${esc(diBand(goal.band_hz))}</span>`);
  for (const [field, name] of [["plane_h", "H"], ["plane_v", "V"]]) {
    const p = goal?.coverage?.[field];
    const span = diPlaneSpan(p);
    if (!p || (p.mode && p.mode !== "corridor" && p.mode !== "target"))
      out.push(`<span class="di-chip di-chip-off">${name}: not part of this goal</span>`);
    else if (!span) out.push(`<span class="di-chip di-chip-off">${name}: target not recorded</span>`);
    else out.push(`<span class="di-chip">${name} ${Math.round(span[0])}–${Math.round(span[1])}°${p.basis === "total_angle" ? " total" : ""}</span>`);
  }
  if (goal?.observation?.distance_m != null)
    out.push(`<span class="di-chip">${diTrim(goal.observation.distance_m, 2)} m listening</span>`);
  if (goal?.source?.objective_version != null)
    out.push(`<span class="di-chip">objective v${esc(goal.source.objective_version)}</span>`);
  const wb = goal?.observation?.width_basis_default;
  if (wb) out.push(`<span class="di-chip">${wb === "main_lobe" ? "main-lobe width" : wb === "legacy" ? "older width measure" : esc(wb)}</span>`);
  const di = goal?.di || {};
  if (di.slope_target_db_per_dec != null && di.slope_tolerance != null)
    out.push(`<span class="di-chip">DI slope ${diTrim(di.slope_target_db_per_dec, 2)} ± ${diTrim(di.slope_tolerance, 2)} dB/dec</span>`);
  if (goal?.loading?.z_min != null)
    out.push(`<span class="di-chip">Re(z/ρc) ≥ ${diTrim(goal.loading.z_min, 2)}</span>`);
  const gap = url.get("g_max_gap_oct");
  if (gap) out.push(`<span class="di-chip">gaps ≤ ${esc(gap)} oct</span>`);
  return out.join(" ");
}

export function goalBarHtml(goal, caps, q) {
  const url = q instanceof URLSearchParams ? q : new URLSearchParams(q || "");
  const kinds = Array.isArray(caps?.goals) ? caps.goals : [];
  const corridor = ["band_lo", "band_hi", "h_lo", "h_hi", "v_lo", "v_hi"].some(k => {
    const v = url.get(k); return v != null && v !== "";
  });
  const avail = {
    historical: kinds.includes("historical"),
    selection: kinds.includes("selection") && corridor,
    explicit: kinds.includes("explicit"),
  };
  const why = {
    historical: kinds.includes("historical") ? "" : "This build cannot judge against a search brief.",
    selection: !kinds.includes("selection") ? "This build cannot judge against search filters."
             : corridor ? "" : "No search filters in this link.",
    explicit: kinds.includes("explicit") ? "" : "This build does not accept typed requirements.",
  };
  const kind = goal?.kind === "historical_brief" ? "historical"
             : goal?.kind === "selection" ? "selection"
             : goal?.kind === "explicit" ? "explicit"
             : (url.get("goal") || "historical");
  const rows = [["historical", "What this horn was optimised for"], ["selection", "My search filters"],
                ["explicit", "Custom requirements"]];
  const radios = rows.map(([id, label]) => `<label><input type="radio" name="di-goal" value="${id}"
      data-di-goal="${id}"${id === kind ? " checked" : ""}${avail[id] ? "" : " disabled"}> ${label}</label>
      ${avail[id] ? "" : `<span class="di-help">${esc(why[id])}</span>`}`).join("");
  const say = kind === "selection"
    ? "These are your search filters, not what this horn was optimised for."
    : kind === "explicit"
      ? "These are the requirements you typed in. They are not this horn's own targets."
      : goal?.status === "resolved"
        ? `These are the targets of its own search brief (${esc(goal?.source?.brief_name || "name not recorded")}). Not a new requirement.`
        : goal ? "Its own brief could not be resolved against this build; nothing on this page is judged against a brief."
        : "No goal is loaded for this horn yet.";
  return `<section class="di-goalbar" aria-label="Which goal to judge against">
    <div class="di-goal-radios" role="radiogroup" aria-label="Which goal to judge against">${radios}</div>
    ${goal ? `<p class="di-goal-chips">${diGoalChips(goal, url)}</p>` : ""}
    <p class="di-help">${say}${goal?.mapping?.note ? ` (${esc(goal.mapping.note)})` : ""}</p>
    ${(goal?.notes || []).length ? `<p class="di-help">${goal.notes.map(esc).join(" · ")}</p>` : ""}
  </section>`;
}

export function goalFormHtml(q) {
  const url = q instanceof URLSearchParams ? q : new URLSearchParams(q || "");
  const gap = url.get("g_max_gap_oct") ?? "0.5";
  const basis = url.get("g_width_basis") || "main_lobe";
  return `<form class="di-goalbar" id="di-goalform" autocomplete="off" aria-label="Your own requirements">
    <fieldset>
      <legend>Your own requirements (judged separately from the horn's own brief)</legend>
      ${numIn("g_band_lo", "Check from", "Hz", url)}${numIn("g_band_hi", "Check up to", "Hz", url)}
      ${numIn("g_h_lo", "Wide: at least", "° total", url)}${numIn("g_h_hi", "Wide: at most", "° total", url)}
      ${numIn("g_v_lo", "Tall: at least", "° total", url)}${numIn("g_v_hi", "Tall: at most", "° total", url)}
      <label>Largest unsimulated gap allowed<span><input type="number" step="0.05" min="0" name="g_max_gap_oct"
        value="${esc(gap)}" aria-label="largest unsimulated gap allowed in octaves"> oct</span></label>
      <label>Width measure<select name="g_width_basis" aria-label="width measure">${[["main_lobe", "main beam only (recommended)"],
        ["legacy", "older measure (outermost −6 dB crossing)"]].map(([v, t]) =>
        `<option value="${v}"${v === basis ? " selected" : ""}>${esc(t)}</option>`).join("")}</select></label>
      ${numIn("g_load_threshold", "Loading threshold Re(z/ρc) ≥", "", url, "0.05")}
      ${numIn("g_di_slope", "DI slope target", "dB/dec", url, "0.5")}
      ${numIn("g_di_slope_tol", "± tolerance", "dB/dec", url, "0.5")}
      <p class="di-help">Widths are TOTAL included angle (KH-011). Leave a field empty to leave it out of
        the goal. The gap limit is the largest interval of unsimulated frequencies still treated as
        continuous; the default is 0.5 octave. Applying these never starts a search.</p>
      <p><button type="submit" class="btn" data-di-goal-apply><b>Apply</b></button>
        <span class="di-help">Changes this page only.</span></p>
    </fieldset>
  </form>`;
}

// ---------------------------------------------------------------- summary, findings, hypotheses

function diReason(diag) {
  if (typeof diag?.reason === "string" && diag.reason) return diag.reason;
  const skipped = (diag?.checks || []).find(c => c.status === "skipped" && c.reason);
  if (skipped) return skipped.reason;
  return "the goal could not be resolved for this build";
}

export function summaryHtml(diag, caps = null) {
  if (!diag) return "";
  const s = diag.summary || {};
  const order = ["observed", "not_observed", "incomplete", "unsupported", "conflict", "not_applicable"];
  const counts = order.filter(k => (s[k] || 0) > 0)
    .map(k => `<span class="di-count di-count-${k}">${DI_STATUS[k][0]} ${s[k]} ${DI_SHORT[k]}</span>`).join(" ");
  const run = s.checks_run ?? 0, poss = s.checks_possible ?? 0;
  const report = diag.status === "no_supported_findings"
    ? `<p class="di-report">Nothing we could check shows a problem against this goal. This is not a certificate: ${run} of ${poss} checks ran.</p>`
    : diag.status === "insufficient_evidence"
      ? `<p class="di-report">We can't diagnose this horn against this goal: ${esc(diReason(diag))}.</p>`
      : diag.status === "refused"
        ? `<p class="di-report">Refused before checking: ${esc(diReason(diag))}.</p>` : "";
  const caveats = (diag.caveats || []).map(c => `<span class="di-caveat" title="${esc(c.code || "")}">${esc(c.text || c.code || "")}</span>`);
  if (caps?.research_index && caps.research_index.status !== "ok") caveats.push(`<span class="di-caveat">Evidence search: advisory</span>`);
  if (caps?.index && caps.index.status !== "ok") caveats.push(`<span class="di-caveat">The companion index for this generation is not built.</span>`);
  const checks = diag.checks || [];
  const detail = checks.length ? `<details class="di-checks"><summary>What was checked (${checks.length})</summary>
    <ul class="di-hyps">${checks.map(c => `<li>${esc(c.rule || "check")}${c.plane ? ` (${esc(c.plane)})` : ""} — ${esc(c.status || "unknown")}${c.reason ? `: ${esc(c.reason)}` : ""}</li>`).join("")}</ul>
    </details>` : "";
  return `<section class="di-summary" aria-label="Diagnosis summary">
    <p class="di-counts">${statusPill(diag.status)} ${counts} <span class="di-checks-ran">· ${run} of ${poss} checks ran</span></p>
    ${report}
    ${caveats.length ? `<p class="di-caveats"><b>Caveats:</b> ${caveats.join(" · ")}</p>` : ""}
    ${detail}
  </section>`;
}

export function geometryCapabilityHtml(capability) {
  if (capability?.status !== "refused") return "";
  const explanation = capability.code === "cad_body"
    ? "CAD body geometry cannot be represented by this geometry record."
    : "This geometry record could not be produced.";
  return `<section class="di-banner" aria-label="Geometry capability" role="note">
    <p><b>Geometry record refused:</b> ${esc(explanation)} (${esc(capability.code || "unknown")}).
      Acoustic findings above are based on the stored simulation and are assessed separately.</p>
  </section>`;
}

// Knob doses live in the server's memory, so a restarted GUI asks for them again.
export function authorityHtml(authority, items = []) {
  if (!authority) return "";
  if (!authority.needed && !items.some(i => i.actions?.plan)) {
    const why = authority.status === "refused"
      ? `This horn's shape cannot be rebuilt from its stored setup (${esc(authority.reason || "no reason given")}), so knob changes cannot be planned.`
      : "None of this horn's knobs has evidence behind it for these findings, so there is nothing to recommend.";
    return `<section class="di-inv" data-di-no-plan><h3>No knob suggestion</h3><p class="di-help">${why}
      ${authority.status === "refused" ? "The findings above still stand." : "You can still try any knob under “Inspect a geometry change”, or use Refine on the Overview tab."}</p></section>`;
  }
  if (authority.status !== "not_computed" || !authority.needed) return "";
  return `<section class="di-inv" data-di-authority><h3>Knob doses</h3>
    <p class="di-help">Measure how far each knob moves this horn's wall, so a change can be planned. CPU only, up to about a minute. Nothing is solved or saved.</p>
    <button type="button" class="btn" data-di-authority-compute>Compute knob doses</button>
    <p class="di-help" data-di-authority-status role="status"></p></section>`;
}

function diFindingTitle(f) {
  const b = f?.band_hz;
  const load = f?.measure?.threshold != null ? diTrim(f.measure.threshold, 2) : "the goal's limit";
  const table = {
    COV_H_NOT_APPLICABLE: "Horizontal coverage is not part of this goal",
    COV_V_NOT_APPLICABLE: "Vertical coverage is not part of this goal",
    COV_H_NARROW: `Horizontal coverage narrower than target, ${diBand(b)}`,
    COV_H_WIDE: `Horizontal coverage wider than target, ${diBand(b)}`,
    COV_V_NARROW: `Vertical coverage narrower than target, ${diBand(b)}`,
    COV_V_WIDE: `Vertical coverage wider than target, ${diBand(b)}`,
    LOBE_DETACHED_H: `Detached side lobe above −6 dB in the horizontal cut, ${diBand(b)}`,
    LOBE_DETACHED_V: `Detached side lobe above −6 dB in the vertical cut, ${diBand(b)}`,
    BALLOON_SIDE_LOBE: `Detached side lobe in the full sphere, ${diBand(b)}`,
    WIDTH_BASIS_DIVERGENCE: `Older width numbers include a side lobe here (${diBand(b)}); main-lobe width is narrower`,
    DI_SLOPE_OFF_TARGET: "DI slope differs from the goal's target",
    DI_ROUGHNESS_OVER_TOL: "DI is rougher than the goal's tolerance",
    LOAD_DEFICIT: `Throat loading below ${load} in ${diBand(b)}`,
    LOAD_ONSET_LATE: "Throat loading starts above your limit",
    REZ_RIPPLE: "Ripple in throat loading (a symptom; the cause is not known)",
    SIZE_OVER_ENVELOPE: "Larger than the goal's size envelope (a trade-off, not a defect)",
  };
  return table[f?.code] || String(f?.code || "check");
}

export function evidenceChipHtml(e) {
  if (!e) return "";
  const review = DI_REVIEW[e.review] || DI_REVIEW.unknown;
  const stance = ["supports", "contradicts", "context"].includes(e.stance) ? e.stance : "context";
  const text = `${e.ref || e.kind || "evidence"} · ${stance} · ${review}`;
  const title = e.locator ? ` title="${esc(e.locator)}"` : "";
  const chip = `<span class="di-chip di-evid di-evid-${stance}"${title}>${esc(text)}</span>`;
  return e.href ? `<a class="di-evid-link" href="${esc(e.href)}">${chip}</a>` : chip;
}

export function hypothesesHtml(hs, id = "") {
  const list = Array.isArray(hs) ? hs : [];
  if (!list.length) return "";
  const bucket = h => h.applicability === "applies" ? "applies"
                   : h.applicability === "does_not_apply" ? "does_not_apply" : "unknown";
  const card = h => `<li class="di-hyp" data-mechanism="${esc(h.mechanism_id || "")}" data-applicability="${esc(h.applicability || "unknown")}">
      <p class="di-hyp-label"><b>${esc(h.label || h.mechanism_id || "cause not named")}</b>
        <span class="di-pill di-app-${esc(h.applicability || "unknown")}">${esc(DI_APP[h.applicability] || "unknown")}</span></p>
      ${h.applicability_reason ? `<p class="di-help">${esc(h.applicability_reason)}</p>` : ""}
      <p class="di-hyp-ev">${(h.evidence || []).map(evidenceChipHtml).join(" ")}</p>
      ${(h.contrary || []).length
        ? `<p class="di-hyp-contrary">Against: ${h.contrary.map(evidenceChipHtml).join(" ")}</p>`
        : `<p class="di-help">No contrary evidence recorded.</p>`}
      ${(h.required_to_test || []).length ? `<p class="di-help">Needed to test: ${h.required_to_test.map(esc).join(" · ")}</p>` : ""}
      ${(h.alternatives || []).length ? `<p class="di-help">Also possible: ${h.alternatives.map(esc).join(", ")}</p>` : ""}
    </li>`;
  const blocks = [["applies", "Applies here"], ["unknown", "Applicability unknown"], ["does_not_apply", "Does not apply"]]
    .map(([key, label]) => {
      const items = list.filter(h => bucket(h) === key);
      if (!items.length) return "";
      const body = `<ul class="di-hyps">${items.map(card).join("")}</ul>`;
      return key === "does_not_apply"
        ? `<details class="di-hyp-group"><summary>${label} (${items.length})</summary>${body}</details>`
        : `<div class="di-hyp-group"><h5>${label} (${items.length})</h5>${body}</div>`;
    }).join("");
  return `<section class="di-hyps-wrap"${id ? ` id="${esc(id)}"` : ""} aria-label="possible causes">
    <h4 class="di-hyps-head">Possible causes (hypotheses, not results)</h4>
    ${blocks}
  </section>`;
}

export function findingHtml(f, selected = false) {
  if (!f || !f.code) return "";
  const m = f.measure || {}, sup = f.support || {}, meth = f.method || {};
  const devs = [["worst", m.worst_deviation], ["mean", m.mean_deviation]]
    .filter(([, v]) => v != null).map(([k, v]) => `${k} ${diNum(v, m.unit)}`);
  const total = (m.n_bins ?? 0) + (m.n_indeterminate ?? 0);
  const bins = m.n_bins != null ? `${m.n_bins} of ${total} bins` : "";
  const basis = meth.width_basis === "main_lobe" ? "main-lobe width"
              : meth.width_basis === "legacy" ? "older width measure" : "";
  const gap = sup.edge_gap_oct || {};
  const support = sup.supported === false
    ? `band support failed (unsampled edge ${diTrim(gap.lo ?? 0, 2)}–${diTrim(gap.hi ?? 0, 2)} oct)`
    : sup.max_internal_gap_oct != null
      ? `support: gaps ≤ ${diTrim(sup.max_internal_gap_oct, 2)} oct` +
        (sup.max_gap_policy_oct != null ? ` (limit ${diTrim(sup.max_gap_policy_oct, 2)} oct)` : "")
      : "";
  const method = [meth.metric_method, meth.drop_db != null ? `${diTrim(meth.drop_db, 1)} dB` : null, f.rule]
    .filter(Boolean).map(esc).join(", ");
  const hyp = Array.isArray(f.hypotheses) ? f.hypotheses : [];
  const hid = `di-hyp-${f.id || "unknown"}`;
  // diFindingTitle() is fixed wording plus server numbers only (no user strings), so it is
  // inserted as-is; that keeps the apostrophes of the frozen wording readable in both a11y and text.
  const title = diFindingTitle(f), oct = v => `1/${Math.round(1 / v)} octave`;
  const cannot = f.missing?.includes("grid_too_coarse_for_ripple") && m.point_gap_oct && m.max_width_octaves
    ? `The closest solved points are ${oct(m.point_gap_oct)} apart and this check needs ${oct(m.max_width_octaves)}. The Overview's load swing shows the broad rise and fall.` : "";
  return `<article class="di-finding${selected ? " di-finding-sel" : ""}" data-finding-id="${esc(f.id || "")}"
      data-status="${esc(f.status || "")}" data-plane="${esc(f.plane || "")}">
    <div class="di-finding-head" tabindex="0" role="button" aria-label="${title}">
      <p class="di-finding-title">${statusPill(f.status)} <span>${title}</span></p>
      <p class="di-finding-where">${esc(diBand(f.band_hz))} · ${esc(DI_POSITION[f.position] || "position not recorded")}</p>
    </div>
    <p class="di-finding-nums">${[devs.join(" · "), bins].filter(Boolean).join(" · ") || cannot || (m.n_checked ? `${m.n_checked} solved points are close enough together to show one.` : "No numbers recorded.")}</p>
    <p class="di-help">${[basis, support].filter(Boolean).join(" · ")}</p>
    ${method ? `<p class="di-help">Method: ${method}</p>` : ""}
    <p class="di-finding-actions">
      <button type="button" class="btn" data-di-show="${esc(f.id || "")}" aria-pressed="${selected}">${selected ? "Shown on the chart" : "Show on chart"}</button>
      ${hyp.length ? `<button type="button" class="btn" data-di-hyp="1" aria-expanded="false" aria-controls="${esc(hid)}">Possible causes</button>` : ""}
    </p>
    ${hyp.length ? `<div class="di-hyp-slot" id="${esc(hid)}" hidden>${hypothesesHtml(hyp)}</div>` : ""}
  </article>`;
}

// ---------------------------------------------------------------- chart and the numbers table

function diCorridor(goal, plane) {
  const p = goal?.coverage?.[plane === "h" ? "plane_h" : "plane_v"];
  if (!p) return null;
  const anchors = Array.isArray(p.anchors)
    ? p.anchors.filter(a => Array.isArray(a) && a.length >= 4 && a[2] != null && a[3] != null) : [];
  if (anchors.length) {
    const lf = anchors.map(a => Math.log10(+a[0]));
    const vals = anchors.map(a => [+a[2], +a[3]]);
    const at = which => x => {
      if (x <= lf[0]) return vals[0][which];
      if (x >= lf[lf.length - 1]) return vals[vals.length - 1][which];
      for (let i = 1; i < lf.length; i++) if (x <= lf[i]) {
        const t = (x - lf[i - 1]) / ((lf[i] - lf[i - 1]) || 1);
        return vals[i - 1][which] + t * (vals[i][which] - vals[i - 1][which]);
      }
      return vals[vals.length - 1][which];
    };
    return {lo: at(0), hi: at(1)};
  }
  if (p.lo != null && p.hi != null) {
    const lo = +p.lo, hi = +p.hi;
    return {lo: () => lo, hi: () => hi};
  }
  return null;
}

export function diCurveSvg(c, goal = null, finding = null) {
  if (!c || !Array.isArray(c.freqs_hz) || !c.freqs_hz.length)
    return `<p class="di-help">No stored curves for this horn.</p>`;
  const W = 680, H = 280, L = 46, B = 32, T = 10, R = 12;
  const f = c.freqs_hz;
  const lf = f.map(Math.log10);
  const a = Math.min(...lf), b = Math.max(...lf);
  const sx = v => L + (Math.log10(v) - a) / ((b - a) || 1) * (W - L - R);
  const ymax = 180;
  const sy = v => H - B - Math.min(Math.max(v, 0), ymax) / ymax * (H - B - T);
  const cx = v => Math.min(W - R, Math.max(L, sx(v)));
  const series = (ys, cens, col) => {
    if (!Array.isArray(ys)) return "";
    const line = `<polyline fill="none" stroke="${col}" stroke-width="1.6" points="${f.map((x, i) =>
      ys[i] == null ? "" : `${sx(x).toFixed(1)},${sy(ys[i]).toFixed(1)}`).join(" ")}"/>`;
    const dots = f.map((x, i) => {
      if (ys[i] == null) return "";
      const censored = Array.isArray(cens) ? !!cens[i] : false;
      return censored
        ? `<circle cx="${sx(x).toFixed(1)}" cy="${sy(ys[i]).toFixed(1)}" r="2.8" fill="none" stroke="${col}" stroke-width="1.5"><title>${esc(diFreq(x))}: only a lower bound (the lobe is wider than the cut)</title></circle>`
        : `<circle cx="${sx(x).toFixed(1)}" cy="${sy(ys[i]).toFixed(1)}" r="1.8" fill="${col}"/>`;
    }).join("");
    return line + dots;
  };
  const band = Array.isArray(goal?.band_hz) && goal.band_hz.length >= 2
    ? [+goal.band_hz[0], +goal.band_hz[1]] : [Math.min(...f), Math.max(...f)];
  const area = (plane, col) => {
    const bd = diCorridor(goal, plane);
    if (!bd || !(band[0] > 0) || !(band[1] > band[0])) return "";
    const N = 48, top = [], bot = [];
    for (let i = 0; i <= N; i++) {
      const fr = Math.pow(10, Math.log10(band[0]) + (Math.log10(band[1]) - Math.log10(band[0])) * i / N);
      const x = Math.log10(fr);
      top.push(`${sx(fr).toFixed(1)},${sy(bd.hi(x)).toFixed(1)}`);
      bot.push(`${sx(fr).toFixed(1)},${sy(bd.lo(x)).toFixed(1)}`);
    }
    return `<polygon points="${top.join(" ")} ${bot.reverse().join(" ")}" fill="${col}" opacity=".12"/>`;
  };
  const fb = Array.isArray(finding?.band_hz) ? finding.band_hz : null;
  const mark = fb && fb.length >= 2
    ? `<rect x="${cx(Math.max(fb[0], Math.min(...f))).toFixed(1)}" y="${T}" width="${Math.max(0, cx(Math.min(fb[1], Math.max(...f))) - cx(Math.max(fb[0], Math.min(...f)))).toFixed(1)}" height="${H - B - T}" fill="var(--accent)" opacity=".10"/>
       <line x1="${cx(fb[0]).toFixed(1)}" x2="${cx(fb[0]).toFixed(1)}" y1="${T}" y2="${H - B}" stroke="var(--accent)" stroke-width="1" stroke-dasharray="3 3"/>
       <line x1="${cx(fb[1]).toFixed(1)}" x2="${cx(fb[1]).toFixed(1)}" y1="${T}" y2="${H - B}" stroke="var(--accent)" stroke-width="1" stroke-dasharray="3 3"/>`
    : "";
  const ticks = [250, 500, 1000, 2000, 4000, 8000, 16000]
    .filter(t => Math.log10(t) >= a - 1e-9 && Math.log10(t) <= b + 1e-9)
    .map(t => `<text x="${sx(t).toFixed(1)}" y="${H - 9}" font-size="10" text-anchor="middle" fill="var(--label)">${t >= 1000 ? t / 1000 + "k" : t}</text>`).join("");
  const yt = [0, 45, 90, 135, 180].map(v => `<text x="${L - 4}" y="${sy(v) + 3}" font-size="10" text-anchor="end" fill="var(--label)">${v}°</text>
    <line x1="${L}" x2="${W - R}" y1="${sy(v)}" y2="${sy(v)}" stroke="var(--rule)" stroke-width=".4"/>`).join("");
  const hY = c.main_lobe_h_deg || c.bw_h_deg, vY = c.main_lobe_v_deg || c.bw_v_deg;
  const hC = c.main_lobe_h_deg ? c.main_lobe_h_censored : null;
  const vC = c.main_lobe_v_deg ? c.main_lobe_v_censored : null;
  const label = "beam width versus frequency with the goal corridor shaded"
    + (finding ? `; the band of "${diFindingTitle(finding)}" is marked` : "");
  return `<svg class="di-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}">
    ${yt}${area("h", "var(--cat-1)")}${area("v", "var(--cat-2)")}${mark}
    ${series(hY, hC, "var(--cat-1)")}${series(vY, vC, "var(--cat-2)")}${ticks}</svg>
  <p class="di-help"><span style="color:var(--cat-1)">■ horizontal</span> <span style="color:var(--cat-2)">■ vertical</span>
    −6 dB width at each <b>stored</b> frequency (${f.length} points, ${diFreq(f[0])}–${diFreq(f[f.length - 1])}; lines only join samples).
    Shaded = the goal's corridor per plane, drawn straight between its anchors. Hollow markers = the lobe is wider than the cut, so the number is only a lower bound.</p>`;
}

export function numbersTableHtml(finding) {
  if (!finding) return "";
  const measured = finding.measure || {};
  const entries = Array.isArray(finding.bins) && finding.bins.length ? finding.bins : (measured.detached_bins || []);
  if (!entries.length) {
    const values = Object.entries(measured).filter(([, v]) => typeof v === "number" || typeof v === "string");
    return values.length ? `<div class="di-tblwrap"><table class="di-tbl"><caption>Recorded measurements</caption><tbody>${values.map(([k, v]) => `<tr><th>${esc(k.replace(/_/g, " "))}</th><td>${esc(v)}</td></tr>`).join("")}</tbody></table></div>` : "";
  }
  const unit = measured.unit;
  const rows = entries.map(x => `<tr data-bin-state="${esc(x.state || "")}">
      <td data-label="frequency" class="num">${esc(diFreq(x.f_hz))}</td>
      <td data-label="width" class="num">${diNum(x.value ?? x.level_db ?? x.peak_db, unit || (x.level_db != null || x.peak_db != null ? "dB" : ""))}${x.censored ? " (lower bound)" : ""}</td>
      <td data-label="lowest" class="num">${diNum(x.lo, unit)}</td>
      <td data-label="highest" class="num">${diNum(x.hi, unit)}</td>
      <td data-label="state">${esc(DI_BIN_STATE[x.state] || x.state || "not stored")}</td></tr>`).join("");
  return `<div class="di-tblwrap"><table class="di-tbl">
    <caption>Every stored frequency in ${esc(diBand(finding.band_hz))}${finding.measure?.n_indeterminate ? `; ${finding.measure.n_indeterminate} could not be decided` : ""}.</caption>
    <thead><tr><th>frequency</th><th>width${unit ? ` [${esc(unit)}]` : ""}</th><th>lowest</th><th>highest</th><th>state</th></tr></thead>
    <tbody>${rows}</tbody></table></div>`;
}

// ---------------------------------------------------------------- investigations and omitted operators

export function investigationHtml(inv, caps = {}, findings = []) {
  if (!inv || !inv.id) return "";
  const op = inv.operator || {}, au = inv.authority || {}, fe = inv.feasibility || {};
  const pr = inv.precedents || {}, byGrade = pr.by_grade || {}, byDir = pr.by_direction || {};
  const titles = new Map((findings || []).map(f => [f.id, diFindingTitle(f)]));
  const type = DI_TYPE[inv.type] || inv.type || "Investigation";
  const addresses = (inv.addresses || []).map(id => titles.get(id) || id);
  const actions = inv.actions || {};
  const showPrec = actions.precedents === true && caps?.index?.status === "ok";
  const showPreview = actions.preview === true && caps?.preview_post === true;
  const showPlan = actions.plan === true && caps?.plan_post === true;
  const showDraft = actions.draft === true && caps?.draft_from_plan === true;
  const showVerify = inv.type === "verify_first" && caps?.routes?.exact_parent_refine === true;
  const nPrec = Object.values(byGrade).reduce((t, v) => t + (+v || 0), 0);
  const gradeTxt = Object.entries(byGrade).filter(([, n]) => n).map(([g, n]) => `${g} ${n}`).join(", ");
  const dirTxt = Object.entries(byDir).filter(([, n]) => n)
    .map(([d, n]) => `${n} ${d.replace(/_/g, " ")}`).join(", ");
  const doseTxt = (op.doses || []).map(d => diDose(d, op.unit)).join(", ");
  const step = fe.feasible_unit_step || {};
  const stepTxt = (step.plus != null || step.minus != null)
    ? `${step.plus != null ? "+" + (+step.plus).toFixed(2) : "—"} / ${step.minus != null ? "-" + (+step.minus).toFixed(2) : "—"} of its range` : "";
  const rk = inv.rank_key || {};
  const rankTxt = [
    rk.evidence != null ? `evidence ${rk.evidence}` : "",
    rk.precedent ? (DI_GRADE[rk.precedent] || rk.precedent) : "",
    rk.authority ? (DI_AUTHORITY[rk.authority] || rk.authority) : "",
    rk.route ? (DI_ROUTE[rk.route] || rk.route) : "",
    rk.contrary != null ? `${rk.contrary} against` : "",
    rk.cost != null ? `${rk.cost} solves` : "",
  ].filter(Boolean).join(" · ");
  const notAvail = [];
  if (actions.preview !== true) notAvail.push("Geometry preview: this operator has no preview.");
  else if (!caps?.preview_post) notAvail.push("Geometry preview: not part of this build.");
  if (actions.plan !== true) notAvail.push("Experiment plan: not supported for this operator.");
  else if (!caps?.plan_post) notAvail.push("Experiment plan: not part of this build.");
  if (actions.draft === true && !caps?.draft_from_plan)
    notAvail.push("Saving an experiment draft: not part of this build (plans stay downloads).");
  if (actions.precedents === true && caps?.index?.status !== "ok")
    notAvail.push("Earlier experiments: the companion index for this generation is not built.");
  return `<article class="di-inv" data-inv-id="${esc(inv.id)}" data-inv-type="${esc(inv.type || "")}">
    <h4 class="di-inv-head">${esc(type)}${op.knob ? `: ${esc(op.role || op.knob)} (${esc(op.knob)})` : ""}</h4>
    ${addresses.length ? `<p>Addresses: ${addresses.map(esc).join("; ")}</p>` : ""}
    ${(inv.mechanism_ids || []).length ? `<p class="di-help">Causes considered: ${inv.mechanism_ids.map(esc).join(", ")}</p>` : ""}
    ${inv.why ? `<p>${esc(inv.why)}</p>` : ""}
    <p>Effect: ${esc(DI_AUTHORITY[au.status] || au.status || "not recorded")}${au.rms_mm_per_unit != null ? `, ${diTrim(au.rms_mm_per_unit, 2)} mm RMS per unit` : ""}${au.evaluated_at ? ` (evaluated at the ${esc(au.evaluated_at)})` : ""}.</p>
    ${nPrec ? `<p>Earlier experiments: ${nPrec}${gradeTxt ? ` (${gradeTxt})` : ""}${dirTxt ? ` · directions: ${dirTxt}` : ""}.</p>` : `<p>Earlier experiments: none found for this operator.</p>`}
    <p>Route: ${esc(DI_ROUTE[fe.route] || fe.route || "not recorded")}.${stepTxt ? ` Legal step: ${stepTxt}.` : ""}</p>
    ${doseTxt ? `<p>Proposed doses: ${doseTxt}${inv.expected?.direction === "two_sided_test" ? " (two-sided: no sign is assumed)" : ""}.</p>` : ""}
    ${inv.expected?.direction ? `<p class="di-help">Expectation, not a result: ${esc(DI_PREDICT[inv.expected.direction] || inv.expected.direction)}.</p>` : ""}
    ${(inv.expected?.tradeoffs || []).length ? `<p>Watch for: ${inv.expected.tradeoffs.map(esc).join(" · ")}.</p>` : ""}
    ${(fe.notes || []).length ? `<p class="di-help">Notes: ${fe.notes.map(esc).join(" · ")}</p>` : ""}
    ${rankTxt ? `<p class="di-key">Order key: ${esc(rankTxt)}</p>` : ""}
    <p class="di-finding-actions">
      ${showPrec ? `<button type="button" class="btn" data-di-precedents="${esc(inv.id)}" aria-expanded="false">Earlier experiments (${nPrec})</button>` : ""}
      ${showPreview ? `<button type="button" class="btn" data-di-preview="${esc(inv.id)}">Preview geometry</button>` : ""}
      ${showPlan ? `<button type="button" class="btn" data-di-plan="${esc(inv.id)}">Draft experiment plan</button>` : ""}
      ${showDraft ? `<button type="button" class="btn" data-di-draft="${esc(inv.id)}">Save as experiment draft</button>` : ""}
      ${showVerify ? `<button type="button" class="btn" data-di-verify="1">Verify this horn…</button>` : ""}
    </p>
    ${notAvail.length ? `<ul class="di-hyps di-help">${notAvail.map(t => `<li>${esc(t)}</li>`).join("")}</ul>` : ""}
  </article>`;
}

export function omittedHtml(list) {
  const rows = Array.isArray(list) ? list : [];
  if (!rows.length) return "";
  return `<details class="di-hyp-group"><summary>Not offered (${rows.length})</summary>
    <ul class="di-hyps">${rows.map(o => `<li>${esc(o.operator || "operator")} — ${esc(o.reason || "reason not recorded")}</li>`).join("")}</ul>
  </details>`;
}

// The panel around the cards: fixed heading, then the ordered cards, then the omitted list.
export function investigationsHtml(list, caps = {}, findings = [], omitted = []) {
  const items = Array.isArray(list) ? list : [];
  return `<section class="di-invs" aria-label="What to investigate">
    <h3 class="di-inv-head">What to investigate</h3>
    ${items.length ? items.map(inv => investigationHtml(inv, caps, findings)).join("")
      : `<p class="di-help">Nothing supported to investigate against this goal.</p>`}
    ${omittedHtml(omitted)}
  </section>`;
}

// ---------------------------------------------------------------- precedents

export function precedentsHtml(set, q = null) {
  if (!set) return "";
  const gen = set.index?.generation || null;
  const items = Array.isArray(set.items) ? set.items : [];
  const counts = set.counts || {};
  const comp = c => {
    const ticks = [["family", "family"], ["conv_key", "source convention"], ["grid", "frequency grid"],
                   ["tier", "fidelity tier"], ["brief_sha", "brief"]];
    const bits = ticks.map(([k, label]) => c?.[k] === true ? `✓ ${label}`
      : c?.[k] === false ? `✗ ${label}` : `? ${label} not recorded`);
    for (const [k, label] of [["mesh_policy", "mesh policy"], ["solver_sha", "solver version"]]) {
      const v = c?.[k];
      bits.push(v === true ? `✓ ${label}` : v === false ? `✗ ${label}` : `? ${label} unknown`);
    }
    return bits.join(" · ");
  };
  const rows = items.map(x => {
    const p = x.parent || {}, ch = x.child || {}, o = x.outcome || {}, ed = x.edit || {};
    const dir = o.direction || "not_measured";
    const rowClass = dir === "away_from_target" || dir === "mixed" ? "di-prec-bad" : "";
    return `<tr class="${rowClass}" data-pr-id="${esc(x.id || "")}" data-grade="${esc(x.grade || "")}" data-direction="${esc(dir)}">
      <td data-label="grade"><b>${esc(x.grade || "?")}</b><br><span class="di-help">${esc(DI_GRADE[x.grade] || "grade not defined")}</span></td>
      <td data-label="relation"><span class="di-help">${esc(DI_RELATION[x.relationship] || x.relationship || "not recorded")}</span></td>
      <td data-label="pair"><a href="${esc(diHref(q, p.key || "", gen))}">${esc(p.design_hash || p.key || "parent")}</a>
        → <a href="${esc(diHref(q, ch.key || "", gen))}">${esc(ch.design_hash || ch.key || "child")}</a>
        <br><span class="di-help">${esc(p.tier || "?")} → ${esc(ch.tier || "?")}</span></td>
      <td data-label="what changed">${esc(ed.operator || "edit not recorded")}${ed.delta ? `: ${Object.entries(ed.delta).map(([k, v]) => `${esc(k)} ${diSigned(v, "")}`).join(", ")}` : ""}
        ${ed.dominance?.dominant_unit_step != null ? `<br><span class="di-help">dominant step ${diTrim(ed.dominance.dominant_unit_step, 3)} of a unit${ed.dominance.max_other_unit_step != null ? `, other knobs ≤ ${diTrim(ed.dominance.max_other_unit_step, 3)}` : ""}</span>` : ""}
        ${ed.realized?.status && ed.realized.status !== "computed" ? `<br><span class="di-help">realised change ${esc(ed.realized.status.replace(/_/g, " "))}</span>` : ""}</td>
      <td data-label="compatibility"><span class="di-help">${comp(x.compatibility)}</span></td>
      <td data-label="outcome">${esc((o.plane || "") ? o.plane.toUpperCase() : "")} ${esc(o.metric || "metric not recorded")} ${esc(diBand(o.band_hz))}:
        ${o.delta_mean != null ? `${diSigned(o.delta_mean, o.unit)} mean, ` : ""}${esc(DI_DIRECTION[dir] || dir)}
        ${o.margin_basis ? `<br><span class="di-help">${esc(o.margin_basis)}</span>` : ""}</td>
      <td><button type="button" class="btn" data-di-tray="${esc(p.key || "")}" data-di-tray-partner="${esc(ch.key || "")}">Add both to compare</button></td>
    </tr>`;
  }).join("");
  return `<section class="di-prec" aria-label="Earlier experiments like this">
    <p class="di-help">${counts.positive ?? 0} positive · ${counts.negative ?? 0} negative · ${counts.inconclusive ?? 0} inconclusive.
      Negative and inconclusive rows are shown with the rest. Index: ${esc(set.index?.status || "not reported")}${set.index?.manifest_digest ? ` (${esc(String(set.index.manifest_digest).slice(0, 12))})` : ""}.</p>
    ${items.length ? `<div class="di-tblwrap"><table class="di-tbl">
      <thead><tr><th>grade</th><th>relation</th><th>pair</th><th>what changed</th><th>compatibility</th><th>outcome</th><th></th></tr></thead>
      <tbody>${rows}</tbody></table></div><div data-di-comparison tabindex="-1"></div>` : `<p class="di-help">No earlier experiments were found for this operator.</p>`}
    ${(set.excluded || []).length ? `<details class="di-hyp-group"><summary>Excluded pairs (${set.excluded.length})</summary>
      <ul class="di-hyps">${set.excluded.map(e => `<li>${esc(e.reason || "reason not recorded")} — ${e.n ?? "?"}</li>`).join("")}</ul></details>` : ""}
  </section>`;
}

// ---------------------------------------------------------------- DI4 geometry preview

export function previewOptionsHtml(data) {
  const ops = data.operators || [];
  if (!ops.length) return '<p class="di-help">No eligible scalar search parameters for this parent.</p>';
  return '<form data-di-geometry-form class="di-plan-editor"><p class="di-help">Unranked geometry inspection, not an acoustic recommendation. Change one registered parameter within its original bounds.</p>' +
    '<label>Parameter <select name="op">' + ops.map(op => '<option value="' + esc(op.id) + '">' + esc(op.label) + ' (' + esc(op.id) + ')</option>').join("") + '</select></label>' +
    '<p data-di-geometry-bounds class="di-help"></p><label>Signed dose <input name="dose" type="number" step="any" required></label> ' +
    '<button type="submit" class="btn">Preview changed geometry</button></form><div data-di-geometry-output aria-live="polite"></div>';
}

export function geometryDiffHtml(preview) {
  if (!preview) return "";
  const g = preview.geometry || {};
  const meridians = g.meridians || {};
  const svg = plane => {
    const m = meridians[plane] || {};
    const par = Array.isArray(m.parent) ? m.parent : [], chi = Array.isArray(m.child) ? m.child : [];
    if (!par.length && !chi.length) return `<p class="di-help">No ${plane.toUpperCase()} meridian recorded.</p>`;
    const W = 320, Hh = 220, P = 26;
    const all = [...par, ...chi].filter(p => Array.isArray(p) && p.length >= 2);
    const xs = all.map(p => +p[0]), ys = all.map(p => +p[1]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const scale = Math.min((W - 2 * P) / ((x1 - x0) || 1), (Hh - 2 * P) / ((y1 - y0) || 1));
    const sx = v => P + (v - x0) * scale;
    const sy = v => Hh - P - (v - y0) * scale;
    const line = (pts, col, dash) => pts.length < 2
      ? pts.map(p => `<circle cx="${sx(+p[0]).toFixed(1)}" cy="${sy(+p[1]).toFixed(1)}" r="2.4" fill="${col}"/>`).join("")
      : `<polyline fill="none" stroke="${col}" stroke-width="1.6"${dash ? ` stroke-dasharray="${dash}"` : ""} points="${pts.map(p => `${sx(+p[0]).toFixed(1)},${sy(+p[1]).toFixed(1)}`).join(" ")}"/>`;
    return `<svg class="di-svg" viewBox="0 0 ${W} ${Hh}" role="img" aria-label="${plane.toUpperCase()} meridian: parent solid, child dashed">
      ${line(par, "var(--ink)", "")}${line(chi, "var(--warn)", "5 3")}
      <text x="${P}" y="${Hh - 8}" font-size="10" fill="var(--label)">axial position, mm</text>
      <text x="6" y="${P}" font-size="10" fill="var(--label)">radius, mm</text></svg>`;
  };
  const deltas = g.descriptor_deltas || {};
  const deltaRows = Object.entries(deltas).map(([k, v]) => {
    const unit = k.endsWith("_mm") ? "mm" : k.endsWith("_deg") ? "deg" : k.endsWith("_l") ? "l" : "";
    return `<tr><td data-label="descriptor">${esc(k.replace(/_/g, " "))}</td>
      <td data-label="change" class="num">${diSigned(v, unit)}</td></tr>`;
  }).join("");
  const validity = preview.validity || {};
  const validRows = Object.entries(validity).map(([k, v]) => `<li>${esc(k.replace(/_/g, " "))}: ${esc(String(v))}</li>`).join("");
  return `<section class="di-preview" aria-label="geometry preview">
    <p class="di-banner" role="note">Geometry preview only: not the mesh, not an acoustic result</p>
    ${(preview.warnings || []).length ? '<p class="di-caveats"><b>Warnings:</b> ' + preview.warnings.map(esc).join(" · ") + '</p>' : ""}
    ${preview.child?.design_hash ? '<p class="di-help">Parent: <span class="di-mono">' + esc(preview.parent?.design_hash || "?") + '</span> · Child: <span class="di-mono">' + esc(preview.child.design_hash) + '</span></p>' : ""}
    ${preview.route?.gap ? '<p class="di-help">' + esc(preview.route.gap) + '</p>' : ""}
    <div class="di-prev-grid">
      <figure><figcaption class="di-help">Horizontal meridian (parent solid, child dashed)</figcaption>${svg("h")}</figure>
      <figure><figcaption class="di-help">Vertical meridian (parent solid, child dashed)</figcaption>${svg("v")}</figure>
    </div>
    <p class="di-help">Dose ${esc(preview.dose ?? "?")} on ${esc(preview.operator?.id || "the operator")} · worst movement ${diSigned(g.max_displacement_mm, "mm")} ·
      RMS wall movement ${diSigned(g.rms_wall_displacement_mm, "mm")} · throat ring ${diSigned(g.throat_ring_moved_mm, "mm")}.</p>
    ${deltaRows ? `<div class="di-tblwrap"><table class="di-tbl"><caption>How the shared shape descriptors move</caption>
      <thead><tr><th>descriptor</th><th>change</th></tr></thead><tbody>${deltaRows}</tbody></table></div>` : ""}
    ${validRows ? `<ul class="di-hyps di-help">${validRows}</ul>` : ""}
    ${(preview.not_claimed || []).length ? `<p class="di-help">Not claimed: ${preview.not_claimed.map(esc).join(" · ")}.</p>` : ""}

  </section>`;
}

// ---------------------------------------------------------------- experiment plan (draft only)

// The server is the authority for legal doses and plan identity.
export function planEditorHtml(plan, investigation) {
  const op = investigation?.operator || {};
  const step = investigation?.feasibility?.feasible_unit_step || {};
  if (!op.id?.startsWith("knob:") || op.id !== plan.operator?.id) return "";
  if (!Number.isFinite(step.plus) || !Number.isFinite(step.minus) ||
      !Array.isArray(op.source_span) || op.source_span.length !== 2 ||
      !op.source_span.every(Number.isFinite) || op.source_span[1] <= op.source_span[0])
    return '<p class="di-help">Custom doses unavailable: no verified feasible step and source span. The suggested draft remains unchanged.</p>';
  const arms = (plan.arms || []).filter(a => a.role === "treatment");
  const remesh = (plan.arms || []).some(a => a.role === "remesh_noise");
  const unit = op.unit || "parameter units";
  return '<form class="di-plan-editor" data-di-plan-editor>' +
    '<h4>Edit treatment arms</h4><p class="di-help">Signed changes from the archived parent, not absolute values. Parent: ' +
    esc(op.parent_value ?? "unknown") + ' ' + esc(unit) + '. Keep a two-sided test unless there is evidence for a one-sided test. The stored baseline and same-route control remain in the plan.</p>' +
    '<p class="di-help">Suggested deltas: ' + esc((op.doses || []).join(", ")) + ' ' + esc(unit) +
    '. The server checks the original search box, feasible steps and hard limits.</p>' +
    '<div class="di-plan-actions">' + Array.from({length:4}, (_, i) =>
      '<label class="di-help">Treatment ' + (i+1) + ' (' + esc(unit) + ') <input type="number" step="any" name="dose" value="' +
      esc(arms[i]?.dose ?? "") + '" style="width:8em"></label>').join("") + '</div>' +
    '<p><label><input type="checkbox" name="remesh"' + (remesh ? ' checked' : '') +
    '> Include optional remesh-noise arm</label></p>' +
    '<p class="di-help">Noise floor is unknown until calibrated. Removing the optional arm does not establish a noise floor.</p>' +
    '<p class="di-plan-actions"><button type="submit" class="btn">Recalculate draft</button></p>' +
    '<p class="di-help" data-di-plan-edit-status role="status">Downloads contain the last server-validated draft, not unsaved edits.</p></form>';
}

export function setupCheckHtml(data) {
  const arms = data.arms || [];
  return '<section class="di-inv"><h4>Configuration checks (scratch only)</h4><p class="di-banner">'+
    esc(data.ready_to_save ? "Checks complete. These configurations can be saved; saving does not run them." : "Preview-only route. These configurations cannot be published or run.")+'</p>'+
    '<p class="di-help">Approval digest: <span class="di-mono">'+esc(data.approval_digest || "?")+'</span></p>'+
    arms.map(a=>'<details><summary>'+esc(a.role)+' · '+esc(a.name)+' · '+esc(a.design_hash)+'</summary><p>'+
      Object.entries(a.checks || {}).map(([k,v])=>esc(k)+": "+(v===true?"pass":"not passed")).join(" · ")+'</p>'+
      '<p>'+esc((a.warnings || []).join(" · "))+'</p><pre>'+esc(a.yaml || "")+'</pre></details>').join("")+
    (data.notes || []).map(n=>'<p class="di-help">'+esc(n)+'</p>').join("")+
    (data.ready_to_save ? '<p><button type="button" class="btn" data-di-setup-save="'+esc(data.approval_digest || "")+'">Save experiment configurations</button></p>'+
      '<p class="di-help" data-di-save-status role="status">Saving first meshes every arm on the CPU, then writes the files under examples/explorer.</p>' : "")+'</section>';
}

export function planHtml(plan, investigation = null, setupCheck = false) {
  if (!plan || !plan.id) return "";
  const roleWords = {baseline_stored: "Stored baseline", same_route_control: "Same-route control",
                     treatment: "Treatment", remesh_noise: "Remesh noise"};
  const arms = Array.isArray(plan.arms) ? plan.arms : [];
  const armRows = arms.map((a, i) => {
    const change = a.params_change && Object.keys(a.params_change).length
      ? Object.entries(a.params_change).map(([k, v]) => `${k} = ${diTrim(v, 3)}`).join(", ")
      : "no parameter change";
    const id = a.identity?.design_hash || a.expected_design_hash || a.design_hash || "not computed yet";
    return `<tr data-arm-role="${esc(a.role || "")}">
      <td data-label="arm">${i + 1}</td>
      <td data-label="role">${esc(roleWords[a.role] || a.role || "role not recorded")}${a.optional ? ' <span class="di-pill">optional</span>' : ""}</td>
      <td data-label="dose" class="num">${a.dose != null ? diSigned(a.dose, "") : "—"}</td>
      <td data-label="change" class="di-mono">${esc(change)}</td>
      <td data-label="solves">${a.solve === true ? "solve" : a.solve === false ? "no solve (stored)" : esc(String(a.solve ?? "not recorded").replace(/_/g, " "))}</td>
      <td data-label="identity" class="di-mono">${esc(id)}${a.why ? `<br><span class="di-help">${esc(a.why)}</span>` : ""}</td></tr>`;
  }).join("");
  const meas = plan.measurement || {};
  const primary = meas.primary || {};
  const adverse = Array.isArray(meas.adverse) ? meas.adverse : [];
  const acc = plan.acceptance || {};
  const budget = plan.budget || {};
  const prov = plan.provenance || {};
  const hyp = plan.hypothesis || {};
  const close = '<p><button type="button" class="btn" data-di-close-result>Close details</button></p>';
  const scratchCheck = setupCheck && plan.operator?.id?.startsWith("knob:") &&
    ["exact_parent_refine", "changed_child_run", "changed_child_preview_only"].includes(plan.route?.mode);
  const hasRemesh = arms.some(a => a.role === "remesh_noise");
  return `<section class="di-plan" aria-label="experiment plan">
    <h3 class="di-inv-head" tabindex="-1">Experiment plan (draft: nothing runs from this page)</h3>
    ${close}
    <p class="di-banner" role="note">Draft: nothing runs from this page</p>
    <p>Status: ${esc(String(plan.status || "draft").replace(/_/g, " "))} · plan <span class="di-mono">${esc(plan.id)}</span>
      · digest <span class="di-mono">${esc(String(plan.plan_digest || "not recorded").slice(0, 16))}</span></p>
    <h4>Hypothesis</h4>
    <p>${esc(hyp.statement || "statement not recorded")}</p>
    <p class="di-help">Causes considered: ${(hyp.mechanism_ids || []).map(esc).join(", ") || "none recorded"} ·
      Expectation, not a result: ${esc(DI_PREDICT[hyp.predicted_direction] || hyp.predicted_direction || "not recorded")}.</p>
    <p class="di-help">Falsifier: ${esc(hyp.falsifier || "not recorded")}</p>
    <h4>Arms</h4>
    <div class="di-tblwrap"><table class="di-tbl"><thead><tr><th>#</th><th>role</th><th>dose</th><th>parameter change</th><th>solves</th><th>identity</th></tr></thead>
      <tbody>${armRows}</tbody></table></div>
    ${planEditorHtml(plan, investigation)}
    ${scratchCheck ? (hasRemesh
      ? '<p class="di-help">To check configurations, explicitly omit the optional remesh-noise arm and recalculate the draft. Its route is not validated; the noise floor remains unknown.</p>'
      : '<p><button type="button" class="btn" data-di-setup-check>Check experiment configurations</button></p><div data-di-setup-result aria-live="polite"></div><p class="di-help">The check writes nothing permanent and runs no solver.</p>') : ""}
    <h4>Held constant</h4>
    <p>${(plan.held_constant || []).map(h => `<span class="di-chip">${esc(h)}</span>`).join(" ") || "not recorded"}</p>
    <h4>Measurement</h4>
    <p>Primary: ${esc(primary.metric || "not recorded")}${primary.plane ? ` (${esc(primary.plane)})` : ""} in ${esc(diBand(primary.band_hz))}.</p>
    ${adverse.length ? `<p>Also watch: ${adverse.map(a => `${esc(a.metric || "metric")} in ${esc(diBand(a.band_hz))}`).join(" · ")}.</p>` : ""}
    <p>Acceptance: ${esc(acc.margin || "not recorded")} · noise floor: ${acc.noise_floor != null ? diNum(acc.noise_floor, "deg") : "not known"} (${esc(acc.noise_floor_source || "source not recorded")}).</p>
    <h4>Fidelity, budget and unknowns</h4>
    <p>Screen: ${esc(plan.fidelity?.screen || "not recorded")} · Verify: ${esc(plan.fidelity?.verify || "not recorded")}.</p>
    <p>Budget: ${budget.solves ?? "?"} solves · GPU time: ${budget.gpu_minutes_estimate != null ? diTrim(budget.gpu_minutes_estimate, 0) + " min" : "not known"} (${esc(budget.basis || "basis not recorded")}).</p>
    <p>Still unknown: ${(plan.unknowns || []).map(esc).join(" · ") || "none listed"}.</p>
    ${plan.route ? `<p>Route: ${esc(DI_ROUTE[plan.route.mode] || plan.route.mode || "not recorded")}${plan.route.supported === false ? ` — ${esc(plan.route.gap || "not supported yet")}` : ""}.</p>` : ""}
    ${(plan.evidence || []).length ? `<p class="di-help">Evidence: ${plan.evidence.map(esc).join(" · ")}</p>` : ""}
    <h4>Provenance</h4>
    <dl class="di-help">
      <dt>Generation</dt><dd class="di-mono">${esc(prov.generation || "not recorded")}</dd>
      <dt>Snapshot content identity</dt><dd class="di-mono">${esc(prov.snapshot_content_identity || "not recorded")}</dd>
      <dt>Index manifest</dt><dd class="di-mono">${esc(prov.index_manifest_digest || "not recorded")}</dd>
      <dt>Rulebook / code</dt><dd class="di-mono">${esc(prov.code?.rulebook || "not recorded")} · ${esc(prov.code?.package_git_sha || "not recorded")}</dd>
    </dl>
    <p class="di-plan-actions">
      <button type="button" class="btn" data-di-plan-download="${esc(plan.id)}"><b>Download plan (JSON)</b></button>
      <button type="button" class="btn" data-di-plan-copy="${esc(plan.id)}">Copy summary</button>
    </p>
    <p class="di-help">Approval required: ${esc(plan.approval?.required || "owner")}${plan.approval?.granted ? " (granted)" : " (not granted)"}.
      This object cannot launch anything.</p>
    ${close}
  </section>`;
}

// ---------------------------------------------------------------- history

/** `related: false` leaves out what the page already shows itself: other solves of the shape, and searches from it. */
export function historyHtml(h, q = null, {related = true} = {}) {
  if (!h) return "";
  const idx = h.index || {};
  const came = h.came_from || {};
  const lp = came.launchpad;
  const warm = Array.isArray(came.warm_start_sources) ? came.warm_start_sources : [];
  const descendants = Array.isArray(h.descendants) ? h.descendants : [];
  const same = Array.isArray(h.same_geometry) ? h.same_geometry : [];
  const experiments = Array.isArray(h.experiments) ? h.experiments : [];
  const lpText = lp?.status === "unavailable"
    ? `Earlier search provenance unavailable${lp.reason ? `: ${esc(lp.reason)}` : "."}`
    : lp?.experiment_status
    ? 'Experiment setup '+esc(lp.arm_role || "unknown role")+' · '+esc(lp.experiment_status)+' · '+esc(lp.observed_arm?.status || "unbound")+
      (lp.observed_arm?.reason ? ' · '+esc(lp.observed_arm.reason) : ' · provenance only, not causal evidence')
    : lp
    ? `A search started from ${lp.design_hash || lp.parent_key ? `horn ${esc(lp.design_hash || lp.parent_key)}'s page` : "another horn's page"}
       ${lp.setup ? `(setup <span class="di-mono">${esc(lp.setup)}</span>${lp.setup_changed ? ", edited after saving" : ""})` : ""}`
    : "";
  const indexNote = idx.status === "ok"
    ? `<p class="di-help">History index for this index generation: ${esc(idx.status)}${idx.built_utc ? ` · built ${esc(idx.built_utc)}` : ""}.</p>`
    : `<p class="di-note">History beyond "Came from" needs the companion index for this generation.
        Build it once (CPU only): ${idx.build_command ? `<code class="di-mono">${esc(idx.build_command)}</code>` : "the build command is not reported."}</p>`;
  return `<section class="di-history" aria-label="history">
    <h3 class="di-inv-head">Came from</h3>
    ${lpText || warm.length ? `<ul class="di-hyps">
      ${lpText ? `<li>${lpText} ${lp.parent_key ? `<a href="${esc(diHref(q, lp.parent_key, q?.get("gen") || null))}">Open</a>` : ""}</li>` : ""}
      ${warm.length ? `<li>Warm start from ${warm.length} earlier run${warm.length === 1 ? "" : "s"}
        (${warm.reduce((t, w) => t + (w.source_design_hashes || []).length, 0)} designs):
        ${warm.map(w => `<span class="di-mono">${esc(w.run || "run not recorded")}</span>`).join(", ")}</li>` : ""}
      </ul>` : `<p class="di-help">No earlier search or warm start is recorded for this horn.</p>`}
    ${!related ? "" : `<h3 class="di-inv-head">Searches started from this horn</h3>
    ${descendants.length ? `<div class="di-tblwrap"><table class="di-tbl">
      <thead><tr><th>run</th><th>how it relates</th><th>horns</th><th>top horn in that run</th><th>setup</th><th>setup edited?</th></tr></thead>
      <tbody>${descendants.map(d => `<tr data-relationship="${esc(d.relationship || "")}">
        <td data-label="run" class="di-mono">${esc(d.run || "not recorded")}</td>
        <td data-label="how it relates">${esc(DI_RELATION[d.relationship] || d.relationship || "not recorded")}</td>
        <td data-label="horns" class="num">${d.n_observations ?? "?"}</td>
        <td data-label="top horn in that run">${d.best_key ? `<a href="${esc(diHref(q, d.best_key, q?.get("gen") || null))}">Open</a>` : "not recorded"}</td>
        <td data-label="setup" class="di-mono">${esc(d.setup || "not recorded")}</td>
        <td data-label="setup edited?">${d.setup_changed === true ? "yes, edited after saving" : d.setup_changed === false ? "no" : "not recorded"}</td>
      </tr>`).join("")}</tbody></table></div>` : `<p class="di-help">${idx.status === "ok" ? "No search was started from this horn." : "Search descendants unavailable until the companion index is built."}</p>`}
    <h3 class="di-inv-head">Same shape, other solves</h3>
    ${same.length ? `<ul class="di-hyps">${same.map(s => `<li>${esc(DI_RELATION[s.relationship] || s.relationship || "not recorded")}
      ${s.tier ? `(${esc(s.tier)})` : ""}${s.solver_sha ? `, solver ${esc(String(s.solver_sha).slice(0, 10))}` : ""} —
      <a href="${esc(diHref(q, s.key || "", q?.get("gen") || null))}">Open</a></li>`).join("")}</ul>`
      : `<p class="di-help">${idx.status === "ok" ? "No other solve of this shape is recorded." : "Other solves unavailable until the companion index is built."}</p>`}`}
    <h3 class="di-inv-head">Experiments this horn is part of</h3>
    ${experiments.length ? `<ul class="di-hyps">${experiments.map(e => `<li>${esc(e.role || "role not recorded")} · experiment ${esc(e.experiment_id || "not recorded")}
      · <span class="di-mono">${esc(e.manifest || "")}</span>${e.provenance_only ? ' · unreviewed setup provenance only; no matched-control claim' : ""}${e.other_key ? ' · <a href="'+esc(diHref(q,e.other_key,q?.get("gen")||null))+'">Open related horn</a>' : ""}${e.href ? ` — <a href="${esc(e.href)}">evidence</a>` : ""}</li>`).join("")}</ul>`
      : `<p class="di-help">${idx.status === "ok" ? "No reviewed experiment lists this horn." : "Experiments unavailable until the companion index is built."}</p>`}
    ${indexNote}
  </section>`;
}

// Live panel controller. Requests are scoped to a navigation; no action here starts a job.
let diSeq = 0;
let diController = null;
const diCache = new Map();
export function cancelDI() {
  diSeq++;
  if (diController) diController.abort();
  diController = null;
}
if (typeof window !== "undefined") window.addEventListener("hashchange", cancelDI);
function cachePut(k, v) {
  diCache.delete(k); diCache.set(k, v);
  while (diCache.size > 8) diCache.delete(diCache.keys().next().value);
}
function diParams(q, key) {
  const p = new URLSearchParams({key, goal: q.get("goal") || "historical"});
  if (q.get("gen")) p.set("gen", q.get("gen"));
  const fields = p.get("goal") === "selection"
    ? ["band_lo", "band_hi", "h_lo", "h_hi", "v_lo", "v_hi", "max_gap_oct", "width_basis", "load_threshold"]
    : DI_GOAL_FIELDS;
  for (const field of fields) if (q.get(field)) p.set(field, q.get(field));
  return p;
}
export async function diFetch(path, signal, options = {}, preserveText = false) {
  const response = await fetch(path, {...options, signal});
  let body = {}, raw = "";
  try {
    raw = await response.text();
    body = JSON.parse(raw);
  } catch { /* show HTTP status below */ }
  if (!response.ok || body.error) {
    const e = new Error(typeof body.error === "string" ? body.error : body.message || `HTTP ${response.status}`);
    e.status = response.status; throw e;
  }
  // Do not reserialize plan numbers: JSON.stringify collapses 700.0 to 700.
  return preserveText ? {body, raw} : body;
}

/** The same horn in the newest published archive: its record and generation, or the reason there is none. */
async function publishedCopy(key, signal) {
  const build = "python -m hornlab_search.explorer build";
  let gen;
  try { gen = (await diFetch("/api/explorer/di/capabilities", signal)).index?.generation; }
  catch (e) {
    if (e.name === "AbortError" || e.status !== 404) throw e;
  }
  if (!gen) return {why: `These come from a published archive, and none has been built yet. Build one on the CPU: <code class="di-mono">${build}</code>`};
  try { return {gen, detail: await diFetch("/api/explorer/obs?" + new URLSearchParams({key, gen}), signal)}; }
  catch (e) {
    if (e.name === "AbortError" || e.status !== 404) throw e;
    const at = generationDate(gen);
    return {why: `This horn is newer than the last published archive${at ? ` (${at.toLocaleDateString(undefined, {dateStyle: "medium"})})` : ""}. Publish a new one to see it here: <code class="di-mono">${build}</code>`};
  }
}

export function missingExplorerGeneration(error, generation) {
  if (error.status !== 404 || !generation) return false;
  const message = `not found: Explorer generation ${generation} is no longer available`;
  return error.message === message || error.message === `404 ${message}`;
}

function diNavigate(q, updates) {
  const p = new URLSearchParams(q);
  for (const [k, v] of Object.entries(updates)) v == null ? p.delete(k) : p.set(k, v);
  location.hash = "#/explorer?" + p.toString();
}

/** When an archive was published, from its own name ("20261224T110720Z-..."). */
export function generationDate(gen) {
  const m = /^(\d{4})(\d\d)(\d\d)T(\d\d)(\d\d)(\d\d)Z-/.exec(gen || "");
  return m ? new Date(`${m[1]}-${m[2]}-${m[3]}T${m[4]}:${m[5]}:${m[6]}Z`) : null;
}

let tabChosen = false;            // the page is drawn again on a tab change: hand the keyboard back to the tab
/** Wire the tabs of a horn's page, and the design checks where the tab shown has a place for them. */
export function mountDI(host, q, detail, renderAuxChart, showPairComparison = null) {
  const tabs = [...host.querySelectorAll("[data-di-tab]")];
  tabs.forEach((button, i) => {
    button.addEventListener("click", () => { tabChosen = true; diNavigate(q, {tab: button.dataset.diTab}); });
    button.addEventListener("keydown", e => {
      const n = e.key === "ArrowRight" ? (i + 1) % tabs.length : e.key === "ArrowLeft" ? (i + tabs.length - 1) % tabs.length
        : e.key === "Home" ? 0 : e.key === "End" ? tabs.length - 1 : -1;
      if (n >= 0) { e.preventDefault(); tabs[n].focus(); }
    });
  });
  if (tabChosen) { tabChosen = false; tabs.find(b => b.getAttribute("aria-selected") === "true")?.focus({preventScroll: true}); }
  if (host.querySelector("[data-di-content]")) mountChecks(host, q, detail, renderAuxChart, showPairComparison);
}

/** Findings, plans and records for one horn. They only exist over a published archive, so a page showing live results
 *  reads the newest archive that holds the same horn and says which. `page` is the page's own address: a setting made
 *  here is written into it without drawing the page again. */
function mountChecks(host, page, shown, renderAuxChart, showPairComparison) {
  const seq = ++diSeq, controller = new AbortController();
  diController = controller;
  const valid = () => seq === diSeq && host.isConnected && !controller.signal.aborted;
  const tab = page.get("tab"), key = page.get("horn"), content = host.querySelector("[data-di-content]");
  let q = page, detail = shown;
  const remount = () => {
    content.replaceWith(content.cloneNode(false));      // drops this mount's listeners
    cancelDI();
    mountChecks(host, page, shown, renderAuxChart, showPairComparison);
  };
  const setAddress = updates => {
    for (const [k, v] of Object.entries(updates)) v == null ? page.delete(k) : page.set(k, v);
    history.replaceState(history.state, "", "#/explorer?" + page.toString());
    remount();
  };
  const fail = e => {
    if (!valid() || e.name === "AbortError") return;
    if (missingExplorerGeneration(e, q.get("gen"))) {
      const p = new URLSearchParams(page); p.delete("gen");
      content.innerHTML = `<p class="di-banner" role="alert">This index generation is no longer available. <a href="#/explorer?${esc(p.toString())}">Open the current index</a></p>`;
    } else content.innerHTML = `<p class="di-note" role="alert">${esc(e.message)}</p>`;
  };
  const getCached = async (name, url) => {
    const ck = name + "|" + url;
    if (diCache.has(ck)) return diCache.get(ck);
    const result = await diFetch(url, controller.signal); cachePut(ck, result); return result;
  };
  (async () => {
    try {
      if (isLiveGeneration(detail.generation)) {
        const found = await publishedCopy(key, controller.signal);
        if (!valid()) return;
        if (!found.detail) { content.innerHTML = `<p class="muted">${found.why}</p>`; return; }
        q = new URLSearchParams(page); q.set("gen", found.gen); detail = found.detail;
        const at = generationDate(found.gen), line = host.querySelector("[data-di-source]");
        content.innerHTML = `<p class="muted">${tab === "history" ? "Reading its records…" : "Working through the checks…"}</p>`;
        if (line) line.textContent = `read from the archive published ${at ? at.toLocaleString(undefined, {dateStyle: "medium", timeStyle: "short"}) : esc(found.gen)}`;
      }
      const params = diParams(q, key);
      if (tab === "history") {
        const hp = new URLSearchParams({key}); if (q.get("gen")) hp.set("gen", q.get("gen"));
        const record = await getCached("history", "/api/explorer/di/history?" + hp);
        if (valid()) content.innerHTML = record.index?.status === "ok" ? historyHtml(record, q, {related: false})
          : `<p class="muted">The companion index for this archive is not built, so its experiments and warm starts cannot be listed.${record.index?.build_command ? ` Build it once, on the CPU: <code class="di-mono">${esc(record.index.build_command)}</code>` : ""}</p>`;
        return;
      }
      const cp = new URLSearchParams(); if (q.get("gen")) cp.set("gen", q.get("gen"));
      const [caps, report] = await Promise.all([
        getCached("caps", "/api/explorer/di/capabilities?" + cp),
        getCached("improve", "/api/explorer/di/improve?" + params),
      ]);
      if (!valid()) return;
      // If the original brief cannot be resolved, select an available user goal explicitly.
      if (!q.get("goal") && report.goal?.status !== "resolved") {
        const hasSelection = ["band_lo", "band_hi", "h_lo", "h_hi", "v_lo", "v_hi"].some(k => q.get(k));
        setAddress({goal: hasSelection && caps.goals?.includes("selection") ? "selection" : "explicit"});
        return;
      }
      // Verify reuses the Overview control, which only exists for an addressable run.
      const panelCaps = {...caps, routes: {...caps.routes, exact_parent_refine: !!detail.links?.run_id && detail.observation?.tier !== "verify" && !!caps.routes?.exact_parent_refine}};
      const diag = report.diagnosis || {}, findings = diag.findings || [];
      const items = report.investigations?.items || [], omitted = report.investigations?.omitted || [];
      const otherChecks = findings.filter(f => ["not_observed", "not_applicable"].includes(f.status));
      const primary = findings.filter(f => !otherChecks.includes(f));
      const geometryTools = caps.preview_post && report.geometry_capability?.status !== "refused"
        ? '<section class="di-inv"><h3>Inspect a geometry change</h3><p class="di-help">Explore a single parameter without a mesh, solve, or acoustic prediction.</p><button type="button" class="btn" data-di-geometry-open>Load geometry parameters</button><div data-di-geometry-panel aria-live="polite"></div></section>' : "";
      const advanced = geometryTools + authorityHtml(report.authority, items);
      let selected = primary.find(f => f.status === "observed") || primary[0] || null;
      let activePlan = null, actionSeq = 0, resultTrigger = null;
      content.innerHTML = `${goalBarHtml(report.goal, caps, q)}${(q.get("goal") === "explicit") ? goalFormHtml(q) : ""}${summaryHtml(diag, caps)}${geometryCapabilityHtml(report.geometry_capability)}
        <div class="di-grid"><div><div data-di-findings>${primary.map(f => findingHtml(f, f === selected)).join("")}
          ${otherChecks.length ? `<details class="di-checks"><summary>Other checks (${otherChecks.length})</summary>${otherChecks.map(f => findingHtml(f)).join("")}</details>` : ""}</div></div>
        <div class="di-col-chart"><div data-di-chart></div><details><summary>Show numbers</summary><div data-di-numbers></div></details></div></div>
        ${investigationsHtml(items, panelCaps, findings, omitted)}<div data-di-result aria-live="polite"></div>
        ${advanced ? `<details class="di-checks"><summary>Advanced geometry tools</summary>${advanced}</details>` : ""}`;
      const grid = content.querySelector(".di-grid");
      const chart = grid.querySelector(".di-col-chart");
      const mobile = window.matchMedia("(width < 760px)");
      const singleColumn = window.matchMedia("(width < 1100px)");
      const placeChart = () => {
        const finding = grid.querySelector(".di-finding-sel");
        if (mobile.matches && finding) {
          if (chart.parentElement !== finding) finding.append(chart);
        } else if (singleColumn.matches) {
          if (grid.firstElementChild !== chart) grid.prepend(chart);
        } else if (grid.lastElementChild !== chart) grid.append(chart);
      };
      for (const query of [mobile, singleColumn]) {
        query.addEventListener("change", placeChart, {signal: controller.signal});
      }
      const draw = () => {
        const metric = selected?.rule === "R-DI" ? "di"
          : selected?.rule === "R-LOAD" || selected?.code === "REZ_RIPPLE" ? "loading" : null;
        chart.querySelector("[data-di-chart]").innerHTML = metric
          ? renderAuxChart(detail.curves, {metric, band: selected.band_hz, title: diFindingTitle(selected),
              threshold: selected.measure?.threshold ?? report.goal?.loading?.z_min}) || `<p class="di-help">No stored ${metric === "di" ? "full-sphere DI" : "throat loading"} curve for this horn.</p>`
          : diCurveSvg(detail.curves, report.goal, selected);
        content.querySelector("[data-di-numbers]").innerHTML = numbersTableHtml(selected) || `<p class="di-help">No per-frequency numbers recorded.</p>`;
        for (const card of grid.querySelectorAll("[data-finding-id]")) {
          const active = card.dataset.findingId === selected?.id;
          card.classList.toggle("di-finding-sel", active);
          const button = card.querySelector("[data-di-show]");
          button.setAttribute("aria-pressed", String(active));
          button.textContent = active ? "Shown on the chart" : "Show on chart";
        }
        placeChart();
      };
      draw();
      content.addEventListener("change", e => {
        if (e.target.matches("[data-di-goal]")) setAddress({goal: e.target.value, inv: null, pr: null});
      });
      content.querySelector("#di-goalform")?.addEventListener("submit", e => {
        e.preventDefault(); const updates = {goal: "explicit", inv: null, pr: null};
        for (const name of DI_GOAL_FIELDS) updates[name] = new FormData(e.currentTarget).get(name) || null;
        setAddress(updates);
      });
      const selectFinding = id => { selected = findings.find(f => f.id === id) || selected; draw(); };
      content.addEventListener("keydown", e => {
        if ((e.key === "Enter" || e.key === " ") && e.target.matches(".di-finding-head")) {
          e.preventDefault(); selectFinding(e.target.closest("[data-finding-id]").dataset.findingId);
        }
      });
      const closeResult = () => {
        ++actionSeq;
        activePlan = null;
        content.querySelector("[data-di-result]").innerHTML = "";
        content.querySelectorAll("[data-di-precedents]").forEach(b => b.setAttribute("aria-expanded", "false"));
        resultTrigger?.focus();
        resultTrigger = null;
      };
      const closeHtml = '<p><button type="button" class="btn" data-di-close-result>Close details</button></p>';
      let geometryOptions = null, geometrySeq = 0;
      const geometryPost = (route, extra = {}) => diFetch("/api/explorer/di/" + route, controller.signal,
        {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({key,gen:q.get("gen"),...extra})});
      const syncGeometryBounds = form => {
        const op = geometryOptions?.operators.find(x => x.id === form.elements.op.value);
        if (!op) return;
        const dose = form.elements.dose;
        dose.min = op.dose_min; dose.max = op.dose_max; dose.value = "";
        form.querySelector("[data-di-geometry-bounds]").textContent = "Parent value: " + op.parent_value +
          " " + (op.unit || "parameter units") + " · Original box dose range: " + op.dose_min.toPrecision(5) + " to " + op.dose_max.toPrecision(5);
        ++geometrySeq;
        content.querySelector("[data-di-geometry-output]").innerHTML = "";
      };
      content.addEventListener("change", e => {
        if (e.target.matches("[data-di-geometry-form] select")) syncGeometryBounds(e.target.form);
      });
      content.addEventListener("submit", async e => {
        const form = e.target.closest("[data-di-geometry-form]");
        if (!form) return;
        e.preventDefault();
        const output = content.querySelector("[data-di-geometry-output]");
        const dose = form.elements.dose.valueAsNumber;
        if (!Number.isFinite(dose)) return;
        const request = ++geometrySeq;
        output.textContent = "Generating canonical surface records…";
        try {
          const result = await geometryPost("preview",{op:form.elements.op.value,dose});
          if (valid() && request === geometrySeq) output.innerHTML = geometryDiffHtml(result);
        } catch (err) {
          if (valid() && request === geometrySeq && err.name !== "AbortError") output.textContent = err.message;
        }
      });
      const fetchPlan = (inv, overrides = {}) => {
        const goal = {kind: params.get("goal")};
        for (const [k, v] of params) if (!["key", "gen", "goal"].includes(k)) goal[k.replace(/^g_/, "")] = v;
        return diFetch("/api/explorer/di/plan", controller.signal, {method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({key, gen: q.get("gen"), goal, inv, ...overrides})}, true);
      };
      content.addEventListener("submit", async e => {
        const form = e.target.closest("[data-di-plan-editor]");
        if (!form) return;
        e.preventDefault();
        if (!activePlan) return;
        const prior = activePlan;
        const inv = items.find(i => i.id === prior.body.investigation);
        if (!inv || inv.actions?.plan !== true || panelCaps.plan_post !== true) return;
        const status = form.querySelector("[data-di-plan-edit-status]");
        const inputs = new FormData(form);
        const doses = inputs.getAll("dose").map(v => String(v).trim()).filter(Boolean).map(Number);
        if (!doses.length || doses.length > 4 || doses.some(d => !Number.isFinite(d) || d === 0) ||
            new Set(doses).size !== doses.length) {
          status.textContent = "Enter 1–4 distinct, finite, non-zero treatment doses. The previous validated draft is unchanged.";
          return;
        }
        const request = ++actionSeq;
        const stillCurrent = () => valid() && request === actionSeq;
        const submit = form.querySelector("button[type=submit]");
        submit.disabled = true;
        activePlan = null;
        status.textContent = "Validating doses against the archived parent…";
        try {
          const revised = await fetchPlan(inv.id, {doses, include_remesh_arm: inputs.has("remesh")});
          if (stillCurrent()) {
            activePlan = revised;
            content.querySelector("[data-di-result]").innerHTML = planHtml(revised.body, inv, report.experiment_setup_check === true);
            content.querySelector("[data-di-result] .di-plan h3")?.focus();
          }
        } catch (err) {
          if (stillCurrent() && err.name !== "AbortError") {
            activePlan = prior;
            status.textContent = "Revision refused: " + err.message + ". The previous validated draft is unchanged.";
            submit.disabled = false;
          }
        }
      });
      content.addEventListener("click", async e => {
        const openGeometry = e.target.closest("[data-di-geometry-open]");
        if (openGeometry) {
          const panel = content.querySelector("[data-di-geometry-panel]");
          const request = ++geometrySeq;
          openGeometry.disabled = true; panel.textContent = "Resolving the exact archived parent…";
          try {
            const data = await geometryPost("preview-options");
            if (valid() && request === geometrySeq) {
              geometryOptions = data; panel.innerHTML = previewOptionsHtml(data);
              const form = panel.querySelector("[data-di-geometry-form]");
              if (form) syncGeometryBounds(form);
            }
          } catch (err) {
            if (valid() && request === geometrySeq && err.name !== "AbortError") panel.textContent = err.message;
          } finally { if (valid()) openGeometry.disabled = false; }
          return;
        }
        if (e.target.closest("[data-di-close-result]")) { closeResult(); return; }
        const show = e.target.closest("[data-di-show], .di-finding-head");
        if (show) { selectFinding(show.dataset.diShow || show.closest("[data-finding-id]").dataset.findingId); return; }
        const hyp = e.target.closest("[data-di-hyp]");
        if (hyp) { const slot = hyp.closest("[data-finding-id]").querySelector(".di-hyp-slot"); slot.hidden = !slot.hidden; hyp.setAttribute("aria-expanded", String(!slot.hidden)); return; }
        const verify = e.target.closest("[data-di-verify]");
        if (verify) { host.querySelector("#hp-verify")?.click(); return; }
        const tray = e.target.closest("[data-di-tray]");
        if (tray) {
          const keys = [tray.dataset.diTray, tray.dataset.diTrayPartner].filter(Boolean), fresh = keys.filter(k => !trayHas(k));
          if (trayItems().length + fresh.length > TRAY_MAX) {
            tray.textContent = `Compare holds at most ${TRAY_MAX} horns; this pair can still be viewed below`;
          } else {
            fresh.forEach(k => trayAdd(k)); tray.textContent = "Added to compare";
          }
          const output = tray.closest(".di-prec")?.querySelector("[data-di-comparison]");
          if (output && keys.length === 2 && showPairComparison) showPairComparison(output, keys, q, controller.signal);
          return;
        }
        const compute = e.target.closest("[data-di-authority-compute]");
        if (compute) {
          const status = content.querySelector("[data-di-authority-status]");
          compute.disabled = true; status.textContent = "Computing knob doses. This can take up to about a minute…";
          try {
            const state = await geometryPost("authority");
            if (state.status === "computed") {
              for (const k of [...diCache.keys()]) if (k.startsWith("improve|")) diCache.delete(k);
              if (valid()) remount();
            } else if (valid()) status.textContent = "Knob doses are not available for this horn: " + (state.reason || "no reason given");
          } catch (err) {
            if (valid() && err.name !== "AbortError") { status.textContent = err.message; compute.disabled = false; }
          }
          return;
        }
        const saveSetup = e.target.closest("[data-di-setup-save]");
        if (saveSetup && activePlan) {
          if (!confirm("Save these experiment configurations under examples/explorer? Nothing will run.")) return;
          const prior = activePlan, request = ++actionSeq;
          const status = content.querySelector("[data-di-save-status]");
          saveSetup.disabled = true; status.textContent = "Meshing every arm on the CPU, then saving…";
          try {
            const saved = await diFetch("/api/explorer/di/experiment-save", controller.signal, {method:"POST",
              headers:{"Content-Type":"application/json"},
              body:'{"gen":'+JSON.stringify(q.get("gen"))+',"key":'+JSON.stringify(key)+',"approve_digest":'+
                JSON.stringify(saveSetup.dataset.diSetupSave)+',"plan":'+prior.raw+'}'});
            if (valid() && request === actionSeq) status.textContent = "Saved " + saved.manifest + ". Nothing was launched.";
          } catch (err) {
            if (valid() && request === actionSeq && err.name !== "AbortError") {
              status.textContent = "Save refused: " + err.message; saveSetup.disabled = false;
            }
          }
          return;
        }
        const checkSetup = e.target.closest("[data-di-setup-check]");
        if (checkSetup && activePlan) {
          const prior = activePlan, request = ++actionSeq;
          const result = content.querySelector("[data-di-setup-result]");
          checkSetup.disabled = true; result.textContent = "Checking arm configurations against current authority…";
          try {
            const data = await diFetch("/api/explorer/di/experiment-check", controller.signal, {method:"POST",
              headers:{"Content-Type":"application/json"},
              body:'{"gen":'+JSON.stringify(q.get("gen"))+',"key":'+JSON.stringify(key)+',"plan":'+prior.raw+'}'});
            if (valid() && request === actionSeq && activePlan === prior) result.innerHTML = setupCheckHtml(data);
          } catch (err) {
            if (valid() && request === actionSeq && activePlan === prior) result.textContent = "Setup refused: "+err.message;
          } finally { if (valid() && activePlan === prior) checkSetup.disabled = false; }
          return;
        }
        if (e.target.closest("[data-di-plan-download]") && activePlan) {
          const url = URL.createObjectURL(new Blob([activePlan.raw], {type: "application/json"}));
          const a = document.createElement("a"); a.href = url; a.download = `plan-${String(activePlan.body.plan_digest || "draft").slice(0, 12)}.json`; a.click(); URL.revokeObjectURL(url); return;
        }
        if (e.target.closest("[data-di-plan-copy]") && activePlan) { await navigator.clipboard.writeText(activePlan.raw); return; }
        const action = e.target.closest("[data-di-precedents], [data-di-plan]");
        if (!action) return;
        if (action.dataset.diPrecedents && action.getAttribute("aria-expanded") === "true") { closeResult(); return; }
        content.querySelectorAll("[data-di-precedents]").forEach(b => b.setAttribute("aria-expanded", "false"));
        if (action.dataset.diPrecedents) action.setAttribute("aria-expanded", "true");
        resultTrigger = action;
        const request = ++actionSeq;
        const stillCurrent = () => valid() && request === actionSeq;
        activePlan = null;
        const result = content.querySelector("[data-di-result]"); result.innerHTML = `<p>Loading…</p>`;
        try {
          if (action.dataset.diPrecedents) {
            const p = new URLSearchParams(params); p.set("inv", action.dataset.diPrecedents);
            const data = await diFetch("/api/explorer/di/precedents?" + p, controller.signal);
            if (stillCurrent()) result.innerHTML = `<h3>Earlier experiments like this</h3>${precedentsHtml(data, q)}${closeHtml}`;
          } else {
            const plan = await fetchPlan(action.dataset.diPlan, {include_remesh_arm: false});
            if (stillCurrent()) {
              activePlan = plan;
              result.innerHTML = planHtml(plan.body, items.find(i => i.id === action.dataset.diPlan), report.experiment_setup_check === true);
              result.querySelector(".di-plan h3")?.focus();
            }
          }
        } catch (err) { if (stillCurrent() && err.name !== "AbortError") result.innerHTML = `<p class="di-note">${esc(err.message)}</p>${closeHtml}`; }
      });
    } catch (e) { fail(e); }
  })();
}
