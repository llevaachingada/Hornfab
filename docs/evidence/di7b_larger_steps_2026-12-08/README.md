# DI knob effects: result of both rounds

At DI's own step size 0 of 10 changes moved their target past the 1 degree margin. With steps up to 4x larger, 5 of 10 did.
Two of the other five were already at a knob limit, so their step barely changed.

| Horn | Knob | Change | Target width | Side effect |
|---|---|---|---|---|
| `e85cdd7c61f6` | `L_mm` | -14.7 / +14.7 mm | V +3.95 / -3.40 deg | loading -0.02 / too small |
| `68001408e339` | `k` | -0.62 | H +1.73 deg | V +1.17 deg, loading **-0.18** |
| `4140768780f0` | `g_L_mm` | -14.6 / +12.3 mm | V +1.10 / -0.71 deg (too small) | too small |
| `4140768780f0` | `g_a_v_deg` | -5.5 deg | V +1.78 deg | loading +0.02 |
| `4140768780f0` | `g_a_h_deg` | -1.9 / +1.9 deg | V: no effect | H -2.09 / +2.77 deg |

- **Length works** and is consistent in both directions on two horns.
- **DI's step limit is too tight** for a visible change.
- **`g_a_h_deg` was the wrong suggestion** for a vertical target: it only moves horizontal width.
- Narrowing the vertical wall angle *widened* the 1-2.3 kHz vertical beam on that horn. One dose, not replicated.

Screen fidelity, three horns, remesh noise not measured, unreviewed. Data: [results.json](results.json), [plan](PREREGISTRATION.md).
