# 01 One method: handles and the returned wave

**For the agent who builds on this. 2026-12-31. Reading and thinking only.** Labels as in the [README](README.md): **M** own solves, **C** calculated, **P** published and read, **I** inferred.
Read at these commits: `main` [`5fbc447d`][main], wave-back [`8d9062ab`][w], one surface [`da9b8754`][o], SAWMOD and multiple entry [`407c8953`][s], Lensguide [`14376849`][l].

## 1. The shared equation

Listener `x`, wall point `s`, normal `n` into the air, handle `i` that moves the wall by the field `B_i(s)`:

```
d p(x) / d h_i  =  - integral over the wall of  (B_i . n) * ( k^2 p q_x  -  grad p . grad q_x )

p    wall pressure, driver plays                     "wave out"
q_x  wall pressure, a unit point source at x plays   "wave back"
```

- The bracket is the **wall map** `S`. It does not know about handles. `B` is the **handle**. The slope table is `J = S . B`.
- [`handle_search.py`][hs] estimates the same `J` by moving one handle and solving again: `J_i = (sound after - sound before) / h_i`.
- For throat loading `q = p`, so that row costs nothing (KH-052).
- Same formula in print for hard objects in 3D with boundary elements: Takahashi and others 2021 (P).

**A name to keep straight.** Most papers send back *one* wave per goal, weighted by what they want, and get one slope per handle. We send one wave per *listener* and keep the whole table. That costs more right-hand sides and buys something we need: the goal can change afterwards without a solve. With a direct solver the extra right-hand sides are cheap (I). Keep it this way.

## 2. Side by side in the code

| | Handle search | Wave-back, horns | Wave-back, one surface |
|---|---|---|---|
| Code | [`handle_search.py`][hs], families `record_handles_v1`, `_lip_v1`, `_corner_v1` | [`three_d/`][w3], [`wrap/`][ww], [`tune12.py`][t12] | [`tune_surface.py`][ts] |
| Movement | 4 or 5 cubic B-splines along the wall x H, corner, V | Cubic B-splines along the wall x cos(2j phi), up to 131 | Round bumps, 42 mm, about 180 places x 3 directions |
| Slopes | 12 to 21 probing solves | One map | One map |
| Between steps | Broyden update of `J` | New map every step | New map every step |
| Extrapolation | Linear in pressure relative to the axis | Logarithm of pressure | Linear in pressure |
| Step chooser | CMA on the linear model, box limit | Least squares, limit per wall point | Least squares with the crossover inside |
| Stored | One response per solve | Slopes for its own bumps only (`tune12.py`) | Both waves |

## 3. Proof that they are the same thing (M)

- One wave-back solve on one solver predicts 12 archived GPU nudges: correlation 0.999, slope 0.98, typical miss 0.012 where the score moved 0.27 ([ledger L12][ledger]).
- The map explains the stall of the handle search. Predicted reach on the working FAV-013: 15 handles 0.69, 63 handles 0.49, 123 handles 0.44. The search with 15 ended at 0.71 after 33 more solves (L15, spline L26).
- The first optimizer step of the archive: solved change -1.375, predicted -1.305 (L12).

So the merge has already happened in scratch code. What is missing is the merge in the project's own tools and in the way we choose handles.

## 4. Improvements, with a test for each

**A. Keep the two waves.** `tune12.py` stores slopes for its 131 bumps and throws the wall pressures away. A new handle layout, a port or another driver shape then needs a new map. Store `p`, all `q_x`, mesh hash, frequencies and the sign convention. About 34 MB per horn at 5,000 points, 23 frequencies, 37 sources (C). Local store, checksum in the repo.
*Test:* rebuild the stored slopes from the stored waves, equal to 1e-6.

**B. All listeners in one solve.** `tune12.py` starts a new solve for each of 37 sources: 845 s for W1 (M). `tune_surface.py` hands Boundary Lab 25 sources in one project: 9 s per frequency against 75 on four cloud cores (M). Use that route for horns too. Our own fork takes at most 8 tags per solve by contract.
*Test:* `map_reference.npz` of the [GPU batch][gpu], same gates as `map_pilot`.

**C. Let the map choose the handles.** This is the "exactly where" question. Today the places are fixed first.
1. Make a large library of candidate bumps: many places, three widths, plus front edge and throat length.
2. For each, read the best gain alone within its limits.
3. Add the best one, fit again, repeat. Stop at 90 % of the gain of the full library.
4. Pick again after every step.

NASA does this for wings: start with few controls, add where the slope is largest, refine when progress drops to a fifth of its best rate (P). With B-splines a new control point can be added without changing the shape (knot insertion, P, abstract).
*Free test, no solve:* the stored maps of W1, W2 and W3 hold 131 bumps each. How many are needed for 90 %? **Go on if 30 or fewer.** Fewer bumps also mean fewer ripples in the wall.

**D. Limit steps by wavelength.** `k x move`, k = 2 pi f / c:

| Case (M) | Move | k x move | Held? |
|---|---:|---:|---|
| W1, near the driver, 12.7 kHz | 0.5 and 1 mm | 0.12, 0.23 | Yes |
| FAV-013, near the driver, 12.7 kHz | about 1.5 mm | 0.35 | Yes |
| One surface, up to 2 kHz | 10 mm | 0.37 | Yes, twelve steps |
| W1, 15 mm longer throat, 12.7 kHz | 1 mm | 0.23 | **No.** Half the step held. A new wave shape starts there |
| W1, near the driver, 12.7 kHz | 3 mm | 0.70 | **No** |
| One surface, up to 2 kHz | 26 mm | 0.95 | **No** |

Proposal (I): at most 0.35 at the highest frequency where the map says that spot still matters. Keep the rule "solve half and full step, keep the better one".

**E. Logarithm or linear, by job.** Near a null the logarithm runs away, on the main beam the linear form misses growing phase. Published work on wave imaging says the same: the log form suits forward travel, and it breaks at zeros of the field (P for the first half, I for the second). Proposal: logarithm for one driver's main beam, linear when horn and woofer are added and below -15 dB.
*Free test:* predict the steps of W1, W2, W3 again both ways from the stored maps and compare with the stored solves.

**F. Fewer maps.** Take the handle search's good idea into the new loop: after a normal solve, correct the table (Broyden) instead of making a new map. New map only when the real gain falls under 70 % of the predicted one (I).

**G. Worst frequency last.** DTU found that aiming at the worst frequency gives the widest band and the smoothest result, averages need hand-tuned weights (P). `tune_surface.py` already has the switch (`worst`). Use it in the last step.

**H. Free robustness.** From the stored waves, no solve:
- **Print error:** expected change in dB for a random skin error of a given size and length. A picture of where the print must be exact.
- **Driver shape:** the sound for any exit wave is the sum of `q_x` over the driver disc times that wave. This answers "does it survive a real driver?" for beam and level.
- **Damping:** `p x q_x` shows where a patch of felt would be heard (P, for absorbing patches).

**I. Surfaces that are real CAD.** Results are grids of points today. Fit a B-spline surface with few control points and use those points as handles. STEP export is then exact. For the one-surface speaker, where horn, lip and guide meet, a subdivision cage does the same job: it is a B-spline wherever the cage is regular, and it has been used for acoustic boundary elements (P, abstract).

**J. A permanent slope test.** The Salford group that built a differentiable solver names checking the slopes as its most important open work (P). We have the check, but only in scratch: push a wall 0.5 mm, solve, compare. Make it a gate for every new geometry type.

**K. No-go zones inside the step.** The tuner only knows what we write down. On the *open* first body it pulled the horn's lip 15 mm over the cone, because nothing forbade it (C, [`free_view.py`](scripts/free_view.py) on the stored mesh). Whatever a person would refuse has to be a limit in the step chooser, not a remark afterwards: free view of the cone, clearance to the driver, wall thickness.
*Free test:* run one step on a stored map with the zone on and read what it costs in predicted dB.

## 5. One shared tool

The map formula sits in eight script files, two of them identical, and the step chooser in seven. Proposed split. **Names are proposals; `01_CONTRACTS.md` is frozen, so this needs the owner's yes.**

| Part | Does | Take from | Gate |
|---|---|---|---|
| Waves | One solve with drivers and listeners, writes the wave file | `tune_surface.py` `solve_part` | Driver to listener = listener to driver within 2 % |
| Map | Two pressures to slopes, curved reading of the wall | `gpu_map.py` `WallMap` | 12 archived nudges: correlation 0.98 or better. Moved walls: 5 % at 8 kHz, 8 % at 12.7 |
| Fields | Bumps, our handle families, edges, length, ports | `flex.py`, `tune_surface.py`, `record_handles_*` | Zero movement gives the start shape bit for bit |
| Rules | Edges, trench, dents, clearance, wall thickness | `tune12.py`, `fs.py`, `tune_surface.py` | The project's own `horn_sections.py` agrees |
| Step | Least squares with rules and crossover inside | `fs.py`, `tune_surface.py` | Predicted against solved, stored cases |

- `handle_search.py` gets one switch: fill `J` from the map instead of from probing solves. That is the smallest possible merge, about one function (I).
- **Do not port** `fast3.py` or any own assembly. Hard rule 2 holds. The tool only multiplies pressures.
- Stages 1 to 3 of the wave-back [plan][plan] already say most of this. This page adds A, C, E, F, H, I and K.

## 6. What not to do

| Idea | Why not |
|---|---|
| Free material (topology) for the horn wall | The Boundary Lab author tried it for a waveguide and got jagged shapes ([spline findings](../../evidence/spline_handles_2026-12-26/FINDINGS.md)). Good inside boxes, poor on a wall we must print clean |
| Differentiate the whole solver | 948 elements took about 100 GB (P). Two wall pressures give the same slopes |
| Reopen "draw the wave, then the wall" | Settled (KH-053). Only thin channels escape it (KH-060) |
| Use the map on soft or vibrating walls | The formula is for rigid walls |

[main]: https://github.com/llevaachingada/Hornfab/tree/5fbc447d8599b9e96db6032a1401238832afd0d2
[w]: https://github.com/llevaachingada/Hornfab/tree/8d9062ab336529b337b05f307390eb0c3cc6562e
[o]: https://github.com/llevaachingada/Hornfab/tree/da9b875431db335f14c85fdfb96a23911082f8fc
[s]: https://github.com/llevaachingada/Hornfab/tree/407c8953f8703dd670965f2f30ab07f39b95bd39
[l]: https://github.com/llevaachingada/Hornfab/tree/14376849f4b76ec5510a7acd88cae5a30bf96c4b
[hs]: https://github.com/llevaachingada/Hornfab/blob/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/evidence/spline_handles_2026-12-26/scripts/handle_search.py
[w3]: https://github.com/llevaachingada/Hornfab/tree/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/evidence/field_first_2026-12-29/scripts/three_d
[ww]: https://github.com/llevaachingada/Hornfab/tree/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/evidence/field_first_2026-12-29/scripts/wrap
[t12]: https://github.com/llevaachingada/Hornfab/blob/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/handoffs/two_way_six_2026-12-29/scripts/tune12.py
[ts]: https://github.com/llevaachingada/Hornfab/blob/da9b875431db335f14c85fdfb96a23911082f8fc/docs/evidence/one_surface_2026-12-27/scripts/tune_surface.py
[ledger]: https://github.com/llevaachingada/Hornfab/blob/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/evidence/field_first_2026-12-29/LEDGER.md
[gpu]: https://github.com/llevaachingada/Hornfab/tree/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/handoffs/gpu_runs_2026-12-29
[plan]: https://github.com/llevaachingada/Hornfab/blob/8d9062ab336529b337b05f307390eb0c3cc6562e/docs/evidence/field_first_2026-12-29/PLAN.md
