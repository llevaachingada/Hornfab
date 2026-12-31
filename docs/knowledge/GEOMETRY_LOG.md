# Geometry log: what we changed, why, and what happened

**Every agent that changes a horn shape or makes a hybrid adds an entry here, and updates it when the solve comes back.** Failures matter most.
Read it before designing. It records choices and results; it is not proof. Newest first. Throat work: read [throat_constriction.md](typologies/throat_constriction.md) first.

## Entry format

```
### YYYY-MM-DD short name - STATUS (designed / solving / worked / failed / unclear)
- Who and parent: agent or lane; starting horn or family
- Change and why: what moved, in mm and degrees; what it was meant to improve
- Shape checks: waist, steepest deg/mm, area, lip depth side/corner/top, mesh; render path
- Result: solved count, H and V angle and wobble, 12.7 and 16 kHz, loading, score id; run path
- Verdict and next: what to keep, what to avoid, what is still unknown
```

Rules: state one expected effect **before** the solve. Change one idea at a time or include a matched control. Never write "worked" from renders or a seed-only solve. Mark the number of solves and whether the search converged. Correct old entries by adding a dated line.

## Entries

### 2026-12-29 W1, W2 and W3 tuned toward a 12-inch - WORKED (simulation)
- Who and parent: two-way handoff; archive horns `59e439151221`, `be3333a6bd3b`, `7e305d5ec4c2`, wrapped round a 12-inch.
- Change and why: W1 and W2 got 15 mm more throat, pulled mostly at the driver, for loading; W2's corners back 10 mm and its top and bottom forward 8 mm; then one wall step of 0.5 to 1.4 mm near the driver from the adjoint map.
- Shape checks: no warning. Throat nearly straight for 20 mm (accepted by the owner under the new rule). W2 has two soft folds in its lower half.
- Result: match score W2 2.74 to 1.96, W1 2.92 to 2.17, W3 4.26 to 2.63. 75 x 54, 73 x 53 and 67 x 51 degrees at 12.7 kHz. Resistance at 830 Hz 0.43, 0.41, 0.39.
- Failed on the way: a 3 mm step near the driver (beam 52 degrees at 12.7 kHz); 25 and 35 mm more throat; the full 1 mm step on W1's longer throat. [Ledger L41 to L44](../evidence/field_first_2026-12-29/LEDGER.md).

### 2026-12-29 Whole-wall steps from the adjoint map: FAV-013, textbook start, wrapped speaker horn - WORKED (simulation)
- Change and why: move the whole wall 3 to 4 mm per step where the two waves say it helps ([method and decision tree](ADJOINT_METHOD.md)).
- Result: FAV-013 working horn 0.762 to 0.463 on the GPU, 6 solves, diagonal wobble 5.0 to 1.9 degrees, throat resistance 0.43 to 0.56. Textbook start 6.46 to 1.33 (CPU). Wrapped horn as a complete speaker 1.80 against `wrap051` 2.03 (CPU).
- Learned: the walls move in by up to 10 mm between centre and corner, a pattern no short handle list draws. Free steps leave waves of 0.5 to 0.8 mm along the top line of the wrapped horn. A dent limit must cover the whole surface.
- Unknown: real driver, print, the wrapped horns on the GPU ([batch](../handoffs/gpu_runs_2026-12-29/README.md)).

### 2026-12-29 Throat 40 mm longer on the wrapped horn - LOADING WORKED, beam needed a refit (CPU)
- Result: resistance at 826 Hz 0.13 to 0.37, but H at 12.7 kHz 78 to 52 degrees, about 0.6 degrees per mm. Three adjoint steps brought it back to 70 and kept 0.39.
- Learned: length buys loading; do not judge a longer throat before the wall is refitted. This limits KH-049. [Ledger L31, L36](../evidence/field_first_2026-12-29/LEDGER.md).
- **Correction 2026-12-29, GPU:** 0.6 degrees per mm holds for that one step only. From the refitted horn, 15 mm more length gave resistance 0.88 instead of 0.40 and H 71 at 12.7 kHz (69 before); the price was a lower mean H (74.5) and more wobble (2.1). 30 mm more rings near 900 Hz ([L39, L40](../evidence/field_first_2026-12-29/LEDGER.md)).

### 2026-12-29 One surface: woofer tucked under the horn's lip, whole front tuned - WORKED in simulation, coarse mesh
- Who and parent: one-surface lane; FAV-013 tuned (`3c0f5201c601`), 12-inch 12PR300, box 500 x 950 x 420 mm. Also with the horn 30 % larger in a 650 mm box, and with W3.
- Change and why: woofer from 300 to 250 mm spacing, 65 mm deep, up behind the whole lip (`one_body.py`, `fold=1`), then the skin moved with a wall map for horn, woofer and crossover together. Expected: a steadier vertical beam at the crossover.
- Shape checks: closed, no crossings, corners at most 3 mm ahead of the top, bulge under 1 %, 19 mm of material behind the nose.
- Result: up-and-down error 2.38 (300 mm) -> 1.41 (tucked) -> 0.97 dB (tuned), true crossover at 800 Hz, 20 mm mesh. Larger horn 1.61 -> 1.00. W3 does not fit a one-beam goal (2.48 -> 1.69). CPU, [numbers](../evidence/one_surface_tuning_2026-12-29/README.md).
- Verdict and next: keep the tuck. **Avoid tuning without the high frequencies in the goal:** the horn opened from 79 to 89 degrees side to side at 4.6 to 8 kHz. Fine meshes and more layouts: [run sheet for the PC](../handoffs/one_surface_gpu_2026-12-29/README.md).

### 2026-12-27 JW Sound SAWMOD Rev 1.03 horn (`sawmod_v103_waveguide`) - REFERENCE, not a search
- Parent: `sawmod_knuckle_osse`. Change: the author's own Ath values instead of our guesses. Mouth 280 x 196 to 362 x 218 mm, knuckle curve 120 to 55 mm wide.
- Expected: wall within 1 mm of his printable part. Got: median 0.36 mm, worst 2.1 mm at the rim (the old one was up to 36 mm off).
- Shape checks: no warning, front edge level all round, side centreline pinched in 65 % at 40 mm, 1,766 dofs. [Evidence](../evidence/sawmod_rev103_2026-12-27/README.md).

### 2026-12-27 Front-edge handles on FAV-013, more room - SMALL GAIN, do not repeat
- Expected 0.60 to 0.70; got 0.71 from 0.76 (dense check, 33 solves). No handle near a limit. H at 12.7 kHz and loading unchanged, throat pinch 39 -> 44 %.
- Learned: with tight corners near the driver the normal-offset outside skin folds first; `outer_offset: grid` does not, but the wall gets thinner there. [Ledger L25, L26](../evidence/spline_handles_2026-12-26/LEDGER.md).

### 2026-12-26 Front-edge handles on FAV-013 (`record_handles_lip_v1`) - WORKED, provisional
- Expected 1.2 to 1.8 after bringing the corners back; got 0.76 (dense check, 41 solves). FAV-013 itself 2.92, wall handles only 1.03.
- Corners -53 mm, sides +24, top +19; 45-degree wall out 6-10 mm, top and bottom centre in 7 mm near the driver. H 77 +-2.2, V 53 +-2.3, no shape warning.
- Cost: Re z at 841 Hz 0.69 -> 0.43. [Ledger L24](../evidence/spline_handles_2026-12-26/LEDGER.md).

### 2026-12-26 Spline handles on FAV-013 (`record_handles_v1`) - WORKED, provisional
- Parent `e914a2d42736`, 36 mm exit. Main moves: 45 degrees out 4-6 mm near the driver and near the mouth, V out 6 mm at mid depth and in 4 mm at the driver.
- Dense check: score 2.92 -> 1.03, H 73 +-8.4 -> 75 +-2.9, 45 degrees +-8.2 -> +-5.0. H at 12.7 kHz 47 -> 60 deg.
- Not fixed: corners 73 mm ahead of the top, 32 % centre bulge. [Ledger L20](../evidence/spline_handles_2026-12-26/LEDGER.md).

### 2026-12-26 Spline handles on the rim beak (`record_handles_v1`) - PARTIAL, do not continue
- Parent `867787ea0441`, 36 mm exit. Main moves: top, bottom and side centres in 7-8 mm in the first half, 45 degrees out 8 mm.
- Dense check: score 5.40 -> 1.95, H 69 +-9 -> 74 +-6, V 51 +-6 -> 55 +-5. H at 12.7 kHz only 57 deg; 45 degrees 43-50 deg from 7 to 11 kHz.
- Avoid: using handles to rescue a weak parent. Six handles hit the 8 mm hard limit. [Ledger L18](../evidence/spline_handles_2026-12-26/LEDGER.md).

### 2026-12-26 Spline handles on X08 (`record_handles_v1`) - WORKED with guards, provisional
- Parent `570524569ede`, 25.4 mm exit. Main moves: top and bottom out 2-6 mm in the outer half, 45 degree walls out 4 mm and sides in 3 mm at about 55 % of the wall.
- Dense check: score 1.80 -> 1.43, V wobble 4.2 -> 2.7, H 3.0 -> 2.4, 45 degrees unchanged, no shape warning. Loading unchanged.
- Avoid: without a 45-degree and bulge cost the same search gave 1.38 with 45 degrees at 57-76 and a 13 % centre bulge. [Ledger L13, L14](../evidence/spline_handles_2026-12-26/LEDGER.md).

### 2026-12-26 Spline handles on 04d3 (`record_handles_v1`) - WORKED on the 12.7 kHz score, provisional
- Local Claude session; parent `04d3561b8b20` (36 mm exit). 12 wall handles, 50 solves to 12.7 kHz. Driver ring, lip and size fixed.
- Expected before the solve: H at 10-12.7 kHz rises from 48-55 degrees through the first two H and V handles; 80 degrees is not expected on a 36 mm exit.
- Result, 27 solves and a dense check: score 2.61 -> 0.80, wobble H 8.3 -> 2.4 and V 5.3 -> 2.4, H at 12.7 kHz 48 -> 65. Top and bottom stay at driver height to 40 mm, then open; 45 degree walls open early; sides open later. Corners still 48 mm ahead, centre bulge 24 -> 30 %. [Ledger L6](../evidence/spline_handles_2026-12-26/LEDGER.md).

### 2026-12-17 00:30 P3 and wide-body searches (`hf21*`, `wide21*`, `load21*`, `delay21*`) - FAILED geometry, dropped by the owner
- Corners 46 mm (P3) and 149 mm (wide) ahead of the top; top, bottom and side centrelines bulge outward (wide body: plus-shaped sections). Scores improved all the same, because no score term sees the shape.
- Cause: free corner angle `a_d` down to -24 and a signed `open` knob that can push the side centreline out. Do not reuse either without a section check. [Review](../evidence/reference_speaker_2026-12-14/QUEUE_REVIEW_2026-12-17.md).
- Replaced by X08 wrapped round the woofer, with `lead`, `pin_tb` and `pin_s` as single changes. First result: a 30 % wrap keeps wobble at 3.4 and 5.6 degrees; a full wrap gives 8.4 and 10.1. Pulling the top and bottom centreline in 15 % (`pin_tb`) at 60 % wrap is best so far: H wobble 3.0, V 6.3, all three crossover losses lower. Side pinch and a 20 mm lead were worse (one solve each).

### 2026-12-16 23:40 Top/bottom expansion delayed on its own (`delay21_*`, `load21d_*`) - QUEUED
- Why: [archive study](../evidence/throat_archive_learning_2026-12-16/README.md). P3 reaches 1.5 x radius in 23-28 mm at the top, the archive's best in about 42 (1-inch scale).
- Change: top/bottom wall points move forward -6, +6 or +12 mm at a quarter of the depth, fading to 0 at the driver and near the mouth. Sides, mouth, lip, depth fixed. Never narrower than the driver.
- Watch: at +12 the P3 top wall goes from 7 degrees at 20 mm to 55 at 60 mm. That is close to the S-bend the owner rejected; prefer 6 or less unless the gain is large.
- Result: pending. `load21d.py read`.

### 2026-12-16 23:10 Loading-aware searches (`load21_*`, `pick21c_*`, `load21c_*`) - SOLVING
- Acoustics lead. Parents: P3-type `#109` (`e250b1ba0352`) and wide P1-type `#181` (`f8b79d95c55b`). Same knobs and limits as `hf21`/`wide21`; new score with the throat mismatch, [details](../evidence/reference_speaker_2026-12-14/LOADING_SCORE_2026-12-16.md).
- Result: wide `#9` (`8968bf98262a`) R at 830 Hz .36 against .22, H 72 wobble 2.7, 66 at 12.7 kHz, V 46, score 6.58. P3: nothing beats `#109` (6.16: H 78 wobble 3.3, 78 at 12.7 kHz, V 64, R .12).
- Cheap ways to load, from the fits: narrower V and corners, and a wall that opens faster at the driver. Added throat loads too but costs about 3 degrees at 12.7 kHz per 3 mm on P3 and per 9 mm on the wide body.
- Folded rear walls: clean re-solves moved the score 0.02-0.06. Not a reason to refuse a horn.

### 2026-12-16 P3 saddle and rear-aligned rollback - SOLVING
- Parent 2376a1d5e4c5. Expect slower V opening and distributed length to improve loading. Check for lost midband control and steering. Actual asymmetric 10-inch saddle, 220 mm, no pinch. Seed 275 x 180 x 128 mm meshed. Lower roll moves forward or back independently of the upper edge in the aligned comparison. Expect less projection than rigid translation for the same exposed return. Acoustic effect unknown.
- P1/P3/N19 pull, reduced roll, P3 upper compensation and fitted pocket variants, negative shell result and full paths in [A12](../evidence/reference_speaker_2026-12-14/DECISION_RECORD.md). [Section comparison](../evidence/reference_speaker_2026-12-14/figures/section_P3_aligned.png). Keep both natural and aligned controls. No claim of 16 kHz support from this screen.

### 2026-12-16 21:15 Outer walls folded behind tight rolled lips - FIXED for new horns
- What happened: an outward offset thicker than the lip's bend radius turns inside out behind the lip. Lips here bend at 2-6 mm. Of 40 horns near P3, 15 were accepted at 8 mm and all 15 folded. `check_self_approach` cannot see it.
- Clean at 5 / 4 / 3 mm: 12 / 18 / 31 of 40 near P3, 11 / 24 / 33 near the P1 start.
- Mesh: 5 mm saves about 5 % over 3 mm. The saving comes from `rear_res_factor` 3.
- Also tried and dropped: thinning the wall along the curl (doubled the mesh) and filling the lip solid (builds on 78 of 80 horns, same mesh size, but a different rear surface). Code kept in `runs/analysis/solid_lip_shell_unused.py`.
- Affected: solves between 18:30 and the end of `hf21_p3_60` on 16 December with `wall_thickness_mm` 6 or 8. Inside faces are right. Clean re-solves of the leaders are queued (`clean21_*`).

### 2026-12-16 18:55 HF-hold search from the P3 body (`hf21_p3_60`, `hf21_p3_50`) - QUEUED
- Who and parent: Acoustics lead; parent P3 = `2376a1d5e4c5`, module `hf_family.py` (`nest_hf_21_v1`), 12 free knobs.
- Change and why: owner wants the high-frequency narrowing fixed. Over about 110 horns solved today, P3 holds H 83 +-3 degrees to 7.5 kHz and 75 at 12.6. P1 gives 62, and P1 with 25-30 mm more throat 56-61. P3 has a slower throat rate `k` (2.65 against 3.26, locked until now), a wider 45-degree wall (31.9 against 24.4) and a 275 x 183 mm mouth.
- Score: `home_nest_hf_12699_w10_v60_v1` and `_v50_v1`, the paired score plus the top-octave drift, H weighted twice V.
- Expected: V comes down from 69 without losing H at 12.6 kHz. Loading may stay weak; if so, throat length trades directly against HF width.

### 2026-12-16 18:35 Wide-box searches and nine probes (`wide21_*`, `probe21_*`) - WORKING
- Change and why: in `pair21_lean_open` the best horns sat on three limits (side angle, waist, height). Limits are now two to three times wider, ten knobs are free, and `open` replaces `waist`: a signed throat angle, from pinch to faster than the driver.
- Probes from the best pinned horn (score v50, 4.39): corner angle -4 degrees **4.26**; opening throat 4.46 and 6.12; side angle 47 4.59, 52 10.09; height 160 4.70; width 380 5.11.
- `wide21_lean_waist`: 3.95 after 63 tries, against 4.39 for 50 in the old box.
- Lesson: check each knob's place in its range during the first 20 solves. Never switch off the pinned-knob stop without reading it.

### 2026-12-16 17:30 Finished sets - SUMMARY
- W (31 wall-law horns): best W14 7.24, W27 7.78 (80 x 50 and 80 x 60, not comparable). They keep 58-78 degrees at 12.7 kHz but wobble 7-15 degrees in the middle.
- L (low horns): 12.8-19.4, failed; vertical falls to 24-43 degrees.
- R1 real ATH BLD 15.74, R2 without pinch 16.12 on our 80 x 60 score.
- P3 saddle CMA: best 4.65, plain P3 4.00. Saddle and throat stretch hurt.

### 2026-12-16 14:16 N15-N20 ATH-style throat from the driver face - WORKED for loading, costs side width
- Who and parent: Acoustics lead; proven horn P1 (`088231143735`), ten-knob module v3 (`rosse_lean_v3`, frozen `proven_family_v3_1aaf138f.py`).
- Change and why: owner rejected the earlier throats, which ran "like a straight cylinder" and then pinched. Now the wall narrows **at the driver face** (20 degrees for a 17 mm waist; the real BLD 28), in one curve. `throat` stretches that curve over its first 80 mm instead of adding a tube. The pinch fades to nothing by 90 % of the depth, so no ridge reaches the side edge.
- Shape checks: ridge 0-0.3 mm at 30-90 % of the depth (N20 1.9 at 30 %; the old pinched horn grew 10 -> 22). N16 half-width 12.7, 11.3, 9.6, 8.6, 8.5, 9.8 mm at 0, 6, 15, 25, 30, 40 mm. All mesh. `figures/lean_ath.png`.
- Result, one solve each, score v50 (P1 = 6.84):

| Horn | Change | Score | H 3-8 kHz | H 12.7 / 16 kHz | Re z 830 Hz | Top leads side |
|---|---|---|---|---|---|---|
| N15 | waist 17 mm | 9.86 | 88-94 | 67 / 46 | 0.24 | 31 mm |
| N16 | + 25 mm throat | 10.31 | 84-91 | 61 / 56 | 0.60 | 31 |
| N17 | + 45 mm throat | 11.07 | 81-89 | 56 / 44 | 2.03, resonant | 31 |
| N18 | N16, corners part way back (`front` 0.4) | 15.45 | 89-100 | 58 / 53 | 0.49 | 31 |
| N19 | N16, side angle 37.3 -> 32.3 | 8.81 | 79-83 | 60 / 52 | 0.76 | 8 |
| N20 | N16, side angle -> 28.3 | **8.38** | 73-77 | 59 / 51 | 0.92 | **-15** |

- Verdict: the long ATH-style throat gives the loading. Fading the pinch out early makes the side wall open faster afterwards, which widens H to about 90 degrees; a narrower side angle cures it, but pushes the side lips forward, against the owner's front-edge rule. No pinched version beats P1 or the plain longer throat (N04, 7.55, v1 module), and none widens the top octave.
- Next: let the optimizer trade side angle, flare, waist, throat and front together (`lean_cma.py`, ready, waiting for the owner). Not solved: how to keep H near 80 **and** the sides back; try less width or later side flare, not `front`.

### 2026-12-16 13:55 N11-N14 fading pinch, module v2 - MIXED
- Change and why: owner wants the constriction to blend into a flat side wall before the left and right edges, and the sides set back.
- Result: N11 (fading pinch, natural front) 9.37, H 86-92 degrees from 2.5 to 8 kHz. N12-N14 (`front` 1: corners pulled back) 53.9, 52.6, 39.9, H up to 126 degrees at 4 kHz.
- Verdict: the fade is the right shape but needs a narrower side angle. Pulling only the corners back fails for the second time (first: N06-N10).
- N13 and N14 still had a straight 20 mm tube before the pinch; replaced by N15-N20.

### 2026-12-16 12:40 N01-N10, proven wide horn with ten knobs - five WORKED, five FAILED (one solve each)
- Who and parent: Acoustics lead; `088231143735` (FAV-010 line) at 1-inch size, `rosse_lean_v1`. Reference P1 is the same horn unchanged: score 6.84, H 75-78 from 1.5 to 10 kHz, V 48-52 from 3 to 10 kHz, H 62 at 12.7 and 52 at 16 kHz, Re z 0.22 at 830 Hz.
- **Longer throat, 30 mm (N04): worked.** Re z at 830 Hz 0.22 -> 0.60; angles within 3 degrees up to 10 kHz. Cost: H at 12.7 kHz 62 -> 56 and some throat resonance. Supports KH-049.
- **Pinch (N01 17 mm, N02 21 mm, N03 13 mm): did not widen the top octave.** H at 12.7 kHz 62 -> 64, at 16 kHz 52 -> 42-43. Loading up to 0.31-0.37; H a few degrees wider at 2 kHz. Not worth it on this body so far.
- Both together (N05): strong resonance, Re z 2.1 at 830 Hz. Worse than either alone.
- **Front edge pulled to "top and bottom lead, corners back" (N06-N10): failed.** H widens to 92-138 degrees at 3-6 kHz, V to 70-90 at 4-5 kHz. The edge was moved by squeezing the corner walls along the axis (up to 50 mm), which opens them. This condemns that **method**, not the front edge itself: it needs narrower wall angles to go with it.
- Scores (v50 unless noted): N01 7.5, N02 7.4, N03 7.8, N04 7.6, N05 8.9, N06 19.5, N07 28.5, N08 49.3, N09 83.4, N10 86.8 (v60).
- Next: keep the proven body and its front edge; use throat length for loading; find another way to hold the top octave, the one clear weakness left.

### 2026-12-16 12:30 Fitted horns, front flush with the box - WORKS, not yet better
- T10 round the 10-inch, 205 mm between centres: loss 2.37 / 2.39 / 2.41 at 900 / 1000 / 1100 Hz with only the lip centres flush, **2.24 / 2.16 / 2.23 with the whole front edge flush**. L15 at 195 mm: 2.17 / 2.24 / 2.28 and 2.11 / 2.12 / 2.18.
- Flattening the front edge of these horns cost nothing. The loss is unusually even across crossover frequency.
- Still behind the best earlier speaker (1.69 / 1.72 / 1.81), but these use horns with the midrange fault of the T set. Repeat with a better horn.

### 2026-12-16 12:10 T01-T15 solved once - MOSTLY FAILED, two promising
- Score `home_handoff_16k_r4*_x18` (lower is better; v50 and v60 are different targets): T09 **7.0** (256 x 160, 60 degrees, no pinch), T15 **7.6** (380 x 178, 60 degrees, no pinch), T06 9.2, T03 9.4, T01 9.4, T04 9.5, T02 10.1, T11 11.5, T12 12.0, T05 12.5, T13 13.2, T07 15.2, T08 15.3, T14 19.6. For comparison the older pinched set reached 10.35 at best after 8 solves each.
- Why: top and bottom walls were straight with a thin lip. Vertical collapses to 33-45 degrees at 4-6 kHz, then balloons; horizontal dips to about 60. Wobble 9-14 degrees against 2 for the proven horn.
- Pinch, matched pairs: T06 beat T05 (9.2 / 12.5); T01 / T02, T03 / T04 and T12 / T13 were slightly better without it. No clear benefit yet. Its top octave stayed wider (59-75 against 50-59 degrees at 16 kHz).
- Longer throat (T07): loading at 900 Hz 1.5, five times the others, but the worst top octave. Keele's rules to the letter (T08): vertical down to 25 degrees at 10 kHz.
- Next: walls that keep opening, as in the proven horn. Base new work on it.

### 2026-12-16 12:05 Fitted horns flush with the box - SOLVING
- Owner: the trimmed horn must sit back, front flush with the box, and may cut into the box (moulded or printed top).
- Built: `recess.py` gives the box a pocket shaped to the horn, open to the front; a 7 mm gap stands for the moulded joint. The rest of the speaker model is unchanged. Rebuilt plain box matches the library box (same volume, areas within 2 %).
- Before: the same horns hung 70-80 mm in front of the woofer.
- Limit: the gap is not a sealed joint, and no horn mounting or frame is modelled.

### 2026-12-16 11:30 T01-T16 wide horns designed from our solved horns - WAITING (one solve each)
- Who and parent: Acoustics lead; wall law `directional_wall_v1` in flat-walled mode, tuned against [what 755 solved wide horns show](typologies/wide_horn_design_rules.md).
- Change and why: the owner found W01-W31 near square and much of L's width to be lip. Measured: L horns used only 45-70 % of their outer width and 73 % of their height. T horns use about 89 % of their height; the spare width is side flare on purpose, against midrange narrowing.
- Pairs with and without the pinch: T01/T02, T03/T04, T05/T06, T12/T13. Width up to 450 mm (owner: soft limit): T11-T16.
- Known flaw: T12-T16 (380-450 mm wide) have a slightly wavy front edge, worst on T14 and T16; the side walls cannot open far enough in that depth.
- Knobs: 19-21 free per horn, each tested to move the wall. Dead ones are locked automatically (`wall_configs.py`, `dead`): depth when top and bottom are straight, pinch breadth without a pinch.
- Expected: vertical wobble 4-6 degrees, better than L; pinch raises loading near 1 kHz; widths above about 330 mm add little.
- Result: none yet. `runs/wall_law_2026-12-16/STATUS.md`.

### 2026-12-16 11:05 L01-L16 landscape set and P1-P5 proven horns - WAITING (one solve each)
- Change and why: owner wants lower, wider horns. 255-370 x 160-211 mm, corners swept back, top and bottom lead 7-28 mm.
- Checks: the first version had a wavy top lip, because lip depth was set by angle round the axis; now set by position across the mouth.
- P1-P5 are archived horns at exact 1-inch size, to see 11-16 kHz for the first time.
- Result: none yet.

### 2026-12-16 10:50 W01-W31 revised before solving: ATH blend, wider waist, longer throat - WAITING
- Who and parent: Acoustics lead; revises the entry below. Nothing had been solved yet.
- Change and why:
  - **Blend.** Our walls went straight after the throat. The ATH wall keeps opening. New knob, 0 = even turn, 1 = ATH type; base 0.5. Control: W27.
  - **Waist 12 -> 17 mm wide.** KH-024, KH-025 and KH-042 point to 17-20 mm. W02 and W26 keep the BLD's 9.6 mm. The search may now open to no pinch; before, it stopped at 19 mm.
  - **Turn rate replaces opening length** as a knob, because a fixed length allowed bends up to 4.7 degrees per mm.
  - **Top and bottom open faster early**, as on the ATH part. Control: W20.
  - **Throat length** 0-45 mm is a knob. W30 and W31 test 25 and 50 mm.
  - Two references go first: the real ATH BLD and the same body without its pinch.
- Expected: R1 against R2 shows what the pinch does on the real part. W30 and W31 raise loading near 900 Hz with the same angles. The blend lowers wobble but may narrow the top octave slightly.
- Shape checks: steepest 1.3-2.4 degrees per mm; all 31 mesh at search size, the 5 woofer-fitted ones also at true size.
- **Owner, 10:54:** the variants look nearly identical and do not resemble our best solved horns; low confidence. Solve each **once** only; no knob test, no optimizer.
- Lesson: one-change-at-a-time from an unproven base teaches little and looks like one horn. Start from solved best horns and make the differences visible.
- Result: none yet.

### 2026-12-16 10:30 W01-W25 wall-angle law, top and bottom lead - REPLACED before solving (see above)
- Who and parent: Acoustics lead; new law `directional_wall_v1`, no parent horn.
- Change and why: owner found the 25 earlier horns had the sides longer than top and bottom. Top and bottom now lead by 13-28 mm (W17, wide mouth: 7); throat narrows to 10-16 mm wide about 40 mm from the driver. Most variants change one idea; W04 has no pinch and W07 has no lead, as controls.
- Shape checks: steepest about 1.4-1.9 degrees per mm (W05: 3.1, pinch close to the driver on purpose); passage area never below 1.01 of the driver exit; CPU mesh passes on the 14 checked at search size and the 5 woofer-fitted ones at true size. `figures/w25_symmetric.png`, `w25_asymmetric.png` in `docs/evidence/reference_speaker_2026-12-14/`.
- Expected: steadier horizontal from 4 to 12.7 kHz than 01-05; better vertical hold from the longer walls.
- Result: never solved in this form. Results of the revised set: `runs/wall_law_2026-12-16/STATUS.md`, `KNOBS.md`.

### 2026-12-16 25 true-pinch horns on the R-OSSE law ("v25") - SOLVING, geometry flaw found
- Change and why: BLD-style native pinch, rectangular mouths, corners opening faster.
- Shape checks: smooth (0.85-1.48 degrees per mm), but **in 16 of 25 the sides reach 7-30 mm further forward than top and bottom**. Not noticed until the owner looked from above: only side-wall and size checks had been reported.
- Result so far (8 solves each, not converged, score `home_handoff_16k_r4v60_x18`): 01 11.18, 02 11.36, 03 10.94, 04 11.72, 05 14.31, 06 11.71, 07 11.63. H (01-05) at 12.7 kHz 57-65 degrees, wobble 9-11; V 72-100 degrees at 16 kHz. A milder pinch (03) was slightly better than a strong one; corners swept far back with fast corner walls (05) was worst.
- Verdict: worse up high than our unpinched horn. Unknown whether pinch, opening speed or body is to blame. Only 3 knobs were searched, too few to say what the family can do.

### 2026-12-16 Pinch options A-D, first drafts - FAILED geometry, fixed
- Gaussian corner lobes in the angle law folded the side-wall centre line; a strong side ridge choked the throat.
- Keep: even cosine laws; solve the pinch strength for a target waist.

### 2026-12-16 v2p horns described as "pinched" (P50, P60) - MISNAMED
- The walls only open (12.7, 16.2, 29.9 mm at 0, 20, 40 mm). The "pinch" knob shapes the flare; it is not a constriction.
- Result: still our best 1-inch horns, 319 and 527 solves, both converged. `88a8041e88b8`: H 76, V 56, wobble 3.7 / 4.0, H 69 at 12.7 kHz. None of 737 such horns holds H above 72 degrees at 12.7 kHz.

### 2026-12-15/16 Lower edge trimmed round the woofer - WORKED for spacing, limited range
- Change and why: pull the lower lip up to follow a 10- or 12-inch frame, bringing the centres closer.
- Result: X08 speaker loss 1.47 / 1.68 / 1.94 / 3.13 at about 840 / 885 / 980 / 1080 Hz with the 10-inch. Pushing the horn 20 mm further forward made every case worse.
- Next: full-model check of the best two (queued).

### 2026-12-01 Track C (36 mm exit, pinch plus flare delay) - PARTLY WORKED, shape rejected
- Result: H about 78 degrees at 12.7 kHz (scaled to 1-inch), but V wobble about 11 degrees.
- The flare delay makes an S-bend of 16.95 degrees per mm; the owner rejected it as too steep. Do not reuse the delay.

### 2026-11-25 to 12-01 Local waists and dents on finished horns - FAILED as BLD recreations
- `throat_sculpt_v1`, `sculpted_rosse_dir_v2p_throat_v1`. See [throat_sculpt.md](typologies/throat_sculpt.md) and [what the operators actually do](../evidence/throat_sculpt_anatomy_2026-11-28/README.md).

### Much longer throat (AudioHorn style) - QUEUED as W30 and W31
- Owner question, 2026-12-16: how do long-throat horns hold about 80 x 50 up high? ATH's published test says length adds loading and leaves directivity alone (KH-049). AudioHorn gives no geometry. (2026-12-29: on our wrapped horn length did narrow the top octave, see the entry above.)
