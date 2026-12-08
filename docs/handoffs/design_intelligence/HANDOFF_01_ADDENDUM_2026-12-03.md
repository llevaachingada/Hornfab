# DI handoff 01 addendum - 2026-12-03: Session 1 re-verified at a moved HEAD

Read this after [`HANDOFF_01_2026-12-02.md`](HANDOFF_01_2026-12-02.md). It does not replace that
handoff and changes no decision (D-01..D-13), V-check (V-01..V-24) or contract.

## Why this addendum exists

The Session 1 prompt was re-issued after DI0 had already landed. Session 1 was found **complete and
pushed** before this session started:

- `0834d152` - nine-file execution package + controlling spec + INDEX/CONTINUITY/ISSUES/NOTES lines.
- `ad04c510` - DI0 contracts, stubs, 13 example DTOs, `tests/test_di_contracts.py`, pilot set,
  RUNLOG, blind cases, HANDOFF_01.

Both are ancestors of `origin/hornfab-all-2026-11-18`. No duplicate M0 or DI0 commit was made, and
no DI0 work was redone. The re-issued prompt's task 3 (gate G0) was re-run because HEAD had moved.

## Gate G0 re-run (2026-12-03, HEAD 2e1127e3)

```
$env:OMP_NUM_THREADS="1"; ... ; .venv\Scripts\python.exe -m pytest -q -p no:cacheprovider `
  tests/test_di_contracts.py tests/test_explorer.py --junitxml=<temp>\di_g0_reverify.xml
........................................................................ [ 55%]
.........................................................                [100%]
tests=129 failures=0 errors=0 skipped=0 time=13.525s
```

Artifact checks at the same HEAD (all read-only):

- `tests/test_di_contracts.py` collects **35** tests (13 round-trip + 13 NaN-refusal parametrised
  cases + 9 contract tests incl. `test_di_imports_no_solver`).
- `tests/data/di/contract_examples/` holds **13** examples; all 13 builders round-trip them.
- **16** `NotImplementedError("owned by Agent X")` stub bodies remain across the 11 agent modules
  plus the parent `http.py` stub; no agent has started.
- Pilot set: **14/14** keys resolve with `s.by_key[key]` in generation
  `20261202T041828Z-9eea76d0b9` (`pilots 14 resolved 14 missing []`); 4 documented `not_found`
  categories (5, 11, 12, 16).
- Blind retrieval set: **20** cases, each with `required_ids` and `forbidden_ids`, at
  `scratch/di_retrieval_blind_2026-12-02/cases.yaml`; `git ls-files scratch/di_retrieval_blind_2026-12-02/`
  is empty (still withheld, still uncommitted).
- DI-owned paths are clean in the worktree (`hornlab_search/design_intelligence`,
  `tests/test_di_contracts.py`, `tests/data/di`, the evidence folder, this handoff directory).

## Baseline drift since `ad04c510` (runbook 0.1 "If newer")

`git log --oneline ad04c510..HEAD` = **two** commits:

1. `2e1127e3` - docs(handoff) only; no code path DI reuses.
2. `6b475b8d` - GUI/HW workbench. Name-status on every DI dependency path shows only:
   `gui/server.py`, `gui/data_hw*.py`, `gui/static/{app,hw,hw3d,hw_compare,hw_dsp,hw_new,hw_screen}.js`.
   `gui/static/explorer.js`, `explorer/`, `geometry/`, `targets/`, `research/`, `metrics/` and
   `dataset/` are untouched (`git show 6b475b8d --unified=0` on those paths contains **0** `def`
   lines).

Consequences:

- **V-03 is now historical.** The 42-line HW hunk that V-03 recorded as *uncommitted* in
  `gui/server.py` was committed by `6b475b8d`; the file is clean at HEAD. The count matches V-03
  (+42 lines, 0 deletions). Session 3 still adds only the DI dispatcher branch and stages only its
  own hunk (`git add -p`) - the rule is unchanged, only its starting state is.
- No DI-reused function changed signature or body. D-01..D-13 and the V-10/V-11 call sequence in
  HANDOFF_01 remain valid verbatim.
- `docs/plan/design_intelligence_2026-12-02/08_DESIGN_NEIGHBORHOODS_INTEGRATION.md` is untracked and
  belongs to another lane (design-neighborhood integration); it is not part of the nine-file
  package and DI did not touch it.

## Instruction for Session 2

- Re-read HANDOFF_01, then this addendum.
- Before any heavy CPU work: `tools/night_status.py` and `Test-Path runs\.locks\test_runner_full.lock`
  (unchanged from HANDOFF_01), then re-check `git log --oneline ad04c510..HEAD` again - do not assume
  this HEAD.
- Nothing in DI0 needs redoing. The next real work is Agent A/B/C launch and the parent files of
  runbook section 4, exactly as the Session 2 starter prompt in HANDOFF_01 says.
