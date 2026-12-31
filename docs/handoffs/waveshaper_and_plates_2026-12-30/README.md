# Waveshaper and plates

**Updated 2026-12-31. The owner supplied MacDonald's dissertation and Celestion's 2023 paper. Both are read, checked and turned into a plan. The plan waits for the owner's OK. Until then: no new shapes, no big runs.**
**Parent integrator:** the agent thread that takes this over. It alone commits and pushes. This work sits on branch `claude/optimistic-euler-oj4max` (draft PR 98), not on `main`.

![First pass of the waveshaper at our size](../../evidence/macdonald_method_checks_2026-12-30/figures/first_pass.png)

| You want to | Open |
|---|---|
| **Verify** the plan or the numbers | [06_VERIFY_AND_CONTINUE](06_VERIFY_AND_CONTINUE.md): one command, eight claims with independent tests, where to attack, a prompt to paste |
| **Continue** the work | [04_PLAN](04_PLAN.md), after the owner's OK |
| Know what it stands on | [Dissertation](03_DISSERTATION_FINDINGS.md), [2023 paper](05_LOOP_PAPER_2023.md), [our checks](../../evidence/macdonald_method_checks_2026-12-30/README.md) |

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

## Deliverables

| # | Deliverable | State |
|---|---|---|
| 1 | **Reading notes** for both parts, from full texts | Dissertation [done](03_DISSERTATION_FINDINGS.md), 2023 paper [done](05_LOOP_PAPER_2023.md). Still worth reading: the 2024 version, and the patents for the nose |
| 2 | **The joint:** what Part A must hand to Part B | [Table](04_PLAN.md#the-joint-what-the-waveshaper-must-hand-over) |
| 3 | **A starting design rule for each part** | [Done](03_DISSERTATION_FINDINGS.md#design-rules-for-our-two-parts), checked against four published cases |
| 4 | **An optimization method for each part** | [Plan](04_PLAN.md#which-model-when) |
| 5 | **The workflow** to a measured part | [Plan](04_PLAN.md#in-ten-lines), first print: the waveshaper alone |
| 6 | **Marked-up pictures** | Above. **Owner has not said yes yet** |

New pages go in this folder as `07_...` and up. Keep them short. Open research questions and the reading list: [02_RESEARCH_BRIEF](02_RESEARCH_BRIEF.md).

## Read in this order

1. This page, then [04_PLAN](04_PLAN.md), [05_LOOP_PAPER_2023](05_LOOP_PAPER_2023.md) and [03_DISSERTATION_FINDINGS](03_DISSERTATION_FINDINGS.md).
2. The pictures: [Celestion's cutaway and booth photos, with links](01_WHAT_WAS_TRIED.md#the-photos-and-what-they-show).
3. [01_WHAT_WAS_TRIED](01_WHAT_WAS_TRIED.md) and [02_RESEARCH_BRIEF](02_RESEARCH_BRIEF.md).
4. The science so far: [Lensguide dossier](../../research/typologies/lensguide_1p_2026-12-30/01_DOSSIER.md) and its [CPU checks](../../evidence/lensguide_checks_2026-12-30/README.md). It covers Part B well, Part A thinly.
5. Project rules: [AGENTS.md](../../../AGENTS.md), skills `hornlab-typology-research` and `hornlab-research-routing`.

## Open decisions (nobody has answered these yet)

| Question | My lean | Why it matters |
|---|---|---|
| Is the waveshaper's slot flat like Celestion's, or curved to 50 degrees? | Curved, 95 mm tall, at most 15 mm wide | A flat slot 165 mm tall beams 11 degrees up and down at 12.7 kHz. Patent Figure 6 shows a curved one. First pass: 3.5 dB uneven against 2.5 for a flat one. **The owner has not confirmed this** |
| Is "no plates" a fair outcome? | Only if it wins on beam **and** driver load | In a flat model plain walls do as well as rippled plates to 18 kHz from a 15 mm slot. The 2023 paper shows a plain cone behind the slot spoiling the load. The owner asked to compare none, flat and rippled |
| Which driver? | 1.4-inch coaxial, round exit | The [two-way work](https://github.com/llevaachingada/Hornfab/pull/97) finds its best crossovers at 400 to 600 Hz. A round exit needs a pointed nose on the core |
| Make Part A or buy it? | Look into it early | Celestion's PXT6000 already ends in a 165 x 20 mm slot, 500 Hz to 20 kHz by its maker's words. No price, date or data sheet found on 2026-12-30 |

![Celestion's side view and what ours probably needs](figures/celestion_and_ours_side.png)

## Rules that catch people out

- **Show your understanding as a marked-up picture first.** Both corrections tonight came from computing a shape before the concept was agreed.
- Keep plans to about ten lines. Wait for the owner's OK before big runs.
- **This repo is public.** No personal details. The two papers and the pictures in the [library](library/README.md) were put there at the owner's decision on 2026-12-31. Ask before adding more third-party files.
- Do not call our part "Lensguide" or "Waveshaper" as a product name (rule R9). In text "the waveshaper" is fine as a description.
- The [patents are live](../../research/typologies/lensguide_1p_2026-12-30/01_DOSSIER.md#patent-family-status-on-2026-12-30-google-patents-not-a-legal-opinion). Before anything is shared as a product or sold: a patent lawyer. Say so, do not advise.
- Hard rule 2: no home-made solver or mesher in `hornlab_search/`. The scripts here are records of a study.
- Several publishers refuse automated reading. **Do not look for side doors.** Ask the owner to download; the list is in the brief.
- Every push updates `docs/CONTINUITY.md` and `docs/ISSUES.md`. Then compare the remote SHA and list leftovers.

## Paste this into the new thread

```text
Continue the waveguide work in the Hornfab repo.

First: git fetch origin claude/optimistic-euler-oj4max and work from that branch (draft PR 98, not merged).
Read docs/handoffs/waveshaper_and_plates_2026-12-30/README.md, then 04_PLAN.md, 05_LOOP_PAPER_2023.md
and 03_DISSERTATION_FINDINGS.md in the same folder. Set up as 06_VERIFY_AND_CONTINUE.md says and run
verify.py first. If a verifier has reported, read that before you start. Then follow the plan.

The waveguide has two different parts: A, the waveshaper (the teal core inside the blue shell in
Celestion's picture), and B, the stack of rippled plates. The last agent left out part A. Don't.

My answers to the open decisions: slot = [curved / flat], plates may turn out unnecessary = [yes, if beam and load are as good / no],
driver = [1.4-inch round exit / other].

Start with plan steps 2 to 4, the waveshaper: shape first, then his loop, then the real gap in 3D.
Then stop and show me a to-scale cut and the numbers in ten lines, and wait for my OK.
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
| [04_PLAN.md](04_PLAN.md) | The plan, waits for the owner |
| [05_LOOP_PAPER_2023.md](05_LOOP_PAPER_2023.md) | Celestion's 2023 paper: the same device, its numbers and its limit, the repeat loop |
| [06_VERIFY_AND_CONTINUE.md](06_VERIFY_AND_CONTINUE.md) | For the next agent: setup, claims with independent tests, weak spots, prompts |
| [library/](library/README.md) | **Both papers as PDF, Celestion's pictures, chart snips, our renders** |
| `data/` | [beam_runs.csv](data/beam_runs.csv), 514 rows, with the fields in `beam_runs_fields.npz`; [woofer_and_horn_widths.csv](data/woofer_and_horn_widths.csv) |
| `figures/` | My own drawings. Files named `old_draft_*` show the draft **without** the waveshaper |
| `scripts/` | Study scripts, tested from this folder on 2026-12-30 |
