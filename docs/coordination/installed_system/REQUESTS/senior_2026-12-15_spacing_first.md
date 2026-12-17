# Start from vertical spacing · owner direction and implementation handoff · 15 December 2026

For OpenCode Engineering, Claude Acoustics and Components. This supplements the existing readiness work and [owner rule](../../../../AGENTS.md#owner-amendment-2026-12-15-start-with-vertical-driver-spacing). Reviewed at `60726356` plus concurrent working changes. Engineering owns integration, decisions, Git and the single queue. No scheduler or score changes were made by this review.

## What has been established

The historical control fixes the horn rim 20 mm above the top and its foremost surface flush. `hornlab_search/search/evaluate.py` calls `speaker_terms_for` without a pose. Its default is None. The freestanding grid in `system/placement/frontier.py` and the installed pose path already support overhang. The missing step is selecting and passing a placement for each actual search geometry. Preserve legacy replay. Do not build another collision engine.

On the R6 `10in_28L` box (300 × 470 × 320 mm, 29.74 L, 10PR320), the woofer is already 141 mm below the top with 10.5 mm frame land. X04's nominal spacing is 321.92 mm. At **220 mm vertical spacing** its axis sits 79 mm above the top and its lower edge reaches 82 mm below it. It fits without a pocket or a woofer move. The upper limit of 120 mm forward used below is a test window only.

| X04 foremost point ahead of baffle | Horn to box | Nearest horn ahead of baffle inside frame / cone discs | CPU build identity prefix |
|---|---:|---:|---|
| 70 mm | 7.90 mm | skipped, below 10 mm study clearance | none |
| 75 mm | 10.21 mm | 35.64 / 37.44 mm | geometry only |
| 80 mm | 12.58 mm | 40.64 / 42.44 mm | c6d73748ee20 |
| 100 mm | 22.42 mm | 60.64 / 62.44 mm | ac5e02bcc870 |
| 120 mm | 31.81 mm | 80.64 / 82.44 mm | 261075738e46 |

All three assembled meshes have throat y = 314 and cone y = 94 mm, full g51_a7aba877, EPW 8/6. Source `20261215T050239Z-screen-5b5995/40a696512195`, 25.4 mm exit, 2°. CPU builds only. The R1-style study checks use a 10 mm box gap, 30 mm forward zone over radii 130.5 / 117.10 mm and 25 mm body gap. These are explicit study allowances, not universal defaults. The 90 × 48 mm centered driver proxy leaves 34 mm above the top. The actual body, flange, support, fasteners, leads and excursion remain unverified. Preserve this distinction even when the installed builder returns PASS.

**Why test this first.** On stored 51-frequency coupled BEM fields for the same 7432 horn and 12-inch box, moving from 368 to 265 mm spacing and 80 mm forward changed robust margin at 900 Hz from −2.83 to −0.24 dB, and at 1 kHz from −5.23 to −2.08 dB. Both variables changed. This supports a pose experiment, without isolating spacing or predicting a 220 mm pass. On the flush R6 dd78 control, finer DSP sampling found +0.12 dB at 800 Hz, −0.76 at 900 and −1.94 at 1000. Replays cross-checked against the existing 25-point evaluator. These are simulated margins with fitted filters, not measurements or evidence about a specific compression driver.

At 220 mm, 900–1000 Hz corresponds to 0.58–0.64 wavelengths at 343 m/s. At ±20° the vertical path term alone is about 75 mm. Two equal, in-phase point sources would lose about 1.8–2.2 dB there. A delay compensates relative arrival time on one axis. Angle-dependent path differences, horn directivity, diffraction and reflections remain. See [Smith, Keele and Eargle, section 4](https://www.pispeakers.com/AES_v31_n6_p408.pdf#page=5) and [PURIFI on acoustic centers and lobing](https://purifi-audio.com/blog/tech-notes-1/time-phase-alignment-acoustic-center-lobing-etc-14). The owner chose 220 for this comparison. There is no single distance prescribed by crossover alone.

## OpenCode Engineering · high reasoning for integration, GPT-5.4-mini medium for the bounded implementation

```text
Work in the canonical checkout. Follow AGENTS.md and the current Engineering notepad. Record the owner amendment in DECISIONS.md and link this request in ENGINEERING.md. Preserve the active queue and frozen configs. Use one implementation writer. Do not create a second controller.

1. Reuse the freestanding pose evaluator and verified session. For each new installed trial declare the target spacing, chosen woofer and box, allowed forward travel and real clearances. Derive the horn transform from the exact installed mesh. In the centered R6 coordinate system, in mm
    horn_axis_y = woofer_axis_y + target_spacing
    translate_y = horn_axis_y - horn_local_axis_y
    translate_z = requested_foremost_projection - max(local_z)
   The horn axis comes from the throat, never the mouth midpoint. For a centered X04 at +80 the additive pose is approximately (0, -101.9196815324, 80). Compute with full precision. Reuse speaker_solve.pose_offset_from_assembly on the verified absolute pose. Never copy the old -103 across designs.
2. At fixed spacing evaluate the permitted fore–aft positions before changing height. Keep all legal z candidates. Reuse F1–F4, driver and support checks, assembly_pose and installed_session.select_assembly. Refine boundaries or extend the trial window within real travel limits before claiming infeasibility. A sparse grid miss is insufficient. Log the limiting part and margin. If all positions physically fail, increase separation minimally and repeat. If evidence is incomplete, return UNPROVEN. An acoustic miss calls for a different horn, z or crossover, with spacing held. Do not silently relax the spacing or revert to flush.
3. Wire opt-in freestanding selection through search/evaluate.py into speaker_terms_for before cache lookup. Use the existing verified pose and physical identity path. Keep actual pose, mesh, source, declared search inputs and observation frame traceable. Distinguish absolute translation from the additive offset. Keep legacy jobs and cache keys intact. Reject illegal or unresolved selections before any solve. One explicit projection per optimizer run is sufficient initially. Compare extra projections as matched cases, without multiplying every optimizer evaluation.
4. Test X04 220/+80 and +100 for exact axes, different physical identities and unchanged reference frame. Test one short horn at 220/+80 for different offsets but identical spacing. Confirm that overlap survives and real interference refuses. With only +65/+70 allowed the CPU example first fits at 223 mm on a 1 mm grid. Restore +80 and confirm 220 wins. Preserve default flush replay and refusal when support is unknown. Run focused CPU tests only.
5. Check for existing receipts before adding new work. Rebuild under canonical case storage and verify hashes and geometry. Use the current authorized serial queue and GPU lock, without interrupting 10C. First propose X04 220/+80 and +120 as endpoints, then the best shorter candidate at the same spacing and matched z. Use +100 only if it resolves a real uncertainty. Estimate ~8 minutes per full g51 case from R1/R6, ~24 minutes for three, plus standalone screens. Record pending approval separately from queued jobs. No new GPU allocation is granted here.
```

## Claude Acoustics · Opus high, CPU only

```text
Use the current ACOUSTICS.md, decision record and this request. Keep the reference axis fixed within each comparison and confirm the same listening directions across horns. Reuse the existing robust evaluation. For each newly solved pose compare identical filters then equal-budget refits at 900 and 1000 Hz, with 800/850 as diagnostics only where supported. Show signed vertical plots, lobe tilt, worst angle/frequency and gate headroom across the 25 gain/delay perturbations. The limits are 3 dB seated cancellation, 3 dB axis ripple and 6 dB vertical drop within ±20°. Check actual branch levels and acoustic crossover. Reuse fields for DSP only. A new pose needs new coupled fields.

Compare these shorter horns at 220 and +80 before adding new families. First price V24 versus X04 as a controlled change. Check 886f as the compact challenger and 77e5 as backup from existing scaled evidence. Use the existing loading, both-plane constancy, off-axis and 12.7/16 kHz checks. Keep size and RMS as tradeoffs. No equivalence claim before comparable native and installed evidence. Defer new asymmetric variants until the short symmetric comparison shows what remains binding. If testing existing R4, hold the throat axis fixed and use the actual signed lower extent. Return one preferred short challenger and the specific unresolved risk to Engineering through REQUESTS/.
```

## Components · GPT-5.4-mini medium, existing evidence only

```text
Use COMPONENTS.md and the existing measurement ledger. Return only the missing fit and operating evidence for the preferred 25.4 mm driver at 900–1000 Hz. The horn axis is 79 mm above the cabinet. Check body, flange, studs, insertion depth, lead and mounting clearance at +80 and +120. Flag missing excursion and support data. Distinguish physical collision, a study allowance and unknowns. State the published crossover/slope and output limitations. Do not infer safe low-band output from an ideal exit, change the catalog or start another acquisition effort.
```

## Compact evidence and exact inputs

| Candidate | Outer W × H × D, mm | Box gap at +80 | Evidence |
|---|---|---:|---|
| X04 40a696512195 | 509 × 322 × 214 | 12.58 | Native reference. 16 kHz about 62 × 41° |
| V24 a5899559eecb | 509 × 295 × 214 | 17.74 | X04 with only g_a_v_deg set to 24. Geometry only |
| L185 2db1752163d6 | 453 × 286 × 188 | 24.50 | Existing X06_compact_L185.yaml. Geometry only |
| 886fc1c00099 | 356 × 254 × 222 | 15.14 | 20261209T230747Z-screen-cc188d, similarity only |
| 77e522f80809 | 363 × 258 × 211 | 16.58 | 20261210T134650Z-screen-09bdbf, similarity only |

The solved X06_kv3_ah42 is a different 560 × 322 mm horn. X05 at 309 mm raises loading but has H/V RMS 5.33/5.88° versus X04 2.46/3.97° through 12.7 kHz. Do not label either the compact L185.

Compared 244 shorter rows from the existing 1-inch similarity frontier. Among 129 unique designs matching or exceeding X04's normalized resistance at 900 Hz, none matched all four angle-error and RMS terms simultaneously. This is a comparison, not a new gate. Replayed 886f at 25.4/36 linear scale through 11.34 kHz equivalent. H/V means 79.46/51.98°, RMS 4.44/4.14°, normalized resistance 0.210/0.584 at 900/1200 Hz versus X04 0.209/0.418. For native trials regenerate the wall, lip, flange and driver with real manufacturing dimensions. A scaled preview is not a production mesh. Shorter mouths alone do not ensure fit. The deeper 10d3504fa3bd reaches 220 at +123, despite needing 222 within the initial +120 window.

Local CPU receipts under `runs/analysis/senior_alignment_2026-12-15/` are ignored by Git. Use `spacing_first.py` and `spacing_first.json` for the bounded geometry example, `fixed220.py`, `more.py` and `validate.txt` for the seven build checks, `compact.py` and `V24_220/V24.yaml` for the small variants, `match.py` and `alternatives.csv` for archive provenance, `dsp_replay.py` and `crosscheck.py` for prior margins, and `220.png` and `sections.png` for the sections. Existing source configs are in `docs/evidence/crowex_1in_loading_2026-12-14/configs/`. No second plan, score or queue is needed.
