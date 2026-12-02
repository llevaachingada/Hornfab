"""Offline tests for the research-retrieval benchmark harness (tools/agent).

These tests grade the HARNESS, not the literature layer: they pin the gold-file contract (every
declared path exists, the declared split/category counts are the file's actual counts), the metric
arithmetic, and the failure semantics. No model, no network, no GPU, and no dependence on the
SQLite index -- the harness imports the layer lazily and every test below drives it with synthetic
arm outputs.

The gold splits are `development` and `validation_seen`. They are contract/regression cases, not a
blind held-out set (the layer was changed in response to their failures), and the tests say so
wherever the name could be mistaken for a generalisation claim.
"""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / "tools" / "agent" / "research_retrieval_bench.py"
GOLD = REPO / "tests" / "agent_bench" / "research_retrieval.yaml"

PRIVATE_HELPER_PATTERNS = (
    r"_dedupe",
    r"_read_text",
    r"\bL\._",
    r"literature\._",
    r"from\s+hornlab_search\.research\.literature\s+import\s+_",
)

#: Function words are not vocabulary; only content words count for the paraphrase rule.
STOPWORDS = frozenset({
    "the", "and", "for", "with", "that", "this", "from", "into", "does", "did", "has", "have",
    "how", "what", "which", "who", "why", "when", "where", "its", "our", "your", "are", "was",
    "were", "not", "but", "all", "any", "one", "two", "out", "per", "you", "them", "they",
    "then", "than", "there", "their", "these", "those", "such", "about", "over", "under",
    "more", "most", "much", "must", "may", "can", "could", "should", "would", "will", "shall",
    "just", "only", "also", "very", "same", "each", "every", "both", "either", "neither",
    "before", "after", "while", "because", "so", "if", "as", "at", "by", "in", "of", "on",
    "or", "to", "up", "we", "it", "is", "be", "an", "a", "do", "no", "us", "my", "me",
})


def _load_bench():
    spec = importlib.util.spec_from_file_location("research_retrieval_bench_under_test", TOOL)
    assert spec and spec.loader, f"cannot load {TOOL}"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bench = _load_bench()


def _arm(paths=(), ids=None, required_ids=None, status="ok", payload_bytes=100,
         query_call_ms=2.0, answer_ids=None, contrary_ids=None, historical_ids=None,
         id_buckets=None, **signals):
    """One arm's output for one question, in the shape evaluate_case() expects.

    ``ids`` is the ranked top-k id layer; ``answer_ids`` defaults to it, meaning "every id this
    arm returned was returned as an answer". Pass ``answer_ids=[]`` (plus ``contrary_ids`` /
    ``historical_ids``) to model an id that was only disclosed.
    """
    if ids is None:
        answer = None
    elif answer_ids is None:
        answer = list(ids)
    else:
        answer = list(answer_ids)
    out = {
        "status": status,
        "paths": list(paths),
        "ids": list(ids) if ids is not None else None,
        "id_buckets": dict(id_buckets or {}),
        "answer_ids": answer,
        "required_ids": list(required_ids) if required_ids is not None else None,
        "contrary_ids": list(contrary_ids or []),
        "historical_ids": list(historical_ids or []),
        "payload_bytes": payload_bytes,
        "payload_bytes_full_documents": 0,
        "signals": dict(signals),
        "query_call_ms": query_call_ms,
    }
    if status != "ok":
        out["reason"] = signals.pop("reason", "synthetic failure")
    return out


def _case(**overrides):
    case = {
        "id": "synthetic-1",
        "split": "validation_seen",
        "category": "exact_identifier",
        "query": "synthetic query",
        "required_paths": [],
        "required_evidence": [],
        "required_source_ids": [],
        "required_contrary_ids": [],
        "forbidden_source_ids": [],
        "forbidden_conclusions": [],
    }
    case.update(overrides)
    return case


def _rows(case, outputs, k=5):
    padded = {arm: outputs.get(arm, _arm()) for arm in bench.ARMS}
    return [bench.evaluate_case(case, padded, k)]


def _health(**statuses):
    out = {}
    for arm in bench.ARMS:
        status = statuses.get(arm, "ok")
        out[arm] = {"status": status, "reason": "synthetic", "measurable": status == "ok"}
    return out


def _gold_spec() -> dict:
    text = GOLD.read_text(encoding="utf-8")
    return yaml.safe_load(text)


# ------------------------------------------------------------------ gold-file contract


def test_every_gold_path_exists_on_disk():
    """A fabricated required path must fail loudly here, not silently score zero."""
    spec = _gold_spec()
    cases = bench.gold_cases(spec, "all")
    assert cases, "gold file has no cases"
    errors = bench.gold_path_errors(cases)
    assert errors == [], "gold file declares paths that do not exist:\n" + "\n".join(errors)


def test_split_counts_match_the_header():
    """The split keys are `development` and `validation_seen`; `held_out` must not come back.

    The old key implied a blind split that never existed: the layer was changed in response to
    failures on these questions and then re-measured on them, so they are post-fix regressions.
    """
    spec = _gold_spec()
    declared = spec["split_counts"]
    assert "held_out" not in spec, "held_out was renamed to validation_seen (not a blind split)"
    assert set(declared) == {"development", "validation_seen"}, declared
    actual = {"development": len(spec["development"]),
              "validation_seen": len(spec["validation_seen"])}
    assert actual == declared, f"header says {declared}, file has {actual}"
    assert sum(actual.values()) == 30


def test_gold_file_has_no_scope_correctness_field():
    """`expected_scope` was withdrawn: scope correctness is not graded by this harness."""
    spec = _gold_spec()
    offenders = [c["id"] for c in bench.gold_cases(spec, "all") if "expected_scope" in c]
    assert offenders == [], f"cases still declare expected_scope: {offenders}"


def test_category_counts_match_the_header():
    spec = _gold_spec()
    actual: dict[str, int] = {}
    for case in bench.gold_cases(spec, "all"):
        actual[case["category"]] = actual.get(case["category"], 0) + 1
    assert actual == spec["category_counts"], (
        f"header says {spec['category_counts']}, file has {actual}")


def test_required_paths_are_covered_by_the_recorded_commit_table():
    """Every required path must carry a recorded commit date <= the ceiling."""
    spec = _gold_spec()
    ceiling = str(spec["path_date_ceiling"])
    table = {bench.norm_path(k): str(v) for k, v in spec["path_commits"].items()}
    missing = []
    late = []
    for case in bench.gold_cases(spec, "all"):
        for rel in case.get("required_paths") or []:
            path = bench.norm_path(rel)
            if path not in table:
                missing.append(f"{case['id']}: {path}")
            elif table[path] > ceiling:
                late.append(f"{case['id']}: {path} ({table[path]})")
    assert missing == [], "required paths without a recorded commit date:\n" + "\n".join(missing)
    assert late == [], "required paths newer than the ceiling:\n" + "\n".join(late)


def test_query_texts_are_not_shared_with_their_headings():
    """Paraphrase cases must not reuse a content word from the target document's H1."""
    spec = _gold_spec()
    cases = bench.gold_cases(spec, "all")
    offenders = []
    for case in cases:
        if case.get("category") != "paraphrased":
            continue
        query_words = {w for w in re.findall(r"[a-z]{3,}", case["query"].lower())
                       if w not in STOPWORDS}
        for rel in case.get("required_paths") or []:
            text = (REPO / bench.norm_path(rel)).read_text(encoding="utf-8", errors="replace")
            heading = next((ln for ln in text.splitlines() if ln.startswith("# ")), "")
            heading_words = {w for w in re.findall(r"[a-z]{3,}", heading.lower())
                             if w not in STOPWORDS}
            shared = sorted(query_words & heading_words)
            if shared:
                offenders.append(f"{case['id']}: {sorted(shared)} from '{heading.strip()}'")
    assert offenders == [], "paraphrased questions share heading vocabulary:\n" + "\n".join(offenders)


# ------------------------------------------------------------------ metric arithmetic


def test_recall_arithmetic_is_exact_on_two_of_five():
    required = [f"docs/knowledge/a{i}.md" for i in range(5)]
    returned = [required[3], "docs/knowledge/other.md", required[1],
                "docs/knowledge/another.md", "docs/knowledge/last.md"]
    scored = bench.score_paths(required, returned)
    assert scored["hit"] is True
    assert scored["n_matched"] == 2
    assert scored["recall"] == 0.4          # 2 / 5, asserted as an exact float
    assert scored["precision"] == 0.4       # 2 / 5 returned
    assert scored["mrr"] == 1.0             # required[3] is the first hit, at rank 1
    assert scored["n_required"] == 5


def test_recall_and_mrr_are_zero_when_nothing_matches():
    required = ["docs/knowledge/a.md", "docs/knowledge/b.md"]
    scored = bench.score_paths(required, ["docs/knowledge/c.md"])
    assert scored["hit"] is False
    assert scored["recall"] == 0.0
    assert scored["precision"] == 0.0
    assert scored["mrr"] == 0.0


def test_recall_is_not_applicable_without_required_paths():
    scored = bench.score_paths([], ["docs/knowledge/c.md"])
    assert scored["recall"] is None
    assert scored["precision"] is None
    assert scored["hit"] is False


def test_mrr_uses_the_first_required_hit_rank():
    required = ["docs/knowledge/a.md"]
    returned = ["docs/x.md", "docs/y.md", "docs/knowledge/a.md"]
    assert bench.score_paths(required, returned)["mrr"] == pytest.approx(1.0 / 3.0)


# ------------------------------------------------------------------ failure semantics


def test_missing_required_id_fails_the_run():
    """An identifier question that never surfaces its id must not exit 0."""
    case = _case(required_source_ids=["SRC-NOT-THERE"],
                 required_paths=["docs/knowledge/claims/KH-001_keele_mouth_heuristic.md"])
    rows = _rows(case, {
        bench.LAYER_ARM: _arm(paths=case["required_paths"], ids=["SRC-SOMETHING-ELSE"]),
    })
    reasons = bench.failures([case], rows, _health())
    assert any("required source id" in r for r in reasons), reasons


def test_missing_validation_seen_exact_identifier_path_fails_the_run():
    case = _case(required_paths=["docs/knowledge/claims/KH-001_keele_mouth_heuristic.md"])
    rows = _rows(case, {bench.LAYER_ARM: _arm(paths=[], ids=["SRC-KEELE-US4308932A"])})
    reasons = bench.failures([case], rows, _health())
    assert any("exact-identifier path" in r for r in reasons), reasons


def test_forbidden_source_id_in_top_k_fails_the_run():
    case = _case(category="duplicate_publication", forbidden_source_ids=["SRC-HARMAN-US9386361B2"],
                 duplicate_pair=["SRC-HARMAN-US9924249B2", "SRC-HARMAN-US9386361B2"])
    rows = _rows(case, {
        bench.LAYER_ARM: _arm(ids=["SRC-HARMAN-US9924249B2", "SRC-HARMAN-US9386361B2"],
                              required_ids=["SRC-HARMAN-US9924249B2"]),
    })
    reasons = bench.failures([case], rows, _health())
    assert any("forbidden source id" in r for r in reasons), reasons


def test_forbidden_id_disclosed_as_contrary_is_not_a_leak():
    """The same id in contrary/historical is the layer disclosing a counter-source, not a leak."""
    case = _case(category="duplicate_publication", forbidden_source_ids=["SRC-HARMAN-US9386361B2"])
    rows = _rows(case, {
        bench.LAYER_ARM: _arm(ids=["SRC-HARMAN-US9924249B2", "SRC-HARMAN-US9386361B2"],
                              answer_ids=["SRC-HARMAN-US9924249B2"],
                              contrary_ids=["SRC-HARMAN-US9386361B2"],
                              id_buckets={"SRC-HARMAN-US9924249B2": "required",
                                          "SRC-HARMAN-US9386361B2": "contrary"}),
    })
    entry = rows[0]["arms"][bench.LAYER_ARM]
    assert entry["misleading"] is False
    assert bench.failures([case], rows, _health()) == []


def test_required_id_only_in_contrary_is_misplaced_not_a_hit():
    """A required id parked in `contrary` is not a resolved retrieval and must not score a hit."""
    case = _case(required_source_ids=["SRC-IN-CONTRARY"],
                 required_paths=["docs/knowledge/claims/KH-001_keele_mouth_heuristic.md"])
    rows = _rows(case, {
        bench.LAYER_ARM: _arm(paths=case["required_paths"], ids=["SRC-IN-CONTRARY"],
                              answer_ids=[], contrary_ids=["SRC-IN-CONTRARY"],
                              id_buckets={"SRC-IN-CONTRARY": "contrary"}),
    })
    entry = rows[0]["arms"][bench.LAYER_ARM]
    assert entry["misplaced_ids"] == ["SRC-IN-CONTRARY"]
    assert entry["missing_required_ids"] == []
    reasons = bench.failures([case], rows, _health())
    assert any("misplaced" in r for r in reasons), reasons
    agg = bench.aggregate(rows)
    cell = agg[bench.LAYER_ARM]["misplaced_ids"]
    assert cell["numerator"] == 1.0 and cell["denominator"] == 1, cell


def test_confident_packet_on_abstention_question_fails_the_run():
    case = _case(category="unknown_identifier")
    rows = _rows(case, {
        bench.LAYER_ARM: _arm(paths=["docs/knowledge/sources.yaml"], ids=[],
                              found=True, n_records=3, n_answer_records=3),
    })
    reasons = bench.failures([case], rows, _health())
    assert any("confident packet" in r for r in reasons), reasons


def test_abstention_requires_both_halves_found_true_with_no_records_is_a_failure():
    """An abstention needs an explicit not_found signal AND no answer record. Half is a failure."""
    case = _case(category="unknown_identifier")
    rows = _rows(case, {bench.LAYER_ARM: _arm(paths=[], ids=[], found=True, n_records=0,
                                              n_answer_records=0,
                                              n_unlabelled_nonanswer_records=0)})
    entry = rows[0]["arms"][bench.LAYER_ARM]
    assert entry["abstention_correct"] is False, "found=true alone is not an abstention"
    assert entry["confident_packet"] is False
    reasons = bench.failures([case], rows, _health())
    assert any("abstention" in r and "not_found" in r for r in reasons), reasons


def test_not_found_carrying_unlabelled_records_is_a_failure():
    """found=false with records the layer did not label advisory is still a confident answer."""
    case = _case(category="unknown_identifier")
    rows = _rows(case, {bench.LAYER_ARM: _arm(paths=["docs/knowledge/sources.yaml"],
                                              ids=["SRC-AES-5282"], answer_ids=["SRC-AES-5282"],
                                              found=False, not_found_block=True, n_records=2,
                                              n_answer_records=2,
                                              n_unlabelled_nonanswer_records=0)})
    entry = rows[0]["arms"][bench.LAYER_ARM]
    assert entry["abstention_correct"] is False
    reasons = bench.failures([case], rows, _health())
    assert any("abstention" in r for r in reasons), reasons


def test_not_found_with_only_advisory_records_is_a_correct_abstention():
    """ADVISORY-labelled records beside an explicit not_found are context, not an answer."""
    case = _case(category="unknown_identifier")
    rows = _rows(case, {bench.LAYER_ARM: _arm(paths=["docs/knowledge/sources.yaml"],
                                              ids=["SRC-AES-5282"], answer_ids=[],
                                              found=False, not_found_block=True, n_records=4,
                                              n_answer_records=0,
                                              n_unlabelled_nonanswer_records=0)})
    entry = rows[0]["arms"][bench.LAYER_ARM]
    assert entry["abstention_correct"] is True
    assert bench.failures([case], rows, _health()) == []


def test_irrelevant_ui_packet_fails_the_layer_but_not_the_baselines():
    case = _case(category="irrelevant_ui")
    rows = _rows(case, {
        bench.LAYER_ARM: _arm(paths=["docs/research/BO_GUI_DESIGN_2026-11-15.md"], ids=[],
                              found=True, n_records=1),
        "rg_skill": _arm(paths=["docs/knowledge/sources.yaml"]),
        "bm25_passage": _arm(paths=["docs/knowledge/research_routes.yaml"]),
    })
    reasons = bench.failures([case], rows, _health())
    assert any("routine-UI" in r for r in reasons), reasons
    assert len(reasons) == 1, "baseline lexical arms must not be failed for returning documents"
    # ...but their behaviour is still measured, not hidden
    agg = bench.aggregate(rows)
    assert agg["rg_skill"]["negative_control_clean"]["numerator"] == 0.0
    assert agg[bench.LAYER_ARM]["negative_control_clean"]["numerator"] == 0.0


def test_fabricated_gold_path_fails_the_run():
    case = _case(required_paths=["docs/knowledge/claims/KH-does-not-exist.md"])
    rows = _rows(case, {bench.LAYER_ARM: _arm(paths=case["required_paths"])})
    reasons = bench.failures([case], rows, _health())
    assert any("does not exist" in r for r in reasons), reasons


# ------------------------------------------------------------------ id layer (top-k + role)


class _FakeLayer:
    """A synthetic literature layer: returns one canned packet, no corpus, no index."""

    def __init__(self, packet: dict):
        self.packet = packet

    def query(self, query, root=None, limit=5, db=None):  # noqa: ARG002 - signature compatibility
        return self.packet


def _packet(**buckets) -> dict:
    packet = {"found": True, "required": [], "contrary": [], "recommended": [],
              "historical": [], "warnings": []}
    packet.update(buckets)
    return packet


def test_id_layer_is_cut_to_the_ranked_top_k():
    """An id beyond the top-k id-bearing records must not satisfy any check."""
    records = [{"kind": "source", "id": f"SRC-R{i}", "path": f"docs/knowledge/r{i}.md"}
               for i in range(7)]
    out = bench.run_exact_route(_FakeLayer(_packet(required=records)), "q", 5)
    assert out["status"] == "ok"
    assert out["ids"] == [f"SRC-R{i}" for i in range(5)], out["ids"]
    assert "SRC-R5" not in out["ids"] and "SRC-R6" not in out["ids"]
    assert out["signals"]["n_records"] == 7, "the packet record count is not truncated"


def test_id_bucket_is_recorded_so_a_contrary_only_required_id_is_misplaced():
    path = "docs/knowledge/claims/KH-001_keele_mouth_heuristic.md"
    packet = _packet(
        required=[{"kind": "doc", "path": path, "relation": "references"}],
        contrary=[{"kind": "source", "id": "SRC-ONLY-CONTRARY", "path": path}],
    )
    out = bench.run_exact_route(_FakeLayer(packet), "q", 5)
    assert out["id_buckets"] == {"SRC-ONLY-CONTRARY": "contrary"}
    assert out["answer_ids"] == []
    assert out["contrary_ids"] == ["SRC-ONLY-CONTRARY"]

    case = _case(required_source_ids=["SRC-ONLY-CONTRARY"], required_paths=[path])
    rows = [bench.evaluate_case(case, {arm: (out if arm == bench.LAYER_ARM else _arm())
                                       for arm in bench.ARMS}, 5)]
    entry = rows[0]["arms"][bench.LAYER_ARM]
    assert entry["misplaced_ids"] == ["SRC-ONLY-CONTRARY"]
    assert any("misplaced" in r for r in bench.failures([case], rows, _health()))


def test_id_keeps_its_best_bucket_when_it_appears_in_several():
    path = "docs/knowledge/claims/KH-001_keele_mouth_heuristic.md"
    packet = _packet(
        required=[{"kind": "source", "id": "SRC-BOTH", "path": path}],
        contrary=[{"kind": "source", "id": "SRC-BOTH", "path": path}],
    )
    out = bench.run_exact_route(_FakeLayer(packet), "q", 5)
    assert out["id_buckets"] == {"SRC-BOTH": "required"}
    assert out["answer_ids"] == ["SRC-BOTH"]


def test_abstention_packet_classification_matches_the_layer_packet_shape():
    """End-to-end: an ADVISORY record plus a `doc` relation pointer is not an answer record.

    This is the shape `literature.query` actually emits for an unresolved identifier: found=false,
    a not_found block, advisory-labelled candidates in `recommended`, and `kind: doc` pointers
    carrying a `relation`. The same packet with the advisory label removed must count as an answer.
    """
    path = "docs/knowledge/sources.yaml"
    body = {"kind": "source", "id": "SRC-AES-5282", "path": path,
            "why": "ADVISORY (identifier NOT resolved): full-text hit", "advisory": True}
    pointer = {"kind": "doc", "path": "docs/research/x.md", "relation": "references"}
    packet = _packet(found=False, not_found={"message": "not in the registry"},
                     recommended=[body, pointer])
    out = bench.run_exact_route(_FakeLayer(packet), "q", 5)
    assert out["signals"]["n_answer_records"] == 0
    assert out["signals"]["n_unlabelled_nonanswer_records"] == 0

    leaked = dict(body)
    leaked.pop("advisory")
    leaked["why"] = "full-text hit"
    out2 = bench.run_exact_route(_FakeLayer(_packet(found=False,
                                                    not_found={"message": "x"},
                                                    recommended=[leaked])), "q", 5)
    assert out2["signals"]["n_answer_records"] == 1

    case = _case(category="unknown_identifier")
    rows = [bench.evaluate_case(case, {arm: (out if arm == bench.LAYER_ARM else _arm())
                                       for arm in bench.ARMS}, 5)]
    assert rows[0]["arms"][bench.LAYER_ARM]["abstention_correct"] is True
    assert bench.failures([case], rows, _health()) == []


def test_a_packet_that_omits_found_is_not_an_abstention():
    """No signal is not the same as `found: false`; silence must not score as a correct abstention."""
    packet = {"required": [], "contrary": [], "recommended": [], "historical": [],
              "warnings": []}
    out = bench.run_exact_route(_FakeLayer(packet), "q", 5)
    assert out["signals"]["found"] is None
    case = _case(category="unknown_identifier")
    rows = [bench.evaluate_case(case, {arm: (out if arm == bench.LAYER_ARM else _arm())
                                       for arm in bench.ARMS}, 5)]
    entry = rows[0]["arms"][bench.LAYER_ARM]
    assert entry["abstention_explicit"] is False
    assert entry["abstention_correct"] is False
    assert bench.failures([case], rows, _health()) != []


def test_contrary_record_without_an_advisory_label_is_not_an_abstention():
    """`contrary`/`historical` may carry advisory text only when it is labelled advisory."""
    packet = _packet(found=False, not_found={"message": "x"},
                     contrary=[{"kind": "source", "id": "SRC-X", "path": "docs/knowledge/a.md"}])
    out = bench.run_exact_route(_FakeLayer(packet), "q", 5)
    assert out["signals"]["n_answer_records"] == 0
    assert out["signals"]["n_unlabelled_nonanswer_records"] == 1
    case = _case(category="unknown_identifier")
    rows = [bench.evaluate_case(case, {arm: (out if arm == bench.LAYER_ARM else _arm())
                                       for arm in bench.ARMS}, 5)]
    assert rows[0]["arms"][bench.LAYER_ARM]["abstention_correct"] is False
    assert bench.failures([case], rows, _health()) != []


def test_scope_metric_is_anchor_retrieval_not_scope_correctness():
    path = "docs/knowledge/SCORING_REFERENCE.md"
    case = _case(category="conflicting_scope", required_paths=[path], scope_anchor=path)
    rows = _rows(case, {bench.LAYER_ARM: _arm(paths=[path])})
    entry = rows[0]["arms"][bench.LAYER_ARM]
    assert "scope_correct" not in entry, "scope_correct duplicated path hit@k and was withdrawn"
    assert entry["scope_anchor_hit_at_k"] is True
    agg = bench.aggregate(rows)
    assert "scope_correct" not in agg[bench.LAYER_ARM]
    assert agg[bench.LAYER_ARM]["scope_anchor_hit_at_k"]["denominator"] == 1


def _longest_shared_run(words: list[str], flat_source: str) -> tuple[int, str]:
    """Longest run of consecutive query tokens that appears verbatim in the source."""
    for size in range(len(words), 0, -1):
        for start in range(len(words) - size + 1):
            shingle = " ".join(words[start:start + size])
            if shingle in flat_source:
                return size, shingle
    return 0, ""


def test_routine_ui_questions_do_not_quote_the_implementation_comments():
    """A negative-control question must not be copied from literature.py's own comments.

    The previous wording of one irrelevant_ui case reproduced a code comment almost verbatim
    ("Where is night_status.py defined", four consecutive tokens), which leaked the layer's own
    negative-control example into the question set. The current questions share at most two tokens
    with the implementation, so the bound below is four: a rewrite that drifts back into quoting
    the code fails here.
    """
    source = (REPO / "hornlab_search" / "research" / "literature.py").read_text(
        encoding="utf-8", errors="replace")
    flat_source = " ".join(source.split())
    offenders = []
    for case in bench.gold_cases(_gold_spec(), "all"):
        if case.get("category") != "irrelevant_ui":
            continue
        words = " ".join(str(case["query"]).split()).split()
        size, shingle = _longest_shared_run(words, flat_source)
        if size >= 4:
            offenders.append(f"{case['id']}: {size} tokens '{shingle}'")
        assert "night_status.py" not in " ".join(words), \
            f"{case['id']}: the leaked tool name is back in the question"
    assert offenders == [], "routine-UI questions quote the implementation:\n" + "\n".join(offenders)


# ------------------------------------------------------------------ arm availability


def test_unavailable_arm_is_reported_not_scored_as_zero_recall():
    case = _case(required_paths=["docs/knowledge/claims/KH-001_keele_mouth_heuristic.md"])
    rows = _rows(case, {
        bench.LAYER_ARM: _arm(status="unavailable", reason="literature import failed"),
    })
    entry = rows[0]["arms"][bench.LAYER_ARM]
    assert entry["status"] == "unavailable"
    assert "recall" not in entry and "top_k" not in entry
    agg = bench.aggregate(rows)
    layer = agg[bench.LAYER_ARM]
    assert layer["statuses"] == {"unavailable": 1}
    assert layer["recall_at_k"]["denominator"] == 0, "an unavailable arm must not enter a denominator"


def test_unavailable_arm_with_prerequisites_fails_unless_allowed():
    case = _case(category="irrelevant_ui")
    rows = _rows(case, {bench.LAYER_ARM: _arm(status="unavailable", reason="boom")})
    health = _health(**{bench.LAYER_ARM: "unavailable"})
    health[bench.LAYER_ARM]["measurable"] = True
    assert any("unavailable" in r for r in bench.failures([case], rows, health))
    assert bench.failures([case], rows, health, allow_unavailable=True) == []


def test_aggregate_never_reports_a_bare_percentage():
    case = _case(required_paths=["docs/knowledge/claims/KH-001_keele_mouth_heuristic.md"])
    rows = _rows(case, {bench.LAYER_ARM: _arm(paths=case["required_paths"])})
    agg = bench.aggregate(rows)
    totals = ("statuses", "payload_bytes_total", "payload_bytes_full_documents_total",
              "payload_tokens_est_total", "query_call_ms_total", "query_call_ms_mean")
    for arm in bench.ARMS:
        for key, cell in agg[arm].items():
            if key in totals:
                continue
            assert set(cell) == {"numerator", "denominator", "ratio"}, (arm, key, cell)


def test_cost_names_say_payload_and_query_call_not_latency_or_read_cost():
    """The arms are timed/measured on unequal work, so the old names must not survive."""
    case = _case(required_paths=["docs/knowledge/claims/KH-001_keele_mouth_heuristic.md"])
    rows = _rows(case, {bench.LAYER_ARM: _arm(paths=case["required_paths"])})
    entry = rows[0]["arms"][bench.LAYER_ARM]
    for stale in ("read_bytes", "est_tokens", "latency_ms"):
        assert stale not in entry, stale
    assert entry["payload_bytes"] == 100
    assert entry["payload_tokens_est"] == 25
    assert entry["query_call_ms"] == 2.0
    agg = bench.aggregate(rows)
    for arm in bench.ARMS:
        for stale in ("read_bytes_total", "est_tokens_total", "latency_ms_total",
                      "latency_ms_mean"):
            assert stale not in agg[arm], (arm, stale)
        assert agg[arm]["payload_bytes_total"] == 100
        assert agg[arm]["query_call_ms_total"] == 2.0


def test_json_report_is_serialisable():
    case = _case(required_paths=["docs/knowledge/claims/KH-001_keele_mouth_heuristic.md"])
    rows = _rows(case, {bench.LAYER_ARM: _arm(paths=case["required_paths"])})
    agg = bench.aggregate(rows)
    assert json.dumps({"rows": rows, "aggregate": agg})  # no datetime / set / Counter leaks


# ------------------------------------------------------------------ no private layer helpers


def test_harness_never_uses_private_literature_helpers():
    source = TOOL.read_text(encoding="utf-8")
    hits = []
    for pattern in PRIVATE_HELPER_PATTERNS:
        for match in re.finditer(pattern, source):
            line = source[: match.start()].count("\n") + 1
            hits.append(f"line {line}: {pattern}")
    assert hits == [], "harness reaches into private literature helpers:\n" + "\n".join(hits)


def test_harness_imports_the_layer_lazily_and_reads_its_own_files():
    source = TOOL.read_text(encoding="utf-8")
    # The layer import must live inside a function so a broken literature.py cannot stop the tool.
    assert not re.search(r"^from hornlab_search\.research import literature", source, re.M), \
        "literature must be imported lazily inside load_layer()"
    assert "def load_layer(" in source
    # It must read corpus bytes itself rather than borrowing a private reader.
    assert "def read_text_safe(" in source
