# Smallest useful source-model comparison

Goal: decide what the acquired magnitude evidence actually supports before any driver model is
built. Three comparisons, all from the digitized CSVs; no phase was reconstructed and no model was
fitted to a chart.

## 1. Same driver, PWT versus horn (Celestion CDX1-1720 and CDX1-1425)

Both drivers have two published sheets from the same maker: a plane-wave-tube curve and a horn
curve. Everything else (driver, maker, normalisation statement) is equal, so the difference is the
acoustic load.

| Driver | PWT mean, 1–10 kHz | Horn mean, 1–10 kHz | Difference |
|---|---|---|---|
| CDX1-1720 | 101.9 dB | 107.6 dB | +5.7 dB |
| CDX1-1425 | 138.7 dB printed (axis +40 dB) | 104.5 dB | −34.2 dB printed; +5.8 dB if the shift is exactly 40 dB |

Result: one number, about **+5.7 dB**, describes the maker's own horn loading for both drivers in
the passband. The 1425 sheet's +40 dB axis offset is consistent with that same +5.7 dB, which is a
useful cross-check on the offset, but it does not prove the offset is exactly 40 dB. The offset is
therefore recorded, not applied in any shared data file.

What this does **not** say: that any horn adds 5.7 dB. It is the difference between one maker's PWT
and one maker's unnamed horn. Transferring it to a different horn, or to another maker, is not
supported.

## 2. Independent laboratory versus manufacturer (BMS 5530ND)

| Source | Load | Passband mean, 1–10 kHz |
|---|---|---|
| Voice Coil Test Bench (independent) | LTH102, 60x50 | 109.5 dB |
| BMS datasheet | CD 90/75 horn | 113 dB (printed) |
| BMS datasheet | PWT | 117 dB / 1 mW (printed) |

The independent lab result is 3.5 dB below the maker's 90x75 figure, on a different and narrower
horn. That is the expected direction and a plausible size, but it is not a validation of either
number: the horns differ and the normalisations are not identical. The two agree well enough that
the maker's 113 dB figure is not contradicted; the 117 dB PWT figure is untested by the Voice Coil
data.

## 3. Two independent-lab drivers on different horns (DH450-8 vs 5530ND)

Voice Coil measured both on named horns: DH450-8 on ME10v2 (90x60, cutoff 1500 Hz), 5530ND on
LTH102 (60x50). Their passband means are 107.3 dB and 109.5 dB over 1–10 kHz (2–5 kHz: 109.1 and
109.6 dB).

This is **not** a driver A/B: the horns differ in pattern and cutoff. It is useful as a bound on
how much two competent 1" drivers on two different horns can differ in the passband: about 2 dB
over 1–10 kHz, and under 1 dB over 2–5 kHz. A candidate shortlist that ranks these two drivers by
a few tenths of a dB from these curves would be ranking the horns, not the drivers.

## What the comparison supports

1. Use the Voice Coil DH450-8 and 5530ND curves as the primary absolute references; their horn,
   distance and drive level are printed.
2. Use manufacturer PWT or small-waveguide curves for shape and impedance minimum, not for absolute
   level.
3. If a single horn-loading allowance is needed for a maker's own horn, 5–6 dB is the only
   evidence-backed figure in this set, and it is per maker and per horn, not universal.
4. Do not rank drivers from curves measured on different horns at the sub-dB level.

## What is still missing

- Phase for every driver. No chart was inverted or Hilbert-transformed.
- A measured transfer for the intended horn. The smallest next comparison that would add real
  information is one mounted measurement (or one BEM solve) of a single shortlisted driver on the
  intended horn, compared with its digitized free-air/PWT magnitude. That is a validation of the
  horn, not a driver promotion.
- Price. Affordability is the owner's shortlist criterion; no price was acquired here.
