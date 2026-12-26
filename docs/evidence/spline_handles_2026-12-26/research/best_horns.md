# best_horns (agent report, 2026-12-26, read-only)

Agent output, saved as received. Corrections are in check_repo.md and check_sources.md; they win.

## Summary

**POC horn: `e914a2d42736` (starred FAV-013), not `633722def7dc`.** The example child scores worse than its own parent on W1 (F8 0.714 vs 0.685). 121 distinct stored designs now beat the parent, 117 of them from one run.

`e914` is the same family, starred with a request to fix its high-frequency directivity, and solved to 16 kHz. It holds H 76.3 +-1.6 and V 50.3 +-1.8 to 8 kHz, then H falls 71/53/48 deg at 8/10/12.7 kHz. It freezes as an exact host.

**Expect little gain below 8 kHz.** The fold study's stored +-3 mm arms put the parent, its sibling and the roll horn within about 1.5 mm of a local best for broad wall moves (inferred dF 0.03 or less). Re-solving `e914` unchanged already moves F8 by 0.024. A POC scored only to 8 kHz will probably read as a null.

**Closest precedent, unfinished:** run `b615db` put 8 smooth wall handles on this exact parent. None of 26 candidates beat it, but the search stopped at 27 of 260 and moved 13 body knobs at once.

**Cross-family horns:**
- X08 `570524569ede`: 1-inch exit, holds to 12.7 kHz, unwrapped base of speaker leader wrap051.
- Roll `b2d354d3d0f6`: well loaded, formula stalled.
- Beak `867787ea0441`: positive control; simple edits already cut F8 from 2.05 to 1.75.

**Two traps:**
- Freezing this family with the default shell setting moves the rear wall by up to 2 mm.
- On 36 mm exits the 12.7 kHz angle depends heavily on the source model: 48 or 63 deg on the same wall.

## Report

# Lane C: which horns to re-optimize

**Method.** The published Explorer snapshot (`20261211T140811Z-95790024b1`) stops on 2026-12-11. I added 3,566 newer designs read straight from run folders. F8 is the repo's `home_w1_v1` recomputed from stored responses without the size term (lower is better). "W1" is its H 900-8000 / V 1600-8000 Hz angle and rms wobble. Everything is simulation. No solves were run and no repo files changed.

## 1. Parent and child

| Horn | Solve | F8 | H | V | min Re z |
|---|---|---|---|---|---|
| parent `04d3561b8b20` | screen `20261210T081511Z-screen-cb8e6f` (J 2.003) | 0.685 | 77.5 +-1.77 | 50.8 +-2.14 | 0.86 |
| parent | screen `20261210T151343Z-screen-a366c9` (J 1.989) | 0.685 | same | same | 0.86 |
| parent | `20261211T002017Z-screen-ad8ae2` | 0.685 | copy of the first response | | |
| child `633722def7dc` | screen `20261210T152135Z-screen-619e73` (J 1.953), only solve | 0.714 | 76.9 +-1.57 | 50.3 +-2.31 | 0.84 |

- **Brief correction:** `ad8ae2` is not an 11-knob search result. It holds 2 rows with budget 1, and its parent row is a duplicate.
- The child improves H wobble and worsens V. Explorer's own hold metric mildly prefers the child (3.41 vs 3.50) because its V band starts at the 1763 Hz bin, while W1 interpolates from 1600 Hz. **State which metric is used.**
- The parent was its run's J winner, not its W1 winner (`16bc6f629782`, F8 0.677).
- I found no verify-tier solve of the parent and no child solve above 8 kHz.
- **Parent above 8 kHz** (`.claude/worktrees/hf-research/research_runs/hf_speed_2026-12-11/laneA/A7/6d`):

| kHz | 8 | 10.08 | 12.7 | 16 |
|---|---|---|---|---|
| H | 73.5 | 54.7 | 47.7 | 41.2 |
| V | 46.9 | 35.6 | 42.2 | 40.5 |

- **Beaten since:** 121 distinct designs are below the parent's F8 and 180 below the child's, including near-copies; 117 of the 121 come from `hyb_ba_fit`.

## 2. Has the family plateaued?

Best F8 so far, `sculpted_rosse_dir_v2p`:

| Date | Run | Best F8 | Note |
|---|---|---|---|
| Dec 1 | 89002b | 0.722 | 567 mm wide |
| Dec 10 | a7d662 | 0.701 | |
| Dec 10 | cb8e6f | 0.677 | |
| Dec 11 | f95f7c `hyb_ba_fit` | **0.590** | 11 knobs, 250 evals |
| after | c326f5 (36 evals), others | 0.734 or worse | different starts, sizes or scores |

- Inside `hyb_ba_fit`, best at eval 0/50/100/150/200/249: 0.764 / 0.692 / 0.643 / 0.627 / 0.608 / 0.590. The last gain came at eval 244 of 250.
- `e914` unchanged reads 0.586 (verify), 0.590 (screen) and 0.610 (Boundary Lab engine). The last 0.018 gain is inside that 0.024 spread.
- **Reading [inferred]:** a practical plateau near 1.8 deg wobble, not proven convergence. Nobody resumed this run.

### Is there local headroom?

Fitted from the stored fold-study arms (parabola through -3/0/+3 mm). Rough, because F contains a max().

| Parent | Native F8 | Best stored arm | Predicted best broad H, V or H+V gain |
|---|---|---|---|
| A `04d3561b8b20` | 0.685 | native | -0.018 at V +1.1 mm |
| B `8cebebf89fe7` | 0.776 | native | about 0 |
| roll `cc2df68522be` | 1.191 | native | -0.027 at V +1.5 mm |
| finish `34888304cc02` | 1.026 | 0.896 (V out 3) | large |
| beak `867787ea0441` | 2.051 | 1.751 (H+V in 6) | large |

Converged hosts sit at a local best for broad moves; unconverged ones do not. Localized handles remain untested.

### Closest precedent

`20261212T170210Z-screen-b615db` (`sculpted_rosse_dir_v2p_wall_v1`): the same parent plus 8 smooth wall amplitudes (4 stations, H and V).
- 26 candidates, none better; best 0.774 vs 0.685.
- It stopped at 27 of 260 and searched 13 body knobs jointly, so it says nothing final about handles on a frozen host.
- Read-out: `docs/evidence/campaign_rev6_2026-12-12/science/G4_WALL_SEGMENT.md`.

## 3. Best two per family

Angles are W1 mean+-rms, except rows marked `e` (Explorer hold). HF = widths at 8/10/12.7 kHz. Wall is 3 mm; for the biradial rows that is the rebuild value, not a config field. Rebuild: OK = config loads, hash reproduces, geometry rebuilds; nt = not tested.

```
family|run|hash|F8|H|V|minRe|WxHxD|exit_r|top_kHz|HF_H|HF_V|rebuild
v2p|20261214T164111Z-verify-a058b7|e914a2d42736|0.586|76.3+-1.6|50.3+-1.8|.91|466x311x286|18|16|71/53/48|46/37/44|OK
v2p|20261211T144842Z-screen-f95f7c|0e53d881a4a2|0.600|76.5+-1.8|51.0+-1.7|.85|466x311x280|18|8 (+HF audit)|fails|fails|OK
v2f_finish|20261210T134650Z-screen-09bdbf|a04105a93e64|0.876|75.0+-2.7|49.4+-2.2|.69|509x347x308|18|8|-|-|OK
v2f_finish|20261210T134650Z-screen-09bdbf|d029476d576b|0.894|75.7+-2.8|50.4+-2.3|.69|499x344x291|18|8|-|-|nt
osse_rollback|20261214T174608Z-screen-e27674|2e92fec2ee09|0.966|74.4+-2.4|55.3+-1.8|.36|511x356x214|18|12.7|73/69/63|57/53/59|OK
osse_rollback_X08|20261216T020641Z-screen-3b8eca|570524569ede|1.995|77.9+-3.1|55.8+-4.8|.16|481x305x193|12.7|12.7|75/76/78|53/54/54|OK
osse_rollback_FAV014|20261216T072953Z-screen-b49d9c|8ba2b31adf10|1.857|78.9+-4.3|55.6+-2.7|.14|504x322x196|12.7|12.7|81/81/80|56/56/55|config refused; geometry OK
X08_wrapped|20261217T082301Z-screen-9c004b|20c6d4bc5aec(wrap051)|2.426|77.8+-3.8|57.3+-5.0|.16|472x298x192|12.7|12.7|79/79/77|51/52/49|OK(half)
X08_wrapped|20261217T071859Z-screen-e29fbe|572908822d30(wrap034)|1.64|77.1+-3.0e|54.0+-2.7e|.16|502x318x207|12.7|12.7|76/77/78|54/55/54|OK(half)
fav008_roll|20261210T072022Z-verify-dd7591|a6ea1d432463|1.034|80.8+-2.9|53.3+-3.2|.60|500x390x280|18|8|-|-|OK
fav008_roll_v4|20261214T050951Z-screen-586226/verify|b2d354d3d0f6|1.089|79.9+-3.1|56.1+-2.6|.95|500x390x294|18|16(run b6be2a)|75/67/49|55/53/43|OK
meridians|20261121T142221Z-screen-54497b|10d3504fa3bd|1.059|74.9+-3.4|49.6+-2.5|.91|579x401x397|18|8|-|-|nt
meridians<=510|20261126T140315Z-screen-63ee9e|30f62b1c8fec|1.734|75.4+-5.7|47.9+-3.5|.91|442x341x368|18|8|-|-|nt
rim_beak|20261209T224138Z-screen-b9bc90|867787ea0441|2.053|72.9+-5.0|52.4+-4.6|.44|466x315x214|18|8|-|-|OK
rim_beak|20261209T224138Z-screen-b9bc90|42be26511902|2.075|73.4+-5.4|52.7+-4.6|.41|454x310x210|18|8|-|-|nt
biradial|20261116T090751Z-screen-37b115|9d514b43a507|1.74|76.7+-3.0e|53.9+-5.0e|.32|572x327x223|18|8|-|-|nt
biradial<=510|20261211T142129Z-screen-fcaaa2|a184d65832d5|2.71|74.7+-5.3e|56.5+-6.7e|.19|380x261x162|18|8|-|-|OK
klangfilm_lame|20261126T053226Z-screen-8e286d|e3225da2241d|2.243|74.6+-6.7|53.3+-6.6|.88|395x244x263|18|8|-|-|OK
klangfilm_lame|20261126T120744Z-screen-14d1a6|d8835d40e79c|2.383|74.7+-7.1|55.4+-7.0|.67|562x374x408|18|8|-|-|nt
rolled_section|20261126T012130Z-screen-30b545|50a9fafd6117|2.558|74.6+-4.1|55.7+-8.4|.96|606x403x289|18|8|-|-|OK
rolled_section|20261126T012130Z-screen-30b545|e967fb0e806e|2.797|75.4+-4.0|57.4+-7.9|.94|619x408x279|18|8|-|-|nt
keele_sweep|20261214T045047Z-screen-c3f203|210b55374309|6.82|77.3+-18.6e|53.5+-16.9e|.33|480x299x241|18|16|52/48/54|51/41/57|OK
cd_backbone(rows_bb)|20261125T182231Z-screen-9ad2a2|7698e47ada34|-|73.1+-7.9e|46.7+-10.7e|.98|625x246x255|18|8|-|-|nt
cd_backbone(rows_bb)|20261125T182231Z-screen-9ad2a2|99af030557f0|-|70.9+-4.4e|55.3+-12.7e|.70|418x228x165|18|8|-|-|geometry OK; reseed hash differs
rosse_rect|20261116T145634Z-screen-e4c778|560560538705|0.766|75.5+-2.4|53.3+-2.1|.53|586x379x288|18|8|-|-|FAILS (retired type)
```

**Above 8 kHz**
- No valid 36 mm-exit solve I found keeps H at 75 deg or more to 12.7 kHz. The best is `2e92fec2ee09` at 63 deg.
- **Do not cite `20261214T173647Z-screen-bccf9f`** (the same horn at 75/76/75 on a 36 mm exit). It is a cached 1-inch response: same key, 0 s solve. `e27674` is the real 36 mm solve.
- On 36 mm exits, 12.7 kHz is source-model limited. `2e92` at the same 2 deg exit gives H 63 deg with the automatic source cap and 48 with cap 72 (`20261215T045840Z-screen-2a73f0`). The repo's own audit puts the validity edge at 11.62 kHz.
- Throat edits do have authority there. On the 371 mm sibling `5c54310f27b4`, an H-throat waist (`df6cd7991837`) moved H from 71/55/48 to 84/61/62, but V became 47/33/63. Neither horn holds.

**Freezing as a record host** (inner wall exact in every case that rebuilt)
- Use the native grid points. `record_for_design` resamples to at least 61x65.
- v2p, v2f, sculpted meridians, roll and Klangfilm need `outer_offset: "normal"`; the default `"grid"` shifts the rear shell by 1.4-2.3 mm. osse_rollback, beak and rolled section need `"grid"`.
- Rolled-lip hosts already fail `no_fold_before_lip`, so the record route's host-relative check cannot catch new folds there.
- FAV-015 and FAV-016 neither load nor rebuild with production code. FAV-014 loads once its research-only score id is removed.
- I did not call `launchpad.build_draft`, because it writes into the repo. I repeated its load and seed-hash checks in a temp folder.

## What the owner is invested in

1. **X08 wrapped round the woofer.** wrap051 leads 60 complete speakers (J 2.03) and still leads with damped box air. That lane is already a hand-made local-edit search: the 60 % wrap scored 2.56, adding a top/bottom pinch gave 2.22, and further mixing gave 2.03.
2. **FAV-014 `8ba2b31adf10`**, same X08 line: "Can we try making this a little smaller".
3. **FAV-013 `e914a2d42736`**: wants the high-frequency directivity worked on.
4. FAV-015 and FAV-016 are starred, but the P3 geometry was dropped on 12-17 for corners too far forward.

## 4. Recommendation

**POC: `e914a2d42736`**, config `runs/20261211T144842Z-screen-f95f7c/config.yaml`, 16 kHz baseline `runs/20261214T164111Z-verify-a058b7`.
- Freeze the body and search only the handles.
- Probe each handle at about +-1 to 1.5 mm first. +-3 mm already overshoots on parents A and B.
- Score to at least 10-11 kHz with F8 as a guard; report 12.7 kHz with its source caveat (current `home_w1_12k7_v1` = 2.93).
- Ignore F8 gains under about 0.03.
- Control arm: resume the formula search with equal budget, since it was still creeping.
- Cost: about 33 s per 8 kHz screen; the 45-point 16 kHz verify took 302 s.

**Cross-family**
1. **X08 `570524569ede`** (`runs/20261216T020641Z-screen-3b8eca`, 60 s). Already holds H to 12.7 kHz. Defects are V wobble and weak loading (Re z 0.12 at 830 Hz). It is a quarter model; carrying gains to wrap051 needs half-model handles.
2. **Roll `b2d354d3d0f6`** (`runs/20261214T050951Z-screen-586226`). Family stalled at F8 1.03-1.09. Tests whether handles beat a stalled formula; broad moves say little is left.
3. **Beak `867787ea0441`** (`runs/20261209T224138Z-screen-b9bc90`, 10 s). Positive control: if handles cannot win here, the method is broken. The host grid is only 15x33. The fold study cites an identity refusal for native beak replay; my hash check passed, but I did not reconcile the two.

Optional matched-exit comparison: `2e92fec2ee09` (run `e27674`).

## Key claims

- (measured) The example horn 633722def7dc is the wrong starting host: it is worse than its own parent on W1 fitness (0.714 vs 0.685) because V wobble rises from 2.14 to 2.31 deg, although legacy J and Explorer's hold metric mildly prefer it.
  - home_w1_v1 recomputed from response.npz in runs/20261210T152135Z-screen-619e73 and runs/20261210T081511Z-screen-cb8e6f; docs/evidence/fold_study_2026-12-10/README.md:41 also says no promotion
- (measured) e914a2d42736 (FAV-013) is the best horn of the family and the best POC host: F8 0.586 at verify, H 76.3+-1.6, V 50.3+-1.8, solved to 16 kHz, but H falls 71/53/48/43 deg at 8/10/12.7/16 kHz.
  - runs/20261214T164111Z-verify-a058b7/designs/e914a2d42736 metrics and recomputed home_w1_v1; docs/favorites/FAVORITES.yaml FAV-013 note asks for work on high-frequency directivity
- (inferred) The family has practically plateaued below 8 kHz: the best run fell 0.764 to 0.608 by eval 200 and 0.590 at eval 244 of 250, while the same geometry re-solved three ways spans 0.586-0.610. True convergence is not proven, since the run was never resumed.
  - runs/20261211T144842Z-screen-f95f7c/search.ndjson; e914 re-solves in runs/20261214T164111Z-verify-a058b7 and runs/20261225T073252Z-screen-04e0bc
- (inferred) Broad wall edits have almost no headroom on converged hosts: +-3 mm arms predict at most 0.018 F8 gain for the parent, about 0 for sibling 8cebebf89fe7 and 0.027 for the roll horn, with optima within about 1.5 mm.
  - Parabola through stored -3/0/+3 mm fold_a, fold_b and fold_roll arms (runs dated 2026-12-10), F8 recomputed; rough because F contains a max()
- (measured) Unconverged hosts respond strongly to the same edits: beak 867787ea0441 F8 2.05 to 1.75 (H+V in 6 mm) and finish 34888304cc02 1.03 to 0.90 (V out 3 mm).
  - Stored fold_beak and fold_finish arms from 2026-12-10, home_w1_v1 recomputed offline
- (measured) A wall-handle search from this exact parent already exists and is unfinished: 8 smooth wall amplitudes plus 13 body knobs, 26 candidates, none beat the seed (best 0.774 vs 0.685), stopped at 27 of 260.
  - runs/20261212T170210Z-screen-b615db/search.ndjson; docs/evidence/campaign_rev6_2026-12-12/science/G4_WALL_SEGMENT.md
- (measured) No valid 36 mm-exit solve found keeps H at 75 deg or more to 12.7 kHz; the best is 2e92fec2ee09 at 63 deg. The 36 mm run showing 75/76/75 is a cached 1-inch response and must not be used.
  - runs/20261214T174608Z-screen-e27674 (uncached, 67 s solve) vs runs/20261214T173647Z-screen-bccf9f (cached true, 0 s, same key as the 12.7 mm run 12ddf7); docs/evidence/acoustic_audit_senior_review_2026-12-14/CACHE_COLLISION_AUDIT.md
- (measured) On a 36 mm exit the 12.7 kHz angle depends heavily on the source model: the same wall at the same 2 deg exit reads H 63 deg with the automatic cap and 48 deg with cap 72, so a POC should not be judged on that bin alone.
  - runs/20261214T174608Z-screen-e27674 vs runs/20261215T045840Z-screen-2a73f0 (cap value read from the run name src2x2_S01_a2_cap72); docs/evidence/campaign_rev6_2026-12-12/science/HF_METRIC_AUDIT_2026-12-24.md puts the validity boundary at 11.62 kHz
- (measured) All four recommended hosts load, reproduce their hash and freeze with zero inner-wall error, but v2p and roll hosts need outer_offset 'normal'; the default 'grid' moves the rear shell by about 1.7-2.2 mm. X08 and beak need 'grid'.
  - CPU rebuild test via load_config, DesignSpace.from_config, record_body.spec_from_record and resolve_grid, compared with each family's own outer points
- (measured) For rolled-lip hosts the record route's fold check is inert, because the unedited host already fails no_fold_before_lip and validity is judged relative to the host. A spline field needs its own fold guard.
  - edits.validity(host) run on e914, 04d3, 6337, 2e92, 5705 and b2d3; rule in hornlab_search/design/generators/record_body.py apply_knobs
- (measured) The owner's current investment is the X08 horn wrapped round the woofer: wrap051 (20c6d4bc5aec) leads 60 complete speakers at J 2.03, and local pinch edits helped get there (2.56 to 2.22 for one top/bottom pinch).
  - runs/wrap_speakers_2026-12-17/STATUS.md; docs/evidence/reference_speaker_2026-12-14/QUEUE_REVIEW_2026-12-17.md; docs/ACTIVE_STATE.md entry 2026-12-26 01:36

## Gaps

- The published Explorer snapshot ends 2026-12-11; later designs were read from run folders, not the live index (live.db was not opened).
- F8 was recomputed only for rows with an Explorer fit under 20 deg (or a 12.7 kHz fit under 40), so the 'designs that beat the parent' counts exclude anything filtered out there, and they include near-copies.
- The child 633722def7dc has no solve above 8 kHz that I could find, and the parent has no verify-tier solve that I could find.
- Whether localized handles (rather than broad H/V bumps) have headroom on a converged host is unknown; no stored experiment isolates them on a frozen body.
- No fold-study arms exist for e914a2d42736 itself; its small headroom below 8 kHz is inferred from its relatives.
- The +-3 mm parabola is a crude local model. F contains a max over planes, and optima near 1 mm lie well inside the probe spacing.
- Wrap and nest horns were solved to 12699.0 Hz, just under the 12699.21 Hz edge of home_w1_12k7_v1, so the official 12.7 kHz score returns 'unsupported'; I used Explorer-style hold numbers for them.
- Rows marked nt in the table were not individually rebuild-tested.
- The second e914 verify at epw 8 (runs/20261214T164853Z-verify-cc4c41) has a mesh but no response, so it gives no convergence check.
- The fold study cites a separate identity refusal for native beak replay (closeout_2026-12-10/beak_identity.md). I did not open it; my own hash and rebuild check on 867787ea0441 passed.
- 0e53d881a4a2 is in the high-frequency audit cohort where 21 of 21 designs failed; I did not read its individual widths.
- Installed-speaker effects of re-optimizing e914 were not assessed. An earlier repo audit reports almost no correlation (+0.02) between horn-only F and the installed speaker score.
- A background check for run folders unique to the frozen runtime copies did not finish; the two that completed (rev6a, rev6b) had the same folder counts as the main runs directory.
