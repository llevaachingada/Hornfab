# Woofer research, 2026-12-08

> **Checked by the orchestrator:** the three audioXpress articles were opened and read. Only values stated in their text
> are used by the app (`examples/systems/driver_measurements/`). The articles also state dust cap diameters for the
> 10NW76 (3.5 in) and 10PR330 (3.8 in), which the notes below missed. Everything else here is an unverified research lead.
>
> **Piston model check:** frequency where the woofer is 3 dB down at 30 degrees.
>
> | Woofer | Lab | Ideal piston | Difference |
> |---|---|---|---|
> | B&C 10NW76 | 1600 Hz | 1746 Hz | +9% |
> | FaitalPRO 10PR330 | 1750 Hz | 1674 Hz | -4% |
> | Purifi PTT10.0X04 | 1500 Hz | 1646 Hz | +10% |


Research method: web search (WebSearch) + page fetch (WebFetch). No personal measurement.
DIYAudio pages: blocked 403 on all direct post/page attempts.
LoudspeakerDatabase.com: blocked 403 on all fetch attempts; search snippets only.
HiFiCompass: blocked 406 on direct fetch; accessible only via search snippets.
FaitalPRO datasheet PDFs: binary streams, text extraction failed.
Manufacturer pages with dynamic JS rendering: specs often not in HTML source; product pages sometimes return only placeholder HTML.

---

## faitalpro_10pr320 (8 ohm)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| Manufacturer product page | https://faitalpro.com/en/products/LF_Loudspeakers/product_details/index.php?id=101040140 | T/S, dimensions | High |
| Manufacturer PDF datasheet | https://faitalpro.com/products/files/10PR320/8/10PR320_datasheet_8.pdf | T/S, curves | High (binary; unreadable via fetch) |
| LoudspeakerDatabase | https://loudspeakerdatabase.com/Faital/10PR320_8%CE%A9 | T/S aggregate | Medium (blocked 403; search snippet only; Vas differs from mfr) |
| audioXpress Test Bench index | https://audioxpress.com/tags/Test-Bench?page=1 | Confirms no 10PR320 article | High |

**Independent measurements found:** None  
**Geometry (cone depth, surround, dust cap):** Not published  

---

## faitalpro_12pr300 (8 ohm)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| Manufacturer product page | https://faitalpro.com/en/products/LF_Loudspeakers/product_details/index.php?id=101050110 | T/S, dimensions | High |
| audioXpress Faital-Pro tag | https://audioxpress.com/tags/Faital-Pro?page=1 | Confirms no test bench article | High |

**Independent measurements found:** None  
**Geometry:** Not published  

---

## faitalpro_10pr330 (8 ohm)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| Manufacturer product page | https://faitalpro.com/en/products/LF_Loudspeakers/product_details/index.php?id=101040135 | T/S, dimensions | High |
| **audioXpress Voice Coil Test Bench** | https://audioxpress.com/article/test-bench-faital-pro-s-10pr330-10-pa-woofer | Measured Xmax, on-axis, 30-deg polar, breakup, distortion, enclosure sims | High (paywalled; intro accessible) |

**Independent measurements found:** Yes (audioXpress)  
**Key measured values:** Physical Xmax 4.70 mm; breakup ~3 kHz; 30-deg -3 dB ~1.75 kHz; distortion at 104 dB (compliance-limited)  
**XO conflict note:** Xmax definition differs (manufacturer winding+gap/3 vs physical)  
**Geometry:** Not published  

---

## eighteensound_10nw650 (8 ohm)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| Manufacturer product page | https://www.eighteensound.it/en/products/lf-driver/10-0/8/10NW650 | T/S, dimensions, mounting depth | High |
| Manufacturer PDF | https://www.eighteensound.it/en/products/lf-driver/10-0/8/10NW650.pdf | T/S, curves | High (PDF; binary/unreadable) |
| LoudspeakerDatabase | https://loudspeakerdatabase.com/18Sound/10NW650 | T/S aggregate | Medium (blocked 403; search snippet only) |

**Independent measurements found:** None  
**Geometry:** Not published (Mmd/Cms/Rms also not published)  

---

## bc_10nw76 (8 ohm)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| Manufacturer product page | https://bcspeakers.com/en/products/lf-driver/10/8/10NW76/ | T/S, dimensions | High |
| Manufacturer print page | https://www.bcspeakers.com/en/print/lf-driver/10/8/10NW76 | T/S confirmation | High |
| **audioXpress Voice Coil Test Bench** | https://audioxpress.com/article/test-bench-the-10nw76-pro-sound-high-spl-10-driver-from-b-c-speakers | On-axis, polar, breakup, distortion, Klippel, enclosure sims | High (paywalled; intro accessible) |
| LoudspeakerDatabase | https://loudspeakerdatabase.com/BC/10NW76 | T/S aggregate | Medium (blocked 403) |

**Independent measurements found:** Yes (audioXpress)  
**Key measured values:** ±2 dB 400 Hz–2 kHz; breakup at 2.3 and 3.2 kHz; 30-deg -3 dB ~1.6 kHz; 3H <0.75% at 104 dB; Klippel inductance swing 0.010–0.004 mH  
**Geometry:** Not published  

---

## bc_10ndl64 (8 ohm)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| Manufacturer product page | https://www.bcspeakers.com/en/products/lf-driver/10/8/10NDL64 | T/S, dimensions | High |
| LoudspeakerDatabase | https://loudspeakerdatabase.com/BC/10NDL64 | T/S aggregate | Medium (blocked 403; search snippet only) |
| audioXpress B&C Speakers tag | https://audioxpress.com/tags/BC-Speakers?page=3 | Confirms no 10NDL64 article found | Medium |

**Independent measurements found:** None  
**Geometry:** Not published  

---

## purifi_ptt10_0x04_nab_01 (4 ohm)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| Manufacturer shop page | https://ptt.purifi-audio.com/shop/ptt10-0x04-nab-01-ptt10-0x04-nab-01-2043 | T/S, dimensions, FRD/CAD download links | High |
| **audioXpress Voice Coil Test Bench** | https://audioxpress.com/article/test-bench-purifi-audio-ptt10-0x04-nab-01-10-midbass-woofer | LEAP T/S, on-axis, polar, breakup, distortion, cone description | High (paywalled; intro accessible) |

**Independent measurements found:** Yes (audioXpress)  
**Key measured values:** ±1.7 dB 300–2.2 kHz; breakup 2.8–5 kHz; 30-deg -3 dB ~1.5 kHz; 3H <0.5% 55–3000 Hz at 94 dB; dust cap ~89 mm convex aluminum  
**Geometry:** Dust cap diameter 89 mm confirmed by review; cone profile qualitative only  

---

## purifi_ptt10_0x08_nab_01 (8 ohm)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| Manufacturer shop page | https://purifi-audio.com/shop/ptt10-0x08-nab-01-ptt10-0x08-nab-01-2566 | T/S, dimensions, FRD/CAD download links | High |
| Erin's Audio Corner | https://erinsaudiocorner.com/driveunits/ | 4-inch Purifi reviewed; 10-inch not found | Medium |
| audioXpress Purifi tag | search result | Only 4 ohm variant test bench confirmed | High |

**Independent measurements found:** None for 8 ohm variant  
**Note:** 4 ohm review polar/distortion data may proxy; same mechanical assembly.  

---

## sbacoustics_satori_wo24p_8 (8 ohm)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| Manufacturer PDF datasheet | https://sbacoustics.com/wp-content/uploads/2024/04/9.5in-SATORI-WO24P-8.pdf | T/S, dimensions including mounting depth | High |
| HiFiCompass | https://hificompass.com/en/node/770 | Frequency response, distortion (blocked 406) | High (inaccessible) |
| DIYAudio WO24P threads | https://www.diyaudio.com/ | Community measurements mentioned | Medium (blocked 403) |
| audioXpress SB Acoustics tag | https://audioxpress.com/ | Satori MW16TX and TW29RN reviewed; WO24P-8 not found | High |

**Independent measurements found:** HiFiCompass page confirmed to exist but blocked (HTTP 406)  
**Geometry:** Mounting depth 116.4 mm stated in manufacturer drawing  

---

## faitalpro_10rs430 (8 ohm)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| Manufacturer product page | https://faitalpro.com/en/products/LF_Loudspeakers/product_details/index.php?id=151040095 | T/S, dimensions | High |
| audioXpress Faital-Pro tag | https://audioxpress.com/tags/Faital-Pro?page=1 | Confirms no test bench article | High |

**Independent measurements found:** None  

---

## faitalpro_12pr320 (8 ohm)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| Manufacturer product page | https://faitalpro.com/en/products/LF_Loudspeakers/product_details/index.php?id=101050135 | T/S, dimensions | High |

**Independent measurements found:** None  

---

## faitalpro_10pr300 (8 ohm)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| Manufacturer product page | https://faitalpro.com/en/products/LF_Loudspeakers/product_details/index.php?id=101040110 | T/S, dimensions | High |

**Independent measurements found:** None  

---

## eighteensound_10nw750 (8 ohm)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| Manufacturer product page | https://www.eighteensound.it/en/products/lf-driver/10-0/8/10NW750 | T/S, dimensions | High |
| Manufacturer PDF | https://www.eighteensound.it/en/products/lf-driver/10-0/8/10NW750.pdf | T/S, curves | High (PDF binary) |
| DIYAudio "war of monster 10 midbasses" | https://www.diyaudio.com/forums/multi-way/324260-war-10-monster-midbasses.html | Community FRD + distortion ZIP | Medium (blocked 403) |
| LoudspeakerDatabase | https://loudspeakerdatabase.com/18Sound/10NW750 | T/S aggregate | Medium (blocked 403) |

**Independent measurements found:** Community FRD reportedly available in thread ZIP; not accessible  

---

## eighteensound_10nmb420 (8 ohm)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| Manufacturer product page | https://eighteensound.it/en/products/lf-driver/10-0/8/10nmb420 | T/S, dimensions | High |
| LoudspeakerDatabase | https://loudspeakerdatabase.com/18Sound/10NMB420 | T/S aggregate | Medium (blocked 403) |

**Independent measurements found:** None  

---

## eighteensound_10nmba520 (8 ohm)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| Manufacturer product page | https://eighteensound.it/en/products/lf-driver/10-0/8/10NMBA520 | T/S, dimensions | High |
| Manufacturer PDF | https://eighteensound.it/en/products/lf-driver/10-0/8/10NMBA520.pdf | T/S, curves | High (PDF binary) |
| LoudspeakerDatabase | https://loudspeakerdatabase.com/18Sound/10NMBA520 | T/S aggregate | Medium (blocked 403) |

**Independent measurements found:** None  
**Data flag:** AIC (Active Impedance Control) secondary coil makes Le=0.01 mH a nominal figure only.  

---

## FaitalPRO HF108 / HF108R (compression)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| Manufacturer PDF | https://faitalpro.com/products/files/HF108R/8/HF108R_datasheet_8.pdf | Specs, curves | High |
| audioXpress Voice Coil Test Bench (2016, Dickason) | Exists per search results; URL returned 404 | On-axis, polar, impedance | High (inaccessible) |
| Parts Express listing | https://www.parts-express.com/FaitalPRO-HF108R-1-Neodymium-Compression-Horn-Driver-8-Ohm-2-3-Bolt-294-1054 | Specs summary | Medium |
| DIYAudio posts | Multiple posts blocked 403 | Community near-field measurements | Medium (inaccessible) |

**Independent measurements found:** audioXpress article confirmed to exist; URL not resolved; not accessible  

---

## B&C DE250 (8 ohm, 16 ohm variants)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| B&C manufacturer page | https://www.bcspeakers.com/en/products/compression-driver/1-0/8/de250 | Specs, dimensions, mounting | High |
| B&C Thomann datasheet PDF | https://images.static-thomann.de/pics//atg/atgdata/document/specs/269338.pdf | Specs + response/impedance graphs | High (PDF binary; not readable via fetch) |
| Parts Express | https://www.parts-express.com/B-C-DE250-8-1-Polyimide-Horn-Driver-8-Ohm-2-3-Bolt-294-605 | Specs summary | Medium |

**Independent measurements found:** None (datasheet PDF contains response/impedance curves, binary only)  

---

## FaitalPRO HF1440 (compression)

| Source | URL | Supports | Trust |
|--------|-----|----------|-------|
| Manufacturer PDF | https://faitalpro.com/products/files/HF1440/8/HF1440_datasheet_8.pdf | Specs, curves | High |
| Parts Express listing | https://www.parts-express.com/FaitalPRO-HF1440-1-1-4-Neodymium-Compression-Horn-Driver-8-Ohm-294-1327 | Specs summary | Medium |
| DIYAudio dedicated thread | https://www.diyaudio.com/forums/multi-way/336505-hf1440-ring-compression-driver-faital-pro.html | Community measurements | Medium (blocked 403; snippets in search only) |

**Independent measurements found:** Community measurements exist in diyaudio thread; blocked from access  
**Community snippet summary:** Response hump of ~12 dB around 2.5 kHz; usable from ~500 Hz–700 Hz with appropriate EQ/horn.  

---

## What research can and cannot replace

### Now supported by published/accessible sources

| Quantity | Support level |
|----------|---------------|
| T/S parameters (all woofers) | Good — manufacturer values confirmed; two independent T/S checks (10PR330 via audioXpress, Purifi 4 ohm via audioXpress) |
| On-axis frequency response shape, breakup frequency | Partial — 10PR330 and 10NW76 (audioXpress), Purifi 4 ohm (audioXpress). All others: manufacturer SPL curves (binary PDF, unreadable here) |
| Upper crossover limit (from polar) | Partial — 10PR330 ~1.75 kHz, 10NW76 ~1.6 kHz, Purifi 4 ohm ~1.5 kHz confirmed independent. All others: manufacturer range only |
| Distortion at stated SPL | Partial — 10NW76 (104 dB, 3H <0.75%), Purifi 4 ohm (94 dB, 3H <0.5%). All others: not found |
| Compression driver frequency response | Manufacturer spec + snippets only; no independent accessible test for HF108, HF1440, DE250 |
| Dust cap diameter (Purifi PTT10 4 ohm only) | 89 mm confirmed by audioXpress review |
| Mounting depth behind baffle | Computed from manufacturer total depth and flange figures (stated); SB Acoustics Satori: drawing-stated 116.4 mm |

### Still needs real measurement

| Quantity | Reason |
|----------|---------|
| Cone depth (all drivers) | No manufacturer publishes this numerically; not derivable from web sources |
| Surround width (all drivers) | Same; not web-accessible for any driver here |
| Dust cap diameter (all except Purifi 4 ohm) | Not published numerically; scaling from photos is unreliable |
| Acoustic center / phase response (all) | Not obtainable from web. Phase measurement requires a calibrated mic, gated measurement, and known reference. This is the most consequential gap for horn integration work. |
| Actual off-axis polar at 45 and 60 degrees | Partial independent data at 30 degrees only; 45/60 not found for any driver |
| Distortion at high SPL (most drivers) | Only 10NW76 and Purifi 4 ohm have independent distortion data |
| 10NW750 community FRD | File reportedly in diyaudio ZIP; site blocked; download not attempted |
| HiFiCompass WO24P-8 measurement | Site returned 406; data confirmed to exist but inaccessible |
| Independent confirmation for 8 ohm Purifi PTT10 | 4 ohm review only found; same mechanical assembly but separate test not located |
| Compression driver near-field / plane-wave-tube response | Community measurements mentioned for HF108R and HF1440 but all diyaudio pages blocked |
