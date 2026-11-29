# WP7 — "Pause" (not kill) for searches and nights, with GUI buttons (owner request 2026-11-29 01:43)

**Owner:** "Is there a way to pause; can we add a button to pause instead of kill on the gui as well".

**Precondition (check first):** `hornlab_search/gui/{data.py,server.py,static/app.js,static/index.html}` and the new `gui/field_*.py` files hold ANOTHER lane's uncommitted work (the acoustic-field viewer, 2026-11-29).
- **Do not start** until `git status --short hornlab_search/gui/` shows those files committed by their owner, or the orchestrator gets the owner's OK to coordinate.
- Never edit over someone else's uncommitted hunk.

## What already exists (measured 2026-11-29)
- **Night level:** `runs/nights/<night>/PAUSE` makes the runner hold **before the next job** (it polls and resumes when the file is removed; `tools/run_campaign_night.py` lines around 1762). `STOP` ends the night after the current job. Neither interrupts a running job.
- **Search level:** CMA resume is lossless (`hornlab_search/search/cma.py` docstring). Re-running the same config and seed with `resume` replays every finished eval from `search.ndjson` as a cache hit and continues exactly. Killing a search therefore loses at most the eval in flight.
- **GUI:** the only control is `stop-current` (`gui/server.py`, `jobs.stop_external()`), which **kills** the externally started run that holds the GPU lock.

## Build
1. **Graceful search pause** (`hornlab_search/search/cma.py`; same pattern for other algorithms only if trivial).
   - Before each candidate (where the budget is already checked), test for `<run_dir>/PAUSE`.
   - If it is present: do not draw another candidate, flush the state, write `run.json` with `status: "paused"` and `stop_reason: "owner pause"`, and exit with a dedicated code (e.g. 76) after the in-flight eval completes.
   - The resume path deletes `PAUSE` and continues.
   - Tests: a fake evaluator; pause mid-generation; resume gives the same `search.ndjson` as an uninterrupted run (the docstring's guarantee).
2. **Night runner** (`tools/run_campaign_night.py`).
   - Exit code 76 = paused: record the job as `paused` (not failed), hold the night as if `PAUSE` were set, and on resume re-launch that job with `resume: <run_dir>` and the **remaining** budget.
   - Pausing a night (night-dir `PAUSE`) also writes `PAUSE` into the live job's run dir, so the pause takes effect after the current eval rather than after the whole job.
3. **GUI.**
   - **Pause** button: writes the two PAUSE files and shows "pausing after current eval…", then "paused at eval N/B".
   - **Resume** button: removes them, or re-launches through the night runner.
   - Keep the existing kill button, but relabel it "Stop now (kill)" and require confirmation.
   - No GPU work from GET routes. The GUI tests pattern lives in `tests/test_gui_*`.
4. **Docs:** a short section in the night-queue skill and the runbook §10 ("to pause: …").

## Until WP7 lands (manual pause, already lossless)
- Create `runs/nights/<night>/STOP` (no new jobs), then end only the search process tree: `taskkill /PID <hornlab-search.exe search pid> /T /F`. The runner then logs exit 1 and does its own GPU cleanup.
- To resume: a new night with the same config, `resume: runs/<run dir>`, `budget: <remaining>` and a new job id.
- Do **not** reuse a night name whose directory holds a `STOP` file.
