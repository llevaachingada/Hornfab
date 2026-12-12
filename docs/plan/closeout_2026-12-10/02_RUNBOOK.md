# 02 - Orchestrator runbook (close-out 2026-12-10)

Run the phases in order. Each step says **who** (agent brief in `04_AGENT_BRIEFS.md`), **skills
to load first**, the **exact command(s)**, the **expected result**, and a **stop rule**. Decisions
are already made in `01_DECISIONS.md`; do not reopen them. Science rules are in
`03_SCIENCE_RULEBOOK.md`. Paste real terminal bytes into the evidence file named by each step
(AGENTS rule 6). If a step is blocked twice on the same error, stop that line, append a dated
block to `NOTES_FOR_SENIOR.md`, and continue with the next independent phase (AGENTS rule 8).

All commands run in PowerShell from `C:\Users\hunte\Hrns\hornlab-search`. Interpreter is always
`.venv\Scripts\python.exe`. Evidence for this plan goes under
`docs/evidence/closeout_2026-12-10/` (create it in step 0.1).

## Global rules for every step

- **Only the parent orchestrator runs git mutations** (commit, branch, merge, push). Workers edit
  only the files their brief owns.
- **Never two GPU jobs at once.** Before any native or GPU step run the pre-job block below.
- **Thread caps** for every CPU test or tool run:

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
```

- **Pre-job block** (before native, parity rebuild, full suite or GPU):

```powershell
.venv\Scripts\python.exe tools/night_status.py --since-hours 12
.venv\Scripts\python.exe tools/agent/test_runner.py --lock-status
```

Expected: `lane gpu: ... free`, `lane cpu: ... free`, `running job: none`, no live full-suite lock.
If anything is live: **wait**; never kill another lane's process.

- **Owner-reserved actions** (ask in chat at the step, wait for a plain yes): deleting or moving
  data or worktrees; merging into `main`; uploading to Hugging Face; installing packages into any
  environment; changing a production objective default or `versions.py`; launching a GPU night
  (the queue is staged by `07_GPU_QUEUE_REFILL.md`, then launched only on a yes).

---

## Phase 0 - Record truth (docs only, about 1 hour)

**Who:** parent orchestrator. **Skills:** `hornlab-find`, `hornlab-evidence`.

**0.1 Session start and evidence folder.**

```powershell
.venv\Scripts\python.exe tools/agent/repo_health.py
git status --porcelain; git log --oneline -5; git worktree list
New-Item -ItemType Directory -Force docs\evidence\closeout_2026-12-10 | Out-Null
```

Expected: hooks OK; the only dirty paths are `.opencode/oh-my-opencode-slim.json`,
`docs/evidence/home_integrated_2026-12-10/gate_receipts.jsonl` and the untracked
`docs/evidence/home_integrated_2026-12-10/READOUT.md` (if more, list them and ask the owner whose).

**0.2 Re-verify the packet facts (S-01, S-02).** Save output to
`docs/evidence/closeout_2026-12-10/phase0_state.txt`.

```powershell
.venv\Scripts\python.exe -B -c "from hornlab_search.design.generators import cd_backbone_rows_family as f; d=f.implementation_digest(); print(d); print(d in f.accepted_digests())"
.venv\Scripts\python.exe -B -m tools.geometry.rows_bb_replay_parity --inventory
git diff a0d75877 HEAD -- hornlab_search/design/generators/grid.py
gh pr list --state all --limit 6
gh run list --branch main --limit 3
Get-Date -Format o
```

Expected: `3c0e0079b926fcf4...` and `True`; inventory `multi_digest_designs: 0`; empty grid diff;
#85-#88 MERGED, #89 CLOSED. Record the inventory counts **with the timestamp**; a different count
than 1148 is fine if every new design is under `3c0e...` (new runs), otherwise stop and report.

**0.3 Commit the finished Home integrated evidence (D-14a). DONE in the plan commit (2026-12-10).** Confirm the night is finished
(`tools/night_status.py` shows `home_extension_2026-12-09` done and no running job), then commit
`docs/evidence/home_integrated_2026-12-10/READOUT.md` and `gate_receipts.jsonl` unchanged, in their
own commit `docs(evidence): commit the finished Home integrated readout`. Do not edit them.

**0.4 OpenCode preset (D-13, owner-reserved).** The working-tree preset switched
`opencode-go-max` -> `deepseek-flash`; `doctor` exits 0; it contradicts AGENTS.md "Agent routing".
Ask the owner once: adopt (commit both mirrors and update the AGENTS.md routing line in one commit)
or revert (restore from `HEAD`). Until answered, leave the file uncommitted and untouched.

**0.5 Freeze worktrees (D-01).** For each lane worktree, write its unique untracked/ignored
content to `docs/evidence/closeout_2026-12-10/worktrees.txt`:

```powershell
foreach ($w in "C:/Users/hunte/Hrns/hornfab-build-lane","C:/Users/hunte/Hrns/hornfab-cleanup","C:/Users/hunte/Hrns/hornfab-explorer","C:/Users/hunte/Hrns/hornlab-search/.claude/worktrees/hungry-sinoussi-4bc609") { "== $w"; git -C $w status --porcelain; git -C $w clean -nd; git -C $w log --oneline -1; git branch -a --contains (git -C $w rev-parse HEAD) | Select-String "main" }
```

No removal. The list feeds Phase 6 (F) and the owner's later deletion decision.

**0.6 Docs-truth commit (D-12).** Already started by the plan commit (ACTIVE_STATE, ledger
status note, CONTINUITY, ISSUES). Re-check every status cell against 0.2 output; fix any drift.

**Gate G0:** 0.2 output pasted; D-14 evidence committed; worktree inventory written; push rule
satisfied on each pushed commit (CONTINUITY + ISSUES touched).

---

## Phase S - Upgraded Home scorer (D-21). Gate for every new Home GPU search

**Who:** Agent M (measurement) + Agent O (optimizer). **Skills:** `hornlab-acoustic-grounding`,
`hornlab-brief-scoring`, `hornlab-search-economy`, `hornlab-test-targeting`.

**S.1 Implementation (DONE 2026-12-10, branch `task/closeout-scorer-queue-2026-12-10`).**
`hornlab_search/search/home_fitness.py`; `search.fitness` parse in `config.py`; 8-line opt-in hook in
`search/evaluate.py` after the size5 block; `tests/test_home_fitness.py`; AGENTS.md amendment.

**S.2 CPU gates (DONE).** Re-run to re-verify:

```powershell
.venv\Scripts\python.exe -m pytest tests/test_home_fitness.py -q -p no:cacheprovider
Get-Content docs\evidence\closeout_scorer_2026-12-10\phase_s_cpu_gates.txt
```

**S.3 Full offline suite** (core files changed): `tools/agent/test_runner.py --full` on an idle
machine; compare failing IDs with `runs/junit/baseline_2026-12-01.xml` (0 new failures required).

**S.4 GPU gates G-S4/G-S5** are the first jobs of the next queue (see `07_GPU_QUEUE_REFILL.md`).

**Rule from here on:** every new Home CMA / CMA-ME search config sets `search.fitness: home_w1_v1`
unless it is the matched v11 control of G-S5. Report `terms.J_v11` beside F; never rank F against J.

---

## Phase 1 - Identity and provenance (CPU; native mesher only on an idle queue)

**1.1 D-02 permanent revert, recorded.** Who: parent. Add to `docs/knowledge/` nothing new; close
the ISSUES line "OPEN (P0 re-apply)" as `WONTFIX (D-02, 2026-12-10)` with the rule text from
`01_DECISIONS.md` D-02. No code change.

**1.2 Native parity rebuild, read-only (S-02).** Who: Agent P (parity). Skills:
`hornlab-gpu-job` (pre-job hygiene only), `hornlab-evidence`. Pre-job block first; queue idle.

```powershell
.venv\Scripts\python.exe -B -m tools.geometry.rows_bb_replay_parity *> docs\evidence\closeout_2026-12-10\parity_rebuild.log
```

Run in the background; it rebuilds meshes on CPU. Expected: per-digest identical/different
counts; `ambiguous 0`. Decode with UTF-8 (the redirect may write UTF-16: read it with
`Get-Content -Encoding Unicode` if it looks spaced out).

**1.3 Allowlist write (only on 100% identical).** If and only if 1.2 shows every `d6fb...` design
identical, run `--write-allowlist` (the tool adds only all-identical digests). Otherwise do not
write; record the different count. Never edit the allowlist JSON by hand.

**1.4 D-03 beak identity investigation.** Who: Agent B (beak). Skills: `hornlab-generator-family`,
`hornlab-archive-selection`, `hornlab-acoustic-integrity`. Timebox: one working session, two
attempts. Follow the predicates in `01_DECISIONS.md` D-03 exactly:

1. Re-materialise 10 rows from each of the `3ce85c...` and `d6fb...` groups of run
   `runs/20261126T023830Z-screen-8991b8` through the same intake path the census used
   (`study_cohort` strict intake). Record recorded hash, re-materialised hash, and the row `x`.
2. **Collapse test:** if distinct rows (distinct `x`) re-materialise to the same hash, the
   reconstruction is dropping row parameters -> fix the intake reconstruction (not the hash
   definition) with a failing test first; then re-run the census.
3. If rows stay distinct but mismatch: diff the design-hash input dicts (recorded vs today). If
   the only differences are wrapper fields added or renamed after the run, record a **typed
   refusal** `beak_v1_identity_drift` and stop (fallback B). Never redefine `design_hash`.
4. Write `docs/evidence/closeout_2026-12-10/beak_identity.md` with the table and the outcome.

**1.5 D-11 provenance sidecar.** Who: Agent R (run provenance). Skills: `hornlab-test-targeting`,
`hornlab-evidence`. Implement per `01_DECISIONS.md` D-11 (sidecar `provenance.json`, one entry per
start or resume). Files owned: `hornlab_search/search/rundir.py` (new function),
the three run-start call sites (`search/cma.py` start block, `cli.py` verify block,
`gui/study_jobs.py` run.json write), `tests/test_run_provenance.py` (new). Tests:

```powershell
.venv\Scripts\python.exe -m pytest tests/test_run_provenance.py -q -p no:cacheprovider
.venv\Scripts\python.exe tools/agent/test_runner.py --target search
```

**1.6 Cohort labelling.** Who: Agent R. Write `docs/evidence/closeout_2026-12-10/cohorts.md`:
group runs started 2026-12-09T20:00Z..2026-12-10T23:59Z by `run.json.lib_shas.hornlab_search`
(read-only script in scratch) and mark `23ccca8b` (optimized grid, digest `e339...`) and
`0d1e30f6`/`118fae69` (reverted, `3c0e...`) as **non-poolable** for any rows-family statistic.

**Gate G1:** parity log pasted; allowlist either untouched or tool-written; beak outcome
recorded (repair merged with tests, or typed refusal); provenance tests green; cohort file written.

---

## Phase 2 - Validation (CPU; one heavy lane at a time)

**2.1 Dispatch the clean-machine install check (D-10).** Who: parent.

```powershell
gh workflow run install-check.yml --ref main
gh run list --workflow install-check.yml --limit 1
```

Record the run URL; when done, `gh run view <id> --log-failed` for any failure. Expected outcome is
unknown; a failure is owned and fixed on a branch, never by weakening the workflow.

**2.2 Lane coverage tool (D-04).** Who: Agent V (validation). Skills: `hornlab-test-targeting`.
Write `tools/agent/lane_coverage.py`: inputs two JUnit XML files (production `.venv` lane and
`bayes-venv` lane); output per test ID {passed in A, passed in B}; exit 0 only if every collected
ID passed in at least one lane **and** every non-pass carries a `capability_missing`-class reason.
Unit-test it with two tiny synthetic XMLs (`tests/test_lane_coverage.py`).

**2.3 Full offline suite, production lane (S-05).** Pre-job block; then:

```powershell
.venv\Scripts\python.exe tools/agent/test_runner.py --full --junit runs\junit\closeout_prod_2026-12-10.xml
```

**2.4 Same suite, bayes lane** with `HORNLAB_REQUIRE_CAPABILITIES` unset (reduced lane), interpreter
`C:/Users/hunte/Hrns/oc-wt/bo-study/bayes-venv/Scripts/python.exe`, importing the canonical
checkout (`$env:PYTHONPATH="C:/Users/hunte/Hrns/hornlab-search"`), JUnit to
`runs\junit\closeout_bayes_2026-12-10.xml`. Run it **after** 2.3 finishes (RAM peaked at 100% with
one lane; never run both at once).

**2.5 Coverage verdict.**

```powershell
.venv\Scripts\python.exe tools/agent/lane_coverage.py runs\junit\closeout_prod_2026-12-10.xml runs\junit\closeout_bayes_2026-12-10.xml
```

Expected: exit 0. Any ID failing in both lanes is a real failure: route it to the owning lane.
Name both interpreters and the imported checkout path in the evidence file.

**2.6 Native category** (separate, idle queue): `.venv\Scripts\python.exe tools/agent/test_runner.py --target native`.
Record collected/passed/failed/skipped. A skip from a missing gitignored `system_runs/` fixture is
the WP7a hermetic-fixture defect (Phase 4), not a pass.

**Gate G2:** install-check URL and outcome; `lane_coverage` exit 0 (or each residual failure
routed with an issue line); native counts recorded.

---

## Phase 3 - Acoustic contract and wiring (CPU)

**3.1 Derive the policy identities (D-05).** Who: Agent M (measurement). Skills:
`hornlab-acoustic-grounding`, `hornlab-acoustic-integrity`, `hornlab-brief-scoring`.
Edits: `hornlab_search/explorer/score_evidence.py` (replace the two literal revisions with values
derived from W1: `measurement_profile_id(HOME_POLICY_V1)` and a new
`support_policy_id(HOME_POLICY_V1)` added to `metrics/home_measurement.py`); tests in
`tests/test_explorer_score_evidence.py` and the W1 test file:

- changing any band edge, angle window, `drop_db`, `min_bins`, `max_gap_oct` or kernel version
  moves the profile digest;
- changing `comment` or `source_path` does not;
- the profile carries `beamwidth_definition = "first_connected_minus6db_rel_on_axis"` and still
  reports `outermost` width and island count as diagnostics.

**3.2 Path-free brief identity (D-15).** Who: Agent M. The W3 profile must use a path-free brief
hash. Do **not** change the legacy `objective/replay.py::Brief.brief_hash()` (it moves stored
identities); add `brief_content_hash()` beside it that drops `path`, use it in W3, and test that
the relative and absolute spellings of the same brief give the same value (repro in
`NOTES_FOR_SENIOR.md` 2026-12-09).

**3.3 Feature-gated wiring.** Wire W1/W2/W3 into the Explorer score store behind the explicit
profile selector (`home-v1`); the default Explorer view and every production objective are
unchanged. WP3 parity: 500 rows at 1e-9 versus the kernel, plus the 18/22 ledger rows.

```powershell
.venv\Scripts\python.exe tools/agent/test_runner.py --target search
.venv\Scripts\python.exe tools/agent/test_runner.py --target gui
```

**3.4 Canonical Home brief (D-14b).** Record in `docs/knowledge/SCORING_REFERENCE.md`'s Home
section (or the home goal README) that the canonical Home score identity is
`examples/briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml`; the
`home_two_way_2026-12-08` reseed family is a labelled historical identity. No J across them.

**Gate G3:** policy-digest movement tests green; path-free hash test green; WP3 parity pasted;
no change to `versions.py` or any production default (`git diff main -- hornlab_search/objective/versions.py` empty).

**3.5** The V12-A beamwidth/load fitness moved to **Phase S** (before any GPU queue). Phase 3 keeps
the remaining V12-A terms as finalist diagnostics only (D-21 item 3).

---

## Phase 4 - Placement and enclosure (CPU; GPU only via a staged night)

**4.1 WP7a tests first (7a-1).** Who: Agent S (system). Skills: `hornlab-system-integration`,
`hornlab-acoustic-integrity`, `hornlab-test-targeting`. Follow
`docs/handoffs/acoustic_intelligence_2026-12-09/WP7A_PLACEMENT_REGRESSION_PLAN.md` sections 2-6.
Add the adversarial clearance cases from `03_SCIENCE_RULEBOOK.md` R-14 (box vertex piercing a
triangle face, box edge crossing a triangle interior, parallel face-face, touching at 0) and the
phase-seed sign test (seed sign must match `DspPoint.relative_delay_ms`; it is currently opposite:
`system/crossover_study.py::_phase_alignment_seed` uses `arg(w) - arg(h)`).

**4.2 Exact clearance v2 (7a-2).** Implement `exact_triangle_box_v2` additively in
`hornlab_search/system/boundarylab/collision.py` (keep v1 for replay) per R-14. Cross-check
against a dense sampled reference in the tests (sampled distance must be >= exact distance - 1e-9).

**4.3 Policy v1 inputs (D-06).** Encode the policy defaults from `01_DECISIONS.md` D-06 in one
`placement_policy` record (digest-bearing); no constant in code outside it.

**4.4 Hermetic real-mesh fixtures.** Vendor the dedea434 horn mesh and cabinet fixtures (about
3 MB, owner-approved by D-06) under `tests/system/fixtures/placement/`; remove the dependency on
gitignored `system_runs/` for those tests (the skip in `tests/system/test_clearance.py` lines
~184/212 must become unreachable for the vendored case).

**4.5 Frontier report (7a-8).** CPU-only geometry frontier for dedea434 and Home A/B; evidence
`docs/evidence/placement_frontier_2026-12-xx/`. Expected: v2 frontiers shrink versus v1; report
both.

**4.6 WP12 aperture blend (D-07).** Who: Agent G (geometry). Skills: `hornlab-typology-research`
(cite the existing waveguide RFC and this plan's sources; no new dossier unless a gap is found),
`hornlab-shape-check`, `hornlab-generator-family`. Add `aperture_blend_mm` to `MOUNTING_KEYS`
(`hornlab_search/config.py`) under the dated AGENTS.md owner amendment recorded by D-07; default
`0.0` reproduces today's geometry byte-identically (test it); `edge_mm` semantics unchanged;
`plan_type 1` only. Prove it meshes (`hornlab-shape-check`) before any solve.

**Gate G4:** mutation harness rejects every seeded defect; v2 clearance passes the adversarial
cases; vendored native tests run (not skip) in the native lane; `aperture_blend_mm: 0` parity test
green; no GPU used.

---

## Phase 5 - Optimizer repair (CPU)

**5.1 TuRBO failures (W8).** Who: Agent O (optimizer). Skills: `hornlab-search-economy`,
`hornlab-archive-selection`. Two verified root causes from `runs/nights/reseed_home_2026-12-08_runner_stdout.log`:
(a) `RuntimeError: GP fit failed: model_unavailable: ModelFittingError` (turbo_rosse_dir);
(b) `ValueError: GeneratedSpace.normalize: design was not produced by this space` (turbo_fav004_2in
and siblings: the warm-start design cannot be normalised into a generated space). Fix (b) as a
**preflight refusal** before GPU time (the job must refuse at dry-run, not after 50 minutes);
for (a) record the fit inputs (n, dims, duplicate rows, y scale) and add a bounded retry with
standardised outputs only if the GP literature rule in R-11 supports it. No autonomous switching.

**5.2 C admission.** Unblock `_load_pool` only after Phase 1.4; the census must find >= 100
encodable compatible rows from independent groups or C stays closed (typed refusal).

**Gate G5:** both TuRBO failure modes reproduce in a CPU test and are now refused or fixed;
C status recorded.

---

## Phase 6 - Data safety and install (CPU, read-only first)

**6.1 F inventory (D-09).** Who: Agent F. Skills: `hornlab-find`, `hornlab-evidence`. Read-only:
for each of `.hf_stage_hunter`, `.hf_stage_hunter_20261114`, `.hf_stage_hunter_20261128_solve`,
`.hf_stage_hunter_20261128_text` write a BagIt-style `manifest-sha256.txt` (one `sha256  path` line
per file) into `docs/evidence/closeout_2026-12-10/f_manifests/` (manifests only, not data).

**6.2 Restore rehearsal.** Choose <= 500 MB of files spanning all four folders; restore them from
the backup copy (HF dataset via `tools/hf_sync.py pull` into a scratch directory, or the staging
tars) into an empty scratch folder and compare SHA-256 against 6.1. Check free space first
(`Get-PSDrive C`); stop if under 20 GB free.

**6.3 One-page owner summary** `docs/evidence/closeout_2026-12-10/F_SUMMARY.md`: what is at risk,
what matched, the one command to restore. **Deletion is owner-reserved.**

**Gate G6:** manifests written; rehearsal 100% hash match; summary written; nothing deleted,
moved or uploaded.

---

## Phase 7 - Product path (after G3 and G4)

**7.1 W4 CPU pilot (D-08).** Freeze the margin in a committed file **before** reading any winner;
>= 20 matched designs per goal/profile; 90% holdout inside the margin; no backfill.

**7.2 GPU queue refill.** Follow `07_GPU_QUEUE_REFILL.md` (finer-grid verification of the Home
leaders, then the hybrid/seed arms it lists). Staged only; launch on the owner's yes.

**7.3 V12 stays research.** No `versions.py` entry.

**Gate G7:** pilot result committed with its frozen margin; queue staged with dry-run logs.

---

## Phase 8 - Release

Open one PR per phase branch into `main` with the full checkpoint output in the body (CONTRIBUTING).
Merging is owner-reserved. After each merge: refresh `docs/ACTIVE_STATE.md`, CONTINUITY, ISSUES
in the same commit.
