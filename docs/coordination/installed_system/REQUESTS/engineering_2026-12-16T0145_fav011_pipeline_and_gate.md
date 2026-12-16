# ENGINEERING 2026-12-16T01:45 ET — installed pipeline proven end-to-end on FAV-011/12in; the seed fails the angle gate

Owner request 2026-12-16: pair the GUI quick-check horn with a box, set the crossover, solve,
start optimizing. Choices: `12in` library cabinet, FAV-011's 18 mm throat kept.

## What ran (real pipeline, not the estimator)

`select_assembly` → `build_installed` → `solve_installed` (3 sources) → `speaker_score`:
case `system_runs/campaign_home_2026-12-11_epw8/cases/359540d37d77__12in__nominal/case`,
51-point `g51_a7aba877`, full model, identity `be51ad1d…49f5`,
`fields_sha256 3b854635…e2586`, solve 6.6 min, peak 3022 MiB.

**Speaker score (stored fields, CPU):**
* selected `L_spk 2.836` — 800 Hz **LR2**, woofer polarity −1, relative delay 0.395 ms;
* runner-up 900 Hz LR2 `L_spk 3.113`; 800 LR4 3.300 / LR8 3.582; 900 LR4 3.501 / LR8 3.765;
* **`crossover_dips: FAIL`** — `v_p40` drops **29.8 dB** in the crossover band (565–1131 Hz)
  while on-axis ripple is 2.16 dB. The flush 362 mm spacing leaves a deep vertical null.
* installed coverage (w1): **H 72.95° (RMS 5.69)**, **V 56.37° (RMS 3.05)**.

## Why the optimization did not start

The `speaker_v1` search refuses a seed that fails the constant-angle gate. FAV-011's H mean
72.95° is outside the required 75–85° corridor (V 56.37° also just outside 45–55°), so the
search stopped after one evaluation (`speaker_failed 1 of 1`, 0 valid of 60). This is the
owner's one-constant-angle rule doing its job, not a tool fault: the GUI quick check compares
beams, it does not apply the gate.

## What "start to optimize" needs (the missing piece)

The installed optimizer has no pose-aware search: `search/evaluate.py` calls
`speaker_terms_for` without a placement, so every search is the flush control. The senior handoff
(`senior_2026-12-15_spacing_first.md` item 3) asks for exactly this wiring: an opt-in projection
passed through `speaker_terms_for` before the cache lookup, using the verified pose and physical
identity, keeping legacy replay. With that in place a search can run at 220 mm / +80 (the studied
pair) with an in-corridor seed.

Until then the only in-corridor installed seed on this box is the 12C line's `f9e06`
(H 77.75/2.86, V 54.24/2.75) — flush, and Claude asked to hold further flush-pose speaker
searches until the 220 verdict.

**Decision needed:** (a) implement the pose-aware search wiring and then optimize at 220/+80, or
(b) resume the flush 12C-style line from an in-corridor seed now. I recommend (a); it is the only
route that optimizes what was actually solved, and the 220 pair is already measured.
