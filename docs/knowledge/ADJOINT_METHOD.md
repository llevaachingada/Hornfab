# Adjoint shape optimization ("send the wave back")

**What it is for:** finishing a horn that already works. One solve shows what every spot of the wall does to the beam and the loading, so any number of wall movements can be tuned at once.
**Status 2026-12-29: works in simulation, scratch code, not a project module.** One horn confirmed on the GPU. No print, no measurement. Knowing this page authorizes no solve, no scoring change and no solver change.
Labels: **M** measured in our own solves, **C** calculated, **P** published, **I** inferred.

## Decision tree: search, handles or adjoint?

Ask in this order and stop at the first match.

| # | Question | If yes |
|---|---|---|
| 1 | Does the mouth or the throat rule the goal out? Lowest frequency a mouth holds a beam: `sin(half angle) = 3.79 / (k x mouth size)` (C) | **Change the size first.** A few millimetres of wall cannot fix it. 311 mm of height cannot hold 50 degrees below about 1.6 kHz |
| 2 | Is loading the problem? | **Add throat length first** ([KH-049](claims/KH-049_throat_extension_loads_without_changing_directivity.md)), then use the adjoint to win the beam back |
| 3 | Is a new horn type wanted, or is there no good start yet? | **Formula search** (CMA, CMA-ME, archive). The adjoint only walks downhill from where it starts |
| 4 | Are there four or fewer knobs, each with a clear job? | **Normal search.** The adjoint gains little |
| 5 | Is a wall soft, absorbing, porous or vibrating? | **Stop.** The formula below is for rigid walls only |
| 6 | Has a good horn stopped improving? Many free parts, or not symmetric? Must beam, loading and shape rules be traded against each other? Do horn, woofer and box affect each other? | **Adjoint** |

Working rhythm: **search finds the valley, the adjoint walks to its bottom.**

## Names

| We say | Technical term |
|---|---|
| Wave out | Forward solve |
| Wave back, returned wave | Adjoint solve |
| Wall map | Shape sensitivity, shape gradient |
| Move the wall, solve, repeat | Gradient-based shape optimization |
| Driver and listener can swap places | Reciprocity. It makes our adjoint a real sound wave |

Not the same: **topology optimization** adds or removes material anywhere. **Finite-difference probing** (one solve per handle) is what the handle searches do. A search over "field-first" walls is the idea that failed, see below.

## How it works

1. **Wave out.** The driver plays. Keep the complex wall pressure `p`.
2. **Wave back.** A point source at the listener plays, driver silent. Keep the complex wall pressure `q`.
3. **Combine.** Pushing the wall outward by `dn` changes the sound at the listener by
   `sum over the wall of dn x (k^2 p q - grad p . grad q)`, gradients along the wall.
4. **Loading needs only wave out:** there `q = p`.

**Neither wave alone says where to push.** A spot matters only where both are active.

| Topic | What we do |
|---|---|
| Frequencies | 23 from 826 Hz to 12.7 kHz, one pair of waves and one map each. One set of wall moves must serve all of them, so the optimizer works on all maps together. Then a check on 45 or more frequencies, half of them in between |
| Listening angles | All angles share one factorization per frequency. Listen in 12 or 13 directions around the axis: a wobble moves to any direction nobody listens to (M) |
| Distance | 10 m, as in our scoring. The change is used relative to the sound already there and to the axis, so distance mostly cancels. 10 m against 23 m moved the beam by 0.5 degrees at most (M, earlier audit) |
| Phase | Kept everywhere. The part of the change in step with the sound already there makes it louder or quieter, the part a quarter cycle off only shifts its timing. For the beam only loudness counts and the listener's phase stays free. For the crossover horn and woofer are added with phase |
| Curved triangles | At 6 elements per wavelength read the wall pressure with a curved fit, not per flat triangle (M) |

## Rules learned

- **Step size:** 3 to 4 mm at most, 2.5 mm near the driver on a raw start. Then solve again. **On W1 (1-inch) 3 mm failed above 9 kHz, 0.5 and 1 mm near the driver held to 12.7 kHz** ([ledger L41](../evidence/field_first_2026-12-29/LEDGER.md)). Solve the horn alone after every step at half **and** full size, about 40 s each, and keep the better one: on a longer throat the full step was wrong at 12.7 kHz only, half was right ([ledger L42](../evidence/field_first_2026-12-29/LEDGER.md)).
- **Stop** when the real gain is under half of the predicted gain twice, or under 0.02.
- **Watch enough frequencies.** One step with only two above 8 kHz failed: predicted 1.97, solved 3.73.
- **Shape rules must cover the whole surface.** A free wall finds every hole in a rule. A dent limit on the centre line moved the dent 30 degrees sideways.
- **Always slice** the result with `tools/horn_sections.py`.
- **Ask for the price of a wish before giving it up.** On FAV-013 a steady diagonal and shallower dents cost almost nothing, loading above about 0.55 at 826 Hz cost a lot.

## What it has done (simulation)

| Horn | Before | After | Checked by |
|---|---:|---:|---|
| FAV-013 working horn, home score, fine check | 0.762 | **0.463** | GPU |
| Same, diagonal wobble | 5.0 deg | **1.9 deg** | GPU |
| Same, lowest throat resistance | 0.43 | **0.56** | GPU |
| Textbook 80 x 50 start | 6.46 | **1.33** | CPU |
| Wrapped horn, short: complete speaker, December score | 2.03 (`wrap051`) | **1.80** | CPU |
| Wrapped horn, 40 mm longer throat: resistance at 826 Hz | 0.16 (`wrap051`) | **0.39** | CPU |

The handle search needed 33 more solves to take the same working horn from 0.76 to 0.71. Cause (predicted from one solve): 15 handles reach about 0.69, 63 about 0.49, 123 about 0.44.

**Trust checks:** 12 old GPU probes predicted from one solve, correlation 0.999. Five real wall moves: off by under 1 % at 1 and 4 kHz, 3 to 5 % at 12.7 kHz. Whole speaker with crossover: score predicted within 0.02 for steps up to 3 mm, 0.06 for one of 7 mm.

## What does not work: picking the wave and drawing the wall

A rigid wall must stop the air at every instant, so loudness **and** timing must both have zero slope across it. A beam that fades toward its edge breaks the first condition. Only flat, cylindrical and spherical waves keep the same rigid walls at every frequency, which gives tubes, wedges and cones ([KH-053](claims/KH-053_field_first_wall_does_not_exist.md)). Do not reopen this without a new argument.

## How to run it today

| Need | Where |
|---|---|
| Quarter horns (symmetric), CPU | `docs/evidence/field_first_2026-12-29/scripts/three_d/` |
| Half horns and complete speakers, CPU | `docs/evidence/field_first_2026-12-29/scripts/wrap/` |
| Wall map on the GPU with **today's** solver | Pilot `gpu_map.py`, job `map_pilot` in the [GPU batch](../handoffs/gpu_runs_2026-12-29/README.md). A 20 mm pulsating ball at 10 m stands in for the listener. **Passed on the owner's GPU** 2026-12-29, 1 to 4 % from the CPU map ([ledger L39](../evidence/field_first_2026-12-29/LEDGER.md)) |
| Freeze a finished wall as a project config | `gpu_config.py` and `wrap_config.py` in the two script folders |

The scripts are the record of the tests: paths point to the cloud session that wrote them, and they need edits to run elsewhere. They contain their own scratch assembly code. **Hard rule 2 still holds: do not copy that into `hornlab_search/`.** A project module would use the solver's wall pressure output (`surface_traces`) and only multiply two pressures. That step waits for the owner ([plan](../evidence/field_first_2026-12-29/PLAN.md)).

## Open question: does this explain the ripples of Solana and SAWMOD?

The owner suspects it. **Not tested, do not state it as a fact.** Evidence for and against, and a four-solve first test: [ripples and the two waves](../handoffs/meh_research_2026-12-31/02_RIPPLES_AND_TWO_WAVES.md). A horn with open holes is also outside what has been checked here, because a hole is not a rigid wall.

## Limits

- Three horn families, one goal (80 x 50), ideal flat source. A real driver's exit wave matters most in the top octave.
- It finds the nearest good shape, not the best one.
- **It reaches the target you give it, right or wrong.** Consider first whether that target fits the horn's job, or ask the owner: a horn over a woofer should open toward that woofer near the crossover, H and V, while the home score holds H from 900 Hz and would close it ([which score fits the job](SCORING_REFERENCE.md#which-score-fits-the-job)).
- The home and speaker scores decide what it optimizes. The speaker score allows one shared EQ of 6 dB and so punishes a well-loaded horn ([ledger L33](../evidence/field_first_2026-12-29/LEDGER.md)).

## Who did this before

The method is standard. We did not invent it.

| Work | What it shows | Read |
|---|---|---|
| Udawalpola, Berggren 2008 | Adjoint horn optimization for efficiency **and** directivity, 2D. Forcing directivity cost much efficiency. The closest older precedent for our goal | abstract |
| Noreland and others 2010 | A horn from this method, built and measured close to the ideal throat impedance. No beam target | sections |
| Schmidt, Wadbro, Berggren 2016 | 3D horn, 1,762 design variables, efficiency only | sections |
| Yedeg 2016 | Prepares and verifies the adjoint gradient for thin structures inside a horn, aimed at directivity. **Shows no optimized horn** | sections |
| Bernland, Wadbro, Berggren 2019 | Compression driver phase plug, adjoint and level set. Says an adjoint solve is needed because source and output are not in the same place, the same reason our loading map needs none | sections |
| Takahashi and others | Same formula for hard objects in 3D with boundary elements | sections |
| Hipperson, Hargreaves, Cox 2026 (JAX-BEM) | Horn directivity through a differentiable boundary element solver | sections |
| Lu, Vuckovic 2012 | "Objective first" in photonics: the wave-first question, with the same early problems | sections |

Not found in a limited search: beam in many directions, throat loading, shape rules and a woofer crossover in one adjoint step. That is absence from our search, not proof that nobody has done it.

Records: [sources.yaml](sources.yaml). Claims: [KH-052](claims/KH-052_wall_sensitivity_from_two_wall_pressures.md), [KH-053](claims/KH-053_field_first_wall_does_not_exist.md). Route: `adjoint_shape_optimization`. Full record: [findings](../evidence/field_first_2026-12-29/FINDINGS.md), [ledger](../evidence/field_first_2026-12-29/LEDGER.md), [wrapped horn](../evidence/field_first_2026-12-29/WRAPPED_HORN.md). Plain-language report with pictures: [doc](https://claude.ai/artifact/7Rqu4EheRpNmQ5LK94TA2F).
