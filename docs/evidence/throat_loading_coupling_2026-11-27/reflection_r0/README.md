# WP6 R0 retrospective reflection diagnostics

CPU-only, retrospective, stored-response diagnostic. No solve, remesh, mesher, GPU job,
calibration or measurement was performed. This is **not** a measured reflectance and carries no
standards-compliance claim.

## Exact command

```powershell
.venv\Scripts\python.exe tools/analysis/reflection_retrospective.py --out docs/evidence/throat_loading_coupling_2026-11-27/reflection_r0
```

## Evidence labels

- `[repo reported]` - run directories, design hashes and historical J frozen in the plan
  (section 2.4) and the Gate A evidence.
- `[replayed]` - R = Re(z), X = Im(z), `|Gamma| = |(z-1)/(z+1)|` and `1 - |Gamma|^2` computed
  from the stored `response.npz`.
- `[inferred]` - band coverage fractions and the descriptor interpretation; no physical
  reflection is inferred.
- `[unresolved]` - a missing run/design/response, a non-finite sample, or missing source data.

## Safety labels (every row)

`proxy_only=True`, `port_mode_verified=False`, `sparse_grid=True`, `impulse_available=False`.
A stored `z_throat` is a normalized specific impedance at a surface cap. A surface cap area is
not automatically a planar port area, so the result is a **plane-wave reference mismatch**, not
measured reflectance.

## Exact inputs `[repo reported]`

| Case | Group | Run dir | Design dir | Design hash | Status |
|---|---|---|---|---|---|
| `gate_a/fold_warm` | gate_a_trio | `runs/study-0c9805ad97208a2e` | `runs/study-0c9805ad97208a2e/screen/designs/00826f071b24` | `00826f071b24` | ok |
| `gate_a/ext_throat` | gate_a_trio | `runs/study-4e1a6a9cd4bb5201` | `runs/study-4e1a6a9cd4bb5201/screen/designs/a23763f1c6fc` | `a23763f1c6fc` | ok |
| `gate_a/r_osse` | gate_a_trio | `runs/20261116T150941Z-screen-0e777a` | `runs/20261116T150941Z-screen-0e777a/designs/fd45d3b5e62f` | `fd45d3b5e62f` | ok |
| `bb_h/control` | bb_h_sweep | `runs/rolled_lame_anchor_verify_2026-11-24/rolled` | `runs/rolled_lame_anchor_verify_2026-11-24/rolled/designs/fa5b207bca6d` | `fa5b207bca6d` | ok |
| `bb_h/h050` | bb_h_sweep | `runs/20261125T005748Z-verify-576beb` | `runs/20261125T005748Z-verify-576beb/designs/5d7e895fb799` | `5d7e895fb799` | ok |
| `bb_h/h100` | bb_h_sweep | `runs/20261125T005859Z-verify-a8c159` | `runs/20261125T005859Z-verify-a8c159/designs/7ccb8ca2d05f` | `7ccb8ca2d05f` | ok |
| `bb_h/lame_h050` | bb_h_sweep | `runs/20261125T010025Z-verify-9884a8` | `runs/20261125T010025Z-verify-9884a8/designs/5356b7b8ff3b` | `5356b7b8ff3b` | ok |
| `bb_h/lame_h100` | bb_h_sweep | `runs/20261125T010117Z-verify-31638b` | `runs/20261125T010117Z-verify-31638b/designs/b95a5bd14d89` | `b95a5bd14d89` | ok |
| `bb_h/h050_epw9` | bb_h_sweep | `runs/20261125T010331Z-verify-972a9e` | `runs/20261125T010331Z-verify-972a9e/designs/5d7e895fb799` | `5d7e895fb799` | ok |
| `bb_h/h035` | bb_h_sweep | `runs/20261125T130851Z-verify-38c04e` | `runs/20261125T130851Z-verify-38c04e/designs/987d88259433` | `987d88259433` | ok |
| `bb_h/h045` | bb_h_sweep | `runs/20261125T131005Z-verify-1cac90` | `runs/20261125T131005Z-verify-1cac90/designs/a211fd8aec61` | `a211fd8aec61` | ok |
| `bb_h/h065` | bb_h_sweep | `runs/20261125T131111Z-verify-1f727a` | `runs/20261125T131111Z-verify-1f727a/designs/aaccb6c1b730` | `aaccb6c1b730` | ok |
| `bb_h/h065_th025` | bb_h_sweep | `runs/20261125T153942Z-verify-eff909` | `runs/20261125T153942Z-verify-eff909/designs/a155f19db56e` | `a155f19db56e` | ok |
| `bb_h/h065_th030` | bb_h_sweep | `runs/20261125T154048Z-verify-727459` | `runs/20261125T154048Z-verify-727459/designs/9e540821574a` | `9e540821574a` | ok |
| `bb_h/h065_ri022` | bb_h_sweep | `runs/20261125T154149Z-verify-d92d5e` | `runs/20261125T154149Z-verify-d92d5e/designs/b4e499b42a45` | `b4e499b42a45` | ok |
| `bb_h/h065_ri038` | bb_h_sweep | `runs/20261125T154255Z-verify-07c9c4` | `runs/20261125T154255Z-verify-07c9c4/designs/47790d111bf1` | `47790d111bf1` | ok |
| `bb_h/h050_th025` | bb_h_sweep | `runs/20261125T154402Z-verify-94038c` | `runs/20261125T154402Z-verify-94038c/designs/cda0da0fe14f` | `cda0da0fe14f` | ok |
| `bb_h/h080_th030` | bb_h_sweep | `runs/20261125T154554Z-verify-4a2a3b` | `runs/20261125T154554Z-verify-4a2a3b/designs/c9c809221014` | `c9c809221014` | ok |
| `bb_h/h065_th025_epw9` | bb_h_sweep | `runs/20261125T154757Z-verify-9417e2` | `runs/20261125T154757Z-verify-9417e2/designs/a155f19db56e` | `a155f19db56e` | ok |
| `fav001/FAV-001` | fav001_variants | `runs/20261120T185832Z-verify-e5de4a` | `runs/20261120T185832Z-verify-e5de4a/designs/4140768780f0` | `4140768780f0` | ok |
| `fav001/favL1__2in_single` | fav001_variants | `runs/20261120T225123Z-screen-506116` | `runs/20261120T225123Z-screen-506116/designs/028827251d7c` | `028827251d7c` | ok |
| `fav001/favL1__kv3_single` | fav001_variants | `runs/20261120T225224Z-screen-7e813c` | `runs/20261120T225224Z-screen-7e813c/designs/cacf2c5181c1` | `cacf2c5181c1` | ok |
| `fav001/favL1__2in_kv2_single` | fav001_variants | `runs/20261120T225322Z-screen-fe9a9b` | `runs/20261120T225322Z-screen-fe9a9b/designs/ff9b96d2e9de` | `ff9b96d2e9de` | ok |
| `fav001/favL__2in_home` | fav001_variants | `runs/20261120T225416Z-screen-bdadec` | `runs/20261120T225416Z-screen-bdadec/designs/7d60f705c030` | `7d60f705c030` | ok |
| `fav001/favL__2in_c500` | fav001_variants | `runs/20261121T003823Z-screen-75c147` | `runs/20261121T003823Z-screen-75c147/designs/0ae816f04c06` | `0ae816f04c06` | ok |
| `fav001/favL__2in_c500_open115` | fav001_variants | `runs/20261125T204727Z-screen-02b4bf` | `runs/20261125T204727Z-screen-02b4bf/designs/6552f5c8c536` | `6552f5c8c536` | ok |

## Sampled R summary `[replayed]`

Minimum sampled `R = Re(z)` over the 450-1800 Hz band (no interpolation, no extrapolation):

| Case | n freqs | min R | at Hz | Status |
|---|---:|---:|---:|---|
| `gate_a/fold_warm` | 18 | 0.24963320374580186 | 500.0 | ok |
| `gate_a/ext_throat` | 18 | 0.33518625978432426 | 500.0 | ok |
| `gate_a/r_osse` | 18 | 0.08362280374844538 | 500.0 | ok |
| `bb_h/control` | 29 | 0.08121298694479598 | 452.24 | ok |
| `bb_h/h050` | 29 | 0.08453623993831803 | 452.24 | ok |
| `bb_h/h100` | 29 | 0.09060169262422964 | 452.24 | ok |
| `bb_h/lame_h050` | 29 | 0.07437265491845106 | 452.24 | ok |
| `bb_h/lame_h100` | 29 | 0.07991569273976158 | 452.24 | ok |
| `bb_h/h050_epw9` | 29 | 0.08492671274903581 | 452.24 | ok |
| `bb_h/h035` | 29 | 0.0832473182229359 | 452.24 | ok |
| `bb_h/h045` | 29 | 0.08408257397548353 | 452.24 | ok |
| `bb_h/h065` | 29 | 0.08606819260423239 | 452.24 | ok |
| `bb_h/h065_th025` | 29 | 0.08308346289195877 | 452.24 | ok |
| `bb_h/h065_th030` | 29 | 0.08206289588552575 | 452.24 | ok |
| `bb_h/h065_ri022` | 29 | 0.08509653418666188 | 452.24 | ok |
| `bb_h/h065_ri038` | 29 | 0.08671487978505618 | 452.24 | ok |
| `bb_h/h050_th025` | 29 | 0.08238877688259198 | 452.24 | ok |
| `bb_h/h080_th030` | 29 | 0.08262061411706503 | 452.24 | ok |
| `bb_h/h065_th025_epw9` | 29 | 0.08347633217501994 | 452.24 | ok |
| `fav001/FAV-001` | 29 | 0.08371819404620312 | 452.24 | ok |
| `fav001/favL1__2in_single` | 18 | 0.19158748614815607 | 500.0 | ok |
| `fav001/favL1__kv3_single` | 18 | 0.11104697372811388 | 500.0 | ok |
| `fav001/favL1__2in_kv2_single` | 18 | 0.22591345580947034 | 500.0 | ok |
| `fav001/favL__2in_home` | 18 | 0.22321106655870995 | 500.0 | ok |
| `fav001/favL__2in_c500` | 18 | 0.20110783905529492 | 500.0 | ok |
| `fav001/favL__2in_c500_open115` | 18 | 0.16869333634845635 | 500.0 | ok |

Unresolved cases:

none

## Actual terminal output

```text
[reflection-r0] cases=26 resolved=26 unresolved=0
[reflection-r0] labels proxy_only=True port_mode_verified=False sparse_grid=True impulse_available=False
[reflection-r0] gate_a/fold_warm: status=ok n_frequencies=18 min_R=0.24963320374580186 min_R_hz=500.0
[reflection-r0] gate_a/ext_throat: status=ok n_frequencies=18 min_R=0.33518625978432426 min_R_hz=500.0
[reflection-r0] gate_a/r_osse: status=ok n_frequencies=18 min_R=0.08362280374844538 min_R_hz=500.0
[reflection-r0] bb_h/control: status=ok n_frequencies=29 min_R=0.08121298694479598 min_R_hz=452.24
[reflection-r0] bb_h/h050: status=ok n_frequencies=29 min_R=0.08453623993831803 min_R_hz=452.24
[reflection-r0] bb_h/h100: status=ok n_frequencies=29 min_R=0.09060169262422964 min_R_hz=452.24
[reflection-r0] bb_h/lame_h050: status=ok n_frequencies=29 min_R=0.07437265491845106 min_R_hz=452.24
[reflection-r0] bb_h/lame_h100: status=ok n_frequencies=29 min_R=0.07991569273976158 min_R_hz=452.24
[reflection-r0] bb_h/h050_epw9: status=ok n_frequencies=29 min_R=0.08492671274903581 min_R_hz=452.24
[reflection-r0] bb_h/h035: status=ok n_frequencies=29 min_R=0.0832473182229359 min_R_hz=452.24
[reflection-r0] bb_h/h045: status=ok n_frequencies=29 min_R=0.08408257397548353 min_R_hz=452.24
[reflection-r0] bb_h/h065: status=ok n_frequencies=29 min_R=0.08606819260423239 min_R_hz=452.24
[reflection-r0] bb_h/h065_th025: status=ok n_frequencies=29 min_R=0.08308346289195877 min_R_hz=452.24
[reflection-r0] bb_h/h065_th030: status=ok n_frequencies=29 min_R=0.08206289588552575 min_R_hz=452.24
[reflection-r0] bb_h/h065_ri022: status=ok n_frequencies=29 min_R=0.08509653418666188 min_R_hz=452.24
[reflection-r0] bb_h/h065_ri038: status=ok n_frequencies=29 min_R=0.08671487978505618 min_R_hz=452.24
[reflection-r0] bb_h/h050_th025: status=ok n_frequencies=29 min_R=0.08238877688259198 min_R_hz=452.24
[reflection-r0] bb_h/h080_th030: status=ok n_frequencies=29 min_R=0.08262061411706503 min_R_hz=452.24
[reflection-r0] bb_h/h065_th025_epw9: status=ok n_frequencies=29 min_R=0.08347633217501994 min_R_hz=452.24
[reflection-r0] fav001/FAV-001: status=ok n_frequencies=29 min_R=0.08371819404620312 min_R_hz=452.24
[reflection-r0] fav001/favL1__2in_single: status=ok n_frequencies=18 min_R=0.19158748614815607 min_R_hz=500.0
[reflection-r0] fav001/favL1__kv3_single: status=ok n_frequencies=18 min_R=0.11104697372811388 min_R_hz=500.0
[reflection-r0] fav001/favL1__2in_kv2_single: status=ok n_frequencies=18 min_R=0.22591345580947034 min_R_hz=500.0
[reflection-r0] fav001/favL__2in_home: status=ok n_frequencies=18 min_R=0.22321106655870995 min_R_hz=500.0
[reflection-r0] fav001/favL__2in_c500: status=ok n_frequencies=18 min_R=0.20110783905529492 min_R_hz=500.0
[reflection-r0] fav001/favL__2in_c500_open115: status=ok n_frequencies=18 min_R=0.16869333634845635 min_R_hz=500.0
[reflection-r0] wrote C:/Users/hunte/Hrns/hornlab-search/docs/evidence/throat_loading_coupling_2026-11-27/reflection_r0/reflection_table.csv, summary.json, README.md; png=generated
```

## What was NOT done

- no new solve, no mesh, no GPU job and no calibration;
- no impulse response, ETC, CSD, group delay, causal localization or "first bounce";
- no measured reflectance and no standards-compliance claim;
- no interpolation between samples and no extrapolation outside the stored grid;
- no clipping of Re(z) or of the accepted-power proxy;
- no port-mode verification and no WP6 R1/R2.

## Outputs

- `reflection_table.csv` - long-format sampled R/X, mismatch and accepted-power proxy.
- `summary.json` - per-case band coverage, labels, missing fields and reasons.
- `rx_reference_cases.png` - generated.
- File SHA-256: `reflection_table.csv` bd323373670b7b04cd3e6036d85e427c7f434a6b6c85fad1baf1ad62fb30387a; `summary.json` a888d01eb0499621a8effb8e141c9c47d4dfecdd78bb00cdf654790450a78e30.
