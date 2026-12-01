# WP1a — Ath reference geometry readout

2026-11-30. Produced by the designer's Ath `V2026-09a`
(SHA256 `4795B08E…003D8D`) in isolated directories under
`reference/ath_benchmark_2026-11-30/*/ath_runs/`. Raw `.geo`, resolved `config.txt` and the
exported `surface.npz` are kept beside each run. `surface.npz` is a gmsh 4.15 triangulation of
Ath's own boundary, mirrored from quarter symmetry, in millimetres.

## ATH CORE, free-standing (ATH_ORIG)

Script: `CORE_2026/scripts/core_block_01.ath`, sha256 `6394d750…82623`, author bytes unchanged.

| Quantity | Value |
|---|---|
| Throat diameter (`r0` 25.0) | 50.0 mm nominal; source-cap area 1 947 mm² (π·25² = 1 963.5) |
| Nominal length `L` | 260 mm |
| Realised length (with `s1`/`s2`) | **352.63 mm** = the printed "Device length" |
| Mouth (measured at the mouth plane) | **≈591 × 407 mm** |
| Device envelope (incl. roundover lip) | **635.82 × 437.70 mm** |
| Mounting | free-standing (`ABEC.SimType = 2`) |
| Mesh throat angle (Ath average) | **1.059°** nominal `a0 = 1.2°` |
| Matched wavefront radius | 1 352.55 mm |
| Mouth roundover | 42 mm, 6 segments; mouth angle 1.858° |
| Angular mesh | NA = 100, NAC0 = 10, quarter symmetry |
| Wall / source tags | `SD1G0` 911 292 mm² / `SD1D1001` 1 947 mm² |
| Bounding box | x ±318.10, y ±219.04, z −10.41 … 352.63 mm |

The negative z minimum is the rear overhang (`RearShape 3`, `FrontOffset = 40`, `Step = 50`).
`Device length = 352.63 mm` is the horn **after** the `s1/s2` throat stretch (our own build of
`s1 = 1.14, s2 = 0.025` reproduces 352.6 mm; `s1 = s2 = 0` gives 260.0 mm), not a rear-shell
depth. The printed `Device width x height = 635.82 × 437.70 mm` is the widest envelope including
the 42 mm mouth roundover; at the mouth plane the envelope measures ≈591 × 407 mm. Never quote
636 mm as the CORE aperture.

`sf(4,12,15,16,1,0.618,p)` in the wall-angle law is the author's superformula call. Its presence
alone makes this script unrepresentable in our importer (see `03_PARITY.md`).

## ATH CORE, published enclosure (ATH_ORIG)

Script: `CORE_2026/scripts/core_block_08.ath`, sha256 `4e599641…30452d`. Same horn contour inside
`Mesh.Enclosure { Spacing 40,40,40,40; Depth 370; EdgeType 1; EdgeRadius 30 }`, CC BY 4.0.
Not yet run: the enclosure route changes the acoustic domain, not the horn surface, and our
importer refuses the enclosure members it uses. Kept for the P1/P2 mounting decision.

## Tritonia (ATH_DERIVED syntax, author parameters)

As published (Ath 4.9 keys) is preserved byte-exact; V2026-09a refuses it
(`Parsing NULL expression!`). The modern-block mapping
(`TRITONIA_2021/derived/tritonia_2026_syntax.ath`) runs and gives:

| Quantity | Value |
|---|---|
| Throat diameter | 36.0 mm (`r0` 18); source-cap area 1 018.5 mm² (π·18² = 1 017.9) |
| Length | 135.0 mm |
| Mouth (measured) | **422.00 × 364.00 mm** |
| Mounting | `ABEC.SimType = 1` (infinite baffle; tag `I1-2` 4 529 mm² at dense resolution) |
| Mesh throat angle (Ath average) | 4.828° (nominal `a0 = 4.2°`) |
| Matched wavefront radius | 213.87 mm |
| Wall tags, dense | `SD1G0` + `SD2G0` (split by `SubdomainSlices`) |
| Bounding box | x ±211.03, y ±182.03, z 0 … 135.00 mm |

The 422 × 364 mm mouth independently matches the "422 x 364 mm; 1,4" throat" waveguide quoted by
the author in the adjacent post (#12,087). That is corroboration of the parameter mapping, not
proof: the 4.9 surface remains unexecuted.

## Reproducing an Ath run

```powershell
# per case: a clean directory containing ath.exe and the script bytes as ath.cfg
Copy-Item ath.exe <case-dir>\
Copy-Item <script>.ath <case-dir>\ath.cfg
# the argument must be an existing dotted path; its stem is the output directory
& <case-dir>\ath.exe <case>.cfg
# then export the tagged surface (mm, mirrored to full)
.venv\Scripts\python.exe tools/ath_benchmark/export_surface.py --geo <case-dir>\<case>\bem_mesh.geo `
    --out reference/ath_benchmark_2026-11-30/<source>/ath_runs/<case>/surface.npz `
    --quadrants 1 --label <case>
```

`ath.exe` prints `<destination>: No such file or directory` before creating the destination
directory; that line is normal. A dotted argument is required — a bare stem crashes the process.

## Mesh-only overrides used, and why

| Override | Case | Effect |
|---|---|---|
| `Mesh.AngularSegments 80→240`, `LengthSegments 26→78`, `ThroatResolution 5→1.5`, `MouthResolution 10→3`, `CornerSegments 4→8` | Tritonia dense | surface-sampling convergence only; no physical parameter changed |
| remove `Mesh.SubdomainSlices = 26` | Tritonia native build | importer refuses free-standing subdomain interfaces; surface unchanged |
| `allow_large_mesh=True` (build kwarg, not a config key) | Tritonia native dense | CPU geometry build only; no GPU |

No physical parameter, morph value or source/mounting semantic was changed in any reference run.
