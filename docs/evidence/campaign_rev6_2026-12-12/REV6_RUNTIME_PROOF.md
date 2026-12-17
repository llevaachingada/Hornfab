# REV6_RUNTIME_PROOF — frozen runtime copy `hornlab-runtime-rev6a` (§5.1)

Lane A · 2026-12-11 19:00–19:02 ET · runtime `C:/Users/hunte/Hrns/hornlab-runtime-rev6a` at
`ff6ccbc3` (detached), main checkout `C:/Users/hunte/Hrns/hornlab-search` on
`task/rev55-sci-2026-12-11` (78 dirty paths left untouched).

## What was frozen, and what is shared

```
git worktree add --detach C:/Users/hunte/Hrns/hornlab-runtime-rev6a HEAD
Preparing worktree (detached HEAD ff6ccbc3)
cmd /c mklink /J ...\hornlab-runtime-rev6a\runs        ...\hornlab-search\runs
cmd /c mklink /J ...\hornlab-runtime-rev6a\system_runs ...\hornlab-search\system_runs
cmd /c mklink /J ...\hornlab-runtime-rev6a\.venv       ...\hornlab-search\.venv
Name        LinkType Target
.venv       Junction C:\Users\hunte\Hrns\hornlab-search\.venv
runs        Junction C:\Users\hunte\Hrns\hornlab-search\runs
system_runs Junction C:\Users\hunte\Hrns\hornlab-search\system_runs
```

The `.venv` junction is the "main `.venv` Python" of §5.1 step 3: the venv lives only in the main
checkout, so the runtime copy reaches it through the junction instead of a second interpreter.

`ff6ccbc3` contains the Queue 1 scripts and the WO-A0 record. **The frozen copy holds none of the
main checkout's 78 dirty paths**, and no dirty path is under `hornlab_search/{search,solve,design,
objective,system}/` — so for every module a Queue-1 job imports, the frozen copy and the main
checkout are the same code:

```
git status --porcelain | Select-String 'hornlab_search/(search|solve|design|objective|system)/'
(no output)
```

## Proof 1 — `import hornlab_search` resolves to the runtime folder

Started exactly as a job starts (cwd = runtime, `PYTHONPATH` = runtime, main `.venv` interpreter):

```
hornlab_search -> C:\Users\hunte\Hrns\hornlab-runtime-rev6a\hornlab_search\__init__.py
rc=0
guard ok -> C:\Users\hunte\Hrns\hornlab-runtime-rev6a\hornlab_search\__init__.py
rc=0
```

The second line is the queue script's own fail-closed guard
(`rev6_installed.assert_runtime_imports`), which raises when the package resolves outside the
script's repo root. It is the guard a real solve calls before meshing.

The console script is the harder case, because `hornlab-search.exe` puts `Scripts\` on `sys.path[0]`
and the venv carries a setuptools editable finder for `hornlab_search`. It still honours
`PYTHONPATH`:

```
& ...\hornlab-runtime-rev6a\.venv\Scripts\hornlab-search.exe doctor
PASS  python-version    Python 3.12.10 in [3.11, 3.14)
PASS  core-imports      numpy, scipy, cma, yaml, jinja2
PASS  hornlab-imports   mesher, beat, plots; bempp yes
PASS  pinned-shas       all installed SHAs match pyproject.toml
PASS  toolchain         TOOLCHAIN.md present, dof_per_triangle=0.51
PASS  gpu               nvidia-smi exits 0
PASS  backend           beat_cuda functional (state=ready)
PASS  configs           all 5 example configs load
PASS  round-trip        seed meshed at 1.5 kHz: 846 tris, 468 nodes, largest extent 0.401 m (metres), source tag 2 present, quadrants '1' <-> symmetry 'yz+xz'
PASS  gpu-hygiene       WARNING: 0 BEAT host(s) alive, VRAM used 1191.0 MiB (a search starts by clearing stale hosts)
PASS  bayes-engine      ready (C:\Users\hunte\Hrns\oc-wt\bo-study\bayes-venv\Scripts\python.exe)
PASS  disk-space        runs(C:\) 87.9 GB free
```

## Proof 2 — the night dry-run exits 0 from the runtime folder

```
& ...\hornlab-runtime-rev6a\.venv\Scripts\python.exe tools/run_campaign_night.py \
    --night runs/nights/rev6_queue1_2026-12-12.yaml --dry-run
night: rev6_queue1_2026-12-12 lane=gpu (20 job(s))
  ...
  20. i3_hl1_resume [search] timeout=12600s
     argv: C:\Users\hunte\Hrns\hornlab-runtime-rev6a\.venv\Scripts\hornlab-search.exe search --resume runs/20261211T144842Z-screen-f95f7c --budget 315 --mode screen
dry-run exit=0
stderr bytes: 0
```

(`$LASTEXITCODE` was read without `2>&1`; the earlier `rc=-1` was PowerShell turning the mesher's
stderr warning into an error record, not the process exit code.)

## Proof 3 — the GPU lock is the shared one

```
(Get-Item ...\hornlab-runtime-rev6a\runs).Target        -> C:\Users\hunte\Hrns\hornlab-search\runs
probe visible in main checkout: True                     (file written under runtime\runs)
probe removed: True
```

And the live lock, written by the running job and seen at the main-checkout path:

```
C:\Users\hunte\Hrns\hornlab-search\runs\.gpu.lock   117 bytes   12/11/2026 7:01:22 PM
{"pid": 37600, "user": "hunte", "command": "two_way_library 7b8c0a55d1f3__12in", "start_time": "2026-12-11T19:01:22"}
```

## Proof 4 — pre-hygiene is lane-scoped and clean

```
& ...\hornlab-search.exe gpu-clean --runs-dir ...\hornlab-runtime-rev6a\runs --lane gpu
gpu-clean: no project Julia/BEAT processes found
gpu-clean: VRAM used 1200 MiB
gpu-clean exit=0
```

## Launch

```
launched pid 13088 at 2026-12-11T19:01:14: powershell.exe -NoProfile ... -File
  "C:\Users\hunte\Hrns\hornlab-runtime-rev6a\docs\evidence\campaign_rev6_2026-12-12\queue\launch_rev6.ps1"
  -Nights rev6_queue1_2026-12-12 -Log runs\nights\queue_rev6.log
Get-CimInstance Win32_Process -Filter "ProcessId=13088": ParentProcessId 3520 (WmiPrvSE.exe)
2026-12-11T19:01:15 queue start (pid 13088): rev6_queue1_2026-12-12; cutoff ; wait pid 0
2026-12-11T19:01:15 starting rev6_queue1_2026-12-12
queue_state.json -> done ["q1_disk"], running "i1_12in_7b8c0a55d1f3", pending 18
```

Job process, worker host and GPU at that moment:

```
17252  .venv/Scripts/python.exe docs/evidence/.../rev6_installed.py solve --design-hash 7b8c0a55d1f3 --box 12in
28528  ...\hornlab-runtime-rev6a\.venv\Scripts\python.exe -m hornlab_beat_bem.worker_host --key ...\hornlab-runtime-rev6a\runs\lanes\gpu\...
Get-Process julia -> Id 37992
nvidia-smi --query-gpu=memory.used,utilization.gpu -> 3565 MiB, 100 %
```

Baseline before the first solve: 1314 MiB / 30 % (desktop compositor, no compute client),
thermal slowdown `Not Active`.

**Verdict: §5.1 steps 1–4 pass; Queue 1 is admitted (OD-10).**

## Deviation recorded

§5.1 step 3 says to set `PYTHONPATH` in the controller's environment. The detached launcher
(`tools/night_queue/launch_detached.ps1`) starts the new process with the **user** environment, not
the calling shell's, so the variable is set inside the committed wrapper
`docs/evidence/campaign_rev6_2026-12-12/queue/launch_rev6.ps1` immediately before it hands off to
the unchanged `queue.ps1`. Effect is identical (every child inherits it) and it is reproducible
from the repository rather than from a shell session.

## Also running on this machine (not Lane A's, not touched)

The hf-research worktree has an FDTD process (`f0_sphere_ppw.py --ppw 6`) using its own
`.venv-fdtd`, plus the GUI and two `explorer live --serve` servers. None holds the GPU lock; the
FDTD process runs on CPU. OD-12 records that hf-research must not use the GPU during the campaign;
if a GPU client appears from that tree it will be reported in NOTES_FOR_SENIOR instead of killed.
