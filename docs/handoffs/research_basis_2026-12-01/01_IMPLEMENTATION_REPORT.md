# Research basis, source recovery and agent retrieval — implementation report

> **CORRECTION, 2026-12-01 (Phase 2).** Item 5 of "Remaining blockers" in this report is **WRONG**.
> It states that the `bb_h` → HF-coverage question is empirically unanswered and that route
> `bb_h_hf_horizontal` is `uncovered`. A local predeclared study exists —
> `docs/evidence/cd_backbone_2026-11-25/` — and the route is now `covered`. The empirical claim is
> `docs/knowledge/claims/KH-016_bb_h_hf_widening_loading_trade.md`. This report is retained as the
> dated prior state, not current guidance. See `04_PHASE2_REPORT.md` and `03_PHASE2_LEDGER.md`.
> Two other statements below were also superseded: "3 legacy warnings" (they are now reported under
> `legacy`, and `doctor(strict=True)` fails on any other unknown label) and the two-arm retrieval
> benchmark (replaced by a three-arm harness that also withdraws the held-out claim).

Date: 2026-12-01. Spec: `docs/handoffs/RESEARCH_BASIS_ORCHESTRATOR_HANDOFF_2026-11-30.md` +
`RESEARCH_BASIS_SOURCE_RECOVERY_2026-11-30.md`. Ledger and per-wave evidence:
`docs/handoffs/research_basis_2026-12-01/00_EXECUTION_LEDGER.md`.

Status: **implemented and validated on CPU.** Not committed (no git mutation authorized). No change
to production scoring, objective versions, acoustic gates, frozen contracts, geometry digests, active
campaigns or the M1 snapshot.

## 1. What now exists that did not before

| Layer | Artifact | Count |
|---|---|---|
| Work record | `docs/knowledge/sources.yaml` (extended; `SRC-KEELE-US4308932A` preserved verbatim) | **78 works** |
| Claim | `docs/knowledge/claims/KH-004..KH-015` (+ KH-001..003 untouched) | **15 claims** |
| Concept | `docs/knowledge/vocabulary.yaml` | **30 concepts**, every one with `forbidden_equivalences` |
| Route | `docs/knowledge/research_routes.yaml` | **13 routes**, 7 with out-of-corpus evidence declared |
| Metric identity | `docs/knowledge/metrics.yaml` | **15 metrics**, linkage only (no values, no weights) |
| Contract | `docs/knowledge/RESEARCH_BASIS_SCHEMA_2026-12-01.md` | freeze + the "hit ≠ evidence ≠ authorization" rule |
| Retrieval | `hornlab_search/research/literature.py` | `literature build|query|doctor|coverage|resolve-source` |
| Tests | `tests/test_research_literature.py` | 29 behavioural tests |
| Benchmark | `tests/agent_bench/research_retrieval.yaml` + `tools/agent/research_retrieval_bench.py` | 6 held-out cases, model-free two-arm |
| Integration | grounding + find skills, `.agents/skills/hornlab-find`, `ping_agents.py` inventory | 12/12 verified |

Access honesty at freeze: 53 `metadata_only`, 14 `abstract_seen`, 10 `excerpt_seen`, 1 legacy
availability label, and **zero** `full_text_read`. Nothing was promoted on the strength of a download,
a landing page or a title. Every "present locally" record carries a `path:line` to the dossier that
mentions it, and every caveat that earlier prose had attached travels with it.

## 2. Source recovery — what the register got wrong

The recovery register's own negative search was under-powered. Bounded re-search (wider paths,
`elib=` and bare-number links) corrected three claims:

| register claimed | actual | evidence |
|---|---|---|
| AES `id=20574` (Voishvillo matrix analysis) 0 hits | present, ledger mention without author/title | `docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md:1150` |
| AES `id=22300` not mentioned | present, link-only | `docs/research/typologies/CROWE_HV_AREA_ASPECT_RESEARCH_V2_2026-11-16.md:215` |
| AES `5981` not found | present with full attribution (Holland/Fahy/Morfey) | `.../16_SENIOR_RESEARCH_PASS_NEXT_ROUND_2026-11-30.md:14` |

Confirmed genuinely absent (real recovery gaps, not search misses): the three Morgans Adelaide items
(thesis 2005, mouth 2005, BEM 2007), the GP Acoustics `GB2588142A`/`US20210110808A1`/`US11626098B2`
family, Voishvillo 2023 `22265`, Horns Near Reflecting Boundaries `17969`, Hayakawa `4979`,
`EP0301552`, `US8094854B2`, `23204`, the four crossover papers, Webster `PMC1091593`, Wente
`US1992268`/`US2037187`, BEIR.

Additive works the register did not list are now in the registry, e.g. Danley `US4845759`/
`US6411718B1`/`US8284976B2`/`US8457341B2`, the Sprinkle parent `US9386361B2`, Dong 2020
`10.1121/10.0001037`, Sridhar 2016 `id=18200`, Geddes `id=6998`, Oclee-Brown thesis, the Dodd/
Oclee-Brown phase-plug series, Behler & Makarski 2002 `12202`, Schurer `12119`, and the ATH build
identities (`4.8.2`, `4.9`, `V2026-09a`) that earlier dossiers used but never named.

## 3. Acoustic mapping — what the code actually says

Enumerated from the dispatch lists, not from names: **27 distinct family kinds**. Findings that
changed the design rather than just describing it:

- exactly **one** family is BO-surface capable (`directional_throat_v4`); coverage must not imply BO
  readiness;
- every rows-based adapter is **quarter-symmetric only**; `crowe_hv_area_aspect_v1` has **no** span
  check at all (name-dispatched);
- `throat_sculpt_family` is implemented and tested but registered in **no** dispatch list — an orphan,
  recorded not silently "fixed";
- `SUPPORTED_OBJECTIVE_VERSIONS` has **no version 8**, and v9/v10/v11 do not import `scalar_v8`, so its
  LFP loading gate is **inert** for scored runs. The first draft of `metrics.yaml` claimed `[8,9,10,11]`;
  an independent review caught it and it now reads `[8]` plus an explicit "NOT REGISTERED" note.

Independent adversarial review (`oracle`, not the implementer) refuted one more mapping: `g_bb_h` is
`BB_KNOB_KEYS = "g_" + key` at `cd_backbone_family.py:34`, not the unprefixed `BB_KEYS` at
`_cd_backbone_v1.py:31`. Both layers are now named in the anchor.

## 4. Measurable improvement (the point of the exercise)

`tools/agent/research_retrieval_bench.py` — same corpus, same top-5 budget, model-free, identical key:

| | baseline (plain-text file ranking) | treatment (literature query) |
|---|---|---|
| file-level required-path recall@5 | **0 / 6** | **6 / 6** |
| required registry-id recall@5 | n/a (cannot produce ids) | **3 / 3** |
| forbidden-id leaks (patent-family trap) | 0 | **0** |
| context bytes to read | 2 051 876 | **42 995** (~48× less) |

The `rg` baseline this replaces is measured, not assumed: whole-repo `rg` for `cd_di_std` returns
**8 650 lines** across 87 files (~3.5 M tokens), and for `80x50` returns 1 721 files. Almost all of that
is `docs/evidence` JSONL — which is exactly why the literature corpus excludes `docs/evidence` and
`runs` and why each route declares that its decisive empirical evidence lives out of corpus.

Honest limits of this number: six cases, keys chosen from artifacts dated ≤ 2026-11-30 (so the layer
did not author its own answer key), and a small sample. It is a directional precision and regression
check, **not** proof of population reliability, and **not** a live-model result.

## 5. Validation actually run

```
.venv\Scripts\python.exe -m pytest tests/test_research_literature.py tests/test_agent_bench.py \
    tests/test_research_snapshot.py tests/test_gui_research_snapshot.py -q -p no:cacheprovider
→ 94 passed          (includes the M1 snapshot determinism + snapshot_id stability contract)

.venv\Scripts\python.exe docs/handoffs/repo_findability_2026-11-25/check_links.py docs/knowledge
→ checked 130 relative links; broken=0

.venv\Scripts\python.exe -m hornlab_search.research literature doctor
→ ok, 0 errors, 3 warnings (all three are preserved legacy labels: Keele's access_status label,
  KH-001's `source_verified` status and `empirical_design_heuristic` kind)

.venv\Scripts\python.exe -m hornlab_search.research literature coverage
→ family source: family_registry; 78 sources; 13 routes; 7 uncovered families; 9 metrics with no
  authored claim (structural metrics, not missing research)
```

M1 is provably untouched: `SCHEMA="hornfab-research-snapshot-m1"` and `GENERATOR="research-snapshot-m1/4"`
are asserted by a test, `build_snapshot` is monkeypatched to raise if a literature command ever reaches
it, the nested subparser uses its own `litcmd` dest, and the snapshot determinism tests pass unchanged.

## 6. Remaining blockers and source-access limits (explicit, not hidden)

1. **Six works the routes depend on are absent from this checkout** — Morgans thesis/EGO/mouth/BEM, the
   GP Acoustics family, Hayakawa, `EP0301552`/`US8094854B2`, Voishvillo 2022/2023, `17969`. These routes
   are marked `partial`/`uncovered` and say so; none of their content was reconstructed.
2. **No paywalled full text was acquired.** 53 of 78 records are `metadata_only`. Any claim needing an
   exact equation, table or weight from those works is correctly refused, not paraphrased.
3. **Seven active families have no research anchor at all**: `fav008_roll_v1`, `beak_v1`,
   `rolled_family_rect_cd_v1`, `rolled_family_rect_term_v1`, `klangfilm_lame_hv_core`,
   `canonical_record_v2`, and the orphan `throat_sculpt_v1`. Listed by `literature coverage`; none was
   invented.
4. **Nine metrics have no authored claim.** They are linked to code, role, versions and failure mode but
   not to a scoped proposition. That is a documentation gap, not a research gap.
5. ~~**The `bb_h` → HF-coverage question remains unanswered empirically.** The route is `uncovered` and
   points at the predeclared CD-backbone experiment, which is out of corpus.~~ **CORRECTED (see the
   banner at the top):** the predeclared experiment answers it locally; the route is `covered` and the
   claim is `KH-016`. This line is kept only so the mistake stays visible.
6. **Four skills still lack Codex discovery wrappers** (`.agents/skills/`): `hornlab-evidence`,
   `hornlab-gpu-job`, `hornlab-render`, `hornlab-directional-sculpt`. They were not created here because
   their descriptions belong to their owning lanes; `hornlab-find` was added because this layer changed
   its workflow.
7. **No live-model A/B was run.** Budget and tool access were not exercised; the benchmark is structural
   and model-free by design. Do not read it as a strong-model performance claim.
8. **The index is built from the working tree** (`source_mode=worktree`) because this checkout is dirty;
   every manifest and query result says so. `--source-mode head` exists for a reproducible build but was
   not used, so no committed-reproducibility claim is made.
9. **Literature → M1 join is not implemented.** The join key is defined (`path` + `#line:N` against
   `manifest.sources[].path` and `cell["src"]`), but no M1 row currently cites `docs/knowledge/**`, so
   authoring that join would have produced an empty decoration.

## 7. Next small tranche (in order)

1. Acquire the six absent P0 works through owner access or legal author manuscripts; promote each
   record's access level only with a located passage and a content hash.
2. Author claims for the seven uncovered families and the nine unanchored metrics — but only from code
   and measured evidence, not from names.
3. Run the predeclared CD-backbone experiment question for `bb_h` and record it as an empirical claim
   with its loading constraint.
4. Add the four missing Codex wrappers when their lanes next touch those skills.
5. Only if a held-out lexical deficit survives: consider the literature→M1 join, then (and not before)
   embeddings. No GUI.

**Success criterion used throughout:** an agent choosing a better-grounded engineering action, not the
count of papers or tags. The one behaviour this layer changes today is that a query cannot silently
return a whole dossier, cannot hide a contrary item behind a similarity score, and cannot present an
abstract as an equation.
