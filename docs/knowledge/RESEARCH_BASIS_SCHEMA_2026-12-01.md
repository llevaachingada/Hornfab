# Research basis schema (freeze 2026-12-01)

Status: **provisional contract for the literature/retrieval layer only.** It does not change
`docs/plan/01_CONTRACTS.md` (frozen), any objective/scoring contract, solver identity, or the M1
research snapshot (`SCHEMA="hornfab-research-snapshot-m1"`, `GENERATOR="research-snapshot-m1/4"`).

Authority: `docs/handoffs/RESEARCH_BASIS_ORCHESTRATOR_HANDOFF_2026-11-30.md` +
`RESEARCH_BASIS_SOURCE_RECOVERY_2026-11-30.md`; Wave A evidence in
`docs/handoffs/research_basis_2026-12-01/00_EXECUTION_LEDGER.md`.

## 0. The one rule that governs everything here

A retrieval hit is **not** evidence, **not** a reading, and **not** an authorization. Every record
below separates four independent questions: does the work exist and what is it (`sources.yaml`);
what does the project currently assert about it (`claims/`); does it apply to this horn
(`research_routes.yaml`, `vocabulary.yaml`); and was anybody actually authorized to act on it
(nothing in this layer grants that). Scientific literature may justify a test. It never authorizes
a campaign, a gate, a weight or a GPU solve.

## 1. Four layers, each canonical exactly once

| Layer | Canonical file | Owns |
|---|---|---|
| Work record | `docs/knowledge/sources.yaml` (extend; keep `SRC-KEELE-US4308932A` verbatim) | bibliographic identity, manifestations, access, correction/supersession edges |
| Claim | `docs/knowledge/claims/KH-*.md` front matter (extend the existing shape; KH-001 is the model) | one falsifiable scoped proposition + its evidence edges |
| Concept / route / metric | `docs/knowledge/{vocabulary,research_routes,metrics}.yaml` | preferred labels, aliases, forbidden equivalences, applicability, code anchors |
| Evidence reference | **not duplicated here** — existing M1 snapshot rows and immutable local artifacts | run identity, score identity, mesh/solve/source conditions |

Deliberately *not* created: a second bibliography, a second claim store, a prose duplicate of
`SCORING_REFERENCE.md`, and any index of `runs/`.

## 2. `sources.yaml` — work record

The file stays a **top-level list** of work records (append-only in practice). `SRC-KEELE-US4308932A`
keeps its exact keys and values.

Required per record: `id`, `type`, `title`, `year`, `access_status`, `identity`.
`identity` carries the resolvable identifiers, any of: `doi`, `patent_publication`, `patent_kind`,
`patent_family`, `aes_elibrary_id`, `standard_designation`, `landing_url`, `canonical_url`,
`authors`, `venue`, `edition`.
Optional: `aliases`, `manifestations` (list of `{form, url, content_sha256?, observed_on}`),
`supersedes` / `superseded_by`, `corrections` (list), `dossier_refs` (repo-relative `path#anchor`),
`access_observations` (list of `{level, on, note}`), `rights`, `what_source_actually_establishes`,
`what_it_does_not_establish`, `verified_on`.

Access levels are a closed vocabulary, ordered and non-promotable by title or download success:
`metadata_only < abstract_seen < excerpt_seen < full_text_available < relevant_sections_read <
full_text_read`. `full_text_read` additionally requires `proof` (a locator into a local file with a
content hash, or an explicit owner-supplied path).

One availability value is accepted alongside the read levels and is **not** a read level:
`public_document_available` means "the work's text is publicly reachable", never "we read it". It
exists so that "a public copy exists" cannot be silently promoted into a read claim.

Rights vocabulary: `public_domain`, `open_license`, `private_authorized`, `public_document`,
`unknown`, `restricted`. `public_document` means "publicly reachable" and asserts nothing about
redistribution; default is `unknown` and unknown is **not** redistributable.

`id` format: `SRC-<AUTHOR-OR-ORG>-<IDENT>` in uppercase ASCII, digits allowed, hyphen-separated
(`SRC-KEELE-US4308932A`, `SRC-MORGANS-S1108100790298`, `SRC-AES-22265`). Once assigned, an `id`
is never reused and never renamed; corrections go in `corrections`.

## 3. `claims/KH-*.md` — claim

Front matter extends the KH-001 shape; all keys are additive and a missing key means `unknown`:

```yaml
id: KH-0NN
short_title: <one line>
status: unreviewed | supported_with_scope | disputed | refuted | insufficient | legacy_prose
kind: physical_principle | heuristic | implementation_behavior | empirical_result | design_preference | hypothesis
statement: <one falsifiable sentence>
scope: {families: [...], sources: [...], mounting: [...], band_hz: [lo, hi], units: ..., conditions: [...]}
does_not_apply_when: {families: [...], contexts: [...]}
evidence:
  - {relation: supports|contradicts|qualifies, ref: "<id or repo path>", locator: "...", note: "..."}
review: {by: inherited|parent, on: YYYY-MM-DD, level: not_independently_checked|checked}
code_anchors: [{path: ..., symbol: ...}]
supersedes: []
```

`statement` is optional for `status: legacy_prose` records (KH-002, KH-003 are prose dossiers and are
indexed as such, not silently promoted).

## 4. `vocabulary.yaml` — concepts

Top-level mapping `concepts: [{id, label, aliases, broader, narrower, related, forbidden_equivalences,
tags, code_anchors, provenance}]`.
`tags` are typed: `construction`, `geometry_feature`, `physical_mechanism`, `acoustic_behavior`,
`source`, `mounting`, `measurement`, `design_intent`, `solver`, `optimizer`.
`provenance`: `exact_published` | `derived` | `approximate` | `original_hypothesis`.
A vendor's coined term is an alias of a concept, never a scientific synonym: that is exactly what
`forbidden_equivalences` records.

## 5. `metrics.yaml` — metric identity (linkage only)

Top-level mapping `metrics: [{symbol, label, code: {path, symbol}, objective_versions, role,
inputs, band_hz, units, failure_mode, doc_anchor, source_ids, forbidden_equivalences}]`.
`role` ∈ `weighted_objective_term | diagnostic_reported | gate | policy`. Values, defaults,
tolerances and weights live in code and in `SCORING_REFERENCE.md`; this file must never restate
them, so it cannot drift into a second objective contract.

## 6. `research_routes.yaml` — applicability

Top-level `routes: [{id, question, triggers: {terms, families, metrics, symptoms}, required_evidence,
required_source_ids, contrary_source_ids, historical_source_ids, code_anchors,
forbidden_equivalences, next_step, authorization: "none"}]`.
A route with no local anchor is an explicit `coverage: uncovered` row, never an omission.

## 7. Retrieval module

`hornlab_search/research/literature.py`, pure stdlib (`sqlite3`, `hashlib`, `json`, `pathlib`),
imported by nothing in the solver/mesher/GPU path. CLI is a **nested** subcommand added to the
existing parser, so `python -m hornlab_search.research build …` stays byte-identical:

```
literature build   [--root .] [--source-mode worktree|head] [--include GLOB ...] [--out PATH]
literature query   TEXT [--route ID] [--family KIND] [--metric SYM] [--limit N] [--json]
literature doctor  [--strict]
literature coverage
literature resolve-source ID
```

Corpus: `docs/knowledge/**` + `docs/research/**` (Markdown and the layer's own YAML). `docs/evidence/**`
and `runs/**` are **excluded** — they are M1's evidence surface, and including them is what made the
measured baseline return 8 650 lines for one metric name.

Index: `cache/research_index/<commit12>_<manifest8>.sqlite` (`/cache/` is git-ignored), written to
`.tmp` then `os.replace`, with a sibling `manifest.json` written last as the completeness marker.
FTS5 `unicode61` for prose; a separate `codes` table (normalized `[a-z0-9]`) for exact identifiers,
because FTS5 **errors** on unquoted `10.17743/jaes.2022.0265` and on `s11081-007-9029-8`.

`source_mode` is recorded in every manifest and every query result. `worktree` is the default because
this checkout is dirty; it is never described as a committed, reproducible index.

Query output buckets results into `required`, `recommended`, `contrary`, `historical`, `missing` and
never lets a similarity score bury a mandatory contrary item. Ties break deterministically.

## 8. Non-goals for this milestone

Semantic/embedding retrieval (only after a held-out lexical deficit is measured), a GUI, a web
crawler, a network call inside build or query, M1 schema changes, literature→M1 join authoring,
and any change to `objective/versions.py`, `01_CONTRACTS.md`, `SCORING_REFERENCE.md`, active GPU
campaigns or frozen geometry digests.
