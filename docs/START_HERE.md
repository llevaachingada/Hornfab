# START HERE — task to first file

**Scoring and optimizer work:** read [throat-loading scoring transition](handoffs/THROAT_LOADING_SOFT_OBJECTIVE_SENIOR_HANDOFF_2026-12-16.md) and [SCORING_REFERENCE](knowledge/SCORING_REFERENCE.md) before choosing or changing objectives, training labels, brief templates, proposal/ranking policies or campaign scoring. See AGENTS.md for current versus post-promotion default and explicit legacy exceptions.


One-screen routing for hornlab-search. When a topic is unknown, search in this order:
[INDEX](INDEX.md) → [TOOLS](TOOLS.md) → [knowledge](knowledge/README.md) →
[research/README](research/README.md) → [evidence/CATALOG](evidence/CATALOG.md).

Before any acoustic, geometry, scoring or optimization decision, read the
[knowledge hub](knowledge/README.md) and the relevant family card. Never carry a formula, target
or heuristic across typologies.

## Task → first file

| I need to… | Open first |
|---|---|
| Start a session / find current work | [ACTIVE_STATE.md](ACTIVE_STATE.md), one page |
| Know whether a plan or handoff still counts | [handoffs/README.md](handoffs/README.md): every one with its status |
| **Choose a score that fits the horn's job** (over a woofer, alone, finished speaker); unsure: ask the owner | [SCORING_REFERENCE: which score fits the job](knowledge/SCORING_REFERENCE.md#which-score-fits-the-job) |
| Understand scoring v1–v11 and score identities | [SCORING_REFERENCE.md](knowledge/SCORING_REFERENCE.md) |
| Set coverage and avoid the corridor trap | [SCORING_REFERENCE §2](knowledge/SCORING_REFERENCE.md#2-coverage-modes) |
| Author or change a brief | [SCORING_REFERENCE §2–§6](knowledge/SCORING_REFERENCE.md#2-coverage-modes) (the old brief guide is historical) |
| Understand, change or create a horn type | [FAMILY_MAP.md](knowledge/FAMILY_MAP.md): every type, its card, its source, the steps |
| Check family laws and knob ranges before bounds | [FAMILY_LAWS.md](knowledge/FAMILY_LAWS.md), then the [family cards](knowledge/typologies/) |
| Check a shape/config before spending GPU time | [TOOLS: check a config or shape](TOOLS.md#check-a-config-or-shape) + [shape_check.py](../tools/shape_check.py) |
| Plan or preflight a search | [TOOLS: plan a search](TOOLS.md#plan-a-search) + [search_preflight.py](../tools/search_preflight.py) |
| Queue, monitor or splice a night | [queue/README.md](queue/README.md) + [TOOLS: queue and monitor a night](TOOLS.md#queue-and-monitor-a-night) |
| Re-score offline under another brief | [SCORING_REFERENCE §7](knowledge/SCORING_REFERENCE.md#7-how-to-re-score-offline-no-gpu) + [TOOLS: re-score and replay](TOOLS.md#re-score-and-replay) |
| Understand BO identity and starts | [TOOLS: BO identity](TOOLS.md#bo-identity-encoding-and-metric-bo) + [research: BO studies](research/README.md#bo-studies-and-the-botorch-gui) |
| Find evidence for a family | [evidence/CATALOG.md](evidence/CATALOG.md) |
| Find the current research answer | [research/README.md](research/README.md) |
| Retrieve a grounded research packet | `python -m hornlab_search.research literature query "…"` — advisory only; the blind run failed its recall floor. [Phase 3 result](handoffs/research_basis_2026-12-01/06_IMPLEMENTATION_AND_VALIDATION_2026-12-01.md) |
| Validate a change / choose a test lane | [guides/TEST_TARGETING_2026-12-01.md](guides/TEST_TARGETING_2026-12-01.md) + [TOOLS: test validation](TOOLS.md#test-validation-and-capability-lanes) |
| Replay a saved recipe after a generator edit | [TOOLS: generator replay identity](TOOLS.md#generator-replay-identity) + `tools/geometry/rows_bb_replay_parity.py` |
| Find the canonical validation interpreter / provisioning state | [handoffs/TEST_INFRA_OWNER_DECISIONS_2026-12-09.md](handoffs/TEST_INFRA_OWNER_DECISIONS_2026-12-09.md) |
| Find a tool or exact command | [TOOLS.md](TOOLS.md) |
| Find the code behind a concept | [CODE_MAP.md](CODE_MAP.md) |
| Understand Lensguide, 1P waves, corrugated channels, or a curved front at the driver | [Lensguide research](research/typologies/lensguide_1p_2026-12-30/README.md) |
| Design or research a waveshaper with rippled plates (Celestion type), or set it up over a 12-inch | [Handoff](handoffs/waveshaper_and_plates_2026-12-30/README.md), [two-way: spacing, delay, tools, workflow](handoffs/waveshaper_and_plates_2026-12-30/07_TWO_WAY.md), [assumptions](handoffs/waveshaper_and_plates_2026-12-30/08_ASSUMPTIONS.md), [plan](handoffs/waveshaper_and_plates_2026-12-30/04_PLAN.md), [verify or continue it](handoffs/waveshaper_and_plates_2026-12-30/06_VERIFY_AND_CONTINUE.md) |
| Find a guide | [INDEX.md](INDEX.md), section “Guides” |
| Integrate QD shortlists into the GUI / reuse GUI seams | [QD GUI map (2026-12-22)](handoffs/qd_gui_integration_2026-12-17/03_EXISTING_GUI_MAP_2026-12-22.md), then [runbook](handoffs/qd_gui_integration_2026-12-17/00_RUNBOOK.md) + [design](handoffs/qd_gui_integration_2026-12-17/01_DESIGN.md) |
| Work with Boundary Lab, the main window | [The link: install, use, contract](guides/BOUNDARY_LAB_LINK.md). Which tool owns a job: [what each tool has](handoffs/boundary_lab_integration_2026-12-25/02_WHAT_EACH_TOOL_HAS.md) |
| Change the browser app | [CODE_MAP: page to file](CODE_MAP.md#browser-app-page-to-file), then [what the December refresh changed](evidence/gui_refresh_2026-12-24/README.md) |
| Choose how many handle lines a horn needs, and their angles | [Guide](knowledge/typologies/handle_lines_guide.md), `tools/handle_lines.py` |
| Choose between a search, handles and the adjoint ("send the wave back") | [Decision tree](knowledge/ADJOINT_METHOD.md#decision-tree-search-handles-or-adjoint) |
| Improve a good horn that has stopped improving | [Adjoint method](knowledge/ADJOINT_METHOD.md), then the [ledger](evidence/field_first_2026-12-29/LEDGER.md) |
| Tune a finished horn with wall handles | [Spline handles](evidence/spline_handles_2026-12-26/README.md), last ledger entry first |
| **Choose spacing, crossover and delay for a horn over a woofer** | [The December map](evidence/crowex_1in_system_2026-12-14/README.md), closest existing tool. Then [what else we have, what works, what is missing](handoffs/shape_tuning_roadmap_2026-12-31/06_FIND_THE_WORKFLOW.md#existing-tools-checked-on-2026-12-31) |
| **Understand or plan a multiple-entry horn** (SAWMOD, Solana, JMOD, Synergy): ports, chambers, back of the woofers, ripples | Skill `hornlab-meh`, then the [assignment](handoffs/meh_research_2026-12-31/README.md) and [how his designs work](handoffs/meh_research_2026-12-31/01_HIS_DESIGNS.md) |
| Design horn, woofer and box as one surface | [Handoff, configurations 6 and 7](handoffs/shape_tuning_roadmap_2026-12-31/05_NEXT_AGENT.md), [builder](evidence/one_surface_2026-12-27/README.md), [tuner](evidence/one_surface_tuning_2026-12-29/README.md) |
| Work on complete speakers | [Speaker results](evidence/reference_speaker_2026-12-14/QUEUE_REVIEW_2026-12-17.md), [Rev 6.2 plan](plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md) |
| Check the current GPU/queue state | [ACTIVE_STATE.md](ACTIVE_STATE.md) + [night_status.py](../tools/night_status.py) |

## The traps that cost time (2026-11-25 lessons)

1. **Corridor vs constancy.** In corridor mode, any beamwidth inside `[min,max]` costs exactly
   `0.0` and `preferred_deg` is never read. Flatness at a chosen angle is **not** measured unless
   the brief declares `objective.constancy`. Encode “80 ± 5° and flat” as a narrow corridor
   `[75,85]` plus constancy; constancy prices wobble but does not pull toward `preferred_deg`.
2. **Family laws before bounds.** Rolled axial relief ≤ 10 % depth and inward ≤ 15 % height
   (undocumented, code-only, commit `c2c91905`); relief windows disjoint and non-dormant;
   `width_lo > height_hi`; throat-turn box below rect-turn box. Inert knobs differ per mode —
   read [FAMILY_LAWS.md](knowledge/FAMILY_LAWS.md) before writing a box.
3. **Night watchdog / exit 75.** Default pin / no-gain / stall / refusal stops end exploration
   jobs at 25–85 rows. Exploration needs `no_gain_valid: 0`, `stall_valid: 0`,
   `pin_ignore: [...]` and a raised `refusal_max`. Exit 75 is the watchdog, not a crash.
4. **Live-night splice.** `runs/nights/<night>.yaml` is re-read before every job. Insert after
   the running job and validate with `tools/run_campaign_night.py --night <file> --dry-run`.
   `docs/queue/` is the committed copy, not the live plan. See
   [queue/README.md](queue/README.md).
5. **Offline re-score.** `replay_run_dir(run, hash, brief=...)` or
   `tools/analysis/rescore_identity.py rescore`. Only `exact_complete` rows may rank; never
   compare J across score identities. See [SCORING_REFERENCE §7](knowledge/SCORING_REFERENCE.md#7-how-to-re-score-offline-no-gpu).
6. **BO identity and starts.** A shared brief and box are necessary, not sufficient for pooling.
   Verify resolved recipe, fixed values, encoding, mesh/solve and score identity. Snap Sobol/scrambled
   starts so `ActiveProjection` round-trips the seed hash; pool only verified same-task runs. See
   [TOOLS: BO identity](TOOLS.md#bo-identity-encoding-and-metric-bo).
7. **Generator identity.** Editing a digest-bearing implementation can orphan saved recipes.
   New behavior = new versioned module; register through
   `hornlab_search/design/generators/family_registry.py`, preserving existing dispatch membership
   and digests. BO closed-surface support is a separate tested opt-in. See
   [hornlab-generator-family](../.claude/skills/hornlab-generator-family/SKILL.md).
8. **Which agent/skill answers this?** Six project specialists (`horn-acoustics`, `horn-geometry`,
   `horn-optimization`, `horn-systems`, `horn-research`, `horn-verifier`) own domain routing, and any
   material scientific step starts with
   [hornlab-research-routing](../.claude/skills/hornlab-research-routing/SKILL.md); retrieval is
   advisory, not evidence. Mechanical, UI and path fixes must not load science skills. Dispatch checks:
   [AGENT_SMOKE_SET_2026-12-02.md](knowledge/AGENT_SMOKE_SET_2026-12-02.md).

## Current state

New here: the [README](../README.md), then this page. Setup and a Design Intelligence walk-through: [COLLABORATOR_HANDOFF_2026-12-08](handoffs/COLLABORATOR_HANDOFF_2026-12-08.md).

Log entries before 2026-12-16 are in [docs/history](history/README.md).

[ACTIVE_STATE.md](ACTIVE_STATE.md) is the pointer, not authority: verify it with
`tools/night_status.py --since-hours 48` and `git status`. Never treat a dated handoff as current
routing. Never rank J across objective versions; v7 is the night default, v10/v11 are opt-in
identities.

## Catalogs

- [INDEX.md](INDEX.md) — every doc by topic
- [TOOLS.md](TOOLS.md) — every live tool by task
- [knowledge/README.md](knowledge/README.md) — applicability hub
- [research/README.md](research/README.md) — current research answer by topic
- [evidence/CATALOG.md](evidence/CATALOG.md) — one-line outcome per evidence folder
- [queue/README.md](queue/README.md) — live versus committed nights
