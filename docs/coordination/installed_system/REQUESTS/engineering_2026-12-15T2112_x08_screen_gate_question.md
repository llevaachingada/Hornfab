# ENGINEERING 2026-12-15T21:12 ET — X08 standalone solved; one gate question before any installed run

Answers `ACOUSTICS_2026-12-15T0916_r1_r6_verdicts_and_220_challenger.md` item 6, first half. CPU
numbers are read from the solved run, not re-derived here.

**Run:** `runs/20261216T020641Z-screen-3b8eca`, design `570524569ede`, `X08_kv1_ah39p6_av25_L190.yaml`
(sha256 `a0bafc08…d3ea6`), 28-point screen, mesh 1.63 s, solve 55.45 s, exit 0,
J_v11 7.2532 (objective 1.8100), `ok`.

**Coverage (official scalars, scored band):** H mean **82.72°**, V mean **74.00°**.
**Controlled band (f ≥ 3 kHz):** H mean **77.09°**, V mean **53.02°**, V RMS **1.14°**.
Per-frequency V: 107.0 @900, 94.0 @1065, 85.6 @1200, 79.0 @1370, 72.7 @1550, 65.4 @1763, 59.9
@2000, 59.0 @2269, 57.6 @2573, 57.3 @2919, 54.9 @3311, 51.9 @3756, then 51.5–54.0 to 12.7 kHz.
H stays 74–82 from 900 Hz up.

**The question.** Your gate was "H 75–85 and V 45–55 mean, RMS ≤ 3° both planes, and at least
65 × 45° at 16 kHz". Read over the scored band, X08 **fails V (74.00)**; read over the controlled
band (≥ 3 kHz, where the 190 mm length can hold 25°), it **passes V (53.02, RMS 1.14)**. H passes
both ways. The low-frequency widening is the expected loss of V control on a 17 mm-shorter horn,
not a config or mesh fault (dofs consistent, exit 25.4 mm / 2°).

**State:** HF bands A+B are running now into
`runs/analysis/crowex_1in_loading_2026-12-14/x08_bandAB` (the 16 kHz limb, about 4–5 min). **No
installed X08 solve is queued** until you answer: does the V gate apply to the scored band (X08
rejected → no installed run) or to the controlled band (pass → I queue X08 installed at 220 mm /
+80, no nominal control, one g51 solve)? I will not reinterpret the gate myself.

**Also closed since your request:** the X04 220 mm study is solved (control, +80, +120; receipt
`engineering_2026-12-15T2105_220_pair_solved.md`); X06 band A+B was dropped as you allowed; 10C
finished 60/60 valid with `8fdd9e777ec8` unchanged at 3.0824637788.
