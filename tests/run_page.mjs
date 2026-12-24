// The Runs list and the Run page in the browser code: order, filters, one honest line per horn, and no number without
// its band. `document` is a stub, as in the other GUI module tests.
import assert from "node:assert/strict";
const node = () => ({ id: "", className: "", classList: { toggle() {}, add() {}, remove() {} }, dataset: {}, style: {}, setAttribute() {}, removeAttribute() {}, append() {}, appendChild() {},
  addEventListener() {}, querySelector: () => null, querySelectorAll: () => [], replaceWith() {} });
globalThis.document = { addEventListener() {}, getElementById: node, createElement: node, querySelector: () => null, querySelectorAll: () => [],
  body: node(), documentElement: node() };
globalThis.matchMedia = () => ({ matches: false, addEventListener() {} });
globalThis.window = { addEventListener() {}, matchMedia, scrollTo() {} };
globalThis.location = { hash: "", href: "http://x/", search: "" };
globalThis.localStorage = globalThis.sessionStorage = { getItem: () => null, setItem() {}, removeItem() {} };
globalThis.MutationObserver = class { observe() {} };
globalThis.getComputedStyle = () => ({ getPropertyValue: () => "#123456" });

const app = await import("../hornlab_search/gui/static/app.js");
const page = await import("../hornlab_search/gui/static/run_page.js");
const { chartReadout } = await import("../hornlab_search/gui/static/charts.js");
const text = html => html.replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim();

// ── the Runs list ──────────────────────────────────────────────────
const hold = (h, hw, v, vw) => ({ h_deg: h, h_wobble: hw, v_deg: v, v_wobble: vw });
const row = (id, more = {}) => ({ id, name: id, family: "FREEFORM", brief: "room", n: 100, n_ok: 90, best_j: 5, seed_j: 10, mode: "screen", algorithm: "cma",
  started: "2026-11-01T00:00:00Z", last: "2026-11-01T01:00:00Z", dims: { mouth_w_mm: 500, mouth_h_mm: 390, depth_mm: 280 }, hold: hold(80, 4, 50, 4), ...more });
const flat = blocks => blocks.flatMap(([, rows]) => rows.map(r => r.id));
const a = row("a", { hold: hold(80, 2, 50, 9) }), b = row("b", { hold: hold(80, 5, 50, 5), last: "2026-11-03T00:00:00Z" }), none = row("none", { hold: { reason: "no design solved yet" }, dims: null, best_j: null });
assert.deepEqual(flat(app.orderRuns([a, none, b], "steady")), ["b", "a", "none"], "judged on the worse plane; no reading sorts last");
assert.deepEqual(flat(app.orderRuns([a, none, b], "steady", true)), ["a", "b", "none"], "no reading stays last when turned round");
assert.deepEqual(flat(app.orderRuns([a, b], "active")), ["b", "a"]);
assert.deepEqual(flat(app.orderRuns([a, none], "size")), ["a", "none"]);
const other = row("other", { brief: "axi", best_j: 0.1 }), blocks = app.orderRuns([a, other, row("a2", { best_j: 1 })], "score");
assert.equal(blocks.length, 2, "scores are only ordered inside one brief, version, fidelity and optimizer");
assert.ok(blocks.every(([heading]) => heading), "each group of comparable scores is named");
assert.deepEqual(flat(app.orderRuns([a, row("a2", { best_j: 1 })], "score")), ["a2", "a"]);

assert.ok(app.runMatchesText(a, "") && app.runMatchesText(a, "freeform ROOM") && !app.runMatchesText(a, "freeform axi"), "every typed word must match");

const html = app.runRowHtml(row("20261126T023830Z-screen-8991b8", { name: "beak", hold: hold(72.1, 4.66, 51.6, 6.3) }), null);
assert.ok(text(html).includes("72° ±4.7") && text(html).includes("52° ±6.3") && text(html).includes("500 × 390 × 280"));
assert.ok(html.includes('data-href="#/run/20261126T023830Z-screen-8991b8"') && html.includes("8991b8</span>") && text(html).includes("10% failed"));
assert.ok(app.runRowHtml(row("P~verify", { best_hash: "abc", hold: hold(80, 4, 50, 4) }), null).includes('data-tray-key="runs/P/verify/designs/abc"'), "a run's best horn can be picked from the list");
const bare = text(app.runRowHtml(none, null));
assert.ok(!/NaN|undefined|null/.test(bare) && !/±/.test(bare), "nothing solved is a dash, not a number: " + bare);
assert.ok(app.runRowHtml(row("x", { name: "<img src=x>" }), null).includes("&lt;img"), "names are text");
const long = app.runRowHtml(row("x", { brief: "room_landscape_80x50_900_hf1440_v11cd_open115_pm5const_size5" }), null);
assert.ok(long.includes("<span>pm5const_size5</span>") && long.includes('title="room_landscape_80x50_900_hf1440_v11cd_open115_pm5const_size5"'), "a long brief keeps its end in view");
assert.equal(app.whenText(null), "–");
assert.ok(/ago|min|h/.test(app.whenText(new Date(Date.now() - 3600e3).toISOString())) && /2025/.test(app.whenText("2025-03-04T05:06:07Z")));

// ── a star belongs to a horn, not to its run ───────────────────────
const favs = { favorites: [{ id: "FAV-009", design_hash: "ade407ab4ebf" }, { id: "FAV-001", design_hash: "best00000000" }], by_run: { r: ["FAV-009"] }, by_hash: { ade407ab4ebf: "FAV-009" } };
assert.deepEqual([app.favoritesOfRun(favs, "r", "e4c1f7c32297").mine, app.favoritesOfRun(favs, "r", "e4c1f7c32297").others.map(f => f.id)], [null, ["FAV-009"]]);
assert.equal(app.favoritesOfRun(favs, "r", "ade407ab4ebf").mine.id, "FAV-009");
assert.deepEqual(app.favoritesOfRun(null, "r", "x"), { mine: null, others: [] });

// ── the angle tiles ────────────────────────────────────────────────
const F = [250, 500, 900, 1400, 2000, 2800, 4000, 5600, 8000];
const range = (lo, hi, from) => F.map(f => f < from ? null : [lo, hi]);
const profile = { freqs_hz: F, h_min: range(75, 85, 900).map(x => x && x[0]), h_max: range(75, 85, 900).map(x => x && x[1]),
                  v_min: range(45, 55, 900).map(x => x && x[0]), v_max: range(45, 55, 900).map(x => x && x[1]) };
const win = page.runWindow(profile);
assert.deepEqual([win.h, win.v, win.from, win.to], [[75, 85], [45, 55], { h: 900, v: 900 }, 8000]);
const narrowing = page.runWindow({ ...profile, v_min: F.map((f, i) => f < 900 ? null : 70 - 4 * i) });
assert.ok(narrowing.h && !narrowing.v, "a range that moves with frequency is not one angle's range");
assert.equal(page.runWindow(null), null);

const steady = page.scoredHold(F, F.map(() => 80), 900, 8000);
assert.deepEqual([steady.deg.toFixed(3), steady.wobble.toFixed(3), steady.from, steady.to, steady.gaps], ["80.000", "0.000", 900, 8000, 0]);
assert.equal(page.scoredHold(F, F.map((f, i) => i === 5 ? null : 80), 900, 8000).gaps, 1, "a hole in the band is counted, not bridged");
assert.equal(page.scoredHold([1000, 2000, 4000], [80, 80, 80], 900, 8000), null, "three points hold no angle");

const own = hold(72.1, 4.66, 51.6, 6.3);
const tiles = page.holdTilesHtml(own, { h: { deg: 72, wobble: 4.7, from: 900, to: 8000 }, v: { deg: 57.6, wobble: 12.5, from: 1065, to: 8000 } }, win);
assert.ok(text(tiles).includes("Holds H 0.9–8 kHz") && text(tiles).includes("3° under 75–85°"), text(tiles));
assert.ok(text(tiles).includes("58° ±12.5 from 1.1 kHz"), "a brief that scores V from lower down gets its own reading, with its band: " + text(tiles));
const short = page.holdTilesHtml({ reason: "solved 500-5500 Hz, which does not cover 900 Hz-8 kHz" }, { h: { deg: 70, wobble: 9.6, from: 1200, to: 5500 } });
assert.ok(text(short).includes("70° ±9.6") && text(short).includes("1.2 kHz–5.5 kHz"), "a shorter band is used only under its own name");
assert.ok(text(short).includes("– solved 500-5500 Hz"), "the plane without a reading says why");

// ── the different horns of a run ───────────────────────────────────
const wall = { kind: "section", h: [[0, 18], [200, 250], [205, 250], [0, 22]], v: [[0, 18], [200, 170], [205, 170], [0, 22]] };
const horn = (hash, more = {}) => ({ hash, rank: 1, j: 9.47, hold: own, similar: 0, dims: [497.3, 344.8, 209.7], why: [], profile: null, curve: { freqs_hz: F, bw_h_deg: F.map(() => 80), bw_v_deg: F.map(() => 50) }, ...more });
const rep = { kinds: 180, solved: 300, read: 300, no_response: 2, folded_by: "size and held angle",
  designs: [horn("e4c1f7c32297"), horn("024ea43d39ec", { rank: 2, j: 9.7, similar: 1, profile: wall }), horn("ade407ab4ebf", { rank: undefined, j: 9.71, near_copy_of: "024ea43d39ec" }), horn("4900dcfc4258", { rank: 98, j: 19.25, why: ["steadiest"] })] };
const table = page.runDesignsHtml(rep, { runId: "P~verify", bestHash: "e4c1f7c32297", starred: { ade407ab4ebf: "FAV-009" }, window: win });
const lines = table.split("<tr").slice(2).map(text);
assert.ok(lines[0].includes("best score, shown above") && lines[1].includes("+1 like it") && lines[1].includes("+0.23"));
assert.ok(lines[2].includes("★") && lines[2].includes("near copy of #2") && lines[3].includes("98") && lines[3].includes("steadiest"));
assert.ok(table.includes(encodeURIComponent("runs/P/verify/designs/024ea43d39ec")) && table.includes("&amp;tab=improve"), "a nested run's key uses its real path");
assert.equal((table.match(/class="shape-cuts"/g) || []).length, 1, "a wall is drawn only for the horn whose mesh is here");
assert.ok(table.includes('data-tray-key="runs/P/verify/designs/e4c1f7c32297"'), "each horn can be picked for the side-by-side page");
assert.ok(!page.runDesignsHtml({ ...rep, designs: [horn("e4c1f7c32297")] }, { runId: "r" }).includes("Shape, H and V cut"), "no mesh in the folder: no empty column");
assert.ok(!/NaN|undefined/.test(table));
const note = page.runDesignsNote(rep, win);
assert.ok(text(note).startsWith("180 different horns among 300 solved designs") && text(note).includes("2 left out: no stored response"));
assert.ok(text(page.runDesignsNote({ ...rep, kinds: 1, solved: 81, no_response: 0, designs: [horn("a")] })).startsWith("One horn: all 81"));
assert.ok(text(page.runDesignsNote({ ...rep, solved: 2000, read: 1500 })).includes("only the best 1,500 were read"));
assert.ok(text(page.runDesignsHtml({ designs: [], solved: 12 }, { runId: "r" })).includes("none kept its stored response"));
const noAngle = [horn("a", { hold: { reason: "solved 500-5500 Hz" } })];
assert.ok(!page.runDesignsHtml({ ...rep, designs: noAngle }, { runId: "r" }).includes("Holds H") && page.runDesignsNote({ ...rep, designs: noAngle }).includes("no held angle, because these were solved 500-5500 Hz"));

// ── what costs points, and the shape numbers ───────────────────────
const terms = [{ key: "constancy", label: "Constancy", wLabel: "×1", best: 4.62, seed: 14.95 }, { key: "size_penalty", label: "Size penalty (brief)", wLabel: "×1", best: 0, seed: 0 },
  { key: "z_smooth", label: "Z smoothness", wLabel: "(w=0)", best: 0, seed: 0 }, { key: "cd_lw", label: "CD listening window", wLabel: "×1.5", best: 1.38, seed: null }];
assert.equal(page.costSentence(terms), "Constancy costs the best horn most: 4.62 of its 6.00 points (77%), then CD listening window (23%).");
assert.equal(page.costSentence([]), "");
const costs = page.scoreTableHtml(terms);
assert.ok(text(costs).includes("Not scored by this brief: Z smoothness.") && text(costs).includes("77%") && !/NaN|null/.test(costs));
const params = page.paramTableHtml([{ key: "w", lo: 0, hi: 10, best: 9.9, top_lo: 8, top_hi: 10, rho: -0.5, at_lo: 0, at_hi: 5 }, { key: "q", lo: 1, hi: 1, best: 1, rho: null, at_lo: 1, at_hi: 0 }]);
assert.ok(text(params).includes("5/6 high") && params.includes("left:99.0%") && !/NaN|1\/6/.test(params), "one design at a limit is no signal; a fixed knob has no place on its bar");
const named = page.paramTableHtml([{ key: "throat_mm", lo: 20.5, hi: 44, best: 36, rho: 0.1, at_lo: 0, at_hi: 0 }], key => `<abbr title="Throat">${key}</abbr>`);
assert.ok(named.includes('<abbr title="Throat">throat_mm</abbr>') && /20\.5.*44.*36/s.test(text(named)), "the raw key with its explanation, then low, high and best");
assert.ok(text(page.paramTableHtml([])).includes("Not stored for this run"));

// ── the throat load's fall after its peak ──────────────────────────
const fell = { db: 8.39, peak_hz: 700, peak: 3.39, dip_hz: 1065, dip: 0.491, points: 13, gap_oct: 1 / 3, below: { hz: 643.3, r: 4.639 } };
const inBand = { db: 6.1, peak_hz: 1763.2, peak: 2.0, dip_hz: 2573, dip: 0.49, points: 13, gap_oct: 1 / 3 }, never = { db: 0, points: 13, gap_oct: 1 / 12 }, unread = { reason: "solved 900-8000 Hz, which does not cover 700 Hz-8 kHz" };
assert.deepEqual(page.swingText(fell), { value: "8.4 dB", note: "3.39 ρc at 700 Hz, 0.49 at 1.1 kHz" });
assert.deepEqual([page.swingText(never).value, page.swingText(unread), page.swingText(null)], ["none", { value: "–", note: unread.reason }, { value: "–", note: "not measured" }], "no reading is a dash with its reason, never 0 dB");
assert.equal(text(page.swingSentence(fell)), "Falls from 3.39 at 700 Hz to 0.49 by 1.1 kHz: a swing of 8.4 dB . Its peak, 4.64 at 643 Hz, is below the range counted.");
assert.equal(text(page.swingSentence(inBand)), "Peaks at 2.00 near 1.8 kHz, then falls back to 0.49 by 2.6 kHz: a swing of 6.1 dB .");
const figure = page.loadFigHtml(fell, "<svg></svg>");
assert.ok(text(figure).includes("up to 1/3 octave apart; a narrower resonance could hide") && text(figure).includes("Dashed: reactance"));
assert.equal(figure.replace(/<div class="cap">[^]*?<\/div>|<p[^]*?<\/p>/g, "").match(/<div>/g).length, 2, "words above and plot below: the figures of one row line up in three parts");
assert.ok(text(page.loadFigHtml(unread, "<svg></svg>", { reactance: false })).includes("not read: solved 900-8000 Hz") && !page.loadFigHtml(unread, "").includes("could hide"));
assert.ok(text(page.scoreTableHtml([{ key: "constancy", label: "Constancy", wLabel: "×1", best: 4.62 }], { swing: fell })).includes("No term measures the throat load's swing, 8.4 dB here."));
for (const [what, rows, swing] of [["a score with a smoothness term", [{ key: "z_smooth", label: "Z", wLabel: "×1", best: 1 }], fell], ["an even load", terms.slice(0, 1), never], ["an unread load", terms.slice(0, 1), unread]])
  assert.ok(!page.scoreTableHtml(rows, { swing }).includes("No term measures"), what);
const loads = page.runDesignsHtml({ ...rep, designs: [horn("a", { load_swing: fell }), horn("b", { load_swing: never, why: ["even_load"] }), horn("c", { load_swing: unread })] }, { runId: "r" });
assert.ok(text(loads).includes("Load swing") && text(loads).includes("8.4 dB") && text(loads).includes("evenest load") && loads.includes(`title="${unread.reason}"`));
assert.ok(!table.includes("Load swing"), "no throat load in the folder: no empty column");
const [bad, good, unknown] = [row("bad", { load_swing: fell }), row("good", { load_swing: never }), row("unknown", { load_swing: unread })];
assert.deepEqual(flat(app.orderRuns([unknown, bad, good], "load")), ["good", "bad", "unknown"]);
assert.deepEqual(flat(app.orderRuns([unknown, bad, good], "load", true)), ["bad", "good", "unknown"], "a run without a reading stays last either way");
assert.ok(text(app.runRowHtml(bad, null)).includes("8.4 dB") && app.runRowHtml(unknown, null).includes(`title="${unread.reason}"`));

// ── the readout under the pointer ──────────────────────────────────
const frame = { X: x => x, Y: y => y, W: 100, H: 50, m: { l: 0, r: 0, t: 0, b: 0 }, series: [{ name: "best", color: "c", pts: [[10, 1], [20, null], [30, 3]] }, { name: "start", color: "d", pts: [[10, 5], [20, 6]] }] };
assert.deepEqual(chartReadout(frame, 19), { x: 20, at: 20, rows: [{ name: "start", color: "d", dash: false, y: 6 }] }, "a line with no sample there is not read");
assert.deepEqual(chartReadout(frame, 27).rows.map(r => r.y), [3], "the nearest sample, never a value between two");
assert.equal(chartReadout(frame, 400), null);

// ── names on a chart never print over each other ────────────────────
const { chart } = await import("../hornlab_search/gui/static/charts.js");
class Node { constructor(tag) { this.tag = tag; this.attrs = {}; this.children = []; this.style = {}; this.dataset = {}; this.textContent = ""; }
  setAttribute(k, v) { this.attrs[k] = String(v); } getAttribute(k) { return this.attrs[k] ?? null; } appendChild(c) { this.children.push(c); return c; }
  getBoundingClientRect() { return { width: 600, height: 230, left: 0, top: 0 }; } querySelectorAll() { return []; } addEventListener() {} }
document.createElementNS = (_ns, tag) => new Node(tag);
const drawn = spec => { const svg = new Node("svg"); chart(svg, { xlog: true, ylim: [-3, 6], yticks: [0, 3], series: [{ pts: [[500, 1], [5500, 1]], color: "c" }], ...spec }); return svg; };
const names = svg => svg.children.filter(n => n.tag === "text").map(n => [n.textContent, +n.attrs.y]);
const axis = names(drawn({ xlim: [500, 5500], xticks: [500, 1000, 2000, 5000, 5500] })).map(([t]) => t);
assert.ok(axis.includes("5.5k") && axis.includes("2k") && !axis.includes("5k"), "the end of the axis keeps its name, its close neighbour gives way: " + axis);
const refs = Object.fromEntries(names(drawn({ xlim: [500, 5500], ylim: [-3, 60], refLines: [{ y: 1, label: "1 ρc" }, { y: 0.7, label: "0.7 ρc" }, { y: 40, label: "far" }] })).filter(([t]) => /ρc|far/.test(t)));
assert.ok(refs["0.7 ρc"] - refs["1 ρc"] >= 10 && refs.far < refs["1 ρc"] - 50, "two close lines: one name above, one below: " + JSON.stringify(refs));
assert.ok(!page.runDesignsNote({ ...rep, designs: noAngle }).includes("angle held</span>") && note.includes("angle held</span>"), "the key names only what is drawn");
console.log(JSON.stringify("run pages ok"));
