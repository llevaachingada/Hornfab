// The page of one horn, the compare list and the side-by-side page, as the browser builds them. Each check reads the
// rendered text: what is measured is shown with its band, what is missing says so, and unlike scores are never ranked.
import assert from "node:assert/strict";
const node = () => ({ id: "", className: "", classList: { toggle() {}, add() {}, remove() {} }, dataset: {}, style: {}, setAttribute() {}, removeAttribute() {}, append() {}, appendChild() {},
  addEventListener() {}, querySelector: () => null, querySelectorAll: () => [], replaceWith() {} });
const store = new Map(), events = [];
globalThis.document = { addEventListener() {}, dispatchEvent: e => events.push(e.type), getElementById: node, createElement: node, querySelector: () => null, querySelectorAll: () => [],
  body: node(), documentElement: node() };
globalThis.matchMedia = () => ({ matches: false, addEventListener() {} });
globalThis.window = { addEventListener() {}, matchMedia, scrollTo() {} };
globalThis.location = { hash: "", href: "http://x/", search: "" };
globalThis.localStorage = { getItem: k => store.get(k) ?? null, setItem: (k, v) => store.set(k, v), removeItem: k => store.delete(k) };
globalThis.sessionStorage = { getItem: () => null, setItem() {}, removeItem() {} };
globalThis.MutationObserver = class { observe() {} };
globalThis.getComputedStyle = () => ({ getPropertyValue: () => "#123456" });

const P = await import("../hornlab_search/gui/static/horn_page.js");
const C = await import("../hornlab_search/gui/static/horn_compare.js");
const T = await import("../hornlab_search/gui/static/tray.js");
const R = await import("../hornlab_search/gui/static/run_page.js");
const text = html => html.replace(/<[^>]*>/g, " ").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/\s+/g, " ").trim();
const clean = (html, what) => assert.ok(!/\bNaN\b|undefined|\bnull\b|\[object/.test(text(html)), `${what} prints a raw missing value: ${text(html).match(/.{40}(NaN|undefined|null|\[object).{20}/)?.[0]}`);

// ── the compare list ───────────────────────────────────────────────
const key = n => `runs/r/designs/${String(n).repeat(12)}`;
for (const n of [1, 2, 3]) assert.equal(T.trayAdd(key(n), `horn ${n}`), "");
assert.equal(T.trayAdd(key(2)), "", "adding a horn twice is not an error");
assert.deepEqual(T.trayItems().map(x => x.slot), [0, 1, 2], "and does not list it twice");
T.trayRemove(key(1));
assert.deepEqual(T.trayItems().map(x => [x.label, x.slot]), [["horn 2", 1], ["horn 3", 2]], "the others keep their colour");
T.trayAdd(key(4), "horn 4");
assert.equal(T.trayItems().at(-1).slot, 0, "a newcomer takes the free colour");
for (const n of [5, 6, 7]) assert.equal(T.trayAdd(key(n)), "");
assert.match(T.trayAdd(key(8)), /holds 6 horns/, "a seventh is refused in words");
assert.equal(new Set(T.trayItems().map(x => x.slot)).size, 6, "six horns, six colours");
assert.equal(T.trayItems().find(x => x.key === key(5)).label, "5".repeat(12), "without a name the hash stands in");
const slots = T.slotsFor([key(9), key(2), key(3)]);
assert.deepEqual([slots.get(key(2)), slots.get(key(3)), slots.get(key(9))], [1, 2, 0], "a horn opened from a link never takes a picked horn's colour");
assert.equal(T.dockHtml(T.trayItems(), "#/explorer?cmp=a"), "", "the comparison already lists its horns");
assert.ok(text(T.dockHtml()).includes("Compare 6 horns") && T.dockHtml().includes("#/explorer?cmp="));
assert.ok(T.dockHtml([{ key: "k", label: "<img src=x>", slot: 0 }]).includes("&lt;img"), "names are text");
assert.ok(text(T.dockHtml([{ key: "k", label: "one", slot: 0 }])).includes("Pick another"));
store.set("hornlab.tray", "{broken"); assert.ok(Array.isArray(T.trayItems()), "a damaged list does not stop the page");
store.set("hornlab.tray", JSON.stringify({ not: "a list" })); assert.deepEqual(T.trayItems(), []);
T.trayClear(); assert.equal(T.dockHtml(), "", "nothing picked, no bar");
assert.ok(events.length && events.every(e => e === "hornlab:tray"), "every page hears about a change");

// ── a horn with everything stored ──────────────────────────────────
const F = [250, 500, 900, 1400, 2000, 2800, 4000, 5600, 8000], all = v => F.map(() => v), hash = "e4c1f7c32297";
const curves = (h = 80, v = 50) => ({ freqs_hz: F, bw_h_deg: all(h), bw_v_deg: all(v), main_lobe_h_deg: all(h), main_lobe_v_deg: all(v), di_fullsphere_db: F.map((_, i) => 6 + i), di_db: null, re_z_throat: F.map((_, i) => i / 6) });
const target = { coverage_h_deg: 80, coverage_v_deg: 50, band_lo_hz: 350, band_hi_hz: 8000 };
const limits = [["g_n", 1, 3, 2.99], ["g_T", 0, 2, 1]].map(([k, lo, hi, value]) => ({ key: k, lo, hi, value, rho: 0.4, top: [value], best: value }));
const horn = (id = hash, { brief = "room", version = 11, fitness = null, j = 9.47, generator = "grid", c = curves(), values = [2.99, 1], family = "FREEFORM", method = "search_cma", mesh = false } = {}) => {
  const run = { id: "r", name: "beak", brief, objective_version: version, fitness, generator };
  return P.hornModel({
    observation: { key: `runs/r/designs/${id}`, design_hash: id, physical_id: `p${id}`, family, method, tier: "screen", native_j: j, dims_mm: [497, 345, 210], has_mesh: mesh, scalars: { di_slope_db_per_dec: 6.7, n_multilobe_h: 0, n_multilobe_v: 0 }, features: { loading_onset_hz: 1400, loading_status: "valid" } },
    curves: c, run, home: { h_deg: 80, h_wobble: 1.2, v_deg: 50, v_wobble: 2.3, v_900_deg: 108 }, links: { run: "#/run/r", run_id: "r" }, same_geometry: [], lineage: null },
  { run, j, rank: 1, of: 300, best: { hash: id, j }, target, limits: limits.map((p, i) => ({ ...p, value: values[i] })), fixed: { throat: 25.4 }, solve: { n: 44, created_utc: "2026-11-28T00:00:00Z" }, breakdown: { available: false, reason: "No terms are stored." } }, null, "404 not found");
};
const m = horn(), head = text(P.headHtml(m));
assert.ok(head.includes("beak") && head.includes(hash) && head.includes("best score of its run") && head.includes("#1 of 300"), head);
assert.ok(head.includes("80° ±1.2") && head.includes("50° ±2.3") && head.includes("0.9–8 kHz"), "each plane's angle, its wobble and the band it was read over");
assert.ok(head.includes("1.4 kHz") && head.includes("108°") && head.includes("J v11") && head.includes("80 × 50°"));
assert.ok(head.includes("1 of 2 shape numbers"), "a number at the end of its range is counted");
clean(P.headHtml(m), "the header");

const overview = P.overviewHtml(m);
for (const h of ["Beamwidth (−6 dB) — horizontal", "Beamwidth (−6 dB) — vertical", "Directivity index", "Throat impedance", "what costs points", "Shape parameters", "Record"]) assert.ok(text(overview).includes(h), `the Overview shows ${h}`);
assert.ok(text(overview).includes("mesh of this horn is not in this runs folder") && text(overview).includes("Its full solve could not be read here: 404 not found"), "what cannot be drawn says why");
assert.ok(!overview.includes(`data-draw="off"`) && overview.includes("no-maps"), "no empty box for a chart that has no data");
clean(overview, "the Overview");

// ── what is not known is not claimed ───────────────────────────────
assert.deepEqual([["balloon", true], ["cuts_estimate", false], ["", null], [undefined, null]].map(([s, want]) => P.diRange({ freqs: F, di: all(10), di_source: s }).sphere === want), [true, true, true, true], "an unknown source is not called an estimate, nor a full sphere");
assert.equal(P.diRange({ freqs: F, di: all(null) }), null);
const load = (hz, status, r = { freqs: F }) => P.loadsFrom({ features: { loading_onset_hz: hz, loading_status: status }, scalars: {} }, r);
assert.match(load(250, "censored_low").value, /^≤/, "already loaded at the lowest solved point is only a bound");
assert.deepEqual([load(null, "not_reached").note, load(null, null).note, load(null, null).value], ["never reaches 0.7 ρc", "not measured", "–"]);
const side = (h, v) => P.sideBeams({ scalars: {} }, { outside_peak_h_db: h, outside_peak_v_db: v });
assert.deepEqual([side([-9, -7], [-8, null]), side([-9, -2.5], [-8]), side([-9], null), side(null, null)], ["none above −6 dB", "up to −2.5 dB", "none above −6 dB; V not measured", "not measured"], "one plane does not answer for the other");
const empty = P.hornModel({ observation: { key: "runs/r/designs/abc", design_hash: "abc", tier: "screen" }, curves: null, links: {}, home: { reason: "no stored beamwidth samples" } });
for (const [what, html] of [["header", P.headHtml(empty)], ["Overview", P.overviewHtml(empty)], ["Improve", P.improveHtml(empty, "")], ["History", P.historyHtml(empty)]]) { clean(html, `an empty horn's ${what}`); assert.ok(!/(^|\s)0(\.0+)? (dB|kHz|Hz)/.test(text(html)), `${what}: missing is not zero`); }
assert.ok(text(P.headHtml(empty)).includes("not stored") && text(P.overviewHtml(empty)).includes("No response curves are stored"));

// ── the throat load's swing: one reading, on every view of the horn ─
const fell = { db: 8.39, peak_hz: 700, peak: 3.39, dip_hz: 1065, dip: 0.491, points: 13, gap_oct: 1 / 3 }, even = { db: 0, points: 13, gap_oct: 1 / 3 };
const swings = { ...m, swing: fell };
assert.ok(text(P.headHtml(swings)).includes("8.4 dB") && text(P.headHtml(swings)).includes("3.39 ρc at 700 Hz, 0.49 at 1.1 kHz"));
assert.ok(text(P.overviewHtml(swings)).includes("Falls from 3.39 at 700 Hz") && text(P.overviewHtml(swings)).includes("could hide between them"));
assert.ok(text(P.headHtml(empty)).includes("Load swing – not measured") && text(P.overviewHtml(empty)).includes("No response curves are stored"));
const byLoad = text(C.compareHtml([swings, { ...horn("ade407ab4ebf"), swing: even }, { ...horn("abc"), swing: { reason: "no stored throat resistance" } }]));
assert.ok(byLoad.includes("Load swing") && byLoad.includes("8.4 dB") && byLoad.includes("none") && byLoad.includes("no stored throat resistance"), byLoad);

// ── Improve and History ────────────────────────────────────────────
const improve = P.improveHtml(m, `<div id="hp-next"><h3>Prepare a follow-up search</h3></div>`);
assert.ok(text(improve).includes("g_n") && text(improve).includes("Design checks") && improve.includes(`id="hp-next"`) && improve.includes("data-di-content"), "strays, limits, a follow-up and the checks share one tab");
const solve = (id, key) => ({ observation: { ...m.o, key, tier: "verify", native_j: 9.5, physical_id: id }, curves: curves(), home: m.hold, run: m.label });
const past = text(P.historyHtml(m, { siblings: [solve("other", "runs/v/designs/x"), solve(m.o.physical_id, "runs/w/designs/x")], follow: [] }));
assert.ok(past.includes("its own solve") && past.includes("identical") && past.includes("None yet"), "a copied response is not counted as a second solve");
assert.ok(text(P.historyHtml(m)).includes("could not be read"), "an unreadable list is not an empty one");
const follow = brief => [{ setup: "examples/a.yaml", goal: "refine", runs: [{ id: "z", name: "child", brief, objective_version: 11, fitness: null, best_j: 9.17, best_hash: "ffff00000000", dims: null, hold: { h_deg: 79, h_wobble: 1, v_deg: 50, v_wobble: 1 } }] }];
assert.ok(text(P.historyHtml(m, { follow: follow("room") })).includes("−0.30"), "same brief and version: the change is shown");
assert.ok(text(P.historyHtml(m, { follow: follow("axi") })).includes("other brief") && !text(P.historyHtml(m, { follow: follow("axi") })).includes("−0.30"), "another brief: no difference is worked out");

// ── side by side ───────────────────────────────────────────────────
const b = horn("ade407ab4ebf", { j: 9.7, values: [2.0, 1] }), page = C.compareHtml([m, b]);
assert.ok(C.sameYardstick([m, b]) && text(page).includes("+0.23") && !text(page).includes("not comparable"));
assert.deepEqual(C.shapeDifferences([m, b]).map(r => r.key), ["g_n"], "only the numbers that differ");
assert.ok(text(page).includes("Compare 2 horns") && page.includes("data-cmp-drop") && !page.includes("Walls at one scale"), "no box for walls nobody stored");
clean(page, "the comparison");
for (const [what, more] of [["brief", { brief: "axi" }], ["score version", { version: 10 }], ["fitness", { fitness: "home_w1_v1" }], ["unrecorded brief", { brief: null }]]) {
  const other = text(C.compareHtml([m, horn("ade407ab4ebf", { j: 9.7, ...more })]));
  assert.ok(other.includes("not comparable") && !other.includes("+0.23"), `another ${what}: both scores are shown, no difference`);
}
assert.equal(C.shapeDifferences([m, horn("b", { generator: "spline" })]), null, "another shape law can use the same name for another thing");
assert.ok(!/\b(winner|best overall|best horn)\b/i.test(text(page)), "the comparison names no winner");
const gone = text(C.compareHtml([], { lost: [{ key: "runs/nope/designs/x", why: "It is not in this index." }] }));
assert.ok(gone.includes("Nothing to compare") && gone.includes("runs/nope/designs/x") && gone.includes("not in this index"));
assert.ok(C.compareHtml([horn("c", { family: "<img src=x>" }), m]).includes("&lt;img"));
const colours = ks => C.chartHorns(ks).map(h => h.color);
T.trayAdd(m.o.key); T.trayAdd(b.o.key);
assert.deepEqual([colours([m, b]), colours([b])], [["--cat-1", "--cat-2"], ["--cat-2"]], "dropping one horn does not repaint the other");

// ── a horn of a run can be picked where it is listed ───────────────
assert.equal(R.hornKey("P~verify", "abc"), "runs/P/verify/designs/abc", "one key per horn, whatever page it is picked on");
console.log(JSON.stringify({ ok: true }));
