# 04 - Agent B brief: experimental memory and geometry intelligence

## Paste this prompt to start Agent B

```text
You are Agent B of the HornFab Design Intelligence lane, working in the canonical checkout
C:/Users/hunte/Hrns/hornlab-search (no worktree, no git commands that change anything).
Read, in this order and no more: AGENTS.md; docs/plan/design_intelligence_2026-12-02/README.md;
01_ARCHITECTURE_AND_CONTRACTS.md sections 1-8; 02_SCIENCE_RULEBOOK.md sections 4-8; this brief
(04_AGENT_B_BRIEF.md); the ADR docs/plan/HORN_EXPLORER_ADR_2026-12-01.md sections 10-11; and
docs/evidence/termination_overlay_2026-11-20/README.md (the mandatory negative control).
You own ONLY: hornlab_search/design_intelligence/{lineage,descriptors,operators,precedents,census,index_build}.py,
tests/test_di_lineage.py, tests/test_di_operators.py, tests/test_di_precedents.py, tests/test_di_census.py,
tests/data/di/lineage/**, and census outputs under docs/evidence/design_intelligence_<date>/census/.
Before writing anything new, inventory the existing S7/S8 and geometry tools named in this brief and reuse them.
Never import from tools/ in package code; read their outputs or ask the parent to extract a pure helper.
CPU only. Never write to runs/ except the companion index through index_build.build (atomic, locked).
Never treat a mirror, a fidelity pair, a search descendant or consecutive optimiser samples as a causal pair.
Keep negative, failed and inconclusive experiments. Never invent a knob role, config key or knob name.
Interpreter: .venv\Scripts\python.exe with the AGENTS thread caps. Never skip a test or widen a tolerance.
Stop and report after step 3, and again at the end, with real pytest output pasted.
Decisions already taken by the parent: <paste D-01..D-13 and the V-10/V-11 call sequence from RUNLOG>.
```

## Mission

Give the Explorer a memory of what was tried: who descends from whom, which pairs of solved horns isolate a change,
what each change did, and how much genuinely compatible paired data exists for any future model. Provide the
geometry side of recommendations: which registered operators exist for a horn, how much they actually move its
wall at its own point, and how far they can legally move.

## Code to reuse (inventory first; write the inventory into your step 3 report)

| Need | Reuse | Notes |
|---|---|---|
| forward lineage | `explorer/launchpad.py::lineage` | invert it in the index; keep `setup_changed` |
| run tiers, occurrences | snapshot rows (`run`, `tier`, `method`, `dup_of`, `dup_keys`, `physical_id_conflict`, `study_links`) | never re-scan `runs/` for what the snapshot has |
| warm-start sources | `run.json` `warm_start` record written by `search/cma.py` and `cma_me.py` (`search/warmstart.py`) | parse only recorded fields |
| identity | `dataset/identity_v2.py` | no new identity formula |
| unit coordinates of a run | the run's `config.yaml` bounds through `config.load_config` + `design.space.DesignSpace.from_config` | parent's V-10 call sequence |
| canonical record and descriptors | `geometry/record.py::record_for_design`, `descriptors`; `geometry/sensitivity.py::shared_descriptors` | versions `record-v2.0`, `desc-v1.0` |
| geometric authority | `geometry/sensitivity.py::jacobian`, `feasible_steps`, constants `INACTIVE_MM`, `WEAK_MM` | geometric, not acoustic |
| cross-family seed | `geometry/translate.py::match_descriptors` (`require_inside=True` default) | `ok=True` does not mean the target was reached; report residual |
| record edits | `geometry/edits.py` (`vertical_timing`, `vertical_beak`, `termination_split`, `section_steering`, `diagonal_pull`, `validity`) | preview-only route |
| knob catalog | `explorer/launchpad.py::_catalog`, `design/params`, `gui/static/param-catalog.v1.json` | role from label or summary only |
| S8 descriptors and cards | `tools/analysis/geometry_descriptors.py`, `geometry_effects.py`, `hypothesis_cards.py` | read their docs and outputs; do not import |
| S7 validation | `tools/analysis/surrogate_validation.py` | its row format is the DI6 export target |
| directional ledger | `tools/analysis/dt_campaign_ledger.py` outputs in `docs/evidence/directional_campaign_2026-11-30/` | P1 manifest source |
| outcomes | `search/outcomes.py::classify` categories | failed and refused arms keep their category |

## Steps

### Step 1 - `lineage.py`

Edge extraction from these sources, each edge `{src, dst, relationship, evidence: {source, path, field}, compat}`:

| Source | Relationship | Rule |
|---|---|---|
| snapshot `dup_of` / `dup_keys` | `same_physical_response` | mirror; never a sample |
| snapshot response-variant groups (`physical_id_conflict`) | `response_variant` | record solver SHA if present |
| same `design_hash` at tiers screen and verify | `fidelity_pair` | keep both tiers' keys |
| `run.json.config_path` under `examples/explorer/` with a valid sidecar | `search_descendant` | parent key from sidecar; `setup_changed` from bytes |
| `run.json.warm_start` sources | `warm_start_descendant` | run-to-run edge with source design hashes |
| snapshot `study_links` | `study_member` | study id only |
| reviewed experiment manifests (step 4) | `controlled_arm` | arm role and control identity required |
| S8 card outputs (if any exist) | `hybrid_child` | two parents |

`history(snap, root, obs_ref, index) -> di-history-v1` (01 section 4.7). Missing index -> forward lineage from
`launchpad.lineage` only, `index.status = "missing"` with the build command.

Tests (`tests/test_di_lineage.py`), each a small fixture repo: screen and verify of the same hash are a
`fidelity_pair` and never a precedent; a mirror is never counted twice; same physical id with different bytes is a
`response_variant`; an edited setup file sets `setup_changed`; a sidecar whose parent is missing from the generation
is kept with `parent_in_snapshot = false`; a warm-start run from another brief is recorded but flagged `compat.brief
= false`; a failed arm keeps its outcome category.

### Step 2 - `descriptors.py` and `operators.py`

1. `descriptors_for(design, cfg) -> dict`: `record_for_design` then `record.descriptors` and
   `sensitivity.shared_descriptors`; returns absolute mm and degrees plus versions; `RecordRefusal` -> `{"status":
   "refused", "code": ...}`. Cache key: `(design_hash, generator code identity, SAMPLER_VERSION, DESCRIPTOR_VERSION)`.
   Generator code identity = sha256 of the generator module file bytes resolved for that family (record how you
   resolve it).
2. `KNOB_ROLES` table per 02 section 4: build it from the catalog and generator docstrings for every family that
   has archived rows. Write `tests/data/di/lineage/knob_roles_review.md` listing each assignment with the exact text
   that justified it. Unknown stays `unknown`.
3. `operators_for(snap, root, obs_ref, roles) -> list[dict]`: for the horn's own run config:
   - knob operators: every searched knob whose role is in `roles` (or all knobs when `roles` is empty), with parent
     value, unit, hard limits from `_catalog`, the run's source span, authority (step 2.4) and feasibility
     (`feasible_steps`), route `exact_parent_refine` when the Launchpad's seed gate passes for the parent, else
     `not_supported` with its plain reason;
   - record-edit operators only for hosts where `record_for_design` succeeds, route `changed_child_preview_only`,
     with the note "termination-overlay negative control: outer shell and source patch not preserved";
   - doses per the 02 section 4 dose rule.
4. `authority(snap, root, obs_ref, operator_id)`: column RMS from `jacobian` at the parent's unit point; statuses per
   02 section 4. Expensive: compute in `index_build` for pilot horns and precedent families; the GET path reads the
   cached value or returns `not_computed`.
5. Tests (`tests/test_di_operators.py`): an inert knob (zero column) is `inactive`; a refused record gives `refused`
   with the code; a knob absent from the run's search space is not offered; doses lie inside feasible steps and hard
   limits; role `unknown` knobs are never returned for a mechanism role request; the zero-dose child equals the parent
   params exactly.

### Step 3 - checkpoint

Report the reuse inventory, the V-10/V-11 timings on your fixtures, edge counts on the fixture repo, and the knob
role review file. Wait for the parent.

### Step 4 - `precedents.py` and P1 manifest adapters

1. P1 adapters, one function per manifest kind, each returning arms `{experiment_id, role, key or design_hash, run,
   setup identity}` and refusing a manifest without explicit control identity: directional campaign ledger, HF16K WP3
   arms (from the handoff results table's run identities), termination-overlay controls (negative), CD backbone
   neutral controls, ATH native-transfer negative example. Each adapter has a fixture test using a trimmed copy of the
   real manifest in `tests/data/di/lineage/`.
2. P2 mining (in `index_build`, not on GET): per run tier, unit coordinates of every complete design; pairs where
   the dominant knob moved >= 0.02 and every other <= 0.1 x that; both outcomes complete (`outcomes.classify`
   `complete_score` or `measured_gate`); same brief sha, grid id and `conv_key`. Keep at most 50 pairs per
   (run, knob) by dominance ratio. Expect most P2 pairs from sweeps and banks, few from CMA (random multi-knob
   steps); report this.
3. P3 neighbours: same family, `conv_key` and grid; nearest by shared-descriptor distance (z-scored per descriptor
   over the family cohort); return at most 10 with distances. P4 analogies: across families by shared descriptors
   only, labelled `cross_family_analogy`, with `match_descriptors` residual when computed (optional in DI2).
4. Outcome per pair per 02 section 5 (direction with resolution floors), computed from stored curves only.
5. `precedents_for(...)` returns 01 section 4.5 including `excluded` reasons and `counts`; `summary_for(...)` returns
   the compact counts used by recommendations.
6. Tests (`tests/test_di_precedents.py`): mirrors, fidelity pairs and descendants never appear as P1-P4; a two-knob
   pair fails dominance; a pair across `conv_key` is excluded with a reason; negative and inconclusive pairs are kept
   and counted; a manifest without control identity is refused; outcome direction uses the floors exactly.

### Step 5 - `index_build.py`

Atomic, locked, incremental builder per 01 section 7, including `MANIFEST.json` with input digests, code identity,
counts, wall time and peak RSS. CLI wiring is the parent's `__main__.py`, which calls `index_build.build`. Tests: a
second concurrent build is refused; a failed build leaves the previous generation directory untouched; a rebuild with
unchanged inputs produces an identical manifest except timestamps; `load()` refuses a manifest whose generation does
not match.

### Step 6 - `census.py` and the dataset census

`census(snap, root, index) -> di-census-v1` with the funnel L0-L6 and breakdowns of 02 section 7. Run it on the real
pinned generation after the parent's index build. Write `census.json` and `census.md` under the evidence folder
`census/`. The markdown states plainly whether the DI6 planning thresholds are met for any cohort or operator role,
and lists the largest exclusion reasons. Tests on the fixture repo assert every level's count by hand.

### Step 7 - final report

Files, test output, census headline numbers (L0, L1, L2, L5 by relationship, L6), index build time and RSS, and open
cases.

## Acceptance for Agent B (gate G2 contributions)

- No false pairs: the spec's DI2 list (same-hash screen/verify, mirror, different bytes, edited brief or sidecar,
  missing parent, negative and failed arms) is covered by tests.
- Census has explicit denominators at every level and per-family tables; zero is reported as zero, not omitted.
- Operators never offer an unregistered change; record edits are preview-only; authority is geometric and labelled so.
- Index build is explicit, atomic, locked and never triggered by HTTP.
- No existing file changed.
