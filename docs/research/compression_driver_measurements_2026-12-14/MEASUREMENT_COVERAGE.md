# Measurement coverage and priorities

Legend: PWT = plot of tube SPL (not complex); Z = impedance magnitude plot unless explicitly stated; FR = horn response; H/V = angular data; D = distortion; decay = derived time-frequency plots, not an original impulse. None below confirmed as downloadable calibrated complex files. Sources keyed in SOURCE_MANIFEST.csv.

| Detailed priority | PWT | Z | FR/polar | Nonlinear | Limitation |
|---|---|---|---|---|---|
| DH450-8 | not located | loaded/free | ME10v2 H; manufacturer H/V maps; ATH | H2/H3 104 dB reference | ME10v2 cutoff 1500; not proof at 900 |
| BMS 5530ND-8 | manufacturer lead | loaded/free | LTH102 H/V + AudioHorn | 104 dB ref and separate 95 dB comparison | raw phase missing |
| CDX1-1720 | yes | yes | 90×40 and ATH forum | not verified | 1500 Hz min |
| CDX1-1425 | yes | yes | 90×40, independent STH100 | comparison plot lead | 2500 Hz min |
| D290Py-B-8 | forum claim only | manufacturer graph | WGP14-255 + multi-horn lead | forum lead | direct PWT post inaccessible |
| HF1440-8 | not located | manufacturer lead | X34, MX, RCF950 reported | H2/H3 95 dB ref | best sample shown; not output sweep |
| 18Sound 1090 | not located | unknown | AudioHorn X family | H2/H3 95 dB ref | price and exact variant need verify |
| 18Sound 1460 | not located | unknown | X34 polar | H2/H3 95 dB ref | exact model variant and price verify |
| 18Sound 1480N | not located | unknown | X34 polar | H2/H3 95 dB ref | exact variant and price verify |
| RCF CD350 | not located | manufacturer lead | AudioHorn | matched-output comparison | US price lead $168.95 not full listing |
| BMS 4550 | manufacturer lead | manufacturer plots | older same-horn comparison | low-end distortion/IM | BMS site PWT units inconsistent; verify source PDF |
| BMS 4552ND | PWT spec | manufacturer lead | AudioHorn family; historical comparison may be different variant | comparative distortion | do not equate 4552 and ND until verified |
| HF108R-8 | not located | manufacturer | AudioHorn | H2/H3 95 dB | compare HF108 separately |
| HF108-8 | not located | manufacturer | ATH Gen2 | not verified | uncalibrated ATH |
| DE250-8 | not located | manufacturer | independent leads | forum comparison leads | 1600 Hz manufacturer min |
| DE160-8 | not located | manufacturer | manufacturer | not verified | 2000 Hz min |
| HF10AK | not located | manufacturer lead | not verified | not verified | revisit current variant |
| HF146 | not located | manufacturer 16 ohm | LTH142 manufacturer | not verified | do not transfer 16 ohm data |
| D2200Ph-8 | not located | manufacturer lead | manufacturer | not verified | 2-inch limited band |

Public source routes checked: AES and RWTH, COMSOL/SpeakerLAB, AudioHorn France, ATH, Voice Coil, Crowe, German DIY/Hifi forums, French francis.audio, diyaudio, manufacturer products (Celestion, PRV, BMS, B&C, Faital, RCF), FRD/ZMA database leads. A derived FRD/ZMA site explicitly states data are digitized and phase absent; never infer raw phase from extensions. Raw formats searched FRD/ZMA and REW MDAT; other requested extensions and multilingual markets require more targeted work. No proof files do not exist. No cross-source voltage/SPL harmonization yet.

## Extraction protocol
Prioritize original numerical files if publicly licensed. Store URL, date, original figure, author, checksum only when bytes actually held, revision, fixture, voltage, distance, gate, smoothing, polarity/time reference, sample count and rights. If chart permitted, use vector paths or manual points calibrated from log-frequency and linear dB axes; record pixel bounds and trace color; duplicate point checks by independent extraction, estimate uncertainty from pixel/axis/line thickness, and preserve digitized vs interpolation files. Do not interpolate beyond support, smooth away narrow features, or convert absolute SPL if normalization unknown. Image copyrights and raw dataset licenses unresolved; retain links not full copyrighted copies. This pass did not digitize charts or retrieve original source bytes; manifest hashes remain blank, no claimed curve files.
