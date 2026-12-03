---
name: hornlab-research-routing
description: Route a scientific HornFab question to canonical concept/source IDs, local claims, routes, family cards and actual evidence before answering. Use for source recovery, disputed claims, taxonomy/vocabulary, family or metric applicability, and any decision where the literature scope changes the answer. Routine mechanical edits, config plumbing, spelling and test-only changes skip it.
---

# Research routing

Turn a vague scientific question into a traced, bounded grounding record. The
retrieval library (`docs/knowledge/{vocabulary,research_routes,sources,metrics}.yaml`,
`docs/knowledge/claims/KH-*.md`) is an advisory index, not evidence and not authority.
Treat `rg` over the real files as the primary pass and the index as a cross-check:
the blind benchmark measured exact-route recall@5 **7/51 for retrieval vs 27/51 for
`rg`**, and required-source recall **13/16** (below 0.90). Do not build or rebuild a
shared index to fix that; report the gap.

## 1. Frame the question

Write down, before searching: family/typology, physical mechanism, source model
(ideal source vs driver-informed), mounting (freestanding / baffle / enclosure),
band of interest, metric or quantity, the goal, and the decision that changes if the
answer is different. Add the code anchor you expect to touch. If any of these is
unknown, say which one is unknown instead of guessing a route.

## 2. Canonical IDs — targeted lookup only

```powershell
rg -n "id: |aliases:" docs\knowledge\vocabulary.yaml | Select-String -Pattern "<term>"
rg -n "<term>" docs\knowledge\research_routes.yaml
rg -n "<term>" docs/knowledge/claims -g "KH-*.md" -l
```

Read the matched block, not the file. Use the canonical concept `id` (plus recorded
aliases) and its `forbidden_equivalences` — those are the collapses you must not
repeat. A vendor's coined name is an alias, not a scientific synonym.

## 3. Retrieval packet (cross-check, never the answer)

```powershell
.venv\Scripts\python.exe -m hornlab_search.research literature query "<question>" --route <route_id> --limit 5
.venv\Scripts\python.exe -m hornlab_search.research literature query "<question>" --route <route_id> --limit 5 --json --require-ready
.venv\Scripts\python.exe -m hornlab_search.research literature doctor
```

Verified flags only: `--root --db --limit --route --family --metric --json
--allow-stale --require-ready`. Route IDs live in `docs/knowledge/research_routes.yaml`
(18 routes). Pass `--route`/`--family`/`--metric` only when you already know the ID from
step 2, and never invent one. `--require-ready` exits **4** when the packet is not
certifiable (stale index, missing required source, unverified bridge edge, warning);
`--allow-stale` exits 0 while still printing the STALE line.

If the index is missing or stale, or `query` exits nonzero, stop using it and fall back
to `rg` over `docs/knowledge/claims/`, `docs/knowledge/typologies/`,
`docs/knowledge/FAMILY_LAWS.md`, `docs/evidence/CATALOG.md` and the handoff named by
`docs/START_HERE.md`. Do **not** run `literature build` or create a shared index without
the owner. A verified 2026-12-02 run returned exit 0 with `readiness: NOT CERTIFIABLE`
and a "built from the WORKING TREE" warning: a packet is a frozen snapshot, not corpus truth.

## 4. Independent verification pass

For every packet hit that matters, open the real artifact and read the section:
exact `KH-*` claim, exact `SRC-*` record with `access` level and `rights`, the family
card/contract, the dossier heading, the evidence folder README, or the code symbol.
Cite `file:line` or a source locator. Packet rows marked `metadata_only` /
`abstract_seen` were not read — do not promote them to findings. Check
`forbidden_equivalences`, `does NOT establish`, and correction headers first; they
carry the known traps.

Actively look for contrary evidence: the packet's `Contrary / limiting evidence`
block, `docs/knowledge/claims/` counter-claims, superseding handoffs. A route marked
`coverage: uncovered` is an explicit gap, not proof of absence.

## 5. Grounding record (short, in the task result)

Return, compactly: route/concept IDs used; `file:line` or source locators actually
read; supporting findings; contrary/limiting findings; applicability and uncertainty
(measured / derived / inferred, access level); the code anchor; and the permitted
next action (read-only, design change, or needs owner authorization). Existing evidence
answers routine questions — external research is for material unresolved gaps only, and
only when the task authorizes it.

## 6. Boundaries

Retrieval never authorizes a solve, campaign, gate, weight, geometry or config change.
Design-intelligence work (docs/plan/HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md)
uses its own literal five-source union procedure
(`docs/plan/design_intelligence_2026-12-02/03_AGENT_A_BRIEF.md`,
`02_SCIENCE_RULEBOOK.md`): CPU-only, no network, and no alternate scoring or routing
added here. For new-typology or new-objective work hand off to
`hornlab-typology-research`; for applicability questions use
`hornlab-acoustic-grounding`.
