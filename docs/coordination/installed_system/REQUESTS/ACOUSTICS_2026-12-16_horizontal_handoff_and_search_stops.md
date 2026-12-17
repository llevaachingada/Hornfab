# Horizontal handoff target, and searches that stop at the seed

From: Acoustics. 16 December 2026, 02:38 ET. Supersedes the 01:13 addendum in `ACOUSTICS_2026-12-16T0053_owner_run_batch_p70_and_hourglass.md`.

1. **GPU:** the owner-authorised horn CMA `runs/pinched_cma_2026-12-16/` is running. To use the GPU, create `PAUSE` there and wait for the current chunk (up to about 40 min); remove it when finished.
2. **FAV-011 search did not run.** `spk_fav011_opt_2026-12-16` exited 0 after 1 evaluation, best 1000, 0 valid of 60 (`runs/20261216T063730Z-screen-29ce71`). Same symptom as the live48 searches: an ineligible seed. Ask: make the angle gate report-only while searching (owner, 15 Dec 23:34), and exit non-zero when a search has no valid row.
3. **Owner decision 02:04:** horizontal must be free to widen below about 1.2-1.5 kHz. `home_w1_12k7_v1` and `speaker_v1` (through `home_w1_v1`) measure H from 900 Hz (`metrics/home_measurement.py:140`). Ask: add a registered fitness with the H onset at 1500 Hz. Reference implementation: `docs/evidence/reference_speaker_2026-12-14/scripts/handoff_cma.py`. Evidence: record A6.
4. **GUI:** the beamwidth graph's shaded H corridor should start at the brief's first H anchor. Its last x-axis label also prints as an unrounded number over "12k".
5. **36 mm guard:** `sculpted_rosse_family.py:65` refuses any exit but 18 mm radius. Ask: allow 12.7 mm, so 1-inch pinched horns can be searched at true size (record A7).
