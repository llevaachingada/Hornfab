# For the next agent: verify, then continue

2026-12-31. Written so that you need nothing from the thread that made this. Start page: [README](README.md).

## Two jobs, two agents if possible

| Job | Do | Do not |
|---|---|---|
| **Verify** | Try to break the claims below. Report PASS, FAIL or NOT TESTED for each, with your own number | Fix things quietly. Reuse `sheet.py` as your proof |
| **Continue** | [Two-way workflow](07_TWO_WAY.md#workflow) from step 0. The owner said go on 2026-12-31 | Skip the picture stops. Rank against horn B1 above 11 kHz |

## Ten minutes to a working setup

```
git fetch origin main && git checkout -b task/<your-branch> origin/main
python -m venv scratch/env && scratch/env/bin/pip install numpy scipy matplotlib scikit-fem pandas pyvista pyyaml
scratch/env/bin/python docs/evidence/macdonald_method_checks_2026-12-30/scripts/verify.py     # half a minute, 31 checks, should all say OK
scratch/env/bin/python docs/evidence/macdonald_method_checks_2026-12-30/scripts/run_all.py    # about 5 minutes, rewrites results/, git diff should stay empty
```

Tested on 2026-12-31 from `main` (PRs 95 to 99 merged) with a fresh environment in `scratch/env`: every run passed and the numbers were identical. `scratch/` is git-ignored, put your environment there. Not needed for this: GPU, project `.venv`, or unpacking old PRs. For the two-way numbers and tools: [setup in 07](07_TWO_WAY.md#tools). The horn solver for step 8 is a separate setup: [run it again](01_WHAT_WAS_TRIED.md#run-it-again).

**Papers, Celestion's pictures and every key chart** are in the [library](library/README.md), 2 PDFs and 45 pictures.

**All assumptions, not only the eight below:** [08_ASSUMPTIONS](08_ASSUMPTIONS.md), with the five to test first.

## What is claimed, and how to test it without my code

| # | Claim | How sure | Independent test |
|---|---|---|---|
| 1 | His method works in simulation as he says | High. Twelve curves match within 0.1 to 1.0 dB | Your own finite elements on the channel-wedge: half width 40 mm, 120 mm lead, corner radius 50, 45 degrees, outlet arc 169 mm. Expect 2.5, 6.3, 12.3 dB at 3, 4, 5 kHz bare |
| 2 | Stretch is `way here / longest way on that front`, the reciprocal of his Eq 13 | High | By hand on a bend from 60 to 100 mm radius: the inside must read 0.60 |
| 3 | First pass of our waveshaper: 10.7 down to **3.5 dB**, 1.8 mm, to 16 kHz, 4 mm gap. Just above, at 16.2 kHz, it is 4.1 | Medium. One code, own mesh check, 121 frequencies | Build the solid from [sheet.py](../../evidence/macdonald_method_checks_2026-12-30/scripts/sheet.py) `ring_to_slot` as **geometry only**, mesh and solve it in another program. Look near 11.8 and 15.3 kHz |
| 4 | A ripple delivers `1 - 2.2 (gap / length)^2` of its path | Medium. Two-dimensional | One strip: gap 5.4, ripple 20 mm long and 2.84 high, three in a row. Expect 85 % at 2 to 4 kHz |
| 5 | Up to 15 mm of slot, plates add nothing side to side at 80 degrees | **Low.** Flat model, beam only | 3D, slot 95 mm on the arc, 10, 15 and 20 mm wide, and **look at the driver load too** |
| 6 | Curved and flat slot are about equally hard from a real ring | Medium. One family of shapes, three knobs | Another family, for example the constant-length arc of his appendix |
| 7 | The loop stalls on our shape, ripple length is the lever | **Low.** The averaging rule is mine | Another averaging rule, or correct each point |
| 8 | The makers' own limit at 12 to 13 kHz is half a wavelength in a 14 mm channel | Medium. Their words, my arithmetic | Read p. 7 and Figures 8, 9, 12 of the 2023 paper |

## Where I would attack first

1. **One code base.** Claims 1, 3, 4, 5 and 7 all run through the same scripts. The checks catch slips and coarse meshes, not a wrong idea.
2. **The input is too kind.** A perfect ring wave. The nose, the driver's real front and the 2 to 1 squeeze from 1018 to 500 mm² are all missing.
3. **The output is too kind.** A plain `rho c` load instead of a horn. Reflections from a real horn come back into the part.
4. **The seam.** The two halves cut into each other at the top and bottom. The model puts a wall there. That may hide the worst spot.
5. **The goals are judgement.** 2 dB, 1 mm, 0.75 load, 700 mm²: reasons are in the plan, no source gives them for a single speaker.
6. **16 kHz.** The makers stop at 12 to 13. Nobody has shown more.
7. **No losses, no distortion.** About 0.8 dB per 100 mm at 16 kHz in a 4 mm gap by formula.
8. **The slot result leans on beam alone.** The 2023 paper shows what a plain cone does to the load.

## Mistakes already made here, so you can skip them

- Left out the waveshaper. Computed a shape before the owner had agreed on the picture.
- Ten frequencies hid a 4.9 dB peak. Then 40 gave 3.1 dB where 121 give 3.5. Use 100 or more before you quote a worst case.
- A kink in the drawing grid looked like a fault in his method. Compare with a known answer first: `verify.py known`.
- Said a curved slot is four times easier. It is not, see claim 6.
- Started a side test on bare walls without telling the owner, and showed its shape. It looked nothing like the assembly. Say what a picture is before you show it.
- Compared spacings with the delay silently assumed right. Say the delay.

## Paste this to a verifying agent

```text
Verify a plan in the Hornfab repo. Do not continue the work and do not fix anything.

git fetch origin main, work on a fresh branch from origin/main (pull requests 95 to 99 are merged).
Read docs/handoffs/waveshaper_and_plates_2026-12-30/06_VERIFY_AND_CONTINUE.md, then 04_PLAN.md,
03_DISSERTATION_FINDINGS.md, 05_LOOP_PAPER_2023.md, 07_TWO_WAY.md and 08_ASSUMPTIONS.md in the same folder.
Both papers are in the library folder there.

1. Run verify.py, then test claims 1 to 8 your own way, without sheet.py as proof. Claims 3, 5 and 7 matter most.
2. Test the assumptions in 08, the five at the top first. Rerun spacing_sweep.py and delay_check.py, then check
   spacing and delay your own way.
3. Compare the findings pages with the papers: page numbers, quotes, numbers, anything left out.
4. Say what is wrong or missing in the plan and the two-way workflow, and which step you would change.

Answer with a table: claim or assumption, PASS / FAIL / NOT TESTED, your number, why. Then your three biggest objections.
```

## Paste this to a continuing agent

The prompt is on the [start page](README.md#paste-this-into-the-new-thread). The owner's go of 2026-12-31 is enough to start.
