# Lane A — A0 environment proof

2026-12-11 · research worktree `C:/Users/hunte/Hrns/hornlab-search/.claude/worktrees/hf-research`,
branch `research/hf-speed-2026-12-11` · canonical interpreter
`C:/Users/hunte/Hrns/hornlab-search/.venv/Scripts/python.exe` with `PYTHONPATH=<worktree>`.
No GPU command was run. `[measured]` from the terminal blocks below.

## Files

- `tools/hf/research_env.py` — worktree-import guard, canonical runs/cache roots, `gpu_job`
  (`HORNLAB_GPU_LOCK=refuse` required, canonical lock), provenance writer.
- `tests/test_hf_research_env.py` — 11 offline tests; the lock is exercised against a temp runs
  root, never the canonical one.

## Test run

Invocation (BLAS caps = 1):

```powershell
& $PY -m pytest tests/test_hf_research_env.py -p no:cacheprovider --junitxml=$env:TEMP\hf_a0_junit.xml
```

Terminal bytes (`-q` summary line plus the JUnit counters for the receipt):

```
exit=0
tests=11 failures=0 errors=0 skipped=0 time=0.583s
...........                                                              [100%]
11 passed in 0.59s
```

## Import-identity check and dry provenance

Invocation: small driver calling `assert_worktree_import(W)` then
`write_provenance(W/research_runs/hf_speed_2026-12-11/laneA/WP0/env, "A0 dry provenance (no GPU)", {})`.

```
import_check: C:\Users\hunte\Hrns\hornlab-search\.claude\worktrees\hf-research\hornlab_search\__init__.py
provenance: C:\Users\hunte\Hrns\hornlab-search\.claude\worktrees\hf-research\research_runs\hf_speed_2026-12-11\laneA\WP0\env\provenance_20261211T184334241939Z.json
{
  "schema": "hf_research_provenance_v1",
  "git_head": "2b82fb01645945af8bb23128a385e8b366db3a71",
  "dirty_diff_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  "executable": "C:\\Users\\hunte\\Hrns\\hornlab-search\\.venv\\Scripts\\python.exe",
  "started_utc": "2026-12-11T18:43:33+00:00",
  "ended_utc": "2026-12-11T18:43:34+00:00"
}
lib_shas: {"hornlab_beat_bem": "38e5b1f8ca840ebf6351c54611a08fedb1a0750f", "hornlab_bempp_bem": "8e6910602ece9abb2e9ce0db7a637f4bedf17f53", "hornlab_mesher": "55da4f46d662d8dcd7a9f94a609eeea4009fcd62", "hornlab_plots": "9e4a6d0dd2ccb6e735dd00233dccccb50d12ed44", "hornlab_search": "2b82fb01645945af8bb23128a385e8b366db3a71"}
```

The worktree `hornlab_search` is the imported package (`[measured]`). `dirty_diff_sha256` is the
sha256 of an empty `git diff HEAD` at `2b82fb01` (the A0 files were still untracked when the dry
run executed); the next provenance write after this commit pins a non-empty code state only when
the tree is dirty.

## Note for A-2

`gpu_job(cmd)` requires `HORNLAB_GPU_LOCK=refuse` and acquires
`gpulock.gpu_lock(cmd, runs_root=<canonical runs>, policy="refuse")`. Tools must still pass
`--runs-dir`/`--runs-root C:/Users/hunte/Hrns/hornlab-search/runs` on the CLI itself; the helper
is a guard, not a substitute for the flag.
