# 04 - Agent briefs (paste-ready)

One brief per worker. The orchestrator pastes the **Prompt** block verbatim into a new agent,
after filling `<...>`. Every worker:

1. **Loads its skills first** (Claude Code: the Skill tool; OpenCode: the same names under
   `.claude/skills/`, verify with `opencode debug skill`). If a skill is unavailable, the worker
   stops and says so; it does not improvise the skill's protocol.
2. Reads `AGENTS.md`, this plan's `00_README.md`, `01_DECISIONS.md` (its D-xx only) and
   `03_SCIENCE_RULEBOOK.md` (its R-xx only). It does not reopen a decision.
3. Edits only its owned files. Anything else goes to `NOTES_FOR_SENIOR.md` as an exact patch.
4. Never runs git mutations; returns a checkpoint using `05_ACCEPTANCE_TEMPLATES.md`.

Concurrency cap: 3 writers at once; one native/GPU job at a time.

## Skill map (who loads what)

| Agent | Phase | Skills to load, in order |
|---|---|---|
| P - parity | 1.2-1.3 | `hornlab-gpu-job` (hygiene section), `hornlab-evidence` |
| B - beak identity | 1.4 | `hornlab-generator-family`, `hornlab-archive-selection`, `hornlab-acoustic-integrity` |
| R - run provenance | 1.5-1.6 | `hornlab-test-targeting`, `hornlab-evidence` |
| V - validation | 2.2-2.6 | `hornlab-test-targeting`, `hornlab-gpu-job` (hygiene), `hornlab-evidence` |
| M - measurement contract | 3.1-3.4 | `hornlab-acoustic-grounding`, `hornlab-acoustic-integrity`, `hornlab-brief-scoring`, `hornlab-research-routing` (only if a claim is disputed) |
| S - placement | 4.1-4.5 | `hornlab-system-integration`, `hornlab-acoustic-integrity`, `hornlab-test-targeting` |
| G - aperture blend | 4.6 | `hornlab-typology-research`, `hornlab-shape-check`, `hornlab-generator-family` |
| O - optimizer | 5.1-5.2 | `hornlab-search-economy`, `hornlab-archive-selection`, `hornlab-brief-scoring` |
| F - data safety | 6.1-6.3 | `hornlab-find`, `hornlab-evidence` |
| Q - queue staging | 7.2 | `hornlab-night-queue`, `hornlab-search-economy`, `hornlab-shape-check`, `hornlab-render`, `hornlab-acoustic-grounding` |
| X - verifier (any gate) | all | `hornlab-acoustic-integrity`, `hornlab-test-targeting` (read-only; PASS/FAIL/BLOCKED per claim) |

---

## Agent P - native parity rebuild

```text
Load skills: hornlab-gpu-job (pre-job hygiene only), hornlab-evidence.
Task: Phase 1.2-1.3 of docs/plan/closeout_2026-12-10/02_RUNBOOK.md. Decision D-02 (permanent
revert; 3c0e... is the release identity) is final.
1. Run the pre-job block; stop if any lane or the full-suite lock is live.
2. Run `.venv\Scripts\python.exe -B -m tools.geometry.rows_bb_replay_parity` (no flags) in the
   background with output to docs/evidence/closeout_2026-12-10/parity_rebuild.log.
3. Report per digest: designs, identical, different, errors; ambiguous count.
4. Only if every d6fb8c... design is identical, run the same command with --write-allowlist and
   paste the tool's diff of rows_bb_v1_replay_allowlist.json. Never edit that file by hand.
Owned files: docs/evidence/closeout_2026-12-10/parity_rebuild.log (+ the allowlist, tool-written only).
Return the checkpoint template "Evidence step".
```

## Agent B - beak_v1 identity

```text
Load skills: hornlab-generator-family, hornlab-archive-selection, hornlab-acoustic-integrity.
Task: Phase 1.4; decision D-03 with its predicates. Do not redefine design_hash, do not force a
cohort, do not lower the 100-row threshold, do not touch the allowlist.
Run: runs/20261126T023830Z-screen-8991b8 (iwar_beak_pm5). Known clue: s0101:r0201 (parent 3ce85c,
recorded b0ef6e6d3ba3) and s0106:r0317 (parent d6fb, recorded 24f2c40a1687) both re-materialise
to the same hash; see docs/evidence/bayes_admission_2026-12-09/README.md.
1. Re-materialise 10 rows from each digest group through the census intake path; tabulate
   row id, x digest, recorded hash, re-materialised hash.
2. Collapse test: distinct x -> same hash means the row parameters are not applied. Write the
   failing test first, then fix the reconstruction (owned file: the intake module you identify,
   plus a new test file). Re-run the census.
3. If rows stay distinct but mismatch, diff the hash-input dicts and classify; drift => typed
   refusal "beak_v1_identity_drift", stop.
Owned: the intake module (name it before editing), tests/test_beak_identity_repro.py (new),
docs/evidence/closeout_2026-12-10/beak_identity.md.
Return "Code step" template with the census before/after.
```

## Agent R - run provenance sidecar

```text
Load skills: hornlab-test-targeting, hornlab-evidence.
Task: Phase 1.5-1.6; decision D-11. Add rundir.write_run_provenance(run_dir, cfg, *, event)
that writes/extends <run_dir>/provenance.json (schema "hornfab-run-provenance-v1"): a list
"starts" with one entry per start or resume: utc, git head, branch, dirty (bool),
porcelain_sha256, dirty_paths (tracked changes under hornlab_search/, tools/, examples/; cap 200),
hornlab_search import path (hornlab_search.__file__), sys.executable, sys.prefix,
generators_tree_sha256 (sha256 over sorted relative path + file sha256 of
hornlab_search/design/generators/**/*.py), family_digest (implementation_digest() of the run's
family when the family module exposes it, else null with reason), config_sha, brief_content_hash
(path-free; if Phase 3.2 has not landed, hash the brief dict without "path" locally).
Best effort: never raises, never blocks a run; a failed git call records null + reason.
Call it at the three run.json first-write sites (search/cma.py start block incl. resume,
cli.py verify block, gui/study_jobs.py). Do not change run.json keys.
Tests (new tests/test_run_provenance.py): clean vs dirty fixture repo via monkeypatched
subprocess; resume appends a second entry; failure in git -> null + reason, no exception.
Then 1.6: read-only cohort grouping file per the runbook.
Owned: hornlab_search/search/rundir.py, the three call sites (minimal lines), the new test,
docs/evidence/closeout_2026-12-10/cohorts.md.
```

## Agent V - validation lanes

```text
Load skills: hornlab-test-targeting, hornlab-gpu-job (hygiene), hornlab-evidence.
Task: Phase 2.2-2.6; decisions D-04 and D-10. Write tools/agent/lane_coverage.py and
tests/test_lane_coverage.py (synthetic XML). Then run the two full suites strictly one after the
other with the thread caps, then the coverage verdict, then the native category on an idle queue.
Never install anything; never create a third environment; never add a skip.
Report exact collected/passed/failed/skipped/errors per lane, interpreter path, imported
checkout path, JUnit paths, wall time, peak RAM.
Owned: tools/agent/lane_coverage.py, tests/test_lane_coverage.py, docs/evidence/closeout_2026-12-10/validation.md.
```

## Agent M - measurement contract

```text
Load skills: hornlab-acoustic-grounding, hornlab-acoustic-integrity, hornlab-brief-scoring.
Task: Phase 3.1-3.4; decisions D-05, D-14b, D-15; rules R-01..R-06.
Beamwidth contract: headline = first connected -6 dB crossing each side relative to the on-axis
level at that frequency (AES-5id-consistent); outermost width and island count stay as
diagnostics; never mix with the home-goal README's outermost numbers.
1. Add support_policy_id(policy) to metrics/home_measurement.py; replace the literal
   SUPPORT_POLICY_REVISION / MEASUREMENT_POLICY_REVISION defaults in explorer/score_evidence.py
   with values derived from HOME_POLICY_V1 (keep the names as derived module constants).
2. Digest-movement tests (moves on band/angle/drop/min_bins/max_gap/kernel; not on comment/path).
3. brief_content_hash() beside Brief.brief_hash() in objective/replay.py (path-free); W3 uses it;
   legacy brief_hash unchanged; relative/absolute equality test.
4. Feature-gated wiring under profile "home-v1"; WP3 parity 500 rows at 1e-9; 18/22 ledger rows.
No versions.py entry, no production default change.
Owned: metrics/home_measurement.py, explorer/score_evidence.py, objective/replay.py (additive
function only), their tests, the Explorer score-store wiring files named in the WP3 plan.
```

## Agent S - placement (WP7a)

```text
Load skills: hornlab-system-integration, hornlab-acoustic-integrity, hornlab-test-targeting.
Task: Phase 4.1-4.5; decision D-06 (policy v1 values are fixed there); rules R-12..R-15.
Controlling design: docs/handoffs/acoustic_intelligence_2026-12-09/WP7A_PLACEMENT_REGRESSION_PLAN.md.
Order: tests first (adversarial clearance cases, phase-seed sign, support/COM, keep-outs), then
exact_triangle_box_v2 (additive; v1 kept for replay), then the policy record, then vendored
fixtures, then the CPU frontier report. Report v1 and v2 frontiers side by side.
No GPU, no change to score.py dominance (placement-local function), fixed-pose cases stay controls.
Owned: hornlab_search/system/boundarylab/collision.py (additive), hornlab_search/system/placement/**
(new), tests/system/placement/**, tests/system/fixtures/placement/**, docs/evidence/placement_frontier_<date>/.
```

## Agent G - aperture blend (WP12)

```text
Load skills: hornlab-typology-research, hornlab-shape-check, hornlab-generator-family.
Task: Phase 4.6; decision D-07; rule R-09. Cite 06_SOURCES.md and the waveguide RFC; write a new
dossier only for a gap you name. Add mounting key aperture_blend_mm (owner amendment text in
D-07 is added to AGENTS.md by the parent first). Default 0.0 must reproduce today's mesh
byte-identically. Keep edge_mm as cabinet-edge rounding. plan_type 1 only. Mesh-check three
values (0, 10, 25 mm) on one Home seed with hornlab-shape-check; no solve.
Owned: hornlab_search/config.py (mounting parse only), the mesher adapter seam that consumes it,
tests/test_mounting_aperture_blend.py (new).
```

## Agent O - optimizer repair

```text
Load skills: hornlab-search-economy, hornlab-archive-selection, hornlab-brief-scoring.
Task: Phase 5.1-5.2; rule R-11. Reproduce both TuRBO failures on CPU from the recorded configs
(turbo_rosse_dir GP fit failure; turbo_fav004_2in GeneratedSpace.normalize refusal). Make (b) a
dry-run/preflight refusal with a typed message; for (a) log the fit inputs and add standardisation
plus one bounded retry only. No change to CMA defaults, no autonomous optimizer switching.
Owned: the TuRBO driver module you identify, its preflight, tests/test_turbo_preflight.py (new).
```

## Agent F - data safety

```text
Load skills: hornlab-find, hornlab-evidence.
Task: Phase 6.1-6.3; decision D-09; rule R-16. Read-only manifests (sha256), a <=500 MB restore
rehearsal into an empty scratch folder, hash comparison, one-page summary. Never delete, move or
upload. Stop if C: has less than 20 GB free.
Owned: docs/evidence/closeout_2026-12-10/f_manifests/**, F_SUMMARY.md.
```

## Agent Q - GPU queue staging

```text
Load skills: hornlab-night-queue, hornlab-search-economy, hornlab-shape-check, hornlab-render,
hornlab-acoustic-grounding.
Task: Phase 7.2; follow docs/plan/closeout_2026-12-10/07_GPU_QUEUE_REFILL.md exactly. Stage only:
configs, size-policy validation, search_preflight sigma sweep, mesh dry-runs, the night YAML and
its dry-run log. Do not launch. Return the staged night path and the dry-run output.
```

## Agent X - independent verifier

```text
Load skills: hornlab-acoustic-integrity, hornlab-test-targeting.
Task: verify gate G<n> of docs/plan/closeout_2026-12-10/02_RUNBOOK.md from primary artifacts, not
the author's summary. Re-run the decisive CPU commands. Return PASS / FAIL / BLOCKED / NOT TESTED
per gate line with the exact repro. Do not fix anything; do not relax a gate.
```
