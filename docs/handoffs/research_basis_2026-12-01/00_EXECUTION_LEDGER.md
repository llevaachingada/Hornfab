# Research basis / source recovery / retrieval — execution ledger

Owner directive: 2026-12-01. Specification: `docs/handoffs/RESEARCH_BASIS_ORCHESTRATOR_HANDOFF_2026-11-30.md`
+ companion `RESEARCH_BASIS_SOURCE_RECOVERY_2026-11-30.md`.

Kickoff facts recorded by the parent integrator (verify before editing):

- HEAD `0299934372cb75dc1d2f0e21d2d366e12f652573`, branch state dirty with **230** modified/untracked
  paths from concurrent lanes. Git mutations: none by this work package (parent is sole integrator and
  no commit/push is authorized).
- No GPU lock file, zero `julia` processes, no active solve observed at kickoff. This work package is
  CPU-only, read-only against runs, and never touches the solver, mesher, GPU or queue.
- `.venv` Python 3.12.10, SQLite 3.49.1, **FTS5 available** (proved, not assumed).
- `/cache/` and `/runs/` are git-ignored (`gitignore` lines 4-5); `/reference/` is ignored root-only.
- Nothing in `hornlab_search/`, `tools/` or `tests/` reads `docs/knowledge/sources.yaml` or
  `docs/knowledge/claims/*.md`, so extending them is additive with no code contract at stake.

## Ownership map (this work package)

| Area | Paths | Owner |
|---|---|---|
| Literature work registry | `docs/knowledge/sources.yaml` (extend, keep `SRC-KEELE-US4308932A` verbatim) | parent |
| Concepts / routes / metric metadata | `docs/knowledge/{vocabulary,research_routes,metrics}.yaml` (new) | parent |
| Structured claims | `docs/knowledge/claims/KH-*.md` front matter (new files; `KH-001..003` preserved untouched) | parent |
| Retrieval module | `hornlab_search/research/literature.py` (new), `hornlab_search/research/build.py` (subcommand add only) | parent |
| Tests | `tests/test_research_literature.py` (new), `tests/agent_bench/*` (additive only) | parent |
| Skills | `.claude/skills/{hornlab-acoustic-grounding,hornlab-find}/SKILL.md` (additive), `tools/agent/ping_agents.py` (derive inventory) | parent + fixer |
| Navigation | `docs/knowledge/README.md`, `docs/INDEX.md`, `docs/CODE_MAP.md`, `docs/TOOLS.md` (small additive lines) | parent |

**Correction (2026-12-01, after A4 review P0-1):** an earlier draft of this table named a new
`docs/knowledge/claims.yaml`. That would have been a second claim store and is struck. Claims are
`docs/knowledge/claims/KH-*.md` front matter only; `KH-002`/`KH-003` are legacy prose and are
indexed as `status: legacy_prose` rather than rewritten.

Concurrent lanes own `docs/knowledge/typologies/*` (dirty), `docs/knowledge/SCORING_REFERENCE.md` (dirty),
`hornlab_search/gui/*`, `hornlab_search/bo/*`, `hornlab_search/studies/*`. This package does not edit them.

## Frozen non-goals

No production scoring/gate/objective change, no `objective/versions.py` change, no `01_CONTRACTS.md`
change, no GPU/queue/solve, no worktrees, no network fetch during build or query, no vector DB /
embedding model / agent framework / GUI, no bulk moves or deletions, no claim promotion without a
located original passage, no silent rewrite of M1 snapshot schema/ranks/provenance.

## Task table

| ID | Wave | Task | Depends on | Status |
|---|---|---|---|---|
| A1 | A | Source recovery: local-corpus source inventory + identifier dedupe (read-only) | — | **DONE** |
| A2 | A | Acoustic knowledge mapping: family/knob/metric/brief routes + false equivalences (read-only) | — | **DONE** |
| A3 | A | Retrieval architecture recon + baseline retrieval measurement (read-only) | — | **DONE** |
| A4 | A | Independent adversarial review of A1-A3 before interface freeze | A1-A3 | **DONE — safe with P0/P1 fixes; all P0s fixed** |
| B1 | B | Freeze contract note; literature registry YAML | A4 | **DONE** |
| B2 | B | Vocabulary + routes + metric metadata + claims | A4 | **DONE** |
| B3 | B | `literature.py` build/query/doctor/coverage/resolve + tests | A4 | **DONE** |
| C1 | C | Skill + entrypoint integration, `ping_agents` inventory derivation | B* | **DONE** |
| C2 | C | Benchmark extension + retrieval measurement | B* | **DONE** |
| C3 | C | Focused CPU validation, doc updates, final report | C1, C2 | **DONE** |

## Wave A results

Recorded as they land. Every claim of "found" carries `path:line`; every "not found" carries the query used.

### A1 source recovery — DONE (read-only, no writes, no network)

Register §1 corrected by a wider search (this is the first concrete finding):

| register claimed | actual | evidence |
|---|---|---|
| AES `id=20574` "0 hits" | **present** | `docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md:1150` ("Matrix analysis of horn impedance (2019)"), author/title absent |
| AES `id=22300` not mentioned | **present**, link-only, no title or claim | `docs/research/typologies/CROWE_HV_AREA_ASPECT_RESEARCH_V2_2026-11-16.md:215` |
| AES `5981` not found | **present with full attribution** (Holland/Fahy/Morfey, JAES 39(5)) | `docs/research/typologies/rx_freestanding_2026-11-28/16_SENIOR_RESEARCH_PASS_NEXT_ROUND_2026-11-30.md:14` |

Confirmed absent locally (so they are genuine recovery gaps, not search misses): Morgans thesis 2005 + mouth 2005 +
BEM-2007 (all three Adelaide handles), GP Acoustics `GB2588142A`/`US20210110808A1`/`US11626098B2`, Salford `1318281`,
Voishvillo 2023 `id=22265`, Horns Near Reflecting Boundaries `id=17969`, Hayakawa `id=4979`, `EP0301552`,
`US8094854B2`, Differentiated Wavefront `id=23204`, crossover papers `18473/20947/5282/14199`, Webster `PMC1091593`,
Wente `US1992268`/`US2037187`, BEIR `2104.08663`.

Present and better-grounded than the register assumed: `US11012773B2` and `US9924249B2` (spec text read
2026-11-25 per `sculpted_throat_2026-11-25/01_SOURCE_VERIFICATION.md:197,222,240`), `id=22841`, `id=19772`,
Sridhar `10.17743/jaes.2019.0022`, Gu/You/Shen ×3, Dong ×2, Smolen, adjoint `10.1137/15M1021131`,
Keele `US4308932A`/`US4071112A`, Geddes `US7068805`/`id=6998`, Hansen, TuRBO, four geometry-morph DOIs.

Distinct-work counts of the existing tables (for the coverage report): whitepapers 219 lines/~36 works;
BIRADIAL_CROWE 287/~11; JMLC 143/6+2 not-found; ATH_CORE 127/4; SCORING_NON_CD 137/~10;
`04_SOURCE_REGISTER.md` 53 lines/44 IDs (~40 distinct); `01_SOURCE_VERIFICATION.md` 259/~10;
ATH manifest 68/5; ATH web-recovery 35/~12; `sources.yaml` 13 lines/**1**; `SOURCES.md` 20/0 own.

Additive works the register does not list (now candidates for the registry): Danley `US4845759`/`US6411718B1`/
`US8284976B2`/`US8457341B2`, Sprinkle parent `US9386361B2`, Dong 2020 `10.1121/10.0001037`, Nizzoli & Prati 2013,
Geaves & Henwood 1996 (preprint 4208), Oclee-Brown thesis `eprints.soton.ac.uk/348798`, Dodd/Oclee-Brown
`14316/14684/17488/17487`, Behler & Makarski 2003 `12202`, Schurer `12119`, Sridhar 2016 `id=18200`,
Geddes `id=6998`, `id=21894`, Newell & Holland `10.25144/21421`, Kolbrek BEM page, horn-simulation #78,
AKABAK3 docs, MTG shootout, Sheerin conical comparison, Olive 2004 / Toole & Olive 1988,
sphericalhorns JMLC + Kugelwellen, Ath 4.8.2 UserGuide, ATH CORE/TwinRay pages, ATH 4.9 / V2026-09a builds.

Caveat recorded, not resolved: several "present" rows are `[snippet]`, `abstract`, or `404`-labelled locally.
Presence is not reading, and A1 did not establish reading.

### A3 retrieval architecture — DONE (read-only; measurements real)

M1 surface (must not break): `SCHEMA="hornfab-research-snapshot-m1"` `build.py:39`,
`GENERATOR="research-snapshot-m1/4"` `provenance.py:25`, serialisation
`sort_keys/indent=1/ensure_ascii=False/allow_nan=False` `build.py:45-46`, `snapshot_id = sha256(ident)[:16]`
over `{schema,generator,cutoff_utc,source_commit,sources}` `build.py:99-101`, `.tmp`→`replace` + `summary.json`
last `build.py:170-177`. Only external caller is `gui/data_research.py:59-60` calling `build_main(["build",...])`.
A new module + a new subparser branch at `build.py:194` are provably additive; adding an index *source* to the
M1 adapters would change `snapshot_id` and is therefore out of bounds.

M1 reads no literature: `sources.py:10-17` docstring plus `DOSE_DIR`/`HANDOFF`/`MESH_DIR`/`CANARY` constants
(`:37,574,652,711`) are evidence packets and `runs/` only. Join key, if ever needed, is
`cell["src"] = "<repo-relative path>#<pointer>"` (`provenance.py:65-69`, grammar `guide.py:43-46`) plus
`manifest.sources[].path`. Decision: do not author that join in this pass (see §Interface freeze).

Baseline retrieval, measured (whole-repo `rg -n -i`): `cd_di_std` → 87 files / **8 650 lines** / ~3.54 M tokens;
`80x50` → 1 721 files / 12 298 lines; `Keele mouth size universal` → 820 files / 2 441 lines / ~1.21 M tokens.
Bounded `docs *.md|*.yaml` route is 10-25× cheaper but still returns whole dossiers. No-match floor is 254 ms
(whole repo) / 100 ms (docs), so wall time is scan-dominated: **the target metric is precision, not latency.**

FTS5 tokenization (measured on the real awkward tokens): default `unicode61` splits `_` and `-`, and an unquoted
`MATCH` **errors** on `10.17743/jaes.2022.0265` (syntax error near ".") and on `s11081-007-9029-8`
(`no such column: 007`). Quoting fixes both but turns them into adjacency phrases. `US11012773B2` and `80x50`
survive as single tokens. Conclusion: identifiers must NOT rely on FTS; they need a normalized exact-code table.

Benchmark harness: scorer enforces only `id`+`answer_key`; `tests/test_agent_bench.py:32-40` does a **subset**
check, so an additive `answer_key.required_source_ids` is already legal with no test edit. `sample_good.json`
and `sample_bad.json` each cover only **4 of 24** cases (1, 4, 6, 14); 20 cases have no fixture answer.
Case backing measured: `repo` 23, `spec_only` 1 (case 16).

`/cache/` is git-ignored and confirmed by `git check-ignore`; it is the index home. `/runs/` is also ignored
but must not hold a rebuildable index.

Trust boundary: 7 surfaces enumerated, incl. `provenance.py:133-137` returning an ABSOLUTE path for
out-of-root files (pre-existing weak spot — the new module must not repeat it, and M1 is left alone).

### A2 acoustic mapping — DONE (read-only, code-verified)

Enumerated every family in all four dispatch lists: **27 distinct rows-kind values** across
`_base()` (11), `_added()` (12), `record_body`, `crowe_hv_area_aspect_v1` — with KIND, SCHEMA and the
actual knob key sets. Findings that changed the registry design:

- **only one family is BO-surface capable**: `directional_throat_v4_family` (`family_registry.py:57-60`,
  asserted by `tests/test_directional_throat_v5.py:86`). Coverage must not imply BO readiness.
- every rows-based adapter enforces **quarter symmetry only**; half/half_xz/full spans exist only in
  the generic grid machinery (`grid.py:109-151`). `crowe_hv_area_aspect_v1` performs **no** span check
  and is name-dispatched (`:97-98`).
- `throat_sculpt_family` (`throat_sculpt_v1`) is implemented and tested but appears in **no** dispatch
  list — a genuine orphan, recorded not fixed.
- `directional_parent_v1` takes **no knobs** (`KNOBS = ()`) and `directional_throat_v5g` accepts the v5
  set or empty (matched parent control).
- objective identity: `SUPPORTED_OBJECTIVE_VERSIONS = (1,2,3,4,5,6,7,9,10,11)` — **no 8**; `scalar_v8.py`
  is not imported by v9/v10/v11, so its LFP loading gate is inert for scored runs. The earlier draft
  of `metrics.yaml` claimed `[8,9,10,11]` and was corrected to `[8]` + an explicit
  `registration_status` note.
- `metrics/cd.py:14-28,80-99,126,196` state the band/sample minima and the cuts fallback; `V11_CD_TERM_KEYS`
  contains exactly the four weighted terms, and `cd_omega_2pi` sits outside it (report-only confirmed,
  not assumed).

### A4 independent adversarial review — DONE (`oracle`, not the implementer)

Verification of five factual claims: 4 confirmed, **1 refuted as stated** — `g_bb_h` is NOT anchored at
`_cd_backbone_v1.py:31` (that line is `BB_KEYS`, the unprefixed shape keys); the knob is
`BB_KNOB_KEYS = "g_" + key` at `cd_backbone_family.py:34`. The registry anchors were corrected to name
both layers.

| severity | finding | resolution |
|---|---|---|
| P0-1 | two canonical claim stores named (ledger said `claims.yaml`) | ledger corrected; claims are `claims/KH-*.md` only |
| P0-2 | three poisoned metric rows: `lfp` spread `[8,9,10,11]`, `symbol: load / load_near`, `soft_penalty` | all three fixed; `soft_penalty_block` (`size_penalty.py:56`), `load_near` + alias, `[8]` + inert note; `di_source` re-anchored to `types.py:175` |
| P1-1 | legacy access/rights labels fall outside the frozen vocabularies | vocabularies extended (`public_document_available`, `public_document`); legacy labels downgraded to **warnings** so doctor does not reject the canonical registry |
| P1-2 | corpus excludes `docs/evidence`, silently dropping the empirical half | `out_of_corpus_evidence` added to 7 routes; query emits an explicit warning; coverage reports it per route |
| P1-3 | four unspecified query behaviours (contrary source, empty-required, NOT-FOUND, tie-break) | all four implemented: contrary = route + claim `contradicts`/`qualifies` edges in play; empty-required ⇒ "ADVISORY, not grounding"; `found: false` + `not_found` block; explicit `_HIT_RANK` |
| P1-4 | ledger had no A2 section; task table stale | this section + status table |
| P1-5 | benchmark could grade the author against himself | protocol: pre-registry required paths only, identical corpus/budget, `required_source_ids` separate from `must_cite_any`, unanswered counted as miss, forbidden-id leak check |
| P1-6 | nested-subparser dispatch guard + dest collision | nested dest is `litcmd`; `build.py` dispatches **before** any snapshot work; covered by a test that monkeypatches `build_snapshot` to raise |

Verdict recorded: "safe with the P0/P1 fixes". All P0 and P1 items above were fixed before C3.

### B/C results — DONE

Built: `docs/knowledge/{RESEARCH_BASIS_SCHEMA_2026-12-01.md,sources.yaml,vocabulary.yaml,metrics.yaml,research_routes.yaml}`,
`docs/knowledge/claims/KH-004..KH-015`, `hornlab_search/research/literature.py`, `tests/test_research_literature.py`,
`tests/agent_bench/research_retrieval.yaml`, `tools/agent/research_retrieval_bench.py`, skill + ping edits.

Real counts at freeze: **78 work records** (53 metadata_only, 14 abstract_seen, 10 excerpt_seen, 1 legacy
availability label; **zero** `full_text_read`), **15 claims** (KH-001 legacy-verified + KH-004..015
parent-checked + KH-002/003 legacy prose), **30 concepts**, **15 metrics**, **13 routes**, **384 indexed docs**.

Retrieval measurement (`tools/agent/research_retrieval_bench.py`, 6 held-out cases, top-5, model-free):
baseline file-level recall@5 **0/6**, treatment **6/6**; required registry ids **3/3**; forbidden-id
leaks **0**; context bytes 2 051 876 → 42 995 (**~48×** less to read). Caveat is printed by the tool:
small sample, author-chosen keys — a directional precision/regression check, not population reliability.

Final report with the full validation log and the remaining blocker list:
[`01_IMPLEMENTATION_REPORT.md`](01_IMPLEMENTATION_REPORT.md).

Published counts (verified, not estimated): 78 work records / 15 claims / 30 concepts / 15 metrics /
13 routes / 384 indexed docs; `doctor` ok with 0 errors and 3 preserved-legacy warnings; 94 tests pass
across `test_research_literature`, `test_agent_bench`, `test_research_snapshot`,
`test_gui_research_snapshot`.

