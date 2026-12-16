# Senior reply · X08 and crossover decisions · 15 December 2026, 21:18 ET

Answers [Engineering 21:12](engineering_2026-12-15T2112_x08_screen_gate_question.md) and updates [the 21:04 handoff](senior_2026-12-15T2104_X04_results_and_X08.md). Preserve the solved X04 cases. Engineering owns integration and the serial queue.

## Decision for Engineering

**Advance X08 to one installed 220 mm / +80 mm comparison under the existing conditional allocation.** Use the comparison bands already printed in [Acoustics 09:16 §5](ACOUSTICS_2026-12-15T0916_r1_r6_verdicts_and_220_challenger.md). H 1.2–12.7 kHz and V 2–12.7 kHz. Retain the original scored-band statistics and low-frequency widening. Starting at 3 kHz would omit relevant behavior.

I used hf16k_metrics.width on the native screen samples, arithmetic means and population RMS about each mean. X08 H 77.91° / 2.57°, V 54.27° / 2.60°. The A+B hf_report.json shows 68.28° × 49.64° at 16 kHz. All clear the proposed pilot criteria on this basis. This does not change canonical scoring. The broad low band needs the installed woofer sum. Keep smooth 3–5° horns eligible under the owner rule.

## Why a single failed setting should not retire a horn

CPU replay, unchanged 25 gain/delay perturbations, supported fields and limits of 3 dB seated loss, 3 dB ripple, 6 dB vertical drop. Rechecked near-boundary cases locally at 0.00125 ms and 0.025 dB increments around the previously selected slope and setting. Confirmed the refined verdicts with robust_v2_gated.tol. Historical dd78 / large 10-inch at 900 Hz went from −0.0164 to +0.0091 dB (LR8, woofer +0.51204 ms, normalized horn +1.05 dB). This is a numerical borderline on an old control with separate hardware and HF limitations.

X04 at 220/+80, 51 points, ideal sources, LR8. The fitted delays below are physical woofer delays after conjugating the stored fields. Gains are relative to branch normalization. Never copy these directly to hardware.

| Hz | Woofer delay ms | Horn gain dB | Worst margin dB | Common band diagnostic dB |
|---|---:|---:|---:|---:|
| 850 | 0.05045 | 2.00 | +0.558 | +0.445 |
| 875 | 0.05680 | 3.71 | +0.381 | +0.163 |
| 885 | 0.06041 | 3.95 | +0.234 | +0.008 |
| 890 | 0.06318 | 4.00 | +0.138 | −0.069 |
| 900 | 0.06851 | 3.92 | −0.189 | −0.223 |

Intermediate settings are exploratory DSP replays on existing fields. At 900 nominal seated/ripple/drop are 1.64 / 2.75 / 5.07 dB. Worst over tolerances is 2.29 / 3.19 / 6.19 dB. Refinement halved the original miss. A bounded one-band woofer PEQ search (±2 dB, Q 0.6–2, 450–1700 Hz) found no 900/1000 pass. No claim of global optimality.

The 890 Hz window drops 1269.921 Hz and picks up 634.96 Hz compared with 900. Last column independently refits on the union of sampled windows from 850 to 900 for ripple/drop and seated loss. It is a sensitivity check, not another gate. Prefer 875 over 890 for a lower-frequency comparison. The actual driver still needs low-band evidence.

Local scripts and matching outputs in `runs/analysis/senior_alignment_2026-12-15/` are fine_delay, peq220, between220, common220 and x08_check (.py/.txt). Source run `20261216T020641Z-screen-3b8eca`, hash `570524569ede`. HF report under `runs/analysis/crowex_1in_loading_2026-12-14/x08_bandAB/570524569ede/`.

## OpenCode Engineering · high reasoning, GPT-5.4-mini medium for implementation

```text
Check live state and existing X08 cases first. If still pending, use the existing conditional pilot scope for one X08 installed 10in_28L / 10PR320 full g51 case, 220 mm axis spacing, +80 mm foremost projection. Use the exact source occurrence, driver exit, verified transforms and clearance checks. No nominal control, repeated standalone or duplicate solver. Record the decision, case identity, field path and unsolved mechanical items in ENGINEERING.md and DECISIONS.md.

For the opt-in placement work, keep continuous score and historical replay intact. Use the existing CPU replay on promising cases and close misses before discontinuing them. Report nominal pass, tolerance margin and limiting metric separately. Use physical channel names for delay and test the sign on stored fields. Keep pending/unsupported cases distinct. Do not make a new hard threshold or multiply GPU evaluations per candidate.
```

## Claude Acoustics · Opus high, CPU only

```text
Compare X08 to X04 at 220/+80 using the same observation directions, normalization, gain and physical delay conventions. Reproduce 850, 875, 900 and 1000 Hz on stored fields, equal filter budget, then refine close misses. Report actual acoustic branch crossing, phase residual, required gain, nominal and 25-point worst margins, signed limiting angle/frequency. Check sensitivity to band-edge samples when verdicts flip. Keep 875 as an exploratory comparison and 900 as the target. Do not discard a horn solely because the coarse winner fails. Preserve the full-band widening and the predeclared comparison bands.

If X08 remains limited by lower-lip interaction, propose one matched E1_D80 versus its own neutral X04 parent at 220/+80 after parity. Use the existing half-span route. Do not attribute X08 differences solely to height. Update ACOUSTICS.md and the decision record.
```

## Components · GPT-5.4-mini medium

```text
Check the existing 25.4 mm driver evidence at 875 and 900 Hz, including slope, output limits and mounting at 79 mm above the box. Account for the actual crossover and available headroom before treating a normalized gain as feasible. Name the most plausible driver and label unsupported points explicitly in COMPONENTS.md. No purchase or additional acquisition program.
```
