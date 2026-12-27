# SAWMOD Rev 1.03: what was checked

2026-12-27, Linux cloud machine, 4 cores, no graphics card. Boundary Lab 0.5.1 at `5033c9d`, BEAT Engine 0.15.0, Julia 1.12.6, gmsh 5.0.0.
[Dossier and sources](../../research/typologies/SAWMOD_REV103_2026-12-27.md) · [Plan and PC steps](../../handoffs/sawmod_2026-12-27/README.md).
Simulation. The only measurements are John White's own, read by eye from his guide p.5.

![Rev 1.03 model](geometry.png)

Left: the solved model, blue is his throat mesh, orange his mid chambers, red the 1-inch driver. Right: green sealed chamber, yellow side bay, blue throat.

## Result

1. **Horn shape is right.** Median 0.36 mm from his printable part.
2. **Speaker model is right in size and closed.** 664 x 291 x 299 mm, 22.0 l, no open, doubled or flipped edges, all four air joins match triangle for triangle.
3. **It solves in Boundary Lab**, 10 of 10 frequencies, about 40 s each on 4 processor cores, and opens in its window without a message.
4. **The woofer polarity of Boundary Lab's example had to be reversed.** Otherwise woofers and mids cancel at the 350 Hz crossover.

## Built mesh [measured by `tools/cad/sawmod.py build`]

```
"width_mm": 664.0, "height_mm": 291.0, "depth_mm": 299.0, "sealed_litres": 22.0, "side_bays_litres": 15.54,
"open_edges": 0, "nonmanifold_edges": 0, "flipped_edges": 0, "air_files_msh41": true
"joins_exact": frontinterface true, sideinterface true, rearinterface true, wginterface true
```

The height of the waveguide module inside the sealed chamber is solved to give the published 22 l. It came out at 178 mm; the baffle opening in
the CAD is 186 mm, so the volume is believable. Same result with gmsh 4.13.1, 4.15.0 and 5.0.0.

## Whole speaker, Boundary Lab, 3 m, -6 dB full beam width against 10 degrees off axis

| Hz | H | V | Rear | On-axis with the example's woofer polarity | Reversed |
|---:|---:|---:|---:|---:|---:|
| 200 | 360 | 360 | -1 dB | 83.8 dB | 83.8 dB |
| 300 | **120** | 310 | -8 | 78.8 | **87.0** |
| 400 | **117** | 249 | -12 | 80.0 | **90.9** |
| 630 | 122 | 168 | -9 | 97.4 | 97.4 |
| 1000 | 77 | 111 | -18 | 104.6 | 104.6 |
| 1600 | 98 | 94 | -20 | 94.1 | 94.1 |
| 2500 | 117 | 83 | -39 | 98.9 | 98.9 |
| 4000 | 104 | 71 | -28 | 104.2 | 104.2 |
| 6300 | 97 | 96 | -33 | 99.9 | 99.9 |
| 10000 | 100 | 70 | -38 | 90.5 | 90.5 |

- Widths are for the reversed polarity. It was applied to the saved solve, which is what Boundary Lab's Channels window does; nothing was solved again.
- Phase between woofers and mids: 153 degrees at 300 Hz, 172 at 400. The example on its own box: 142 at 300.
- Against his measurements: H holding to about 300 Hz and V slowly narrowing both appear. Our 77 degrees at 1 kHz is narrower than his plot shows.
- **Levels are not flat** (90 to 105 dB). No EQ is set. Do not read this as the speaker's response.

## Horn alone, HornFab's own solver

`hornlab-search run --backend beat_cpu --config examples/typologies/sawmod_v103_waveguide.yaml`

```
run OK: seed J=5.60737, 1766 dofs, solve 28.4 s
```

| Hz | 500 | 643 | 828 | 1065 | 1370 | 1763 | 2269 | 2919 | 3756 | 4832 | 6218 | 8000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| H | 155 | 118 | 96 | 79 | 86 | 99 | 100 | 104 | 106 | 114 | 107 | 102 |
| V | 171 | 139 | 124 | 110 | 90 | 72 | 67 | 69 | 71 | 85 | 73 | 73 |

1.8 to 8 kHz, plain average and spread of the points: H 105 +-5, V 73 +-6. Free-standing horn, flat ideal source, no mid ports. `J` belongs to this brief only.

## Tests

`tests/test_sawmod_tool.py`: 8 passed. All offline tests that read configs, catalogs or indexes: 1075 passed, 25 skipped (local banks absent, Windows-only pins, no BoTorch).

## Not done

- No graphics card run, no 200-point solve, no mesh refinement study. The outer box mesh is about 22 mm, coarse above about 2.5 kHz; the throat mesh is his.
- Delays, levels and EQ are not tuned.
- Two failures on the way, both fixed and guarded: the solver refuses air volumes that are not Gmsh 4.1 text although Boundary Lab validates and opens them; and the two chambers must be cut together because they share the cone.
