# 12-Inch Woofer Research — 2026-12-08

Research for home two-way horn + woofer system: 12-inch woofer below a large horn, XO
roughly 700–1200 Hz, owner cannot measure drivers.

---

## Part 1 — Independent Lab Tests

Three audioXpress / Voice Coil Test Bench articles where the -3 dB at 30° frequency is
stated in the article text (not read from a graph).

| Model | Imp | –3 dB @ 30° | On-axis flat band | Breakup | XBl 10% | XC 10% | Physical Xmax | Dust cap | Distortion level | Source |
|---|---|---|---|---|---|---|---|---|---|---|
| B&C 12NDL88 | 8 Ω | **900 Hz** | ±2.5 dB, 400 Hz–2.1 kHz | 2.1 kHz | 6.4 mm | 6.2 mm | 8.0 mm | 4.5 in | 104 dB @ 1 m (baffle 15×14 in) | [audioxpress.com](https://audioxpress.com/article/Test-Bench-B-C-Speakers-12NDL88-12-Woofer) |
| REDCATT 121XR-X8 | 8 Ω | **~900 Hz** | ±2.1 dB, 200 Hz–2 kHz | 2.3 kHz | 8.49 mm | 10.17 mm | 6.35 mm | 4.25 in | 104 dB @ 1 m, 9.2 V (baffle 16×14 in) | [audioxpress.com](https://audioxpress.com/article/test-bench-the-xr-x-pro-sound-woofer-from-redcatt) |
| B&C 12CXN88 *(coax)* | 8 Ω | **1000 Hz** | ±2.3 dB to 2.8 kHz (woofer) | not stated | 5.4 mm | 5.1 mm | 5.25 mm | 4.5 in | 104 dB @ 1 m (baffle 15×16 in) | [audioxpress.com](https://audioxpress.com/article/test-bench-b-c-speakers-pro-sound-12cxn88-12-coax-driver) |

**Notes on Sd and published Xmax**: Sd not stated in text for any article; must be read from
graphs or derived. Published Xmax not independently given in the REDCATT or CXN88 articles.
Klippel XBl and XC limits are both smaller than physical Xmax for 12NDL88 (6.4 / 6.2 vs
8.0 mm), consistent with typical high-power pro-audio drivers.

---

## Part 2 — Manufacturer T/S Data for New Candidates

Five candidates with complete data from maker's own product page (URL given), all 8 Ω.
Excludes FaitalPRO 12PR300 and 12PR320 already in library.

### B&C 12NDL88 (also Part 1 tested)

Maker page: https://www.bcspeakers.com/en/products/lf-driver/12-0/8/12ndl88

Re 5 Ω · Le 1.3 mH · Bl 19.9 Tm · Sd 522 cm² · Xmax 8 mm (definition not printed) ·
Fs 51 Hz · Qms 5.0 · Qes 0.29 · Qts 0.27 · Mms 71 g · Vas 52 L · cutout 282 mm ·
OD 315 mm · depth 140 mm · sensitivity 98 dB (method not printed) · box 40 L / 65 Hz.
Cms, Rms, Mmd, AES standard not printed; "1400 W Continuous program power" only.

Fit assessment: neodymium, very high Bl for a woofer, Qts 0.27 wants a moderate-size
reflex box. Response smooth to 2.1 kHz per lab test. Excellent horn companion at 98 dB.

### Eighteen Sound 12W750

Maker page: https://www.eighteen-sound.com/en/products/lf-driver/12-0/8/12W750

Re 5.2 Ω · Le 0.95 mH · Bl 18.0 Tm · Sd 531 cm² · Xmax 8 mm (definition not printed) ·
Fs 49 Hz · Qms 7.0 · Qes 0.3 · Qts 0.28 · Mms 57 g · Vas 73 L · cutout 280 mm ·
OD 310 mm · depth 148 mm · sensitivity 97 dB 1W/1m · box 60 L / 60 Hz.
Cms, Rms, Mmd not printed; power listed as "1200 W continuous pink noise."

Fit: Qts 0.28 fits a 60 L reflex well. Interleaved sandwich 75 mm voice coil for high power.
Good for a living-room two-way that plays moderately loud.

### B&C 12PE32

Maker page: https://bcspeakers.com/en/products/lf-driver/12/8/12PE32

Re 5.8 Ω · Le 1.2 mH · Bl 19.1 Tm · Sd 522 cm² · Xmax 2.8 mm · Fs 51 Hz · Qms 7.6 ·
Qes 0.19 · Qts 0.18 · Mms 37 g · Vas 101 L · cutout 282 mm · OD 315 mm · depth 135 mm ·
sensitivity 101 dB (method not printed) · box 31 L / 85 Hz.
Cms, Rms, Mmd, AES standard not printed; "250 W nominal / 500 W continuous."

Fit: extremely high sensitivity (101 dB) makes it an ideal companion to a large horn.
Xmax 2.8 mm is low — only suitable when horn XO is high enough that excursion demand
at home listening levels stays inside that limit. Best in a compact, well-tuned reflex.

### B&C 12MH32

Maker page: https://bcspeakers.com/en/products/lf-driver/12/8/12MH32

Re 5.2 Ω · Le 0.83 mH · Bl 22.3 Tm · Sd 522 cm² · Xmax 5 mm · Fs 53 Hz · Qms 7.2 ·
Qes 0.2 · Qts 0.19 · Mms 54 g · Vas 63 L · cutout 282 mm · OD 316 mm · depth 133 mm ·
sensitivity 101 dB (method not printed). Recommended box not printed.
Cms, Rms, Mmd, AES standard not printed; "400 W nominal / 800 W continuous."

Fit: highest Bl in the group (22.3 Tm). Very low Qts (0.19) requires careful bass loading
— horn-loaded bass or a tightly tuned vented box. Pairs very well with large-horn CD drivers.
101 dB sensitivity. The hardest to load correctly but potentially the most controlled midrange.

### FaitalPRO 12PR310

Maker page: https://faitalpro.com/en/products/LF_Loudspeakers/product_details/index.php?id=101050130

Re 5.4 Ω · Le 0.61 mH · Bl 14.4 Tm · Sd 533 cm² · Xmax 4.92 mm (same formula as PR300) ·
Fs 54 Hz · Qms 11.6 · Qes 0.41 · Qts 0.40 · Mms 46.9 g · Mmd 33.0 g · Cms 0.19 mm/N ·
Vas 73.5 L · Rms 1.4 kg/s · cutout 282 mm · OD 316 mm · depth 135 mm · sens 99 dB 1W/1m.
AES power not printed on page.

Fit: companion to the PR300/320 family. Higher Qts (0.40) is better for a moderate reflex
box (40–60 L). Rms and Cms both printed, making simulation straightforward. Very similar
footprint to other PR-series.

---

## Part 3 — Verification of Existing Files

Both existing 12-inch YAML files verified against maker pages (2026-12-08):

| File | Maker page | Result |
|---|---|---|
| `faitalpro_12pr300.yaml` | faitalpro.com id=101050110 | **MATCH** — all numerical fields identical |
| `faitalpro_12pr320.yaml` | faitalpro.com id=101050135 | **MATCH** — all numerical fields identical |

One annotation item (not a data error): both YAMLs use the field name `sens_db_2v83` and
the maker page labels sensitivity "1W/1m". For 8-ohm drivers, 1W/1m = 2.83V/1m (same
physical measurement), so the values are correct. The field name's "2v83" label is a minor
annotation inconsistency, not a numerical mismatch.

---

## What Was Not Found

- **Beyma 12MCS500 / 12LEX1300Nd**: beyma.com product pages redirected to homepage and
  datasheets returned as binary PDF (unreadable via WebFetch). Third-party summaries exist
  (toutlehautparleur.com) but do not qualify as maker-page data per the brief. Beyma
  products should be fetched from the official catalog in a future session.
- **Lavoce WAN123.00 / WAN123.01**: lavoce.audio domain did not resolve. Official PDFs
  are hosted on distributor sites. Revisit when official site is reachable.
- **FaitalPRO 12RS430**: found (Fs 30 Hz, 93 dB sensitivity) — excluded as a poor fit for
  a 700–1200 Hz XO home two-way (too low sensitivity, designed as a subwoofer).
- **SB Acoustics 12-inch**: only subwoofer models found (Fs 19–24 Hz); no suitable
  12-inch midwoofer from SB Acoustics for this application.
- **Independent lab tests for Eighteen Sound 12W750, B&C 12PE32/12MH32**: no audioXpress
  Test Bench articles found that state the -3 dB/30° frequency in text for these models.
- **Sd stated in article text**: none of the three Part 1 articles stated Sd numerically
  in text; a graph-read value would be needed.

---

*Research date: 2026-12-08. All values paraphrased from source text; no values read from
graphs. Source URLs noted on every entry. No personal or project information sent to any
external site.*
