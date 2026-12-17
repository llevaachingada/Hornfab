// DOM-stub lifecycle test for the Stage 1 read-only monitor UI.
// Exercises the real studies.js / study_results.js module graph from disk:
//  * monitor list loads every page, root-qualified links, client filter, manual refresh;
//  * Results metadata poll uses getStudyMonitor, detects a status change, and never
//    re-fetches observations for a stale recorded runner.
import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";
import { fileURLToPath } from "node:url";

const ROOT = new URL("../", import.meta.url);
const STUDIES_URL = pathToFileURL(fileURLToPath(new URL("../hornlab_search/gui/static/studies.js", import.meta.url))).href;
const RESULTS_URL = pathToFileURL(fileURLToPath(new URL("../hornlab_search/gui/static/study_results.js", import.meta.url))).href;

globalThis.fetch = async () => { throw new Error("monitor UI must use injected adapters"); };
globalThis.history = {
  pushState: (_s, _t, url) => { globalThis.location.hash = url; },
  replaceState: (_s, _t, url) => { globalThis.location.hash = url; },
};
globalThis.location = { hash: "" };

const studies = await import(STUDIES_URL);
const exportHtml = studies.renderStudyPanel({id: "study1", root: "rootabc1", revision: 1}, {phase: "overview", data: {}});
assert.ok(exportHtml.includes('/api/studies/study1/export?root=rootabc1'), "export retains the selected root");
const results = await import(RESULTS_URL);
const tick = async (n = 6) => { for (let i = 0; i < n; i++) await new Promise(r => setImmediate(r)); };

function makeRoot() {
  const listeners = new Map();
  return {
    innerHTML: "", connected: true,
    addEventListener(name, fn) { listeners.set(name, fn); },
    removeEventListener(name, fn) { if (listeners.get(name) === fn) listeners.delete(name); },
    contains() { return true; },
    fire(name, event) { const fn = listeners.get(name); return fn ? fn(event) : undefined; },
    get listeners() { return listeners; },
    querySelector() { return null; },
    querySelectorAll() { return []; },
  };
}

const ROW = (id, name, root, status) => ({
  id, root, root_label: `runs/night/${root}`, name, question: name, revision: 1,
  task: "synthetic_task", optimizer: "turbo", status, state: status,
  status_detail: status === "stale_running" ? "recorded running; worker PID 999 not found" : null,
  raw_status: status === "terminal" ? "pool_exhausted" : "running",
  package: { id: "p".repeat(64), status: "running", active: true, planned_budget: { total_calls: 10 } },
  worker: { state: status === "executing" ? "alive" : "not_found", pid: 999, identity: "pid_only" },
  counters: {
    attempts: { total: 2, calls: 2, calls_by_kind: { screen: 2, verify: 0 } },
    observations: { total: 2, unique_physical: 2 },
    best: { screen: { j: 1.25, objective_version: 11 }, verify: null },
  },
  timestamps: { registry_mtime_utc: "2026-12-10T00:00:00+00:00", last_activity_utc: null },
});

// ── 1. list: two pages, root-qualified links, no per-row observation requests ──────────────
{
  const root = makeRoot();
  const calls = [];
  const api = {
    listStudyMonitor: async ({ cursor }) => {
      calls.push(cursor);
      if (cursor === 0) return {
        generated_utc: "2026-12-10T23:00:00+00:00", total: 3, limit: 200, cursor: 0, next_cursor: 2,
        studies: [ROW("s" + "1".repeat(31), "alpha", "arm_a", "executing"),
                  ROW("s" + "2".repeat(31), "beta", "arm_b", "stale_running")],
        roots: [{ id: "arm_a", label: "runs/night/arm_a" }, { id: "arm_b", label: "runs/night/arm_b" }],
        errors: [], partial: false,
      };
      return {
        generated_utc: "2026-12-10T23:00:00+00:00", total: 3, limit: 200, cursor: 2, next_cursor: null,
        studies: [ROW("s" + "3".repeat(31), "gamma", "arm_a", "terminal")],
        roots: [{ id: "arm_a", label: "runs/night/arm_a" }, { id: "arm_b", label: "runs/night/arm_b" }],
        errors: [], partial: false,
      };
    },
    createStudy: async () => ({ id: "new1" }),
  };
  const dispose = studies.mountStudyList(root, { api, pollMs: 0 });
  await tick(10);
  assert.ok(root.innerHTML.includes("alpha") && root.innerHTML.includes("beta") && root.innerHTML.includes("gamma"),
    "all pages are merged into one list");
  assert.ok(root.innerHTML.includes("root=arm_a") && root.innerHTML.includes("root=arm_b"),
    "row links carry the exact root id");
  assert.ok(root.innerHTML.includes("3 of 3 studies"), "coverage/total is shown");
  assert.deepEqual(calls, [0, 2], "cursor pagination fetched both pages");
  assert.ok(root.innerHTML.includes("worker missing") && root.innerHTML.includes("PID 999 not found"), "stale state is labelled");

  // Client filter preserves no reset; the list redraws from the same monitor snapshot.
  root.fire("input", { target: { matches: sel => sel.includes("data-study-filter-q"), value: "beta" } });
  assert.ok(root.innerHTML.includes("beta") && !root.innerHTML.includes("alpha"),
    "filter applies without a network request or reset");

  // Manual refresh performs a fresh monitor load (force=true on page 1).
  const before = calls.length;
  await root.fire("click", { target: { closest: sel => sel.includes("data-study-refresh") ? {} : null } });
  await tick(10);
  assert.ok(calls.length >= before + 2, "refresh re-fetches the monitor pages");
  dispose();
}

// ── 2. Results: metadata poll, status change, stale runner does not fetch observations ─────
{
  const root = makeRoot();
  let studyCalls = 0, observationCalls = 0;
  let status = "stale_running";
  const monitor = () => ({
    id: "s" + "1".repeat(31), revision: 1, root: "arm_a", root_label: "runs/night/arm_a",
    name: "alpha", question: "alpha", status, state: status,
    package_present: true, generated_utc: "2026-12-10T23:00:00Z",
    monitor: ROW("s" + "1".repeat(31), "alpha", "arm_a", status),
  });
  const api = {
    getStudyMonitor: async () => { studyCalls += 1; return monitor(); },
    getPanel: async (id, phase) => ({ phase, status: "ready", revision: 1, data: {}, provenance: {}, reasons: [] }),
    getObservations: async () => { observationCalls += 1; return { status: "ok", rows: [], total: 0, states: { measured: 0 } }; },
    getObservation: async () => ({}), getObservationGeometry: async () => ({}),
    getObservationAcoustics: async () => ({}), getObservationBalloon: async () => null,
    action: async () => ({}),
  };
  const dispose = results.mountStudyResults(root, {
    studyId: "s" + "1".repeat(31), tab: "results", query: "", api, rootId: "arm_a",
    pollMs: 25, metaPollMs: 25,
  });
  await tick(10);
  assert.ok(root.innerHTML.includes("Recorded running; worker not confirmed"), "stale worker notice paints");
  const firstStudyCalls = studyCalls;
  const firstObservationCalls = observationCalls;
  await new Promise(r => setTimeout(r, 80));
  assert.ok(studyCalls > firstStudyCalls, "metadata polls with getStudyMonitor");
  assert.equal(observationCalls, firstObservationCalls, "stale running does not re-fetch observations");

  status = "terminal";
  await new Promise(r => setTimeout(r, 80));
  assert.ok(root.innerHTML.includes("Terminal:"), "a terminal state change repaints without reload");
  dispose();
}

console.log("study monitor lifecycle ok");
