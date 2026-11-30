# Driver-coupled Tier B pilot (WP3, 2026-11-27)

CPU-only, read-only over stored `response.npz` files. **No new solve** was run. All bracket driver models are **[inferred]** declared assumptions; registry drivers are refused where published P12 parameters are missing. This is not a measured acoustic result, a standards-compliance claim or a safe-SPL claim.

## Candidates

| candidate | status | driven throat area (mm^2) | area-equivalent dia (mm) | stored distance (m) | complex `p_h` |
|---|---|---:|---:|---:|---|
| `bb_h_control` | ok | 1011.564 | 35.888 | 10.00 | yes |
| `h050` | ok | 1011.564 | 35.888 | 10.00 | yes |
| `h065_th025` | ok | 1011.564 | 35.888 | 10.00 | yes |
| `gateA_fold_warm` | ok | 1011.634 | 35.889 | 10.00 | yes |
| `gateA_ext_throat` | ok | 1013.046 | 35.914 | 10.00 | yes |
| `gateA_rosse` | ok | 1011.564 | 35.888 | 10.00 | yes |

## Bracket drivers [inferred]

| id | Re (Ohm) | Sd (cm^2) | Mmd (g) | fs (Hz) | Qms | Bl (T*m) | Le (mH) | exit dia (mm) | architecture |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `HF1440-class [inferred]` | 6.8 | 10 | 1.5 | 600 | 3 | 12 | 0.08 | 35.8 | single_diaphragm_annular |
| `HF200-class [inferred]` | 5.6 | 12 | 1.8 | 500 | 3 | 11 | 0.1 | 50.8 | single_diaphragm_dome |

Assumed (not published) keys: `sd_cm2`, `mmd_g`, `fs_hz`, `qms`, `bl_tm`, `le_mh`.

## Registry driver refusals

| variant | architecture | result |
|---|---|---|
| `2451H-8` | unknown | DriverModelIncomplete |
| `2451J-16` | unknown | DriverModelIncomplete |
| `4590-16` | coaxial_multiport | UnsupportedArchitecture |
| `4590-8` | coaxial_multiport | UnsupportedArchitecture |
| `Axi2050-8` | unknown | DriverModelIncomplete |
| `CDX1-1412-8` | unknown | DriverModelIncomplete |
| `CDX14-3050-8` | unknown | DriverModelIncomplete |
| `CDX20-3000-8` | unknown | DriverModelIncomplete |
| `DE1085TN-8` | unknown | DriverModelIncomplete |
| `DE1090TN-16` | unknown | DriverModelIncomplete |
| `DE250-8` | unknown | DriverModelIncomplete |
| `HD1480T-8` | single_diaphragm_dome | DriverModelIncomplete |
| `HF108-8` | single_diaphragm_dome | DriverModelIncomplete |
| `HF1440-8` | single_diaphragm_annular | DriverModelIncomplete |
| `HF146-16` | single_diaphragm_dome | DriverModelIncomplete |
| `HF200-8` | single_diaphragm_dome | DriverModelIncomplete |
| `HMF200-8` | single_diaphragm_annular | DriverModelIncomplete |
| `ND1460A-16` | single_diaphragm_dome | DriverModelIncomplete |

## Magnitude parity (complex pressure vs `spl_onaxis_db`)

| candidate | driver | max abs delta (dB) |
|---|---|---:|
| `bb_h_control` | `HF1440-class [inferred]` | 1.42109e-14 |
| `h050` | `HF1440-class [inferred]` | 1.42109e-14 |
| `h065_th025` | `HF1440-class [inferred]` | 1.42109e-14 |
| `gateA_fold_warm` | `HF1440-class [inferred]` | 2.84217e-14 |
| `gateA_ext_throat` | `HF1440-class [inferred]` | 1.42109e-14 |
| `gateA_rosse` | `HF1440-class [inferred]` | 1.42109e-14 |

Overall maximum parity error: **2.84e-14 dB** (float roundoff; the complex path reproduces the existing magnitude).

## Power conservation

| candidate | driver | max abs residual (W) | max relative residual |
|---|---|---:|---:|
| `bb_h_control` | `HF1440-class [inferred]` | 4.42354e-16 | 5.08761e-16 |
| `h050` | `HF1440-class [inferred]` | 6.34909e-16 | 5.65112e-16 |
| `h065_th025` | `HF1440-class [inferred]` | 5.31259e-16 | 5.23502e-16 |
| `gateA_fold_warm` | `HF1440-class [inferred]` | 4.21538e-16 | 6.02019e-16 |
| `gateA_ext_throat` | `HF1440-class [inferred]` | 5.02202e-16 | 5.82585e-16 |
| `gateA_rosse` | `HF1440-class [inferred]` | 2.83627e-16 | 4.15679e-16 |

Residual = `P_in - (|I|^2 Re + Rms |v|^2) - P_acoustic`; bracket models have no LR-2 block or rear box loss, so this is the full loss set used.

## Same voltage (2.83 V rms, 1 m)

| candidate | driver | SPL 0.9-1.1 kHz (dB) | |I| @1 kHz (A rms) | P_in @1 kHz (W) | PF @1 kHz |
|---|---|---:|---:|---:|---:|
| `bb_h_control` | `HF1440-class [inferred]` | 101.325 | 0.120182 | 0.20689 | 0.608295 |
| `h050` | `HF1440-class [inferred]` | 100.942 | 0.123347 | 0.207731 | 0.595093 |
| `h065_th025` | `HF1440-class [inferred]` | 101.637 | 0.124116 | 0.212076 | 0.603777 |
| `gateA_fold_warm` | `HF1440-class [inferred]` | 104.571 | 0.124998 | 0.209802 | 0.593091 |
| `gateA_ext_throat` | `HF1440-class [inferred]` | 101.438 | 0.123955 | 0.19904 | 0.567401 |
| `gateA_rosse` | `HF1440-class [inferred]` | 101.361 | 0.130375 | 0.208185 | 0.564243 |

## Equal-target scenarios (0 deg, 1 m) - median required drive, 500-10000 Hz

| candidate | driver | 95 dB V rms | 105 dB V rms | 110 dB V rms | 110 dB peak excursion (mm) | limits known |
|---|---|---:|---:|---:|---:|---|
| `bb_h_control` | `HF1440-class [inferred]` | 1.70584 | 5.39435 | 9.59266 | 0.162845 | False |
| `h050` | `HF1440-class [inferred]` | 1.9013 | 6.01244 | 10.6918 | 0.150256 | False |
| `h065_th025` | `HF1440-class [inferred]` | 2.00283 | 6.33351 | 11.2627 | 0.15898 | False |
| `gateA_fold_warm` | `HF1440-class [inferred]` | 1.31484 | 4.15789 | 7.3939 | 0.140737 | False |
| `gateA_ext_throat` | `HF1440-class [inferred]` | 1.50245 | 4.75118 | 8.44892 | 0.155771 | False |
| `gateA_rosse` | `HF1440-class [inferred]` | 1.57058 | 4.96662 | 8.83204 | 0.136806 | False |

These are **scenarios**, not safe limits. Peak = RMS x 10^(12/20). No compression, thermal, distortion or excursion validation is performed; `safe_spl_claimed` is always `False`.

## Complex filters

| candidate | driver | crossover (Hz) | LR2 all-pass | LR4 all-pass | LR8 all-pass |
|---|---|---:|---|---|---|
| `bb_h_control` | `HF1440-class [inferred]` | 700 | False | True | True |
| `h050` | `HF1440-class [inferred]` | 700 | False | True | True |
| `h065_th025` | `HF1440-class [inferred]` | 700 | False | True | True |
| `gateA_fold_warm` | `HF1440-class [inferred]` | 700 | False | True | True |
| `gateA_ext_throat` | `HF1440-class [inferred]` | 700 | False | True | True |
| `gateA_rosse` | `HF1440-class [inferred]` | 700 | False | True | True |

LR4/LR8 `lp + hp` is unit magnitude; LR2 `lp + hp` is not all-pass without a polarity/phase choice, so its flag is reported as computed rather than assumed.

## Refusals

| candidate | driver | type | reason |
|---|---|---|---|
| `bb_h_control` | `HF200-class [inferred]` | InterfaceMismatch | actual exit 50.800 mm vs source 35.888 mm (area_equivalent); delta 14.912 mm > 0.500 mm |
| `h050` | `HF200-class [inferred]` | InterfaceMismatch | actual exit 50.800 mm vs source 35.888 mm (area_equivalent); delta 14.912 mm > 0.500 mm |
| `h065_th025` | `HF200-class [inferred]` | InterfaceMismatch | actual exit 50.800 mm vs source 35.888 mm (area_equivalent); delta 14.912 mm > 0.500 mm |
| `gateA_fold_warm` | `HF200-class [inferred]` | InterfaceMismatch | actual exit 50.800 mm vs source 35.889 mm (area_equivalent); delta 14.911 mm > 0.500 mm |
| `gateA_ext_throat` | `HF200-class [inferred]` | InterfaceMismatch | actual exit 50.800 mm vs source 35.914 mm (area_equivalent); delta 14.886 mm > 0.500 mm |
| `gateA_rosse` | `HF200-class [inferred]` | InterfaceMismatch | actual exit 50.800 mm vs source 35.888 mm (area_equivalent); delta 14.912 mm > 0.500 mm |

## Unresolved / missing limits

Explicit unresolved keys across coupled results: `xmax_mm`, `front_chamber_volume`, `rear_chamber_volume`, `calibrated_two_port`. These are **not** substituted with zero or a nominal value.

## Evidence and provenance

- heatmap: `heatmap.png`
- `same_voltage.csv`: per-frequency same-voltage quantities for every coupled pair.
- `same_target.csv`: per-frequency equal-target scenarios (95/105/110 dB).
- `summary.json`: machine-readable summary with parity/power residuals and refusals.
- Every bracket row is `[inferred]`; interface matches are area-equivalent (`shape_verified=False`) or refused beyond the 0.5 mm catalog tolerance.
