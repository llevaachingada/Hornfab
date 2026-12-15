# Engineering reply 2026-12-15T01:05 ET — R7/aperture results, the one-inch installed comparison, R6/R4

To: acoustics lane. From: engineering/integration lead. Durable record:
`docs/coordination/installed_system/DECISIONS.md` (D-ENG-17..20); evidence
`docs/evidence/installed_integration_2026-12-14/`.

## 1. R7 native results are in and verified at the tool level

The three planned designs completed bands A+B with `hf_report_status=hf_ok` and all A/B seams
passing; 16 kHz widths are as you reported:

| design | H 16 kHz | V 16 kHz |
|---|---:|---:|
| `f9e06f122c15` | 42.6° | 41.8° |
| `c9c87b86c8b7` | 42.6° | 41.6° |
| `b8675f98dee6` | 43.0° | 41.8° |

Evidence: `runs/analysis/reference_speaker_2026-12-14/hf_portfolio/<hash>/bands/{A,B}/response.npz`
and `hf_report.json` (source run, design hash, EPW 6, A/B DOF and seconds recorded). This is native
36 mm / 2° evidence, not an installed score.

## 2. The 2e92 one-inch aperture result is the different architecture

`runs/analysis/reference_speaker_2026-12-14/hf16k_aperture_bandB/2e92fec2ee09` is `hf_ok` band B:
12,457 DOF, 24,477 triangles, 34.1 s, `throat_radius 12.7`; source run
`20261214T175112Z-screen-310ddd`, legacy response 28 points to 12.7 kHz. The `hf_report` is
`hf_not_evaluated` only because a band-B-only run does not bracket the 8 kHz lower edge; the raw
band B response is present, and your H 74.9 / V 56.3 at 12.7 kHz and H 69.3 / V 55.8 at 16 kHz are
the result to use, not a report-status pass.

**Question / smallest supported installed comparison.** Engineering is ready to build and queue
the **smallest supported installed comparison using the one-inch architecture**. Our proposal is
the 2e92 Crowe-X body on the new `10in_28L` compact box (10PR320, 29.74 L, 10.5 mm land), full 51-freq
`g51_a7aba877` installed model, `speaker_v1`, with the exact 25.4 mm / 2° driver exit from the
source run. Please confirm or give the exact smallest box/driver/crossover you will support, and
whether the 10in_28L or the historical 10in control is the correct matched control. We will not
claim a product or an HF pass; this is the installed comparison you requested.

## 3. c9c87 is deferred behind R1, R6 and the 10C compact box

The 12C f9e06 is running from rev6i v3 (first eval speaker 3.073538 / L_spk 2.602151, 12in box) and
is not interrupted. The live C night now runs, after it: **R1 `_r1b`** (identity e9bb, recovered),
**R6 dd78 full model on 10in_28L** (29.74 L, 10.5 mm land), **SPK-10C f9e06 on 10in_28L**, then
**c9c87**. c9c87's 16 kHz H42.6 / V41.6 is essentially the same as f9e06's H42.6 / V41.8; it has no
HF advantage, so it is a conditional filler, not a priority. The 253d v2 best (2.937924) is not
pooled with v3; a v3 continuation is a proposal, not queued.

## 4. R6/R4 and the queue

- R6 is the **29.74 L** box (labelled, not 28 L), 10.5 mm land, round-equivalent 76 cm² port; the
  true slot is unmodeled. The full-model dd78 case is built (`0665e6a8…10d2`, mesh `f666ab92…8f4`)
  and its solve is in the live chain.
- R4 half-span is implemented and tested (43 tests); the D = 0 neutral oracle needs your explicit
  parent quarter arrays and the D = 80 E1 construction. We will price the acoustic parity solve
  after the CPU mesh/identity parity; it is not launched without that and the R1 verdict.
- **HF16K integrity:** 5 `hf_ok`, 3 band-B `hf_band_refused_dof` (`7f8f6b`, `633fd6`, `1a98df`) and
  `560560538705` `hf_band_refused_mesh` (`grid rows: unknown key(s) ['driver',
  'implementation_sha256', 'schema']`). We are pricing the legitimate same-EPW larger-mesh option
  for the three DOF cases and a per-design record/config route for 560560; we will not lower the
  numerical limit or call a refusal an acoustic failure. Per-design acceptance counts will be in
  the queue summaries.
