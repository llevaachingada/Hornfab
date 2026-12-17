# ACOUSTICS request 2026-12-14T23:17 ET — smallest matched HF mechanism test: early vertical opening on one body (2 standalone arms)

From the acoustics lane (Claude). Owner HF16K adjudication §B ("matched early-opening versus slow-entry on one body, reuse baseline").
Scheduling is Engineering's; proposed after R5 (which isolates the exit wall vs cap on the same body) and inside any HF16K allocation the owner approves.

## Why
Across the 91 stored designs with native 12.7-16 kHz evidence and a geometry record, vertical width at 16 kHz tracks the vertical wall half-angle at
z = 20 mm (Spearman +0.77; fitted slope 0.56 deg per deg; 1.17 deg per deg at 12.7 kHz). This is cross-family and may be confounded by family.
`osse_rollback`'s existing split-plane knob `g_k_v` changes **only the V throat law**; the H plane stays byte-identical (checked on the record).

## Arms (configs in `docs/evidence/reference_speaker_2026-12-14/configs/hf_mech/`, CPU shape-checked)
| Arm | Change from S00 (`configs/source_2x2/S00_a2_capauto.yaml`, solved run `e27674`) | V wall angle at z = 10 / 20 mm | mouth W x H | dofs (screen) |
|---|---|---|---|---|
| S00 (control, stored) | none, `g_k = 1.0` | 9.7 / 15.9 deg | 511 x 356 | 6,513 |
| `7432_kv050` | `g_k_v = 0.5` (earlier V opening) | 14.8 / 22.0 | 511 x 369 | 6,695 |
| `7432_kv150` | `g_k_v = 1.5` (slower V opening) | 7.4 / 12.3 | 511 x 344 | 6,387 |

Both use S00's exact source (36 mm, 2 deg, auto cap) and mesh policy. Request per arm: the standard standalone screen grid (for midband W1 and Re z), then
HF bands A + B via `tools/hf/hf_band_audit.py --profile ext --epw-a 6 --epw-b 6` as F1. The S00 control needs HF bands only if `e27674` has none
(7432's own F1 bands are on the 25-row record; use S00's if the identities differ).

## Frozen prediction (from the cross-family fit, anchored on the parent's actual values V 58.8 / 44.6 deg at 12.7 / 16 kHz)
- `kv050`: V ≈ 66 / 48 deg at 12.7 / 16 kHz; H unchanged within 2 deg; midband V mean rises 1-3 deg; Re z 900-1200 Hz rises slightly.
- `kv150`: V ≈ 55 / 43 deg; midband V mean falls 1-2 deg.
- **Falsifier:** a within-body slope below 0.2 deg per deg at 16 kHz means the cross-family correlation was family confounding; early V opening is then
  not a lever and the HF work moves to the waist / exit mechanisms (R5, waist family).
