# Crossover feasibility matrix, 800–1600 Hz

Scope: can an affordable 1" or 1.4" compression driver carry the high-pass at 800/900/1000/1200/
1500/1600 Hz, judged from published evidence only. This is an L1 screening table. It does not
prove a mounted result; a driver that passes here can still fail on a particular horn, and a driver
marked BELOW is not forbidden, only unsupported by its own published minimum.

Verdicts:

- **OK** — at or above the maker's published minimum crossover (with its stated slope where one is
  printed).
- **BELOW** — below the published minimum. Usable only with a steeper slope or a lower-cutoff horn
  than the maker assumed; both are unproven here.
- **NO** — more than ~20 % below the published minimum; reject for this band.
- **UNKNOWN** — the acquired text does not print a minimum crossover.

| Driver | Exit | Sensitivity (published) | Power | Published min xo (slope) | 800 | 900 | 1000 | 1200 | 1500 | 1600 |
|---|---|---|---|---|---|---|---|---|---|---|
| BMS 4550 | 1" | 113 dB (1 W/1 m, CD 90/75) | 80 W AES | 800 Hz (slope n/p) | OK | OK | OK | OK | OK | OK |
| 18 Sound ND1460A | 1.4" | 110 dB | 160 W program | 800 Hz @12 dB/oct | OK | OK | OK | OK | OK | OK |
| Faital HF1440 | 1.4" | not captured | not captured | 700 Hz (n/p) | OK | OK | OK | OK | OK | OK |
| Faital HF146 | 1.4" | not captured (16 Ω) | not captured | 900 Hz (n/p) | BELOW | OK | OK | OK | OK | OK |
| BMS 5530ND | 1" | 113 dB on 90x75 | 80 W AES | 1000 Hz (n/p) | BELOW | BELOW | OK | OK | OK | OK |
| BMS 4552ND | 1" | 113 dB | 80 W AES | 1000 Hz (n/p) | BELOW | BELOW | OK | OK | OK | OK |
| PRV D290Py-B | 1" | 109 dB | 90 W nom. | 1000 Hz @12 dB/oct; 900 Hz @18 | BELOW | OK* | OK | OK | OK | OK |
| B&C DH450-8 | 1" | 109 dB (2.83 V/1 m) | 80 W cont. | 1000 Hz, 2nd order+ | BELOW | BELOW | OK | OK | OK | OK |
| Faital HF108 | 1" | 109 dB | 60 W AES | 1300 Hz (n/p) | NO | NO | NO | BELOW | OK | OK |
| 18 Sound HD1050 | 1" | 107 dB | 100 W program | 1400 Hz @12 dB/oct | NO | NO | NO | BELOW | OK | OK |
| Celestion CDX1-1720 | 1" | 107 dB | 50 W AES | 1500 Hz @12 dB/oct | NO | NO | NO | BELOW | OK | OK |
| RCF CD350 | 1" | 108 dB | 50 W AES | not stated (range 1.2–20 kHz) | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN |
| Celestion CDX1-1425 | 1" | 108 dB | 25 W AES | 2500 Hz @12 dB/oct | NO | NO | NO | NO | NO | NO |

\* 900 Hz only with the 18 dB/oct slope the maker prints for that frequency; the 12 dB/oct rating
is 1000 Hz. Do not use 900 Hz with a 12 dB/oct electrical filter.

Notes on the columns:

- A published minimum crossover is tied to the maker's own horn and filter. A lower-cutoff horn can
  move the acoustic limit down, but the driver's thermal and displacement limits do not move with
  the horn. Both sides of that trade are outside this table.
- RCF CD350: the 1.2 kHz figure in the datasheet is the bottom of the *frequency range*, not a
  crossover recommendation. Its SPL curve is now digitized from the acoustic page and peaks at
  110 dB near 1.3 kHz, but the impedance trace is withheld (scale conflict with the printed 6.5 Ω
  minimum), so no verdict is assigned.
- The 1.4" Faital drivers can be used lower than a 1" driver in principle, but only the printed
  minimum is scored here.

## Woofer side

The acquired Faital woofers are not the limiter in this band on paper: their published frequency
ranges extend well above 1600 Hz (for example 10PR300 prints 60–5000 Hz). The real constraints are
directivity match and the tweeter, not the woofer's on-axis bandwidth.

| Woofer | Nominal size | Published sensitivity | Published range | NET air volume | Xdamage |
|---|---|---|---|---|---|
| Faital 8PR155 | 8" | see datasheet | see datasheet | 1.06 dm³ | 10.65 mm |
| Faital 10PR300 | 10" | see datasheet | 60–5000 Hz | 1.30 dm³ | 14 mm |
| Faital 10PR320 | 10" | see datasheet | see datasheet | 1.30 dm³ | 17 mm |
| Faital 12PR300 | 12" | see datasheet | see datasheet | 1.90 dm³ | 14 mm |
| Faital 12PR320 | 12" | see datasheet | see datasheet | 1.90 dm³ | 17 mm |

Directivity warning for 800–1000 Hz: a 10" or 12" cone is already narrowing at those frequencies
(ka > 1 above roughly 350–430 Hz for these diameters), so an 80x50 horn crossed at 800 Hz will
usually be wider than the woofer there. That is a system-integration decision, not a driver
rejection; it is recorded so an 800 Hz row is not read as a free win.

## L1 candidate combinations (magnitude evidence only)

Ranked by how much of the band is covered by published minima, not by price (prices were not
acquired in this lane).

1. **BMS 4550 + Faital 12PR320, 800–1000 Hz** — the only 1" driver here rated at 800 Hz; the 12"
   woofer's range covers the band. Watch the directivity mismatch at 800 Hz.
2. **18 Sound ND1460A + Faital 12PR300, 800–1000 Hz** — 1.4" exit, 800 Hz rating, more displacement
   headroom than a 1"; requires a 1.4" horn.
3. **Faital HF1440 + Faital 10PR320, 800–1000 Hz** — 1.4" exit, 700 Hz rating; the 10" keeps the
   directivity mismatch smaller than a 12".
4. **BMS 5530ND or B&C DH450-8 + Faital 10PR300, 1000–1200 Hz** — both are 1" 80 W drivers with a
   1 kHz minimum; the Voice Coil measurements exist for both, on different horns.
5. **PRV D290Py-B + Faital 8PR155, 1000–1200 Hz** — cheapest-looking pairing on paper (8" midbass,
   1" driver), 1000 Hz at 12 dB/oct; 900 Hz only at 18 dB/oct.

Excluded from this band: Celestion CDX1-1425 (2500 Hz minimum). RCF CD350 is held at UNKNOWN until
a minimum-crossover statement is found.

## What would falsify a row

A mounted measurement of the driver on the intended horn at the proposed crossover, at the intended
level, showing the intended slope. Until then every OK is "plausible on published magnitude
evidence", and every BELOW is "not supported by the maker's own rating".
