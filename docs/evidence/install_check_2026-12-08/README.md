# Clean-machine install check — 2026-12-08

Plan: `docs/plan/PARALLEL_BUILD_LANE_PLAN_2026-12-08.md`, section **E. Clean-machine install**
(lines 150–162). Worktree: `hornfab-build-lane` (branch `build-lane-2026-12-08`).

No environment was created and nothing was installed on this machine: the GTX 1650 night runs were
in progress. All local commands used the owner's existing
`hornlab-search/.venv` interpreter **read-only**, and the only writes were temporary directories.

## What changed

| File | Change |
|---|---|
| `.github/workflows/install-check.yml` | **new**, `workflow_dispatch` only, `windows-latest` + `macos-latest`, Python 3.12, one environment |
| `README.md` | install command now `".[dev,crosscheck,bayes,qd]"` plus one paragraph on the one-environment rule |
| `pyproject.toml` | comment above the `bayes` extra recording that `bayes` and `qd` co-install (no pin changed) |
| `docs/evidence/install_check_2026-12-08/README.md` | this file |

`ci.yml` and `docs.yml` are untouched. `docs/CONTINUITY.md` and `docs/ISSUES.md` are the parent
integrator's job (this is not a push).

## One environment, not a split: the extras decision

The README used to install `.[dev,crosscheck]`; BoTorch (`bayes`) and `ribs` (`qd`) were left out,
and the owner's machine runs BoTorch in the isolated `oc-wt/bo-study/bayes-venv` while `ribs` lives
in the live `.venv`. **Decision: one environment is correct; no conflicting pins exist.**

Evidence (static; date 2026-12-08):

1. PyPI metadata, fetched:
   - `ribs 0.12.0` → `numpy>=2.0.0`, `numba>=0.51.0`, `scikit-learn>=1.1.0`, `scipy>=1.7.0`.
   - `botorch 0.18.1` → `torch>=2.4`, `gpytorch>=1.15.2`, `linear_operator>=0.6.1`.
   - `gpytorch 1.15.2` → `linear_operator>=0.6.1`, `scikit-learn`, `scipy>=1.6.0`.
   - `linear_operator 0.6.1` → `torch>=2.0`.
   No requirement in one package contradicts a requirement in another, and `ribs`' `numpy>=2.0`
   sits inside this project's `numpy>=1.26,<3`.
2. Pinned HornLab stack, pyproject at each pinned SHA (`hornlab-waveguide-mesher@55da4f4`,
   `hornlab-beat-bem@38e5b1f`, `hornlab-plots@9e4a6d0`, `hornlab-bempp-bem@8e69106`): `numpy`
   unpinned or `>=1.21`; no upper cap. Nothing pins numpy below 2.
3. The owner's live `.venv` (site-packages listing, read-only) already holds **numpy 2.5.4,
   scipy 1.18.1, torch 2.14.1, numba 0.68.0, pandas 3.1.0, scikit-learn 1.9.1, ribs 0.12.0,
   gmsh 4.15.2, meshio 5.3.5**. The frozen bayes env
   (`docs/research/bo_study/PARENT_M0_FREEZE.md` §6) holds **torch 2.14.1+cpu, botorch 0.18.1,
   gpytorch 1.15.2, linear_operator 0.6.1 on the same numpy 2.5.4 / scipy 1.18.1**. The union has
   no duplicate package at two different versions; the split was isolation by choice, not a pin
   conflict.

Consequence: `pip install -e ".[dev,crosscheck,bayes,qd]"` is the documented one-liner. `cad`
(build123d) and `analysis` (scikit-learn) remain optional; scikit-learn also arrives via `ribs`
and GPyTorch.

## The workflow's commands, in order

`.github/workflows/install-check.yml`, job `install-check`, matrix `windows-latest` /
`macos-latest` × Python `3.12`, `timeout-minutes: 50`, `fail-fast: false`, `shell: bash` on every
`run` step (Git Bash on Windows, so one script serves both).

```bash
python -m venv .venv
PY=.venv/Scripts/python.exe        # .venv/bin/python on macOS
"$PY" -m pip install --upgrade pip
"$PY" -m pip install -e ".[dev,crosscheck,bayes,qd]"          # same command as README
"$PY" - <<'PY' ... PY                                          # import numpy, scipy, torch,
                                                               # botorch, gpytorch,
                                                               # linear_operator, ribs, numba,
                                                               # sklearn, gmsh, the three HornLab
                                                               # packages; print versions
"$PY" -m hornlab_search.cli doctor                             # tee doctor.txt; exit 0 or 1
"$PY" - <<'PY' ... PY                                          # assert FAIL lines ⊆ {gpu, backend},
                                                               # summary present, ≥9 PASS lines
"$PY" - <<'PY' ... PY                                          # tests/di_fixtures.di_repo() in a
                                                               # temp dir → Q.meta + Q.run_query
"$PY" -m pytest tests/test_explorer.py \
  -m "not slow and not gpu and not crosscheck and not native" \
  -k "query_path_imports_no_solver or sort_exact or pinned_generation or empty_archive or manifest_reproduces" \
  -p no:cacheprovider -q
```

Why the Explorer step is a fixture, not the shipped bundle: the 72 MB
`hornfab-explorer-20261202.zip` (`docs/guides/EXPLORER_DATA_BUNDLE.md`) is owner-held and not in
git, and `tools/data/explorer_bundle.py unpack` needs that zip and writes under `runs/`. The
committed `tests/di_fixtures.py` writes the same on-disk shape
(`snapshot-<gen>.json.gz` + `.curves.npz`) in a temp dir, so the step exercises the production
`explorer.query` loader with no `runs/` and no data download.

Expected runner failures: `doctor` **must** fail exactly `gpu` (no `nvidia-smi`) and `backend`
(configured `beat_cuda`, no NVIDIA GPU/Julia). The step allows only those two; any other failure
fails the job. Every other doctor check (`python-version`, `core-imports`, `hornlab-imports`,
`pinned-shas`, `toolchain`, `configs`, `round-trip`, `gpu-hygiene`, `bayes-engine`, `disk-space`)
is required to pass — in particular `bayes-engine` turns into a real single-environment assertion
once `.[bayes]` is installed.

## Statically checked

- `yaml.safe_load` of the workflow; top-level keys `name, on, permissions, concurrency, jobs`;
  `on == {workflow_dispatch: None}`; matrix and `runs-on` as intended; 7 steps. Exit 0.
- README line 171 and workflow line 65 contain the identical extras string
  `dev,crosscheck,bayes,qd`.
- PyPI and pinned-SHA pyproject metadata as listed above (fetch only, nothing installed).

## Locally runnable and run

Interpreter: `C:/Users/hunte/Hrns/hornlab-search/.venv/Scripts/python.exe` (3.12.10, read-only),
working directory `C:/Users/hunte/Hrns/hornfab-build-lane`.

| Command | Result |
|---|---|
| `python -c "import yaml; yaml.safe_load(open('.github/workflows/install-check.yml',encoding='utf-8'))"` | exit 0 |
| `python -m hornlab_search.cli version` (the entry point form the workflow uses) | exit 0; printed `0.1.0` |
| Explorer fixture heredoc (`di_repo` in temp dir → `Q.meta` → `Q.run_query`) | exit 0; printed `explorer snapshot 20260101T000000Z-deadbeef00 loaded: 9 observations, 8 ranked rows` |
| `pytest tests/test_explorer.py -m "not slow and not gpu and not crosscheck and not native" -k "query_path_imports_no_solver or sort_exact or pinned_generation or empty_archive or manifest_reproduces" -p no:cacheprovider -q` | exit 0; `5 passed` (`--collect-only -q` → `tests/test_explorer.py: 5`) |

These use the owner's already-populated venv, so they prove the *selection and code paths*, not a
fresh install.

## Expected to run in CI but unverified

- `pip install -e ".[dev,crosscheck,bayes,qd]"` on a clean Windows and macOS runner: resolution,
  wheel availability (torch/gmsh/numba/llvmlite/bempp-cl) and wall-clock time.
- `doctor` on a runner: the expectation that `round-trip` (gmsh 4.15.2 wheel meshing at 1.5 kHz)
  passes on macOS arm64 and windows amd64, and that `gpu`/`backend` are the only FAIL lines.
- `actions/setup-python` pip cache behaviour with git-URL dependencies in `pyproject.toml`.
- `bayes-engine` reporting `ready` (it should, once the extras are in the venv).

## Known to fail / intentionally not covered (with owner)

- **Solver and Julia steps: not covered.** Hosted runners have no NVIDIA GPU and no Julia; `gpu`
  and `backend` are expected doctor failures, allowed by the workflow. Owner: none needed — this
  is out of scope per the plan.
- **If `doctor`'s `round-trip` fails on a runner**: owner is the mesher/gmsh packaging
  (`hornlab-waveguide-mesher`, pin `55da4f4`), not this lane.
- **If pip resolution fails**: owner is whoever next edits `[project.optional-dependencies]`; the
  constraints above are the recorded contract.

## Remaining owner-specific absolute paths (product code and `tools/`)

Excluding historical evidence and `scratch/`. None of these affects a clean install; they are
listed for the owner to route.

| File:line | Path / value | Note |
|---|---|---|
| `hornlab_search/studies/production.py:40` | `root.parent/'oc-wt'/'bo-study'/'bayes-venv'` | last-resort interpreter fallback after `HORNLAB_STUDY_PYTHON`, the current interpreter and `.venv-bayes`; returns `sys.executable` when absent |
| `hornlab_search/dataset/manifest.py:33` | `DEFAULT_LAB = "hunter-4060"` | machine label written into dataset manifests |
| `hornlab_search/system/boundarylab/probe.py:427` | `home / "Hrns"` | umbrella-directory discovery for Boundary Lab |
| `tools/agent/repo_health.py:32` | `Path("C:/Users/hunte/Hrns/hornlab-search")` | hard-coded canonical checkout |
| `tools/gui/browser_check.py:16` | `C:\Users\hunte\AppData\Local\Programs\Python\Python313\python.exe` | hard-coded interpreter |
| `tools/overnight/watchdog.ps1:8` | `C:\Users\hunte\Hrns\hornlab-search` | `Set-Location` |
| `tools/overnight/queue_20261022.ps1:4` | `C:\Users\hunte\Hrns\hornlab-search` | `Set-Location` |
| `tools/bo_compare/prepare_study.py:18` | `..\oc-wt\bo-study\bayes-venv\...` | usage example in the module docstring |
| `tools/analysis/metric_bo_loro.py:17` | `..\oc-wt\bo-study\bayes-venv\...` | usage example in the module docstring |
| `tools/hf_sync.py:29-32` | `D:/hf_stage`, `--lab hunter-4060` | usage examples in the module docstring |
| `tools/cad/printable_horns_2026-12-08.py:9,10,26` | lane + canonical absolute paths | untracked lane file from another worker (2026-12-08); not edited here |

Deliberately not listed as owner-specific: `tools/rescore/rescore_v6_v7.py:32` and
`tools/analysis/v8_rescore.py:24` use generic `C:\path\to\...` placeholders;
`hornlab_search/system/boundarylab/probe.py:446` probes the Windows OS path `C:/Program Files`.
