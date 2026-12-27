# Acoustic fields GUI integration handoff — 2026-11-29

> **Finished, kept as history.** Status checked 2026-12-26: [register](../handoffs/README.md).

## Implemented in the shared checkout (not committed)

- Main GUI navigation: Acoustic fields; searchable, paginated archive picker, store/tier filters, collapsible archive pane and full viewport link.
- Main-server routes: /api/acoustic-fields/catalog, /api/acoustic-fields/<trace-id>/{meta,surface,field}; /acoustic-field-view?trace=... serves existing V3 viewer adapted to same-origin routes. No manually started second viewer required.
- Surface first on archive selection, using original pressure nodes without potential evaluation.
- Persistent CPU worker, launched lazily through FieldBridge. One potential calculation at a time, two loaded viewer objects, memory/disk field cache, localhost ephemeral port and random private token, parent pipe EOF shutdown. Main GUI never imports the numerical evaluator or solves in-process. Surface and metadata endpoints are separate from the field semaphore.
- Quarter-symmetry canonicalization: reflect into first quadrant, positive normal offset, reverse lateral rows/section if necessary. No angle interpolation. Only for even yz+xz traces. Other symmetries are not canonicalized.
- Portable mesh recovery uses exact archived suffix under configured runs tree; no bare design-hash search. Existing trace/mesh checks and response provenance remain mandatory.

## Owned integration files

- hornlab_search/gui/field_bridge.py
- hornlab_search/gui/field_worker.py
- hornlab_search/gui/field_symmetry.py
- hornlab_search/gui/static/acoustic-fields.html
- hornlab_search/gui/server.py (15 added lines)
- hornlab_search/gui/static/index.html (one navigation link)
- tests/test_gui_acoustic_fields.py
- tools/gui/check_acoustic_fields.py

Dependencies in shared checkout: tools/visualizations/acoustic_field_3d_v3.py and .html (other lane's V3 sweep), acoustic_field_3d.py, acoustic_field_clearance.py, acoustic_field_preview.py; corresponding research tests and docs. Include these in the same release; source checkout is required. Do not claim the feature works from a wheel lacking these files. Existing production port 8765 was not restarted. Integrated test GUI on 8770.

## Measured evidence

42 focused tests passed (GUI bridge, preview, V2, sweep and observation validation); 69 existing GUI/server/shell/empty-checkout tests passed. Browser smoke exercised navigation, search, original mesh surface, SPL, instantaneous animation, collapse and 180-degree slice; no page errors. Screenshot folder scratch/acoustic_field_preview_2026-11-28/integrated/.

Archived R-OSSE 031aef8567aa, 1849.28 Hz: 3572 valid samples at 61x61, saved polar parity 6.56e-6 dB. Integrated disk retrieval ~0.002–0.003 s, equivalent 180-degree request memory/symmetry ~0.000006 s backend time. Fresh worker metadata ~0.527 s on one measured run. Worker cleanup exit 0. These are cache/service measurements, not uncached BEM or browser frame rate. Earlier V2 cold CPU calculation 202 s under load; no new native evaluator benchmark.

## Remaining merge gates

- Parent integrator registers new docs and modules in INDEX/CODE_MAP (already edited by another lane); stage together with the V3 dependency and exact tests. Run release CI on final candidate. No git mutations by this lane.
- Design-detail links: app.js/data.py are actively modified by other lanes. Add link to /acoustic-fields.html?design=<hash> from selected design only after checking archived trace availability; archive picker already accepts this query.
- Source checkout packaging and missing archive error UX, worker shutdown on forced parent death, long request cancellation and queue fairness need additional stress tests. Current stop-preload stops requesting future frames; an active CPU evaluation can finish.
- Cold evaluator still slow; existing BEAT Python capability reports arbitrary-point field replay absent, although Julia internals implement evaluation. Benchmark a supported public replay API or CPU OpenCL with the pinned forks, compare complex pressure and near-wall convergence before changing backend. Do not edit installed packages or interrupt live GPU jobs.
- Near-wall numerical accuracy, high-frequency grid convergence, exact archive recovery across all 2374 files and interactive handle stress tests not established. Catalog family/tier are hints, not exact solve identity. No full-suite claim.

## Reproduction

Normal GUI launch after coordinated restart: `.venv\Scripts\hornlab-search.exe gui --no-browser`. Click Acoustic fields. Current test URL: http://127.0.0.1:8770/acoustic-fields.html?design=031aef8567aa.

Live browser smoke (Python 3.13 with Playwright): `tools/gui/check_acoustic_fields.py --base http://127.0.0.1:8770 --out scratch/acoustic_field_preview_2026-11-28/integrated`. This can evaluate the CPU field if its cache is absent.

## Picker and preview refinement (2026-11-29, follow-up)

- Integrated default grid 31x31 (961 points, versus 3721 at 61x61); 21x21 draft plus 41/61/101/151 choices. Solver mesh untouched. Exact nested-grid cache reuse selects coincident complex pressure and validity samples from finer cached grids, with source key and original grid size retained. No interpolation across frequencies or unrelated grids. Real R-OSSE 31x31 preview used existing 61x61 cache in 3.96 ms (924 valid points). Uncached speed not benchmarked in this pass.
- field_catalog.py reads lightweight NPZ headers and joins archive-origin run path/design hash to run search.ndjson and config, refusing ambiguous scores. 2374 archives, 2368 score joins, 51 archives from favorite runs; ten active starred design hashes have no matching archived trace. Missing favorites explicitly listed; no substitute design selected. Full catalog cold ~22 s, scoped design lookup ~0.45 s. J ordering restricted to a single run; not a cross-brief rank.
- Picker shows run name, family, generator typology, J/objective version, brief, size, solved frequency range, exact hash, run-best and favorite-run status; filter/sort/search, run scope and source-run link. Run overview has Acoustic field (best) link, exact run+hash scope, automatic open only for unique matching trace. Real browser run winner 09584753785e in 20261128T190217Z-screen-1c2716 opened correctly, J 6.19, default grid 31. Missing trace shows explicit no-match state. Main app.js single targeted addition; other concurrent edits preserved. Initial camera fit deferred to viewport aspect measurement in integrated adapter.
- 44 focused tests passed. Test GUI 8770 restarted, main GUI 8765 untouched. Include field_catalog.py, updated bridge/worker/symmetry/picker/tests and targeted app.js/server.py changes in release integration. No git mutations, no GPU solves.

## Missing-trace backfill (owner approved 2026-11-29)

Added hornlab_search/gui/field_backfill.py, GUI job kind field-backfill, preview routing, missing-archive action and tests/test_field_backfill.py. CLI default preflight; --execute requires exclusive GPU lock with refuse policy. Exact original run/design/key, mesh and solve spec hashes, 18 original frequencies, symmetry, source and pinned solver/mesher versions checked for a8a92f1786f9. Uses saved mesh, solve_traced, compares all original complex H/V observations (max relative error <=1%, max dB deviation <=0.1 above -60 dB), packages trace and writes a separate NPZ with backfill provenance; original dataset rows and run files remain untouched. Single-source/single-mesh CUDA only; other types explicitly refused. No near-field validation implied by replay parity. New trace appears through archive file census, not retroactive mutation of the historical index.

Evidence: 30 targeted tests passed; real preflight passed for run 20261126T012130Z-screen-30b545 / a8a92f1786f9. Live preview and Chromium missing-data button busy refusal passed. GPU is occupied by dt_A_honly_s1_resume2, so actual replay NOT run or queued. Current test GUI 8770 restarted; production GUI untouched. Once the GPU lane is available, the owner can use Generate acoustic field data on the original link or the parent integrator can run .venv/Scripts/python.exe -m hornlab_search.gui.field_backfill --run 20261126T012130Z-screen-30b545 --design a8a92f1786f9 --execute. Full actual capture/publication/parity test remains required. No automatic bulk capture change made: parent integrator should implement policy for top three at completed run, favorites, and all verification solves, with deduplication and existing lane scheduling. Retain 5% deterministic sampling for ordinary candidates. Do not launch competing GPU jobs or retroactively rewrite records. Merge new module/tests and targeted jobs.py/server.py/picker changes with previous handoff.

## Trace coverage planner (follow-up)

New module hornlab_search/gui/field_capture_plan.py and tests/test_field_capture_plan.py. Default read-only plan: explicit requests first, active registry favorites (separate run/fidelity variants), all successful designs in selected completed verify runs, then unique top three by original J within selected completed screen runs. Optional --all-completed explicitly broadens scope. Strict finished status + finished_utc for automatic winner selection; stale finish timestamps on resumed running runs do not qualify. Deduplicate run/design pairs, not geometry across fidelity. Check archive origin and file availability, then existing exact backfill preflight. Optional --execute-limit N runs at most N eligible backfills sequentially and stops on failure; each existing backfill acquires exclusive GPU lock. No unattended queue mutation.

Actual plan saved to scratch/acoustic_field_capture_plan_2026-11-29.json. Requested a8a92f1786f9 plus FAV-001 through FAV-010 (FAV-001 screen + verify): 12 eligible, zero blocked. Selected rolled_pm5 run metadata currently status running despite old finish timestamp; explicit requested winner remains eligible but no automatic top-three inclusion until finished. 34 focused regression tests passed. GPU locked by directional sculpt ladder sweep (observed case e31); no replay launched. Run the bounded command below only when the GPU lane is free:

.venv/Scripts/python.exe -m hornlab_search.gui.field_capture_plan --request 20261126T012130Z-screen-30b545 a8a92f1786f9 --execute-limit 1

Parent integrator: automatic capture on future verified solves and top-three on run completion is not wired yet. Recommend traced capture at verification solve entry (honor original backend capability and cache-hit handling), bounded replay after finished status, and favorites on explicit action/next authorized GPU batch. Do not change shared cli/search files in this lane. Register planner and tests with previous field changes. No git mutations, no original run/index changes.
