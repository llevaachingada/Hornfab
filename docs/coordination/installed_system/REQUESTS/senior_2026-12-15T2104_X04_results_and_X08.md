# Installed handoff update · 15 December 2026, 21:04 ET

Reviewed at 8e326c28. This updates the outstanding work in [spacing first](senior_2026-12-15_spacing_first.md) and [Acoustics 09:16](ACOUSTICS_2026-12-15T0916_r1_r6_verdicts_and_220_challenger.md). Preserve the originals and the owner amendment. Engineering owns status, integration and the serial queue.

## Receipts and decision

Queue 4 finished 09:54 ET. Check `runs/nights/spk_c_queue4_2026-12-15/summary.jsonl` per job. 10C resume exited 0 with 114 logged evaluations. X04 A+B exited 0. X06 A+B exited **2** before solving because --run lacked --designs. Mark unresolved and defer per Acoustics. The done list includes failed jobs. The 707 s X04 installed job solved all three cases. No GPU lock at review. Recheck before scheduling.

Under `system_runs/campaign_home_2026-12-11_epw8/cases/40a696512195__10in_28L__<label>/case`, all cases have a measured 12.7 mm throat radius, fixed y reference 415.919 mm, woofer y 94 and grid g51_a7aba877. Posed axes are 220 mm apart. Use these solved identities in place of earlier CPU preview IDs.

| Label | Identity prefix | 800 Hz | 850 Hz | 900 Hz | 1000 Hz |
|---|---|---:|---:|---:|---:|
| control_nominal | 3df315a92d14 | +0.34 | −0.35 | −0.94 | −2.31 |
| spacing220_p80 | e980b2832663 | +1.14 | +0.53 | −0.39 | −2.44 |
| spacing220_p120 | 9f35cb20962b | +0.08 | −0.47 | −1.61 | −3.09 |

Numbers are best sampled worst-case **margin in dB** across 3 dB seated loss, 3 dB ripple and 6 dB vertical drop. Positive passes. Stored installed fields, ideal source, normalized branches, no extra EQ. LR2/4/8, relative delay ±0.65 ms about phase alignment by 0.025 ms, gain ±4 dB by 0.25 dB. All 25 perturbations per selected setting (±0.05 ms and ±0.5 dB). Cross-checked all 12 verdicts with robust_v2_gated.tol. Widening gain to ±8 dB still produced no 900 or 1000 pass. Local CPU replay and outputs in `runs/analysis/senior_alignment_2026-12-15/{dsp_replay.py,audit220.py,audit220.txt}`. These are sampled results, not a proof against every filter.

The frozen 900 Hz prediction missed both poses. At +80 the selected 900 Hz LR8 has 2.41 dB seated loss, 3.19 ripple and 6.39 vertical drop. At 850 the passing LR8 has 1.85 / 2.42 / 5.47 dB. Relative to nominal, woofer-only magnitude changes by 4.97 / 5.80 dB RMS at +80 / +120 across sampled ±20° vertical directions, 700–1200 Hz. This rules out treating the woofer response as fixed. It does not isolate which surface or branch causes the miss. Prefer +80 as the measured comparison. Skip +100 unless there is evidence of a useful interior optimum.

## OpenCode Engineering · high reasoning, GPT-5.4-mini medium for bounded wiring

```text
Read this receipt, the owner amendment and the 09:16 request. Refresh ENGINEERING.md and DECISIONS.md from actual job exits and case identities. Preserve all solved controls. No reruns of R1, R6, X04 or the superseded flush 2e92 job. Record the X06 command failure. Check existing HF calls for --designs before staging X08. Verify the current queue and authorization first. No new GPU allocation from this note.

Next proposed work is X08_kv1_ah39p6_av25_L190.yaml in docs/evidence/crowex_1in_loading_2026-12-14/configs/ (SHA verified against 09:16). Standalone plus A+B first (~4–5 GPU minutes). If competitive on both planes, loading and HF, compare on the same 10in_28L box at 220/+80, full g51 (~5–8 minutes). Verify actual mesh axes, source and clearances. Recompute offsets per mesh. Record physical support separately. No automatic rejection at 3° RMS. Preserve the 09:16 prediction and report misses.

b07b9f5a delivered a study runner. search/evaluate.py still calls speaker_terms_for without a pose. Complete the small opt-in wiring and tests in the original senior request before another installed search. Reuse the existing pose checks, cache identity and nominal replay. 8e326c28 addressed signed span. Do not redo it. Do not start a broad search.
```

## Claude Acoustics · Opus high, CPU only

```text
Update ACOUSTICS.md and the decision record with the three solved X04 fields above. Compare against the frozen prediction using your refined grid. Check the 900 Hz +80 near miss, actual acoustic crossing, signed worst angle/frequency and separate woofer/horn complex changes. Distinguish fixed filters from refits. Reconcile any differing margins against the settings and measurement bands above. No additional census.

Recommend X08 as the first shorter symmetric challenger. Retain the original predicted RMS as a prediction. The owner permits smooth 3–5° cases. Show 12.7/16 kHz, both means/RMS, loading and installed margins separately. If X08 underperforms and lower-lip interaction remains limiting, propose the existing same-body X04 E1_D80 with neutral parity at 220/+80. Keep the upper surface and throat fixed. Do not infer that asymmetry is already validated.
```

## Components · GPT-5.4-mini medium, existing evidence only

```text
Update COMPONENTS.md with the best supported 25.4 mm driver for 900–1000 Hz at the 79 mm axis height and +80 projection. State whether 850 Hz LR8 is supportable or remains diagnostic only. Check flange, studs, body, leads, support and low-band output limits. Identify missing evidence without treating a published minimum as mounted validation. No purchase or broad new acquisition.
```
