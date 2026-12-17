# B5 / A.6 - alternate-angle replay of compact responses (report-only)

Pool: 839 compact occurrences (outer width <= 355.6 mm) from the Explorer DB, tiers {'verify': 17, 'screen': 822}, briefs matching ['room_landscape', 'compact', 'reseed_rosse', 'rd2c', 'hyb_ba'] plus every compact verify row. P0 is the official profile; P1-P5 are report-only and change no stored result.

| profile | H band/window | V band/window | W1 valid | in-window | worst RMS median / p90 | <=285 | 285-325 | 325-355.6 |
|---|---|---|---:|---:|---|---:|---:|---:|
| P0_home | H 900-8000 Hz, 75-85 | V 1600-8000 Hz, 45-55 | 787 | 13 | 9.53 / 20.05 | 1/228 | 2/185 | 10/426 |
| P1_80x60 | H 900-8000 Hz, 75-85 | V 1600-8000 Hz, 55-65 | 787 | 43 | 13.94 / 33.06 | 16/228 | 9/185 | 18/426 |
| P2_80x60_on | H 1200-8000 Hz, 75-85 | V 1800-8000 Hz, 55-65 | 825 | 30 | 16.24 / 30.65 | 11/228 | 4/185 | 15/426 |
| P3_90x60 | H 1200-8000 Hz, 85-95 | V 1800-8000 Hz, 55-65 | 825 | 9 | 7.46 / 24.74 | 2/228 | 2/185 | 5/426 |
| P4_90x70 | H 1400-8000 Hz, 85-95 | V 2000-8000 Hz, 65-75 | 838 | 15 | 20.10 / 22.36 | 1/228 | 3/185 | 11/426 |
| P5_100x70 | H 1400-8000 Hz, 95-105 | V 2000-8000 Hz, 65-75 | 838 | 2 | 9.30 / 9.42 | 0/228 | 2/185 | 0/426 |

## Support / censor

| profile | H censored | V censored | H missing | V missing |
|---|---:|---:|---:|---:|
| P0_home | 50 | 5 | 0 | 0 |
| P1_80x60 | 50 | 5 | 0 | 0 |
| P2_80x60_on | 13 | 1 | 0 | 0 |
| P3_90x60 | 13 | 1 | 0 | 0 |
| P4_90x70 | 0 | 1 | 0 | 0 |
| P5_100x70 | 0 | 1 | 0 | 0 |

## Contrasts

- P1 vs P0 is the pure angle effect (same 900/1600 Hz onsets; V window 45-55 -> 55-65).
- P2 vs P1 is the onset effect at the fixed 55-65 V target (V onset 1600 -> 1800 Hz).
- No causal claim is made across bands: a wider target at a later onset is a different measurement, not evidence that the horn changed.

Limits: the pool is the compact / 80x50 campaign census available with raw cuts, not the whole archive. Width is the stored outer dimension. A censored plane is reported as censored, never filled with a number.
