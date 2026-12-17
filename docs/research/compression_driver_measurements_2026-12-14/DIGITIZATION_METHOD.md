# Digitization method, calibration and validation

All digitized files are in `data/digitized/` with a matching `*_ledger.json`. Each ledger row stores
the source image, its SHA-256, the fitted axis transforms and the extracted range. Scripts are in
`scripts/`.

## 1. Method

1. **Frame detection** — the plot frame is the outermost row/column pair whose dark-pixel count
   exceeds a fraction of the image width/height. Gridlines are then removed by the same rule.
2. **Axis calibration** — linear fits through printed tick labels:
   - raster charts: label centres measured as connected dark runs in the margin;
   - vector PDFs (Faital): `pdftotext -bbox-layout` tick coordinates, converted to rendered pixels.
3. **Trace isolation**:
   - single-colour thin traces: colour mask + per-column vertical midrange;
   - Celestion: two red traces, tracked separately with a prediction/slope rule;
   - PRV: the largest connected orange component is the curve; smaller orange components are
     watermark letters.
4. **Sampling** — the traced curve is interpolated on a 12-points-per-decade log grid, limited to
   the frequency span the trace actually covers. No flat extrapolation is emitted.
5. **Uncertainty** — the half line thickness converted to the axis unit, plus a reading floor.
   Where a column spans a near-vertical curve segment, the span inflates the uncertainty for that
   point instead of pretending the value is sharp.

## 2. Axis readings that were checked independently

- **PRV D290Py-B**: the response y axis is 120/106/92/78/64/50 dB (14 dB per label), not a 10 dB
  ladder; the impedance axis is 25/20/15/10/5/0 Ω. An independent vision pass read both axes from
  upscaled margin crops; a first hypothesis of a 120–20 dB axis was rejected. The "Hz" unit text in
  the label row is excluded from the x calibration.
- **Voice Coil**: SPL frames 60–120 dB (5 dB minor grid); LMS impedance is log-log, calibrated from
  the printed 200/100/50/20/10/5/2/1 Ω labels.
- **Celestion**: frame x 20 Hz–20 kHz; left axis 50–120 dB except the 1425 PWT sheet (90–160 dB);
  right axis 0–70 Ω.

## 3. Validation against printed facts

| Extraction | Printed / expected | Digitized | Verdict |
|---|---|---|---|
| DH450-8 mounted impedance minimum | 7.06 Ω at 4.73 kHz | 6.99 Ω at 4.79 kHz | 1 % low, accepted |
| DH450-8 free-air resonance peak | ~71–78 Ω near 1 kHz | 71.6 Ω at 1.02 kHz | accepted |
| 5530ND mounted impedance minimum | 8.36 Ω at 8.7 kHz | 8.16–8.23 Ω at 8.7 kHz | 2.4 % low, accepted |
| 1720 passband level (PWT sheet) | 107 dB sensitivity | 104–105 dB | 2–3 dB low; chart trace vs datasheet normalisation differ, recorded |
| 1425 PWT maximum | +40 dB offset sheet | 141.2 dB printed | offset recorded, not removed |
| D290Py-B passband maximum | 109 dB at 2.83 V/1 m | 111.2 dB at 3.8 kHz | within a few dB on a small waveguide, recorded |
| CD350 passband maximum | 108 dB sensitivity | 110.3 dB at 1.34 kHz | within ~2 dB on the printed 1 W/1 m axis, accepted |

Known residual biases, deliberately **not** corrected:

- Low-frequency impedance reads about 0.1–0.4 Ω below the printed Re on both Voice Coil charts
  (DH450 5.3–5.4 Ω vs Re 5.71; 5530ND 5.9–6.1 Ω vs 6.18). This is a chart-reading bias at the
  bottom of a log axis, not a data error to be smoothed away.
- The DH450 mounted curve has a near-vertical segment around 800–900 Hz. A single magnitude is not
  well defined there; the sampled value is the segment midrange and its uncertainty is inflated.
  Do not read a sharp resonance apex from this extraction.

## 4. What was deliberately not done

- No phase was reconstructed from a magnitude chart.
- No T/S parameters were fit to a chart.
- No smoothing was applied across a resonance, and no point was deleted to make a curve look clean.
- No chart was re-scaled to match a datasheet sensitivity; mismatches are reported in
  `MEASUREMENT_CONDITIONS.md` instead.
- **RCF CD350 impedance was withheld.** The page's second trace maps to 2.4–27 Ω on the printed
  0–80 Ω axis, while the datasheet prints a 6.5 Ω minimum. Either the axis reading or the trace
  identity is unresolved, so only the SPL curve is published. The impedance stays UNKNOWN rather
  than being forced to agree.

## 5. Reproduce

```powershell
cd C:/Users/hunte/Hrns/hornlab-search
.venv\Scripts\python.exe -B docs/research/compression_driver_measurements_2026-12-14/scripts/digitize_voicecoil.py
.venv\Scripts\python.exe -B docs/research/compression_driver_measurements_2026-12-14/scripts/digitize_faital_pdf.py
.venv\Scripts\python.exe -B docs/research/compression_driver_measurements_2026-12-14/scripts/digitize_celestion.py
.venv\Scripts\python.exe -B docs/research/compression_driver_measurements_2026-12-14/scripts/digitize_prv.py
```
