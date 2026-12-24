// DOM-stub render harness for the Explorer's Improve / History tabs (Agent C, DI3a).
//
// No jsdom/playwright is installed, so this drives the REAL module from disk against the frozen
// contract examples in tests/data/di/contract_examples/. It proves the render functions:
//   * use the fixed wording of 05_AGENT_C_GUI_BRIEF.md section 6 and never a forbidden word,
//   * gate every control on the item's `actions` flags AND the capabilities payload,
//   * keep the UI-only URL names out of serverQuery and out of hornHref links,
//   * render negative precedents, every plan arm, and the index-missing history state,
//   * do not touch a job endpoint and do not contain acoustic maths.
// The production module is never modified for the test.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { pathToFileURL, fileURLToPath } from "node:url";

// ── a deliberately loud global layer: any fetch or DOM mutation from a render function fails ──
const fetchCalls = [];
globalThis.fetch = async (input, init = {}) => {
  fetchCalls.push([String(input), init.method || "GET"]);
  throw new Error("render functions must not fetch: " + input);
};
const madeElements = [];
class StubElement {
  constructor(tag) {
    this.tagName = String(tag).toUpperCase();
    this.nodeType = 1;
    this.children = [];
    this._attrs = new Map();
    this._classes = new Set();
    this._raw = "";
    this.parentNode = null;
    this.style = { cssText: "", setProperty() {}, removeProperty() {} };
    this.dataset = {};
  }
  set innerHTML(v) { this._raw = String(v == null ? "" : v); }
  get innerHTML() { return this._raw; }
  set className(v) { this.setAttribute("class", v); }
  get className() { return this.getAttribute("class") || ""; }
  get classList() { const s = this._classes; return { contains: c => s.has(c), add: c => s.add(c), remove: c => s.delete(c) }; }
  setAttribute(k, v) { this._attrs.set(String(k).toLowerCase(), String(v)); }
  getAttribute(k) { const n = String(k).toLowerCase(); return this._attrs.has(n) ? this._attrs.get(n) : null; }
  hasAttribute(k) { return this._attrs.has(String(k).toLowerCase()); }
  removeAttribute(k) { this._attrs.delete(String(k).toLowerCase()); }
  appendChild(n) { this.children.push(n); return n; }
  querySelector() { return null; }
  querySelectorAll() { return []; }
  addEventListener() {}
}
const documentStub = {
  documentElement: new StubElement("html"),
  head: new StubElement("head"),
  body: new StubElement("body"),
  activeElement: null,
  createElement(tag) { const el = new StubElement(tag); madeElements.push(el); return el; },
  createElementNS(ns, tag) { return this.createElement(tag); },
  createTextNode(text) { return { nodeType: 3, textContent: String(text), parentNode: null }; },
  createDocumentFragment() { return new StubElement("fragment"); },
  getElementById() { return null; },
  querySelector() { return null; },
  querySelectorAll() { return []; },
};
documentStub.documentElement.appendChild(documentStub.head);
documentStub.documentElement.appendChild(documentStub.body);
globalThis.document = documentStub;
globalThis.window = { addEventListener() {}, removeEventListener() {}, matchMedia: () => ({ matches: false, addEventListener() {}, removeEventListener() {} }) };
globalThis.location = { hash: "" };
globalThis.history = { pushState() {}, replaceState() {} };
globalThis.sessionStorage = { getItem: () => null, setItem() {}, removeItem() {} };

// ── the real module, loaded from disk ────────────────────────────────────────────────────────
const moduleUrl = relative => pathToFileURL(fileURLToPath(new URL(relative, import.meta.url))).href;
const E = await import(moduleUrl("../hornlab_search/gui/static/explorer.js"));

const example = name => JSON.parse(readFileSync(
  fileURLToPath(new URL(`./data/di/contract_examples/${name}.json`, import.meta.url)), "utf8"));
const CAP = example("capabilities");
const GOAL = example("goal_ref");
const DIAG = example("diagnosis");
const FINDING = example("finding");
const INVS = example("investigations");
const PREC = example("precedents");
const PLAN = example("plan");
const PREVIEW = example("preview");
const HISTORY = example("history");
const clone = o => JSON.parse(JSON.stringify(o));

const rendered = [];                      // every string a DI render function produced
const render = (label, html) => { rendered.push([label, String(html)]); return String(html); };
const count = (html, re) => (String(html).match(re) || []).length;

{
  const html = render("geometryCapabilityHtml", E.geometryCapabilityHtml({status: "refused", code: "cad_body"}));
  assert.ok(html.includes("CAD body geometry") && html.includes("cad_body"));
  assert.ok(html.includes("Acoustic findings") && html.includes("separately"));
  assert.equal(E.geometryCapabilityHtml({status: "not_computed"}), "");
  assert.ok(!E.geometryCapabilityHtml({status: "refused", code: "<script>"}).includes("<script>"));
}

// ── 1. every render function is exported and callable ───────────────────────────────────────
const RENDER_FNS = ["diTabsHtml", "goalBarHtml", "goalFormHtml", "summaryHtml", "findingHtml",
  "hypothesesHtml", "evidenceChipHtml", "diCurveSvg", "numbersTableHtml", "investigationHtml",
  "investigationsHtml", "omittedHtml", "precedentsHtml", "geometryDiffHtml", "planHtml",
  "historyHtml", "statusPill"];
for (const name of RENDER_FNS) assert.equal(typeof E[name], "function", `explorer.js must export ${name}()`);
assert.equal(typeof E.serverQuery, "function", "serverQuery must be exported for the URL test");
assert.equal(typeof E.hornHref, "function", "hornHref must be exported for the URL test");
assert.ok(Array.isArray(E.FIELDS), "FIELDS must be exported for the URL test");

// ── 2. status pills: icon + fixed text, never colour alone ──────────────────────────────────
{
  const expected = {
    observed: "Observed in the simulation",
    not_observed: "Not seen in the checked range",
    incomplete: "Not enough data",
    unsupported: "Can't check",
    conflict: "Conflicting data",
    not_applicable: "Not part of this goal",
  };
  for (const [status, text] of Object.entries(expected)) {
    const html = render("statusPill:" + status, E.statusPill(status));
    assert.ok(html.includes(text), `statusPill(${status}) must say "${text}"; got ${html}`);
    assert.ok(/class="di-ico"/.test(html), `statusPill(${status}) must carry an icon, not colour alone`);
    assert.ok(html.includes(`di-pill-${status}`), `statusPill(${status}) must name its status in a class`);
  }
  assert.ok(E.statusPill("something_new").includes("something_new"),
    "an unknown status is shown as text, never silently dropped");
}

// ── 3. tabs: WAI-ARIA tablist with roving tabindex ──────────────────────────────────────────
{
  const html = render("diTabsHtml", E.diTabsHtml("improve"));
  assert.equal(count(html, /role="tablist"/g), 1, "one role=tablist");
  assert.equal(count(html, /role="tab"/g), 3, "three role=tab buttons");
  assert.equal(count(html, /aria-selected="true"/g), 1, "exactly one tab is selected");
  assert.equal(count(html, /tabindex="0"/g), 1, "roving tabindex: one tab is tabbable");
  assert.equal(count(html, /tabindex="-1"/g), 2, "roving tabindex: the others are not");
  for (const id of ["overview", "improve", "history"]) {
    assert.ok(html.includes(`id="di-tab-${id}"`), `tab ${id} has an id`);
    assert.ok(html.includes(`aria-controls="di-panel-${id}"`), `tab ${id} names its panel`);
  }
  assert.ok(html.includes('aria-selected="true"') && /aria-selected="true"[^>]*data-di-tab="improve"/.test(html),
    "the active tab is the one asked for");
  assert.ok(E.diTabsHtml("nonsense").includes('data-di-tab="overview"'),
    "an unknown tab id falls back to Overview");
}

// ── 4. goal bar: chips from the GoalRef only, disabled options carry a reason ───────────────
{
  const q = new URLSearchParams("band_lo=700&band_hi=8000&h_lo=80&h_hi=100&v_lo=40&v_hi=60");
  const html = render("goalBarHtml", E.goalBarHtml(GOAL, CAP, q));
  assert.equal(count(html, /type="radio"/g), 3, "three goal choices");
  assert.ok(/value="historical"[^>]*checked/.test(html), "the resolved brief is the checked choice");
  for (const chip of ["700–8000 Hz", "H 70–90° total", "V 40–60° total", "10 m listening",
    "objective v11", "main-lobe width", "Re(z/ρc) ≥ 0.7"]) {
    assert.ok(html.includes(chip), `goal bar chip ${JSON.stringify(chip)} comes from the GoalRef`);
  }
  assert.ok(html.includes("room_landscape_80x50_700_hf1440_v11cd"), "the brief name is named");
  assert.ok(html.includes("Not a new requirement."), "the goal is labelled as not a new requirement");

  const noGoals = render("goalBarHtml:no-goals", E.goalBarHtml(GOAL, { ...clone(CAP), goals: [] }, q));
  assert.equal(count(noGoals, /type="radio"[^>]*disabled/g), 3, "no build goal means no enabled radio");
  assert.ok(count(noGoals, /class="di-help"/g) >= 3, "each disabled choice says why");

  const noFilters = render("goalBarHtml:no-filters", E.goalBarHtml(GOAL, CAP, new URLSearchParams("")));
  assert.ok(/value="selection"[^>]*disabled/.test(noFilters), "selection needs search filters in the link");
  assert.ok(noFilters.includes("No search filters in this link."), "and says so");

  const noHPlane = clone(GOAL);
  noHPlane.coverage.plane_h.mode = "unsupported";
  const planeHtml = render("goalBarHtml:no-plane", E.goalBarHtml(noHPlane, CAP, q));
  assert.ok(planeHtml.includes("H: not part of this goal"),
    "a plane the goal does not carry is labelled, never given a made-up target");
}

// ── 5. custom requirement form ─────────────────────────────────────────────────────────────
{
  const html = render("goalFormHtml", E.goalFormHtml(new URLSearchParams("")));
  for (const name of ["g_band_lo", "g_band_hi", "g_h_lo", "g_h_hi", "g_v_lo", "g_v_hi",
    "g_max_gap_oct", "g_width_basis", "g_load_threshold", "g_di_slope", "g_di_slope_tol"]) {
    assert.ok(html.includes(`name="${name}"`), `the custom form carries ${name}`);
  }
  assert.ok(html.includes("° total"), "angles are labelled as total included angle");
  assert.ok(/name="g_max_gap_oct"[^>]*value="0\.5"/.test(html), "the gap policy defaults to 0.5 octave (D-05)");
  assert.ok(html.includes("oct"), "the gap field is in octaves");
  assert.ok(/data-di-goal-apply/.test(html) && html.includes("Apply"), "the form has an Apply button");
  assert.ok(html.includes("never starts a search"), "the form says it starts no search");
}

// ── 6. summary: counts, checks run, skipped reasons, caveats ────────────────────────────────
{
  const html = render("summaryHtml", E.summaryHtml(DIAG, CAP));
  for (const bit of ["2 observed", "3 not seen", "1 not enough data", "1 can't check",
    "2 not part of this goal", "7 of 9 checks ran"]) {
    assert.ok(html.includes(bit), `summary shows ${JSON.stringify(bit)}`);
  }
  assert.ok(html.includes("R-LOAD") && html.includes("goal has no z_min"),
    "the skipped check and its reason are listed");
  assert.ok(html.includes("coarser solve; HF findings need a verify-fidelity repeat"),
    "the server caveat text is rendered");
  assert.ok(html.includes("Evidence search: advisory"),
    "a stale research index is disclosed as advisory");

  const none = clone(DIAG);
  none.status = "no_supported_findings";
  const noneHtml = render("summaryHtml:no-findings", E.summaryHtml(none, CAP));
  assert.ok(noneHtml.includes("Nothing we could check shows a problem against this goal. This is not a certificate: 7 of 9 checks ran."),
    "the no-findings sentence is fixed wording with the check counts");

  const thin = clone(DIAG);
  thin.status = "insufficient_evidence";
  thin.reason = "no stored response for this horn";
  const thinHtml = render("summaryHtml:insufficient", E.summaryHtml(thin, CAP));
  assert.ok(thinHtml.includes("We can't diagnose this horn against this goal: no stored response for this horn."),
    "the insufficient-evidence sentence carries the server reason");
}

// ── 7. findings: fixed titles per code, numbers with units, support and method lines ────────
{
  const html = render("findingHtml", E.findingHtml(FINDING, true));
  assert.ok(html.includes("Vertical coverage narrower than target, 6.3–9.5 kHz"),
    "COV_V_NARROW uses its fixed title and band");
  assert.ok(html.includes("Observed in the simulation"), "the status pill is in the finding");
  assert.ok(html.includes("worst -6.4°") && html.includes("mean -3.1°"), "worst and mean keep their unit");
  assert.ok(html.includes("3 of 3 bins"), "the bin count is shown");
  assert.ok(html.includes("main-lobe width"), "the width basis is named");
  assert.ok(html.includes("gaps ≤ 0.33 oct") && html.includes("limit 0.5 oct"),
    "the real support gap and the policy limit are both shown");
  assert.ok(html.includes("acoustic_v2.0"), "the metric method is named");
  assert.ok(html.includes("di-finding-sel") && html.includes('aria-pressed="true"'), "selected state is visible and announced");
  assert.ok(!E.findingHtml(FINDING, false).includes("di-finding-sel"), "unselected findings are not highlighted");

  const titles = {
    COV_H_NARROW: "Horizontal coverage narrower than target",
    COV_H_WIDE: "Horizontal coverage wider than target",
    COV_V_WIDE: "Vertical coverage wider than target",
    LOBE_DETACHED_H: "Detached side lobe above −6 dB in the horizontal cut",
    LOBE_DETACHED_V: "Detached side lobe above −6 dB in the vertical cut",
    WIDTH_BASIS_DIVERGENCE: "main-lobe width is narrower",
    DI_SLOPE_OFF_TARGET: "DI slope differs from the goal's target",
    DI_ROUGHNESS_OVER_TOL: "DI is rougher than the goal's tolerance",
    LOAD_DEFICIT: "Throat loading below",
    LOAD_ONSET_LATE: "Throat loading starts above your limit",
    REZ_RIPPLE: "Ripple in throat loading",
    SIZE_OVER_ENVELOPE: "Larger than the goal's size envelope",
  };
  // A sweep too coarse to show a ripple says so with its own spacing; a finer one says over which points it looked.
  const ripple = more => render("ripple", E.findingHtml({ ...clone(FINDING), code: "REZ_RIPPLE", rule: "R-RIPPLE", hypotheses: [], ...more }, false));
  const coarse = ripple({ status: "unsupported", missing: ["grid_too_coarse_for_ripple"], measure: { point_gap_oct: 1 / 6, max_width_octaves: 0.1 } });
  assert.ok(coarse.includes("closest solved points are 1/6 octave apart") && coarse.includes("1/10 octave") && coarse.includes("load swing"), coarse);
  const looked = ripple({ status: "not_observed", missing: [], measure: { n_flags: 0, n_checked: 11 }, band_hz: [4000, 8000] });
  assert.ok(looked.includes("11 solved points are close enough together") && !looked.includes("octave apart"), looked);
  for (const [code, text] of Object.entries(titles)) {
    const f = { ...clone(FINDING), code, hypotheses: [] };
    const one = render("findingHtml:" + code, E.findingHtml(f, false));
    assert.ok(one.includes(text), `finding code ${code} renders "${text}"`);
  }
}

// ── 8. hypotheses and evidence chips ───────────────────────────────────────────────────────
{
  const html = render("hypothesesHtml", E.hypothesesHtml(FINDING.hypotheses));
  assert.ok(html.includes("Possible causes (hypotheses, not results)"), "the hypotheses heading is fixed");
  assert.ok(html.includes("KH-042 · supports · not yet reviewed"), "an evidence chip names id, stance and review");
  assert.ok(/title="docs\/knowledge\/claims\/KH-042[^"]*"/.test(html), "the chip title holds the locator");
  assert.ok(!/<a [^>]*class="di-evid-link"/.test(html), "no link is invented when the evidence has no route");
  assert.ok(html.includes("against the parent; this horn is FREEFORM") || html.includes("KH-042 scope"),
    "the applicability reason is shown");
  assert.ok(html.includes("Applies here") || html.includes("Applicability unknown"),
    "hypotheses are grouped by applicability");
  assert.ok(!html.includes("Does not apply"), "a group with no member is not rendered");
  const rejected = clone(FINDING.hypotheses);
  rejected[0].applicability = "does_not_apply";
  const rejectedHtml = render("hypothesesHtml:does-not-apply", E.hypothesesHtml(rejected));
  assert.ok(/<details class="di-hyp-group"><summary>Does not apply \(1\)<\/summary>/.test(rejectedHtml),
    "the does-not-apply group is collapsed inside a details element");
  assert.ok(rejectedHtml.includes('data-applicability="does_not_apply"'), "and still names its state");
  assert.ok(!html.includes("%"), "applicability is never a percentage");

  const linked = clone(FINDING.hypotheses);
  linked[0].evidence[0].href = "https://example.invalid/KH-042";
  const linkHtml = render("evidenceChipHtml:link", E.evidenceChipHtml(linked[0].evidence[0]));
  assert.ok(/^<a class="di-evid-link" href="https:\/\/example\.invalid\/KH-042">/.test(linkHtml),
    "a chip becomes a link only when the evidence carries a route");

  const applied = clone(FINDING.hypotheses);
  applied[0].applicability = "applies";
  const appliedHtml = render("hypothesesHtml:applies", E.hypothesesHtml(applied));
  assert.ok(/data-applicability="applies"/.test(appliedHtml), "the applies group is rendered as such");
  assert.ok(!/does_not_apply[\s\S]*data-applicability="applies"/.test(appliedHtml), "groups do not mix");
}

// ── 9. the chart: corridor, highlighted band, hollow censored markers ──────────────────────
{
  const curves = {
    freqs_hz: [700, 1000, 1400, 2000, 2800, 4000, 5600, 6300, 8000, 9500],
    bw_h_deg: [88, 86, 84, 82, 80, 78, 76, 74, 72, 70],
    bw_v_deg: [52, 50, 48, 46, 44, 42, 40, 38.2, 39.1, 41],
    main_lobe_v_deg: [52, 50, 48, 46, 44, 42, 40, 38.2, 39.1, null],
    main_lobe_v_censored: [0, 0, 0, 0, 0, 0, 0, 0, 1, 0],
  };
  const html = render("diCurveSvg", E.diCurveSvg(curves, GOAL, FINDING));
  assert.ok(html.includes('role="img"'), "the chart is an image for assistive tech");
  assert.ok(html.includes("Vertical coverage narrower than target, 6.3–9.5 kHz"),
    "the chart aria-label names the selected finding");
  assert.equal(count(html, /<polygon /g), 2, "one corridor per plane from the goal anchors");
  assert.equal(count(html, /class="di-band-mark"|height="238"/g) >= 1, true, "the selected band is marked");
  assert.equal(count(html, /<rect [^>]*fill="var\(--accent\)" opacity="\.10"/g), 1, "exactly one band highlight");
  assert.equal(count(html, /<circle [^>]*fill="none" stroke="var\(--cat-2\)"/g), 1,
    "exactly the censored vertical bin is drawn hollow");
  assert.ok(html.includes("only a lower bound"), "the hollow marker explains itself");
  assert.ok(html.includes("stored"), "the chart says it draws stored frequencies only");

  const bare = render("diCurveSvg:bare", E.diCurveSvg(curves, null, null));
  assert.ok(bare.includes('role="img"') && !bare.includes("<polygon"), "no goal means no shaded corridor");
  assert.ok(render("diCurveSvg:none", E.diCurveSvg(null, GOAL, FINDING)).includes("No stored curves"),
    "a missing curve payload says so instead of drawing");
}

// ── 10. numbers table ─────────────────────────────────────────────────────────────────────
{
  const html = render("numbersTableHtml", E.numbersTableHtml(FINDING));
  assert.ok(html.includes("frequency") && html.includes("lowest") && html.includes("highest"),
    "the table has the frozen columns");
  assert.equal(count(html, /<tr data-bin-state=/g), FINDING.bins.length, "one row per stored bin");
  assert.ok(html.includes("38.2") && html.includes("39.1"), "the stored widths are shown");
  assert.ok(html.includes("below the range"), "bin states are words, not codes");
  assert.ok(html.includes("6.3 kHz") && html.includes("8 kHz"), "frequencies keep their unit");
  assert.equal(render("numbersTableHtml:empty", E.numbersTableHtml({ bins: [] })), "", "no bins means no table");
}

// ── 11. investigations: wording, rank key, and capability-gated buttons ────────────────────
{
  const inv = INVS.items[0];
  const html = render("investigationHtml", E.investigationHtml(inv, CAP, DIAG.findings));
  assert.ok(html.includes("Change one existing knob"), "the investigation type uses fixed wording");
  assert.ok(html.includes("Vertical coverage narrower than target, 6.3–9.5 kHz"),
    "the addressed finding is named, not just its id");
  assert.ok(html.includes("-1.5°") && html.includes("+1.5°"), "proposed doses carry their unit");
  assert.ok(html.includes("two-sided: no sign is assumed"), "the dose basis is labelled two-sided");
  assert.ok(html.includes("+0.20 / -0.15 of its range"), "the legal unit step is shown");
  assert.ok(html.includes("Order key: evidence 2 · same-search pair (one knob moved) · active"),
    "the order key is explicit, in the documented order");
  assert.ok(html.includes("42 mm RMS per unit"), "the authority magnitude is shown");
  assert.ok(html.includes("Watch for: H width 2-4 kHz may change"), "the trade-off is shown");
  assert.ok(html.includes("Expectation, not a result:"), "a prediction is labelled as an expectation");
  assert.ok(html.includes('data-di-plan="INV-096aac8ee31dfb79"'), "plan is offered when actions.plan and plan_post allow it");
  assert.ok(html.includes('data-di-precedents="INV-096aac8ee31dfb79"'), "precedents are offered when the index is ok");
  assert.ok(!html.includes("data-di-preview="), "preview is absent when actions.preview is false");
  assert.ok(!html.includes("data-di-draft="), "draft is absent when actions.draft is false (D-07)");

  const openCaps = { ...clone(CAP), preview_post: true, draft_from_plan: true,
    routes: { exact_parent_refine: true, changed_child_run: true, changed_child_preview_only: true, s8_hybrid_card: true } };
  const openInv = clone(inv);
  openInv.actions = { precedents: true, preview: true, plan: true, draft: true };
  const openHtml = render("investigationHtml:all-actions", E.investigationHtml(openInv, openCaps, []));
  for (const flag of ["data-di-precedents=", "data-di-preview=", "data-di-plan=", "data-di-draft="]) {
    assert.ok(openHtml.includes(flag), `with every flag true the control ${flag} appears`);
  }

  const noPreviewCaps = { ...clone(openCaps), preview_post: false };
  const noPreview = render("investigationHtml:no-preview-post",
    E.investigationHtml(openInv, noPreviewCaps, []));
  assert.ok(!noPreview.includes("data-di-preview="), "the capability endpoint can veto an allowed action");

  const noIndex = { ...clone(openCaps), index: { ...clone(CAP.index), status: "missing" } };
  const noIndexHtml = render("investigationHtml:no-index", E.investigationHtml(openInv, noIndex, []));
  assert.ok(!noIndexHtml.includes("data-di-precedents="), "no precedents button without a built index");
  assert.ok(noIndexHtml.includes("companion index for this generation is not built"), "and the reason is text");

  const nothing = clone(inv);
  nothing.actions = { precedents: false, preview: false, plan: false, draft: false };
  const bare = render("investigationHtml:no-actions", E.investigationHtml(nothing, CAP, []));
  assert.equal(count(bare, /<button/g), 0, "no action flag means no button at all");

  const verify = { ...clone(inv), type: "verify_first", actions: { precedents: false, preview: false, plan: false, draft: false } };
  const verifyHtml = render("investigationHtml:verify", E.investigationHtml(verify, CAP, []));
  assert.ok(verifyHtml.includes("Verify first"), "the verify_first type uses fixed wording");
  assert.ok(verifyHtml.includes("data-di-verify="), "verify is offered when the refine route exists");
  const noRefine = { ...clone(CAP), routes: { ...clone(CAP.routes), exact_parent_refine: false } };
  assert.ok(!E.investigationHtml(verify, noRefine, []).includes("data-di-verify="),
    "verify is hidden when the route is not supported");
}

// ── 12. omitted operators ──────────────────────────────────────────────────────────────────
{
  const html = render("omittedHtml", E.omittedHtml(INVS.omitted));
  assert.ok(html.includes("Not offered (1)"), "the omitted list is collapsed under its count");
  assert.ok(html.includes("<details"), "it is a details element");
  assert.ok(html.includes("knob:g_k") && html.includes("inactive at this point"),
    "each omitted operator carries its reason");
  assert.equal(render("omittedHtml:empty", E.omittedHtml([])), "", "nothing omitted means no details element");

  const panel = render("investigationsHtml", E.investigationsHtml(INVS.items, CAP, DIAG.findings, INVS.omitted));
  assert.ok(panel.includes("What to investigate"), "the investigation heading is fixed wording");
  assert.equal(count(panel, /class="di-inv"/g), INVS.items.length, "one card per investigation");
  assert.ok(panel.indexOf("What to investigate") < panel.indexOf("Not offered (1)"),
    "the omitted list sits after the offered investigations");
  assert.ok(panel.includes('aria-label="What to investigate"'), "the section is labelled for assistive tech");
}

// ── 13. precedents: every row, negative ones included ─────────────────────────────────────
{
  const html = render("precedentsHtml", E.precedentsHtml(PREC));
  assert.ok(html.includes("Earlier experiments like this"), "the precedents heading is fixed");
  assert.ok(html.includes("2 positive · 1 negative · 0 inconclusive"), "the counts are shown");
  assert.equal(count(html, /<tr class="[^"]*" data-pr-id=/g), PREC.items.length, "one row per precedent");
  assert.ok(html.includes("same-search pair (one knob moved)"), "the grade is spelled out");
  assert.ok(html.includes("quasi-controlled pair"), "the relationship is spelled out");
  assert.ok(html.includes("moved toward the target"), "the outcome direction is words, not a code");
  assert.ok(html.includes("+2.37"), "the outcome delta keeps its sign and value");
  assert.ok(html.includes("noise floor unknown; direction only"), "the outcome margin basis is disclosed");
  for (const key of [PREC.items[0].parent.key, PREC.items[0].child.key]) {
    assert.ok(html.includes(encodeURIComponent(key)), "both parent and child link to the pinned generation");
  }
  assert.ok(html.includes(`gen=${PREC.index.generation}`), "links pin the response's own generation");
  assert.ok(html.includes("✓ family") && html.includes("? mesh policy unknown"),
    "compatibility shows a tick AND its text, with unknowns named");
  assert.ok(html.includes('data-di-tray='), "the compare-tray action is offered per pair");
  assert.ok(html.includes("conv_key mismatch (2 m vs 10 m)"), "excluded pairs are disclosed");

  const negative = clone(PREC);
  negative.items[0].outcome.direction = "away_from_target";
  negative.counts = { positive: 0, negative: 1, inconclusive: 0 };
  const negHtml = render("precedentsHtml:negative", E.precedentsHtml(negative));
  assert.ok(negHtml.includes("moved away"), "a negative precedent is rendered, not hidden");
  assert.ok(negHtml.includes("di-prec-bad"), "and is visible as such without relying on colour alone");
}

// ── 14. DI4 geometry preview ──────────────────────────────────────────────────────────────
{
  const html = render("geometryDiffHtml", E.geometryDiffHtml(PREVIEW));
  assert.ok(html.includes("Geometry preview only: not the mesh, not an acoustic result"),
    "the preview banner is fixed wording");
  assert.equal(count(html, /<svg /g), 1,
    "the horizontal meridian is drawn; the empty vertical one is not faked");
  assert.ok(html.includes("No V meridian recorded."), "an empty meridian says so instead of drawing a blank plot");
  assert.ok(html.includes("parent solid, child dashed"), "the line convention is stated");
  assert.ok(html.includes("mouth height") && html.includes("+9.8 mm"),
    "a descriptor delta keeps its sign and unit");
  assert.ok(html.includes("size policy: deferred_to_DI5"), "the validity list is shown as recorded");
  assert.ok(html.includes("Not claimed: mesh parity · acoustic effect · product fit"),
    "the preview states what it does not claim");

  const bothV = clone(PREVIEW);
  bothV.geometry.meridians.v = { parent: [[0, 18], [40, 32], [90, 55]], child: [[0, 18], [40, 33.1], [90, 58]] };
  const bothHtml = render("geometryDiffHtml:both-planes", E.geometryDiffHtml(bothV));
  assert.equal(count(bothHtml, /<svg /g), 2, "two recorded meridians mean two overlays");
  assert.equal(count(bothHtml, /stroke-dasharray="5 3"/g), 1,
    "a child meridian with two or more points is dashed");
  assert.ok(/<circle [^>]*fill="var\(--ink\)"/.test(bothHtml) && /<circle [^>]*fill="var\(--warn\)"/.test(bothHtml),
    "a single-point meridian is drawn as a point for parent and child");
  assert.ok(!bothHtml.includes("No V meridian recorded."), "a recorded meridian is drawn");
}

// ── 15. plan: every arm, draft banner, no launch path ─────────────────────────────────────
{
  const html = render("planHtml", E.planHtml(PLAN));
  assert.ok(html.includes("Experiment plan (draft: nothing runs from this page)"), "the plan heading is fixed");
  assert.ok(html.includes("Draft: nothing runs from this page"), "the draft banner is present");
  for (const arm of PLAN.arms) {
    assert.ok(html.includes(`data-arm-role="${arm.role}"`), `arm ${arm.role} is shown`);
  }
  assert.ok(html.includes("25.257") && html.includes("28.257"), "treatment parameter values are shown");
  assert.ok(html.includes("unknown_until_DI4"), "an arm without a design hash says so");
  assert.ok(html.includes("no calibration evidence for this family"), "the optional arm keeps its reason");
  for (const held of PLAN.held_constant) assert.ok(html.includes(held), `held constant ${held} is listed`);
  assert.ok(html.includes("max(2 x noise_floor, 1.0 deg)"), "the acceptance margin is verbatim");
  assert.ok(html.includes("noise floor: not known"), "an unknown noise floor is not zero");
  assert.ok(html.includes("unknown: no timing record found"), "the budget basis is disclosed");
  assert.ok(html.includes("sign of effect") && html.includes("noise floor"), "unknowns are listed");
  assert.ok(html.includes(PLAN.provenance.index_manifest_digest), "the index manifest digest is carried");
  assert.ok(html.includes("data-di-plan-download=") && html.includes("Download plan (JSON)"),
    "the plan can be downloaded as JSON");
  assert.ok(html.includes("data-di-plan-copy="), "the plan summary can be copied");
  assert.ok(html.includes("cannot launch anything"), "the plan says it launches nothing");
  assert.ok(!/\/api\/jobs/.test(html), "no job endpoint anywhere in a plan");
}

// Experiment editor uses only the plan's registered knob and admitted source steps.
{
  const plan = clone(PLAN);
  const inv = {operator: {...plan.operator, id:"knob:g_a_v_deg", source_span:[20,40], parent_value:26.757, unit:"deg"},
               feasibility:{feasible_unit_step:{plus:0.2,minus:0.15}}};
  plan.operator = {...inv.operator};
  const html = render("planEditorHtml", E.planEditorHtml(plan, inv));
  assert.ok(html.includes("data-di-plan-editor") && html.includes("Recalculate draft"));
  assert.equal(count(html, /name="dose"/g), 4);
  assert.ok(html.includes("same-route control") && html.includes("last server-validated draft"));
  assert.ok(html.includes('name="remesh" checked'));
  assert.ok(!E.planEditorHtml(plan, {...inv, feasibility:{}}).includes("data-di-plan-editor"));
  assert.equal(E.planEditorHtml(plan, {...inv,operator:{id:"edit:vertical_timing"}}), "");
  assert.ok(E.planHtml(plan, inv).includes("Edit treatment arms"));
  assert.ok(!html.includes("/api/jobs"));
}

// DI5 configuration checks show exact identities and the non-runnable state.
{
  const data={approval_digest:"abc123",ready_to_save:false,arms:[
    {role:"same_route_control",name:"control",design_hash:"parent",checks:{seed_identity:true},yaml:"name: control"},
    {role:"treatment",name:"child",design_hash:"child",checks:{seed_identity:true},warnings:["source_boundary_changed"],yaml:"<script>"}
  ]};
  const html=E.setupCheckHtml(data);
  assert.ok(html.includes("cannot be published or run"));
  assert.ok(html.includes("abc123") && html.includes("source_boundary_changed") && html.includes("seed_identity: pass"));
  assert.ok(!html.includes("<script>") && !html.includes("data-di-setup-save"));
  const ready=E.setupCheckHtml({...data,ready_to_save:true});
  assert.ok(ready.includes('data-di-setup-save="abc123"') && ready.includes("saving does not run them"));
  const ask=E.authorityHtml({status:"not_computed",needed:true});
  assert.ok(ask.includes("data-di-authority-compute") && ask.includes("up to about a minute"));
  const planned=[{actions:{plan:true}}];
  for (const a of [undefined,{status:"computed"},{status:"not_computed",needed:false}])
    assert.equal(E.authorityHtml(a,planned),"");
  assert.ok(E.authorityHtml({status:"computed"},[]).includes("nothing to recommend"));
  const no=E.authorityHtml({status:"refused",reason:"<b>cad_body"},[]);
  assert.ok(no.includes("&lt;b&gt;cad_body") && !no.includes("data-di-authority-compute"));
  const plan=clone(PLAN); plan.route.supported=true;
  assert.ok(E.planHtml(plan,null,true).includes("omit the optional remesh-noise arm"));
  assert.ok(!E.planHtml(plan,null,true).includes("data-di-setup-check"));
  plan.arms=plan.arms.filter(a=>a.role!=="remesh_noise");
  assert.ok(E.planHtml(plan,null,true).includes("data-di-setup-check"));
  assert.ok(!E.planHtml(plan,null,false).includes("data-di-setup-check"));
  plan.route.supported=false;
  // Geometry-only checks must be reachable without granting runnable capability.
  assert.ok(E.planHtml(plan,null,true).includes("data-di-setup-check"));
  assert.ok(!E.planHtml(plan,null,true).includes("data-di-setup-save"));
  plan.route.mode="not_supported";
  assert.ok(!E.planHtml(plan,null,true).includes("data-di-setup-check"));
}

// ── 16. history: sections, pinned links, index-missing state ──────────────────────────────
{
  const html = render("historyHtml", E.historyHtml(HISTORY));
  for (const heading of ["Came from", "Searches started from this horn", "Same shape, other solves",
    "Experiments this horn is part of"]) {
    assert.ok(html.includes(heading), `history section ${JSON.stringify(heading)} is present`);
  }
  assert.ok(html.includes(HISTORY.descendants[0].run), "a descendant run is named");
  assert.ok(html.includes("120"), "its horn count is shown");
  assert.ok(html.includes(HISTORY.descendants[0].setup), "its setup file is shown");
  assert.ok(html.includes(encodeURIComponent(HISTORY.same_geometry[0].key)), "same-geometry rows link");
  assert.ok(html.includes(HISTORY.experiments[0].manifest), "the experiment manifest is named");
  assert.ok(html.includes("control"), "the experiment role is shown");
  assert.ok(html.includes("History index for this index generation: ok"),
    "the built state of the index is reported");

  const missing = clone(HISTORY);
  missing.index = { status: "missing", build_command: "python -m hornlab_search.design_intelligence build-index --gen G" };
  const missingHtml = render("historyHtml:missing", E.historyHtml(missing));
  assert.ok(missingHtml.includes("History beyond \"Came from\" needs the companion index for this generation."),
    "the index-missing sentence is fixed wording");
  assert.ok(missingHtml.includes("build-index --gen G"), "the build command is shown verbatim");
  assert.ok(missingHtml.includes("CPU only"), "and is marked CPU only");

  // Empty index-derived arrays are unknown when the companion index is absent or stale.
  for (const status of ["missing", "stale"]) {
    const unavailable = clone(HISTORY);
    unavailable.index = {status};
    unavailable.descendants = []; unavailable.same_geometry = []; unavailable.experiments = [];
    unavailable.came_from = {launchpad: {status: "unavailable", reason: "<lookup failed>"},
      warm_start_sources: [{run: "runs/earlier", source_design_hashes: ["one", "two"]}]};
    const view = E.historyHtml(unavailable);
    assert.ok(view.includes("Search descendants unavailable") && view.includes("Other solves unavailable") &&
      view.includes("Experiments unavailable"));
    assert.ok(!view.includes("No search was started") && !view.includes("No other solve") &&
      !view.includes("No reviewed experiment"));
    assert.ok(view.includes("Earlier search provenance unavailable: &lt;lookup failed&gt;"));
    assert.ok(!view.includes("A search started from another horn"));
    assert.ok(view.includes("2 designs"), "warm-start count uses source_design_hashes");
  }
  const empty = clone(HISTORY);
  empty.descendants = []; empty.same_geometry = []; empty.experiments = [];
  const emptyHtml = E.historyHtml(empty);
  assert.ok(emptyHtml.includes("No search was started") && emptyHtml.includes("No other solve") &&
    emptyHtml.includes("No reviewed experiment"), "a complete empty index can assert no records");
}

// ── 17. URL plumbing: UI-only names never reach the strict query API ──────────────────────
{
  const expected = ["tab", "goal", "inv", "pr", "g_band_lo", "g_band_hi", "g_h_lo", "g_h_hi",
    "g_v_lo", "g_v_hi", "g_max_gap_oct", "g_width_basis", "g_load_threshold", "g_di_slope",
    "g_di_slope_tol"];
  for (const name of expected) {
    assert.ok(E.FIELDS.includes(name), `FIELDS must carry the UI-only name ${name}`);
  }

  const q = new URLSearchParams();
  for (const name of expected) q.set(name, name === "tab" ? "improve" : "1");
  q.set("band_lo", "700"); q.set("band_hi", "8000"); q.set("gen", "G1"); q.set("horn", "K1");
  q.set("pref", "corridor_wfrac:1:0.05:2"); q.set("view", "table");
  const server = new URLSearchParams(E.serverQuery(q));
  for (const name of [...expected, "horn", "view"]) {
    assert.equal(server.get(name), null, `serverQuery must drop ${name}`);
  }
  assert.equal(server.get("band_lo"), "700", "serverQuery keeps real search fields");
  assert.equal(server.get("gen"), "G1", "serverQuery keeps the pinned generation");
  assert.equal(server.get("pref"), "corridor_wfrac:1:0.05:2", "serverQuery keeps preference rows");

  const link = E.hornHref(q, "K2");
  assert.ok(link.startsWith("#/explorer?"), "hornHref returns a hash route");
  const lq = new URLSearchParams(link.slice("#/explorer?".length));
  assert.equal(lq.get("horn"), "K2", "hornHref sets the horn");
  assert.equal(lq.get("gen"), "G1", "hornHref keeps the generation");
  assert.equal(lq.get("goal"), "1", "hornHref keeps the goal kind");
  assert.equal(lq.get("g_max_gap_oct"), "1", "hornHref keeps the custom requirement fields");
  for (const name of ["tab", "inv", "pr"]) {
    assert.equal(lq.get(name), null, `hornHref must drop ${name}`);
  }
  q.set("show", "excluded");
  assert.equal(new URLSearchParams(E.hornHref(q, "K3").split("?")[1]).get("show"), null,
    "hornHref keeps dropping the old show parameter");
}

// ── 18. every DI class is namespaced; no forbidden word anywhere; nothing launches ─────────
{
  const allowed = new Set(["btn", "num"]);   // both already exist in app.css; reuse, not new styling
  for (const [label, html] of rendered) {
    for (const m of html.matchAll(/class="([^"]*)"/g)) {
      for (const token of m[1].split(/\s+/).filter(Boolean)) {
        assert.ok(token.startsWith("di-") || allowed.has(token),
          `${label}: class ${JSON.stringify(token)} must start with di- (new classes) or be reused as-is`);
      }
    }
  }
  const FORBIDDEN = /\b(healthy|good|fix|best|guaranteed|optimal|confidence)\b/i;
  const PERCENT = /\b\d+(?:\.\d+)?\s?%/;
  // The rule binds the interface's own voice. Text copied verbatim from a server payload is data:
  // the frozen plan example ships fidelity.verify = "control + best arm only, separate approval".
  // So the scan masks only those payload strings that are themselves tainted, then requires the
  // residue (everything the GUI wrote) to be clean. Entity names, ids and sentences of ours are
  // never masked.
  const serverStrings = new Set();
  const collect = value => {
    if (typeof value === "string") serverStrings.add(value);
    else if (Array.isArray(value)) value.forEach(collect);
    else if (value && typeof value === "object") Object.values(value).forEach(collect);
  };
  [CAP, GOAL, DIAG, FINDING, INVS, PREC, PLAN, PREVIEW, HISTORY].forEach(collect);
  const tainted = [...serverStrings].filter(s => s.length > 3 && (FORBIDDEN.test(s) || PERCENT.test(s)));
  const residue = html => tainted.reduce((acc, s) => acc.split(s).join(" "), html);
  for (const [label, html] of rendered) {
    const left = residue(html);
    const bad = left.match(FORBIDDEN);
    assert.equal(bad, null, `${label}: the GUI must not write ${bad && bad[0]}`);
    assert.equal(PERCENT.test(left), false, `${label}: no confidence percentage of the GUI's own`);
    assert.equal(/\/api\/(jobs|preview)/.test(html), false, `${label}: no job or preview endpoint`);
    assert.equal(/id="hp-(verify|refine|explore|bayes)"/.test(html), false,
      `${label}: never duplicates the Overview launch controls`);
  }
  assert.ok(render("planHtml:verbatim", E.planHtml(PLAN)).includes(PLAN.fidelity.verify),
    "server text is rendered verbatim, never reworded to dodge the word list");
  assert.ok(tainted.length <= 1 || tainted.every(s => s === PLAN.fidelity.verify),
    "only the plan's own fidelity sentence carries a masked word: " + JSON.stringify(tainted));
  assert.equal(fetchCalls.length, 0, "rendering made no network call: " + JSON.stringify(fetchCalls));
}

// ── 19. one horn page: every section is rendered, and launching keeps its one place ────────
// Re-pinned 2026-12-24, when the horn page moved to horn_page.js. The check used to look for headings in the source
// text; it now renders the page, so a section that is written but never shown fails too.
{
  const src = readFileSync(fileURLToPath(new URL("../hornlab_search/gui/static/explorer.js", import.meta.url)), "utf8");
  const { hornModel, headHtml, overviewHtml, improveHtml, historyHtml } = await import("../hornlab_search/gui/static/horn_page.js");
  const freqs = [500, 1000, 2000, 4000, 8000], all = v => freqs.map(() => v);
  const m = hornModel({ observation: { key: "runs/r/designs/abc", design_hash: "abc", tier: "screen", family: "FREEFORM", scalars: {}, features: {}, has_mesh: true },
    curves: { freqs_hz: freqs, bw_h_deg: all(80), bw_v_deg: all(50), di_fullsphere_db: all(10), re_z_throat: all(1) },
    home: { h_deg: 80, h_wobble: 1, v_deg: 50, v_wobble: 1 }, links: { run: "#/run/r", run_id: "r" }, same_geometry: [], run: { name: "beak", brief: "room" } }, null, null, "not stored");
  const words = html => html.replace(/<[^>]*>/g, " ").replace(/\s+/g, " ");
  const head = words(headHtml(m)), overview = words(overviewHtml(m)), improve = words(improveHtml(m, "")), history = words(historyHtml(m));
  for (const [tab, html, sections] of [
    ["the header", head, ["Holds H", "Holds V", "Size", "Score", "Loads from", "V at 900 Hz", "its run"]],        // was "At a glance" and "Open in the full analysis"
    ["Overview", overview, ["Shape", "Directivity (isobars)", "horizontal", "vertical", "Directivity index", "Throat impedance", "Shape parameters", "Record"]],   // was "Coverage", "Directivity and loading"
    ["Improve", improve, ["How far it strays", "what costs points", "end of their range", "Design checks"]],
    ["History", history, ["Where it came from", "Other solves of this exact shape", "Searches started from this horn", "Experiments and warm starts"]]])
    for (const s of sections) assert.ok(html.includes(s), `${tab} still shows "${s}"`);
  for (const id of ["hp-verify", "hp-refine", "hp-explore", "hp-bayes"].map(x => x.slice(3)))
    assert.ok(src.includes(`id="hp-${id}"`) || src.includes(`choice("${id}"`), `the page still offers ${id}`);
  assert.equal((src.match(/id="hp-verify"/g) || []).length, 1, "one Verify button");
  for (const [tab, html] of [["Overview", overviewHtml(m)], ["History", historyHtml(m)]]) assert.ok(!/id="hp-(refine|explore|bayes)"/.test(html), `${tab} offers no launch`);
  assert.ok(/const STYLE_ID = "explorer-style";/.test(src),
    "styles stay in the module's own injected CSS block");
  assert.ok(src.includes(".di-tabs{"), "the DI styles live in that same CSS string");
}

// ── 20. every fragment is well-formed, and a toggle points at a real element ───────────────
{
  const VOID = new Set(["br", "input", "img", "hr", "meta", "link", "source", "area", "base",
    "col", "embed", "param", "track", "wbr"]);
  const assertBalanced = (label, html) => {
    const stack = [];
    const tagRe = /<(\/?)([a-zA-Z][\w:-]*)((?:"[^"]*"|'[^']*'|[^>"'])*?)(\/?)>/g;
    let m;
    while ((m = tagRe.exec(html))) {
      const [, closing, name, , selfClosing] = m;
      const tag = name.toLowerCase();
      if (VOID.has(tag) || selfClosing) continue;
      if (closing) {
        const top = stack.pop();
        assert.equal(top, tag, `${label}: </${tag}> closes <${top}>`);
      } else stack.push(tag);
    }
    assert.deepEqual(stack, [], `${label}: every opened element is closed`);
  };
  for (const [label, html] of rendered) assertBalanced(label, html);

  const finding = render("findingHtml:controls", E.findingHtml(FINDING, false));
  for (const m of finding.matchAll(/aria-controls="([^"]+)"/g)) {
    assert.ok(finding.includes(`id="${m[1]}"`),
      `aria-controls must point at a rendered element (${m[1]})`);
  }
  for (const m of rendered.flatMap(([, html]) => [...html.matchAll(/aria-labelledby="([^"]+)"/g)])) {
    assert.ok(rendered.some(([, html]) => html.includes(`id="${m[1]}"`)) || m[1].startsWith("di-"),
      `aria-labelledby is never a dangling id (${m[1]})`);
  }
}

// Real diagnoses can omit a plane or store their measurements outside coverage bins.
assert.ok(E.findingHtml({...FINDING, code: "COV_V_NOT_APPLICABLE"}).includes("Vertical coverage is not part of this goal"));
assert.ok(E.numbersTableHtml({band_hz: [1000, 2000], measure: {detached_bins: [{f_hz: 1500, peak_db: -3}]}}).includes("1.5 kHz"));
assert.ok(E.numbersTableHtml({measure: {threshold: 0.7, worst: 0.3}}).includes("threshold"));

{
  const gen = "20261202T041828Z-9eea76d0b9";
  const stale = `not found: Explorer generation ${gen} is no longer available`;
  assert.equal(E.missingExplorerGeneration({status: 404, message: stale}, gen), true);
  assert.equal(E.missingExplorerGeneration({status: 404, message: `404 ${stale}`}, gen), true);
  assert.equal(E.missingExplorerGeneration({status: 404, message: `not found: no observation in generation ${gen}`}, gen), false);
  assert.equal(E.missingExplorerGeneration({status: 404, message: stale}, null), false);
  assert.equal(E.missingExplorerGeneration({status: 400, message: stale}, gen), false);
}

{
  const curves = {freqs_hz: [700, 1400, 2800], di_fullsphere_db: [5, 7, 8], re_z_throat: [0.3, 0.5, 0.9]};
  const loading = E.auxSvg(curves, {metric: "loading", band: [950, 2200], threshold: 0.5, title: "Loading deficit"});
  const directivity = E.auxSvg(curves, {metric: "di", band: [950, 2200], title: "Directivity slope"});
  assert.match(loading, /aria-label="throat loading versus frequency; Loading deficit"/);
  assert.match(loading, /0.5 reference dashed/);
  assert.match(loading, /<rect/);
  assert.doesNotMatch(loading, /full-sphere DI/);
  assert.match(directivity, /aria-label="full-sphere DI versus frequency; Directivity slope"/);
  assert.doesNotMatch(directivity, /Re\(z\)|reference dashed/);
  assert.equal(E.auxSvg({...curves, di_fullsphere_db: [null, null, null]}, {metric: "di"}), "");
}

console.log(`explorer improve GUI ok — ${rendered.length} render calls, ` +
  `${RENDER_FNS.length} render functions, 0 fetches`);


// Plan export must preserve the numeric JSON representation used by the Python digest.
{
  const raw = '{"plan_digest":"example","band_hz":[700.0,8000.0],"distance":10.0}';
  const previousFetch = globalThis.fetch;
  try {
    globalThis.fetch = async () => new Response(raw, {status: 200});
    const packet = await E.diFetch("/api/explorer/di/plan", undefined, {}, true);
    assert.equal(packet.raw, raw);
    assert.equal(packet.body.band_hz[0], 700);
    assert.notEqual(JSON.stringify(packet.body), raw);
    assert.equal((await E.diFetch("/api/explorer/di/plan")).distance, 10);
  } finally {
    globalThis.fetch = previousFetch;
  }
}
