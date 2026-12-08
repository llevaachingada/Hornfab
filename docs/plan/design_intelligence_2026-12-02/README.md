# Design Intelligence (DI) execution package: read me first

**Current checkpoint (2026-12-07).** DI0 passed. DI1–DI5 are implemented locally to varying degrees; G3 remains HOLD. DI4 is preview-only and DI5 scratch-check only (three hosts, seven scratch arms in the Dec 6 continuation); public knob plan admission, native validation and save remain gated. The bounded census meets neither DI6 threshold. See the [sprint ledger](../../evidence/design_intelligence_2026-12-02/dec11_sprint/TASK_LEDGER.md).
[Implementation status](../HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md#12-implementation-status-maintained-by-the-parent-integrator) ·
[Capability and limitation matrix](../../evidence/design_intelligence_2026-12-02/README.md#capability-and-limitation-matrix).

The package was written on 2026-12-02 against `238f8b9dedcaa36e17706ed2112d720bda526b2e` on
`hornfab-all-2026-11-18`. Use the controlling specification for current snapshot integrity, target
profiles and test evidence. The existing run-job and seed-hash gates remain binding.

This package is the **step-by-step execution form** of the controlling specification
[`../HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md`](../HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md)
(the spec). It adds concrete architecture, contracts, rules, GUI design and procedures so that an
orchestrator who does not re-derive the science can run the work safely. It is not a competing plan.

## Precedence (if two sources disagree)

1. Dated owner amendments in `AGENTS.md` (size policy 2026-11-30, native test category 2026-12-01, ...).
2. `docs/plan/00_ORCHESTRATOR.md` and the **frozen** `docs/plan/01_CONTRACTS.md`.
3. The spec (`HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md`): scientific failure modes, restrictions.
4. This package: procedures, contracts, rules and GUI design that implement the spec.
5. Older handoffs and plans: provenance only.

When this package and the spec conflict, the spec wins. Record the conflict in `NOTES_FOR_SENIOR.md` and
continue with the spec's rule. Do not invent a third rule.

## Files and who reads what

| File | Purpose | Orchestrator | Agent A | Agent B | Agent C |
|---|---|---|---|---|---|
| [00_ORCHESTRATOR_RUNBOOK.md](00_ORCHESTRATOR_RUNBOOK.md) | Every step, gate, command, decision table and stop rule | **all** | - | - | - |
| [01_ARCHITECTURE_AND_CONTRACTS.md](01_ARCHITECTURE_AND_CONTRACTS.md) | Modules, data flow, DTO schemas, API, storage, identity, cross-software map | **all** | sections 1-6 | sections 1-7 | sections 1, 5, 6 |
| [02_SCIENCE_RULEBOOK.md](02_SCIENCE_RULEBOOK.md) | Diagnostic rules, mechanisms, evidence and precedent grades, experiment design, ML gates, pilot horns | **all** | **all** | sections 4-8 | section 1 (vocabulary only) |
| [03_AGENT_A_BRIEF.md](03_AGENT_A_BRIEF.md) | Agent A: diagnosis, evidence, recommendations, plans | step 6 | **all** | - | - |
| [04_AGENT_B_BRIEF.md](04_AGENT_B_BRIEF.md) | Agent B: lineage, descriptors, operators, precedents, census | step 6 | - | **all** | - |
| [05_AGENT_C_GUI_BRIEF.md](05_AGENT_C_GUI_BRIEF.md) | Agent C: Improve and History tabs on the horn page | step 6 | - | - | **all** |
| [06_DI4_DI5_AND_LATER.md](06_DI4_DI5_AND_LATER.md) | Changed-child preview, experiment drafts via the Launchpad, conditional DI6-DI9 | after gate G3 | after G3 | after G3 | after G3 |
| [07_ACCEPTANCE_AND_DELIVERABLES.md](07_ACCEPTANCE_AND_DELIVERABLES.md) | Milestone demo script, evidence layout, report templates, final checklist | gates | own section | own section | own section |
| [08_DESIGN_NEIGHBORHOODS_INTEGRATION.md](08_DESIGN_NEIGHBORHOODS_INTEGRATION.md) | Proposed separate integration after G3 | after G3 | - | - | - |
| [09_SHIP_PLAN_AND_AGENT_PROMPTS.md](09_SHIP_PLAN_AND_AGENT_PROMPTS.md) | Current release decisions, independent agent assignments, cross-app verification and operator walkthrough | **current** | backend | evidence | browser |

Each agent brief contains a "paste this prompt" block. The orchestrator gives an agent only its own brief
plus the sections of `01` and `02` listed above.

## One-paragraph summary of what gets built

A thin pure-Python package `hornlab_search/design_intelligence/` sits between the existing Explorer
snapshot and the existing geometry, metrics, research and Launchpad code. Given one pinned horn
(`generation` + `key`) and an explicit goal (the run's own historical brief, the user's Explorer filters,
or typed requirements), it (1) diagnoses target-relative symptoms from stored arrays only, with typed
missing and unsupported states; (2) attaches candidate mechanisms as labelled hypotheses with evidence
for and against from the existing claims and research index; (3) finds positive, negative and
inconclusive precedents in a generation-pinned companion index of lineage and paired experiments;
(4) ranks a few concrete investigations by an explicit lexicographic key, never a made-up score; and
(5) drafts a reproducible, digest-pinned experiment plan with controls and trade-offs, which it never
launches. The horn page gains **Improve** and **History** tabs. DI4-DI5 add changed-child geometry
previews and experiment setups through the existing Launchpad, `dry-run` and `run` job kinds, each child
with its own identity. Machine learning (DI6) is attempted only if the controlled-pair census says the
data can support it.

## Non-negotiables (repeat of the spec, in one place)

- CPU only. No GPU job, BEM solve, mesh build in the standard path, campaign interruption or GPU-lock touch.
- No production scoring change, no historical artifact rewrite, no new universal gate, no new dependency.
- No frozen-contract edit, no invented config key, parameter name, tag or unit (AGENTS rule 3).
- No automatic launch. Every GPU action stays behind the existing preview and confirm and `/api/jobs` path.
- One checkout. Disjoint file ownership. Only the parent integrator performs git mutations.
- Never loosen a test, skip a test or widen a tolerance. Blocked twice on the same error: stop and write NOTES.
- A missing value is `unknown` or `missing`, never zero, never "healthy".
