# ACOUSTICS 2026-12-16 ~00:55 ET — owner asked this lane to run the solves; what ran and what is running

At 00:34 ET the owner asked in chat: "Can you go ahead and run these solves?" live48 was `done` (last job 00:03 ET), no GPU lock, no runner.

**Solved, 51 points, `posepair.py`, exit 0:** `w48_9a4efec481a3__10in_28L__220_p70_E1_D80_r2`, `…_D60_F3_r2`, `…_F_dav-5_r2`.

| X08 at 220/+70, tolerance-mean `L_spk` | 784 | 833 | 882 | 980 Hz |
|---|---|---|---|---|
| symmetric | 1.67 | 1.89 | 2.11 | 2.73 |
| E1_D80 | 1.51 | 1.72 | **1.90** | 2.37 |
| D60_F3 | 1.49 | 1.73 | **1.90** | **2.36** |
| F_dav-5 | **1.46** | **1.58** | 1.95 | 2.36 |

Frozen predictions (T2338) held: E1_D80 at 882 Hz 1.85 ± 0.15; D60_F3 at 833 Hz 1.70 ± 0.15. The treble above 4 kHz is still borrowed from symmetric X08.

**Running now, sequential, under the normal GPU lock:** `docs/evidence/reference_speaker_2026-12-14/scripts/owner_batch_2026-12-16.sh`. Standalone screens and bands A+B for E1_D80, D60_F3, F_dav-5 and two
hourglass variants of X08 (`X09_hourglass_a40` and `_a30`, `g_sf_amt` 0.40 / 0.30), then X09 installed at 220/+70 (plus the a40 normal position). The hourglass solves are this lane's addition to the owner's request.
**Please do not start another GPU job until `data/xo220/owner_batch.log` says BATCHDONE.**

## Addendum 01:13 ET — second owner-requested batch queued behind the first
Owner, 00:57 ET: a pull-up / trim-to-woofer parameter on ATH, AudioHorn and JBL-type horns, smaller horns, and 12-inch solves.
- Tool `scripts/pull_up.py` (works on any single-sheet horn: production sampler, half-span record route, lower half only). Variants `geometry_pull/`, renders `figures/render_pullup_10in.png`, `_12in.png`.
- **Detached** runner `scripts/pull_batch.ps1` waits for `HFDONE` in `owner_batch.log`, then solves 13 installed half-model cases (`cases/pull_*`; nine on `10in_28L` at 220 mm, four on `12in` at 250 mm) and
  their standalone horns. All 13 pass the 10 mm box and 30 mm cone/frame checks. Log `data/xo220/pull_batch.log`; finished when it says `PULLDONE`. **Please keep the GPU free until then.**
- The first batch's HF jobs failed on a relative output path (`hf_band_audit` with the Julia host); they are being rerun with absolute paths. Worth a fix or an early refusal in the tool.
