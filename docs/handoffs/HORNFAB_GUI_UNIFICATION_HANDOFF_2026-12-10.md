# Implementation handoff: HornFab GUI, three independently shippable stages

> **Finished, kept as history.** Stages 1 and 2 built. The 2026-12-24 refresh came after. Status checked 2026-12-26: [register](README.md).

Status: PROPOSED / awaiting owner authorization and parent lane release. Audit baseline be6b5eb4, task/closeout-scorer-queue-2026-12-10. This handoff does not authorize runtime changes or queue dispatch.
Canonical plan: [HORNFAB_GUI_UNIFICATION_2026-12-10.md](../plan/HORNFAB_GUI_UNIFICATION_2026-12-10.md). Read in full. The plan supersedes the informal chat proposal only, not frozen contracts, the current closeout or earlier scientific gates.

## Start here (parent integrator)
1. Read AGENTS.md, START_HERE, ACTIVE_STATE, newest CONTINUITY/ISSUES/NOTES_FOR_SENIOR and closeout 09/10/11 plus integration handoff. Confirm current branch, dirty ownership, running campaign and actual interpreter; do not switch branches, create worktrees or alter concurrent work. Current closeout explicitly defers broad GUI redesign and shared runtime edits; hold until parent confirms safe.
2. Ask owner to authorize S1 only. S2 and S3 are options after acceptance, not automatic continuation. Plan documents are not launch permission. If owner has already explicitly authorized a stage, proceed only within that stage and current safety gates.
3. Use five thread caps and HORNLAB_GPU_LOCK=refuse. No installs, no meshes/BEM, no GPU, no GUI restart/kill, no lock manipulation, no data rewriting or git mutation except parent explicitly authorized integration. Use offline fixtures and private loopback server with fixture roots; no unexpected live indexer or production mutation.
4. Parent records baseline, assigns disjoint files, approves read-model contract, integrates, and has independent reviewer reproduce decisive failures and gates. At each stage show functioning GUI and stop for owner decision.

## Stage 1 only: fix Studies, make it familiar and dependable
Assign A (backend): reproduce 59 studies vs 50 returned and missing status, duplicate root identity, stale worker states, read-path side effects and misleading counters. Implement additive bounded read-only monitor projection (no registry migrations or reconcile on read), exact identity, paginated discovery and worker-evidence state; preserve legacy API where needed.
Assign B (frontend): after A's DTO is pinned, keep existing Studies and detail routes; use Runs table/labels, accurate freshness and state; single-flight metadata polls, no filter/selection reset, root-qualified caches and URLs. Legacy creation path remains correctly labeled; no new execution action.
Assign C (independent verification): real HTTP fixtures with actual response shape; >50 across roots, stale/reused PID, root duplicate, new external studies, running->complete, slow responses, filtered views, no mutations, compare cold/warm response time and payload, full-app browser smoke. No new solver work. Follow S1 gate exactly.
Parent owns cross-file changes in server/app routing, no overlapping writers. Run focused tests and mapped tests per test targeting guide, capture exact counts, capability gaps and no new regressions. Stop at S1 acceptance. Release: working Studies list and detail, no stale false-live state, all known studies discoverable. A fully useful stopping point.

## Stage 2 only if separately authorized: unify monitoring and inspection
Reuse existing Runs view, its BO mirror provenance, study_designs.py, data_bo.py and chart/viewers. One canonical visible row per proven package; retain mirror deep links and old study URLs. Add unmirrored studies, preserve CMA/CMA-ME, score/fidelity identity and count semantics. Consolidate Overview/Horns/Learning/Setup through existing routes. Do not build a new DB or replace the app framework. Expose stored BO diagnostics in familiar language. Verify same observation and same tier through both views; prevent duplicate records and misleading comparisons. Stop at S2 acceptance.

## Stage 3 only if separately authorized: Explorer + Design Intelligence + deeper learning
Reuse live index writer, sealed snapshot/DI contracts and W1/W3 approved identities. Link exact studies and observations; display live vs published freshness and unavailable DI. Keep preview science caveats, evidence tiers, explicit compute/save/launch controls. Integrate compatible recorded models, conditional parameter slices and actual outcomes; no invented predictions or refits on GET. Coordinate W3/W4/W6 and BO admission with owners; do not pull those scientific work packages into this GUI lane. Stop if upstream gates are blocked; retain S2.

## Handoff receipt per stage
Provide files changed, exact baseline/commit and dirty ownership, failing test before fix, targeted/mapped test commands and counts, capability skips, screenshots at desktop/mobile/light/dark, real vs fixture distinctions, latency and payload measurements, exact reconciliation witnesses, unchanged jobs/artifact evidence, known issues and rollback route. Use PASS/FAIL/BLOCKED/NOT TESTED. Owner accepts or stops. Parent indexes these new docs in INDEX/CODE_MAP in integration commit; existing dirty INDEX and other shared ledgers were intentionally left alone in audit.

## Current audit results
59 study rows across 56 discovered registries, 50 returned, 9 omitted; three old packages marked running with missing PID matches; duplicate study ID in two roots; actual endpoint lacks status but Results polling assumes it; list has no periodic refresh; mirror duplication risk; mutation-capable legacy read paths. See E01-E10 for source anchors, limitations and current closeout conflicts. No implementation or test run was performed; no new solver work. The first stage should be a tightly bounded repair, not a speculative redesign.
