# Asymmetric arms on the 1" body (X04: 25.4 mm exit, `g_k_v` 3) — CPU arrays, 2026-12-15 00:58 ET

Same construction, frame, invariants and checks as `../geometry_e1/README.md` (generator `scripts/e1_geometry.py`, now parameterised by `E1_RUN`/`E1_HASH`/`E1_OUT`;
run with `E1_RUN=runs/20261215T050239Z-screen-5b5995 E1_HASH=40a696512195`). Report `geometry_report.json`; arrays `40a6_<arm>.npz`.
Oracle: neutral half span equals the X04 quarter to 4.5e-13 mm and its mirror to 4.0e-13 mm; every arm's upper half byte-identical; wall 3.0 mm; no self-intersection.

| Arm | outer lower extent (local, mm) | vs 36 mm 7432 neutral |
|---|---|---|
| N (X04 neutral) | -157.9 | **17.0 mm smaller** than 7432's -174.9 (the slower V throat shortens the mouth to 322 mm) |
| E1_D80 | -156.6 | lip curl only |
| **F_dav-5** | **-146.0** | -28.9 mm vs 7432 neutral |
| F_dav+5 | -178.6 | sign control |
| T_beakv±15 | -157.8 / -158.0 | timing only |

The 1" body plus the lower-half flare gives the shortest lower extent of any Crowe-X variant so far, combining the HF lead with the spacing lever.
