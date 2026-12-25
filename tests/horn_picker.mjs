// The horn line and the search window's rows, and the "How sure?" scale: what they say, above all when something is missing.
import assert from "node:assert/strict";
import { hornHref, hornParts, nestedWhy, hornRowsHtml, pickedHtml } from "../hornlab_search/gui/static/horn_picker.js";
import { STEPS, howSureHtml } from "../hornlab_search/gui/static/how_sure.js";

const horn = { key: "runs/nights/x/20261126T010000Z-screen-aaaaaa/designs/aaaaaaaaaaaa", design_hash: "aaaaaaaaaaaa", tier: "screen",
  family: "OSSE", dims_mm: [480.4, 300, 200], name: "<b>first", home: { h_deg: 80, h_wobble: 2, v_deg: 50, v_wobble: 3 },
  load_swing_db: null, has_curves: false };

assert.deepEqual(hornParts(horn.key), { run: "nights~x~20261126T010000Z-screen-aaaaaa", design: "aaaaaaaaaaaa" });
assert.deepEqual(hornParts("nonsense"), { run: "", design: "" });
assert.ok(nestedWhy(horn).includes("inside another folder") && nestedWhy({ key: "runs/20261126T010000Z-screen-aaaaaa/designs/aaaaaaaaaaaa" }) === "");
assert.ok(hornHref(horn.key, "g1").endsWith("&gen=g1") && !hornHref(horn.key).includes("gen"));

const line = pickedHtml(horn);
assert.ok(line.includes("480 × 300 × 200 mm") && line.includes("screened") && line.includes("Change horn"));
assert.ok(line.includes("&lt;b&gt;first") && !line.includes("<b>first"));                        // names are text, never markup
assert.ok(!line.includes("load swing"), "an unmeasured load swing is left out, not shown as 0");
assert.ok(pickedHtml(null, { lost: "abc: not here" }).includes("abc: not here"));

const data = { query: "first", unavailable: [{ label: "Runs", reason: "disk <gone>" }], groups: [{ label: "Starred", total: 9, rows: [horn] }] };
const rows = hornRowsHtml(data, "first", { why: r => r.has_curves ? "" : "no beam-width curves stored" });
assert.ok(rows.includes("1 of 9") && rows.includes('aria-disabled="true"') && rows.includes("no beam-width curves stored"));
assert.ok(rows.includes("Not searched: Runs (disk &lt;gone&gt;)"));
assert.ok(hornRowsHtml({ query: "zz", groups: [] }, "zz").includes("No solved horn matches"));
assert.equal(hornRowsHtml(null, "zz"), "");                                                     // still loading: no false "nothing"

assert.equal((howSureHtml("estimate").match(/ now"/g) || []).length, 1);
assert.equal((howSureHtml("measured").match(/ done"/g) || []).length, STEPS.length - 1);
assert.ok(!/ now"/.test(howSureHtml("made up")) && howSureHtml("made up").includes("not recorded"));
console.log(JSON.stringify("horn picker ok"));
