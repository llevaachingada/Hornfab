# Fixed-horn preview - isolated UI receipt (2026-12-14)

Durable receipt for the read-only fixed-horn preview that was live-checked on 2026-12-14. This is
the UI half of the fixed-preview release evidence; the control counts (legacy flush 438 panel
placements / 1,752 pairs / mouth 211.24 mm) live in
[`../fixed_preview_controls_2026-12-14/`](../fixed_preview_controls_2026-12-14/README.md).

## Method

- Server: canonical checkout, isolated port **8799**, PID **23004** (same process as the discovery receipt)
  (`python -c "from hornlab_search.gui.server import main; ... ['--port','8799','--no-browser','--root','.']"`).
  The owner's server on 8765 (PID 10592) was never touched or restarted.
- Browser: Edge (headless) through Playwright; **real HTTP, no route interception**.
- Deep link: `#/hw/new?design=cc2df68522be&run=20261212T181331Z-screen-fe7b79&step=4` with
  `examples/systems/two_way_80x50_700_research.yaml`.
- Spec bytes: `examples/systems/two_way_80x50_700_research.yaml` sha256 `afd1c199…` (the HEAD copy
  differs only in four comment lines; the parsed spec is identical).
- The start-button wait is 240 s: a cold run index can exceed two minutes on this machine. The
  assertion is unchanged (it must become visible; no reload), only the patience.
- Each viewport clicked the preview, read 19 drivers, requested one unknown design, and cancelled a
  deferred preview. All API responses and every POST were recorded.

## Result (measured)

| width | drivers | preview POSTs | `/api/jobs` POSTs | other POSTs | unknown design | cancel aborts | overflow | page errors |
|---|---|---|---|---|---|---|---|---|
| 390 | 19 | 3 | **0** | `/api/hw/fixed-asset` (read-only lookup) | HTTP 400 | yes | none | none |
| 768 | 19 | 3 | **0** | `/api/hw/fixed-asset` (read-only lookup) | HTTP 400 | yes | none | none |
| 1440 | 19 | 3 | **0** | `/api/hw/fixed-asset` (read-only lookup) | HTTP 400 | yes | none | none |

`summary.json` is the harness output verbatim (taken at the discovery-slice UI bytes
`hw_new.js` `a6cfc51e...`, 2026-12-14 14:45); `live-*.png` are the full-page screenshots;
`live_check.cjs` is the exact script (its Playwright import path is machine-local).

## What this establishes

The preview route on a freshly started server from the current bytes returns the real evaluator's
19-driver result, refuses an unknown design with 400, aborts on cancel, and **never posts a job or
writes anything**. The page has no horizontal overflow and no JS errors at all three widths.

## What it does not establish

- **No activation of the owner's live server.** PID 10592 started 2026-12-13 18:59, before the
  routes existed, and returns 404 on `/api/hw/fixed-preview` until it is restarted. Restarting is a
  separate owner decision; no live restart was performed.
- No acoustic result, ranking, installed-use authorization or buildable-pose claim. Screen-only
  numbers; support/excursion remain UNPROVEN.
- The focused regression (`526 passed, 3 skipped` with `HORNLAB_REQUIRE_CAPABILITIES=1` at the final
  slice bytes) is recorded in the discovery handback, not here.
