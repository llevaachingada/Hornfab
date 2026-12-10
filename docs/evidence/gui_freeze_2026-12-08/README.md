# GUI freeze fix — seed-shape check in one child process (2026-12-08)

Lane D of `docs/plan/PARALLEL_BUILD_LANE_PLAN_2026-12-08.md` ("D. GUI freeze"). Worktree:
`C:/Users/hunte/Hrns/hornfab-build-lane`. Interpreter:
`C:/Users/hunte/Hrns/hornlab-search/.venv/Scripts/python.exe`, `PYTHONPATH=C:\Users\hunte\Hrns\hornfab-build-lane`,
thread caps `OMP/OPENBLAS/MKL/NUMEXPR/VECLIB = 1`. No GPU, no solver, no Julia.

## Problem (as measured before the change)

After a code change every disk entry misses, so the first `/api/configs` or `/api/typologies`
request ran `DesignSpace.from_config` for every config **inside the server process**: rows kinds are
brentq loops, ~1385 configs, CPU-bound in one GIL-holding request. Every other page waited (>90 s).

## Change

| file | change |
|---|---|
| `hornlab_search/gui/data.py` | `list_configs(root, *, defer=False, retry=False)`; new single-flight child-check state (`_SEED_CHECK`, `_seed_check_start`, `_seed_check_poll_locked`, `_seed_check_maybe_start_locked`, `seed_check_status`, `_seed_check_reset`); `typologies(..., defer=...)` forwards it and adds `seed_check` per row. `_config_seed_materializes` and the memo/disk cache + `_code_stamp` invalidation are unchanged and still the only gate implementation. |
| `hornlab_search/gui/seed_check.py` (new) | `python -m hornlab_search.gui.seed_check REQUEST_JSON RESULT_JSON` — the one child; runs the same `_config_seed_materializes` per pending config and writes `{"results": [[id, disabled], ...]}`. Exit 0 = complete answer. |
| `hornlab_search/gui/server.py` | `/api/configs` and `/api/typologies` call the `defer=True` path; `/api/configs?retry=1` starts a new check after a crash; new additive `GET /api/seed-check` (top-level `checking`/`reason`/`error`); `_budget_hint`'s config lookup also defers. |
| `hornlab_search/gui/static/app.js` | additive `seedCheckPending` / `seedCheckNoteHtml` / `wireSeedCheck` helpers; a "Checking shapes" banner + poll + Retry on Briefs, Typologies, Quick launch and Compose. No `explorer.js` edit. |
| `tests/test_gui_seed_check_async.py` (new) | the four tests listed below. |

### API contract

`/api/configs` and `/api/typologies` keep their JSON **array** bodies; every existing key keeps its
meaning. Additive per-row keys:

* `seed_check`: `"known"` | `"checking"` | `"error"` (on protocol rows too, from their config).
* `seed_check_reason`: only on `"error"` — the child's failure message.
* `disabled`: the finished answer (`bool`) when `seed_check == "known"`; `null` while unknown
  (never a guess).

Because the bodies are arrays (clients iterate them), the plan's top-level `checking: true` + reason
live on the additive sibling route `GET /api/seed-check`:

```json
{"checking": true, "reason": "checking 1385 saved config shape(s) in one child process (started 2026-12-09T03:58:37Z); pages answer from the cache meanwhile", "pending": 1385, "started_utc": "...", "elapsed_s": 14.6, "timeout_s": 3600.0, "error": null, "error_at_utc": null, "finished_utc": null}
```

## Acceptance measurements (real terminal output, 2026-12-09 UTC)

Server: `serve(Path("C:/Users/hunte/Hrns/hornfab-build-lane"), port=8831, open_browser=False)`,
cold disk cache (`LOCALAPPDATA` pointed at an empty temp dir), `HORNLAB_GUI_SEED_CHECK_TIMEOUT=3600`.

### 1. Cold cache: `/api/status` answers within 2 s while the check runs

```
ready status=200
api/configs COLD status=200 s=35.151 bytes=5330645
seed-check checking=True pending=1385 reason='checking 1385 saved config shape(s) in one child process (started 2026-12-09T03:58:37Z); pages answer from the cache meanwhile'
```

Same server, while that child was running (elapsed 671 s):

```
api/status #1 status=200 s=0.702
api/status #2 status=200 s=0.572
api/status #3 status=200 s=0.780
seed-check checking=True pending=1385 elapsed_s=671.5
```

(The earlier cold server measured 0.663 / 0.689 / 0.695 s with the same state. The browser sweep also
loaded all 23 pages while a check was running — see `shots/checking_shapes_*.png`.)

The cold `/api/configs` response itself takes 15–35 s because it still YAML-parses all 1385 config
files and serialises 5.3 MB; that is the pre-existing listing cost, now *without* the gate. In-process
breakdown on this tree (defer path, no gate): `walk_s=0.08`, `yaml_parse_all_s=2.64`,
`defer_build_s=6.86`, `clean+dumps_s=0.37`. See "Open questions".

### 2. Two simultaneous requests start exactly ONE check

Live: after killing the running child (see 3), `/api/configs?retry=1` and `/api/typologies` were
started together with no wait between them:

```
both requests done wall_s=14.18
check_dir=hornlab-seed-check-ftdclv63
seed-check checking=True pending=1385 started=2026-12-09T04:10:11Z
```

One `hornlab-seed-check-*` request directory — one logical check. (Windows shows the venv launcher
and its base-interpreter child as two OS processes for the *same* request dir; the count above is
distinct request dirs, i.e. checks.)

Test: `tests/test_gui_seed_check_async.py::test_two_simultaneous_requests_start_one_check` threads
two `list_configs(defer=True)` calls through a `threading.Barrier` with a counted fake
`_seed_check_start` and asserts `len(starts) == 1`.

### 3. A crashed child gives a clear message and can be retried

The running child was killed (`Stop-Process -Force` on launcher + base interpreter):

```
killed 35296
killed 29204
checking=False error=seed-shape check stopped before finishing (exit code -1). Retry to start a new check.
```

Rows carry the same message as `seed_check == "error"` + `seed_check_reason`; a retry-less request
does **not** start another child (no crash loop — asserted in the test). `GET /api/configs?retry=1`
started a fresh check (measurement 2 above), which then finished:

```
rows 1385 seed_check states {'known': 1385}
disabled True 170 False 1215 None 0
rd2c_B_y03 server_disabled= False in_process_gate= False agree= True
osse_morph_r12 server_disabled= False in_process_gate= False agree= True
x_r3_b3_dense_epw6 server_disabled= False in_process_gate= False agree= True
v04_hthroat__g_z24_e40_r17p5 server_disabled= False in_process_gate= False agree= True
faitalpro_10rs430 server_disabled= True in_process_gate= True agree= True
```

The stderr tail is only quoted when it looks like a failure; the generators print warnings to stderr
(`bounds.morph_target is a CATEGORICAL key ...`) and a killed child has no traceback, which is why
the message is a plain retryable sentence instead of a warning dump.

### 4. The finished check returns the same answer as the old synchronous path

Test `test_finished_check_returns_the_synchronous_answer` runs the real child on a fixture (the
shipped `conical.yaml` copied with its brief, plus an unloadable `broken.yaml`), then asserts the
child's `disabled` column equals `_config_seed_materializes` for every config
(`{"broken": True, "conical": False}`). On the real 1385-config tree, five random rows also agree
(above).

## Tests

```powershell
$env:PYTHONPATH="C:\Users\hunte\Hrns\hornfab-build-lane"
python -m pytest tests/test_gui_seed_check_async.py -p no:cacheprovider -o addopts="" -q
# .... [100%]
# 4 passed in 3.09s
```

```
$files = Get-ChildItem tests/test_gui*.py
python -m pytest @files -m "not slow and not gpu and not crosscheck and not native" `
  -p no:cacheprovider -o addopts="" -ra --junitxml=...
# exit=0 elapsed_s=109.3
# =============== 684 passed, 36 deselected in 108.26s (0:01:48) ===============
# junit tests=684 failures=0 errors=0 skipped=0
```

`node --check` on the edited `app.js` (copied to `.mjs`): `exit=0`.
`python -m compileall -q data.py seed_check.py server.py`: `exit=0`.

The 36 deselected are the `native` category (real mesher/CAD preview modules, e.g.
`test_gui_sandbox_explore.py`, which calls `list_configs(ROOT)` synchronously). No test was skipped,
deleted, weakened or loosened; existing `tests/test_gui*.py` are unchanged.

## Browser sweep (Microsoft Edge headless, real browser, driven over CDP)

`sweep.mjs` (kept beside this README, no npm packages) navigated every page except Explorer at
1440×900 and 390×844, light and dark, waited for real content (`.skeleton` gone, 60 s ceiling),
recorded console errors, failed requests, HTTP ≥ 400, `scrollWidth > innerWidth` and blank views,
and captured 92 screenshots (`shots/<page>_<theme>_<width>.png`; 9.0 MB).

Global result: **92/92 pages painted real content; 0 sideways scroll; 0 blank areas; 0 failed
requests; 0 navigation errors; console errors: one 404 resource on `run_detail`** (`GET /api/mesh/
20261119T090559Z-screen-9b8767/9b5428e6dec8` → 404, the stored design has no mesh; the page shows its
own fallback). Theme check: light `rgb(244, 246, 247)`, dark `rgb(14, 20, 24)`, `prefersDark`
true/false as emulated.

| page | 1440 light | 1440 dark | 390 light | 390 dark |
|---|---|---|---|---|
| home | ok | ok | ok | ok |
| overview | ok | ok | ok | ok |
| status | ok | ok | ok | ok |
| runs | ok | ok | ok | ok |
| run_detail | console,http4xx | console,http4xx | console,http4xx | console,http4xx |
| campaigns | ok | ok | ok | ok |
| elites | ok | ok | ok | ok |
| compare | ok | ok | ok | ok |
| analysis | ok | ok | ok | ok |
| briefs | ok | ok | ok | ok |
| typologies | ok | ok | ok | ok |
| typology_sandbox | ok | ok | ok | ok |
| launch | ok | ok | ok | ok |
| compose | ok | ok | ok | ok |
| studies | ok | ok | ok | ok |
| method_board | ok | ok | ok | ok |
| hw_overview | ok | ok | ok | ok |
| hw_quick | ok | ok | ok | ok |
| hw_new | ok | ok | ok | ok |
| hw_screens | ok | ok | ok | ok |
| hw_cases | ok | ok | ok | ok |
| hw_readiness | ok | ok | ok | ok |
| glossary | ok | ok | ok | ok |

"ok" = real content, no console error, no failed request, no sideways scroll, no blank area.

`shots/checking_shapes_launch_light_1440.png` and `shots/checking_shapes_typologies_light_1440.png`
are the same sweep script run while the child check was in flight: the pages show
`Checking shapes: 1385 saved configs — names are shown now; the disabled marks fill in when the check
finishes.` (launch) / `62 saved configs` (typologies, catalog rows) while the rest of each page is
already usable.

## Findings and objections

1. **Residual listing latency (open question).** `GET /api/configs` / `GET /api/typologies` still
   spend 7–15 s in-process parsing 1385 YAML files and serialising 5.3 MB, so the *names* appear after
   that wait (15–35 s measured on a cold FS under load). The freeze is gone (no gate, no other page
   blocked), but "names at once" is only true relative to the old >90 s. A persistent metadata index
   keyed by the same `(path, mtime_ns, size)` stamps would remove it; that is a separate change and
   was not made here.
2. **Pre-existing page race, reported not edited** (app.js, not required by this fix): `viewBriefs`
   lacks the `ROOT !== currentRoot()` guard its neighbours have. With a slow `/api/configs`, a theme
   toggle re-routes the SPA and the pending continuation then does
   `listEl.innerHTML` on a detached element:
   `TypeError: Cannot set properties of null (setting 'innerHTML') at renderBriefTiles`.
   One-line hunk for the owner of that area:
   ```js
   // viewBriefs(), right after the `try { [briefs, configs] = await Promise.all([...]) } catch ...`
   if (ROOT !== currentRoot()) return;   // navigated/re-rendered while the listing loaded
   ```
   The final sweep does not reproduce it (no theme flip mid-fetch in the driver).
3. **Optional `_cross_row_min_distance` (grid.py) — NOT changed.** `grid.py` is hashed into
   `implementation_digest()` for the rows families (`cd_backbone_rows_family._sources()` includes
   `Path(grid.__file__)`), so any edit moves saved-horn digests/replay allowlists. The plan's
   condition "only if no `implementation_digest()` moves" is therefore false; left as is.
4. `run_detail`'s `/api/mesh/...` 404 is missing stored data for that run (the page falls back), not a
   regression.

## Files in this folder

* `README.md` — this file.
* `sweep.mjs` — the CDP sweep driver (Node ≥ 22, no packages).
* `results.json` — 92 rows of the final sweep (per page/theme/width: readiness, console errors,
  failed requests, HTTP ≥ 400, sideways, blank, metrics, screenshot path).
* `results_checking_state.json` — the two-row probe taken while the check was still running.
* `shots/` — 92 sweep screenshots + 2 "checking shapes" screenshots.
