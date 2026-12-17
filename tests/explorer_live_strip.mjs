// Live-index strip contract: wording for the three states the page can meet, and that the strip is
// display-only (no query, no ranking, no fetch on import).
import { explorerHref, isLiveGeneration, liveStripHtml, meshFailureLabel, scoreSummary } from "../hornlab_search/gui/static/explorer.js";

const assert = (cond, msg) => { if (!cond) { console.error("FAIL:", msg); process.exit(1); } };
assert(isLiveGeneration("live-12") && !isLiveGeneration("live-bad"), "only live revision tokens are transient");
assert(meshFailureLabel({status: 404, message: "no stored mesh.msh for horn"}) === "no stored mesh", "actual missing mesh is reported");
assert(meshFailureLabel({status: 400, message: "invalid generation token"}) === "mesh preview unavailable", "request errors are not reported as missing meshes");
const q = new URLSearchParams("w_max=500&view=table&horn=runs%2Fexample&tab=improve&page=3&inv=old");
const published = explorerHref(q, "20261208T232653Z-d7439f7996");
assert(published.includes("horn=runs%2Fexample&tab=improve&gen=20261208T232653Z-d7439f7996"), "keep the selected horn, tab and filters in the published archive");
assert(!published.includes("page=") && !published.includes("inv="), "discard snapshot-specific pagination and investigation");
assert(scoreSummary(0, 1.234).includes("Run J 0.000") && scoreSummary(0, null).includes("Run J 0.000"), "zero is a real stored J score");
assert(!scoreSummary(null, null).includes("0.000"), "missing J never looks like a zero score");

const avail = {
  available: true, revision: 12, view_revision: 12, result_revision: 11, last_scan_utc: new Date().toISOString(),
  folder_total: 65955, new_since_revision: 7,
  counts: { scorable: 33862, band_short: 15966, duplicate: 7470, refused: 8390, failed: 116, pending: 210 },
};
const html = liveStripHtml(avail);
assert(html.includes("up to date"), "shows freshness");
assert(html.includes("<b>7</b> new design folders"), "shows the added-folder count");
assert(html.includes("Update results"), "offers refresh when the new view is ready");
assert(html.includes("scorable 33862"), "shows the accounting");
assert(html.includes("of 65955 folders"), "shows the folder total");

const lagging = liveStripHtml({ ...avail, view_revision: 11, new_since_revision: 1 });
assert(lagging.includes("waiting to become available"), "says when the updated view is not yet ready");
assert(!lagging.includes("Update results"), "does not offer a refresh that would show the same revision");

const offline = liveStripHtml({ available: false, reason: "no live index yet" });
assert(offline.includes("not running") && offline.includes("published generation"), "explains the fallback");

assert(liveStripHtml(null) === "", "empty state renders nothing");

const fromFuture = liveStripHtml({ ...avail, new_since_revision: 1 });
assert(fromFuture.includes("1</b> new design folder "), "singular wording");

console.log("explorer live strip ok");

// Accounting table: a row per non-zero state, its count, and the recorder's own reasons.
import { liveAccountingHtml } from "../hornlab_search/gui/static/explorer.js";
const acc = liveAccountingHtml({
  ...avail,
  reasons: {
    refused: { "status.json ok=false: invalid_geometry: beak folds the lip back": 70, "mesh_too_large": 22 },
    pending: { "no metrics.json yet; run is running": 210 },
  },
});
assert(acc.includes("every solve accounted for"), "table is labelled");
assert(acc.includes("invalid_geometry"), "shows a real reason");
assert(acc.includes("70 x"), "shows reason counts");
assert(acc.includes(">33"), "shows scorable count 33862? no, exact cell"); // see next line
assert(acc.includes("33862"), "scorable count rendered");
assert(!acc.includes(">0</td>"), "no zero-count rows");
assert(liveAccountingHtml({ available: false }) === "", "nothing when the index is absent");
console.log("explorer live accounting ok");
