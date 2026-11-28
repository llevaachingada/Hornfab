# FAV-001 variant contact sheets (2026-11-28)

Owner request (2026-11-20): a large high-res contact sheet of the newest horns from several 3D angles, with
horizontal and vertical cross-sections through the mouth, including plenty of beak and ATH-ridge combinations.
Geometry only (seed shapes; no new solves).

- `sheet_A_family.png` (3696 × 6420): FAV-001 (verify replay), P1 split-plane (k_v 3 + s_v), SplitCore, SplitCore at a 9° exit,
  FAV-001 on a 2" exit, room-targeted 90×50 / 90×60 (home), and the 400 mm cube at 1 kHz in 90×50 / 90×60 / 80×50.
- `sheet_B_ridge_beak.png` (3696 × 8310): ridge 8°, beak H −15 / V +15, ridge + beak, the two queued ridge+beak CMA
  seeds (home and room 90×50), and eight render-only variants:
  - ridge 12 + beak 25;
  - ridge 5 + diagonal beak −20;
  - reversed beak (H +20 / V −15);
  - ridge 10 + H/V/diagonal beak;
  - ridge 15 only;
  - room 90×50 ridge 10 + beak 20;
  - 400 mm cube ridge 8 + beak 15;
  - 400 mm cube ridge 12.

Columns: front 3/4, front, side (pyvista, `tools/render/render_views.py`, apricot, 1200 px), then H cut / V cut
/ mouth outline from the generator's own wall rows (`xsec.py`).
- **The 3D views are each scaled to fill their cell.** Compare sizes only in the cut column, which uses one
  mm scale for every design.
- Beak sign: + = lip toward the listener.
- Render-only configs (not queued, not solved) are in `configs_render_only/`. Depth was re-solved so each fits
  its envelope; the generator refuses beaks that fold the wall.
- Compositor: `sheet_hi.py` (150 dpi, wide cut column). The stock `tools/render/compose.py` sheet is fixed at 60 dpi.

**The PNG sheets are kept on disk only (not committed, ~20 MB).** Regenerate them with the scripts and configs in these folders.
