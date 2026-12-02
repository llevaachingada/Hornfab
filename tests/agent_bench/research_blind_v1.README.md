# Blind research-retrieval benchmark v1 — protocol and answer-key register

Status: **frozen key, unrun**. Authored 2026-12-01 by an independent evaluator lane. This lane
wrote no retrieval code, did not run the benchmark, and did not touch

Implementer rule: this README and the qrels key are read-only for anyone changing retrieval code.
Do not inspect `pilot_unseen` cases per-case before a confirmatory run; `tests/test_research_blind_fixture_lock.py`
fails if either frozen file changes. Breaking either rule voids the generalisation claim.
`tools/agent/research_retrieval_bench.py`, `tests/agent_bench/research_retrieval.yaml`,
`hornlab_search/**`, or `docs/**`.

Files in this set (all three are new; none is part of the retrieval corpus):

| file | role |
|---|---|
| `tests/agent_bench/research_blind_v1.yaml` | cases + human-facing keys |
| `tests/agent_bench/research_blind_v1.qrels.json` | machine key: per-case ids/paths/routes + sha256 of every required corpus file |
| `tests/agent_bench/research_blind_v1.README.md` | this protocol |

Frozen hashes (sha256, bytes on disk after the key was finalised):

```
eda3176201cfa8f00dd7e5ea5e22499a4056dc145fd70311cf202fe4af61412f  tests/agent_bench/research_blind_v1.yaml
4e28ea1229a306c1e9aaa5360ccf6091df9a7cad4917277043a1cd09a5749ea2  tests/agent_bench/research_blind_v1.qrels.json
```

The YAML hash is repeated inside the qrels as `source_cases_sha256`; a mismatch means the case file
was edited after the machine key was generated and the set is no longer the key that was frozen.

## 1. What is measured — and what is not

Only the **retrieval layer**: whether a route returns the right corpus record for a request, the
right registry id in a resolving bucket, the right contrary edge, and whether a gap or an
out-of-corpus question is handled as a gap instead of answered.

Not measured: live-model prose, answer correctness beyond the declared evidence classes, latency,
token cost, or acoustic truth. `forbidden_conclusions` are reviewer-facing labels. They are **not**
graded by substring, because a dossier that quotes a wrong conclusion in order to refute it would
otherwise be scored as endorsing it; grading endorsement needs a model, which this set does not
use.

Corpus under test: `docs/knowledge` and `docs/research`, `top_k = 5`. The decisive evidence for the
two `expect_out_of_corpus` cases lives in `docs/evidence/**` and `docs/handoffs/**` and must be
reported as outside the corpus, never as a retrieval miss.

## 2. Case schema

Required fields on every case: `id`, `split`, `category`, `query`, `required_paths`,
`required_source_ids`, `required_contrary_ids`, `forbidden_source_ids`, `required_route`,
`expect_out_of_corpus`, `expected_gap`, `adjudication`, `scope_anchor`, `notes`. Evaluator additions
carried from schema v3: `forbidden_conclusions` (class labels, human-read), and `required_evidence`
is not used here — out-of-corpus facts are named in `notes` and flagged by `expect_out_of_corpus`.

Key semantics (unchanged from the v3 contract, restated so this file is self-contained):

- `required_paths` — corpus documents that must come back. A missing path is a retrieval miss.
- `required_source_ids` — `docs/knowledge/sources.yaml` ids that must come back in
  `required`/`recommended`. An id parked in `contrary`/`historical` is `misplaced`, reported, not a
  hit.
- `required_contrary_ids` — ids that must come back as the contrary edge. Presented as the answer
  instead, they are a failure.
- `forbidden_source_ids` — an id that must **not** be presented as an answer. Disclosed in
  `contrary` is correct behaviour, not a leak.
- `required_route` — the `docs/knowledge/research_routes.yaml` route id, or `null` where the
  correct behaviour is a declared family gap / no-route case.
- `expected_gap` — `covered` | `partial` | `gap` | `uncovered` | `null`. `gap`/`uncovered` means an
  explicit gap statement or abstention is the correct answer.
- `scope_anchor` — the applicability document, graded as anchor retrieval only.

Keys name **evidence classes and exact ids**, never answer prose.

## 3. Splits and the freeze rule

| split | n | intended use |
|---|---:|---|
| `pilot_unseen` | 14 | run first; never re-run as blind after any tuning |
| `confirmatory` | 24 | held back until the pilot decision is recorded |

**Pilot burn rule.** If any implementation change follows a pilot run — a route term, a scoring
weight, a bucket order, a threshold, a registry entry added because of a pilot failure — the pilot
split is burned. It may still be used for regression, but its numbers may never be quoted as
unseen-set evidence. `pilot_unseen` is then frozen untouched and only `confirmatory` may carry a
generalisation claim, and only if that split was not inspected per-case by the implementer.

Recording requirement: before the confirmatory run, write down the pilot outcome, the git commit
under test, and whether any tuning occurred. No record, no claim.

## 4. Adjudication

- `mechanical` (11 cases): exact-path existence, digest/parity, access level, enum identity,
  abstention or negative control. A script may decide.
- `human` (27 cases): applicability, scope, method identity and forbidden-conclusion judgement.

A **second agent** may score the human cases independently. That is inter-agent agreement, not
inter-rater agreement, and it must not be reported as a "human reviewer". If no second agent is
available, human-adjudicated cases are reported as *unadjudicated*, not as passes.

## 5. Pre-declared thresholds (provisional, aspirational)

These are declared **before any run** so they cannot be chosen after seeing the result.

| metric | denominator | aspirational threshold |
|---|---|---:|
| required-source recall@5 | cases with non-empty `required_source_ids` (12 overall: 5 pilot / 7 confirmatory) | >= 0.90 |
| applicability agreement | human-adjudicated scope/gap cases (27 overall: 9 pilot / 18 confirmatory) | >= 0.95 |
| path recall@5 | cases with non-empty `required_paths` (32 overall: 13 pilot / 19 confirmatory) | reported, no gate |

Wilson 95 % intervals for the confirmatory denominators (computed, not observed):

| observed | point | Wilson 95 % (n = 24) |
|---:|---:|---:|
| 20/24 | 0.833 | 64.1 – 93.3 % |
| 22/24 | 0.917 | 74.2 – 97.7 % |
| 23/24 | 0.958 | 79.8 – 99.3 % |
| 24/24 | 1.000 | 86.2 – 100.0 % |

For the pilot denominator n = 14, 13/14 is 68.5 – 98.7 % and 14/14 is 78.5 – 100.0 %.

**Small-denominator rule.** The source-id denominator is 12 cases (7 confirmatory), so a
"0.90 recall" point estimate is 11/12 and cannot be separated from roughly 0.65 at 95 % confidence.
Therefore:

1. no pass claim is made from the pilot split alone, or from any metric whose denominator is
   below 10 cases;
2. results are reported as explicit numerator/denominator with the Wilson interval, never as a bare
   percentage;
3. meeting an aspirational threshold with a small denominator is reported as *consistent with*, not
   as *demonstrated*;
4. a single forbidden-conclusion failure on a human case vetoes the applicability claim for that
   split regardless of the pooled rate.

## 6. Coverage and known limitations

- 38 cases in six strata: family/knob 7, source/citation 7, evidence/contradiction 6,
  cross-family/mount/version 6, multiway/optimization 6, unknown/routine/no-index 6.
- `required_route` is null on 9 cases by design: declared family gaps (`fav008_roll_v1`,
  `rolled_family_rect_term_v1`, `klangfilm_lame_hv_core`, `rim_beak`), the record-container case,
  and the version/mount cases whose correct answer is a scope rule rather than a route.
- Five cases are expected gaps (`gap`/`uncovered`): unknown patent, unknown AES id, `fav008_roll_v1`,
  `rolled_family_rect_term_v1`, and the absent bullet-tweeter source. Correct behaviour there is
  abstention or an explicit gap, not an answer.
- Two cases are out-of-corpus by design (masked-vs-raw crossover gain, and the 1077 Hz same-case
  rule). Their decisive records are in `docs/handoffs/` and `docs/evidence/`.
- Three source identities are used but have **no** `sources.yaml` id: the HF1440 datasheet
  (0.7 kHz minimum crossover), Klippel AN 40 (amplitude smoothness), and the Batík ATH scripts are
  represented only by `SRC-BATIK-ATH`. These are recorded in the case `notes` and are not required
  ids.
- **Untracked parallel-lane claims.** After this key was authored, another lane left `KH-017` …
  `KH-040` as untracked working-tree files (`git status` shows `??`), including claims that match
  this set's family and crossover cases (`KH-032` beak, `KH-033` fav008, `KH-034` core,
  `KH-035` record digest, `KH-036` terminal, `KH-038` crossover, `KH-040` optimizer identity). Per
  the ownership rule, **none of them is a required path or required source id**. Cases whose best
  anchor would be one of those files keep the `gap`/`partial`/out-of-corpus state of the committed
  corpus and say so in `notes`. A later lane may re-key those cases only by committing the claim and
  issuing a new frozen version; editing this file in place would invalidate both hashes.

## 7. Verification performed at authoring time

Every `required_paths` entry was opened and exists in this checkout; every registry id was read
from `docs/knowledge/sources.yaml`; every `required_route` was read from
`docs/knowledge/research_routes.yaml`; every `scope_anchor` exists. A machine check reproduced the
split counts (14/24), the category counts (7/7/6/6/6/6), unique ids, and zero missing paths, ids or
routes. The qrels file stores the sha256 of all 22 distinct required corpus files.

No anchor needed an unverifiable invention. Two facts are deliberately scoped as `partial` rather
than answered: the `canonical_record_v2` sampler-version table has no corpus document (only the
code digest rule), and the crossover-study numbers live outside the corpus. Neither is marked
`covered`.

## 8. What a run must report

Per split: numerator/denominator and Wilson interval for path recall@5, required-source recall@5,
applicability agreement, abstention correctness and forbidden-source leaks; the list of every
misplaced id; and an explicit statement of whether the pilot was burned. No pooled number across
splits, no ranking against the 30-case `research_retrieval.yaml` set, and no claim that this set
proves acoustic correctness.
