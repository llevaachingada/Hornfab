# STATE_W0 — Rev 6.2 state reconciliation (WO-A0)

Lane A · 2026-12-11 18:57 ET · checkout `C:/Users/hunte/Hrns/hornlab-search`

## Command record (real output, pasted)

```
git branch --show-current -> task/rev55-sci-2026-12-11
git rev-parse HEAD        -> 1118023cdf2f65bc08bc74ce033466c3cc92b475
git status --porcelain | Measure-Object -> 78
git worktree list ->
  C:/Users/hunte/Hrns/hornlab-search                                     1118023c [task/rev55-sci-2026-12-11]
  C:/Users/hunte/Hrns/hornfab-build-lane                                 4247f1c6 [build-lane-2026-12-08]
  C:/Users/hunte/Hrns/hornfab-cleanup                                    8c3a85ee [repo-cleanup-2026-12-08]
  C:/Users/hunte/Hrns/hornfab-explorer                                   e64b66e4 [explorer-live-2026-12-08]
  C:/Users/hunte/Hrns/hornlab-search/.claude/worktrees/hf-research         e2b5d70a [research/hf-speed-2026-12-11]
  C:/Users/hunte/Hrns/hornlab-search/.claude/worktrees/hungry-sinoussi-4bc609 af910ad5 [claude/hungry-sinoussi-4bc609]
```

```
Get-ChildItem runs/.gpu.lock, runs/.cpu.lane.lock -> (no output: neither lock file exists)
Get-Process julia -> (none); Win32_Process julia.exe -> (none)
```

```
tools/night_status.py --since-hours 48 (headlines)
- lane gpu: lock ...\runs\.gpu.lock free
  - running job n420_2964_fit_c1 (night campaign_home_2026-12-11_p1, since 2026-12-10T21:24:57):
    runs\20261211T022459Z-screen-c0ec91 - 161 rows, newest 692 min old
  - ALERT lane gpu: newest row is 692 min old (> 30) while job n420_2964_fit_c1 runs
- lane cpu: lock ...\runs\.cpu.lane.lock free; running job: none
Queue log queue_rev55_next_2026-12-12.log: ... 2026-12-11T13:51:15 QUEUE DONE
```

**This is the WO-R3 phantom**: the lane shows `n420_2964_fit_c1` running while the lock is free, no
julia host exists and the queue log says `QUEUE DONE`. It is a *reported* state only; nothing was
killed and no lock was deleted.

```
nvidia-smi --query-gpu=memory.used,utilization.gpu,temperature.gpu,clocks_throttle_reasons.hw_thermal_slowdown
  1314 MiB, 30 %, 52, Not Active
GPU Process Memory(*)\Shared Usage > 100 MB:
  pid_2636 (dwm.exe, desktop compositor) 10.36 GB shared; pid_27104 139 MB; pid_9220 214 MB
nvidia-smi --query-compute-apps: only desktop apps (Codex/ChatGPT, OpenCode, Chrome, Claude,
  WindowsTerminal, LibreOffice); no python/Julia CUDA client
Get-CimInstance Win32_LogicalDisk C: -> Free 83.3 GB / 951.6 GB
```

The 1314 MiB and the 10.36 GB shared figure belong to the desktop compositor, not to a solve; the
GPU has **no compute client** and the `.gpu.lock` is free. Baseline for this campaign therefore is
~1.3 GB used, and a solve's peak is read against that.

## Reconciliation decisions

| Item | Decision | Basis |
|---|---|---|
| Integration branch | Stay on `task/rev55-sci-2026-12-11`; no branch switch with 78 dirty paths; no push this campaign | OD-7 (follow-up commit, no history rewrite), AGENTS.md one-checkout rule |
| ACTIVE_STATE pointer | It already cites this branch and says `Queue DONE` at 18:17 ET; refreshed with the Rev 6 pointer in the same commit as this file | AGENTS.md reading rule 1 |
| hf-research worktree | Left untouched; recorded here only. It must not use the GPU (OD-12) | OD-12, §5.1 |
| Phantom running job | Recorded, not acted on; fixed under WO-R3 in the main checkout while Queue 1 runs | App. A.3, App. A.10 "Stale status" |
| GPU readiness | No lock, no host, no compute client, 83.3 GB free → campaign launch admitted | A.8 disk gate (30 GB) |

Dirty paths left alone by this lane: GUI (`hornlab_search/gui/**`, `explorer/live.py`), skills,
knowledge, research docs, `tools/agent/test_runner.py`, `tools/analysis/optimizer_benchmark.py`,
and every other uncommitted file outside Lane A's §5 write scope.

## Freeze protocol status

`§5.1` steps 1–4 are executed in `REV6_RUNTIME_PROOF.md` in this directory; the proof (import
resolution, night dry-run, shared lock) is recorded there with its terminal bytes.
