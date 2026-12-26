// The "Open in Boundary Lab" line: what it says, and when it says nothing.
import assert from "node:assert/strict";
import { blButtonHtml, lineHtml, resultHtml } from "../hornlab_search/gui/static/boundary_lab.js";

const r = (over = {}) => ({ run: "20260101T000000Z-screen-aaaaaa", design: "abc", edited: false, alone: true, fair: true, score: 7.92, notes: [],
  parent: { run: "R", design: "abc", score: 7.92, same_points: 7.92 }, width_deg: [88.4, 61.2], ...over });
const state = (results, open = true) => ({ open, installed: true, results });

assert.equal(lineHtml(state([]), "R", "abc"), "", "nothing sent, nothing solved: no line");
assert.equal(lineHtml(state([r()]), "R", "other"), "", "another horn's solve is not shown here");
assert.match(lineHtml(state([]), "R", "abc", "Sent."), /open.*Sent\./s);
assert.match(resultHtml(r()), /7\.92.*same as the stored horn.*88° wide, 61° high/s);
assert.match(resultHtml(r({ edited: true, score: 7.5 })), /Your changed version.*0\.42 better than the stored 7\.92/s);
assert.match(resultHtml(r({ score: 8.5 })), /0\.58 worse/);
const other = resultHtml(r({ fair: false, score: 5, notes: ["Solved <b>elsewhere</b>."] }));
assert.match(other, /not the same test as the stored 7\.92/);
assert.doesNotMatch(other, /better|worse/, "two different tests are never ranked");
assert.match(other, /&lt;b&gt;/, "notes are text, not markup");
assert.match(resultHtml(r({ score: null, refused: "No score. Beam never found." })), /Beam never found/);
assert.match(resultHtml(r({ width_deg: [null, 60] })), /not measured wide/);
assert.match(blButtonHtml("R", "abc"), /data-bl-run="R" data-bl-horn="abc"/);
const many = Array.from({ length: 7 }, (_, i) => r({ score: 7.92 - i }));
assert.equal(lineHtml(state(many), "R", "abc").split("<li>").length - 1, 4, "the last four, newest first");
console.log("boundary lab line ok");

import { speakerLineHtml } from "../hornlab_search/gui/static/speakers.js";
const sp = (over = {}) => ({ speaker: "wrap051", filed: "wrap051_air_abc", score: 2.4, own_score: 1.88, box_air: true, notes: ["<i>bare</i> box"], ...over });
assert.equal(speakerLineHtml([sp()], "wrap052"), "", "another speaker's solve is not shown here");
assert.match(speakerLineHtml([sp()], "wrap051"), /2\.40.*air in the box, 1\.88 in HornFab's own solve/s);
assert.doesNotMatch(speakerLineHtml([sp()], "wrap051"), /better|worse|<i>/, "different physics is never ranked, and notes are text");
console.log("speaker line ok");
