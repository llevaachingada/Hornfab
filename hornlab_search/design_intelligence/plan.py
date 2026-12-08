"""Agent A: InterventionPlan builder (di-rules-v1; rulebook 02 section 6, 01 section 4.6).

Pure: returns the ``di-plan-v1`` DTO and writes nothing; ``approval.granted`` is always false and
``launch`` is the constant string. Doses outside the operator's feasible steps or hard limits are
refused with ``DIError("bad_value")``. The treatment arms' design hashes stay
``unknown_until_DI4``; the fidelity verify wording is the parent-mandated rewording of the
frozen example ("control + the arm that moves most, separate approval"). Git is never called on
the DI path, so ``provenance.code.package_git_sha`` is ``null`` with a note.
"""

from __future__ import annotations

import json
import math
import statistics
from datetime import datetime, timezone
from pathlib import Path

from . import contracts as C

_HOLD_CONSTANT = ("source", "mounting", "mesh policy", "frequency grid", "brief",
                  "objective_version", "observation_distance", "solver_sha")
_UNKNOWN_DESIGN_HASH = "unknown_until_DI4"
_VERIFY_TEXT = "control + the arm that moves most, separate approval"
_STOPPING_RULE = "stop after the arms in this plan; no adaptive additions without a new plan digest"

_RESOLUTION_FLOOR = {"width": (1.0, "deg"), "di": (0.25, "dB"), "load": (0.02, "")}


def _fin(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _metric_of(finding: dict):
    """(metric, plane, unit, floor_key) for the primary measurement, from the finding only."""
    code = str(finding.get("code") or "")
    plane = finding.get("plane")
    basis = ((finding.get("method") or {}).get("width_basis"))
    if code.startswith("COV_"):
        name = (f"main_lobe_{plane}_deg" if basis == "main_lobe" else f"bw_{plane}_deg")
        return name, plane, "deg", "width"
    if code.startswith("DI_"):
        return "di_db", plane, "dB", "di"
    if code == "LOAD_DEFICIT":
        return "load_deficit", plane, "", "load"
    if code == "LOAD_ONSET_LATE":
        return "loading_onset_hz", plane, "Hz", "load"
    if code.startswith("LOBE_DETACHED"):
        return f"outside_peak_{plane}_db", plane, "dB re axis", None
    return None, plane, None, None


def _finding_of(diagnosis: dict, investigation: dict) -> dict | None:
    want = (investigation.get("addresses") or [None])[0]
    for f in diagnosis.get("findings") or []:
        if f.get("id") == want:
            return f
    return None


def _timing(snap, root, obs_ref: dict):
    """(median screen solve seconds, n rows) from the run's search.ndjson, tolerated."""
    run = str((obs_ref or {}).get("run") or "")
    path = Path(root) / run / "search.ndjson"
    if not path.is_file():
        return None, 0
    values = []
    with open(path, "rb") as fh:
        for line in fh:
            if not line.strip():
                continue
            try:
                row = json.loads(line.decode("utf-8"))
            except Exception:  # noqa: BLE001 - tolerant JSON-lines reader, like the archive
                continue
            if row.get("ok") is not True:
                continue
            seconds = (row.get("seconds") or {}).get("solve")
            v = _fin(seconds)
            if v is not None and v >= 0.0:
                values.append(v)
    if not values:
        return None, 0
    return float(statistics.median(values)), len(values)


def _validate_doses(operator: dict, feasibility: dict, doses) -> list[float]:
    """Caller doses must lie inside the operator's feasible steps and hard limits."""
    if doses is None:
        raise C.DIError("bad_value", "doses are required for a plan's treatment arms")
    try:
        caller = [float(d) for d in doses]
    except (TypeError, ValueError):
        raise C.DIError("bad_value", "doses must be numbers") from None
    if not caller or len(caller) > 4:
        raise C.DIError("bad_value", "doses must hold 1 to 4 numbers")
    if any(not math.isfinite(d) or d == 0.0 for d in caller):
        raise C.DIError("bad_value", "doses must be finite and non-zero")
    span = operator.get("source_span") or [None, None]
    lo, hi = _fin(span[0]), _fin(span[1])
    width = (hi - lo) if (lo is not None and hi is not None and hi > lo) else None
    fus = feasibility.get("feasible_unit_step") or {}
    plus, minus = _fin(fus.get("plus")), _fin(fus.get("minus"))
    if plus is None or minus is None:
        raise C.DIError("bad_value", "no feasible unit step is recorded for this operator "
                                     "(knob doses not computed); caller doses are "
                                     "refused, the operator's own doses remain usable")
    parent = _fin(operator.get("parent_value"))
    hard_lo, hard_hi = _fin(operator.get("hard_lo")), _fin(operator.get("hard_hi"))
    unit_x0 = None
    if parent is not None and width:
        unit_x0 = (parent - lo) / width
    for d in caller:
        step = d / width if width else None
        if step is None:
            raise C.DIError("bad_value", "the operator records no source span to convert doses "
                                         "into unit coordinates")
        limit = plus if d > 0 else minus
        if abs(step) > abs(limit) + 1e-12:
            raise C.DIError("bad_value", f"dose {d:g} exceeds the operator's feasible unit step "
                                         f"{limit:g}")
        if unit_x0 is not None and not (0.0 - 1e-9 <= unit_x0 + step <= 1.0 + 1e-9):
            raise C.DIError("bad_value", f"dose {d:g} leaves the run's own parameter box")
        if parent is not None and (hard_lo is not None or hard_hi is not None):
            new = parent + d
            if (hard_lo is not None and new < hard_lo - 1e-12) or \
               (hard_hi is not None and new > hard_hi + 1e-12):
                raise C.DIError("bad_value", f"dose {d:g} leaves the parameter catalog's hard "
                                             f"limits [{hard_lo}, {hard_hi}]")
    return caller


def build_plan(snap, root, diagnosis: dict, investigation: dict, *, doses=None,
               include_remesh_arm=None) -> dict:
    """Build the ``di-plan-v1`` DTO for one investigation (never launched)."""
    obs_ref = diagnosis.get("observation") or {}
    goal = diagnosis.get("goal") or {}
    op = investigation.get("operator") or {}
    feasibility = investigation.get("feasibility") or {}
    route = feasibility.get("route") or "not_supported"
    op_id = str(op.get("id") or "")
    knob = op.get("knob") or op.get("parameter")
    if not op_id:
        raise C.DIError("bad_value", "this investigation type carries no operator; "
                                     "there is no geometry change to plan")
    finding = _finding_of(diagnosis, investigation)
    if finding is None:
        raise C.DIError("unknown_investigation",
                        "the investigation addresses a finding not in this diagnosis")

    include_remesh = True if include_remesh_arm is None else bool(include_remesh_arm)
    metric, plane, unit, floor_key = _metric_of(finding)
    band = list(finding.get("band_hz") or [None, None])
    primary_band = [b for b in band]

    if op_id.startswith(("knob:", "edit:")):
        dose_list = _validate_doses(op, feasibility, doses) if doses is not None \
            else [_fin(d) for d in (op.get("doses") or [])]
        dose_list = [d for d in dose_list if d is not None]
        if not dose_list:
            raise C.DIError("bad_value", "the operator records no doses")
    else:
        if doses is not None:
            raise C.DIError("bad_value", "this operator takes no doses; the plan carries the "
                                         "investigation's own treatment definition")
        dose_list = []

    parent_hash = obs_ref.get("design_hash")
    parent_value = _fin(op.get("parent_value"))
    arms = [
        {"role": "baseline_stored",
         "identity": {"design_hash": parent_hash, "physical_id": obs_ref.get("physical_id")},
         "solve": False},
        {"role": "same_route_control", "params_change": {},
         "expected_design_hash": parent_hash, "solve": "only_if_route_differs"},
    ]
    for d in dose_list:
        change = {knob: _fin(parent_value + d) if parent_value is not None else None} \
            if (knob and parent_value is not None) else {}
        arm = {"role": "treatment", "dose": d, "params_change": change,
               "design_hash": _UNKNOWN_DESIGN_HASH}
        if not change:
            arm["note"] = ("changed-child geometry is produced by the DI4 preview, not a "
                           "parameter change")
        arms.append(arm)
    solved = len(dose_list) + (1 if include_remesh else 0) \
        + (0 if route in ("exact_parent_refine", "not_supported") else 1)
    if include_remesh:
        step = dose_list[0] if dose_list else 0.0
        arms.append({"role": "remesh_noise", "dose": _fin(0.05 * step) or 0.0,
                     "optional": True, "why": "no calibration evidence for this family in "
                                              "this build"})

    # adverse metrics (rulebook 02 section 6): always listed, from the diagnosis and the snapshot
    adverse = []
    if metric is not None:
        other = None
        if plane and metric.endswith(f"_{plane}_deg"):
            other = metric.replace(f"_{plane}_deg", f"_{ {'h': 'v', 'v': 'h'}[plane] }_deg")
        if other:
            adverse.append({"metric": other, "band_hz": primary_band})
        low = [_fin(primary_band[0]) / 2.0, _fin(primary_band[1]) / 2.0] \
            if _fin(primary_band[0]) and _fin(primary_band[1]) else None
        if plane and low:
            adverse.append({"metric": metric, "band_hz": [low[0], low[1]]})
            if other:
                adverse.append({"metric": other, "band_hz": [low[0], low[1]]})
        curve = snap.curve(snap.by_key[obs_ref["key"]]) if obs_ref.get("key") in snap.by_key \
            else None
        gband = goal.get("band_hz") or [None, None]
        g_lo, g_hi = _fin(gband[0]), _fin(gband[1])
        lowest_octave = [g_lo, g_lo * 2.0] if g_lo is not None and g_hi is not None \
            and g_lo * 2.0 <= g_hi else ([low[0], low[1]] if low else None)
        if curve is not None and curve.get("re_z_throat") is not None and lowest_octave:
            adverse.append({"metric": "load_deficit", "band_hz": lowest_octave})
        for p in ("h", "v"):
            adverse.append({"metric": f"outside_peak_{p}_db", "band_hz": primary_band})

    floor_value, floor_unit = _RESOLUTION_FLOOR.get(floor_key, (None, ""))
    if floor_value is not None:
        floor_text = f"{floor_value:g}"
        if "." not in floor_text and "e" not in floor_text:
            floor_text += ".0"                      # 1.0 deg, 0.25 dB, 0.02 as recorded
        margin = "max(2 x noise_floor, " + floor_text + (f" {floor_unit}" if floor_unit else "") + ")"
    else:
        margin = "max(2 x noise_floor, resolution floor of rulebook section 5)"
    noise_source = "remesh_noise arm" if include_remesh else "unknown"

    mechanism_ids = list(investigation.get("mechanism_ids") or [])
    evidence_refs: list[str] = []
    for f in diagnosis.get("findings") or []:
        for h in f.get("hypotheses") or []:
            if h.get("mechanism_id") in mechanism_ids:
                for i in (h.get("evidence") or []):
                    if i.get("ref") and i["ref"] not in evidence_refs:
                        evidence_refs.append(i["ref"])

    median_s, n_rows = _timing(snap, root, obs_ref)
    if median_s is not None:
        basis_text = (f"median screen solve {median_s:.3f} s across {n_rows} rows of "
                      f"{obs_ref.get('run')}/search.ndjson; estimate = median x {solved} arms")
        minutes = _fin(median_s * solved / 60.0)
    else:
        basis_text = "unknown: no timing record found"
        minutes = None

    index_digest = None
    try:
        from . import index_build
        index = index_build.load(Path(root), snap.generation)
        manifest = getattr(index, "manifest", None) or {}
        index_digest = manifest.get("manifest_digest") or manifest.get("digest")
    except Exception:  # noqa: BLE001 - a missing index is a typed null in the provenance
        index_digest = None

    authority_digest = None
    if op_id.startswith("knob:"):
        from . import operators
        authority_digest = operators.authority_state(snap, root, obs_ref).get("digest")

    knob_label = op.get("label") or op_id or "the investigated change"
    statement = (f"Changing {knob_label} by {dose_list} moves {metric or 'the primary metric'} "
                 f"in {primary_band[0]:g}-{primary_band[1]:g} Hz"
                if dose_list else
                f"The investigated change moves {metric or 'the primary metric'} in "
                f"{primary_band[0]:g}-{primary_band[1]:g} Hz")

    gap_map = {"exact_parent_refine": None, "changed_child_run": "DI4 not done",
               "changed_child_preview_only": "DI4 not done",
               "s8_hybrid_card": "offline card tool, run by the owner",
               "not_supported": "no supported route in this build"}
    payload = {
        "schema": C.SCHEMAS["plan"], "id": "", "plan_digest": "",
        "status": "draft_unapproved",
        "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "rulebook": C.RULEBOOK_VERSION,
        "parent": obs_ref, "goal": goal, "investigation": investigation.get("id"),
        "hypothesis": {"statement": statement, "mechanism_ids": mechanism_ids,
                       "predicted_direction": "unknown_sign",
                       "falsifier": "No arm moves the band mean by more than the acceptance "
                                    "margin",
                       "stopping_rule": _STOPPING_RULE},
        "operator": op or None,
        "arms": arms,
        "held_constant": list(_HOLD_CONSTANT),
        "measurement": {"primary": {"metric": metric, "plane": plane, "band_hz": primary_band,
                                    "unit": unit},
                        "adverse": adverse},
        "acceptance": {"margin": margin, "noise_floor": None, "noise_floor_source": noise_source},
        "fidelity": {"screen": "all arms", "verify": _VERIFY_TEXT},
        "budget": {"solves": solved, "gpu_minutes_estimate": minutes, "basis": basis_text},
        "route": {"mode": route, "supported": route == "exact_parent_refine",
                  "gap": gap_map.get(route, "no supported route in this build")},
        "evidence": evidence_refs,
        "unknowns": ["sign of effect", "noise floor",
                     "changed-child design hash (filled by the DI4 preview)"],
        "provenance": {"generation": snap.generation,
                       "snapshot_content_identity": obs_ref.get("snapshot_content_identity"),
                       "index_manifest_digest": index_digest,
                       "authority_table_digest": authority_digest,
                       "code": {"rulebook": C.RULEBOOK_VERSION, "package_git_sha": None,
                                "note": "git is never called on the DI path"}},
        "approval": {"required": "owner", "granted": False},
        "launch": "never_from_this_object",
    }
    return C.make_plan(payload)


# --------------------------------------------------------------------------- renderers

def to_markdown(plan: dict) -> str:
    """A human card: hypothesis, arms table, measurement, acceptance, unknowns, provenance."""
    lines = [f"# Experiment plan {plan.get('id')}",
             "",
             f"- parent: {plan['parent'].get('key')} (tier {plan['parent'].get('tier')}, "
             f"family {plan['parent'].get('family')})",
             f"- investigation: {plan.get('investigation')}",
             f"- rulebook: {plan.get('rulebook')} | status: {plan.get('status')}",
             "",
             "## Hypothesis",
             "",
             plan["hypothesis"]["statement"],
             "",
             f"- predicted direction: {plan['hypothesis']['predicted_direction']}",
             f"- falsifier: {plan['hypothesis']['falsifier']}",
             f"- stopping rule: {plan['hypothesis']['stopping_rule']}",
             "",
             "## Arms",
             "",
             "| role | dose | params change | solve | design hash |",
             "|---|---|---|---|---|"]
    for arm in plan["arms"]:
        change = arm.get("params_change") or {}
        change_text = ", ".join(f"{k}={v}" for k, v in change.items()) or "-"
        lines.append(f"| {arm.get('role')} | {arm.get('dose', '-')} | {change_text} | "
                     f"{arm.get('solve')} | {arm.get('design_hash', arm.get('expected_design_hash', '-'))} |")
    lines += ["", "## Measurement", "",
              f"- primary: {plan['measurement']['primary']}",
              "- adverse: " + "; ".join(json.dumps(a, sort_keys=True)
                                        for a in plan["measurement"]["adverse"]),
              "", "## Acceptance", "",
              f"- margin: {plan['acceptance']['margin']}",
              f"- noise floor: {plan['acceptance']['noise_floor']} "
              f"(source: {plan['acceptance']['noise_floor_source']})",
              "", "## Fidelity and budget", "",
              f"- screen: {plan['fidelity']['screen']} | verify: {plan['fidelity']['verify']}",
              f"- solves: {plan['budget']['solves']} | estimate: "
              f"{plan['budget']['gpu_minutes_estimate']} min | basis: {plan['budget']['basis']}",
              "", "## Held constant", "",
              ", ".join(plan["held_constant"]),
              "", "## Unknowns", "",
              "; ".join(plan["unknowns"]),
              "", "## Provenance", "",
              f"- generation: {plan['provenance']['generation']}",
              f"- snapshot content identity: {plan['provenance']['snapshot_content_identity']}",
              f"- index manifest digest: {plan['provenance']['index_manifest_digest']}",
              f"- rulebook: {plan['provenance']['code']['rulebook']}",
              "", f"Approval: required={plan['approval']['required']}, "
                  f"granted={plan['approval']['granted']}. Launch: {plan['launch']}."]
    return "\n".join(lines) + "\n"


_S8_ROLES = ("parent_a", "parent_b", "combination", "ablate_a", "ablate_b", "broad_control")


def to_s8_spec(plan: dict) -> dict | None:
    """The offline S8 card spec shape for ``two_parent_hybrid`` plans; None otherwise.

    The spec documents parents, identity, expected_band_hz, trade_off, unknowns, features,
    constraints and the six experiment roles (tools/analysis/hypothesis_cards.py). Config paths
    are materialized by that offline tool, never by DI; the emitted spec carries ``config: null``
    with that note so nothing is invented here.
    """
    op = plan.get("operator") or {}
    if not str(op.get("id") or "").startswith("s8:"):
        return None
    primary = plan["measurement"]["primary"]
    parents = [{"id": f"parent_{side}", "source": None, "family": plan["parent"].get("family"),
                "params": None, "design_hash": None, "note": "identified by the DI4 preview"}
               for side in ("a", "b")]
    experiments = []
    for role in _S8_ROLES:
        experiments.append({"role": role, "config": None, "parent_ids":
                            (["parent_a"] if role == "parent_a" else
                             ["parent_b"] if role == "parent_b" else
                             ["parent_a", "parent_b"]),
                            "note": "config materialized by the offline card tool"})
    return {
        "parents": parents,
        "identity": {"task_id": plan.get("id"),
                     "scoring_context_id": (plan.get("goal") or {}).get("digest"),
                     "objective_version": ((plan.get("goal") or {}).get("source") or {}).get(
                         "objective_version"),
                     "physical_spec_id": plan["parent"].get("physical_id")},
        "expected_band_hz": [primary.get("band_hz", [None, None])[0],
                             primary.get("band_hz", [None, None])[1]],
        "trade_off": "; ".join(plan["measurement"]["adverse"] and
                               [f"{a.get('metric')} in "
                                f"{(a.get('band_hz') or [None, None])[0]:g}-"
                                f"{(a.get('band_hz') or [None, None])[1]:g} Hz"
                                for a in plan["measurement"]["adverse"]] or []),
        "unknowns": list(plan["unknowns"]),
        "features": [primary.get("metric")],
        "constraints": list(plan["held_constant"]),
        "experiments": experiments,
    }
