# G1 Arm D - ten `fav008_roll_v2` star screens (Lane B read-out)

Lane B, 2026-12-12. Ten budget-1 screens ran in `rev6_queue1c` (`g1_*`), one seed design each, all
exit 0, all on brief `home_two_way_80x50_xo900_w500_steady`. **The ten rows are not on one score
identity as run:** the six new `fav008_star/*` configs set `search.fitness: home_w1_v1`, the four
existing `rev55_append_2026-12-11/c1x_*` configs do **not** (their rows carry no `w1_*` terms and
their `objective` is the v11 J, 5.57-10.49). Ranking the ten by the `summary.jsonl` `best_J` column
would therefore rank F against J, which section 4a forbids.

To compare the designs honestly, Lane B recomputed the W1 terms offline from each design's stored
`response.npz` with the production `home_w1_fitness` (CPU, no solve). All ten responses share the
same 24-bin 250-8000 Hz grid, and every W1 plane is `valid`, so the numbers below are one
measurement on one grid.

```
.venv\Scripts\python.exe -c "from hornlab_search.solve import cache as sc; from hornlab_search.search.home_fitness import home_w1_fitness; resp=sc.load_response(r'<design>/response.npz'); print(home_w1_fitness(resp)[1])"
```

## Star read-out (W1, recomputed from stored responses)

| parent | h_exit | v_entry | H mean / rms | V mean / rms | worst-plane | note |
|---|---:|---:|---|---|---:|---|
| A | 0.300 | 0.395 | 75.75 / 4.84 | 56.62 / 3.67 | 4.84 | |
| A | **0.395** | 0.395 | **75.50 / 3.80** | 56.33 / 3.34 | **3.80** | A centre |
| A | 0.490 | 0.395 | 75.51 / 5.78 | 56.42 / 3.73 | 5.78 | h_exit 0.490 is much worse |
| A | 0.395 | 0.300 | 74.83 / 4.24 | 53.65 / 3.88 | 4.24 | only row with V inside 45-55 |
| A | 0.395 | 0.490 | 76.25 / 3.79 | 58.78 / 3.79 | 3.79 | best worst-plane, V pushed out |
| B | 0.300 | 0.395 | 79.00 / 5.68 | 60.73 / 5.54 | 5.68 | |
| B | 0.395 | 0.395 | 78.87 / 4.02 | 60.49 / 5.07 | 5.07 | B centre |
| B | 0.490 | 0.395 | 79.00 / 3.93 | 60.59 / 4.49 | 4.49 | B's best point |
| B | 0.395 | 0.300 | 78.15 / 4.05 | 57.38 / 3.88 | 4.05 | |
| B | 0.395 | 0.490 | 79.64 / 4.51 | 62.95 / 6.43 | 6.43 | worst row of the ten |

## What the star says

1. **Parent A dominates parent B** on both planes' wobble and on V mean (A 56.3-58.8 vs B 60.5-63.0).
   Mean worst-plane across A's five points is 4.49 deg (4.84 / 3.80 / 5.78 / 4.24 / 3.79) against
   B's 5.14 (5.68 / 5.07 / 4.49 / 4.05 / 6.43); A's single bad point (5.78) is still better than B's
   `ve0.490` (6.43) and only slightly worse than B's centre (5.07).
2. **The h_exit effect flips sign between parents.** At A, moving h_exit from 0.395 to 0.490 costs
   1.98 deg of worst-plane wobble (3.80 -> 5.78); at B it gains 0.58 deg (5.07 -> 4.49). A one-factor
   read would conclude the opposite for each parent, so the deferred 2x2 interaction is not academic -
   it is the only way to say whether the effect is a parent property or an interaction. Recorded for
   the owner; not queued (the ten-screen count governs).
3. **V is the problem, not H.** Every row sits at V 56.3-63.0 except `A/ve030` (53.65); the corridor is
   45-55. The A centre's V mean is 56.3, i.e. 1.3 deg outside, and pushing v_entry to 0.490 makes it
   worse (58.8). The star's best *usable* point is therefore `A/ve0.300` (V 53.65, worst 4.24) if V
   must stay in corridor, or `A/centre` (worst 3.80) if a 1.3 deg V excursion is acceptable and the
   speaker gate (|V-50| <= 5) is the binding test.
4. **Nothing here approaches the archive leaders** (worst-plane 1.79-3.08). As expected: these
   screens test h_exit/v_entry contrast at the seed, not the archive ceiling.

## Consequences for the next step

**G1 follow-up config (new, validated):** `examples/typologies/campaign_rev6_2026-12-12/g1/g1_follow_A_hvexit.yaml`
- same `fav008_roll_v2` body, brief and mesh/solve as the screens, parent A, seed = A/centre
  (0.395/0.395), eight body controls free with the screens' own bounds (`g_h_exit_frac` 0.18-0.62,
  `g_v_entry_frac` 0.18-0.55), budget 100, `max_attempts` 300, sigma0 0.05, seed 620213.
- This searches the h_exit x v_entry interaction **continuously** instead of adding ten more screens;
  it is the cheaper way to answer point 2 above.
- Validations from the main checkout 2026-12-13: `campaign_size_policy` rc=0 (brief `d5f27c726b67`),
  `search_preflight` `Result: ok` (no WARN/HARD), `shape_check` 5476 dofs of 8900 / 500 x 390 mm /
  274 mm depth / round coupling, `run --dry-run` OK (24 frequencies, 73 angles, 1024-point balloon,
  estimated 84 s/candidate -> a 100-evaluation screen is ~2.3 h on the TOOLCHAIN M3 estimate).

- The star does **not** produce a promotion candidate and does not reopen Home `fav008_roll_v2` for
  plain polishing - `A/centre` (3.80) and `A/ve049` (3.79) are the only rows under 4 deg and both miss
  the V corridor. The follow-up searches a control interaction, which is what section 4a asks for.
- If the owner wants the discrete 2x2 instead, the missing cells are
  `A/0.300/0.300`, `A/0.300/0.490`, `A/0.490/0.300`, `A/0.490/0.490` (and the same for B); that is
  the 14-screen full 2x2 already deferred, at ~75 s per screen.
- **A-side correction:** the four `c1x_*` configs should carry `search.fitness: home_w1_v1` before
  any further screen is compared with the new ones, or their rows must be re-scored on W1 as done
  here. Their J (5.57-10.49) is not comparable with any F in this campaign.

## Not tested

- One solve per point, at the seed; no optimisation, no replicate, no frequency-grid sensitivity.
- The W1 recomputation uses the stored response's own grid (24 bins, 250-8000 Hz, identical across
  the ten); it does not re-solve and cannot detect a solve-side defect in any individual screen.
- The `A/ve049` "best worst-plane 3.79" is inside the noise of a single solve against 3.80; it is
  not a ranking.
