# HF16K WP3 batch 2 - qt_style_entry (V-plane entry wall-angle) on v04+waist (2026-12-01)

Family `sculpted_rosse_dir_v2p_entry_v1` (`hornlab_search/design/generators/sculpted_rosse_dir_v2p_entry_family.py`,
tests `tests/test_v2p_entry_family.py` 10 passed; registry + sibling suites green). Construction and rationale:
`docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/01_RESEARCH_RECONCILIATION.md` sec. 3 and the module
docstring. NOT a Quadratic Throat replica (KH-019).

## Arms (mouth 370.6 x 330.0 unchanged, H half bit-exact, 45 deg diagonal bit-exact; EPW8 rear 1.5, 4-16 kHz 1/12 oct)
| arm | knobs | V wall z20/40/60 (deg) | V tangent origin @z60 | dofs | piston run | alpha +1 run |
|---|---|---|---|---:|---|---|
| parent v04+waist `fe4c45e1dbcc` | - | 6 / 13 / 16 | -35.8 mm | 13 523 | `runs/20261201T070243Z-screen-227625` | `runs/20261201T151809Z-screen-110d62` |
| gentle | dV +6, z 14-180, gamma 0.8 | ~8 / 18 / 20 | ~ -24 mm | 13 551 | `runs/20261201T184857Z-screen-36465f` | `runs/20261201T185251Z-screen-8f6eee` |
| strong | dV +12, z 14-180, gamma 0.8 | 9 / 24 / 25 | -15.8 mm | 13 715 | `runs/20261201T185643Z-screen-26ae8e` | `runs/20261201T190042Z-screen-e46f98` |

Configs `examples/typologies/hf16k_entry_2026-12-01/`; night `runs/nights/hf16k_entry_b2_2026-12-01.yaml`.
Tables: `compare_entry.txt` (all 25 freqs, piston, deltas vs parent + bracket rule), `wp2a_entry_v6/v12.{json,txt}`.
(The gentle arm's geometry row is interpolated from the CPU sweep at dV +4/+8; the strong row is exact.)

## Result [measured, piston; deltas vs parent, deg / dB]
| f kHz | parent H/V/D45 | gentle dH / dV / dD / dDI | strong dH / dV / dD / dDI |
|---|---|---|---|
| 5.0 | 76 / 54 / 63 | -2.6 / -3.7 / -2.8 / +0.3 | -5.8 / -7.9 / -6.5 / +0.8 |
| 6.35 | 81 / 51 / 62 | -6.1 / -4.0 / -3.7 / +0.5 | -13.0 / -9.3 / -8.8 / +1.3 |
| 8.0 | 81 / 47 / 60 | -11.6 / -8.0 / -8.3 / +1.3 | **-21.7 / -14.1 / -14.5 / +2.3** |
| 10.1 | 60 / 33 / 44 | -6.6 / -1.8 / +0.4 / +0.2 | -14.9 / +4.6 / +6.9 / +0.1 |
| 11.3 | 60 / 35 / 45 | -7.7 / +7.9 / +6.0 / -0.1 | -16.5 / +13.3 / +12.6 / -0.7 |
| 12.7 | 50 / 44 / 47 | -3.7 / +5.1 / +5.8 / -0.5 | +5.3 / +8.1 / +10.4 / -1.7 |
| 16.0 | 39 / 36 / 42 | -1.4 / +3.1 / +5.5 / -0.7 | +3.2 / +5.1 / +9.7 / -2.0 |

Bracket rule (a01 = 0.2, all 4 phases, WP2a): **V and D45 widen robustly at 10.7-16 kHz** (gentle V +0.7..+12,
strong V +1.6..+16; D +2..+15); **H narrows robustly at 10-12 kHz** (gentle -3.5..-7.9; strong -10..-19 at 10-11.3);
the only robust H gain is strong at 13.5-14.3 kHz (+0.2..+18) - an excitation-limited band.
On-axis level rises with DI at 4-9 kHz (narrowing, not cancellation); falls with DI above 11 kHz.

## Classification (WP7 vocabulary)
- **Mechanism demonstrates acoustic authority: YES** - large, monotone in dV, consistent sign across 4-9 kHz and
  10-16 kHz, plus strong **cross-plane coupling** (H changes although the H geometry is bit-identical).
- **Partial improvement with trade-offs:** V/D at >= 10.7 kHz (robust under the bracket) at the cost of H at 4-12 kHz
  and V/D at 4-9 kHz. **Not a verified improvement; not product-worthy** (the owner's H priority is violated by up to
  -22 deg at 8 kHz; the 6-8 kHz H gain from the waist is erased).
- Physical reading [inferred]: opening V faster near the throat makes the early wavefront more curved in V and the H
  walls see a later, flatter effective front - the throat acts on the whole wavefront, not per plane. Implication: the
  sign is the experiment to run next (dV < 0 = slower V opening: expected to widen 4-9 kHz H/V/D and narrow V/D >= 11 kHz),
  and an H+V combination (H opened in the same region) is needed to test whether the astigmatism itself (origin
  offset) or the V opening rate is the active variable.

## Batch 3 - sign test dV -6 / -12 (solved 2026-12-01 14:34-14:50, exit 0)
Runs: vm6 S0 `runs/20261201T193449Z-screen-3d949b`, vm6 alpha+1 `runs/20261201T193843Z-screen-716137`,
vm12 S0 `runs/20261201T194236Z-screen-9952a3`, vm12 alpha+1 `runs/20261201T194630Z-screen-c8cbdd`.
Analysis: `wp2a_entry_vm{6,12}.json`, `compare_entry.py` (now all four arms), `compare_entry.txt`. [measured-here]

- **The sign test confirms the hypothesis, and the response is odd in dV and close to linear** (vm12 ~ 2 x vm6, a mirror of v6/v12).
  Slowing V near the throat (dV < 0) widens H/V/D at 4-10.7 kHz (vm12 at 8.98 kHz: H +20.5, V +20.1, D +20.6 deg, DI -3.5 dB)
  and narrows V/D from 11.6 kHz (vm12 at 13.45 kHz: V -7.0, D -7.4) while H stays wider (+2.7 to +6.3 from 12.7 kHz).
- Bracket robust-gain rule (a01 0.2, four phases): the H gain is robust (min > 0) at 12.7-16 kHz for both arms; the
  V/D narrowing is robust from 12.7 kHz. At 11.3-12 kHz the sign depends on phase (excitation-limited band, as WP2a found).
- The dV -12 check showed no neck-mode signature: the 8-9 kHz deltas are smooth and monotone with f. The parent's 9.51 kHz
  H collapse (71 -> 52 deg) is filled in. On-axis level follows DI (dAxis = dDI within 0.1 dB), so there is no isolated notch.
- Consequence for Track B: the opposite-plane opening rate is a **two-sided, signed control** with large authority
  (about +-20 deg at 8-9 kHz). It trades 4-10 kHz width against >= 11.6 kHz V/D width, and it couples into H with
  unchanged H geometry. It must be a separate searched knob (free mode), and coordinated-area mode has to be judged against it.
