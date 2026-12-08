"""Agent A: hybrid evidence retrieval (di-rules-v1, rulebook 02 section 3).

Retrieval is a UNION, never an exclusive router:

1. exact claim ids verified in ``tests/data/di/diagnosis/mechanisms_verification.md`` (primary);
2. the research packet from ``research.literature.query`` with the per-code template (secondary,
   advisory: the predeclared blind floor FAILED - recall@5 0.1714 vs 0.80 with one forbidden-id
   leak - so packet evidence is labelled advisory and is never tuned on the burned set);
3. the packet's lexical passage hits, at most 5, excerpt <= 240 chars;
4. negative experiments from the caller-supplied precedent list (``away_from_target`` /
   ``inconclusive`` become ``contradicts`` / ``context``);
5. family card and FAMILY_LAWS anchors (static map).

Applicability is tri-state and never upgraded from ``unknown``. With the frozen ``evidence_for``
signature the horn side of the mounting and source components is not adjudicable, so a claim that
declares a mounting or a non-ideal source stays ``unknown`` - never ``applies``. Review status is
copied from the claim; no certainty percentage anywhere.
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path

from . import contracts as C
from . import mechanisms

#: The predeclared blind retrieval floor failed (rulebook 02 section 3): required-id recall@5
#: 0.1714 vs the 0.80 floor, one forbidden-id leak. The burned set stays a regression set; packet
#: evidence is advisory, exact claim ids and family cards are the primary source.
RETRIEVAL_ADVISORY = True
RETRIEVAL_FLOOR = 0.80
MAX_PASSAGES = 5
EXCERPT_WIDTH = 240

#: Archive family code -> (card path, card name). Recorded joins only: the knowledge README maps
#: OSSE/R-OSSE/ATH to osse_ath, Keele/biradial to biradial, morphs/rolled to experimental_morphs,
#: directional sculpt / RX-style to directional_sculpt_rx. FREEFORM is the generic grid family
#: (its rows are built by many constructions), so it has no single card and stays unknown.
_FAMILY_CARDS = {
    "OSSE": ("docs/knowledge/typologies/osse_ath.md", "osse_ath"),
    "R-OSSE": ("docs/knowledge/typologies/osse_ath.md", "osse_ath"),
    "ath_reference": ("docs/knowledge/typologies/osse_ath.md", "osse_ath"),
    "DIRECTIONAL_SCULPT": ("docs/knowledge/typologies/directional_sculpt_rx.md",
                           "directional_sculpt_rx"),
}
_FAMILY_LAWS_SECTION = ("docs/knowledge/FAMILY_LAWS.md", "## 4. OSSE throat-coupling locks",
                        "FAMILY_LAWS_section_4")

_UNSET = object()
_SHA_CACHE: dict[tuple, str] = {}
_SHA_CACHE_MAX = 1024


# --------------------------------------------------------------------------- small helpers

def _norm(name) -> str:
    return str(name or "").strip().lower().replace("-", "_").replace(" ", "_")


def _absent_list(x):
    """A recorded list-typed field: the list itself, else [] (absent). Used where PRESENCE is
    not itself meaningful (families/band_hz): an unparseable value then yields the conservative
    'unknown' component -- never an exclusion, never an upgrade (rulebook 02 section 3)."""
    return x if isinstance(x, list) else []


def _declared_list(x):
    """A recorded list-typed field whose PRESENCE changes the tri-state (mounting/sources): the
    list itself; [] when absent; a truthy non-list stays a declared-but-unparseable single item
    so a malformed declaration can never upgrade ``unknown`` to ``applies``."""
    if isinstance(x, list):
        return x
    return [] if not x else [x]


def _sha_file(path: Path) -> str | None:
    """sha256 of one file, cached by (path, mtime_ns, size) so repeat evidence calls re-read nothing."""
    p = Path(path)
    try:
        st = p.stat()
        key = (str(p), st.st_mtime_ns, st.st_size)
    except OSError:
        return None
    hit = _SHA_CACHE.get(key)
    if hit is None:
        try:
            hit = hashlib.sha256(p.read_bytes()).hexdigest()
        except OSError:
            return None
        if len(_SHA_CACHE) >= _SHA_CACHE_MAX:
            _SHA_CACHE.pop(next(iter(_SHA_CACHE)))
        _SHA_CACHE[key] = hit
    return hit


def _review_of(status) -> str:
    """Copy the claim's own status into the frozen REVIEW_STATUS vocabulary, never upgraded."""
    s = _norm(status)
    if "unreviewed" in s:
        return "unreviewed"
    if "superseded" in s:
        return "superseded"
    if s in ("supported_with_scope", "source_verified", "reviewed"):
        return "reviewed"
    return "unknown" if s else "unknown"


def _excerpt(text, width: int = EXCERPT_WIDTH) -> str:
    flat = " ".join(str(text or "").split())
    return flat[:width] + ("..." if len(flat) > width else "")


def _family_component(horn_family: str, scope_families) -> str:
    """match / excludes / unknown for the family component (recorded joins only).

    Bases (docs/knowledge): OSSE<->osse; R-OSSE<->*rosse*; DIRECTIONAL_SCULPT <-> directional_* /
    rx_inspired* / sculpted_rosse* (the directional_sculpt_rx card is cited by the directional
    throat claims and KH-024/025 name the directional-sculpt v2 kernel); ath_reference<->exact.
    FREEFORM and '?' are the generic grid codes: the construction is not in the code, so the
    component is unknown, never excludes.
    """
    toks = [_norm(f) for f in (scope_families or []) if _norm(f)]
    if not toks:
        return "unknown"
    h = _norm(horn_family)
    if h in ("freeform", "?", ""):
        return "unknown"
    if h == "osse":
        return "match" if any(t == "osse" for t in toks) else "excludes"
    if h == "r_osse":
        return "match" if any("rosse" in t for t in toks) else "excludes"
    if h == "icw":
        return "match" if any(t == "icw" for t in toks) else "excludes"
    if h == "ath_reference":
        return "match" if any(t == "ath_reference" for t in toks) else "excludes"
    if h == "directional_sculpt":
        ok = any(t.startswith(("directional_", "rx_inspired", "sculpted_rosse")) for t in toks)
        return "match" if ok else "excludes"
    return "match" if any(t == h for t in toks) else "excludes"


def _band_component(scope_band, finding_band) -> str:
    """match / excludes / unknown: overlap of at least half the finding band's octave span."""
    try:
        s_lo, s_hi = float(scope_band[0]), float(scope_band[1])
        f_lo, f_hi = float(finding_band[0]), float(finding_band[1])
    except (TypeError, ValueError, IndexError):
        return "unknown"
    if not (s_lo < s_hi and f_lo < f_hi):
        return "unknown"
    overlap = min(s_hi, f_hi) - max(s_lo, f_lo)
    if overlap <= 0.0:
        return "excludes"
    span = math.log2(f_hi / f_lo) if f_lo > 0 else 0.0
    if span <= 0.0:
        return "unknown"
    half_span = span / 2.0
    overlap_oct = math.log2(min(s_hi, f_hi) / max(s_lo, f_lo)) if max(s_lo, f_lo) > 0 else 0.0
    return "match" if overlap_oct + 1e-9 >= half_span else "excludes"


def _applicability(scope, horn_family: str, finding_band) -> tuple[str, str]:
    """Tri-state per rulebook 02 section 3. Never upgrades unknown to applies.

    With the frozen signature the horn's mounting is not passed, so a claim that DECLARES a
    mounting stays unknown (its horn side cannot be adjudicated here). A declared source matches
    only the archive's ideal axisymmetric source class (rulebook section 0); literature-only
    source scopes stay unknown. A non-dict scope (a claim note that stored a string path or
    prose where a mapping was expected) counts as absent, never a crash.
    """
    scope = scope if isinstance(scope, dict) else {}
    fam = _family_component(horn_family, _absent_list(scope.get("families")))
    band = _band_component(_absent_list(scope.get("band_hz")), finding_band)
    mount_scope = _declared_list(scope.get("mounting"))
    src_scope = _declared_list(scope.get("sources"))
    mount = "unknown" if mount_scope else "undeclared"
    src_tokens = [_norm(s) for s in src_scope]
    if not src_tokens:
        src = "undeclared"
    elif all(("ideal" in t or "piston" in t or "cap" in t) for t in src_tokens):
        src = "match"          # the archive's own source class (rulebook section 0)
    else:
        src = "unknown"        # literature/measured sources: horn side not adjudicable
    for name, comp in (("family", fam), ("band", band)):
        if comp == "excludes":
            return "does_not_apply", f"{name} scope does not include this horn/finding"
    if fam == "match" and band == "match" and mount == "undeclared" and src in ("undeclared", "match"):
        return "applies", "family and band scope match; no unadjudicable mounting/source scope"
    reasons = []
    if fam != "match":
        reasons.append("family scope unknown for this code" if fam == "unknown" else "family")
    if band != "match":
        reasons.append("band overlap not established")
    if mount == "unknown":
        reasons.append("mounting scope declared but the horn side is not adjudicable here")
    if src == "unknown":
        reasons.append("source scope is not the archive's ideal-source class")
    return "unknown", "; ".join(reasons) or "scope not established"


# --------------------------------------------------------------------------- sources

def _claims(root: Path):
    """Read current claims; callers may share them within one attachment."""
    from ..research.literature import load_claims
    return load_claims(Path(root))


def _packet(finding: dict, root: Path, family: str, metric: str) -> dict | None:
    """The current research packet for the finding's template text."""
    from ..research.literature import query
    text = _template_text(finding)
    if not text:
        return None
    try:
        return query(text, root=Path(root), family=family or None, metric=metric or None,
                     limit=8)
    except Exception:  # noqa: BLE001 - a failed packet is typed, never raised to the caller
        return {"found": False, "recommended": [], "contrary": [], "readiness": None,
                "warnings": ["packet query failed: typed empty"]}


_TEMPLATE_METRIC = {"COV": "beamwidth", "LOBE": "beamwidth", "LOAD": "loading",
                    "REZ": "loading", "DI": "directivity_index"}


def _template_text(finding: dict) -> str:
    """The constant per-code template (rulebook 02 section 3), filled from the finding only."""
    code = str(finding.get("code") or "")
    band = finding.get("band_hz") or [None, None]
    lo, hi = band[0], band[1]
    if lo is None or hi is None:
        return ""
    family = finding.get("family") or ""
    position = finding.get("position") or ""
    plane = finding.get("plane")
    plane_word = {"h": "horizontal", "v": "vertical"}.get(plane, "")
    span = f"{lo:g}-{hi:g} Hz"
    if code in ("COV_H_NARROW", "COV_V_NARROW"):
        return f"{family} horn {plane_word} beamwidth narrower than target {span} {position}"
    if code in ("COV_H_WIDE", "COV_V_WIDE"):
        return f"{family} horn {plane_word} beamwidth wider than target {span} {position}"
    if code.startswith("LOBE_DETACHED"):
        return f"{family} horn detached side lobe off-axis {span} mouth termination"
    if code in ("LOAD_DEFICIT", "LOAD_ONSET_LATE"):
        return f"{family} horn throat loading Re(z) below threshold {span}"
    if code == "REZ_RIPPLE":
        return f"{family} horn throat impedance ripple reflection {span}"
    if code.startswith("DI_"):
        return f"{family} horn directivity index slope roughness {span}"
    return ""


def _packet_metric(finding: dict) -> str:
    code = str(finding.get("code") or "")
    for stem, metric in _TEMPLATE_METRIC.items():
        if code.startswith(stem):
            return metric
    return ""


def _claim_item(claim: dict, *, stance: str, root: Path, horn_family: str, finding_band,
                version: str | None, advisory: bool) -> dict:
    appl, reason = _applicability(claim.get("scope"), horn_family, finding_band)
    path = claim.get("path")
    line = claim.get("line")
    locator = f"{path}:{line}" if path and line else path
    item = {
        "ref": claim.get("id"), "kind": "claim", "stance": stance,
        "review": _review_of(claim.get("status")), "version": version, "locator": locator,
        "excerpt": _excerpt(claim.get("statement")),
        "applicability": appl, "applicability_reason": reason,
        "scope_match": {"family": None, "mounting": None, "source": None, "band": None},
    }
    item["scope_match"] = _scope_match_fields(claim.get("scope"), horn_family, finding_band)
    if advisory:
        item["advisory"] = True
    return item


def _scope_match_fields(scope, horn_family: str, finding_band) -> dict:
    scope = scope if isinstance(scope, dict) else {}
    fam = _family_component(horn_family, _absent_list(scope.get("families")))
    band = _band_component(_absent_list(scope.get("band_hz")), finding_band)
    mount = _declared_list(scope.get("mounting"))
    src = [_norm(s) for s in _declared_list(scope.get("sources"))]
    src_ideal = bool(src) and all(
        ("ideal" in t or "piston" in t or "cap" in t) for t in src)
    return {"family": (fam == "match") if fam != "unknown" else None,
            "mounting": True if mount else None,
            "source": (src_ideal or None) if src else None,
            "band": (band == "match") if band != "unknown" else None}


# --------------------------------------------------------------------------- union

def evidence_for(finding: dict, mechanism_id: str, *, root, family: str,
                 precedents: list, with_packet: bool = True,
                 _packet_data=_UNSET, _claims_data=_UNSET) -> list[dict]:
    """Evidence items for one mechanism of one finding: the five-source union of 02 section 3.

    ``with_packet=False`` skips the advisory packet layer (sources 2-3) for findings that do not
    drive interventions; the exact-id claims, cards and law anchors (the primary sources) are
    always retrieved.
    """
    root = Path(root)
    entry = mechanisms.get(mechanism_id)
    band = finding.get("band_hz") or []
    horn_family = str(family or finding.get("family") or "")
    items: list[dict] = []

    # 1. verified exact ids: claims from the live claim files (primary source).
    claims = _claims(root) if _claims_data is _UNSET else _claims_data
    claims_by_id = {c["id"]: c for c in (claims[0] or [])}
    for link in entry["candidate_support"] + entry["candidate_contrary"]:
        if link.get("kind") != "claim":
            continue
        claim = claims_by_id.get(link["ref"])
        if claim is None:
            continue
        version = _sha_file(root / claim["path"]) if claim.get("path") else None
        items.append(_claim_item(claim, stance=link.get("stance", "supports"), root=root,
                                 horn_family=horn_family, finding_band=band, version=version,
                                 advisory=False))

    # 5. family card and law anchors (verified card/law links only).
    for link in entry["candidate_support"] + entry["candidate_contrary"]:
        if link.get("kind") == "family_card":
            card = _FAMILY_CARDS.get(horn_family)
            if card is None or card[1] != link["ref"]:
                continue
            path = root / card[0]
            version = _sha_file(path)
            if version is None:
                continue                     # no card file in this root: no anchor survives
            items.append({
                "ref": card[1], "kind": "family_card", "stance": link.get("stance", "supports"),
                "review": "unknown", "version": version, "locator": card[0], "excerpt": None,
                "applicability": "unknown",
                "applicability_reason": "card anchor: family-level navigation, no per-horn scope",
                "scope_match": {"family": None, "mounting": None, "source": None, "band": None},
            })
        elif link.get("kind") == "family_law":
            law = _law_anchor(root, horn_family)
            if law is not None:
                items.append(law)

    # 2. + 3. the research packet (secondary, advisory): claims, sources, passages. Skipped for
    # MECH_UNKNOWN: its meaning is "no mechanism has applicable evidence", so advisory packet
    # context must not dress it up.
    packet = None
    if with_packet and mechanism_id != "MECH_UNKNOWN":
        packet = (_packet(finding, root, horn_family, _packet_metric(finding))
                  if _packet_data is _UNSET else _packet_data)
    if packet is not None:
        index_meta = packet.get("index") if isinstance(packet.get("index"), dict) else {}
        version = index_meta.get("manifest_sha256")
        mapped = {"applicable": "applies", "incompatible": "does_not_apply", "unknown": "unknown"}
        exact_refs = {(i["kind"], str(i["ref"])) for i in items}
        seen: set[tuple] = set()
        for bucket, stance in (("recommended", "supports"), ("contrary", "contradicts"),
                               ("historical", "context")):
            for rec in _absent_list(packet.get(bucket)):
                if not isinstance(rec, dict):
                    continue
                kind = rec.get("kind")
                ref = rec.get("id") or rec.get("path")
                key = (kind, str(ref), bucket)
                if key in seen or ref is None:
                    continue
                seen.add(key)
                if kind == "claim":
                    if ("claim", str(rec.get("id"))) in exact_refs:
                        continue        # the verified exact-id item is the authoritative one
                    # A frozen packet's claim is the record whose manifest we cite.
                    # Never substitute a live claim (which may be edited or deleted).
                    # Exact-id items above deliberately use the live file and its own SHA.
                    item = _claim_item(rec, stance=stance, root=root, horn_family=horn_family,
                                       finding_band=band, version=version, advisory=True)
                    if rec.get("applicability") is not None:
                        packet_scope = mapped.get(str(rec["applicability"]), "unknown")
                        local_scope = item["applicability"]
                        # The packet judges family scope; DI also checks band/source/mounting.
                        # The weaker or contradictory result must never be promoted.
                        if "does_not_apply" in (packet_scope, local_scope):
                            item["applicability"] = "does_not_apply"
                        elif packet_scope == local_scope == "applies":
                            item["applicability"] = "applies"
                        else:
                            item["applicability"] = "unknown"
                        item["applicability_reason"] = (
                            f"DI: {item['applicability_reason']}; packet: "
                            f"{rec.get('applicability_reason') or packet_scope}")
                    items.append(item)
                elif kind == "passage":
                    items.append({
                        "ref": str(rec.get("path")), "kind": "passage", "stance": "context",
                        "review": "unknown", "version": version,
                        "locator": f"{rec.get('path')}:{rec.get('line')}",
                        "excerpt": _excerpt(rec.get("excerpt")),
                        "applicability": "unknown",
                        "applicability_reason": "lexical passage hit: no structured scope",
                        "scope_match": {"family": None, "mounting": None, "source": None,
                                        "band": None},
                        "advisory": True,
                    })
                elif kind == "source":
                    items.append({
                        "ref": str(rec.get("id")), "kind": "source", "stance": stance,
                        "review": "unknown", "version": version,
                        "locator": rec.get("path"), "excerpt": _excerpt(rec.get("title")),
                        "applicability": "unknown",
                        "applicability_reason": "source record: scope lives in its claims",
                        "scope_match": {"family": None, "mounting": None, "source": None,
                                        "band": None},
                        "advisory": True,
                    })
        passages = [i for i in items if i["kind"] == "passage"]
        if len(passages) > MAX_PASSAGES:
            drop = {i["locator"] for i in passages[MAX_PASSAGES:]}
            items = [i for i in items if i["kind"] != "passage" or i["locator"] not in drop]

    # 4. negative experiments from the caller's precedent list.
    for p in precedents or []:
        if not isinstance(p, dict):
            continue
        outcome = p.get("outcome")
        outcome = outcome if isinstance(outcome, dict) else {}
        direction = outcome.get("direction")
        if direction not in ("away_from_target", "inconclusive"):
            continue
        items.append({
            "ref": p.get("id"), "kind": "experiment",
            "stance": "contradicts" if direction == "away_from_target" else "context",
            "review": "unknown", "version": None,
            "locator": str(p.get("child") or {}).split("'")[0] or None,
            "excerpt": _excerpt(str(p.get("edit") or "")),
            "applicability": _precedent_applicability(p, horn_family, band),
            "applicability_reason": "precedent outcome direction on the finding's plane/band",
            "scope_match": {"family": None, "mounting": None, "source": None, "band": None},
        })
    return items


def _precedent_applicability(precedent: dict, horn_family: str, finding_band) -> str:
    compat = precedent.get("compatibility")
    compat = compat if isinstance(compat, dict) else {}
    outcome = precedent.get("outcome")
    outcome = outcome if isinstance(outcome, dict) else {}
    band = _absent_list(outcome.get("band_hz"))
    fam_ok = compat.get("family")
    band_ok = _band_component(band, finding_band)
    if fam_ok is False or band_ok == "excludes":
        return "does_not_apply"
    if fam_ok and band_ok == "match":
        return "applies"
    return "unknown"


def _law_anchor(root: Path, horn_family: str):
    path = root / _FAMILY_LAWS_SECTION[0]
    text = None
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    marker = _FAMILY_LAWS_SECTION[1]
    idx = text.find(marker)
    if idx < 0:
        return None
    line = text.count("\n", 0, idx) + 1
    fam = _family_component(horn_family, ("osse", "rosse"))
    return {
        "ref": _FAMILY_LAWS_SECTION[2], "kind": "family_law", "stance": "supports",
        "review": "unknown", "version": _sha_file(path),
        "locator": f"{_FAMILY_LAWS_SECTION[0]}:{line}",
        "excerpt": _excerpt("throat_hv_ratio couples the two planes (k_H = rho^(1/2), "
                            "k_V = rho^(-1/2)); the round coupling locks reshape the throat"),
        "applicability": "applies" if fam == "match" else
                         ("does_not_apply" if fam == "excludes" else "unknown"),
        "applicability_reason": "OSSE throat-coupling locks (FAMILY_LAWS section 4)",
        "scope_match": {"family": fam == "match" if fam != "unknown" else None,
                        "mounting": None, "source": None, "band": None},
    }


# --------------------------------------------------------------------------- attachment

def attach(findings: list[dict], *, root, family: str, precedents: list | None = None) -> None:
    """Fill every hypothesis's evidence/contrary, set applicability, order and omit (in place).

    Omission rule (rulebook 02 section 2): a mechanism with no surviving evidence item is shown
    only when it is MECH_NUMERICAL_DISCRETIZATION, MECH_SOURCE_MODAL_LIMIT or MECH_UNKNOWN.
    Order: applies, then unknown, then does_not_apply; inside a group by reviewed-supporting
    count (desc), then id. Never a likelihood.
    """
    from ..research.literature import query_batch
    with query_batch(Path(root)):
        _attach_batch(findings, root=root, family=family, precedents=precedents)


def _attach_batch(findings, *, root, family, precedents):
    claims = _claims(Path(root)) if findings else ([], [])
    for finding in findings:
        hypotheses = finding.get("hypotheses") or []
        # The advisory packet layer runs only for findings that drive interventions (observed,
        # counted codes): it is secondary evidence and each query re-reads the corpus, so the
        # 01 section 2 cold-call budget bounds how many run per improve call.
        packet_ok = finding.get("status") == "observed" and \
            finding.get("code") not in mechanisms.NOT_COUNTED_CODES
        packet = (_packet(finding, Path(root), str(family or finding.get("family") or ""),
                          _packet_metric(finding))
                  if packet_ok and any(h.get("mechanism_id") != "MECH_UNKNOWN"
                                       for h in hypotheses) else None)
        for h in hypotheses:
            mid = h.get("mechanism_id")
            items = evidence_for(finding, mid, root=root, family=family,
                                 precedents=precedents or [], with_packet=packet_ok,
                                 _packet_data=packet, _claims_data=claims)
            h["evidence"] = [i for i in items if i["stance"] in ("supports", "context")]
            h["contrary"] = [i for i in items if i["stance"] == "contradicts"]
            h["applicability"], h["applicability_reason"] = _hypothesis_applicability(
                h, finding.get("code") or "")
        kept = []
        for h in hypotheses:
            mid = h.get("mechanism_id")
            if not h["evidence"] and not h["contrary"] and mid not in (
                    "MECH_NUMERICAL_DISCRETIZATION", "MECH_SOURCE_MODAL_LIMIT", "MECH_UNKNOWN"):
                continue  # abstain: no surviving evidence item (rulebook 02 section 2)
            kept.append(h)
        kept.sort(key=_hypothesis_order)
        finding["hypotheses"] = kept


def _hypothesis_applicability(h: dict, code: str) -> tuple[str, str]:
    """The hypothesis takes the supporting item with the strongest value (rulebook 02 section 2)."""
    order = {"applies": 0, "unknown": 1, "does_not_apply": 2}
    supporting = h.get("evidence") or []
    leading, leading_item = None, None
    for item in supporting:
        a = item.get("applicability") or "unknown"
        if leading is None or order.get(a, 1) < order.get(leading, 1):
            leading, leading_item = a, item
    if leading is None:
        return "unknown", "no supporting evidence item"
    return leading, leading_item.get("applicability_reason") or "supporting item's applicability"


def _hypothesis_order(h: dict):
    rank = {"applies": 0, "unknown": 1, "does_not_apply": 2}.get(h.get("applicability"), 1)
    n_reviewed = sum(1 for i in (h.get("evidence") or []) if i.get("review") == "reviewed")
    return (rank, -n_reviewed, str(h.get("mechanism_id")))
