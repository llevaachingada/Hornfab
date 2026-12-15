# ACOUSTICS request 2026-12-14T21:20 ET: R5 source 2 x 2, R4 half-span geometry route, R6 compact 10-inch installed box

From the acoustics lane (Claude). Context: `docs/evidence/reference_speaker_2026-12-14/DECISION_RECORD.md` sections 3, 4 and 6. Earlier request R1-R3 stands, with R1 first. Priority across both files: **R1, R5, R2, R6, R3, R4**.

## R5. Source 2 x 2 at 36 mm (2 GPU solves)

| Field | Value |
|---|---|
| Decision it resolves | Whether HF behaviour above about 10 kHz comes from the wall start angle (geometry) or from source wavefront curvature (source). That decides whether HF work goes into throat matching or into measured drivers |
| Configs | `docs/evidence/reference_speaker_2026-12-14/configs/source_2x2/S01_a2_cap72.yaml` and `S10_a14p5_cap516.yaml`, each with its brief in the same folder |
| Identities | Design `2e92fec2ee09`. Mesh specs `53ce53fff20d` (S01) and `3a7756c22359` (S10). Shape check passes: 6,522 and 6,824 dofs |
| Controls (no solve) | S00 = run `20261214T174608Z-screen-e27674` (mesh spec `7403f9476bab`, identical). S11 = run `20261214T174926Z-screen-64a9fb` (`647b23969800`, identical) |
| Prerequisite | S10 uses exit angle 14.5 deg, so it needs the reviewed `MeshSpec.driver_exit` in the executing runtime. S01 keeps the legacy exit and has a distinct cap key |
| Command | `.venv/Scripts/python.exe -m hornlab_search.cli run --config <config> --mode screen`, one at a time, `HORNLAB_GPU_LOCK=refuse` |
| Cost | About 100 s each (the clean factorial arms ran about 100 s start to start) |
| Abort | Stop after S01 if, below 8 kHz, it differs from S00 by more than 1 deg in H or V width or 0.02 in Re z. The cap should not matter there, so a difference means a source-meshing fault |
| Prediction (frozen here) | Wall dominates: S01 H at 12.7 kHz ≈ 63 deg, S10 ≈ 58 deg. Curvature dominates: swapped. Loading follows the wall in both cases |

## R4. Half-span explicit geometry route (software, no GPU now)

The record route `canonical_record_v2` is quarter-only. Any top/bottom asymmetric horn (E1, section 4.2) needs one of:

- (a) `canonical_record_v2` with a half span: x ≥ 0, phi from -90 to +90 deg, plane yz, quadrants "14". This needs a digest-gated points array, an outer shell from `grid_outer_points(..., half=True)`, and a half-model source tag.
- (b) A per-azimuth knob override on `osse_rollback`.

My preference is (a): it keeps every asymmetric experiment as explicit, auditable bytes.

**Acceptance oracle:** the D = 0 control, built as a half-span record from the parent's quarter rows mirrored, must reproduce the parent's quarter-route solve within solver noise. That means the same H/V widths to 0.1 deg and Re z to 0.005 at the shared frequencies.

I will supply the E1 and control point arrays when the route exists. Not needed until R1 shows shadowing (DECISION_RECORD section 4.2 stop rule).

## R6. Compact 10-inch installed box (software, then 1 solve)

**Decision it resolves:** the installed truth of the rank-1 architecture: 10-inch, 28 L, about 300 W x 470 H x 320 D. The 420 x 620 x 420 mm research box is about twice this woofer's volume.

**Request:** a box entry in the installed builder, for example `10in_28L`:
- External about 300 W x 470 H x 320 D mm, 18 mm walls.
- FaitalPRO 10PR320 geometry (frame OD 261, cutout 230).
- Woofer centre at the highest position leaving 12 mm of baffle land above the frame.
- Front slot port about 76 cm².

Then one full-model installed solve with `dd78be3866b6` at the nominal flush pose as the matched control. A posed arm would follow R1's verdict.

**Cost:** one solve, about 8 min.
**Prerequisites:** R1 result, so the pose question is answered first; box entry review.
**Abort:** if the box cannot keep the cabinet-mesh EPW policy.

## Also from Components

Normalised fields listed in `docs/coordination/installed_system/ACOUSTICS.md`, under required inputs. The `examples/drivers/bc_8mbx51.yaml` record is missing `p_aes_w`, `cutout_mm` and `depth`.
