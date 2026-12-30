# Waveshaper and plates: research first, then a plan

**For an agent in a new thread. Written 2026-12-30, 19:00 ET. Your job is reading, understanding and planning. Do not build a shape, do not start solves.**
**Parent integrator:** the agent thread that takes this over. It alone commits and pushes. This work sits on branch `claude/optimistic-euler-oj4max` (draft PR 98), not on `main`.

![How the sound passage changes inside the waveshaper](figures/waveshaper_passage.png)

## In one minute

- **The owner wants one continuous waveguide of the Celestion patent type:** 80 x 50 degrees, steady to at least 16 kHz, opening toward a 12-inch woofer near the crossover.
- **It is made of two different parts. Treat them as two design problems with one joint between them.**

| | Part A: waveshaper | Part B: plates ("Lensguide") |
|---|---|---|
| In Celestion's picture | The **teal** core inside the bright blue outer shell | The stack of 13 rippled plates |
| Job | Turns the driver's output into a tall, narrow, even wave | Bends each slice of that wave side to side |
| Where the sound runs | In the thin gap around both sides of the core | In the channels between the plates |
| Our state | **Nothing designed.** Only understood from photos and patent text | A working way to give every path the same length, on the old draft |

- **What went wrong before you:** the first draft left Part A out and put a plain tube there. The owner had to point it out twice. Everything sized around that draft is void.
- **What is worth keeping:** the beam numbers, the equal-path method, the tools and the list of dead ends. All in [01_WHAT_WAS_TRIED](01_WHAT_WAS_TRIED.md).

## What the owner asked for (2026-12-30)

> "focus on having the next agent really do real white paper research and understanding and planning about how to separate these components, how to design as a starting point, how to optimize them, and what the actual workflow should be for getting something useful"

Lightly edited from dictation. Earlier the same evening, also binding:

1. Most of the effort goes into the corrugated sections after the driver, not into the horn walls.
2. Optimize channel count, gap, length, ripple height, spacing, count and position, plate shape, thickness, taper and fan, and how the area grows. Since tonight's correction this holds for **both** parts. Outer walls and mouth come last, with the plates in place.
3. Show to-scale cuts before any big run.
4. Compare no plates, flat plates and corrugated plates.
5. Go back to the photos. The teal part must be in the design.

## What you deliver

| # | Deliverable | Good enough when |
|---|---|---|
| 1 | **Reading notes** for both parts, from full texts | Each key claim has a source, a read level and "holds for us, because" or "does not, because" |
| 2 | **The joint:** what Part A must hand to Part B | One table with numbers: front shape, size, evenness, path error, area, band, and how to test each part alone |
| 3 | **A starting design rule for each part** | An agent could compute a first shape from it by hand or script, and check it against a published case |
| 4 | **An optimization method for each part** | Says which model is used when, what is scored, how many tries, how long, and when to stop |
| 5 | **The workflow** from first sketch to a measured part | Ordered steps with a pass or fail at each. Names the first small thing worth building |
| 6 | **Marked-up pictures** of your understanding | The owner says "yes, that is it" before anything is computed |

Put them in this folder as `03_...` and up. Keep pages short. The research questions and reading list are in [02_RESEARCH_BRIEF](02_RESEARCH_BRIEF.md).

## Read in this order

1. This page, then [02_RESEARCH_BRIEF](02_RESEARCH_BRIEF.md).
2. The pictures: [Celestion's cutaway and booth photos, with links](01_WHAT_WAS_TRIED.md#the-photos-and-what-they-show).
3. [01_WHAT_WAS_TRIED](01_WHAT_WAS_TRIED.md).
4. The science so far: [Lensguide dossier](../../research/typologies/lensguide_1p_2026-12-30/01_DOSSIER.md) and its [CPU checks](../../evidence/lensguide_checks_2026-12-30/README.md). It covers Part B well and Part A thinly.
5. Project rules: [AGENTS.md](../../../AGENTS.md), skills `hornlab-typology-research` and `hornlab-research-routing`.

## Open decisions (nobody has answered these yet)

| Question | My lean | Why it matters |
|---|---|---|
| Is the waveshaper's slot flat like Celestion's, or curved to 50 degrees? | Curved | A flat slot 165 mm tall beams 11 degrees up and down at 12.7 kHz. Patent Figure 6 shows a curved one, Figure 11 the matching plate fan. **The owner has not confirmed this** |
| Which driver? | 1.4-inch coaxial, round exit | The [two-way work](https://github.com/llevaachingada/Hornfab/pull/97) finds its best crossovers at 400 to 600 Hz. A round exit needs a pointed nose on the core |
| Make Part A or buy it? | Look into it early | Celestion's PXT6000 already ends in a 165 x 20 mm slot, 500 Hz to 20 kHz by its maker's words. No price, date or data sheet found on 2026-12-30 |

![Celestion's side view and what ours probably needs](figures/celestion_and_ours_side.png)

## Rules that catch people out

- **Show your understanding as a marked-up picture first.** Both corrections tonight came from computing a shape before the concept was agreed.
- Keep plans to about ten lines. Wait for the owner's OK before big runs.
- **This repo is public.** No Celestion photos, no papers, no personal details. Link instead.
- Do not call our part "Lensguide" or "Waveshaper" as a product name (rule R9). In text "the waveshaper" is fine as a description.
- The [patents are live](../../research/typologies/lensguide_1p_2026-12-30/01_DOSSIER.md#patent-family-status-on-2026-12-30-google-patents-not-a-legal-opinion). Before anything is shared as a product or sold: a patent lawyer. Say so, do not advise.
- Hard rule 2: no home-made solver or mesher in `hornlab_search/`. The scripts here are records of a study.
- Several publishers refuse automated reading. **Do not look for side doors.** Ask the owner to download; the list is in the brief.
- Every push updates `docs/CONTINUITY.md` and `docs/ISSUES.md`. Then compare the remote SHA and list leftovers.

## Paste this into the new thread

```text
Continue the waveguide work in the Hornfab repo. This is a research and planning job, not a build.

First: git fetch origin claude/optimistic-euler-oj4max and work from that branch (draft PR 98, not merged).
Read docs/handoffs/waveshaper_and_plates_2026-12-30/README.md and follow it.

The waveguide has two different parts: A, the waveshaper (the teal core inside the blue shell in
Celestion's picture), and B, the stack of rippled plates. The last agent left out part A. Don't.

What I want from you:
1. Real research on both parts: read the white papers, patents and theses in full, not abstracts.
2. How to separate the two parts, and what one must hand to the other.
3. How to design a starting shape for each, how to optimize each, and which model to use when.
4. A workflow that ends in something useful I can build and measure.

Start by showing me a marked-up picture of how you understand both parts, and a list of papers I need
to download for you. Keep it to ten lines and wait for my OK. No new shapes and no solver runs before that.
```

## Hand back

- [ ] Deliverables 1 to 6 in this folder, each linked from this page
- [ ] Owner's answers to the open decisions, written down with the date
- [ ] Status line here and in the [register](../README.md), [ACTIVE_STATE](../../ACTIVE_STATE.md), CONTINUITY, ISSUES
- [ ] `tools/agent/docs_health.py --strict` clean, commit, push, remote SHA compared, leftovers listed

## What is in this folder

| Path | What |
|---|---|
| [01_WHAT_WAS_TRIED.md](01_WHAT_WAS_TRIED.md) | Every attempt, result, mistake and dead end, and how to run it again |
| [02_RESEARCH_BRIEF.md](02_RESEARCH_BRIEF.md) | Questions for each part, reading list with access state, a workflow to test |
| `data/` | [beam_runs.csv](data/beam_runs.csv), 514 rows, with the fields in `beam_runs_fields.npz`; [woofer_and_horn_widths.csv](data/woofer_and_horn_widths.csv) |
| `figures/` | My own drawings. Files named `old_draft_*` show the draft **without** the waveshaper |
| `scripts/` | Study scripts, tested from this folder on 2026-12-30 |
