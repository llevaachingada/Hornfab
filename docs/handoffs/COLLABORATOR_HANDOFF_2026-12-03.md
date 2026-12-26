# Collaborator handoff — 2026-12-03

> **Replaced, do not follow.** By the 2026-12-08 one. Status checked 2026-12-26: [register](README.md).

> **Superseded 2026-12-08** by [COLLABORATOR_HANDOFF_2026-12-08.md](COLLABORATOR_HANDOFF_2026-12-08.md). Kept as background.

## What to pull

`main` is fast-forwarded from the consolidated integration branch
`hornfab-all-2026-11-18` (authoritative work PR #80). Pull `main`, not a fork or an old
worktree:

```powershell
git clone https://github.com/llevaachingada/Hornfab.git
cd Hornfab
git checkout main
git pull --ff-only origin main
```

## Local setup

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -e ".[dev,bayes,qd,analysis]"
```

`[bayes]` supplies `botorch` / `gpytorch` / `linear_operator`. CI installs the pinned
HornLab forks explicitly (`.github/workflows/ci.yml`); reproduce those lines from that file
if a solve or preview is needed. Never edit `.venv` by hand.

The root `conftest.py` installs a hash-locked 100-file `runs/` fixture bundle
(`tests/fixtures/runs_minimal/`, `MANIFEST.tsv`) **only when absent**, so a fresh clone can
run the checkout-dependent offline tests without copying data from another machine.

## Test commands (no weakening, native is a separate category)

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
.venv\Scripts\python.exe -m pytest -m "not slow and not gpu and not crosscheck and not native" -n 6 --dist loadscope -p no:cacheprovider -rf --tb=short
.venv\Scripts\python.exe -m pytest -m native -p no:cacheprovider -rf --tb=short
```

Do not use `-n auto`, do not drop the thread caps, do not add skips/xfails or widen an
assertion to make a run pass. One full suite machine-wide; never two at once.

## Known red checks — explicit notice

**Publication update:** the inventory below was remediated in commit `d6c8baf5`
(`test(infra): remediate December 2 suite failures and add native category`); group A was
covered by installing the `[bayes]` extra above. The authoritative CI run on `main` was
**pending** at publication (`docs` and `test` queued), not red. This notice is retained so the
collaborator can see what was wrong, why it was not a regression, and what was done about it.

PR #80's `test` check was **red** before that remediation. This was a documented owner-decision
backlog, not a new regression from the integration: the pre-integration baseline
(`runs/junit/baseline_2026-12-01.xml`) had 76 bad cases and the final local run 73, with **0
new failing IDs and 3 resolved**. Groups and their required decisions:

- **A (62 local failures)** — optional `[bayes]` engine absent from the local venv. Install
  the extra above; CI already installs it. Never rewrite these assertions to accept
  `capability_missing`.
- **B (3)** — `tests/test_objective_v8.py` ×2 and `tests/test_dataset_manifest.py`: pins
  predate the sanctioned v11 objective registration / `oa_excess_raw` key. `01_CONTRACTS.md`
  is frozen; the owner must confirm the contract amendment before any pin is updated.
- **C (2)** — `tests/test_targets.py` (duplicate `source:` key in
  `examples/score_identities.yaml`) and `tests/test_queue_fable_scout40.py` (18 vs 24 queued
  jobs). Owning lane decides whether data or pin is wrong.
- **D (3)** — `tests/test_design_generated.py` ×2 (`invalid_geometry` vs
  `invalid_envelope`) and `tests/test_tools_search_preflight.py`: product-size policy
  boundary; needs acoustic/size-policy review, not an assertion relabel.
- **E (1)** — `tests/test_b8_lanes_bounded_gui.py`: `subprocess.Popen` in
  `gui/study_jobs.py`; safety guard must not be allowlisted without an explicit owner ruling.
- **F / G (2)** — night-runner size gate on an unloadable config; cache-producer inventory
  missing `('hornlab_search/search/evaluate.py', '_compute')`.

Full triage (exact ids, reasons, logs, owner decisions): `docs/handoffs/TEST_FAILURES_HANDOFF_2026-12-02.md`.
CI ids and local/CI set comparison: parent-integrator entries in `NOTES_FOR_SENIOR.md`.

`docs` check is green. Merge into `main` was performed under explicit owner authorization
with this red-CI notice; no test was skipped, weakened, xfailed or tolerance-adjusted, and no
history was rewritten.

## Not included in this handoff

- PRs #75 (9 unique Fable/meridian files) and #77 (35 unique system-v1 files) remain open;
  their unique work was not silently merged.
- Uncommitted concurrent-lane work still in the working tree at publication (native GUI
  redesign data/static modules, Explorer design-intelligence plan, favorites and test-target
  docs) belongs to its owners; review and commit it in its own lane.
