# Home 80 × 50° reseed campaign

Each plane holds its own constant angle. The allowed angles are 75–85° H and 45–55° V, with equal weight. H is scored from 900 Hz, V from 1,600 Hz. The v11 strict constancy term penalizes frequency-dependent beamwidth even inside the window. In the production term check, constant 46° and constant 50° V both cost 0.000 J, and alternating 45°/55° costs 1.515 J. See the [scope and crossover goal](../home_goal_2026-12-08/README.md).

The promotion target is at most 3° RMS wobble around each plane's own angle at no more than 500 mm width. The soft product box is 500 × 390 × 300 mm, with 130% candidate limits and the standard size5 penalty. Crossover loading and woofer integration remain separate measurements. The campaign uses stored screen loading to select leads and measures horn-alone acoustics.

## Archive audit and seeds

The [audit CSV](audit.csv) covers 755 run folders from November 20, including nested runs with execution metadata and excluding verify-only logs. It counts 11,801 valid records including cache hits. 80 lack the home-band coverage needed for the angle/wobble comparison. 644 configs had no active constancy, 106 did, and five were unresolved. The audit represents a point-in-time view of live runs.

[Explorer shortlist and replay](shortlist_replay.md) applied the Explorer home fit and folded similar results within each generator kind, considering widths up to 600 mm. 85 of 98 selected stored responses replayed completely. Four had source-config errors and nine used incompatible drivers. 13,243 of 44,601 width-filtered Explorer observations lacked a usable home-fit grid. Replay preserves historical physical setup and size-feasibility, so those scores do not certify the new envelope or a compact rebuild.

| Search | Archive start | Why it is in the campaign | Seed mesh W × H × D (mm) |
|---|---|---|---|
| Sculpted R-OSSE, two CMA runs | `48a606bb82e8`, `770578deb98f` | Best compact measured lead and a smaller second geometry. Both already hold H and V within the allowed angles on stored bins. | 400 × 330 × 251; 360 × 337 × 258 |
| FAV-010 sculpted meridians, two CMA runs | `29362ea758c4` | Most relevant favorite with both angles already in range. Reduced aperture scale, then two random CMA starts at the same compact geometry. | 500 × 384 × 370 |
| FAV-004 2-inch rollback | `d5667867185e` | Steadiest favorite and stronger stored loading around 900 Hz. The angle levers must bring H up from 63° and V down from 57°. Excess height is charged by size5. | 492 × 442 × 258 |
| FAV-009 beak | `ade407ab4ebf` | Compact with V in range. Body angle and timing levers can address H below 75°. Stored minimum loading is lower than the other favorites. | 449 × 319 × 216 |
| FAV-007 native OSSE | `ce14b43d58c8` | Compact, with steady V and robust stored loading. A wider early-wall search tests whether its narrower 59° H can be increased. | 389 × 352 × 301 |
| FAV-010 directional finish | `78aebda49ba6` | Alternate finish with a different active parameter set. Reduced W/H while retaining the throat and terminal recipe. | 498 × 384 × 370 |

The archive-leading `0d74864c61c2` used retired `rosse_rect` and failed current config admission. The running night already covers FAV-008 and Crowe-X. Archived angles and loading belong to the source geometries, and the resized variants will get their own screen measurements. The [three-view contact sheet](seeds.png) shows the actual meshed starts.

## Queue and readout

The detached controller was verified waiting on the active audit runner at 22:04 Eastern on December 8. The running audit file's SHA-256 matched immediately before and after the launch. See the [launch record](launch.log).

[Night plan](night.yaml) runs eight stock CMA searches with 100 valid evaluations each, followed by six conditional scalar TuRBO and verify pairs. The summed job timeouts are about 14.6 hours, excluding runner overhead. Shorter arms, refusal watchdogs, and holds can reduce elapsed time. Historical screen medians ranged from roughly 11 to 62 seconds per evaluation on 18-bin grids. The new grid and candidate DOF can change those rates. Seed RNGs and dimensions live in the configs. R-OSSE and the compact FAV-010 meridians are predicted to show improvement before eval 50 and finish above 90% valid geometry. We expect a slower, size-constrained recovery in the FAV-004 and FAV-010 directional-finish boxes, where the starting geometry already pays a size penalty.

The stock study geometry probe recognized the native OSSE provider. The grid kinds were unavailable on that route. The campaign adapter uses the existing scalar benchmark TuRBO arm through the same production evaluator and resolved config as the corresponding CMA. It requires at least 100 unique, hash-round-trippable rows from a single new CMA run. It holds BO if no 500 mm-or-smaller candidate reduces the larger plane's measured RMS by at least 0.5° relative to that run's seed without increasing the total angle miss. Each admitted TuRBO arm gets up to 100 additional valid designs. A timeout or trust region stop can reduce that count.

Verification takes the top three distinct screen designs per family across its CMA and any TuRBO run, prioritizing width and angle eligibility and then wobble. It uses the brief's finer frequency grid in verify mode and reports width, height, depth, both angles and their RMS. The detached run writes the family table to `runs/nights/reseed_home_2026-12-08/reseed_results/README.md`. Its per-family JSON retains each screen and verify result.

The [geometry follow-on](GEOMETRY_FOLLOW_ON.md) records the documented larger-radius rollovers, RX/ATH mechanisms and X-shape results, with matched comparisons to stage after verified parents exist.

## CPU evidence

- [Resolved size policy](size.log), [screen meshes and round driver fit](shape.log), [verify meshes](verify_shape.log), and [complete night dry run](dry_run.log).
- [Search economy A](economy_a.log), [search economy B](economy_b.log), [directional finish](economy_finish.log), and [native OSSE mesh sampling](economy_native.log). The historical configs use other score identities, so production preflight could not estimate their acoustic basin spread under this brief. The configs use a normalized sigma of 0.10 and bounded angle levers. Neither the geometry samples nor the historical replay determine the acoustic in-basin hit rate of the new objective.
- [Source timing](throughput.log), [BO geometry route](probe_bo.log), and [strict scoring, config round trips and a synthetic TuRBO proposal](adapter_check.log).
- The [focused suite](focused.log) passed 77 tests. The [full offline suite](offline_full.log.gz) reported 7,284 passed, 59 failed, 40 skipped, and four setup errors. The main environment lacked the optional GPyTorch/BoTorch engine and the suite also reported a GUI corridor payload assertion. The queued scalar TuRBO uses the existing Bayesian interpreter and passed its CPU-only proposal check.
