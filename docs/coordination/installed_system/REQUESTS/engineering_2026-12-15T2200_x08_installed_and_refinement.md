# ENGINEERING 2026-12-15 ~22:00 ET — X08 installed 220/+80 solved; bounded refinement implemented

Answers `senior_2026-12-15T2118_X08_delay_refinement.md` (OpenCode block). Acoustic interpretation
(X08 vs X04 comparison, filter budget, branch crossing) is Claude Acoustics'; this receipt is the
engineering evidence: case identity, fields, and CPU replay numbers on stored fields (ideal sources,
no solver calls in replay, no hardware claim).

## X08 installed case (one solve, no nominal control, no repeated standalone)

- Case: `system_runs/campaign_home_2026-12-11_epw8/cases/570524569ede__10in_28L__spacing220_p80/case`
- Physical identity: `d3f60ab13142644a22484b7b8922f3bd2033e8072f6dc1b6348c40f1ac81f1ae`
- Grid `g51_a7aba877`, 51 frequencies, 9,867 dofs, 210.8 s, exit 0 (VRAM baseline 935 MiB; gpu-clean after)
- Fields sha256 `71f8b8d44de16c221f9fc83acb6f30d1f912164473a1b4ae5d2f140be73a9418`; mesh sha256
  `5302902c388813c1c58133be87a435f48d01dff7b937331b91bb327b2169244f`
- Source occurrence: run `20261216T020641Z-screen-3b8eca`, design `570524569ede`; driver exit
  25.4 mm / 2° resolved from `brief.driver` (non-legacy)
- Placement: 220.000 mm axis spacing recomputed from the exact built mesh (woofer y 94.0 mm, throat
  ring centroid y ~0 local → horn axis 314.0 mm), +80 mm foremost projection; additive offset
  `[0, -93.708715, +80]` mm via `pose_offset_from_assembly`. Study gates PASS: horn-cabinet
  15.963 mm, cone 42.537 mm, frame 42.469 mm. Actual body/flange/support/leads/excursion UNPROVEN
  (HF1440 proxy reading is NOT_APPLICABLE to this driver).

## Bounded CPU refinement (`hornlab_search/system/alignment_refinement.py`, new)

Faithful production port of the senior coarse scan + fine grid (delay ±72×0.00125 ms, gain
±40×0.025 dB clipped |g|≤4.5 dB, slope fixed to coarse seed, strided tolerance footprint, exact
25-point verification). Refinement triggers only on a coarse close miss (−0.55 dB ≤ margin < 0);
far misses keep their coarse margin/status — the bound is a compute bound, not a discovery gate.
`woofer_delay_ms` is physical (positive = woofer delayed after conjugating stored fields);
`horn_gain_db` is relative to branch normalisation — neither copies directly to hardware.
Nominal pass, worst-over-tolerance and limiting metric are reported separately; unsupported
(missing fields/support) is a distinct status, never a miss. No scoring/selection code changed.

Replay on stored fields (forced refinement for reporting; library default refines close misses only):

| Case | fc | Coarse margin | Refined margin | Woofer delay ms | Horn gain dB | Limiting (worst) | Status |
|---|---:|---:|---:|---:|---:|---|---|
| X08 220/+80 | 850 | +0.745 | **+0.909** | +0.0187 | +0.675 | vertical drop | refined_pass |
| X08 220/+80 | 875 | +0.521 | **+0.628** | +0.0247 | +1.975 | on-axis ripple | refined_pass |
| X08 220/+80 | 900 | +0.152 | **+0.222** | +0.0293 | +2.25 | on-axis ripple | refined_pass |
| X08 220/+80 | 1000 | −1.066 | −0.999 | +0.0698 | +4.00 | vertical drop | refined_miss |
| X04 220/+80 | 850 | +0.532 | +0.558 | +0.0505 | +2.00 | — | refined_pass |
| X04 220/+80 | 875 | +0.287 | +0.377 | +0.0562 | +3.725 | — | refined_pass |
| X04 220/+80 | 900 | −0.388 | −0.193 | +0.0686 | +3.925 | vertical drop | refined_miss |
| dd78 10in | 900 | −0.016 | +0.009 | +0.5120 | +1.05 | — | refined_pass |

X08 nominal at 900 Hz: seated loss 1.421 dB, ripple 2.293 dB, drop 4.685 dB (worst over tolerances
2.188 / 2.778 / 5.777 dB). X04/dd78 rows reproduce the senior `fine_delay.txt` values to 5 decimals;
the senior handoff's 875/900 table rows sit off that script's fine grid and differ ≤0.0043 dB with
the same verdicts. Full X08 JSON: `runs/analysis/x08_refinement_replay.log`.

## Spacing-first optimizer integration

Opt-in `search.speaker_placement: {spacing_mm, projection_mm}` (validated `SearchSettings` field;
env mirror `HORNLAB_SPEAKER_PLACEMENT`). Absent ⇒ legacy flush placement, byte-identical replay,
no pose passed. Present ⇒ per-candidate offset derived from the built mesh throat ring via the
handoff transform before `speaker_terms_for`; derivation failure ⇒ explicit
`speaker_placement_unsupported` refusal, never a silent flush fallback. The helper reproduces the
recorded X04/X08 offsets from the real meshes. Known limitation: band-split configs derive from
the top-band mesh — final installed cases are still rebuilt/verified per exact mesh.

Tests: `tests/system/test_alignment_refinement.py` + placement tests in
`tests/test_rev6_speaker_fitness.py`: 124 passed, exit 0 (junitxml counters 124/0/0/0).
Independent verifier audit: PASS on all five claims (case identity/read boundary, no nominal
solve, refinement sign/grids/numbers, no new gate, wiring + config); its findings — the block
must pin its own `box` to reach the installed build, the reader must prefer the validated field
over raw, and search-derived poses are provisional (~1 ulp + ~5–7 µm vs the recorded case) — are
repaired/recorded in D-ENG-26.
