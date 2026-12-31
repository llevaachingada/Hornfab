# Next session: set it up right, with Boundary Lab as the base

> **Replaced on 2026-12-29 by the [run sheet for the PC](../one_surface_gpu_2026-12-29/README.md).** The owner asked to do the research and set-up here instead. Done since: steps 2 to 6 of "The right order", layouts today, A and B, the folding builder, the wall map.
> Still useful: the research lanes with their sources, the Boundary Lab table, "Traps we fell into".

**For a senior agent in a new session, run with ultracode. Written 2026-12-27. Waits for the owner to start it.**
Owner: read "In one minute", "Six questions for you" and "How to start". The rest is for the agent. What we have so far: [05 Report](05_REPORT.md).

## In one minute

- **Goal:** one front surface for a compression driver and a 12-inch woofer. The horn melts into the woofer's guide, and both drivers make **one steady beam**, up and down as well as side to side.
- **Work in the right order this time:** proportions, then layout, then one curve, then a few handles, then a small search. The filter comes last.
- **Boundary Lab's project file is the master from day one.** HornFab makes the shapes, reads the results and picks the next shape.
- **This session is research and planning.** No search, no scoring change, no new builder before you have seen the plan.

![One curve from top edge to bottom edge, three zones, eight groups of handles](../../evidence/one_surface_2026-12-27/one_curve.png)

## Six questions for you

Asked once, before the work starts, because a running workflow cannot stop to ask. No answer means the pick counts.

| # | Question | Why it matters | My pick |
|---|---|---|---|
| 1 | How wide may the box get? | The horn has to grow with it. 500 mm keeps today's mouth | Study up to 650 mm, decide from the pictures |
| 2 | May the horn itself change? | A taller mouth is the strongest lever. Deeper too: about 300 mm instead of 229 | Yes. Same angles, same shape rules |
| 3 | May the woofer sit partly behind the horn's floor (layout B)? May it play **through** the horn's wall (C)? | B brings the woofer close with the horn's lip whole. C is a multiple-entry horn | B yes. C on paper only |
| 4 | Which filters will you run? | Ordinary DSP, or DSP that can shape phase freely (FIR) | Plan with ordinary DSP, show what FIR would add |
| 5 | Which compression driver? | All loading numbers use guessed values. The HF1440's motor values and depth are not in our files | One with a 36 mm exit that you own or can borrow, so it can be measured |
| 6 | Your PC or the cloud? | Your PC has the graphics card and the Boundary Lab window | Research and plan anywhere. Building and solving on your PC |

## The goal in numbers

The targets are my proposal [inferred]. Research may correct them, then ask the owner.

| What | Today | Target |
|---|---|---|
| Up and down: distance from one steady beam, best possible filter, 800-2000 Hz | 1.9 to 2.2 dB | 1.2 dB or less |
| Side to side, same measure | 0.7 to 0.9 dB | 0.7 dB or less |
| Vertical beam with a real filter, crossover to 4 kHz | 53 ±5.7 degrees | One angle inside 45-55, ±3.5 or less |
| Horizontal beam, same | 80 ±4.0 degrees | One angle inside 75-85, ±3 or less |
| Side lobes beyond 45 degrees, 900-1500 Hz | 6 to 9 dB down | 10 dB down or more |
| 250 Hz to the crossover | Opens smoothly | Keep it |
| Driver output lost at the crossover | About 2.5 dB | 1 dB or less. A soft limit, never a gate |

**Judge with two things together:** the best-filter limit ([`perfect_filter.py`](../../evidence/one_surface_2026-12-27/scripts/perfect_filter.py)) and the beam maps from 250 Hz to 4 kHz in both planes ([`isobars.py`](../../evidence/one_surface_2026-12-27/scripts/isobars.py)).
The -6 dB line alone can be fooled: a woofer 10 to 16 dB below the horn holds that line steady while a shelf at -7 to -9 dB stays outside it.

## The right order

| Step | What gets decided | How | Cost |
|---|---|---|---|
| 1 | The goal table above | Owner's yes | None |
| 2 | **Proportions:** mouth height, spacing, crossover, box width | [`proportions.py`](../../evidence/one_surface_2026-12-27/scripts/proportions.py) moves and scales solved fields. Its average hit a real solve within 0.01 dB, single frequencies within 0.4 | Free |
| 3 | **Layout:** A, B or C | Paper, then a few coarse solves | At most 12 solves, a few minutes each on a CPU |
| 4 | **One curve** for the side view, then the walls | New builder, one skin that may fold back under the lip | CPU |
| 5 | **Boundary Lab project** with skin, inside air, motors, port, channels | Proofs P1 to P5 below | A few solves |
| 6 | **Which handles matter** | Each handle one step up and one step down | About 20 solves |
| 7 | **Search** on the few that matter | Each zone with its own goal, 250 Hz to 4 kHz | At most 60 solves. **Needs a new yes** |
| 8 | The filter | Tuned for the beam in both planes | Free |
| 9 | Finalists with everything on | Box air, port, lining, impedance, travel, max SPL | 2 or 3 long solves |
| 10 | Build and measure | Print, impedance sweep, microphone | Owner |

**Starting rule for step 2** [inferred from the map]: spacing no more than 0.8 of the mouth height. Today it is 1.08.
Why: two equal sources 300 mm apart make a 53 degree beam at about 850 Hz. A 278 mm mouth holds 53 degrees alone only from about 1.7 kHz. In between the woofer has to fade out slowly, and the wider that gap, the harder it is.

## Three layouts to compare

![Today and layouts A, B and C, side views to scale](../../evidence/one_surface_2026-12-27/layouts.png)

| | A Taller mouth, side by side | **B Woofer tucked under the horn (first pick)** | C One mouth for both |
|---|---|---|---|
| Mouth, spacing | 361 mm, 342 mm | 361 mm, 275 mm | Open |
| Paper value | 1.5 dB | 1.1 dB | Not known |
| Good | Simple surface, today's builder almost makes it | Closest without a new speaker type. A deeper cone helps, which is what the owner wanted | Smallest spacing |
| Risk | Tall and wide: about 650 mm | The pocket under the lip may ring. The upper part of the cone looks at the back of the lip | Holes in the horn, a chamber that rings, another design world |
| What kills it | The owner says 500 mm wide | A dip or peak in the woofer from the pocket below 1.5 kHz that no small change removes | No clear gain over B on paper |

- **Depth:** the larger horn is 297 mm deep. That leaves 123 mm in a 420 mm box for the driver.
- **Clearance for B** [calculated from the real wall, 8 mm skin, rear-mounted 315 mm frame]: cone 57 mm back allows 283 mm spacing with the larger horn, 75 mm back allows 271. With today's horn 247 and 236.
- If the box must stay 500 mm wide, study a mouth that grows in height only. The map does not cover that case.

## Three zones on one curve

| Zone | Its job | Band | Handles in the picture | Judged by |
|---|---|---|---|---|
| Horn | Hold one angle, load the driver | 800 Hz up | 1, 2 | Wobble H and V, output lost |
| **Between** | Let the horn's wave run on over the woofer. Let the woofer sit close | 800-2000 Hz, hardest at 900-1500 | 3, 4, 5 | Best-filter limit V, side lobe |
| Woofer | Narrow together with the horn, no ringing | 250-1500 Hz | 6, 7 | Match H, no jump near 1.5 kHz (today's guide goes from 78 to 114 degrees there) |
| Shell | No hard edge, enough box volume | 250-2000 Hz | 8 | Wobble, volume |

**What the curve must do:** run from top edge to bottom edge with no kink, stay closed when it is swept to the sides, and be allowed to fold back under the lip.
Today's [`one_body.py`](../../evidence/one_surface_2026-12-27/scripts/one_body.py) cannot fold: its front is a height map. When the woofer comes closer it cuts the lip, and that cost us the gain.

## Boundary Lab first

```mermaid
flowchart LR
  R["Recipe: sizes and handles"] --> G["HornFab builds<br/>outside skin and inside air"]
  G --> P["Boundary Lab project<br/>motors, port, lining, two channels"]
  P --> S["Boundary Lab solves"]
  S --> M["HornFab reads<br/>beam, limit, loading"]
  M --> R
  P -.-> W["The same file open in your window"]
```

| Job | Boundary Lab part | State on 2026-12-27 |
|---|---|---|
| Master file | Project, schema 10: one skin, a named group per zone | **Works.** [`to_boundary_lab.py`](../../evidence/one_surface_2026-12-27/scripts/to_boundary_lab.py) writes it, half model, two channels with the crossover |
| Same answer as ours | `blab project solve` | **Works.** Within 0.0004 dB, gate: [`boundary_lab_check.py`](../../evidence/one_surface_2026-12-27/scripts/boundary_lab_check.py) |
| Real motors | `electrodynamic_transducer` | On `main` only together with an inside air region. Outside-only motors plus a sealed rear chamber: [pull request 98](https://github.com/JWSound/boundary-lab/pull/98), open. Our body passes there (`--motors`) |
| Box air, port, lining | `fem_volume` mesh, interface at the port, foam materials | Not built for our skin. **The method works on `main`:** their example `Multi_region_SAWMOD` is a quarter model with three inside air volumes and three real drivers. One frequency solved here in 1 min 43 s on 4 CPU cores |
| Sliders in their window | Generator plugin, provider API 1 | Our plugin does single horns. A one-surface tab is not built |
| Half model through a plugin | `GeneratedGeometry(..., reduced=True)` | In their guide, not tried here. So half a speaker is possible, which their own box generator cannot do |
| Compression driver on a throat | The same example joins a real one to a waveguide | Works. Our older note said this was not seen |
| Plots | Isobars, spinorama, impedance, travel, max SPL, field planes | Work. `blab results plane` made the side cuts in the report |
| Crossover | Channels: slopes, delay, level, polarity, 32 EQ bands | Works. The project we wrote carries it |
| Agents driving the window | MCP, [pull request 90](https://github.com/JWSound/boundary-lab/pull/90) | Open. Do not depend on it |
| Microphone data beside the model | [Pull request 96](https://github.com/JWSound/boundary-lab/pull/96) | Open |
| An optimizer | None in public. Their `.gitignore` names a private one [inferred] | Owner may ask the author. Agents never contact anyone |

**Proofs, in this order, each with a stop:**

| | Proof | Pass | If it fails |
|---|---|---|---|
| P1 | Run the gate on the saved body | Under 0.05 dB | Fix the set-up, nothing else |
| P2 | Half model **with** inside air, both motors and the port, on `main`. Copy the method below | Outside beams match P1 where the box does not matter. One frequency matches a whole model | Motors outside-only with pull request 98, box air for finalists only |
| P3 | Time and memory on the RTX 4060, 250 Hz to 4 kHz | Fits in 8 GB | Coarser box air, or air for finalists only. Whole models needed 7.8 GB, so expect far less for a half [inferred] |
| P4 | The same speaker through a plugin tab | Drag a handle, press Generate, solve | Project files by hand. That works today |
| P5 | Ten different recipes in a row, unattended | No crash, same answers twice | No search until fixed |

**Worked example for P2:** [HornFab pull request 96](https://github.com/llevaachingada/Hornfab/pull/96) (not Boundary Lab's 96), another session's work, open on 2026-12-27. Its `tools/cad/sawmod.py` builds JW Sound's SAWMOD as a quarter model: outside skin, sealed chamber, side bay, slots, exact joins.
It reports 10 frequencies solved, about 40 s each on 4 cores, and two traps [not repeated by me]: air volumes must be Gmsh 4.1 text, or the solver refuses what Boundary Lab's own check accepts. And chambers that share the cone must be cut in one go.
Copy the method, not the files: JW Sound's design is free for personal use only, and this repository is public. Write mesh files with `meshio` or gmsh. That tool writes one by hand, which our rules don't allow.

Read before planning: their [plugin guide](https://github.com/JWSound/boundary-lab/blob/main/docs/advanced/geometry-provider-api.md), [command line guide](https://github.com/JWSound/boundary-lab/blob/main/docs/advanced/cli-workflow.md),
and our [architecture and contracts](../boundary_lab_integration_2026-12-25/03_ARCHITECTURE_AND_CONTRACTS.md) with its unit table and traps. `main` stood at `5033c9d` (0.5.1, BEAT 0.15.0) on 2026-12-27. Pin by commit.

## Research lanes

One agent per lane, a second agent to check. The answer to each lane is **what it changes in the design**, not a summary.

| # | Lane | Questions | Start here |
|---|---|---|---|
| 1 | **Two unlike sources, one vertical beam** | Which level and phase per frequency keeps one beam from a tall mouth and a round cone below it? What does one-sidedness cost at best? Steep slopes or a long overlap? JBL in 1983 said little overlap, Horbach and Keele build the beam from overlap | S1 to S7 |
| 2 | **Shared mouths and the zone between** | Who let a woofer's opening run into a horn's mouth, or slid it under the lip? What did the ridge look like, what was measured, what rang? SAWMOD plays its woofers through slots beside the horn: what does its paper say about their cancellation? | S8 to S14, our [SAWMOD notes](../../research/typologies/SAWMOD_CONTROL_WAVEGUIDE_2026-11-01.md) and the newer ones in HornFab pull request 96 |
| 3 | **Where the wave lets go of the wall** | How far does the wave fade towards the lip? Which roll radius, in wavelengths, keeps it attached at 800 Hz to 2 kHz? Can the upper front act as the last part of the horn? | S15 to S18 |
| 4 | **Optimizing with few solves** | Which handles, how many solves per handle, limits against weighted sums, how to stop the search from cheating? | S19 to S23, our [handle ledger](../../evidence/spline_handles_2026-12-26/LEDGER.md) |
| 5 | **Describing the surface** | One curve swept to the sides, a control cage, or blended solids? It must fold back, keep named zones, always close, and work with the pinned mesher. Try three small ones on the CPU | [`one_body.py`](../../evidence/one_surface_2026-12-27/scripts/one_body.py), `hornlab_search/mesh/step_build.py`, `record_handles_lip_v1` |
| 6 | **Boundary Lab, deep** | Inside air for our skin in a half model, plugin tab, speed on the RTX 4060, state of their pull requests 90, 96 and 98, licence of the plugin | Table above, S24 |
| 7 | **Real drivers** | Measured impedance or motor values for 36 mm drivers. Travel at 570-800 Hz with a gentle filter. How to measure one in the garage | [01 Throat loading](01_THROAT_LOADING.md), `docs/research/compression_driver_measurements_2026-12-14/` |
| 8 | **Building it** | Thinnest crest that stays stiff in print, sections and bolts, rear-mounting a 315 mm frame under a lip, sealing, lining | Owner's experience first |

**Sources.** Read = opened, today or earlier in this project. Abstract = the abstract only. Search = seen only as a search result, so open it first. The AES library and some patent pages refuse automated reading: the owner may have to download those.

- S1 Smith, Keele, Eargle 1983, JBL 4430, 15-inch under a constant-angle horn at 1 kHz (network section read): https://pispeakers.com/AES_v31_n6_p408.pdf
- S2 Horbach, Keele 2007, linear-phase crossovers that hold one beam (slides read): https://www.linkwitzlab.com/horbach-keele%20xo.pdf
- S3 Same authors, part 2, beam from spacing (search): https://aes2.org/publications/elibrary-page/?id=14208
- S4 Their patent (search): https://patents.google.com/patent/US8170233
- S5 D'Appolito 1983, lobing and symmetric layouts (search): https://aes2.org/publications/elibrary-page/?id=11762
- S6 Vanderkooy, Lipshitz 1986, power response of separate drivers (search): https://aes2.org/publications/elibrary-page/?id=5275
- S7 Crossover networks, a review (search): https://iris.univpm.it/bitstream/11566/322173/3/Crossover_networks_a_review.pdf
- S8 Renkus-Heinz, high and low drivers on one horn (abstract): https://patents.google.com/patent/US5526456
- S9 Danley, Unity horn (search, more in our [MEH survey](../../research/typologies/mini_meh_2026-10-29/)): https://patents.google.com/patent/US6411718
- S10 Genelec, whole front is the waveguide, woofers behind it, crossover near 600 Hz (claims read): https://patents.google.com/patent/WO2021044078A2/en
- S11 Genelec, the earlier one (abstract): https://patents.google.com/patent/US10491992B2/en
- S12 Bose, a waveguide lying over the woofer with a hole pattern that matches the two beams (abstract). Closest to B and C: https://patents.google.com/patent/US10694281B1/en
- S13 Array cabinet with a tilted woofer to match the horn at the crossover (search): https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11558691
- S14 Our survey of woofer guides, 38 sources: [research](../../research/typologies/WOOFER_WAVEGUIDE_RESEARCH_2026-12-27.md)
- S15 Keele 1973, mouth size against the space it plays into (read in part): https://audioroundtable.com/misc/Optimum_Horn_Mouth_Size.pdf
- S16 Andersen and others 2022, DTU, cabinet shape optimized (read): https://backend.orbit.dtu.dk/ws/portalfiles/portal/296069309/SMO_Manuscript_PRA_accepted_final_edit.pdf
- S17 Gu, You, Shen 2026, horn inside a finite box (abstract): https://aes.org/publications/elibrary-page/?id=23139
- S18 Hipperson and others 2026, optimizer added a smooth mouth ending by itself (read): https://arxiv.org/pdf/2604.21431
- S19 Morgans and others, horn shape with a surrogate and few solves (search): https://digital.library.adelaide.edu.au/items/297012cf-65e8-4cb0-84a8-7ed4b08962be
- S20 Udawalpola, Berggren, horn and lens for directivity (search): https://zendy.io/title/10.1002/nme.2132
- S21 Noreland and others 2010 (search): https://webapps.cs.umu.se/uminf/reports/2010/001/part1.pdf
- S22 Bezzola 2018, parameter, shape and topology optimization with prototypes (search): https://aes2.org/publications/elibrary-page/?id=19772
- S23 Coaxial speaker with horn, shape optimized with Bezier nodes (search): https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12581231
- S24 Boundary Lab (code and guides read), and its forum thread (not opened): https://github.com/JWSound/boundary-lab , https://www.diyaudio.com/community/threads/boundary-lab.440847/

**Rules for research:** open the source, never cite a search summary as fact. Label every claim read, abstract, maker, or inferred. A second agent reopens the source of each claim that changes a decision.
Never put the owner's name, email or project into a search or request. Save the dossier under `docs/research/`, one page per lane plus one page "what changes in the design". Check [`docs/research/README.md`](../../research/README.md) first: much is already there.

## How to run it with ultracode

`ultracode` in the prompt turns the task into a workflow with many agents ([Claude Code guide](https://code.claude.com/docs/en/workflows.md)). A run cannot ask the owner anything half way, so **every stage is its own run, and the owner looks in between.** It uses far more of the usage limit than a normal session.

| Stage | Run | Comes out | Then |
|---|---|---|---|
| 0 | No workflow. Ask the six questions, set up, run gate P1 | Answers, one PASS line | Go on |
| 1 Research | Eight lanes in parallel, a checker for each, one agent that merges | Dossier, "what changes in the design" | Show the owner one page |
| 2 Plan | Layout sums and at most 12 coarse solves. Three plans written apart from each other, two judges, one merged plan | Layout table with pictures, plan with budget and stops | **Stop. Owner decides** |
| 3 Proofs | Builder for one curve, P2 to P5 | A speaker the owner can open in Boundary Lab | **Stop. Owner looks at the shape** |
| 4 Handles, 5 Search | Solves one after the other. More agents do not make this faster | Handle ranking, then finalists | Search only after a new yes |

- **One parent integrator** commits, pushes and updates the logs. Workers write to their own files.
- Agents run in parallel for reading, checking and building on the CPU. **Never two GPU jobs at once.**

## Rules that bind

- [AGENTS.md](../../../AGENTS.md) first, with the [one-surface amendment](../../../AGENTS.md#owner-amendment-2026-12-27-one-surface-speakers). One constant angle per plane, H 75-85 and V 45-55, both equally important. Size is a soft cost. No hard gate on loading.
- No new solver, mesher, mesh file writer or plotting library. Never edit installed HornLab, Boundary Lab or BEAT files.
- Scoring stays as it is until a new one is validated and the owner promotes it. `one_surface_v1` is research code.
- Every new horn wall goes through `tools/horn_sections.py` before a solve.
- Publish as you go: commit, push, [CONTINUITY](../../CONTINUITY.md) and [ISSUES](../../ISSUES.md) in the same commit.

## Traps we fell into

| Trap | Do this |
|---|---|
| An evenly filled mouth in the layout sums. It says all layouts are equal, and it is wrong | Use solved fields, as `proportions.py` does |
| Judging only side to side, or only the -6 dB line | Limit plus beam maps, both planes |
| A filter tuned for the room score | Tune for the beam with `blend.py` |
| `release()` in `solve/beat.py` stops every solver on the machine | Close your own, as `solve_cpu.py` does |
| Comparing scores from different frequency lists, or Boundary Lab's speaker score with ours | Same list, same tool, or no comparison |
| `impedance` in our field files is not the normalized throat load | Read it through `judge.fields(...)["z"]` |
| Extra symmetry fields on ideal sources in a project | Leave them out, Boundary Lab refuses them |
| A wide flat front as a cure | It widens the beam: 150 degrees at 825 Hz |

## Settled, do not redo

- Engines: our CPU solve, the stored GPU solves and Boundary Lab agree ([checks](../../evidence/one_surface_2026-12-27/README.md#checks)).
- Woofer guide sizes: 50 to 75 mm deep, side walls at half the horn's angle ([card](../../knowledge/typologies/woofer_waveguide.md)).
- The box front, edge rounding and the filter are not what spoils the vertical blend ([report](05_REPORT.md#why-up-and-down-does-not-blend)).
- `0523bad3409d` breaks the shape rules. FAV-013 tuned (`3c0f5201c601`) passes and is the host.
- How loading was scored and why that misses the point: [01](01_THROAT_LOADING.md), [04](04_SCORING_REVIEW.md).

**Open:** what a real morph adds, whether the pocket in layout B rings, whether box air changes the winner (in December it did not, once the filter was tuned again), everything about a real compression driver.

## Set-up

Your PC should have everything except Boundary Lab's pull request 98 ([guide](../../guides/BOUNDARY_LAB_LINK.md)). For a cloud machine, about 10 minutes to install [ran today, step by step]:

```sh
# Run from the repo root. W = any empty folder outside the repo, full path.
# Attach the two pinned sources first (commits in pyproject.toml): jamescollinharky/hornlab-waveguide-mesher, llevaachingada/hornlab-beat-bem
W=/full/path/to/work; E=docs/evidence/one_surface_2026-12-27/scripts; J=$W/beat/julia-1.12.7/bin/julia
export HORNLAB_BEAT_RUNTIME_DIR=$W/beat
python3 -m venv $W/hv
$W/hv/bin/pip install "numpy>=1.26,<3" scipy cma pyyaml jinja2 gmsh meshio pytest matplotlib psutil shapely pandas
$W/hv/bin/pip install --no-deps MESHER_CHECKOUT BEAT_BEM_CHECKOUT "hornlab-plots @ git+https://github.com/m3gnus/hornlab-plots.git@9e4a6d0dd2ccb6e735dd00233dccccb50d12ed44"
$W/hv/bin/python -m hornlab_beat_bem.provision --backend cpu
# Boundary Lab, its own folder and its own Python
git clone https://github.com/JWSound/boundary-lab $W/bl && git -C $W/bl checkout 5033c9d
python3 -m venv $W/blv && $W/blv/bin/pip install $W/bl "pyvista>=0.47"
$W/blv/bin/python -m beat_engine --backend cpu --julia $J --threads 4 instantiate
# solve one body to 4 kHz (about 12 minutes on 4 cores), then the gate P1 (40 seconds)
$W/hv/bin/python $E/speaker.py $W/sp 5_guide --bands=low,mid
$W/hv/bin/python $E/boundary_lab_check.py $W/sp/5_guide/low $W/check $W/blv/bin/blab $J
```

The solved fields are not in the repo (they are large). `speaker.py` makes them again. What every script does: [file list](../../evidence/one_surface_2026-12-27/README.md#files).

## How to start

1. Everything sits on branch `claude/nifty-bell-hrfrn9`, [pull request 95](https://github.com/llevaachingada/Hornfab/pull/95). Either merge it first, or pick that branch when you open the new session.
2. Open a new Claude Code session on this repository. On a Pro plan, switch on Dynamic workflows in `/config`.
3. Paste this:

```text
ultracode: Plan the one-surface speaker properly before anyone builds another shape. Boundary Lab is the base.

You are the senior agent and decision maker. Everything so far is on branch claude/nifty-bell-hrfrn9 (pull request 95). If that is merged, use main.
Read first, in this order: AGENTS.md, docs/ACTIVE_STATE.md, then 06_NEXT_SESSION.md and 05_REPORT.md in docs/handoffs/one_surface_speaker_2026-12-27/.

My goal: one continuous front for a compression driver and a 12 inch woofer. The horn melts into the woofer's waveguide. They are two zones of one surface, each tuned for its own driver, and the zone between them gets as much attention as the other two. Both drivers together must make one steady beam, side to side and up and down. Focus on the vertical handover, 250 Hz to 4 kHz.

This session does stages 0, 1 and 2 of 06_NEXT_SESSION.md, nothing more:
Stage 0: ask me the six questions, all at once. If I don't answer, use the picks in the file. Then set up and run the gate.
Stage 1: research. One agent per lane. Open the primary sources and white papers, don't quote search summaries. A second agent checks every claim that would change a decision. Save it in the repo and tell me what it changes in the design.
Stage 2: plan. Compare the layouts on paper and with at most 12 coarse solves. Write three plans independently, judge them, merge the best one. Use Boundary Lab for as much as it can do.
Run each stage as its own workflow and show me pictures and a short table in between.

Stop after stage 2. No search, no scoring change, no merge without my yes.
Write for a construction PM and speaker builder: conclusion first, short, tables, steps, pictures. Say what is measured, calculated, guessed or unknown.
```
