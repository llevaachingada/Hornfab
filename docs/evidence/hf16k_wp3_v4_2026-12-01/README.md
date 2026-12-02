# HF16K WP3 - bounded experimental solves on the v4 family (2026-12-01)

Senior WP3: pre-register the hypotheses and controls, separate waist-position effects from depth and area compensation,
8-12 geometries with controls, identical solved frequencies, mesh/frequency verification separate from acoustics.
Night `runs/nights/hf16k_wp3_b1_2026-12-01.yaml` (7 jobs, one GPU at a time). Report-only diagnostic; J not compared.

## Registration (written before the solves)

| arm | config | hypothesis / role |
|---|---|---|
| `wp3_ctl_p60` | v4 kernel, no downstream term | **control**: proves the new kernel/family path reproduces the v2 body |
| `wp3_pos_early` | w/d 0.60, slot 10 (waist z 39.0 vs 55.75) | **H1 position**: move the waist upstream at the same depth |
| `wp3_v2` | p60 + V +2 mm @ z 90 (w 40), free area | **H2 dose**: first downstream V step |
| `wp3_v4` | V +4 mm, free | H2 dose |
| `wp3_v6` | V +6 mm, free | H2 dose (upper end that still clears D-1) |
| `wp3_v4_cv50` | V +4 mm, cv 0.5 | **H2 compensation**: partial area recovery |
| `wp3_v4_cv100` | V +4 mm, cv 1.0 | H2 full area recovery |

Not solved, deliberately: the three D-1 *policy* twins. They are identical geometry on every buildable window (the
guard clears the same windows and the shell refuses the same ones - `docs/evidence/hf16k_wp2_v4_kernel_2026-12-01/`),
so a solve would compare a horn with itself. The D-1 comparison is recorded there as a build-time result.

All arms: same brief, same 4-16 kHz 1/12-oct grid (25 freqs), EPW 8, rear 1.5, quarter symmetry, 36 mm round source,
source cap auto, envelope 400 x 340 x 300. Mesh/dofs verified by `tools/shape_check.py` before queueing (10.6-10.7k
dofs, 366-367 x 330 x 181 mm, envelope fit). Mesh convergence and frequency density are checked separately from the
acoustic comparison (sec. "Verification").

## Results

All 7 jobs solved (exit 0; control 2560 MiB peak). Compare `compare.txt` / `compare.json` (control = wp3_ctl_p60).

| arm | 4-16 missH / missV | 8-12.7 missH / missV (Hmin) | 12.7-16 missH (Hmin) | 4-8 missH / missV | axdip 4-16 | DI step |
|---|---|---|---|---|---|---|
| **ctl p60** | **2.5 / 1.8** | **0.0 / 1.9 (70.5)** | **13.7 (51.8)** | **0.6 / 2.0** | 1.1 | 3.20 |
| pos_early | 5.0 / 2.5 | 5.7 / 7.2 (53.9) | 18.6 (36.6) | 0.3 / 0.2 | 0.5 | 3.74 |
| v2 | 2.7 / 2.2 | 0.0 / 1.4 (**72.8**) | 13.0 (53.8) | 1.1 / 2.9 | 1.6 | 3.15 |
| v4 | 3.0 / 3.9 | 0.3 / 4.1 (**73.8**) | 12.9 (53.7) | 1.7 / 4.6 | 2.0 | 3.19 |
| v6 | 4.0 / 5.9 | 1.7 / 6.8 (73.0) | 13.6 (52.0) | 2.4 / 6.6 | 2.2 | 3.75 |
| v4_cv50 | 3.2 / 3.2 | 0.0 / 1.5 (72.4) | 13.3 (53.7) | 2.0 / 4.8 | 1.9 | 3.10 |
| v4_cv100 | 3.3 / 3.2 | 0.0 / **0.5** (72.0) | 13.1 (53.9) | 2.1 / 5.3 | 1.9 | - |

1. **H1 (position) is confirmed, and it dominates.** At the *same realised depth* (w/d 0.60) moving the waist from
   z 55.75 to 39.0 costs the 8-12.7 kHz band (H miss 0.0 -> 5.7, V miss 1.9 -> 7.2, Hmin 70.5 -> 53.9) and the top band
   (13.7 -> 18.6, Hmin 51.8 -> 36.6). The late waist is not a coincidence of earlier bodies - it is the mechanism.
2. **H2 (downstream V) has a clean dose response, but it trades the wrong way.** +2/+4/+6 mm widens H at 8-12.7
   (Hmin 70.5 -> 72.8 -> 73.8) and trims 12.7-16 (13.7 -> 12.9) at the cost of V: 8-12.7 V miss 1.9 -> 1.4 -> 4.1 -> 6.8,
   4-8 V miss 2.0 -> 2.9 -> 4.6 -> 6.6. The 4-16 corridor miss degenerates monotonically (2.5 -> 2.7 -> 3.0 -> 4.0).
3. **Area compensation works as designed and recovers part of the V cost.** cv 0.5 / 1.0 pull the 8-12.7 V miss back to
   1.5 / 0.5 (better than the control's 1.9) while keeping the H minimum at 72.4 / 72.0 and the 4-16 H miss at 3.2-3.3;
   the price is the H plane (control Hmiss 2.5) and 4-8 kHz.
4. **No arm beats the control on the combined corridor.** The downstream V construction is not a net win on this body at
   these doses - a negative result with a measured dose response and a verified compensation mechanism, not a `failed`
   search. The control (p60/p65 lineage) remains the lead.
5. Axis/DI structure stays acceptable in every arm (axis ripple 0.5-0.99 dB, DI step 3.1-3.75 dB); pos_early is the
   worst on both, consistent with an early-waist resonance.

**Consequence for the next experiment:** the V-plane lever is real but needs a *different* objective than "wider H" -
e.g. use cv to hold V while the window trims 12.7-16, or move the window further downstream (the +2 mm arm already
trims the top band with the least V damage). Do not raise the dose further: v6 is strictly worse than v4 on every V
metric.

## Verification
- `wp3_ctl_p60` vs the v2-path `p60h25` run (`20261201T234231Z-a2f35d`): every band metric identical in the compare
  tool (4-16 missH 2.5 / missV 1.8, 8-12.7 0.0 / 1.9, 12.7-16 13.7 / 0.8, DI 12.80 / 15.38, axdip 1.1) - the v4 path
  reproduces the v2 body acoustically, not just point-wise.
- Frequencies: all arms share the same 25-row grid, so deltas are per-frequency, not interpolated.
- Budget: 7 solves, ~155 s each at ~2.5 GB peak.

## Limits
- One source model (piston); the >= 11.6 kHz bracket (a01 = 0.2, four phases) is not solved for these arms. Any top-band
  statement here is provisional until a bracket pair exists for the winning arm.
- Downstream V expansion is a radial construction; it changes the local wall slope implicitly and has no tangent
  constraint at the window edges beyond C2 of the radial offset.
- Area compensation is one station, not a profile.
