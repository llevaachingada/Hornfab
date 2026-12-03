---
name: hornlab-archive-selection
description: Select or rank an archived HornFab run/response without breaking score identity — universal scoring, saved-response band support, identity/content digests, Explorer generation pin, CMA-ME quality-diversity, and exact_complete replay. Use when picking winners, comparing cohorts or exporting archival rankings. Never rank across incompatible objective/fidelity/source/band, never fill synthetic zeros, never present DI plans as implemented.
---

# Archive selection

An archive row is a stored observation plus an identity. Ranking is legal only when both
match. Decide the comparison before you sort.

## 1. Score identity first

`docs/knowledge/SCORING_REFERENCE.md` §1 "Identity rules" is the controlling summary:

- `score_id` hashes `metric_id` + score-code version + objective version + weights + objective
  block + brief hash/name (`hornlab_search/objective/replay.py:570-579`). Different block,
  weights, target or brief = different identity = no comparison.
- v10/v11 add a named identity (`objective_v10_ripple_region`, `objective_v11_cd_matrix`) and a
  sha256 of the normalised objective block; the v11 block includes the whole `cd` mapping, so any
  CD tolerance/weight change is a new identity.
- The envelope policy is hashed too (`hornlab_search/config.py:292-303`); a changed envelope is a changed brief.
- Never rank J across objective versions. Never rank raw and canonical J against each other.
- Only `exact_complete` replay rows may rank; `partial_unsupported` may be shown for diagnosis,
  never sorted beside complete rows (`hornlab_search/objective/replay.py:18-30`, `:492-499`;
  `STATUS_PARTIAL_UNSUPPORTED` at `:90`).

Before any leaderboard, print the identity tuple for both sides of the comparison.

## 2. Saved-response support

- `hornlab_search/explorer/query.py::band_support` reports `ok` / `insufficient_support` /
  `invalid` for the requested band on the stored grid: too few stored bins, missing band
  endpoint, or an unsupported log-frequency interval. An unsupported band is a refusal, not a
  zero and not a low score.
- `archive.py::_CURVES` stores only `freqs_hz, bw_h_deg, bw_v_deg, di_db`. Width-only arrays
  cannot reconstruct angular fields or E_shape — read the selected `response.npz` through the
  existing reader and hash the payload when the claim needs more than curves.
- Identity/content digests: snapshot-level `curves_sha256` is verified when present; a generation
  without it loads but `curves_verified` is `None` (legacy/unverified). Same path + same size +
  same mtime is not proof of the same bytes.

## 3. Explorer generation pin

`docs/plan/HORN_EXPLORER_ADR_2026-12-01.md` (sections 10-11) owns the snapshot contract:
`runs/explorer/snapshot-<generation>.json.gz` published atomically, ranking exhaustive over all
eligible rows of **the pinned generation**, `query.load_snapshot(root, generation=...)` raising
`QueryError` on an unknown/tampered generation. A changed `metrics.json` at the same path changes
generation/content identity. Quote the generation token (e.g. the live one recorded in
`docs/handoffs/universal_scoring_2026-12-02/08_PILOT_RESULTS.md`) with every ranking; never
compare rows from two generations as one list.

## 4. Universal scoring and cohorts

The current authority chain is `docs/handoffs/universal_scoring_2026-12-02/`:
`06_ORCHESTRATOR_ADJUDICATION.md` (decisions), `07_SENIOR_HARDENING_AND_PILOT_PROTOCOL.md`
(replay/admission rules), `08_PILOT_RESULTS.md` (measured, include its open decisions).
Key limits from that adjudication: canonical J covers a minority of occurrences (only OSSE and
FREEFORM); 2 m and 10 m cohorts are distinct; folds exist; snapshot identity is escapable.
Therefore: preserve historical results and score IDs, allow independent per-cohort matching, and
never select on J alone or treat a snapshot as proof of radiation identity.

## 5. CMA-ME diversity

`hornlab_search/config.py:47` (`SEARCH_ALGORITHMS = ("cma", "cma_me")`) and `hornlab_search/config.py:986` define the
quality-diversity mode: two descriptors and archive bin counts from `search.qd`, evaluated by
`hornlab_search/search/cma_me.py`. Archive occupancy is a diversity statement, not a quality
statement. Two elites in different cells are not causally ranked by position, and a crowded cell
is not evidence about the acoustic mechanism. Descriptors are not causality.

## 6. Replay and duplicates

- Replay with the exact registered evaluator and an explicit brief; never reuse stored J as
  replay truth (`tools/analysis/rescore_identity.py`, `docs/knowledge/SCORING_REFERENCE.md` §7).
- Duplicate occurrences of the same score/response are one observation, not independent
  confirmation. Repetition in the archive is not a causal or statistical result.

## 7. DI boundaries

Design-intelligence precedents and plans (`docs/plan/HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md`,
status PROPOSED) are distinct from archival rankings and must not be cited as delivered capability.
Never imply DI is implemented, and never let a DI precedent act as a ranking key here.

## 8. Report

Return: generation token, per-row identity tuple (version, brief, mesh, frequency origin), replay
status, band-support status, cohort and distance, and the exact artifact paths. State plainly which
comparison was refused and why. No new weights, gates or objective changes are made by this skill.
