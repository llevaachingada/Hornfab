// Stage 2 Results tabs: Learning composes recorded BO diagnostics; Setup shows the recorded
// spec/policy/fitness identity.  No jsdom/playwright; real module graph + DOM stub.
import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";
import { fileURLToPath } from "node:url";

globalThis.fetch = async () => { throw new Error("Stage 2 tabs must use injected adapters"); };
globalThis.history = {
  pushState: (_s, _t, url) => { globalThis.location.hash = url; },
  replaceState: (_s, _t, url) => { globalThis.location.hash = url; },
};
globalThis.location = { hash: "" };

const MODULE_URL = pathToFileURL(fileURLToPath(new URL("../hornlab_search/gui/static/study_results.js", import.meta.url))).href;
const m = await import(MODULE_URL);
const tick = async (n = 8) => { for (let i = 0; i < n; i++) await new Promise(r => setImmediate(r)); };

function makeRoot() {
  const listeners = new Map();
  return {
    innerHTML: "", connected: true,
    addEventListener(name, fn) { listeners.set(name, fn); },
    removeEventListener(name, fn) { if (listeners.get(name) === fn) listeners.delete(name); },
    contains() { return true; },
    querySelector() { return null; },
    querySelectorAll() { return []; },
    get isConnected() { return true; },
  };
}

const STUDY_ID = "s" + "1".repeat(31);
const study = {
  id: STUDY_ID, revision: 3, root: "rootabc1", root_label: "runs/night/arm_a",
  name: "learning fixture", question: "learning fixture", status: "executing",
  package_present: true, generated_utc: "2026-01-01T00:00:00Z",
  spec: {
    protocol: "bo-study-v1.1",
    task: { name: "synthetic_task" },
    brief: { name: "synthetic_brief" },
    policy: { proposal_policy: "scalar" },
    search: { fitness: "home_w1_v1" },
    source: { scores_json: "scores.json", catalog_csv: "catalog.csv" },
  },
  monitor: {
    id: STUDY_ID, root: "rootabc1", root_label: "runs/night/arm_a",
    status: "executing", state: "executing", raw_status: "running",
    package: { id: "p".repeat(64), status: "running", active: true },
    worker: { state: "alive", pid: 1, identity: "pid_only", creation_identity: null },
  },
};

function panel(phase) {
  if (phase === "explain") return {
    phase, status: "ready", revision: 3, provenance: {}, reasons: [],
    data: { bo: {
      calibration: { status: "ready", n: 12, points: [], interval_label: "model credible interval" },
      sensitivity: { status: "ready", knobs: [{ key: "L_mm", lengthscale: 0.2, importance: 0.8 }], engine: { engine: "botorch" } },
      design_space: { status: "ready", points: [], explained: [0.3, 0.2], active_keys: ["L_mm"] },
    } },
  };
  if (phase === "execute") return {
    phase, status: "ready", revision: 3, provenance: {}, reasons: [],
    data: { bo: {
      run: { status: "ready", run_id: "run1", lane: "gpu", budget: { screen_calls: 30, verify_calls: 2, total_calls: 32 } },
      convergence: { status: "ready", objective_version: 11, arms: [{ id: "bo", label: "BO", method: "bo", screens: 12, best_j: 1.2, best_verify_j: null, points: [[1, 1.2]], solves: [], refusals: [], exploration_points: [], verify_points: [] }] },
      trust_region: { status: "ready", length_series: [[0, 0.8], [1, 0.4]], success_counter: 1, failure_counter: 0, terminal: { collapsed: false }, box: { lo: [0, 0.1], hi: [0.4, 0.5] }, active_keys: ["L_mm"] },
      pareto: { status: "not_applicable", reason: "scalar" },
    } },
  };
  if (phase === "data") return {
    phase, status: "ready", revision: 3, provenance: {}, reasons: [],
    data: { bo: {
      data_summary: { status: "ready", objective_version: 11,
        training: { n: 185, n_min: 16, active_keys: ["L_mm"], sources: { scores_json: "scores.json" } } },
      target_integrity: { scoring_target_available: true, target: { coverage_h_deg: 80, coverage_v_deg: 50, band_lo_hz: 900, band_hi_hz: 8000 } },
    } },
  };
  return { phase, status: "missing", revision: 3, provenance: {}, reasons: [] };
}

function api() {
  return {
    getStudyMonitor: async () => study,
    getStudy: async () => study,
    getPanel: async (_id, phase) => panel(phase),
    getObservations: async () => ({ status: "ok", rows: [], total: 0, states: { measured: 0 } }),
    getObservation: async () => ({}),
    getObservationGeometry: async () => ({}),
    getObservationAcoustics: async () => ({}),
    getObservationBalloon: async () => null,
    action: async () => { throw new Error("Stage 2 tabs must not dispatch actions"); },
  };
}

// Learning tab composes the recorded diagnostics from explain + execute + data.
{
  const root = makeRoot();
  const dispose = m.mountStudyResults(root, { studyId: STUDY_ID, tab: "learning", query: "", api: api(), rootId: "rootabc1", pollMs: 0 });
  await tick(16);
  for (const text of ["Learning", "Convergence", "Trust region", "Predicted vs measured", "How strongly J reacts", "Training data"]) {
    assert.ok(root.innerHTML.includes(text), `Learning tab includes ${text}`);
  }
  assert.ok(root.innerHTML.includes("conditioned") || root.innerHTML.includes("conditional") || root.innerHTML.includes("not causal"), "Learning caveat is present");
  dispose();
}

// Setup tab shows the recorded spec, fitness identity, cohort and budget without launching.
{
  const root = makeRoot();
  const dispose = m.mountStudyResults(root, { studyId: STUDY_ID, tab: "setup", query: "", api: api(), rootId: "rootabc1", pollMs: 0 });
  await tick(12);
  for (const text of ["Setup and identity", "synthetic_task", "synthetic_brief", "home_w1_v1", "185 rows", "scores.json"]) {
    assert.ok(root.innerHTML.includes(text), `Setup tab includes ${text}`);
  }
  assert.ok(!root.innerHTML.includes("data-study-action"), "Setup tab does not render authoring actions");
  dispose();
}

console.log("stage 2 results tabs ok");
