# G3 Arm B (biradial) - resume read-out and the next box

Lane B, 2026-12-12. `biradial_home_fit` resumed in `rev6_queue1c` (`g3_biradial_resume`) and ended
early: **116 valid of 160 budget, stop reason `strict_draw_cap`**, 120 rows in the run, 1 invalid
geometry refusal, 48.1 s/candidate, GPU 2,814 s. Run `runs/20261211T162622Z-screen-d7304f` (the same
dir, 40 stored rows + 80 new).

## Why it stopped at 116 of 160

The resume was launched as `search --resume <run> --budget 160`, but the attempt cap comes from the
config: `search.max_attempts: 120`, written when the run's budget was 40. The log shows
`attempts 117/120` and the stop reason `strict_draw_cap`, so the *attempt cap*, not the budget, ended
the run. Every future resume of a lineage with `budget_counts: valid` and a fixed `max_attempts` hits
this: the cap must be at least the total valid budget plus the expected refusal allowance. This is an
operational finding for A (config, not solver).

## Segment read-out (F is `home_w1_v1`, `J_v11` beside it, never ranked against F)

| rank | design | F | J_v11 | H mean/rms | V mean/rms | worst | W x H x D (mm) |
|---:|---|---:|---:|---|---|---:|---|
| 1 | `08ab973b5fff` | 2.8654 | 12.090 | 73.69 / 6.71 | 56.45 / 6.06 | 6.706 | 401.7 x 293.6 x 184.6 |
| 2 | `f4fc38a69dec` | 3.0550 | 11.828 | 72.54 / 6.91 | 54.80 / 5.69 | 6.910 | 402.2 x 294.3 x 192.4 |
| 3 | `a834cef05816` | 3.0724 | 12.193 | 72.88 / 6.90 | 56.20 / 6.04 | 6.899 | 399.7 x 297.7 x 188.9 |
| 4 | `760051d79605` | 3.1531 | 12.080 | 73.23 / 6.64 | 57.12 / 6.17 | 6.638 | 401.7 x 300.6 x 187.4 |

- **No corridor hit**: 0 of 119 valid rows have both planes inside H 75-85 / V 45-55, and 0 are inside
  the speaker angle gate. This lineage is ~6 deg narrow in H and ~6 deg wide in V, with 6.6-7.8 deg
  of wobble; it is 4.9x worse in F than the Home leader (`e914a2d42736`, F 0.5896, worst 1.791).
- Rule 2: not converged (first 59 rows F 3.890 -> last 60 F 2.865; worst-plane 9.368 -> 6.706).
- **The box is binding, not the law.** In the top 10, `h_rm_mm` sits at its old hi (200) in 7/10,
  `v_rm_mm` at its old lo (145) in 4/10 and `h_a_deg` at its old hi (37) in 3/10. The incumbent itself
  is at h_rm 199.9998 and h_a 36.9867. A wider H mouth and a narrower V are exactly where the
  optimiser wants to go and cannot.

## Next box (new config, validated)

`examples/typologies/campaign_rev6_2026-12-12/g3/g3_biradial_widehmouth.yaml` - same construction,
controls, brief, mesh and solve; **new run** because a changed bound cannot be resumed
(`cma.py`: "cannot resume after changing the candidate envelope"). Seed is the incumbent
`08ab973b5fff`.

| knob | old | new | reason |
|---|---|---|---|
| `h_rm_mm` | 170-200 | **190-235** | pinned hi 7/10; 470 mm full mouth, inside 500 |
| `h_a_deg` | 30-37 | **33-40** | pinned hi 3/10 |
| `v_rm_mm` | 145-185 | **136-185** | pinned lo 4/10; 272 mm tall |
| `v_a_deg` | 20-30 | 20-30 | unchanged |
| `L_mm` | 170-200 | 170-200 | unchanged |
| `h_n`, `v_n` | 4-7 | 3.5-7 | allow a flatter flare where the corner needs it |
| `max_attempts` | 120 | **300** | 3 x the 100 budget, so the draw cap cannot truncate it |
| `budget` | 40 | **100** | ~2 h at the measured 68 s/candidate (dry run) |

Construction check (`c = (rm - r0 - tan(a) L)/L^n`, r0 = 18 mm) at every box corner: the numerator is
+4.18 (h_rm 190 / h_a 40 / L 200), +61.6, +49.2, +106.6 in H and +2.53 (v_rm 136 / v_a 30 / L 200),
+56.0, +51.5, +105.0 in V - all positive, so c >= 0 everywhere. Validations run from the main
checkout, 2026-12-12: `campaign_size_policy` rc=0 (brief content `d5f27c726b67`), `search_preflight`
`Result: ok` (no WARN/HARD, seed in box, 7 free controls), `shape_check` 3772 dofs of 24000 / mouth
402 x 294 mm / depth 185 mm / round coupling matches the 18 mm exit, `run --dry-run` OK (37.6 s mesh,
24 frequencies 250-8000 Hz, 73-angle cuts, estimated 68 s/candidate).

## Recommendation, in value order

1. **Seed this new box with one solve, then run the section 4b TuRBO arm on it** (60 proposals;
   earlier rows of the old run lie inside the new box and are reusable, so the cohort has 119 + 1
   rows against a trigger of 21). The bound evidence says the model, not more CMA, should choose the
   next points, and BO is 60 solves instead of 100.
2. If BO is still unlanded: run the CMA arm at `--budget 100`. Stop rule: if it ends with 0 corridor
   hits again, **close biradial for Home** - it has had 160 solves across two boxes and is 4.9x off
   the leader with a 6.7 deg wobble. Do not raise the bounds a third time without new evidence.
3. Do not put this lineage in the speaker queue: its mean angles (73.7 / 56.5) are outside the
   speaker gate, so it cannot enter Queue 2 at all.

## Not tested

- The seed design has not been re-solved in the new box (the dry run meshes it; no BEM solve).
- No verify-class solve of the incumbent; all numbers are screen-class EPW 8.
- Whether a wider mouth actually widens the realised beam remains a prediction from the pin evidence;
  the first 20 rows of the new box are the test.
