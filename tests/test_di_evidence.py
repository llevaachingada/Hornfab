"""Agent A evidence tests: the five-source union, tri-state applicability, review copying,
packet advisory labelling, negative-experiment evidence and the abstain rule (rulebook 02 s3)."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from hornlab_search.design_intelligence import evidence as E
from hornlab_search.design_intelligence import mechanisms as M
from hornlab_search.research.literature import load_claims

REPO = Path(__file__).resolve().parents[1]

_FINDING = {"code": "COV_V_NARROW", "rule": "R-COV", "status": "observed", "plane": "v",
            "position": "band_top", "band_hz": [6300.0, 9500.0], "bins": [],
            "measure": {"unit": "deg", "n_bins": 2}, "hypotheses": [], "missing": []}

_FRONT = """---
id: {kid}
short_title: {title}
status: {status}
kind: physical_principle
statement: >
  {statement}
scope:
{scope}
does_not_apply_when: {{}}
evidence: []
review: {{by: fixture, on: 2026-12-03, level: not_independently_checked}}
code_anchors: []
supersedes: []
---

# {kid}

Fixture body.
"""


def _write_claim(root: Path, kid: str, title: str, status: str, statement: str, scope: str):
    cdir = root / "docs" / "knowledge" / "claims"
    cdir.mkdir(parents=True, exist_ok=True)
    text = _FRONT.format(kid=kid, title=title, status=status, statement=statement, scope=scope)
    (cdir / f"{kid.lower()}_fixture.md").write_text(text, encoding="utf-8")


@pytest.fixture()
def tri_root(tmp_path):
    """Three copied claim files proving the tri-state (brief step 4.5)."""
    _write_claim(tmp_path, "KX-APPLIES", "fixture applies", "supported_with_scope",
                 "Fixture claim scoped to the OSSE family inside the finding band.",
                 "  families: [osse]\n  band_hz: [6000.0, 12000.0]")
    _write_claim(tmp_path, "KX-OTHER", "fixture other family", "supported_with_scope",
                 "Fixture claim scoped to a rolled family only.",
                 "  families: [rolled_family_rect_bb_v1]\n  band_hz: [6000.0, 12000.0]")
    _write_claim(tmp_path, "KX-MISSING", "fixture missing scope", "unreviewed",
                 "Fixture claim with no scope at all.", "  {}")
    claims, problems = load_claims(tmp_path)
    assert problems == [] and len(claims) == 3
    return tmp_path, {c["id"]: c for c in claims}


def test_tri_state_applies_other_family_missing_scope(tri_root):
    root, by_id = tri_root
    band = [6300.0, 9500.0]
    appl, reason = E._applicability(by_id["KX-APPLIES"].get("scope") or {}, "OSSE", band)
    assert appl == "applies" and "family and band" in reason
    appl2, reason2 = E._applicability(by_id["KX-OTHER"].get("scope") or {}, "OSSE", band)
    assert appl2 == "does_not_apply" and "family" in reason2
    appl3, reason3 = E._applicability(by_id["KX-MISSING"].get("scope") or {}, "OSSE", band)
    assert appl3 == "unknown" and reason3


def test_regression_string_scope_claim_stays_unknown_never_raises(tmp_path):
    """Regression (2026-12-03 hardening follow-up to the HTTP 500 fix): a claim note whose
    ``scope`` is a plain string (authoring mistake; load_claims passes it through raw) must not
    crash evidence_for. The item comes back with applicability 'unknown' and a reason -- never
    upgraded to 'applies' (rulebook 02 section 3). KH-001 is used because it is a linked claim
    id (contrary for MECH_MOUTH_APERTURE), so evidence_for actually retrieves it from the tmp
    root, exactly like the copied-claim fixtures above."""
    _write_claim(tmp_path, "KH-001", "fixture string scope", "supported_with_scope",
                 "Fixture claim whose scope is a plain string instead of a mapping.",
                 "  wall-mounted reference")
    claims, problems = load_claims(tmp_path)
    assert problems == [] and len(claims) == 1
    assert isinstance(claims[0]["scope"], str)   # the malformed shape really reaches evidence
    items = E.evidence_for(_FINDING, "MECH_MOUTH_APERTURE", root=tmp_path, family="OSSE",
                           precedents=[])
    kh001 = [i for i in items if i["ref"] == "KH-001" and i["kind"] == "claim"]
    assert len(kh001) == 1                        # returned, not omitted, never raised
    it = kh001[0]
    assert it["applicability"] == "unknown" and it["applicability_reason"]
    assert it["stance"] == "contradicts"
    # a truthy non-list mounting/source scope stays DECLARED: unknown, never upgraded
    band = [6300.0, 9500.0]
    appl_m, reason_m = E._applicability(
        {"families": ["osse"], "band_hz": [6000.0, 12000.0],
         "mounting": "wall", "sources": "piston"}, "OSSE", band)
    assert appl_m == "unknown" and "mounting" in reason_m
    # an unparseable families/band value yields the unknown component: never excludes
    appl_f, reason_f = E._applicability(
        {"families": "osse", "band_hz": [6000.0, 12000.0]}, "OSSE", band)
    assert appl_f == "unknown" and reason_f


def test_review_status_is_copied_never_upgraded(tri_root):
    _, by_id = tri_root
    assert E._review_of(by_id["KX-APPLIES"].get("status")) == "reviewed"
    assert E._review_of(by_id["KX-MISSING"].get("status")) == "unreviewed"
    claims, _ = load_claims(REPO)
    by = {c["id"]: c for c in claims}
    assert E._review_of(by["KH-025"].get("status")) == "unreviewed"
    assert E._review_of(by["KH-042"].get("status")) == "unreviewed"
    assert E._review_of(by["KH-043"].get("status")) == "unreviewed"
    assert E._review_of(by["KH-016"].get("status")) == "reviewed"
    assert E._review_of(by["KH-001"].get("status")) == "reviewed"


def test_exact_ids_attached_with_version_locator_review():
    items = E.evidence_for(_FINDING, "MECH_MOUTH_APERTURE", root=REPO, family="FREEFORM",
                           precedents=[])
    kh001 = [i for i in items if i["ref"] == "KH-001"]
    assert len(kh001) == 1
    it = kh001[0]
    assert it["kind"] == "claim" and it["stance"] == "contradicts"
    assert it["review"] == "reviewed"
    assert it["version"] == hashlib.sha256((REPO / it["locator"].split(":")[0])
                                           .read_bytes()).hexdigest()
    assert it["locator"].startswith("docs/knowledge/claims/KH-001")
    assert it["applicability"] in ("applies", "unknown", "does_not_apply")
    assert it["excerpt"] and len(it["excerpt"]) <= 243
    kh015 = [i for i in items if i["ref"] == "KH-015"]
    assert kh015 and kh015[0]["stance"] == "context"
    # every item carries version, locator and a review status from the frozen vocabulary
    for i in items:
        assert set(("version", "locator", "review")) <= set(i)
        assert i["review"] in ("reviewed", "unreviewed", "superseded", "unknown")


def test_integrations_unreviewed_claim_keeps_unreviewed():
    items = E.evidence_for({"code": "COV_V_NARROW", "rule": "R-COV", "status": "observed",
                            "plane": "v", "position": "band_top",
                            "band_hz": [9500.0, 12000.0], "bins": [], "measure": {},
                            "hypotheses": [], "missing": []},
                           "MECH_CROSS_PLANE_EVENT", root=REPO, family="DIRECTIONAL_SCULPT",
                           precedents=[])
    refs = {i["ref"]: i for i in items if i["kind"] == "claim"}
    assert "KH-025" in refs and "KH-026" in refs
    assert refs["KH-025"]["review"] == "unreviewed"      # copied, never upgraded
    assert refs["KH-025"]["stance"] == "supports"


def test_negative_precedents_become_experiment_evidence():
    fake = [
        {"id": "PR-aaaaaaaaaaaaaaaa", "grade": "P2",
         "relationship": "quasi_controlled_pair",
         "child": {"key": "runs/r/designs/aaaaaaaaaaaa", "design_hash": "aaaaaaaaaaaa"},
         "edit": {"operator": "knob:g_a_v_deg", "delta": {"g_a_v_deg": 2.0}},
         "compatibility": {"family": True, "conv_key": True, "grid": True},
         "outcome": {"plane": "v", "band_hz": [6300.0, 9500.0], "metric": "main_lobe_v_deg",
                     "delta_mean": 2.4, "direction": "away_from_target"}},
        {"id": "PR-bbbbbbbbbbbbbbbb", "grade": "P3",
         "relationship": "observational_neighbor",
         "child": {"key": "runs/r/designs/bbbbbbbbbbbb", "design_hash": "bbbbbbbbbbbb"},
         "edit": {"operator": "knob:g_a_v_deg", "delta": {"g_a_v_deg": 1.0}},
         "compatibility": {"family": True},
         "outcome": {"plane": "v", "band_hz": [6300.0, 9500.0], "delta_mean": 0.01,
                     "direction": "inconclusive"}},
        {"id": "PR-cccccccccccccccc", "grade": "P2",
         "child": {"key": "runs/r/designs/cccccccccccc"},
         "edit": {}, "compatibility": {"family": True},
         "outcome": {"plane": "v", "band_hz": [6300.0, 9500.0], "direction": "toward_target"}},
    ]
    items = E.evidence_for(_FINDING, "MECH_WALL_ANGLE_PLANE", root=REPO, family="FREEFORM",
                           precedents=fake)
    exp = {i["ref"]: i for i in items if i["kind"] == "experiment"}
    assert set(exp) == {"PR-aaaaaaaaaaaaaaaa", "PR-bbbbbbbbbbbbbbbb"}
    assert exp["PR-aaaaaaaaaaaaaaaa"]["stance"] == "contradicts"
    assert exp["PR-bbbbbbbbbbbbbbbb"]["stance"] == "context"
    assert exp["PR-aaaaaaaaaaaaaaaa"]["applicability"] == "applies"   # family + band overlap
    toward = [i for i in items if i["ref"] == "PR-cccccccccccccccc"]
    assert toward == []          # toward_target precedents are not negative evidence


def test_family_card_and_law_anchors():
    osse_finding = {"code": "LOBE_DETACHED_V", "rule": "R-LOBE", "status": "observed",
                    "plane": "v", "position": "interior", "band_hz": [4000.0, 8000.0],
                    "bins": [], "measure": {}, "hypotheses": [], "missing": []}
    items = E.evidence_for(osse_finding, "MECH_TERMINATION", root=REPO, family="OSSE",
                           precedents=[])
    cards = [i for i in items if i["kind"] == "family_card"]
    # the static map carries one card per archive family code: the OSSE card for OSSE horns
    assert {c["ref"] for c in cards} == {"osse_ath"}
    assert all(c["applicability"] == "unknown" for c in cards)   # cards declare no per-horn scope
    assert all(c["version"] == hashlib.sha256(
        (REPO / c["locator"]).read_bytes()).hexdigest() for c in cards)
    laws = [i for i in items if i["kind"] == "family_law"]
    assert laws == []          # the law anchor belongs to MECH_THROAT_ENTRY, not termination
    narrow = {"code": "COV_V_NARROW", "rule": "R-COV", "status": "observed", "plane": "v",
              "position": "band_top", "band_hz": [4000.0, 8000.0], "bins": [], "measure": {},
              "hypotheses": [], "missing": []}
    items_t = E.evidence_for(narrow, "MECH_THROAT_ENTRY", root=REPO, family="OSSE", precedents=[])
    laws = [i for i in items_t if i["kind"] == "family_law"]
    assert laws and laws[0]["ref"] == "FAMILY_LAWS_section_4"
    assert laws[0]["applicability"] == "applies"                  # OSSE horn, OSSE law
    assert laws[0]["locator"].startswith("docs/knowledge/FAMILY_LAWS.md:")
    # a family with no recorded card join gets no card anchor
    items2 = E.evidence_for(osse_finding, "MECH_TERMINATION", root=REPO, family="ICW",
                            precedents=[])
    assert [i for i in items2 if i["kind"] == "family_card"] == []


def test_directional_sculpt_family_join():
    """The recorded join: directional-sculpt horns reach the directional/RX claim families."""
    finding = {"code": "COV_H_NARROW", "rule": "R-COV", "status": "observed", "plane": "h",
               "position": "band_top", "band_hz": [9500.0, 12000.0], "bins": [], "measure": {},
               "hypotheses": [], "missing": []}
    items = E.evidence_for(finding, "MECH_WAIST_POSITION", root=REPO,
                           family="DIRECTIONAL_SCULPT", precedents=[])
    kh042 = [i for i in items if i["ref"] == "KH-042" and i["kind"] == "claim"]
    assert kh042 and kh042[0]["applicability"] == "unknown"   # mounting scope: not adjudicable
    assert "family" in kh042[0]["applicability_reason"] or "mounting" in \
        kh042[0]["applicability_reason"]
    # a non-directional family is excluded by the claim's own scope
    items2 = E.evidence_for(finding, "MECH_WAIST_POSITION", root=REPO, family="OSSE",
                            precedents=[])
    kh042b = [i for i in items2 if i["ref"] == "KH-042" and i["kind"] == "claim"]
    assert kh042b and kh042b[0]["applicability"] == "does_not_apply"


def test_packet_items_are_advisory_and_capped():
    items = E.evidence_for(_FINDING, "MECH_MOUTH_APERTURE", root=REPO, family="FREEFORM",
                           precedents=[])
    packet_items = [i for i in items if i.get("advisory")]
    exact = [i for i in items if not i.get("advisory")]
    assert exact, "the verified exact-id claims must be present"
    for i in packet_items:
        assert i["kind"] in ("claim", "source", "passage")
    passages = [i for i in items if i["kind"] == "passage"]
    assert len(passages) <= E.MAX_PASSAGES
    assert all(len(i["excerpt"]) <= 243 for i in passages)
    # exact-id dedup: no ref appears both as an exact item and an advisory packet item
    exact_refs = {(i["kind"], i["ref"]) for i in exact}
    for i in packet_items:
        assert (i["kind"], i["ref"]) not in exact_refs


def test_attach_shares_packet_per_finding_but_refreshes_between_calls(tmp_path, monkeypatch):
    calls = []
    def packet(finding, root, family, metric):
        calls.append((str(root), family))
        return {"index": {"manifest_sha256": str(len(calls))}}
    monkeypatch.setattr(E, "_packet", packet)
    def finding():
        return {**_FINDING, "hypotheses": [M.hypothesis("MECH_MOUTH_APERTURE"),
                                            M.hypothesis("MECH_WALL_ANGLE_PLANE"),
                                            M.hypothesis("MECH_UNKNOWN")]}
    E.attach([finding()], root=tmp_path / "a", family="OSSE")
    E.attach([finding()], root=tmp_path / "b", family="OSSE")
    E.attach([finding()], root=tmp_path / "a", family="OSSE")
    assert calls == [(str(tmp_path / "a"), "OSSE"), (str(tmp_path / "b"), "OSSE"),
                     (str(tmp_path / "a"), "OSSE")]


def test_claims_reload_after_edit_and_are_isolated_by_root(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    scope = "  families: [osse]\n  band_hz: [6000.0, 12000.0]"
    _write_claim(a, "KH-001", "first", "unreviewed", "First claim.", scope)
    _write_claim(b, "KH-001", "second", "unreviewed", "Second claim.", scope)
    assert "First claim" in E._claims(a)[0][0]["statement"]
    assert "Second claim" in E._claims(b)[0][0]["statement"]
    _write_claim(a, "KH-001", "changed", "unreviewed", "Changed claim.", scope)
    assert "Changed claim" in E._claims(a)[0][0]["statement"]


def test_attach_omits_evidenceless_mechanisms_and_orders():
    """On the real repo the MOUTH_APERTURE links survive; on an empty root they would abstain."""
    finding = dict(_FINDING)
    finding["hypotheses"] = [
        M.hypothesis("MECH_WALL_ANGLE_PLANE"), M.hypothesis("MECH_MOUTH_APERTURE"),
        M.hypothesis("MECH_NUMERICAL_DISCRETIZATION"), M.hypothesis("MECH_UNKNOWN"),
    ]
    E.attach([finding], root=REPO, family="FREEFORM", precedents=[])
    ids = [h["mechanism_id"] for h in finding["hypotheses"]]
    assert "MECH_UNKNOWN" in ids
    # every kept hypothesis has at least one item or is numerical/unknown
    for h in finding["hypotheses"]:
        mid = h["mechanism_id"]
        if mid in ("MECH_UNKNOWN", "MECH_NUMERICAL_DISCRETIZATION"):
            continue
        assert h["evidence"] or h["contrary"], f"{mid} kept without evidence"
    mouth = [h for h in finding["hypotheses"] if h["mechanism_id"] == "MECH_MOUTH_APERTURE"][0]
    assert mouth["evidence"] and mouth["contrary"]
    # ordering: applies first, then unknown, then does_not_apply; ids inside a group
    ranks = [{"applies": 0, "unknown": 1, "does_not_apply": 2}[h["applicability"]]
             for h in finding["hypotheses"]]
    assert ranks == sorted(ranks)


def test_attach_on_empty_root_abstains(tmp_path):
    finding = dict(_FINDING)
    finding["hypotheses"] = [
        M.hypothesis("MECH_WALL_ANGLE_PLANE"), M.hypothesis("MECH_MOUTH_APERTURE"),
        M.hypothesis("MECH_NUMERICAL_DISCRETIZATION"), M.hypothesis("MECH_UNKNOWN"),
    ]
    E.attach([finding], root=tmp_path, family="OSSE", precedents=[])
    ids = [h["mechanism_id"] for h in finding["hypotheses"]]
    assert ids == ["MECH_NUMERICAL_DISCRETIZATION", "MECH_UNKNOWN"]   # abstain: no evidence

def test_frozen_advisory_claim_never_substitutes_live_text_or_upgrades_scope(tmp_path):
    # The packet is frozen A; the exact live registry carries changed B.
    claim_id = "KX-PACKET"
    _write_claim(tmp_path, claim_id, "live", "supported_with_scope", "Live changed statement B.",
                 "  families: [osse]\n  band_hz: [6000.0, 12000.0]")
    frozen = {"kind": "claim", "id": claim_id, "path": "docs/knowledge/claims/kx-packet_fixture.md",
              "line": 7, "status": "unreviewed", "statement": "Frozen statement A.",
              "scope": {"families": ["osse"], "band_hz": [100.0, 200.0]},
              "applicability": "applicable", "applicability_reason": "family matches"}
    packet = {"index": {"manifest_sha256": "frozen-revision"}, "recommended": [frozen]}
    items = E.evidence_for(_FINDING, "MECH_MOUTH_APERTURE", root=tmp_path, family="OSSE",
                           precedents=[], _packet_data=packet)
    item = next(i for i in items if i["ref"] == claim_id)
    assert item["excerpt"] == "Frozen statement A."
    assert item["version"] == "frozen-revision" and item["advisory"] is True
    assert item["review"] == "unreviewed" and item["applicability"] == "does_not_apply"
    assert item["scope_match"]["band"] is False
    (tmp_path / frozen["path"]).unlink()
    items = E.evidence_for(_FINDING, "MECH_MOUTH_APERTURE", root=tmp_path, family="OSSE",
                           precedents=[], _packet_data=packet)
    assert next(i for i in items if i["ref"] == claim_id) == item
