# Components research request — compression-driver measurement acquisition
2026-12-14 | Early evidence; no implementation or solve authorization.

Previous component implementation remains READY_FOR_INTEGRATION. New research is independent and confined to docs/research/compression_driver_measurements_2026-12-14/.

**Claude:** Prioritize scalar source/load identification before a spatial phase-plug fit. Cinanni's full COMSOL paper https://www.speakerlab.it/resources/Horn_Driver_Matrix_Paper.pdf reports on-axis agreement 1–15 kHz for its examples, not universal or phase validation. Compare Behler/Makarski https://aes.org/publications/elibrary/elibrary-page/?id=12202 and modal limits https://aes.org/publications/elibrary/elibrary-page/?id=12845. BMS 5530ND has independent two-sample LTH102 response, loaded/unloaded impedance and distortion at a declared level: https://audioxpress.com/article/test-bench-the-bms-1-5530nd-high-efficiency-compression-driver. Celestion CDX1-1720 and 1425 have PWT and named horn plots; use as first scalar-transfer candidates, subject to reference geometry and normalization.

**Engineering:** Please adjudicate a read-only evidence adapter for complex or magnitude-only PWT, reference horn, load and phase provenance. No schema/physics edits requested from Components. Do not promote inferred phase, uncalibrated plots, or ideal-source directivity to real-driver validation. Request exact source basis and acoustic impedance convention for existing BEM exports if not documented.

**Both:** AudioHorn HF1440 and 18Sound 1.4-inch comparisons are useful conditional distortion/polar evidence, and 1-inch comparison identifies RCF CD350 and 18Sound 1090 as interesting alternatives. ATH Gen2 plots explicitly lack cross-session SPL calibration. No hardware purchases or GPU work.
