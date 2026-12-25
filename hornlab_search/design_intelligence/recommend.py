"""Agent A: ranked investigations (di-rules-v1, rulebook 02 section 6).

The order the types are considered and the lexicographic ranking key are the rulebook's own;
nothing here is a scalar score. Geometry investigations exist only for observed findings whose
hypotheses include a mechanism with ``applies`` or ``unknown`` evidence and a geometry role that
some operator with ``active`` or ``conditional`` authority carries; everything else the operator
catalog returns is listed under ``omitted`` with its reason. ``why`` sentences are built from
fields only (templates, no free generation).
"""

from __future__ import annotations

from . import contracts as C
from . import mechanisms

TOP_THIRD = 2.0 / 3.0

#: codes that never drive an intervention (method notes / trade-offs; shared with diagnose)
_NOT_COUNTED_CODES = mechanisms.NOT_COUNTED_CODES

_EVIDENCE_TIER = {"applies": {True: 3, False: 2}, "unknown": {True: 1, False: 1}}
_GRADE_RANK = {"P1": 0, "P2": 1, "P3": 2, "P4": 3}
_AUTHORITY_RANK = {"active": 0, "conditional": 1}
_ROUTE_RANK = {"changed_child_run": 0, "exact_parent_refine": 1,
               "changed_child_preview_only": 2, "s8_hybrid_card": 3}
_TYPE_BY_ID_STEM = (("s8:", "two_parent_hybrid"), ("xfam:", "cross_family_seed"),
                   ("edit:", "record_edit_preview"), ("knob:", "registered_knob"))

_MAX_GEOMETRY = 3


def _fin(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v


def _goal_band(goal: dict):
    band = goal.get("band_hz") or [None, None]
    lo, hi = _fin(band[0]), _fin(band[1])
    return (lo, hi) if lo is not None and hi is not None and lo < hi else None


def _is_hf(finding: dict, band) -> bool:
    """Overlaps the top third of the goal band in octaves (rulebook section 6)."""
    fb = finding.get("band_hz") or []
    f_lo, f_hi = _fin(fb[0] if len(fb) else None), _fin(fb[1] if len(fb) > 1 else None)
    if f_lo is None or f_hi is None or band is None:
        return False
    lo, hi = band
    top_lo = lo * (hi / lo) ** TOP_THIRD
    return f_hi >= top_lo and f_lo <= hi


def _evidence_hypotheses(finding: dict) -> list[dict]:
    out = []
    for h in finding.get("hypotheses") or []:
        if h.get("evidence") or h.get("contrary"):
            out.append(h)
    return out


def _roles_of(hypotheses: list[dict]) -> list[str]:
    roles: list[str] = []
    for h in hypotheses:
        entry = mechanisms.get(h.get("mechanism_id"))
        for r in entry.get("roles") or ():
            if r not in roles:
                roles.append(r)
    return roles


def _geometry_gate(finding: dict) -> list[str]:
    """Roles of evidence-bearing mechanisms whose applicability is applies or unknown."""
    roles: list[str] = []
    for h in _evidence_hypotheses(finding):
        if h.get("applicability") not in ("applies", "unknown"):
            continue
        entry = mechanisms.get(h.get("mechanism_id"))
        for r in entry.get("roles") or ():
            if r not in roles:
                roles.append(r)
    return roles


def _contrary_count(finding: dict, mechanism_ids: list[str]) -> int:
    n = 0
    for h in finding.get("hypotheses") or []:
        if h.get("mechanism_id") in mechanism_ids:
            n += sum(1 for i in (h.get("contrary") or []))
    return n


def _evidence_tier(finding: dict, mechanism_ids: list[str]) -> int:
    tier = 0
    for h in finding.get("hypotheses") or []:
        if h.get("mechanism_id") not in mechanism_ids:
            continue
        for item in h.get("evidence") or []:
            appl = item.get("applicability") or "unknown"
            reviewed = item.get("review") == "reviewed"
            tier = max(tier, _EVIDENCE_TIER.get(appl, {}).get(reviewed, 1))
    return tier


def _arm_count(route: str) -> int:
    """Solved arms of the default plan for this route (baseline never solves)."""
    control = 0 if route in ("exact_parent_refine", "not_supported") else 1
    return 2 + control + 1            # two treatment doses, the control, one remesh-noise arm


def _authority_ok(status) -> bool:
    return status in _AUTHORITY_RANK


def _item(snap, root, obs_ref, diagnosis, *, itype, addresses, mechanism_ids, operator,
          authority, feasibility, precedents, expected, contrary_count, cost, rank_key, why,
          actions) -> dict:
    return C.make_investigation_item({
        "id": "", "type": itype, "addresses": list(addresses),
        "mechanism_ids": list(mechanism_ids), "operator": operator,
        "authority": authority, "feasibility": feasibility, "precedents": precedents,
        "expected": expected, "contrary_count": int(contrary_count),
        "cost_class": f"screen_solves:{cost}", "rank_key": rank_key, "why": why,
        "actions": actions,
    })


def _zero_precedents() -> dict:
    return {"by_grade": {"P1": 0, "P2": 0, "P3": 0, "P4": 0},
            "by_direction": {"toward_target": 0, "away_from_target": 0, "mixed": 0,
                             "inconclusive": 0, "not_measured": 0}}


def _leading_grade(summary: dict) -> str | None:
    by_grade = (summary or {}).get("by_grade") or {}
    for grade in ("P1", "P2", "P3", "P4"):
        if int(by_grade.get(grade) or 0) > 0:
            return grade
    return None


def _verify_first_item(snap, obs_ref, goal, findings) -> dict | None:
    if obs_ref.get("tier") != "screen":
        return None
    band = _goal_band(goal)
    hf = [f for f in findings
          if f.get("status") == "observed" and f.get("code") not in _NOT_COUNTED_CODES
          and _is_hf(f, band)]
    evidence_mids = set()
    for f in findings:
        if f.get("status") != "observed" or f.get("code") in _NOT_COUNTED_CODES:
            continue
        for h in _evidence_hypotheses(f):
            evidence_mids.add(h.get("mechanism_id"))
    only_numerical = evidence_mids == {"MECH_NUMERICAL_DISCRETIZATION"}
    if not hf and not only_numerical:
        return None
    addresses = [f["id"] for f in hf]
    why = ("screen-fidelity solve with an observed finding in the top third of the band"
           if hf else
           "screen-fidelity solve; the only evidence-bearing mechanism is mesh resolution")
    return _item(snap, None, obs_ref, {}, itype="verify_first", addresses=addresses,
                 mechanism_ids=["MECH_NUMERICAL_DISCRETIZATION"] if only_numerical else [],
                 operator=None,
                 authority={"status": "not_computed"},
                 feasibility={"route": "not_supported", "parent_seed_gate": None,
                              "size_policy": "unknown", "feasible_unit_step": None,
                              "notes": ["the existing Verify flow provides the repeat"]},
                 precedents=_zero_precedents(),
                 expected={"direction": "verify_fidelity_repeat",
                           "tradeoffs": ["HF findings need a verify-fidelity repeat before "
                                         "any geometry change"]},
                 contrary_count=0, cost=1,
                 rank_key={"evidence": 0, "precedent": None, "authority": "not_computed",
                           "route": "not_supported", "contrary": 0, "cost": 1},
                 why=why,
                 actions={"precedents": False, "preview": False, "plan": False, "draft": False})


_COLLECT_TEXT = {
    "isolated_bins": "adjacent stored frequencies around the isolated bin",
    "band_support_failed": "a denser stored frequency grid across the band",
    "no_coverage_tolerance_in_goal": "an explicit numeric coverage tolerance in the goal",
    "censored_bins_indeterminate": "a stored width whose -6 dB crossing is resolved "
                                   "(the stored width is only a lower bound)",
    "width_array_absent": "the width array for the declared basis (features at verify fidelity)",
    "fewer_than_3_stored_di_bins": "at least three stored in-band DI bins",
    "di_cuts_estimate": "a balloon-integral DI at verify fidelity",
    "no_re_z": "a stored throat impedance Re(z) array",
    "no_consecutive_finite_samples_in_band": "consecutive finite in-band impedance samples",
    "evaluation_band_outside_sampled_support": "stored impedance samples across the band",
    "onset_unresolved": "an impedance grid whose log-gaps resolve the onset run",
    "no_applicable_bins": "stored bins at or above the plane's onset",
    "no_coverage_target_in_goal": "a coverage target for this plane in the goal",
}
#: Reported on the finding, but not turned into a "go and solve this again" item: nearly every search grid is too coarse for
#: the ripple check, and on the 32 horns that have a fine sweep the search grid put the throat load at most 0.9 dB off
#: (docs/research/THROAT_RESONANCE_2026-12-24.md).
_NOT_WORTH_A_SOLVE = {"grid_too_coarse_for_ripple"}


def _collect_items(findings) -> list[dict]:
    out = []
    for f in findings:
        if f.get("status") not in ("incomplete", "unsupported"):
            continue
        missing = [m for m in f.get("missing") or [] if m not in _NOT_WORTH_A_SOLVE]
        if not missing:
            continue
        names = [_COLLECT_TEXT.get(m, m) for m in missing]
        why = f"{f.get('code')}: " + "; ".join(dict.fromkeys(names))
        out.append(_item(None, None, {}, {}, itype="collect_data", addresses=[f["id"]],
                         mechanism_ids=[], operator=None,
                         authority={"status": "not_computed"},
                         feasibility={"route": "not_supported", "parent_seed_gate": None,
                                      "size_policy": "unknown", "feasible_unit_step": None,
                                      "notes": []},
                         precedents=_zero_precedents(),
                         expected={"direction": "not_measured",
                                   "tradeoffs": ["collecting data changes no geometry"]},
                         contrary_count=0, cost=0,
                         rank_key={"evidence": 0, "precedent": None,
                                   "authority": "not_computed", "route": "not_supported",
                                   "contrary": 0, "cost": 0},
                         why=why,
                         actions={"precedents": False, "preview": False, "plan": False,
                                  "draft": False}))
    return out


def _type_of(operator_id: str) -> str:
    for stem, itype in _TYPE_BY_ID_STEM:
        if str(operator_id).startswith(stem):
            return itype
    return "registered_knob"


def _why_sentence(finding, operator, summary, mechanism_ids) -> str:
    auth = operator.get("authority") or {}
    status = auth.get("status")
    rms = auth.get("rms_mm_per_unit")
    label = operator.get("label") or operator.get("id")
    grade = _leading_grade(summary or {})
    n = int((summary or {}).get("n") or 0)
    bits = [f"{label} carries {status} geometric authority at this horn"]
    if rms is not None:
        bits.append(f"{rms:g} mm RMS wall displacement per unit step")
    bits.append(f"addressing {finding.get('code')}")
    if grade:
        bits.append(f"{n} precedent(s) incl. {grade}")
    else:
        bits.append("no graded precedent in the index")
    return "; ".join(bits) + "."


def investigations(snap, root, diagnosis: dict, *, operators_fn, precedents_fn) -> dict:
    """The ``di-investigations-v1`` DTO for one diagnosis (rulebook 02 section 6)."""
    obs_ref = diagnosis.get("observation") or {}
    goal = diagnosis.get("goal") or {}
    findings = diagnosis.get("findings") or []
    items: list[dict] = []
    omitted: list[dict] = []
    seen_omitted: set[str] = set()

    vf = _verify_first_item(snap, obs_ref, goal, findings)
    if vf is not None:
        items.append(vf)
    items.extend(_collect_items(findings))

    geometry: list[dict] = []
    gate: list[tuple[dict, list[str]]] = []
    union_roles: list[str] = []
    for f in findings:
        if f.get("status") != "observed" or f.get("code") in _NOT_COUNTED_CODES:
            continue
        roles = _geometry_gate(f)
        if not roles:
            continue
        gate.append((f, roles))
        for r in roles:
            if r not in union_roles:
                union_roles.append(r)
    ops_by_id: dict[str, dict] = {}
    if union_roles:
        try:
            ops = operators_fn(snap, root, obs_ref, union_roles) or []
        except C.DIError:
            ops = []
        for op in ops:
            if isinstance(op, dict) and op.get("id"):
                ops_by_id[str(op["id"])] = op
    for f, roles in gate:
        for op_id, op in sorted(ops_by_id.items()):
            if op.get("role") not in roles:
                continue
            auth = op.get("authority") or {}
            status = auth.get("status")
            if not _authority_ok(status):
                reason = auth.get("reason") or f"authority {status}"
                if op_id not in seen_omitted:
                    seen_omitted.add(op_id)
                    omitted.append({"operator": op_id, "reason": reason})
                continue
            route = (op.get("feasibility") or {}).get("route") or "not_supported"
            mechanism_ids = [h.get("mechanism_id") for h in _evidence_hypotheses(f)
                             if h.get("mechanism_id") and
                             op.get("role") in mechanisms.get(h["mechanism_id"]).get("roles", ())]
            mechanism_ids = list(dict.fromkeys(mechanism_ids))
            try:
                summary = precedents_fn(snap, root, obs_ref, finding=f, operator_id=op_id) or {}
            except C.DIError:
                summary = {}
            grade = _leading_grade(summary)
            contrary = _contrary_count(f, mechanism_ids)
            cost = _arm_count(route)
            tier = _evidence_tier(f, mechanism_ids)
            tradeoffs = [f"{i.get('ref')} qualifies this mechanism ({i.get('stance')})"
                         for h in f.get("hypotheses") or []
                         if h.get("mechanism_id") in mechanism_ids
                         for i in (h.get("contrary") or [])]
            geometry.append(_item(
                snap, root, obs_ref, diagnosis, itype=_type_of(op_id), addresses=[f["id"]],
                mechanism_ids=mechanism_ids,
                operator={"id": op_id, "version": op.get("version"), "family": op.get("family"),
                          "knob": op.get("knob"), "unit": op.get("unit"), "role": op.get("role"),
                          "parent_value": op.get("parent_value"),
                          "doses": list(op.get("doses") or []),
                          "dose_basis": op.get("dose_basis"), "hard_lo": op.get("hard_lo"),
                          "hard_hi": op.get("hard_hi"), "source_span": op.get("source_span")},
                authority={"status": status, "rms_mm_per_unit": auth.get("rms_mm_per_unit"),
                           "evaluated_at": auth.get("evaluated_at", "parent")},
                feasibility={"route": route,
                             "parent_seed_gate": (op.get("feasibility") or {}).get("parent_seed_gate"),
                             "size_policy": (op.get("feasibility") or {}).get("size_policy"),
                             "feasible_unit_step": (op.get("feasibility") or {}).get(
                                 "feasible_unit_step"),
                             "notes": list((op.get("feasibility") or {}).get("notes") or [])},
                precedents={"by_grade": (summary.get("by_grade") or _zero_precedents()["by_grade"]),
                            "by_direction": (summary.get("by_direction") or
                                             _zero_precedents()["by_direction"])},
                expected={"direction": "two_sided_test", "tradeoffs": tradeoffs},
                contrary_count=contrary, cost=cost,
                rank_key={"evidence": tier, "precedent": grade, "authority": status,
                          "route": route, "contrary": contrary, "cost": cost},
                why=_why_sentence(f, op, summary, mechanism_ids),
                actions={"precedents": True, "preview": False,
                         "plan": bool(op.get("doses")) if op_id.startswith(("knob:", "edit:")) else True,
                         "draft": False}))

    def _key(it: dict):
        rk = it["rank_key"]
        return (-int(rk["evidence"]),
                _GRADE_RANK.get(rk["precedent"], 4),
                _AUTHORITY_RANK.get(rk["authority"], 2),
                _ROUTE_RANK.get(rk["route"], 4),
                int(rk["contrary"]),
                int(rk["cost"]),
                it["type"],
                str(rk["precedent"]))

    geometry.sort(key=_key)
    items.extend(geometry[:_MAX_GEOMETRY])

    if not items:
        items.append(_item(snap, root, obs_ref, diagnosis, itype="no_supported_action",
                           addresses=[], mechanism_ids=[], operator=None,
                           authority={"status": "not_computed"},
                           feasibility={"route": "not_supported", "parent_seed_gate": None,
                                        "size_policy": "unknown", "feasible_unit_step": None,
                                        "notes": []},
                           precedents=_zero_precedents(),
                           expected={"direction": "not_measured", "tradeoffs": []},
                           contrary_count=0, cost=0,
                           rank_key={"evidence": 0, "precedent": None,
                                     "authority": "not_computed", "route": "not_supported",
                                     "contrary": 0, "cost": 0},
                           why="no observed finding has an evidence-bearing mechanism whose "
                               "geometry role is carried by an operator with active or "
                               "conditional authority",
                           actions={"precedents": False, "preview": False, "plan": False,
                                    "draft": False}))
    return C.make_investigations({
        "schema": C.SCHEMAS["investigations"], "diagnosis": diagnosis.get("id"),
        "items": items, "omitted": omitted,
    })
