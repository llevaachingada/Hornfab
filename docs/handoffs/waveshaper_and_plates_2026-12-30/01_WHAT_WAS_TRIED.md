# What was tried, what holds, what does not

2026-12-30, one evening, in the cloud on the CPU. No GPU, no print, no measurement. Start page: [README](README.md).
Labels: **V** read in a source. **S** our simulation. **C** calculated by hand or simple model. **I** inferred. **X** void.

## Timeline

| # | What | Outcome | Use it? |
|---|---|---|---|
| 1 | Dossier on the patent and the theory, 12 CPU checks | Principle holds. [Dossier](../../research/typologies/lensguide_1p_2026-12-30/01_DOSSIER.md) | Yes. Thin on the waveshaper |
| 2 | Beam width of the 12-inch and of two finished horns, read from stored speaker solves | Target curve below | Yes, **S** |
| 3 | The project's pinned CPU solver set up in the cloud | Works, seconds per frequency | Yes |
| 4 | Check on horn B1 against the stored GPU answer | Good to 11.3 kHz, **unexplained miss at 12.7 kHz** | With care |
| 5 | "Perfect front" test: what could the horn do if both parts worked without fault? | 79 to 91 x 44 to 58 degrees from 6 to 18 kHz | Yes, **S**. The most useful result |
| 6 | Same test with faults: weaker correction, uneven channels | Path matters, level hardly | Yes, **S** |
| 7 | Project mesher on a curved start | Refuses | Plan for another mesh route |
| 8 | Throat loading of a slow, long throat | More load at 500 Hz, but it rings near 800 to 1000 Hz | Direction only |
| 9 | First 3D draft: tube, 4 plates, walls | **Waveshaper missing** | Method of the plates yes, sizes **X** |
| 10 | Longer open tube after the flange | Wrong answer to the owner's first hint | **X** |
| 11 | Back to the photos | The teal part understood, below | Yes, **V** and **I** |

## The photos, and what they show

Kept out of the repo because it is public. Open them:

| Picture | What to look at | Link |
|---|---|---|
| **Cutaway, driver side.** The owner's reference picture | Teal core, blue outer shell cut open, slot, 13 plates | [PR image](https://cdn.xingosoftware.com/audioxpress/images/fetch/dpr_1,w_1200/https%3A%2F%2Faudioxpress.com%2Fassets%2Fupload%2Fimages%2F1%2F20260205180306_Celestion-Lensguide-PR-Web.jpg) |
| Cutaway, front side | The core's shape, its front edge, the dark slot behind it | [InfoComm image](https://cdn.xingosoftware.com/audioxpress/images/fetch/dpr_1,w_1200/https%3A%2F%2Faudioxpress.com%2Fassets%2Fupload%2Fimages%2F1%2F20260617123632_Celestion-Lensguide-InfoComm2026-TWeb.jpg) |
| PXT6000, slot open to the viewer | The outer shell ripples too. The core's thin edge stands inside the slot | [PXT6000 image](https://cdn.xingosoftware.com/audioxpress/images/fetch/dpr_1,w_1200/https%3A%2F%2Faudioxpress.com%2Fassets%2Fupload%2Fimages%2F1%2F20260617123633_Celestion-PXT6000-Simulation-real-TWeb.jpg) |
| Booth panel | Names and jobs of both parts | [panel](https://cdn.xingosoftware.com/audioxpress/images/fetch/dpr_1,w_1200/https%3A%2F%2Faudioxpress.com%2Fassets%2Fupload%2Fimages%2F1%2F20260205180306_Celestion-Lensguide-IMG-2620-Web.jpg) |
| Booth screen | Side outline of a "typical" waveshaper and theirs, with a scale | [screen](https://cdn.xingosoftware.com/audioxpress/images/fetch/dpr_1,w_1200/https%3A%2F%2Faudioxpress.com%2Fassets%2Fupload%2Fimages%2F1%2F20260205180306_Celestion-Lensguide-IMG-2623-TWeb.jpg) |

**Reading of the teal part**

- Two rippled shells, one inside the other. The inner one is a solid core. **V** (visible)
- The sound runs in the thin gap between them, around both sides of the core, and meets again at the core's front edge inside a tall slot. **V** for the shape, **I** for the flow
- Panel text: "Waveshaper converts the output of the compression driver into rectangular plane waves of constant pressure". **V**
- Slot of the PXT6000: 165 x 20 mm ([audioXpress](https://audioxpress.com/news/celestion-unveils-latest-speaker-waveshaper-technology-breakthroughs)). **V** From the booth screen: about 40 mm tall at the driver, about 90 mm deep. **V**, read off a photo, so rough
- Why it is fat in the middle: the way to the middle of the slot is shorter than the way to its ends. The belly forces a detour, the ripples correct the rest. **I**. Patent text on Figure 5 says only the beginning and end needed ripples there. **V**
- The driver is a "modified" one. Patent Figures 5 to 7 all start from a **ring**, not a disc. **V** A normal 1.4-inch driver has a round exit, so our core would need a pointed nose. **I**

![How the sound passage changes inside the waveshaper](figures/waveshaper_passage.png)

**Backed up later the same evening (C):** a shape search at Celestion's rough size, ring 40, slot 165, depth 90 mm, grew a 36 mm belly in the middle by itself ([check 9](../../evidence/macdonald_method_checks_2026-12-30/README.md)).

| Patent figure | In | Out | For us |
|---|---|---|---|
| 5 | Ring | Flat rectangle, larger area | Celestion's case |
| **6** | Ring | **Curved** rectangle, same area | The likely model for our waveshaper |
| 7 | Ring | Flat, cone joined to a plane | Shows the DOSC family and its fault: 3 dB difference across the slot |
| 4c, 10 | Flat slot | Curved side to side | Plates, stacked level |
| **11** | Slot on an arc | Curved both ways | Plates, fanned about an axis |

## Target from our own solves

Beam width at -6 dB, degrees. The 12-inch in its box, horn above it at 280 mm. **S**, [all rows](data/woofer_and_horn_widths.csv).

| Hz | 12-inch, side to side | 12-inch, up and down | Horn B1, side to side |
|---|---:|---:|---:|
| 504 | 146 | over 180 | 126 |
| 635 | 148 | 158 | 100 |
| 800 | 124 | 118 | 88 |
| 1008 | 108 | 146 | 76 |
| 1345 | 102 | 100 | 74 |
| 1600 | 78 | 75 | 78 |

So the horn must be near 80 from about 1 to 1.5 kHz up and open by itself below. A mouth about 310 mm high cannot hold 50 degrees up and down below about 1.6 kHz. **C**

## The most useful result: how good must the two parts be?

![Beam width against frequency for a perfect front and weaker corrections](figures/beam_vs_correction.png)

Test: straight 80 x 50 walls, 400 x 300 mm mouth, driven by a curved front of radius 59 mm. The front is then spoiled on purpose. **S**, [all rows](data/beam_runs.csv).

| What leaves the plates | 8 kHz | 12.7 kHz | 16 kHz | 18 kHz |
|---|---|---|---|---|
| Perfect front | 84 x 49 | 82 x 52 | 89 x 58 | 85 x 54 |
| 75 % of the path difference corrected | 71 x 53 | 65 x 45 | 68 x 44 | 64 x 40 |
| 50 % | 59 x 56 | 38 x 41 | 32 x 39 | 37 x 35 |
| Channels 1 mm out of step with each other | 90 x 57 | 77 x 41 | 84 x 38 | **30 x 24** |
| Channels 1 dB apart in level | 86 x 53 | 84 x 57 | 92 x 55 | 88 x 50 |
| Edge 3 dB quieter than the middle | 82 x 51 | 81 x 55 | 82 x 56 | 79 x 52 |
| No plates, plain walls | 67 x 52 | 55 x 53 | 45 x 36 | 31 x 33 |
| Horn B1 for comparison | 77 x 53 | 60 x 52, GPU says 70 | 59 x 48 | 43 x 41 |

- **Path first, level second.** 1 dB hardly shows. 1 mm between channels breaks the pattern at 18 kHz.
- Only 100, 75, 50 and 0 % were tested. The limit lies between 75 and 100 %. Find it.
- **Not solved by a perfect front:** 62 to 73 degrees side to side between 1.6 and 4 kHz, and 35 to 41 up and down at 4 to 5 kHz. That is the job of the outer walls, later.
- **Mouth width sets how it opens toward the woofer:** at 800 Hz 113 degrees with a 340 mm mouth, 99 to 101 with 400, 87 with 472. The 12-inch is at 124.

## Trust check on the CPU model

Horn B1, stored GPU answer against this model, side to side x up and down. **S**

| Hz | GPU archive | This model |
|---|---|---|
| 826 | 82 x 106 | 82 x 107 |
| 8000 | 76 x 52 | 75 x 52 |
| 10079 and 10000 | 74 x 52 | 76 x 52 |
| 11314 | 78 x 54 | 80 x 53 |
| **12699** | **70 x 52** | **61 x 52** |

**Open:** the miss at 12.7 kHz. A finer throat mesh did not cure it (60 to 61). Levels differ by up to 2 dB between 30 and 40 degrees, on a shallow slope where -6 dB jumps easily. Next idea: mesh B1 with the project's own mesher and solve it here, to separate mesh from solver. Until then do not rank anything against B1 above 11 kHz.

## The old draft: what to keep from it

![Old draft, channel section](figures/old_draft_channels.png)

**Replaced by the [dissertation's loop](03_DISSERTATION_FINDINGS.md), which also handles the area. Kept as a record: a direct way to equal paths** ([shape.py](scripts/shape.py)). Draw smooth lines from inlet to outlet front. Take the longest as the target. Give every other line ripples just tall enough to reach that length. Every path came out equal to within a thousandth of a millimetre. This is geometry, not a wave solve: it ignores that sound cuts corners in wide gaps, and it leaves the area condition unchecked. **C**

| Lesson | Number |
|---|---|
| The ripples are gentle | 0.4 to 1.2 mm on the centre line, 3 mm at the side walls, steepest 34 to 38 degrees |
| Plates must **nest the same way up**, or the middle channel pulses | So the part is only mirrored left to right. A 3D solve needs a half model, several times heavier than the quarter models used here |
| Plates choke the passage | 14 to 16 % of the area with 1.2 mm plates. The walls must move apart to make room |
| Flanks pinch the gap | 6 mm nominal became 4 mm on steep flanks near the walls |
| Tilted outer channels need more path even on their centre line | About 3 mm in the outer channels, 4 at the top and bottom wall |

**Void:** 5 channels, 30 mm open entry, 110 mm path, 237 mm depth, and the estimate of 45 solves in 8 to 10 hours.

**A warning about slow throats.** 110 mm of slow growth followed by straight walls rings: throat resistance 2.3 to 2.6 at 800 to 1000 Hz in the 3D model without plates. More length raises the load at 500 Hz and moves the peak down ([throat_load.py](scripts/throat_load.py), simple model). The waveshaper will add length too, so its area growth and the horn's must be planned together. **S, C**

## Other dead ends

- **Project mesher:** a start ring that is not a flat circle ends in "34 remaining prohibited facet pairs". [mesher_refusal.py](scripts/mesher_refusal.py) repeats it. The runs here used rings stitched into a closed quarter body ([stitch.py](scripts/stitch.py)). Real plates were never meshed or solved. The CAD route in `hornlab_search/mesh/step_build.py` exists and wants plates of 1.5 mm or more.
- **Refused by publishers:** AES library, Salford repository, Institute of Acoustics, Southampton. One attempt at second copies was blocked. Not repeated.
- **The 3D model page** made from the old draft is labelled "Old draft, waveshaper missing" and belongs to the owner.

## Run it again

The solver scripts need the data and scratch assembly of [PR 97](https://github.com/llevaachingada/Hornfab/pull/97), which is not merged.

```
git fetch origin claude/eloquent-mendel-inyaoo
export R97=$SCRATCH/pr97; mkdir -p $R97; git archive origin/claude/eloquent-mendel-inyaoo | tar -x -C $R97
python $R97/docs/evidence/two_way_solves_2026-12-29/solves.py restore
uv venv --python 3.12 env
uv pip install --python env/bin/python bempp-cl==0.4.2 numba "gmsh<5" meshio scipy matplotlib pyvista pyyaml cma jinja2
```

Then install the two pinned packages from `pyproject.toml`: `hornlab-bempp-bem` at `8e69106` and `hornlab-waveguide-mesher` at `55da4f4`. Both are public. On a bare Linux box add `libglu1-mesa`, and `libosmesa6 libegl1` for renders.

| Script | Needs `R97` | Does |
|---|---|---|
| `shape.py`, `build.py` | no | Old draft: paths, gaps, areas |
| `draw_cuts.py OUT vertical,horizontal,zoom` | no | To-scale cuts |
| `render_cut.py OUT side,close`, `make_stl.py` | no | Renders, STL solids |
| `chart_beam.py OUT`, `throat_load.py`, `sketch_waveshaper.py OUT` | no | Figures and the load estimate |
| `beam_run.py CASE f1,f2` | yes | Beam runs. Cases: `B1`, `draftfront`, `draftnoplates`, `LT_472_317_59` |
| `check_b1.py f1,f2`, `mesher_refusal.py`, `woofer_widths.py $R97` | yes | Trust check, mesher test, woofer widths |

Time on 2 cores: 40 s to warm up, then 3 s per frequency to 6 kHz, 15 s at 12.7, 30 to 50 s at 16 and 18 kHz. `fast3.py` in the PR 97 folder is scratch assembly, not project code.
