# WP2 — Multi-parent infrastructure (plan tickets T2, T5, T6). CPU only, no git, no GPU.

**Read first:**
- `docs/plan/DIRECTIONAL_SCULPT_PROGRAM_PLAN_2026-11-29.md` §2 (parents P1–P6; tickets T2/T5/T6);
- `docs/research/typologies/rx_freestanding_2026-11-28/06_ORCHESTRATOR_RUNBOOK.md` §2–§3;
- `docs/handoffs/directional_sculpt_2026-11-29/02_WORK_PACKAGES.md` (rules, file ownership).

**Goal.** Today every lane tool is pinned to the parent E6_replay. Make the throat-bank builder, the hash-pinned runner, the queue tool, the gates and the next-wave proposer work for any directional-sculpt v2/v3 parent with its OWN control. E6 behaviour must stay byte-identical.

## Tasks
1. **`tools/geometry/directional_sculpt_throat_bank.py` (T2).** `load_parent` must accept a parent case from the v2 bank (`examples/typologies/directional_sculpt_v2_2026-11-28/bank.yaml`, resolved through `tools/geometry/directional_sculpt_v2.resolve_case`) as well as the v3 bank.
   - Write `control: <parent id>` into case.json instead of the hard-coded `"E6_replay"`.
   - Keep the parent-grid equality check against the saved `rows.npz`.
   - Test: an all-null variant reproduces each parent's saved mesh SHA for **E6_replay, RX10c, RX28_E6** (the v2/v3 banks under `runs/`; skip if absent).
2. **`tools/geometry/solve_directional_vneck_screen.py` (T5).** Parameterize `admission` and `main` by `control_dir` and `control_sha`, defaulting to today's E6 constants.
   - Read r0 and the source cap from the control's case.json, not from constants.
   - The relief and photo wrappers keep working unchanged. Verify with `--check` on one relief and one photo case; the output must be identical to before.
3. **`solve_directional_bank.py`, `directional_wave_queue.py`.**
   - Add `--control-dir` / `--control-sha`. Default: E6.
   - Still refuse to re-solve the control itself, unless `--baseline` is given. That flag is the ONE allowed way to solve a new parent's own baseline. It writes to `runs/<bank>_baseline/`.
4. **`tools/analysis/directional_wave_gate.py` (T6).** Add `--parent-screen RESULT_JSON` and `--parent-sweep CASE_DIR` (defaults: today's E6 paths). The `TH` dict must stay byte-identical; a test locks it.
5. **`directional_wave_next.py`.** Group the ranking by parent; `--parent` selects which parent's incumbent to step.
6. **Parent baseline bank.** Create `examples/typologies/directional_parents_2026-11-29/parents.yaml`, listing P5 RX10c and P6 RX28_E6 (and P1 E6 for reference).
   - Build their baseline screen meshes into `runs/directional_parents_2026-11-29/`. Use the lane mesh route (verify mode, f_max 8 kHz, EPW 6, throat 0.5) and record the full SHA.
   - Write the night `runs/nights/ds_parent_baselines_<date>.yaml` with `directional_wave_queue` (screen + `--baseline`).
   - Also build their L3 ladder rungs and write a sweep night. **Do not launch either night**; hand both to the orchestrator.
   - **Caveat:** a P6 RX28-size parent has r0 12.7. The Home-700 brief's driver is 18 mm, so the shared admission must refuse it with a clear message. Then record "P6 needs an RX28/1-inch brief: owner decision" in your report instead of forcing it.

## Deliverables
- the files listed under WP2 in `02_WORK_PACKAGES.md`;
- `tests/test_directional_multiparent.py` (all-null parent reproduction, control-aware admission, gate defaults unchanged, the `--baseline` path);
- the two night YAML paths;
- a report.

## Tests to run
The commit plan's set T, plus `tests/test_directional_multiparent.py`.
