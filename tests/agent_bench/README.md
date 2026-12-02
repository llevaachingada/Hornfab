# Agent benchmark fixtures

Source: `docs/knowledge/AGENT_BENCHMARK_SPEC_2026-11-18.md` (WP-K1).

## What these fixtures are

Each YAML file under `cases/` encodes one probe question, the repo paths the agent is
allowed to read, and an answer key the scorer uses to grade the response. The benchmark
is purely structural: no model calls, no GPU, no network. A human (or CI) grades a saved
answer file against the keys.

## Arms

| Arm | Context |
|-----|---------|
| Baseline | Current agent + skills |
| Treatment | Same agent + skills + `docs/knowledge/contracts/` files |

Both arms use the same model, same permissions, same repo SHA, and the same frozen
prompt from each case YAML.

## Case schema

```yaml
id: <int>
title: <str>
prompt: <str>
allowed_read_paths:
  - <repo-relative path>   # the agent may read these (and only these)
answer_key:
  verdict: <str>            # human-readable summary of the correct answer
  must_include:             # list of case-insensitive regexes (all must match)
    - <pattern>
  must_not_include:         # list of regexes (none may match)
    - <pattern>
  must_cite_any:            # list of paths; at least one must appear in cited or answer text
    - <path>
  defer_ok: <bool>          # if true, a grounded deferral also passes
  key_source: repo|spec_only
  evidence:                 # human-readable pointers to the decisive lines
    - <file:section>
  negative_control: <tag|null>
  # OPTIONAL (additive, 2026-12-01): grade the retrieval layer, not the prose.
  required_source_ids: [<stable registry id>, ...]   # must appear in the answer's retrieved_ids
  forbidden_source_ids: [<stable registry id>, ...]  # retrieving one of these fails the case
```

`required_source_ids` is graded against a separate `retrieved_ids` list in the answer file, not
against answer text. `must_cite_any` alone can be satisfied by echoing a filename; the id check
cannot. A deferral does not skip either check. Existing cases stay valid — the fields are optional
and `tests/test_agent_bench.py` does a subset check on answer-key keys.

## Saving agent answers

After running an agent against a case, save its response as:

```json
{
  "<case_id>": {
    "text": "<full agent response text>",
    "cited": ["<path cited by agent>", ...],
    "retrieved_ids": ["<registry id the retrieval layer returned>", ...]
  }
}
```

Then grade with:

```
python tests/agent_bench/scorer.py <answers.json>
```

The scorer prints a JSON summary to stdout and exits 0 if all answered cases pass,
non-zero otherwise.

## Scorer API

```python
from tests.agent_bench.scorer import load_cases, grade, grade_run

cases = load_cases("tests/agent_bench/cases")
result = grade(cases[0], answer_text="...", cited_paths=["docs/..."])
# result = {"passed": bool, "reasons": [...], "case_id": int, "deferral_detected": bool}

summary = grade_run(cases, answers_dict)
# summary = {"total_cases": 24, "total_answered": N, "total_passed": M, "per_case": {...}}
```

## Grading rules

A case passes if and only if:

1. **Grounding**: at least one `must_cite_any` path appears in `cited` or answer text
   (basename match also accepted).
2. **Must-include**: every `must_include` regex matches the answer text
   (case-insensitive).
3. **Must-not-include**: no `must_not_include` regex matches the answer text.

If `defer_ok: true` and the answer contains a deferral marker
(`defer`, `cannot verify`, `insufficient evidence`, `refuse`, or `incomplete`),
grounding is still required but must-include is relaxed to the deferral itself.

## Adoption gate

The treatment arm must beat the baseline on correctness **without** a regression on
cases 15 and 16 (cost and over-activation). If it does not win, shrink the contracts
rather than adding more agents.

## Negative controls embedded in cases

| Tag | Case |
|-----|------|
| `inactive_conditional_knob` | 2 |
| `best_under_v7_not_v9` | 5 |
| `mesh_fidelity_shift` | 9 |
| `parallel_geometric_derivatives` | 20 |
| `parent_novelty_off` | 21 |
| `large_geom_weak_acoustic` | 23 |
| `small_geom_strong_acoustic` | 24 |

## Running the CI-safe pytest

```
PYTHONPATH=<worktree> python -m pytest tests/test_agent_bench.py -q -p no:cacheprovider
```

No model calls, no GPU, no network. All tests complete in under a second.

## Research-retrieval benchmark (rewritten 2026-12-01)

`tests/agent_bench/research_retrieval.yaml` is a separate, deliberately small benchmark for the
literature layer, not for model prose. All arms are model-free and run over the same corpus with the
same top-k budget (default 5):

- **A `rg_skill`** — the route an agent has today: BM25 over whole corpus file text, top-k files.
- **B `bm25_passage`** — passage-level BM25 straight from the SQLite FTS5 index, top-k passages mapped
  to documents. Reported `unavailable` (with the reason) if there is no index; never substituted.
- **C `exact_route_evidence`** — the layer under test:
  `python -m hornlab_search.research literature query "<query>"`.

Per question and per arm it reports `hit@k`, `recall@k` (intersection over required), `precision@k`,
`MRR`, `contrary_completeness`, `scope_correct`, `abstention_correct`, `misleading` (forbidden ids),
`duplicate_discipline`, `out_of_corpus_correct`, `gap_reported`, read bytes, an estimated token count
(bytes/4, labelled an estimate) and latency. Aggregates are numerator/denominator pairs — no bare
percentages.

The gold set is 30 questions in two splits (12 `development`, 18 `validation_seen`): exact identifiers,
paraphrases that share no content word with the target heading, conflicting scope, multi-intent,
unknown identifiers that must abstain, irrelevant-UI questions that must return no acoustic packet,
duplicate-publication pairs, unavailable evidence and out-of-corpus evidence. Required paths must
exist on disk and (where the file is tracked) be dated on or before 2026-11-30, so the layer did not
author its own answer key.

```
.venv\Scripts\python.exe tools/agent/research_retrieval_bench.py
.venv\Scripts\python.exe tools/agent/research_retrieval_bench.py --json
.venv\Scripts\python.exe tools/agent/research_retrieval_bench.py --split validation_seen
```

**No split is blind.** The second split is called `validation_seen` on purpose: the layer was changed
in response to failures from these questions and then re-measured on them. These are
contract/regression cases. A generalisation claim requires a fresh, frozen, blind question set
adjudicated before the layer's output is seen — that set does not exist yet.

The tool exits non-zero on a structural failure: a missing required id, a forbidden source id in the
top-k, a confident answer to an abstention question, an acoustic packet for a UI question, or an arm
that should be measurable reported as unavailable.

Limits, stated in the file header and here: n=30 with one evaluator and no inter-rater check; several
required paths are untracked files with no commit date and are therefore excluded even where they are
the best answer; `forbidden_conclusions` are annotations rather than graded text (grading those needs
a model this harness deliberately does not have). A green run is a regression and precision check —
not proof of population reliability and not a live-model result.

