# bb_h throat-loading case (WP0)

CPU-only reproduction of the historical `bb_h` case and the three loading-policy
interpretations. No solve, no mesher, no GPU, no new measurement. Every J is recomputed through
`hornlab_search.objective.replay.replay_run_dir`; nothing outside `--out` is written.

## Exact command

```powershell
.venv\Scripts\python.exe tools/analysis/throat_loading_case.py --out docs/evidence/throat_loading_coupling_2026-11-27/bb_h_case
```

## Evidence labels

- `[repo reported]` - historical J / study values frozen in the plan and the
  `cd_backbone_2026-11-25` evidence.
- `[replayed]` - J recomputed here from the stored run directories.
- `[inferred]` - 900 Hz R/X interpolation and cross-policy comparisons.
- `[unresolved]` - anything not measured (in particular dense-LF physical significance).

## Exact h065 result `[replayed]`

| Quantity | h065 | control | h065_th025 |
|---|---:|---:|---:|
| Run dir | `runs/20261125T131111Z-verify-1f727a` | `runs/rolled_lame_anchor_verify_2026-11-24/rolled` | `runs/20261125T153942Z-verify-eff909` |
| Design hash | `aaccb6c1b730` | `fa5b207bca6d` | `a155f19db56e` |
| Replayed v11 J | **4.6755183089792665** | **8.120908895342117** | **4.678685677764932** |
| Frozen historical J | 4.6755183089792665 | 8.120908895342117 | 4.678685677764932 |
| Replay parity delta | 0.0 | 0.0 | 0.0 |
| v11 `load` term (normalised) | 0.0 | 0.0 | 0.0 |
| Study min Re z (`f>=880`, no cap) | **0.8638432119292511** @ 896.28 Hz | 0.9908789007709835 @ 2036.74 Hz | 0.9928263650473254 @ 2677.73 Hz |
| Study floor (`control - 0.1`) | 0.8908789007709835 | - | - |
| Study margin (`floor - min`) | **+0.027035688841732464** (FAIL) | -0.099999999999999978 (pass) | -0.10194746427634183 (pass) |
| Re z at exactly 900 Hz | 0.8743265431342389 | 1.6326713199531395 | 1.0990930520881694 |
| v11 objective min over `[900, 5600.0]` | 0.9948894300149006 | 0.9908789007709835 | 0.9928263650473254 |
| `gate_audit.gate_loading` | **PASS** | PASS | PASS |

The control run has no `config.yaml`; its brief is reconstructed from
`runs/20261125T131111Z-verify-1f727a/config.yaml` and recorded with
`brief_source = "reconstructed_from_matched_run"`. Its `parity_delta` is `null` because the
record carries no stored target to verify against; the computed delta against the frozen J is
`0.0`.

## The three loading policies (the mismatch)

1. **Historical study rule** (`docs/evidence/cd_backbone_2026-11-25/analyze.py:129`):
   `min Re(z)` over stored samples with `f >= 880` and **no upper cap**, compared with
   `control_min - 0.1`. This is the rule h065 fails.
2. **v11 objective `load` term** (`scalar_v7._load_v7` via v10/v11):
   `raw = max(0, log2(1.6*LFP20/F_X)) + max(0, 0.5 - min Re z over [F_X, min(band_hi, f11)])`,
   normalised by `tolerance_load` and weighted by `w_load`. It uses an **absolute 0.5** floor,
   not a control-relative one.
3. **`tools/rescore/gate_audit.gate_loading`**: `LFP20 * 1.6 <= F_X` and `Re z >= 0.50` over
   the solved frequencies in `[F_X, min(8000, band_hi, f11)]`, with its own crossing and
   interpolation semantics; an unevaluable gate is `unresolved` and fails.

**Why they disagree for h065:** the binding study sample is 896.28 Hz, which is
*below* `F_X = 900` Hz. The study rule's `f >= 880` filter includes it; both the v11 objective
and `gate_audit` start their windows at 900 Hz and exclude it. In addition the study floor is
control-relative (0.8908789007709835), whereas both other policies use an absolute 0.5 floor. h065's
896.28 Hz dip is therefore a narrow near-cutoff dip against a control-relative floor, not an
objective load penalty. The interpolated 900 Hz value (0.8743265431342389) is still below the study
floor (0.8908789007709835).

## Study-rule outcomes (all 16 manifest rows) `[replayed]`

| Job | J | min Re z | min Re z Hz | margin | verdict |
|---|---:|---:|---:|---:|---|
| `control` | 8.120908895342117 | 0.9908789007709835 | 2036.74 | -0.099999999999999978 | pass |
| `h035` | 6.473473808745943 | 0.9997443255924962 | 5000.0 | -0.10886542482151262 | pass |
| `h045` | 5.7429473498970385 | 0.9980928080124755 | 5000.0 | -0.10721390724149193 | pass |
| `h050` | 5.406979987985896 | 0.9972118914325644 | 5000.0 | -0.10633299066158086 | pass |
| `h050_epw9` | 5.377030809139798 | 0.997426172958211 | 5000.0 | -0.10654727218722748 | pass |
| `h050_th025` | 5.2719479184923745 | 0.995221221868862 | 2677.73 | -0.10434232109787844 | pass |
| `h065` | 4.6755183089792665 | 0.8638432119292511 | 896.28 | +0.027035688841732464 | fail |
| `h065_ri022` | 4.348819331702018 | 0.8352817138606264 | 896.28 | +0.055597186910357088 | fail |
| `h065_ri038` | 5.232931088347361 | 0.8990523106930087 | 896.28 | -0.0081734099220251988 | pass |
| `h065_th025` | 4.678685677764932 | 0.9928263650473254 | 2677.73 | -0.10194746427634183 | pass |
| `h065_th025_epw9` | 4.662802279420937 | 0.9923683234369506 | 2677.73 | -0.10148942266596706 | pass |
| `h065_th030` | 5.005758989471142 | 0.9832331241442738 | 2677.73 | -0.092354223373290245 | pass |
| `h080_th030` | 4.874625938572689 | 0.9771351719458997 | 2677.73 | -0.086256271174916188 | pass |
| `h100` | 5.559357432168108 | 0.6103165567084844 | 896.28 | +0.28056234406249914 | fail |
| `lame_h050` | 7.856915856839918 | 0.5966566417350538 | 896.28 | +0.29422225903592969 | fail |
| `lame_h100` | 7.9943012212322575 | 0.4872319713887592 | 896.28 | +0.40364692938222435 | fail |

`h065_ri022` has a **lower J than h065** (4.348819331702018 vs 4.6755183089792665) but **fails the study loading
rule** (+0.055597186910357088). A J-only ordering is not a ranking and must not be read as "the
winner".

## 900 Hz R/X `[inferred]`

`900.0` Hz is not a stored sample in any primary row, so `R_at_fX` / `X_at_fX` are
**log-frequency interpolations between two finite stored samples**; the support flag is
`interpolated` and the bracket is recorded. They are not claimed as measured. Outside the
stored grid the value is `null` with a reason, never zero. For h065 the bracket is
[896.28,1027.68] Hz and `R(900) = 0.8743265431342389`.

## No dense-LF conclusion `[unresolved]`

There is no dense low-frequency grid around 896-900 Hz. The physical significance of the
narrow 896.28 Hz dip is **`[unresolved]`**; this report does not establish that h065 is
acoustically good or bad, only the exact arithmetic of the three policies on the stored
samples.

## Inputs and integrity

- Frozen manifest: plan section 2.4, 16 jobs, reproduced in `manifest.json`.
- Deduplication: 16 unique `physical_id` values for 16 jobs; duplicate groups:
  none.
- File hashes (SHA-256): `candidates.csv` c5f772d3c9df9b93a02f4b8d9bc29e1f3272a50118ffd2fa219a64c7ad061174, `case.json` e7ee057243008b6ef52b612f97c1cddf51fc101c8365c66da3a07226ddeb5fc8.
- `z_rx.png`: generated
- No historical file was written; all outputs are in this directory.
