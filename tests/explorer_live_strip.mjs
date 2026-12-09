// Live-index strip contract: wording for the three states the page can meet, and that the strip is
// display-only (no query, no ranking, no fetch on import).
import { liveStripHtml } from "../hornlab_search/gui/static/explorer.js";

const assert = (cond, msg) => { if (!cond) { console.error("FAIL:", msg); process.exit(1); } };

const avail = {
  available: true, revision: 12, view_revision: 12, last_scan_utc: new Date().toISOString(),
  folder_total: 65955, new_since_revision: 7,
  counts: { scorable: 33862, band_short: 15966, duplicate: 7470, refused: 8390, failed: 116, pending: 210 },
};
const html = liveStripHtml(avail);
assert(html.includes("up to date"), "shows freshness");
assert(html.includes("<b>7</b> new horn"), "shows the new-horn count");
assert(html.includes("show</a>"), "offers show");
assert(html.includes("scorable 33862"), "shows the accounting");
assert(html.includes("of 65955 folders"), "shows the folder total");

const lagging = liveStripHtml({ ...avail, view_revision: 10, new_since_revision: 0 });
assert(lagging.includes("2 revisions behind"), "says when the view lags the database");
assert(lagging.includes("refresh</a>"), "offers refresh");

const offline = liveStripHtml({ available: false, reason: "no live index yet" });
assert(offline.includes("not running") && offline.includes("published generation"), "explains the fallback");

assert(liveStripHtml(null) === "", "empty state renders nothing");

const fromFuture = liveStripHtml({ ...avail, new_since_revision: 1 });
assert(fromFuture.includes("1</b> new horn"), "singular wording");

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
