# Phase 2.1 - clean-machine install check (D-10)

Step:     2.1 dispatch `install-check.yml` on `main` (D-10)
Command:  `gh workflow run install-check.yml --ref main`
URL:      https://github.com/llevaachingada/Hornfab/actions/runs/48679533370
Created:  2026-12-11T00:12:47Z (2026-12-10 19:12 ET)
Result:   **success** in 3m10s; both matrix jobs completed:

```text
macos-latest / Python 3.12	success
windows-latest / Python 3.12	success
```

Versions installed by the workflow (`pip install -e ".[dev,crosscheck,bayes,qd]"`, real bytes):

```text
Successfully installed ... botorch-0.18.1 ... cma-4.6.0 ... gmsh-4.15.2 gpytorch-1.15.2
hornlab-beat-bem-0.2.0 hornlab-bempp-bem-0.2.0 hornlab-plots-0.1.3 hornlab-search-0.1.0
hornlab-waveguide-mesher-0.2.4 ... numba-0.68.1 numpy-2.5.5 ... ribs-0.12.0 ... scipy-1.18.1 ...
torch-2.15.0
```

Doctor check (the workflow's allowed-failure contract: `gpu`, `backend` only):

```text
FAIL  backend           beat_cuda not functional: No Julia executable was found. ...
doctor FAILED: 12 checks, 2 failed
doctor exit status: 1
doctor failures: ['backend', 'gpu']
doctor OK: GPU/backend are the only failures
```

Interpretation: the clean install resolves and imports the package and its pinned forks on both
platforms; the only doctor failures are the two the workflow declares allowed on a hosted runner
(no NVIDIA GPU, no Julia/BEAT). This is an install-resolution result, **not** solver or
numerical-equivalence evidence (D-10). The workflow was not modified.
