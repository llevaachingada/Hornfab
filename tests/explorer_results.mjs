// Result cards, table and the shared beam module: what is drawn, and what is said when there is nothing to draw.
import assert from "node:assert/strict";
import { beamDomain, beamLegendHtml, beamReadout, beamSvg, HOME_WINDOW, holdHtml, holdPlaneHtml, holdText,
         SOFT_WOBBLE_DEG, windowMiss } from "../hornlab_search/gui/static/beam.js";
import { activeMoreFilters, emptyResultHtml, foldedText, goalWindow, tableHtml, whyHtml } from "../hornlab_search/gui/static/explorer.js";

const hold = { h_deg: 75.2, h_wobble: 5.31, v_deg: 57.4, v_wobble: 2.9, v_900_deg: 99 };
// Angle and wobble are always shown together, for both planes.
assert.equal(holdText(hold), "H 75° ±5.3, V 57° ±2.9");
const both = holdHtml(hold, { window: HOME_WINDOW });
for (const bit of ["75°", "±5.3", "57°", "±2.9", "2° over"]) assert.ok(both.includes(bit), bit);
// Owner amendment 2026-12-14: about 5° is a soft reference. A wobble past it must not read as a failure.
assert.equal(SOFT_WOBBLE_DEG, 5);
const rough = holdHtml({ ...hold, h_wobble: 11 }, { window: HOME_WINDOW, bar: true }).toLowerCase();
for (const word of ["fail", "pass", "reject", "bad", "warn", "limit"]) assert.ok(!rough.includes(word), `verdict word: ${word}`);
// Missing evidence stays missing, with its reason; it never becomes 0°.
for (const gone of [null, undefined, {}, { reason: "solved 1000-4000 Hz" }, { h_deg: null, h_wobble: null }]) {
  assert.ok(!/\d°/.test(holdHtml(gone)), JSON.stringify(gone));
  assert.ok(!/\d°/.test(holdPlaneHtml(gone, "h")), JSON.stringify(gone));
}
assert.ok(holdHtml({ reason: "solved 1000-4000 Hz" }).includes("solved 1000-4000 Hz"));
assert.equal(windowMiss("h", 74.7, HOME_WINDOW), "");             // within half a degree reads as inside
assert.equal(windowMiss("h", 71, HOME_WINDOW), "4° under");
assert.equal(windowMiss("v", 71, { h: [60, 70], v: null }), "");  // no vertical range asked for, no verdict on it

const curve = { freqs_hz: [500, 1000, 2000, 4000, 8000], bw_h_deg: [180, 80, 78, null, 74], bw_v_deg: [180, 90, 52, 50, 48] };
const svg = beamSvg(curve, { window: HOME_WINDOW, hold });
const hPath = svg.match(/beam-line beam-h"><path d="([^"]+)"/)[1], vPath = svg.match(/beam-line beam-v"><path d="([^"]+)"/)[1];
assert.equal((hPath.match(/M/g) || []).length, 2, "a missing sample breaks the line instead of being bridged");
assert.equal((vPath.match(/M/g) || []).length, 1);
assert.equal((svg.match(/beam-win/g) || []).length, 2);
assert.ok(svg.includes("aria-label") && svg.includes("H 75° ±5.3"));
assert.equal(beamSvg(null), ""); assert.equal(beamSvg({ freqs_hz: [] }), "");
// A search range on one plane only draws one band, over the band the search asked about.
const own = goalWindow({ h_lo: 60, h_hi: 70, band_lo: 1000, band_hi: 4000 });
assert.deepEqual([own.h, own.v, own.to, own.name], [[60, 70], null, 4000, "your range"]);
assert.equal((beamSvg(curve, { window: own }).match(/beam-win/g) || []).length, 1);
assert.ok(beamDomain([curve], { window: own }).y.every(Number.isFinite));
assert.ok(beamLegendHtml({ window: own }).includes("your range") && !beamLegendHtml().includes("home window"));
assert.equal(goalWindow({ rank: "sort", sort: "home_fit_deg" }), HOME_WINDOW);
assert.equal(goalWindow({ rank: "sort", sort: "width_mm" }), null, "the home window is not imposed on another goal");
// One runaway horn must not flatten everyone else's chart, and the readout names solved samples only.
const wild = { freqs_hz: curve.freqs_hz, bw_h_deg: [360, 360, 360, 360, 360], bw_v_deg: [360, 360, 360, 360, 360] };
assert.ok(beamDomain([...Array(40).fill(curve), wild]).y[1] < 200);
assert.equal(beamReadout(curve, 3900).text, "4.0 kHz  H not measured  V 50°");
assert.equal(beamReadout(curve, 1100).hz, 1000);

// "Close copies": each choice says what it left out in its own words.
assert.equal(foldedText("kind", 0), "");
assert.ok(foldedText("kind", 1234).includes("near-copies") && foldedText("run", 5).includes("same runs") && foldedText("family", 5).includes("typologies"));

// Nothing listed has two different causes. Horns that fit but cannot be ordered are not "no horns".
const q = new URLSearchParams("w_max=60&sort=home_fit_deg");
const unsorted = emptyResultHtml({ counts: { ranked: 0, eligible: 2 }, ranking: { key: "home_fit_deg", label: "x" }, relaxations: [] }, q);
assert.ok(unsorted.includes("2 horns fit your limits") && !unsorted.includes("No stored horn"));
assert.ok(!unsorted.includes("sort=home_fit_deg") && unsorted.includes("sort=width_mm"), "offers only an order that is not already in use");
const none = emptyResultHtml({ counts: { ranked: 0, eligible: 0 }, ranking: {}, relaxations: [
  { constraint: "w_max", current: 60, admitted_if_removed: 12 }, { constraint: "h_max", current: 40, admitted_if_removed: 0 }] }, q);
assert.ok(none.includes("No stored horn meets every requirement") && none.includes("12 horns") && !none.includes("0 horns"));
assert.ok(none.includes("would still leave nothing"));
assert.equal(emptyResultHtml({ counts: { ranked: 3, eligible: 3 } }, q), "");

// A filter hidden inside "More filters" is counted on the closed panel; server defaults are not filters.
assert.deepEqual(activeMoreFilters(new URLSearchParams("w_max=500&evidence=measured&h_lo=70&cohort=all")), ["h_lo"]);
// Load swing: a column to sort by, a fact on the card, and a dash where the load was not solved over the band.
const listed = (hash, swing) => ({ key: `runs/r/designs/${hash}`, run: "runs/r", design_hash: hash, family: "OSSE", home: hold, dims_mm: [500, 390, 280], rank: 0, native_j: 4, load_swing_db: swing, features: {} });
const byLoad = { rows: [listed("aaa", 0.42), listed("bbb", null)], counts: {}, ranking: { mode: "sort", key: "load_swing_db", label: "Load swing" }, query: { rank: "sort", sort: "load_swing_db" } };
globalThis.localStorage ??= { getItem: () => null };
const table = tableHtml(byLoad, new URLSearchParams("sort=load_swing_db"), null), cells = table.split("<tr").slice(2);
assert.ok(/aria-sort="ascending"[^>]*><a[^>]*>Load swing/.test(table) && cells[0].includes(">0.4</td>") && cells[1].includes(">—</td>") && !/NaN|undefined/.test(table));
assert.equal((table.match(/Load swing/g) || []).length, 1, "the column in use is not listed twice");
assert.ok(whyHtml(byLoad.rows[0]).includes("load swing 0.4 dB") && !whyHtml(byLoad.rows[1]).includes("load swing"));
assert.deepEqual(activeMoreFilters(new URLSearchParams("load_swing_max=2")), ["load_swing_max"]);
console.log("explorer results ok");
