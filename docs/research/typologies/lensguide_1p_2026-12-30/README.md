# Lensguide and thin-channel wave shaping: start here

**Research 2026-12-30.** For any agent asked about Celestion Lensguide, single-parameter (1P) waves, corrugated waveguides, waveshapers, phase plugs with a curved front, or "why does the top octave narrow".
Status: research and CPU checks. No GPU solve, no print, no measurement, no code or score change.
**Next step, 2026-12-30 evening:** the owner wants the whole device, waveshaper **and** plates, for an 80 x 50 two-way. Go to the [handoff](../../../handoffs/waveshaper_and_plates_2026-12-30/README.md). The "short insert" below was a smaller idea.

## The idea in one picture

![Same horn at 16 kHz: with plain walls the wave stays flat and beams, with 12 corrugations it follows the walls](../../../evidence/lensguide_checks_2026-12-30/figures/wave_fields_16k.png)

A wave leaves the driver flat. To cover 80 degrees it must curve, and for that the edges have to arrive **later** than the centre. In an open horn nothing makes them late at high frequencies, so the wave stays flat and beams.
Lensguide splits the wave into thin channels and sends the edges over small hills. Longer way, later arrival, curved wave.

## What we learned

| # | Finding | How sure |
|---|---|---|
| 1 | The principle is sound. Path length and gap thickness, set at every spot, give a perfect wave at **all** frequencies | Calculated here, and it follows from Putland's theorem |
| 2 | Real corrugations get close: 12.3 dB error becomes 2.0 with 6 crests, 0.8 with 14 | Calculated here |
| 3 | **Bending the wave at the driver is not enough. It must be carried** until the wall has nearly finished turning, 20 to 30 mm on our R5 horn | Our 3D solver, a second method and Harman's own plots agree on the first half. The distance is calculated |
| 4 | It controls one plane. The other needs an array or a fanned stack | Patent and theory |
| 5 | It does not improve loading near the crossover | Calculated, simple model |
| 6 | It gives **no** cheap score for open horns. We tried two on stored horns, both failed | 1,095 and 79 stored horns |
| 7 | Celestion has published simulations of a prototype, steady to about 12 kHz, but no measurement | [2023 paper](../../../handoffs/waveshaper_and_plates_2026-12-30/05_LOOP_PAPER_2023.md), read in full |

## What it means for us

- **Up to 12.7 kHz at 80 x 50: not needed.** Wall tuning already gets there.
- **Above that, on bigger exits, or wider than 100 degrees:** a short printed insert in the throat is worth a test.
- **Now:** use finding 3 when you design a throat or read a high-frequency result.

## Read next

| You want to | Open |
|---|---|
| Decide or plan something in this repo | [02_REPO_INTEGRATION](02_REPO_INTEGRATION.md): problem by problem, test ladder, rules for agents |
| Understand the physics, the recipe, the limits, the patents, the sources | [01_DOSSIER](01_DOSSIER.md) |
| See or repeat the numbers | [Checks](../../../evidence/lensguide_checks_2026-12-30/README.md), and [MacDonald's method rebuilt](../../../evidence/macdonald_method_checks_2026-12-30/README.md) |
| Use the method behind it | [Dissertation findings](../../../handoffs/waveshaper_and_plates_2026-12-30/03_DISSERTATION_FINDINGS.md) |
| Cite a single fact | Claims [KH-060](../../../knowledge/claims/KH-060_two_wall_fields_give_1p_in_thin_channels.md), [KH-061](../../../knowledge/claims/KH-061_convex_exit_front_narrows_in_slow_throat.md), [KH-062](../../../knowledge/claims/KH-062_fitted_front_must_be_carried_past_the_turn.md), [KH-063](../../../knowledge/claims/KH-063_cheap_launch_metrics_do_not_rank_open_horns.md), [KH-064](../../../knowledge/claims/KH-064_metric_loop_reproduces_and_scales.md), [KH-065](../../../knowledge/claims/KH-065_thick_gap_shortens_ripple_path.md), [KH-066](../../../knowledge/claims/KH-066_narrow_slot_needs_no_plates_for_80_degrees.md), [KH-067](../../../knowledge/claims/KH-067_makers_own_limit_is_half_wave_in_channel.md); older boundary claim [KH-010](../../../knowledge/claims/KH-010_thin_channel_not_open_horn.md) |

## Words

| Here | Also called |
|---|---|
| One-parameter wave, 1P | Single-parameter wave, homogeneous wave |
| Stretch | Relative path length, extra path |
| Area, thickness | Flare, seen area |
| Path debt | Path difference between centre and wall. Our own word |
| Front | Wavefront, isophase surface |
| Waveshaper / Lensguide | Ring to flat slot / flat slot to curved front. Celestion uses one brand name for both |

## Branches read

Written on `main` at `5fbc447d`. Two newer lanes were still open and were read directly, not merged: wall tuning by returned wave (`claude/eloquent-mendel-inyaoo`, PR 97, to `8d9062ab`) and the one-surface speaker (`claude/nifty-bell-hrfrn9`, PR 95, to `da9b8754`). Claim numbers start at KH-060 because PR 97 already uses KH-052 and KH-053.
