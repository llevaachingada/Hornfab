# Waveshaper and plates

**Updated 2026-12-31, evening. GO: the owner wants the next agent to start optimizing this and set it up as a two-way with a 12-inch.** The whole assembly is drawn, the papers are read, the tools are tested. Nothing is optimized or solved as a whole yet.
**Parent integrator:** the agent thread that takes this over (`task/101-lensguide-two-way`). It alone commits and pushes. Pull requests 95 to 99 are merged into `main`; start from `origin/main` on your own branch (do not check out old branches or unpack PR 97/99).

![The whole assembly, labelled](figures/assembly_labelled.png)

| You want to | Open |
|---|---|
| **Start optimizing** | [07_TWO_WAY](07_TWO_WAY.md): assembly, spacing, delay, numbers to beat, tested tools, workflow |
| **Verify** what we assume | [08_ASSUMPTIONS](08_ASSUMPTIONS.md): every assumption with a test. [06](06_VERIFY_AND_CONTINUE.md): setup, one command, prompt |
| Design the waveshaper or the plates | [04_PLAN](04_PLAN.md) |
| Know what it stands on | [Dissertation](03_DISSERTATION_FINDINGS.md), [2023 paper](05_LOOP_PAPER_2023.md), [our checks](../../evidence/macdonald_method_checks_2026-12-30/README.md), [library with both papers](library/README.md) |

## In one minute

- **The owner wants one continuous waveguide of the Celestion patent type:** 80 x 50 degrees, steady to at least 16 kHz, opening toward a 12-inch woofer near the crossover.
- **It is made of two different parts. Treat them as two design problems with one joint between them.**

| | Part A: waveshaper | Part B: plates ("Lensguide") |
|---|---|---|
| In Celestion's picture | The **teal** core inside the bright blue outer shell | The stack of 13 rippled plates |
| Job | Turns the driver's output into a tall, narrow, even wave | Bends each slice of that wave side to side |
| Where the sound runs | In the thin gap around both sides of the core | In the channels between the plates |
| Our state | **A recipe and a first pass:** 10.7 dB of unevenness down to 3.5, up to 16 kHz, real 4 mm gap, simulation. Nose and seam unsolved | Same recipe works. **Up to 15 mm of slot the beam may not need them.** The driver load may |

- **What went wrong before you:** the first draft left Part A out and put a plain tube there. The owner had to point it out twice. Everything sized around that draft is void.
- **What is worth keeping:** the beam numbers, the tools and the list of dead ends, in [01_WHAT_WAS_TRIED](01_WHAT_WAS_TRIED.md). The equal-path drawing method there is replaced by the dissertation's loop.

## What the owner asked for (2026-12-30)

> "focus on having the next agent really do real white paper research and understanding and planning about how to separate these components, how to design as a starting point, how to optimize them, and what the actual workflow should be for getting something useful"

Lightly edited from dictation. Then, 21:00 ET, with the dissertation attached:

> "Read this pdf in full and save your key findings to the repo. Make sure you formulate your plan around the research in this document"

Earlier the same evening, also binding:

1. Most of the effort goes into the corrugated sections after the driver, not into the horn walls.
2. Optimize channel count, gap, length, ripple height, spacing, count and position, plate shape, thickness, taper and fan, and how the area grows. Since tonight's correction this holds for **both** parts. Outer walls and mouth come last, with the plates in place.
3. Show to-scale cuts before any big run.
4. Compare no plates, flat plates and corrugated plates.
5. Go back to the photos. The teal part must be in the design.

On 2026-12-31, lightly edited from dictation:

> "I want the next agent to start working on, actually optimizing this and setting it up for a two-way system."

6. Pair it with a 12-inch woofer. Use what the repo already has on spacing, constant directivity and matching the beams at the crossover.
7. The horn's front edge does not sit ahead of the box.
8. The delay between horn and woofer follows the geometry. Move the horn, change the delay.
9. Everything saved here, so that a fresh agent can continue and check every assumption.

## Deliverables

| # | Deliverable | State |
|---|---|---|
| 1 | **Reading notes** for both parts, from full texts | Dissertation [done](03_DISSERTATION_FINDINGS.md), 2023 paper [done](05_LOOP_PAPER_2023.md). Still worth reading: the 2024 version, and the patents for the nose |
| 2 | **The joint:** what Part A must hand to Part B | [Table](04_PLAN.md#the-joint-what-the-waveshaper-must-hand-over) |
| 3 | **A starting design rule for each part** | [Done](03_DISSERTATION_FINDINGS.md#design-rules-for-our-two-parts), checked against four published cases |
| 4 | **An optimization method for each part** | [Plan](04_PLAN.md#which-model-when) |
| 5 | **The workflow** to a measured part | [Plan](04_PLAN.md#in-ten-lines), first print: the waveshaper alone |
| 6 | **Marked-up pictures** | Above, and [over the 12-inch](figures/assembly_over_12inch.png). The owner's two corrections are in. No plain yes to the shape on record |
| 7 | **Two-way baseline and workflow** | [Done](07_TWO_WAY.md) |
| 8 | **Assumptions with tests** | [Done](08_ASSUMPTIONS.md) |

New pages go in this folder as `09_...` and up. Keep them short. Open research questions and the reading list: [02_RESEARCH_BRIEF](02_RESEARCH_BRIEF.md).

## Read in this order

1. This page, then [07_TWO_WAY](07_TWO_WAY.md), [08_ASSUMPTIONS](08_ASSUMPTIONS.md), [04_PLAN](04_PLAN.md), [05_LOOP_PAPER_2023](05_LOOP_PAPER_2023.md) and [03_DISSERTATION_FINDINGS](03_DISSERTATION_FINDINGS.md).
2. The pictures: [Celestion's cutaway and booth photos, with links](01_WHAT_WAS_TRIED.md#the-photos-and-what-they-show).
3. [01_WHAT_WAS_TRIED](01_WHAT_WAS_TRIED.md) and [02_RESEARCH_BRIEF](02_RESEARCH_BRIEF.md).
4. The science so far: [Lensguide dossier](../../research/typologies/lensguide_1p_2026-12-30/01_DOSSIER.md) and its [CPU checks](../../evidence/lensguide_checks_2026-12-30/README.md). It covers Part B well, Part A thinly.
5. Project rules: [AGENTS.md](../../../AGENTS.md), skills `hornlab-typology-research` and `hornlab-research-routing`.

## Open decisions (nobody has answered these yet)

Work with the leans, marked "not confirmed". Ask when a picture goes to the owner anyway.

| Question | My lean | Why it matters |
|---|---|---|
| Is the waveshaper's slot flat like Celestion's, or curved to 50 degrees? | Curved, 95 mm tall, at most 15 mm wide | A flat slot 165 mm tall beams 11 degrees up and down at 12.7 kHz. Patent Figure 6 shows a curved one. First pass: 3.5 dB uneven against 2.5 for a flat one. **The owner has not confirmed this** |
| Is "no plates" a fair outcome? | Only if it wins on beam **and** driver load | In a flat model plain walls do as well as rippled plates to 18 kHz from a 15 mm slot. The 2023 paper shows a plain cone behind the slot spoiling the load. The owner asked to compare none, flat and rippled |
| Which driver? | 1.4-inch, round exit, good from 700 Hz | Near 700 Hz an ordinary one like the HF1440 is rated for it. Below that it takes a coaxial. A round exit needs a nose on the core. [Details](07_TWO_WAY.md#the-numbers-to-beat-horn-b1-over-the-12-inch) |
| Make Part A or buy it? | Look into it early | Celestion's PXT6000 already ends in a 165 x 20 mm slot, 500 Hz to 20 kHz by its maker's words. No price, date or data sheet found on 2026-12-30 |

![Celestion's side view and what ours probably needs](figures/celestion_and_ours_side.png)

## Rules that catch people out

- **Show your understanding as a marked-up picture first.** Both corrections tonight came from computing a shape before the concept was agreed.
- Keep plans to about ten lines. Show a cut before big runs. GPU nights and changes in `hornlab_search/` need a separate yes.
- **This repo is public.** No personal details. The two papers and the pictures in the [library](library/README.md) were put there at the owner's decision on 2026-12-31. Ask before adding more third-party files.
- Do not call our part "Lensguide" or "Waveshaper" as a product name (rule R9). In text "the waveshaper" is fine as a description.
- The [patents are live](../../research/typologies/lensguide_1p_2026-12-30/01_DOSSIER.md#patent-family-status-on-2026-12-30-google-patents-not-a-legal-opinion). Before anything is shared as a product or sold: a patent lawyer. Say so, do not advise.
- Hard rule 2: no home-made solver or mesher in `hornlab_search/`. The scripts here are records of a study.
- Several publishers refuse automated reading. **Do not look for side doors.** Ask the owner to download; the list is in the brief.
- Every push updates `docs/CONTINUITY.md` and `docs/ISSUES.md`. Then compare the remote SHA and list leftovers.

## Paste this into the new thread

```text
Continue the waveguide work in the Hornfab repo. Goal: optimize it and set it up as a two-way with a 12-inch.

First: git fetch origin main and make your own branch from origin/main (pull requests 95 to 99 are merged).
Read in docs/handoffs/waveshaper_and_plates_2026-12-30/: README.md, 07_TWO_WAY.md, 08_ASSUMPTIONS.md, 09_VERIFICATION_2026-12-31.md,
04_PLAN.md, 05_LOOP_PAPER_2023.md, 03_DISSERTATION_FINDINGS.md. Look at the assembly pictures in figures/.
Set up as 06_VERIFY_AND_CONTINUE.md and the Tools section of 07 say, and reproduce the baseline numbers from the repo root.

The whole assembly is: driver, nose, waveshaper (rippled core in a rippled shell), slot, corrugated plates, walls and
mouth, 12-inch or 10-inch below. Never leave a part out, and say so if a picture shows only some of them.
Rules: horn edge flush with or behind the box front, woofer in the open, delay recalculated whenever the horn moves.
Working answers, not confirmed by me: slot curved 95 mm, plates stay if they win on beam or driver load, 1.4-inch round exit.

Follow the workflow in 07, starting with step 1, the driver load of the whole chain. Then the waveshaper.
After steps 2, 3 and 6 stop, show me a to-scale picture and the numbers in ten lines, and wait for my OK.
```

## Hand back

- [ ] Results of each plan step in this folder, linked from this page
- [ ] Owner's answers to the open decisions, written down with the date
- [ ] Status line here and in the [register](../README.md), [ACTIVE_STATE](../../ACTIVE_STATE.md), CONTINUITY, ISSUES
- [ ] `tools/agent/docs_health.py --strict` clean, commit, push, remote SHA compared, leftovers listed

## What is in this folder

| Path | What |
|---|---|
| [01_WHAT_WAS_TRIED.md](01_WHAT_WAS_TRIED.md) | Every attempt, result, mistake and dead end, and how to run it again |
| [02_RESEARCH_BRIEF.md](02_RESEARCH_BRIEF.md) | Questions for each part with what is answered, reading list with access state |
| [03_DISSERTATION_FINDINGS.md](03_DISSERTATION_FINDINGS.md) | MacDonald 2022: method, numbers with pages, design rules, errors in the text, gaps |
| [04_PLAN.md](04_PLAN.md) | Detail plan for the waveshaper and the plates |
| [05_LOOP_PAPER_2023.md](05_LOOP_PAPER_2023.md) | Celestion's 2023 paper: the same device, its numbers and its limit, the repeat loop |
| [06_VERIFY_AND_CONTINUE.md](06_VERIFY_AND_CONTINUE.md) | For the next agent: setup, claims with independent tests, weak spots, prompts |
| [07_TWO_WAY.md](07_TWO_WAY.md) | **Assembly, spacing, delay, baseline, tools, workflow** |
| [08_ASSUMPTIONS.md](08_ASSUMPTIONS.md) | **Every assumption and how to test it** |
| [09_VERIFICATION_2026-12-31.md](09_VERIFICATION_2026-12-31.md) | **Job 1 independent verification: all 28 assumptions + 8 claims tested, three objections, figures** |
| [library/](library/README.md) | **Both papers as PDF, Celestion's pictures, chart snips, our renders** |
| `data/` | [beam_runs.csv](data/beam_runs.csv), 514 rows, with the fields in `beam_runs_fields.npz`; [woofer_and_horn_widths.csv](data/woofer_and_horn_widths.csv); [assembly.json](data/assembly.json), [spacing_sweep.csv](data/spacing_sweep.csv), [delay_check.txt](data/delay_check.txt) |
| `figures/` | My own drawings. **`assembly_*` and `job1_*` are current.** Files named `old_draft_*` show the draft **without** the waveshaper |
| `scripts/` | Current: `assembly_shape.py`, `assembly_draw.py`, `spacing_sweep.py`, `delay_check.py`. The rest: study scripts of 2026-12-30 |
