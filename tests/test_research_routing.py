"""Route selection, scope applicability and packet-completeness tests for the literature layer.

Contract: ``docs/knowledge/RESEARCH_BASIS_SCHEMA_2026-12-01.md``. These tests pin the behaviour that
makes a packet *decidable* rather than merely plausible:

* a declared ``family``/``metric`` SELECTS a route (it is not concept decoration);
* an ambiguous pick is reported with candidates instead of silently choosing;
* scope is tri-state (``applicable`` / ``incompatible`` / ``unknown``) and never optimistic;
* ``routine_no_research`` with no scientific intent returns an EMPTY packet (negative control);
* identifier-shaped input gets an ``exact_status``, and ``not_found`` is a first-class result;
* an invalid ``--route`` is an error, not a warning;
* a mandatory bucket is never cut in Markdown without listing the remaining ids;
* dedupe keys the EDGE (relation + locator), not the file;
* ``coverage`` reports real families, separate dimensions, and its orphans.

Offline, CPU only, no GPU, no network, no solver import.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from hornlab_search.research import literature as L

REPO = Path(__file__).resolve().parents[1]

NINE = [f"SRC-NINE-{i}" for i in range(1, 10)]


def _nine_sources() -> str:
    return "\n".join(
        f"""- id: {sid}
  type: journal_article
  title: "Nine required source {sid}"
  year: 2020
  identity:
    doi: 10.1000/nine.{i}
  access_status: metadata_only
  rights: unknown"""
        for i, sid in enumerate(NINE, start=1))


SOURCES = """
- id: SRC-REAL
  type: journal_article
  title: "A real local work"
  year: 2019
  identity:
    doi: 10.1000/real.0001
    landing_url: https://example.org/real
  access_status: abstract_seen
  rights: unknown
  dossier_refs:
    - docs/research/dossier.md#L1
- id: SRC-PATENT-US1
  type: patent
  title: "The only apparent corroboration"
  year: 2018
  identity:
    patent_publication: US1111111B2
  access_status: excerpt_seen
  rights: public_document
- id: SRC-DUP-A
  type: conference_paper
  title: "First paper of one line of work"
  year: 2016
  identity:
    doi: 10.1000/dup.a
  access_status: metadata_only
  rights: unknown
  independence_group: same_line_of_work
  corrections: ["Predecessor of SRC-DUP-B; not independent corroboration."]
- id: SRC-DUP-B
  type: journal_article
  title: "Second paper of the same line of work"
  year: 2019
  identity:
    doi: 10.1000/dup.b
  access_status: metadata_only
  rights: unknown
  independence_group: same_line_of_work
- id: SRC-TWIN-A
  type: journal_article
  title: "One work, catalogued twice (A)"
  year: 2021
  identity:
    doi: 10.1000/twin
  access_status: metadata_only
  rights: unknown
- id: SRC-TWIN-B
  type: conference_paper
  title: "One work, catalogued twice (B)"
  year: 2021
  identity:
    doi: 10.1000/twin
  access_status: metadata_only
  rights: unknown
""" + _nine_sources()

VOCAB = """
schema: hornfab-vocabulary-v1
concepts:
  - id: neutral_knob
    label: A knob that names no family
    aliases: ["neutral knob"]
    provenance: derived
    forbidden_equivalences:
      - "neutral knob == a coverage target"
"""

METRICS = """
schema: hornfab-metrics-v1
metrics:
  - symbol: zz_metric
    label: "A local metric"
    role: diagnostic_reported
    objective_versions: [11]
    inputs: [balloon]
    code: {path: hornlab_search/metrics/cd.py, symbol: zz_metric}
    claims: [KH-901]
"""

ROUTES = """
schema: hornfab-research-routes-v1
routes:
  - id: route_family_only
    question: "What anchors fam_alpha?"
    triggers:
      families: [fam_alpha]
    required_evidence:
      - "the family's own law, not a neighbouring family's"
    required_source_ids: [SRC-DUP-A, SRC-DUP-B]
    contrary_source_ids: []
    historical_source_ids: []
    next_step: "Quote fam_alpha's own law before comparing it with anything."
    coverage: covered
    authorization: none
  - id: route_tie_one
    question: "First half of an ambiguous pair"
    triggers:
      terms: ["ambiguous token"]
    required_source_ids: []
    coverage: covered
    authorization: none
  - id: route_tie_two
    question: "Second half of an ambiguous pair"
    triggers:
      terms: ["ambiguous token"]
    required_source_ids: []
    coverage: covered
    authorization: none
  - id: routine_no_research
    question: "Routine UI copy or a tool lookup: does any literature belong in the answer?"
    triggers:
      terms: ["GUI", "typo", "rename"]
    required_evidence: []
    required_source_ids: []
    contrary_source_ids: []
    historical_source_ids: []
    next_step: "Answer from code and navigation only."
    coverage: covered
    coverage_note: "Negative control: this route must return an EMPTY packet."
    authorization: none
  - id: route_many_required
    question: "A route with nine required sources"
    triggers:
      terms: ["nine things"]
    required_source_ids: [SRC-NINE-1, SRC-NINE-2, SRC-NINE-3, SRC-NINE-4, SRC-NINE-5, SRC-NINE-6, SRC-NINE-7, SRC-NINE-8, SRC-NINE-9]
    coverage: covered
    authorization: none
  - id: route_partial_gap
    question: "A partially covered route"
    triggers:
      terms: ["partial topic"]
    required_source_ids: [SRC-NOT-LOCAL]
    coverage: partial
    coverage_note: "The figures are absent from this checkout."
    authorization: none
"""

CLAIM = """---
id: KH-901
short_title: fam_alpha does not inherit fam_beta's law
status: supported_with_scope
kind: implementation_behavior
statement: >
  The fam_beta result is not transferable to fam_alpha without its own control case.
scope:
  families: [fam_beta]
does_not_apply_when:
  families: [fam_alpha]
  contexts: [claiming_a_transfer_without_a_control_case]
evidence:
  - relation: contradicts
    ref: SRC-PATENT-US1
    locator: "the only apparent corroboration"
  - relation: qualifies
    ref: SRC-PATENT-US1
    locator: "same patent family, not an independent study"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
---

# KH-901

Body text about transfer.
"""

DOSSIER = """# Dossier

GUI typo rename happened here, and the neutral knob is described here too.

The partial topic is also mentioned: partial topic evidence lives elsewhere.
"""


def _fixture(root: Path) -> Path:
    (root / "docs/knowledge/claims").mkdir(parents=True)
    (root / "docs/research").mkdir(parents=True)
    (root / "docs/knowledge/sources.yaml").write_text(SOURCES, encoding="utf-8")
    (root / "docs/knowledge/vocabulary.yaml").write_text(VOCAB, encoding="utf-8")
    (root / "docs/knowledge/metrics.yaml").write_text(METRICS, encoding="utf-8")
    (root / "docs/knowledge/research_routes.yaml").write_text(ROUTES, encoding="utf-8")
    (root / "docs/knowledge/claims/KH-901_transfer.md").write_text(CLAIM, encoding="utf-8")
    (root / "docs/research/dossier.md").write_text(DOSSIER, encoding="utf-8")
    return root


@pytest.fixture()
def lit(tmp_path):
    root = _fixture(tmp_path)
    L.build_index(root)
    return root


def _db_of(root: Path, manifest: dict) -> Path:
    db = Path(manifest["db"])
    return db if db.is_absolute() else root / db


# --------------------------------------------------------------------- 1. family selects a route

def test_family_alone_selects_its_route_with_no_shared_words(lit):
    """A declared family is a route selection, not a hint: the prose shares no word with it."""
    result = L.query("state the law please", root=lit, family="fam_alpha")
    assert result["route"]["id"] == "route_family_only"
    assert result["route_candidates"][0]["id"] == "route_family_only"
    assert any(why.startswith("family=fam_alpha")
               for why in result["route_candidates"][0]["why"])
    assert result["required_evidence"] == ["the family's own law, not a neighbouring family's"]
    assert result["next_step"].startswith("Quote fam_alpha's own law")


def test_metric_alone_selects_nothing_but_counts_as_intent(lit):
    """A metric that no route triggers on must not invent a route, but it does block the routine
    short-circuit (it is a scientific-intent signal)."""
    result = L.query("GUI typo", root=lit, metric="zz_metric")
    assert result["route"]["id"] == "routine_no_research"
    assert result["routine"] is False
    assert any(m["symbol"] == "zz_metric" for m in result["metrics"])


# --------------------------------------------------------------------- 2. ambiguity is reported

def test_a_tie_is_reported_as_ambiguous_with_candidates(lit):
    result = L.query("ambiguous token", root=lit)
    assert result["route_ambiguous"] is True
    assert len(result["route_candidates"]) >= 2
    ids = [c["id"] for c in result["route_candidates"]]
    assert ids[:2] == ["route_tie_one", "route_tie_two"]
    assert all(isinstance(c["score"], int) for c in result["route_candidates"])
    assert any("ambiguous" in w for w in result["warnings"])
    # the best candidate is still reported, and the text names the runner-up
    assert result["route"]["id"] == ids[0]
    assert any(ids[1] in w for w in result["warnings"])


def test_candidates_are_deterministic(lit):
    first = L.query("ambiguous token", root=lit)["route_candidates"]
    second = L.query("ambiguous token", root=lit)["route_candidates"]
    assert first == second


def test_explicit_route_overrides_the_pick(lit):
    result = L.query("ambiguous token", root=lit, route="route_tie_two")
    assert result["route"]["id"] == "route_tie_two"
    assert result["route_ambiguous"] is False


# --------------------------------------------------------------------- 3. scope tri-state

def test_unknown_family_is_unknown_never_applicable(lit):
    result = L.query("neutral knob", root=lit, family="no_such_family_xyz")
    assert result["concepts"], result["concepts"]
    verdicts = {c["applicability"] for c in result["concepts"]}
    assert verdicts == {"unknown"}
    assert result["request"]["unknown_families"] == ["no_such_family_xyz"]
    assert any("no_such_family_xyz" in w for w in result["applicability_warnings"])


def test_no_declared_family_is_unknown_not_applicable(lit):
    result = L.query("neutral knob", root=lit)
    assert result["concepts"][0]["applicability"] == "unknown"


def test_does_not_apply_when_family_is_incompatible_with_a_reason(lit):
    result = L.query("KH-901", root=lit, family="fam_alpha")
    claim = next(h for h in result["recommended"] if h.get("id") == "KH-901")
    assert claim["applicability"] == "incompatible"
    assert "does_not_apply_when.families names fam_alpha" in claim["applicability_reason"]
    assert any("KH-901" in w and "incompatible" in w
               for w in result["applicability_warnings"])


def test_scope_family_match_is_applicable(lit):
    result = L.query("KH-901", root=lit, family="fam_beta")
    claim = next(h for h in result["recommended"] if h.get("id") == "KH-901")
    assert claim["applicability"] == "applicable"
    assert "fam_beta" in claim["applicability_reason"]


# --------------------------------------------------------------------- 4. routine negative control

def test_routine_request_returns_an_empty_packet(lit):
    result = L.query("GUI typo", root=lit)
    assert result["routine"] is True
    assert result["found"] is True
    for bucket in ("required", "recommended", "contrary", "historical"):
        assert result[bucket] == [], f"{bucket} must be empty for a routine request"
    assert result["concepts"] == [] and result["metrics"] == []
    assert sum("no acoustic grounding applies" in w for w in result["warnings"]) == 1


def test_routine_request_with_intent_is_not_empty(lit):
    result = L.query("GUI typo", root=lit, family="fam_alpha")
    assert result["routine"] is False
    assert result["required"], "a declared family must not be swallowed by the routine control"


def test_code_navigation_without_a_route_is_routine_too(lit):
    result = L.query("where is night_status.py defined and what does --json print?", root=lit)
    assert result["routine"] is True
    assert result["recommended"] == []


# --------------------------------------------------------------------- 5. exact identifier status

def test_exact_status_resolved_for_a_real_doi(lit):
    result = L.query("10.1000/real.0001", root=lit)
    assert result["exact_status"] == "resolved"
    assert [h["id"] for h in result["required"] if h.get("kind") == "source"] == ["SRC-REAL"]
    assert result["found"] is True


def test_exact_status_not_found_for_a_fake_doi(lit):
    result = L.query("unknown DOI 10.99999/fake", root=lit)
    assert result["exact_status"] == "not_found"
    assert result["found"] is False
    assert result["not_found"]["identifiers"]
    assert "do not fabricate" in result["not_found"]["message"]
    for hit in result["recommended"]:
        if hit.get("kind") == "passage":
            assert hit.get("advisory") is True
            assert str(hit.get("why", "")).startswith("ADVISORY")


def test_unknown_claim_and_source_ids_are_not_found(lit):
    result = L.query("is there a claim KH-099 or a source SRC-NOBODY-1234?", root=lit)
    assert result["exact_status"] == "not_found"
    assert result["found"] is False
    statuses = {e["input"]["value"]: e["status"] for e in result["exact"]["inputs"]}
    assert statuses["KH-099"] == "not_found"
    assert statuses["SRC-NOBODY-1234"] == "not_found"


def test_exact_status_ambiguous_when_one_code_maps_to_two_records(lit):
    """Two catalogue records carrying one DOI: the identifier resolves to neither on its own."""
    result = L.query("10.1000/twin", root=lit)
    assert result["exact_status"] == "ambiguous"
    assert any("ambiguous" in w for w in result["warnings"])
    ids = {h.get("id") for h in result["required"]}
    assert {"SRC-TWIN-A", "SRC-TWIN-B"} <= ids


def test_request_object_is_the_same_surface_as_keyword_arguments(lit):
    via_request = L.query(request=L.Request(text="state the law please", family="fam_alpha"),
                          root=lit)
    via_kwargs = L.query("state the law please", root=lit, family="fam_alpha")
    assert via_request["route"]["id"] == via_kwargs["route"]["id"] == "route_family_only"
    assert via_request["request"]["family"] == "fam_alpha"
    assert via_request["request"]["known_families"] == ["fam_alpha"]


def test_real_registry_resolves_a_known_doi():
    result = L.query("10.17743/jaes.2022.0265", root=REPO)
    assert result["exact_status"] == "resolved"
    assert result["found"] is True


def test_live_registry_mode_resolves_an_identifier_without_an_index(tmp_path):
    """No index is a cache miss, not a reason to answer nothing: status and packet must agree."""
    root = _fixture(tmp_path)
    result = L.query("10.1000/real.0001", root=root)
    assert result["root_mode"] == "live"
    assert result["exact_status"] == "resolved"
    assert [h["id"] for h in result["required"] if h.get("kind") == "source"] == ["SRC-REAL"]
    assert result["found"] is True


# --------------------------------------------------------------------- 6. invalid route is an error

def test_invalid_route_is_non_zero_at_the_cli(lit):
    code = L.main(["literature", "query", "anything", "--route", "no_such_route",
                   "--root", str(lit)])
    assert code == 2


def test_invalid_route_does_not_claim_found(lit):
    result = L.query("anything", root=lit, route="no_such_route")
    assert result["found"] is False
    assert result["error"]["kind"] == "unknown_route"
    assert result["route"] is None
    assert any("no_such_route" in w for w in result["warnings"])


# --------------------------------------------------------------------- 7. mandatory items are never cut

def test_markdown_never_loses_a_required_item(lit):
    result = L.query("nine things", root=lit)
    assert len([h for h in result["required"] if h.get("kind") == "source"]) == 9
    text = L.to_markdown(result)
    for sid in NINE:
        assert sid in text, f"{sid} was lost from the Markdown packet"
    assert "overflow: 3 more" in text
    assert "--json" in text


def test_markdown_renders_claim_scope_review_and_edges(lit):
    result = L.query("KH-901", root=lit)
    text = L.to_markdown(result)
    assert "scope verdict" in text
    assert "review:" in text
    assert "evidence contradicts:" in text
    assert "evidence qualifies:" in text
    assert "SRC-PATENT-US1" in text
    assert "@ same patent family, not an independent study" in text


def test_markdown_renders_metric_inputs_code_and_links(lit):
    result = L.query("zz_metric", root=lit)
    text = L.to_markdown(result)
    assert "inputs: balloon" in text
    assert "code: hornlab_search/metrics/cd.py :: zz_metric" in text
    assert "links: KH-901" in text


# --------------------------------------------------------------------- 8. dedupe keys the edge

def test_two_edges_on_one_source_both_survive_dedupe(lit):
    result = L.query("KH-901", root=lit)
    edges = [h for h in result["contrary"] if h.get("kind") == "claim_edge"]
    same_ref = [e for e in edges if e.get("ref") == "SRC-PATENT-US1"]
    assert {e["relation"] for e in same_ref} == {"contradicts", "qualifies"}
    assert len({e["locator"] for e in same_ref}) == 2


# --------------------------------------------------------------------- 9. fallback ranking

def test_token_fallback_ranks_without_fts(lit):
    manifest = L.build_index(lit)
    db = _db_of(lit, manifest)
    conn = sqlite3.connect(db)
    conn.execute("update meta set value='no' where key='fts5'")
    conn.execute("drop table passages_fts")
    conn.commit()
    conn.close()
    result = L.query("neutral knob", root=lit)
    assert any("fallback" in w for w in result["warnings"])
    passages = [h for h in result["recommended"] if h.get("kind") == "passage"]
    assert passages, result["recommended"]
    assert all(h["why"].startswith("token fallback") for h in passages)
    assert any(h["path"] == "docs/research/dossier.md" for h in passages), passages
    assert all(h["matched_terms"] for h in passages)
    # more matched terms rank higher than fewer (ascending score = best first)
    scores = [h["score"] for h in passages]
    assert scores == sorted(scores, reverse=True)


# --------------------------------------------------------------------- 10. independence groups

def test_one_independence_group_is_not_two_anchors(lit):
    result = L.query("state the law please", root=lit, family="fam_alpha")
    required_ids = [h.get("id") for h in result["required"] if h.get("kind") == "source"]
    assert required_ids == ["SRC-DUP-A"], required_ids
    recommended_ids = [h.get("id") for h in result["recommended"] if h.get("kind") == "source"]
    assert "SRC-DUP-B" in recommended_ids, "the second record must be disclosed, never deleted"
    assert "SRC-DUP-A" in result["independence_note"]
    assert "SRC-DUP-B" in result["independence_note"]
    assert "not independent corroboration" in result["independence_note"]


# --------------------------------------------------------------------- 11. partial route gap

def test_partial_route_reports_its_gap_with_the_absent_ids(lit):
    result = L.query("partial topic", root=lit)
    assert result["route"]["id"] == "route_partial_gap"
    assert any("PARTIAL" in w and "SRC-NOT-LOCAL" in w for w in result["warnings"])
    assert any(m.get("id") == "route_partial_gap" for m in result["missing"])


# --------------------------------------------------------------------- 12. coverage reconciliation

def test_coverage_reports_orphans_and_separate_dimensions():
    report = L.coverage(REPO)
    assert "throat_sculpt_v1" in report["orphans"]
    assert "throat_sculpt_v1" not in {f["family"] for f in report["families"]
                                      if f["route_linked"]}
    for field in ("implemented", "route_linked", "source_registered", "source_read_level",
                  "empirical_validation", "readiness"):
        assert field in report["families"][0], field
    assert report["family_source"], "coverage must say where its family list came from"
    assert "family_registry" in report["family_source"] or "unavailable" in report["family_source"]


def test_coverage_survives_a_broken_family_registry(monkeypatch):
    import sys
    monkeypatch.setitem(sys.modules, "hornlab_search.design.generators.family_registry", None)
    report = L.coverage(REPO)
    assert report["families"], "coverage must still answer from the registries"
    assert "routes" in report["family_source"]
    assert "unavailable" in report["family_source"]
    # orphan detection reads the generator package source, so it survives a broken import
    assert "throat_sculpt_v1" in report["orphans"]


def test_coverage_counts_kind_or_kinds_and_name_dispatched_families():
    report = L.coverage(REPO)
    by_family = {f["family"]: f for f in report["families"]}
    # KINDS (a module that declares several kinds)
    assert by_family["rolled_family_rect_v1"]["implemented"] is True
    assert by_family["rolled_family_section_v1"]["implemented"] is True
    # name/other-dispatched families are implemented and reported as such
    assert by_family["crowe_hv_area_aspect_v1"]["implemented"] is True
    assert by_family["canonical_record_v2"]["implemented"] is True
    # a registry-named family with no KIND is reported, not silently dropped
    assert by_family["lecleach_swept_hv"]["implemented"] is False


# --------------------------------------------------------------------- 13. evidence bridge
#
# ``docs/knowledge/EVIDENCE_BRIDGE.yaml`` joins a claim or route to evidence that already exists.
# Nothing else reads it, so without these checks its edges are guarded only by convention: a wrong
# JSON pointer, a finding id that no longer exists, or a `holds` sentence that quotes a number the
# artifact does not contain would all pass silently.

BRIDGE_SOURCES = """
- id: SRC-BRIDGE-1
  type: journal_article
  title: "Bridge fixture source"
  year: 2020
  identity: {doi: 10.1000/bridge.1}
  access_status: metadata_only
  rights: unknown
"""

BRIDGE_VOCAB = "schema: hornfab-vocabulary-v1\nconcepts: []\n"
BRIDGE_METRICS = "schema: hornfab-metrics-v1\nmetrics: []\n"

BRIDGE_ROUTES = """
schema: hornfab-research-routes-v1
routes:
  - id: route_bridge
    question: "What anchors the bridge fixture?"
    triggers:
      terms: ["bridge fixture"]
    required_source_ids: [SRC-BRIDGE-1]
    coverage: covered
    authorization: none
"""

BRIDGE_CLAIM = """---
id: KH-800
short_title: A fixture claim the bridge joins to
status: supported_with_scope
kind: empirical_result
statement: >
  A fixture statement that an evidence edge can support.
scope:
  families: [fam_bridge]
evidence:
  - relation: supports
    ref: SRC-BRIDGE-1
    locator: "the fixture record"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
---

# KH-800

Body text.
"""

#: The artifact the fixture edges point at: 8000.0 lives in ``freqs`` (context), 54.8392 is the value
#: a pointer selects, and 0.125 is inside the M1 finding. `holds` sentences mix all three, which is
#: exactly why the check compares against the artifact as well as the pointer's own value.
BRIDGE_EVIDENCE = {"freqs": [1000.0, 8000.0, 16000.0],
                   "runs": {"a": {"H": [54.8392, 55.0]},
                            "b": {"min_re_z_from_900": 0.9928}}}
BRIDGE_FINDING = {"id": "0123456789abcdef", "kind": "derived",
                  "cells": {"fit": {"v": 0.125}}, "strength": "1 repeat"}


def _bridge_fixture(root: Path, *, holds: str = "H at 8000 Hz = 54.8392 deg",
                    locator: str = "docs/evidence/bridge_fixture.json#/runs/a/H/0",
                    finding: str = "0123456789abcdef",
                    target_claim: str = "KH-800",
                    write_bridge: bool = True) -> Path:
    import json

    (root / "docs/knowledge/claims").mkdir(parents=True)
    (root / "docs/evidence").mkdir(parents=True)
    findings = root / L.M1_FINDINGS_REL
    findings.parent.mkdir(parents=True)
    (root / "docs/knowledge/sources.yaml").write_text(BRIDGE_SOURCES, encoding="utf-8")
    (root / "docs/knowledge/vocabulary.yaml").write_text(BRIDGE_VOCAB, encoding="utf-8")
    (root / "docs/knowledge/metrics.yaml").write_text(BRIDGE_METRICS, encoding="utf-8")
    (root / "docs/knowledge/research_routes.yaml").write_text(BRIDGE_ROUTES, encoding="utf-8")
    (root / "docs/knowledge/claims/KH-800_bridge.md").write_text(BRIDGE_CLAIM, encoding="utf-8")
    (root / "docs/evidence/bridge_fixture.json").write_text(
        json.dumps(BRIDGE_EVIDENCE), encoding="utf-8")
    findings.write_text(json.dumps(BRIDGE_FINDING) + "\n", encoding="utf-8")
    if not write_bridge:
        return root
    lines = [
        "schema: hornfab-evidence-bridge-v1",
        f"m1_findings: {L.M1_FINDINGS_REL}",
        "edges:",
        f"  - target: {{kind: claim, id: {target_claim}}}",
        "    relation: supports",
        f"    locator: {locator}",
        "    identity: fixture",
        f'    holds: "{holds}"',
        "  - target: {kind: route, id: route_bridge}",
        "    relation: qualifies",
        f"    locator_m1_finding: {finding}",
        "    identity: fixture",
        '    holds: "the fitted value is 0.125"',
        "unavailable:",
        "  - target: {kind: claim, id: KH-800}",
        '    what: "a code line that carries the rule"',
        '    reason: "a code line is expressible in neither locator form"',
        "",
    ]
    (root / "docs/knowledge/EVIDENCE_BRIDGE.yaml").write_text("\n".join(lines), encoding="utf-8")
    return root


def _bridge_findings(report: dict, bucket: str) -> list[dict]:
    return [f for f in report[bucket] if f.get("layer") == "bridge"]


def test_bridge_good_edges_produce_no_bridge_error(tmp_path):
    root = _bridge_fixture(tmp_path)
    report = L.doctor(root)
    assert _bridge_findings(report, "errors") == [], report["errors"]
    assert report["counts"]["bridge_edges"] == 2
    assert report["counts"]["bridge_edges_checked"] == 2


def test_bridge_unresolvable_json_pointer_is_an_error(tmp_path):
    """A pointer that leaves the artifact is a broken join, not a stale-but-fine reference."""
    root = _bridge_fixture(tmp_path,
                           locator="docs/evidence/bridge_fixture.json#/runs/a/H/9")
    errors = _bridge_findings(L.doctor(root), "errors")
    assert any(e["kind"] == "bridge_bad_pointer" for e in errors), errors
    assert any(e["pointer"] == "#/runs/a/H/9" for e in errors), errors


def test_bridge_unknown_m1_finding_id_is_an_error(tmp_path):
    root = _bridge_fixture(tmp_path, finding="ffffffffffffffff")
    errors = _bridge_findings(L.doctor(root), "errors")
    assert any(e["kind"] == "bridge_unknown_finding" and e["id"] == "ffffffffffffffff"
               for e in errors), errors


def test_bridge_holds_number_that_is_not_in_the_target_is_an_error(tmp_path):
    """`holds` quoting 55.1234 against a 54.8392 artifact is the failure this guard exists for."""
    root = _bridge_fixture(tmp_path, holds="H at 8000 Hz = 55.1234 deg")
    errors = _bridge_findings(L.doctor(root), "errors")
    mismatch = [e for e in errors if e["kind"] == "bridge_holds_mismatch"]
    assert mismatch, errors
    assert mismatch[0]["number"] == "55.1234"
    assert "bridge_fixture.json" in mismatch[0]["target"]


def test_bridge_dangling_target_is_an_error(tmp_path):
    root = _bridge_fixture(tmp_path, target_claim="KH-999")
    errors = _bridge_findings(L.doctor(root), "errors")
    assert any(e["kind"] == "bridge_dangling_target"
               and e["target"]["id"] == "KH-999" for e in errors), errors


def test_missing_bridge_is_a_warning_where_its_referent_exists(tmp_path):
    """The file is new: its absence must never be an error, and only matters where M1 is present."""
    root = _bridge_fixture(tmp_path, write_bridge=False)
    bridge = _bridge_findings(L.doctor(root), "warnings")
    assert any(w["kind"] == "bridge_missing" for w in bridge), bridge
    assert _bridge_findings(L.doctor(root), "errors") == []


# --------------------------------------------------------------------- 14. stale index guard

def test_stale_index_is_the_first_line_of_the_packet(lit):
    dossier = lit / "docs/research/dossier.md"
    dossier.write_text(dossier.read_text(encoding="utf-8") + "\nedited after the build\n",
                       encoding="utf-8")
    result = L.query("GUI typo", root=lit)
    assert result["stale"] is True
    lines = L.to_markdown(result).splitlines()
    assert lines[0].startswith("STALE INDEX: built "), lines[0]
    assert "1 path(s) changed" in lines[0], lines[0]
    assert "verify against the M1 snapshot before quoting" in lines[0]
    assert lines[1].startswith("# Research packet:"), lines[1]


def test_stale_index_makes_the_query_cli_exit_non_zero(lit, capsys):
    (lit / "docs/research/dossier.md").write_text(DOSSIER + "\nedited after the build\n",
                                                  encoding="utf-8")
    code = L.main(["literature", "query", "GUI typo", "--root", str(lit)])
    out = capsys.readouterr().out
    assert code != 0
    assert out.splitlines()[0].startswith("STALE INDEX: built ")

    allowed = L.main(["literature", "query", "GUI typo", "--root", str(lit), "--allow-stale"])
    out = capsys.readouterr().out
    assert allowed == 0
    # --allow-stale acknowledges the staleness, it never hides it
    assert out.splitlines()[0].startswith("STALE INDEX: built ")


def test_fresh_index_prints_no_stale_line(lit):
    result = L.query("GUI typo", root=lit)
    assert result["stale"] is False
    text = L.to_markdown(result)
    assert "STALE INDEX" not in text
    assert text.splitlines()[0].startswith("# Research packet:")
    assert L.main(["literature", "query", "GUI typo", "--root", str(lit)]) == 0
