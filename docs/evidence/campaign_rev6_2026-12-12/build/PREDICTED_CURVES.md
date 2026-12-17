# Predicted curves from the stored BEM responses (build-package, Lane B)

Lane B, 2026-12-12. These are the horn-side predicted curves for the three package candidates, read
from each design's stored `response.npz` (screen-class solve: 24 frequencies 250-8000 Hz, 73 angles
in 2.5 deg steps on each plane, balloon 4096 directions, `distance_m: 10.0`). CPU only, no solve.

```
.venv\Scripts\python.exe tools\analysis\rev6_predicted_curves.py --design <design dir> \
    --out docs\evidence\campaign_rev6_2026-12-12\build\curves\<label>.csv --label <label>
```

Full per-frequency tables: `build/curves/home_e914a2d42736.csv`,
`build/curves/compact_0bd4e9795ca3.csv`, `build/curves/compact_11f1bdb1a69f.csv`.

## Home finalist `e914a2d42736`

| f (Hz) | on-axis (dB rel) | H bw -6 dB | V bw -6 dB | DI (dB) |
|---:|---:|---:|---:|---:|
| 500 | +1.16 | 115.2 | 168.7 | 4.51 |
| 900 | +5.97 | 76.8 | 99.0 | 6.80 |
| 1550 | +5.56 | 73.8 | 58.8 | 7.95 |
| 3311 | -1.19 | 77.4 | 50.0 | 8.43 |
| 6218 | -7.28 | 75.5 | 50.7 | 8.21 |
| 8000 | -8.46 | 70.5 | 46.3 | 8.57 |

## Compact best-strict `0bd4e9795ca3`

| f (Hz) | on-axis (dB rel) | H bw -6 dB | V bw -6 dB | DI (dB) |
|---:|---:|---:|---:|---:|
| 500 | -1.54 | 126.9 | 180.0 | 4.03 |
| 900 | +4.68 | 94.3 | 100.8 | 6.44 |
| 1550 | +5.80 | 74.8 | 70.1 | 7.54 |
| 3311 | -0.98 | 82.6 | 55.2 | 8.01 |
| 6218 | -6.56 | 78.0 | 51.2 | 8.21 |
| 8000 | -7.54 | 70.1 | 45.6 | 8.59 |

## Compact best-F `11f1bdb1a69f`

| f (Hz) | on-axis (dB rel) | H bw -6 dB | V bw -6 dB | DI (dB) |
|---:|---:|---:|---:|---:|
| 500 | -1.82 | 128.2 | 180.0 | 4.02 |
| 900 | +4.64 | 94.4 | 100.3 | 6.43 |
| 1550 | +5.76 | 75.3 | 70.3 | 7.50 |
| 3311 | -0.91 | 81.0 | 55.6 | 8.03 |
| 6218 | -6.47 | 76.9 | 51.5 | 8.23 |
| 8000 | -7.32 | 68.0 | 45.2 | 8.69 |

## How to read these

- **On-axis is relative to the mean over 350-8000 Hz**, not to 1 kHz and not absolute. All three
  curves tilt: about +6 dB near 1-1.5 kHz and -7 to -8.5 dB at 8 kHz relative to the band mean. That
  is the raw BEM axis response with **no crossover, no EQ, no driver roll-off**; it is what the
  crossover must flatten, not a finished loudspeaker curve.
- **H beamwidth** is 75-82 deg over 900-6300 Hz for all three, i.e. the 80 x 50 target is held in H.
  **V beamwidth** settles near 50 deg above ~3 kHz but is 59-70 deg at 1.5 kHz and reads 180 deg at
  500 Hz (no -6 dB crossing inside +-90), which is the expected loss of V control below the horn's
  cutoff.
- **DI** rises from about 4 dB at 500 Hz to 8.5 dB at 8 kHz. The balloon DI uses the equal-area
  weighting the contract assumes for the Fibonacci balloon; the sin-theta comparison printed by the
  tool differs by 0.3-0.4 dB at 250 Hz, which the package should treat as the method's spread, not
  as a design difference.
- The Home and compact shapes produce almost the same beamwidth/DI above 1.5 kHz; the compact is
  ~1.5-2.5 dB less sensitive between 500 Hz and 900 Hz, which is its smaller mouth.

## Known gaps (do not read past these)

- **Screen class only.** These are EPW 8 screen solves, not verify-class or installed solves; no
  `L_spk`, no SYS-18 null count, no cabinet, no woofer, no crossover.
- **One solve per design, one source model, no replicate**; a 0.1 dB feature is not evidence.
- **No absolute sensitivity**: the response is uncalibrated; do not compare these levels across
  designs as efficiency.
- The 2.5 deg angular sampling limits beamwidth interpolation near a sharp null, and the 24-frequency
  screen grid undersamples above 4 kHz (the campaign's own note on the spliced top octave applies).
- Nothing here has been measured on a prototype.
