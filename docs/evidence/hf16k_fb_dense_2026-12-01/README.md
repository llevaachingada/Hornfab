# HF16K full-band dense midband check (300-8000 Hz) - 2026-12-01

Night `runs/nights/hf16k_fb_dense_2026-12-01.yaml` (3/3 solved, exit 0). Protocol:
`rx_freestanding_2026-11-28/19_*` sec. 6 - dense 1/12-octave grid 300-8000 Hz with `rear_res_factor` 4, always with a
neutral control on the same grid and mesh. Purpose: protect the midband and the loading before any promotion, since the
whole HF16K screen series only ever solved 4-16 kHz. [measured-here]

Configs are the solved 4-16 kHz configs with **only** `solve.freq_grid` (300-8000, 12/oct) and `mesh.rear_res_factor`
(1.5 -> 4) changed; generator, brief, target, objective and weights are byte-identical (checked key by key). The run is a
report-only diagnostic: **J is not comparable** with the 4-16 kHz runs, and none is quoted.

| arm | run | dofs | solve s | peak MiB |
|---|---|---|---|---|
| c5_p65h25 (lead) `hf16k_trackC__c5_p65h25__fb_dense` | runs/20261202T001825Z-screen-3484f1 | 2650 | 29.2 | 1294 |
| c6_p60h25 (co-lead) `hf16k_trackC__c6_p60h25__fb_dense` | runs/20261202T001923Z-screen-64cae7 | 2714 | 30.1 | 1300 |
| tb1_n (neutral control) `hf16k_trackb__tb1_n__fb_dense` | runs/20261202T002022Z-screen-adfc77 | 2353 | 25.2 | 1248 |

VRAM baseline before the night 1067 MiB (gpu-clean, no Julia host). Compare `compare.txt` / `compare.json`
(control = neutral; the tool now reports 0.3-1 kHz and 1-4 kHz bands).

## Result

| band | p65 | p60h25 | neutral | reading |
|---|---|---|---|---|
| 0.30-0.40 kHz | H/V 180, DI 2.1-3.7 | same | same | below pattern control; arms indistinguishable |
| 0.45-1.0 kHz | H +3.6..+5.3 deg wider than neutral | same | - | pinch shifts the H-controlled transition up slightly |
| 1-4 kHz | \|H-80\| 5.5, V miss 13.5, DI 10.49 | 5.8 / 13.4 / 10.49 | 3.0 / 14.7 / 10.63 | H ~4 deg wider, V ~1-2 deg narrower, DI -0.14 dB |
| 4-8 kHz (same grid) | \|H-80\| 4.8, DI 12.56, Hmin 68.8 | 5.5 / 12.64 / 66.8 | 6.4 / 12.28 / 66.8 | lead is inside the neutral's corridor behaviour |
| Re(Z) 0.7-2 kHz | mean **1.22**, ripple **0.53** | 1.23 / 0.53 | **0.68** / 0.30 | the near-d passage moves the throat impedance peaks down |

1. **Directivity does not regress below 4 kHz.** From 1 kHz to 4 kHz the lead's H is 3.6-5.3 deg *wider* than the neutral
   (89.5 vs 84.2 at 1.26 kHz; 82.0 vs 78.4 at 2.54 kHz; 84.6 vs 79.3 at 4 kHz), V is 0.5-2.7 deg narrower, D45 is 1-3 deg
   wider, and DI is 0.1-0.2 dB lower. Below ~0.4 kHz all three arms are 180 deg (no pattern control) and identical.
2. **Loading is the real midband cost.** Re(Z) at 0.7-2 kHz: mean 1.22 (lead) vs 0.68 (neutral), tolerated ripple
   (std) 0.53 vs 0.30, min 0.36 vs 0.24. At 1.0-1.6 kHz the lead is *higher* (1.13-1.47 vs 0.49-0.97) but at
   2.0-3.2 kHz it is *lower* (0.82-0.87 vs 1.06-1.10): the 61 mm near-d passage acts as a short line and shifts the
   impedance maxima downward. For a compression driver this is a crossover-relevant trade, not a defect - report it,
   do not tune it away with geometry.
3. **Mesh adequacy check (do this before trusting a dense run above 4 kHz).** The dense mesh is EPW 8 for an 8 kHz top,
   i.e. half the resolution of the 4-16 kHz runs. On-axis at 4-8 kHz agrees with the fine run to **<= 0.05 dB** (4.00 /
   5.04 / 5.99 / 7.13 / 8.00 kHz), so the mesh is adequate in level. But the `axdip` metric is **band-edge sensitive**:
   the dense run reports 3.2 dB for 4-8 kHz because the 8 kHz row is the top edge; restricted to 5.0-7.9 kHz it is
   **2.1 dB (lead) vs 0.9 dB (neutral)** - a ~1 dB extra on-axis ripple at 5-8 kHz. Read `axdip` only in the interior of
   a solved band; never across two runs with different lowest/highest solved frequency.
4. Consequence for the program: the lead is safe to carry into a midband/loading discussion, and its low-frequency
   behaviour (350-1000 Hz) is the neutral body's, so the pinch/delay mechanism costs nothing there. The documented
   "midband directivity and loading must not regress" rule is met on directivity and **not** on impedance ripple - that
   is the one number the owner should see.

Tool change (same commit): `tools/analysis/hf16k_compare.py` now tolerates a run without the outside-lobe metric
(dense briefs do not request it) and reports `0.3-1` / `1-4` bands. Numbers for the 4-16 kHz runs are unchanged.
