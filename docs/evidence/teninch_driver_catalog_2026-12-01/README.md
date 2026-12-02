# 10-inch home hi-fi / monitor woofer catalog expansion (2026-12-01)

Scope: owner-requested catalog additions in the canonical checkout at HEAD 07c3027f on HAL. Additive C8 T/S YAMLs and separate system geometry documents, plus narrow GUI discovery correction. No new acoustic solve, no git mutation, no modification to concurrent dirty woofer_seed.py, no change to historical default study driver cohort. Data are manufacturer-sourced, not independently measured by HornFab.

## Priorities by use

- Efficient all-round reference: existing FaitalPRO 10PR320; Eighteen Sound 10NW650 is a close alternative (similar Sd, Fs, Xmax, sensitivity). 10NW750 trades 2 dB nominal sensitivity for a motor with copper and demodulation rings; strong monitor research candidate, not independently proved quieter than the 10PR320. 10PR330 is the independently tested ferrite alternative (higher Fs); B&C 10NDL64 a smaller-Sd pro reference; B&C 10NW76 a high-headroom reference with independent polar/nonlinear data and higher Fs.
- Sub-supported dedicated midbass: 10NMBA520 (AIC, published Le 0.01 mH, 4 mm Xmax, 100.5 dB); confirm secondary coil configuration and impedance before modeling beyond simple screening. Manufacturer's 275 mm bolt circle exceeds stated 260 mm OD; not imported. 10NMB420 historical comparator, manufacturer's page names 10NW650 as alternative/current model. 10PR300 already in library.
- Bass-first active 2-way: FaitalPRO 10RS430, 91 dB, Fs 32 Hz, Xmax 13.57 mm (manufacturer's winding-gap formula). Larger stroke but heavier cone; measure 700-1600 Hz response/distortion before selection. Premium low-distortion reference: PURIFI PTT10.0X04/08-NAB-01 (separate 4/8-ohm identities, 88/84.2 dB at 2.83 V, Xlin 14.75 mm). These demand much more LF voltage/power and horn attenuation than efficient drivers; compare at same acoustic output, not voltage or nominal watts.
- SB Acoustics Satori WO24P-8 is nominal 9.5 inch, included as a home-monitor reference, smaller 255 cm2 Sd; broad radiation can worsen matching to narrower horns. IEC power 90 W (not AES). Manufacturer drawing and retailer corroboration for 209.3 mm mounting diameter. PURIFI live product pages publish 135 W 100h rated noise power; conservative mapping to existing p_aes_w, not equivalent AES rating. Earlier 8-ohm PDF has TBD; 450 W long-term maximum is not imported. Geometry completeness remains false. Power comparisons across protocols need caution.

## Source routes

See each YAML's source and notes for numeric provenance and unit conversions. Additional relevant evidence:
- https://audioxpress.com/article/test-bench-faital-pro-s-10pr330-10-pa-woofer (independent 0/15/30/45-degree response; 30-degree -3 dB around 1.75 kHz; response rise through 800 Hz then drop; 104 dB test).
- https://audioxpress.com/article/test-bench-the-10nw76-pro-sound-high-spl-10-driver-from-b-c-speakers (independent polar and Klippel data; not a same-fixture head-to-head with domestic drivers).
- https://audioxpress.com/article/test-bench-purifi-audio-ptt10-0x04-nab-01-10-midbass-woofer (independent 4-ohm distortion at 94 dB and polar results, not directly comparable to 104 dB pro tests).
- https://hificompass.com/en/node/770 (independent Satori WO24P-8 measurement).
- https://www.diyaudio.com/community/threads/10-cd-horn-2-way.375829/ and page-2 (community experience; not controlled ranking).
- https://www.diyaudio.com/community/threads/war-of-the-10-monster-midbasses.324260/ (comparative DIY measurements; page 5 flags microphone contribution to THD; do not rank all by those curves).
- https://www.diyaudio.com/community/threads/best-midbass-for-xt1086-1095n-in-2-2-5-way.284663/ (upper-midrange/dispersion concerns for 10NDL64 near 2 kHz; not a reason to reject at 800-1300 Hz).
- https://www.diyaudio.com/community/threads/best-8-midbass.327209/ (10NW650 response anecdote; 10NMBA520 alternative).
- https://www.diyaudio.com/community/threads/findings-from-extensive-driver-testing.434746/ (context for low-level testing; do not substitute subjective preferences for calibrated data).
- Beyma 10G40 is a candidate for subsequent intake: current catalog https://www.beyma.com/wp-content/uploads/Catalogo-Beyma-2026-web-2.pdf (8-ohm entry, Fs45/Qts.30/Sd380cm2/Xmax7mm); screenshot retrieval failed due to size, current individual product page did not expose numeric drawing; retailer https://usspeaker.com/beyma%2010G40-1.htm states depth120 vs catalog118 mm. Hold numerical geometry record pending exact datasheet. AE TD10M/TD10X and SICA candidates warrant manufacturer-data / measurement follow-up; not imported from third-party aggregated data.

## Replayed system evidence

13 near-10-inch drivers (11 new plus 10PR300/320), two 12-inch originals, all 15 selectable from fresh GUI backend. The GUI previously silently hid additive YAMLs because hw_drivers called load_driver_catalog with stems=None (historical four-driver defaults). Now it enumerates valid YAML stems and passes them explicitly. Existing default seed cohort untouched; GUI screen_argv and _drivers_arg accept added IDs; 16-selection maximum remains. Existing browser process on port 8799 did not answer the read-only GET within 2 seconds; restart/reload normally when safe. No live process restarted.

Executed run_seed_screen in memory for v04 5c54310f27b4 and FAV007 ce14b43d58c8, 13 drivers, 2 sampled boxes/driver, existing spec. Both returned exactly:
```
{'drivers_loaded': 13, 'drivers_rejected': 0, 'boxes_considered': 26, 'boxes_rejected': 26, 'bl_panel_fit_rejected': 18, 'xo_hypotheses': 0, 'xo_rejected': 0, 'placements_considered': 0, 'placements_rejected': 0, 'candidates_kept': 0, 'pareto_front_rows': 0, 'shortlist_rows': 0}
```
Reason: sparse archived 18-frequency grid (1 sample in 827.75 Hz +/-1/3 octave, 3 required) and tiny 2-box sample with inherited box/BL panel-fit gates. No claim that all driver/box pairs fail. Do not weaken frequency support or gate; use dense archived 300-2500 Hz response if identity matches, or request bounded new verification, and use a suitable cabinet spec for sub-supported monitors.

Independent diagnostic (same stored 1065.04 Hz H node, +/-30 degrees, ideal pistons only, no interpolation): for v04, ordinary pro drivers span 1.214-1.264 dB RMS angular shape mismatch; FAV007 1.789-1.840; q10 1.515-1.566. Satori 1.373/1.948/1.674. PURIFI 1.197/1.772/1.499. Thus Sd-only proxy is almost unable to distinguish most true 10-inch woofers; meaningful ranking requires measured response, complex phase/source basis, cone geometry, motor nonlinearities, enclosure and crossover. Do not assign a new production objective. v04/FAV007 investigate 800-1100/700-900 Hz, larger CD q10 investigate 950-1400 Hz; actual driver loading and coherent installed results decide. For non-CD families compare combined radiation to actual brief, do not impose a CD gate.

## Tests

Reconstructed invocation (thread caps and PYTHONDONTWRITEBYTECODE=1):
```
.venv/Scripts/python.exe -B -m pytest -o addopts='' -q -p no:cacheprovider tests/system/test_teninch_catalog_2026_12_01.py tests/system/test_gui_hw_new.py tests/system/test_woofer_seed.py -m 'not slow and not gpu and not crosscheck'
```
Initial run 1 failed, 72 passed: exact float mm roundtrip 14.750000000000002 != 14.75. Corrected new test to check exact YAML raw value and SI conversion, no tolerance weakened. Final terminal bytes:
```
........................................................................ [ 98%]
.                                                                        [100%]
73 passed in 1.69s
pytest exit: 0
```

## Next admission work

1. Recover downloadable manufacturer FRD/ZMA and CAD for PURIFI as a benchmark; keep raw data, calibration fixture, angle/distance/voltage/baffle metadata and hashes. Obtain matching polar and distortion measurements (not frequency-response screenshot digitization for phase). Candidate 10NW750, 10NW650, existing 10PR320 and 10RS430 deserve first common SPL test. For low-level monitoring include THD/IMD around 80/94 dB and compression at realistic peaks, plus bass/mid IMD with sub highpass; do not extrapolate AES rating to sound quality. 
2. Install geometry only after manufacturer CAD or owner dimensions establish cone depth, surround width, dust-cap diameter and behind-baffle mounting depth. AIC driver electrical model remains approximate. 
3. Match horn LF grid and source basis; run full-domain geometry gate and installed coherent crossover on finalists. Enclosure study needs user-appropriate bounds (standalone vs sub-supported) and cabinet front dimensions, not a silent change to frozen/default study.
4. Integrator: include this evidence file in INDEX/evidence catalog and CODE_MAP pointer for GUI discovery test when integrating; update CONTINUITY/ISSUES under parent push rule. Shared files dirty at dispatch; not edited by this lane except append-only senior note. No git commit/push.
