# Lane B commit requests

Append-only ledger. Lane A's orchestrator (parent integrator) commits and pushes. Lane B never
runs git mutations. Never list `research_runs/`, `.venv-fdtd/` or `third_party_readonly/`
(not committed).

---

## 2026-12-11 14:05 ET — B0 HELIOS senior study

Files (Lane B only):
- `docs/research/HELIOS_SENIOR_STUDY_2026-12-11.md`

Kind: docs-only (read-only dissection of the licence-free HELIOS clone at
`third_party_readonly/helios` @ `3aff1b0c3467ba80b04a8bd584a4e543e071e53a`; nothing executed,
no code copied). No executable test applies to prose. Doc check run:

```
PS> (Get-Content docs\research\HELIOS_SENIOR_STUDY_2026-12-11.md).Count
843
PS> git status --porcelain=v1 docs/research/HELIOS_SENIOR_STUDY_2026-12-11.md
?? docs/research/HELIOS_SENIOR_STUDY_2026-12-11.md
```

Commit message: `docs(research): add HELIOS senior study for the HF-speed lane (B0)`

**Status: DONE** — committed 2026-12-11 by the Lane A parent integrator with that message.

---

## 2026-12-11 19:58 ET — B2 FDTD adapters

Files (Lane B only):
- `tools/fdtd/voxelize.py`
- `tools/fdtd/kwave_run.py`
- `tools/fdtd/kirchhoff_box.py`
- `tools/fdtd/far_field.py`
- `tools/fdtd/to_response.py`
- `tools/fdtd/README.md`
- `tools/fdtd/engine_tests/test_engine_side.py`
- `tests/test_fdtd_bem_side.py`

Validation (exact commands, both interpreters; count lines pasted):
```
PS> & $PY  -m pytest tests/test_fdtd_bem_side.py -m "not native" -o addopts="" -p no:cacheprovider -q
5 passed, 1 deselected in 0.35s
PS> & $PY  -m pytest tests/test_fdtd_bem_side.py -m native     -o addopts="" -p no:cacheprovider -q
1 passed, 5 deselected, 1 warning in 27.92s
PS> & $FPY -m pytest tools/fdtd/engine_tests -o addopts="" -p no:cacheprovider -q
9 passed, 17 warnings in 641.68s (0:10:41)
```
(`$PY` = canonical `.venv` with `PYTHONPATH=<worktree>`; `$FPY` = `.venv-fdtd`. The engine
count line took 10:41 under concurrent load, not the clean-state 2:37 measured earlier; both
exit 0 with the same 9 passes.)

Commit message: `feat(fdtd): add k-Wave HF spike adapters and interpreter-split tests (B2)`

## 2026-12-11 19:58 ET — B3/B5 evidence and report (CLOSED)

Files (Lane B only):
- `docs/evidence/hf_speed_2026-12-11/laneB/cpu_proof/README.md`
- `docs/evidence/hf_speed_2026-12-11/laneB/REPORT.md`
- `docs/evidence/hf_speed_2026-12-11/laneB/COMMIT_REQUESTS.md` (this file)

Kind: docs-only. Doc check:
```
PS> (Get-Content docs\evidence\hf_speed_2026-12-11\laneB\cpu_proof\README.md).Count
157
PS> (Get-Content docs\evidence\hf_speed_2026-12-11\laneB\REPORT.md).Count
109
PS> git status --porcelain=v1 docs/evidence/hf_speed_2026-12-11/laneB
?? docs/evidence/hf_speed_2026-12-11/laneB/
```
Every quoted number is from the decoded UTF-8 logs `f0_final.log`, `b3_voxel.log`,
`pytest_not_native.log`, `pytest_native.log`, `pytest_engine.log` under
`research_runs/hf_speed_2026-12-11/laneB/` (gitignored, not listed for commit).

Commit message: `docs(evidence): record the HF FDTD CPU proof and close the spike (B3/B5)`

Parent integrator note: docs/INDEX.md and docs/CODE_MAP.md lines for the new evidence docs and tools/fdtd are outside Lane B's write scope; please add them in the B2/B3 commits.

## 2026-12-11 22:05 ET — B3/B5 continuation update (same commit scope)

Owner-authorized continuation after the first CLOSED verdict. Same Lane B paths (no new
committed files beyond the evidence docs and the already-listed B2 paths). Final test counts
after the continuation changes (typed sharp refusal, clean npz writer, off-axis/cluster model):

`
5 passed, 1 deselected in 0.28s
1 passed, 5 deselected, 1 warning in 27.56s
11 passed, 17 warnings in 174.58s (0:02:54)
`

Doc check after the continuation:
`
PS> (Get-Content docs\evidence\hf_speed_2026-12-11\laneB\cpu_proof\README.md).Count
266
PS> (Get-Content docs\evidence\hf_speed_2026-12-11\laneB\REPORT.md).Count
138
`
The earlier B2 entry says 9 engine tests; the final tree has 11 (the sharp-refusal pin replaced
the failing sharp-run test, and the off-axis/cluster geometry pin was added). The B3/B5 verdict
is unchanged: CLOSED, now with the sharp-density, throat-plane-source and off-axis-mirror
failures measured.
---

## 2026-12-12 - Lane B closeout (owner decision: stay CLOSED)

Files (Lane B only):
- `docs/evidence/hf_speed_2026-12-11/laneB/CLOSEOUT_2026-12-12.md`

Kind: docs-only. Doc check:
```
PS> (Get-Content docs\evidence\hf_speed_2026-12-11\laneB\CLOSEOUT_2026-12-12.md).Count
101
PS> git status --porcelain=v1 docs/evidence/hf_speed_2026-12-11/laneB/CLOSEOUT_2026-12-12.md
?? docs/evidence/hf_speed_2026-12-11/laneB/CLOSEOUT_2026-12-12.md
```
Commit message: `docs(evidence): close the HF FDTD spike (Lane B CLOSED)`