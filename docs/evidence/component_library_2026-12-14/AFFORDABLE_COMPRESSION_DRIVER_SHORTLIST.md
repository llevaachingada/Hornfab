# Affordable compression-driver shortlist and verified additions · 14 December 2026

Deliverables 2–3 of the Components lane. Early shortlist for a compact active two-way main with an
external subwoofer near 80 Hz. **No HF1440 product assumption is used anywhere**; HF1440 remains one
anchor among eighteen and is not a reference standard here.

## How these records were made

- Manufacturer product pages were opened directly on **2026-12-14** (B&C, Celestion, PRV Audio,
  FaitalPRO). Every technical value comes from that page.
- Prices are **US retail** figures observed on 2026-12-14, with the retailer, SKU and URL stored in
  `drivers/market/economics_us_2026-12-14.yaml`. Where only a search-result snippet exposed the
  price, the row says `retailer_search_snippet`; it is never promoted to `retailer_listing`.
- A price that could not be verified is `null` with a written reason. It is not estimated from a
  different impedance variant, a European listing, or an older research note.
- Evidence grades stay separate: `published` (manufacturer page/PDF) for technical fields;
  retailer evidence grades for price only. Nothing assumed is promoted to published.

## Price tiers used (lower-inclusive US dollars)

| Tier | Range |
|---|---|
| `under_75` | 0 ≤ p < 75 |
| `75_to_125` | 75 ≤ p < 125 |
| `125_to_200` | 125 ≤ p < 200 |
| `premium` | p ≥ 200 |

## Shortlist

| Variant | Exit | Published min XO | Sens. | Power (manufacturer's own label) | US price 2026-12-14 | Tier | Usable by published data |
|---|---|---|---|---|---|---|---|
| PRV Audio D290Py-B-8 | 1 in (25.4 mm) | 1000 Hz @ 12 dB/oct (900 Hz @ 18) | 109 dB | 90 W nominal / 180 W program | $69.91 (Parts Express 294-2833) | under_75 | 650–19 000 Hz published band; the strongest affordable two-way HF candidate in this batch |
| PRV Audio D2200Ph-8 | 2 in (50 mm) | 800 Hz @ 12 dB/oct (650 Hz @ 18) | 107 dB | 100 W nominal / 200 W program | $69.91 (Parts Express 294-2802) | under_75 | 800–9000 Hz (−10 dB) only: a midrange driver, **not** full-band HF for a two-way |
| B&C DE10-8 | 1 in (25 mm) | 2500 Hz | 107 dB | 20 W nominal / 40 W continuous | $62.10 (Parts Express 294-600) | under_75 | Very compact (Ø90 × 53 mm) but a 2.5 kHz floor and 20 W nominal restrict it to high-crossover use |
| Celestion CDX1-1010-8 | 1 in (25 mm) | 2200 Hz @ 12 dB/oct | 107 dB | 15 W AES / 30 W continuous | $52.50 (Loudspeakers Plus; Amplified Parts $45.00 same day) | under_75 | Cheapest verified record; low power and a 2.2 kHz floor |
| B&C DE160-8 | 1 in (25 mm) | 2000 Hz | 107 dB | 40 W nominal / 80 W continuous | $121.20 (US Speaker) | 75_to_125 | Larger motor (Ø102 × 61 mm), Mylar diaphragm, 2 kHz floor |
| Celestion CDX1-1425-8 | 1 in (25 mm) | 2500 Hz @ 12 dB/oct | 108 dB | 25 W AES / 50 W continuous | **unknown** (Parts Express 294-2132 back-ordered; no numeric US price) | unknown | Aluminium diaphragm, neodymium, 0.39 kg, published repair kit T5503; price and stock unresolved |
| B&C DE250-8 *(existing anchor)* | 1 in (25 mm) | 1600 Hz | 108.5 dB | 60 W nominal / 120 W continuous | $137.46 (Parts Express 294-605) | 125_to_200 | Existing production anchor, priced here only to anchor the Pareto axis |
| PRV Audio D290Py-B-8 vs B&C DE250-8 | — | 1000 vs 1600 Hz | 109 vs 108.5 dB | 90 vs 60 W nominal | 69.91 vs 137.46 | — | At the published numbers the PRV is cheaper and crosses lower; that is a **published-spec** comparison, not a measured acoustic one |

Deterministic filter + Pareto output for this tier:
`data/under_75_pareto.json` (front: `CDX1-1010-8`, `D2200Ph-8`, `D290Py-B-8` over price/min-XO/
sensitivity — every other candidate is excluded for an unknown price, not ranked last).

## Six verified catalog additions

Files under `drivers/catalog_extensions/`, schema `hornfab_driver_catalog_v1`, parsed by the
production `load_driver()`. Body mechanics live in `drivers/market/mechanical_us_2026-12-14.yaml`.

| Field group | D290Py-B-8 | D2200Ph-8 | DE10-8 | DE160-8 | CDX1-1010-8 | CDX1-1425-8 |
|---|---|---|---|---|---|---|
| Actual exit | 25.4 mm | 50 mm | 25 mm | 25 mm | 25 mm | 25 mm |
| Exit angle | null / unknown | null / unknown | null / unknown | null / unknown | null / unknown | null / unknown |
| Adaptation throat | unknown | unknown | unknown | unknown | unknown | unknown |
| Mounting | 2×M6 on 76.2 mm + 3×M6 on 61.1 mm | 4×M6 on 101.6 mm | 2×M5 180° on 76 mm | 2×M6 180° on 76 mm | screw, 35 mm thread Ø (pitch unpublished) | 2×M6 on 76 mm |
| Body | Ø120 × 64 mm, 2.05 kg | Ø133 × 65.5 mm, 2.9 kg | Ø90 × 53 mm, 0.8 kg | Ø102 × 61 mm, 1.7 kg | Ø90 × 52.8 mm, 0.8 kg | Ø90 × 58 mm, 0.39 kg |
| Phase plug | unpublished | unpublished | unpublished | unpublished | unpublished | unpublished |
| Published P12 params | none | none | `le_mh: 0.1` | `le_mh: 0.11` | none | none |
| Model complete | no | no | no | no | no | no |
| Min crossover | 1000 Hz 12 dB/oct | 800 Hz 12 dB/oct | 2500 Hz (slope unstated) | 2000 Hz (slope unstated) | 2200 Hz 12 dB/oct | 2500 Hz 12 dB/oct |
| Sensitivity | 109 dB (2.83 V/1 m; horn unstated) | 107 dB (2.83 V/1 m; horn unstated) | 107 dB (conditions unstated) | 107 dB (conditions unstated) | 107 dB (1 W/1 m on a "typical horn", 2π) | 108 dB (1 W/1 m on a "typical horn", 2π) |
| Power | 90 W nominal | 100 W nominal | 20 W nominal | 40 W nominal | 15 W AES | 25 W AES |
| Band | 650–19 000 Hz | 800–9 000 Hz | 1500–18 000 Hz | 1500–18 000 Hz | 1500–20 000 Hz | 2000–20 000 Hz |
| Replacement diaphragm | not published | not published | not published | not published | not listed | kit T5503 (8 Ω) |

Rules applied without exception:

- **A combined exit is never converted to a scalar angle** and no published angle is halved or
  doubled. None of these six manufacturers publishes a half/full convention, so all six stay
  `unknown`; a throat cannot be generated from them without a drawing or measurement.
- **No phase-plug behaviour is inferred** from a wall or exit angle.
- **No P12 parameter is borrowed** from another driver or from a voice-coil diameter, so
  `p12_complete: false` and `as_compression_driver()` refuses all six with the exact missing keys.
- **No nominal inch class is converted to a diameter**: the actual diameters above are the
  manufacturer's own mm figures (e.g. D2200Ph 50 mm, not 50.8 mm).

## Leads not catalogued in this pass (status: unresolved, not recommendations)

| Candidate | Why it is still a lead |
|---|---|
| FaitalPRO HF10AK / HF108R | Parts Express showed $331 / $259 in a snippet — outside affordable tiers at that retailer; no independent US price verified |
| FaitalPRO HF104 | Manufacturer page not located by the known product-ID pattern in this pass; price unverified |
| FaitalPRO HF10RK | The manufacturer's archived-products page lists it; US price unavailable, so no current-purchase record |
| 18 Sound HD1050 | Page opened (phase-plug text, 1.4 kHz claim) but the numeric table is in a PDF that was not parsed; price unverified |
| Beyma CD14Nd | Prior research note quotes ~$263 (2026-10-28) — not re-verified this pass and above the affordable tiers |
| Dayton Audio D250P-8 / PRO Neo-8 / Peerless DFM-2535R00-08 | Parts Express prices seen ($24.98–$42.00) but the manufacturer datasheets were not retrievable (site blocked / no page); no technical record can be made from a price alone |
| Eminence PSD3006-8 | Prior note says discontinued at the cited retailer (~$215, 2026-10-28) |
| PRV D4400Ti / D3500TiH-Nd | 1600 Hz / 1000 Hz floors and 2 in exits; poor fit for a compact 1.2–2 kHz two-way, and prices quoted in the 2026-10-28 note were not re-verified |

## What this shortlist does and does not license

- **Does**: give Engineering priced, dated, source-linked identities with honest mechanical data for
  deterministic selection and Pareto reporting.
- **Does not**: establish absolute output, distortion, compression, installed directivity, or that
  any candidate suits a specific horn. Every one is blocked from absolute level by missing P12 data
  and from installed claims by missing geometry and measured transfer.
- **Next verification step** (cheap, CPU-free): obtain exit-angle conventions and phase-plug
  construction from manufacturer drawings (or a physical measurement) for the two or three
  candidates that survive the system-level choice, and a measured impedance/complex transfer before
  any driver-specific selection claim (installed plan §2 gate 3).
