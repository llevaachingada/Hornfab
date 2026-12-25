// The search box's list: which pages match, what is drawn while it loads, and what is said when nothing is found.
import assert from "node:assert/strict";
import { mark, matchPages, resultsHtml } from "../hornlab_search/gui/static/jump.js";

const pages = [{ title: "Compare runs", group: "Results", sub: "Two runs side by side", href: "#/compare" },
  { title: "Runs", group: "Results", sub: "Every search run", href: "#/runs" },
  { title: "Cases", group: "Speakers", sub: "Horn and woofer cases", href: "#/hw/cases" }];
assert.deepEqual(matchPages(pages, "runs").map(p => p.title), ["Runs", "Compare runs"]);      // a name that starts with it leads
assert.deepEqual(matchPages(pages, "speakers cases").map(p => p.title), ["Cases"]);            // the group name counts too
assert.deepEqual(matchPages(pages, "zzz"), []);

assert.equal(mark("<b>iwar_beak", "beak"), "&lt;b&gt;iwar_<mark>beak</mark>");                 // names are text, never markup
assert.equal(mark("a.b", ".*"), "a.b");                                                       // typed punctuation is literal

const found = { query: "beak", unavailable: [], groups: [{ kind: "run", label: "Runs", total: 12, items: [
  { title: "iwar_beak_r6", sub: "FREEFORM", href: "#/run/x", badge: null }] },
  { kind: "favorite", label: "Favorites", total: 1, items: [{ title: "FAV-016 beak", sub: "", href: null, badge: "run not on this computer" }] }] };
const html = resultsHtml([], found, "beak");
assert.ok(html.includes("1 of 12"), "a shortened list says how many there are");
assert.ok(html.includes('href="#/run/x"'));
const off = html.slice(html.indexOf("FAV-016") - 200);
assert.ok(/aria-disabled="true"/.test(off) && off.includes("run not on this computer"), "an entry with no page here says why");
assert.ok(!/<a[^>]*href="null"/.test(html));

assert.equal(resultsHtml([], null, "beak"), "");                                              // still loading: no false "nothing"
assert.ok(resultsHtml([], { query: "beak", groups: [], unavailable: [] }, "beak").includes("Nothing matches"));
assert.ok(resultsHtml([], { query: "q", groups: [], unavailable: [{ label: "Runs", reason: "disk <gone>" }] }, "q")
  .includes("Not searched: Runs (disk &lt;gone&gt;)"));
assert.ok(!resultsHtml(pages, { query: "", groups: [], unavailable: [] }, "").includes("Compare runs"));   // the menu is already on screen
console.log(JSON.stringify("jump box ok"));
