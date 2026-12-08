# HW Directivity first paint: study-row cache, shared BL parse, parallel fetches (2026-12-03)

Branch `hornfab-all-2026-11-18`, code at `39f24fde`, this evidence folder committed at `f030e24d`.
No GPU job, no BEM solve, no mesh build, no display, data or contract change.

## What was slow

`hornlab_search/gui/data_hw_assembly.py` cached full study reports in a 2-entry LRU
(`STUDY_CACHE_LIMIT = 2`) while the store holds eight 3-4 MB `crossover_study_*` reports, so every
`_study_reports()` call (and every `/api/hw/steps`) re-parsed all eight. `data_hw_calibration.py`
and `data_hw_dsp.py` each re-read the same BL result the case/basis endpoints had already parsed.
On the client, `viewHwCase` awaited the case payload before starting the workflow ladder, and
`drawPolars` awaited each polar cut's `/api/hw/basis` one at a time.

## What changed

- `data_hw_assembly.py`: new `_study_row()` caches the derived summary row per file stamp
  (`_STUDY_ROW_CACHE`, 256 tiny rows); `_study_reports()` builds from those rows. The full-report
  cache stays at 2 so memory is not traded for speed.
- `data_hw_calibration.py`, `data_hw_dsp.py`: BL result reads go through the existing
  `HW._cached(("res", ...))` stamp cache instead of parsing again.
- `static/hw.js`: case and workflow requests start together; all polar cuts are fetched with
  `Promise.all` instead of a serial `for ... of await`.

## Measurements

In-process, `ev_mesh_refine_dense/20261120T151300Z-dense_49-40968-168d31ad` (49 frequencies,
2 polar cuts), same interpreter:

| call | before | after (warm) |
|---|---|---|
| `_study_reports(store)` | 0.809 s | 0.003 s |
| `hw_case_steps(...)` | 1.1-2.0 s | 0.10 s |

Browser, Directivity tab, four SVG panels: 5.5-6.1 s before; 1.15 s warm after, 3.15 s on the
first request of a freshly started server (module imports). The handoff's ~25 s was not reproduced
on this machine; the defect class it describes (repeated 3-4 MB parses plus serial requests) is what
was fixed.

## Browser matrix

`browser_report.json` is the verbatim output of
`tools/gui/browser_check.py` run with the system Python 3.13 that has Playwright, against a
temporary server on 8799:

```
5 routes x 3 widths (1440, 768, 390) x 2 themes (light, dark) = 30 combinations
routes: /#/hw, /#/hw/cases, /#/hw/case/<dense_49>?tab=polars,
        /#/hw/case/<dense_49>?tab=response, /#/hw/readiness
```

Result: **30/30 ok, 0 failing combinations, 0 console errors, no horizontal scroll**
(`scrollWidth == clientWidth` at every width), no stretched charts, reload restores the hash. Both
case tabs draw four SVG panels at 1440, 768 and 390.

Committed frames are six light-theme views (1440 unless named): `hw__1440__light.jpg`,
`hw_cases__1440__light.jpg`, `..._tab-polars__1440__light.jpg`,
`..._tab-polars__390__light.jpg`, `..._tab-response__1440__light.jpg`,
`hw_readiness__1440__light.jpg`. They were re-encoded from the captured PNGs (max width 1100,
JPEG q85) and the other 24 captures were pruned to keep the repository lean; the report still names
the original PNGs, which is why its `screenshot` fields do not match every committed file.

## Harness correction found while validating

`browser_check.py` waited for `networkidle` on every navigation. The shell polls
`/api/status`, `/api/runs` and `/api/lanes` on a timer (measured: requests in flight continuously for
140 s), so `networkidle` can never settle on a live page: the first home load waited 126.5 s, while
`domcontentloaded` was 0.3 s and `#view-root *` painted in 47 ms once warm. The tool now defaults to
`--wait-until domcontentloaded` (selector + settle still prove the paint) and keeps `networkidle` as
an explicit option. Its screenshot filename also included `?tab=` now; previously the polars and
response tabs of one case shared a filename and the later capture overwrote the earlier one.

## Validation

- `pytest tests/system -k "gui_hw or calibration or crossover_metrics" -n 4 --dist loadscope`:
  336 passed, 0 failed, 0 skipped (`runs/junit/hw_directivity_fix_system.xml`).
- `node tests/gui_hw_lifecycle.mjs`: `hw GUI lifecycle ok`.
- Full standard suite (`tools/agent/test_runner.py --full`, 6 workers, caps pinned):
  7096 cases, 62 failed/errored, 39 skipped, wall 605.5 s
  (`runs/junit/hw_directivity_fix_full.xml`). Against `runs/junit/final_2026-12-02.xml`
  (6928 / 73 / 39): **0 new failing ids, 11 resolved**, common 62. All 62 are the known optional
  BoTorch/`gpytorch` capability gap and the pre-existing id set; `test_gui_hw*`, `test_calibration*`
  and `test_crossover*` are clean.
- Browser matrix above: 30/30.

## Honest limitations

- The 25 s figure in the handoff is not reproduced; the measured improvement is 5.5-6.1 s to 1.15 s
  warm on this machine and store.
- The first request of a fresh server still costs ~3 s (module import), unchanged by design.
- No behavioural assertion was added for the caching itself; the lifecycle harness and the 336
  focused tests cover the payloads, and the full-suite ids are unchanged.
