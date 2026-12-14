---
name: hornlab-test-targeting
description: Choose the smallest honest validation for a HornFab change — changed-path mapping and focused targets first, one locked full suite, thread caps, native kept separate from offline, real JUnit evidence. Use when a change needs tests, when deciding whether the full suite is justified, or when reading a red suite. No skipping, weakening or tolerance widening, and no install to make validation pass.
---

# Test targeting

`tools/agent/test_runner.py` is the single entry point; `docs/guides/TEST_TARGETING_2026-12-01.md`
is its contract (guidance + DRAFT owner amendment). It wraps the canonical pytest selection and
changes no marker, path or timeout. Verify it still exists and matches before quoting a command.

## 1. Map before you run

```powershell
git diff --name-only | .venv\Scripts\python.exe tools/agent/test_runner.py --mapped
.venv\Scripts\python.exe tools/agent/test_runner.py --target list
.venv\Scripts\python.exe tools/agent/test_runner.py --target core --dry-run
.venv\Scripts\python.exe tools/agent/test_runner.py --lock-status
```

`--mapped` maps changed paths to the smallest conservative test set, prints `NATIVE` for
mesher/CAD/real-solve work and `FULL` when the change can affect anything, and never runs pytest.
`--dry-run` prints the exact argv and env caps without acquiring the lock or creating `runs/junit/`.

## 2. Order of escalation

1. Changed-path mapping, then the focused file(s) it names.
2. `--target <core|gui|mesh|search|research|native>` for the touched subsystem (serial by default,
   pinned caps). For a substantial safe offline selection, explicitly use `--workers 2` or `3`
   when resources permit; native remains serial. A live full-suite holder blocks parallel targets.
3. `--full` only once, when the mapping says FULL or the change is genuinely cross-cutting. It
   takes `runs/.locks/test_runner_full.lock`; a second `--full` refuses with exit code 3.
4. Never two full suites for one change, and never a duplicate full run "to be sure".

Do not use `-n auto`. Every mode sets `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`,
`MKL_NUM_THREADS`, `NUMEXPR_NUM_THREADS`, `VECLIB_MAXIMUM_THREADS` to 1; dropping them inflates
the parallel suite ~1.8x (measured 2026-11-13). Full-suite workers default to 6; 8 was measured
slower. Offline targeted and mapped selections default to serial and accept explicit 1–4 workers;
native stays serial. Mapped FULL uses the full-suite worker policy and locking runner.
Use `git grep` / `git ls-files` and named paths for searches; consult existing JUnit timings before
running another benchmark.

## 3. Native is a category, not a skip

Owner amendment 2026-12-01 (`AGENTS.md` "Tests"): real mesher/CAD/native-geometry and real-solve
tests carry the `native` marker, applied automatically in `tests/conftest.py`. The standard offline
selection deselects them; they are never deleted, skipped or weakened, and still run in their own
category before checkpoints/releases and when diagnosing those areas.

```powershell
.venv\Scripts\python.exe tools/agent/test_runner.py --target native
.venv\Scripts\python.exe tools/agent/test_runner.py --target native --dry-run
```

GPU solves remain their own lane: one at a time, `HORNLAB_GPU_LOCK=refuse`, per `hornlab-gpu-job`.
Offline and native do not share a run.

## 4. Non-negotiables

Never skip, xfail, delete, loosen a tolerance, widen an assertion or drop a marker to make a run
pass. A weakened passing test is a trap. Do not install dependencies, upgrade the environment or
run a broad suite merely to validate a prompt or a docs change. If a test fails because a
capability is missing, that is a capability gap, not a pass:

- optional BoTorch/gpytorch engine absent → `capability_missing` / `Unavailable` (see
  `docs/archive/2026-12/TEST_FAILURES_HANDOFF_2026-12-02.md` §1);
- `requires_ribs` in `tests/conftest.py` skips when the optional `[qd]` extra is not installed;
- `pytest.importorskip` on torch/botorch/gpytorch marks the test unrun, never green.

Report the skip reason verbatim; do not describe an unrun test as passing.

## 5. Reading a red suite

Compare against the recorded baseline before calling anything a new regression. The last full
baseline is `runs/junit/baseline_2026-12-01.xml` (taken before the 2026-12-01/02 test-infrastructure
edits): `runs/junit/final_2026-12-02.xml` had 73 bad cases against 76 at baseline — **0 new
failing test IDs, 3 resolved** (serial reproductions in `runs/junit/failure_traces.txt`). A
pre-existing failure is evidence, not your change's fault, and not something to "fix" by editing
the test.

## 6. Cite the evidence

Quote test IDs (`tests/test_x.py::test_y`), the runner mode, worker count, caps, wall time and the
JUnit path (`--junit PATH`, default `runs/junit/test_runner_<UTC>.xml`). Exit codes: 0 pass /
dry-run / mapping, 1 pytest failure, 3 full-suite lock refused, 2 usage. Paste real terminal
output; a checkpoint without bytes is not done. Report skips honestly in the same line as passes.
