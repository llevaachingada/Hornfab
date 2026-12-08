"""Agent B: controlled-intervention dataset census (01 section 4.9, 02 section 7).

The funnel is reported at every level with its own denominator, per family, and with the
exclusion reasons:

L0 raw occurrences in the pinned generation
L1 representative physical responses (one per ``physical_solve_id`` + identical curves; a
   ``physical_id_conflict`` row is counted apart, never folded)
L2 L1 with usable curves and ``features.status == "ok"``
L3 L2 partitioned by ``conv_key`` x grid id
L4 candidate pairs by relationship type (P1, P2, P3, fidelity pairs)
L5 L4 pairs passing the recorded compatibility checks
L6 independent parent groups (pairs sharing a parent or a run count once)

No value is imputed: a missing level is ``null`` with a reason, and zero is reported as zero.
The DI6 planning thresholds are predeclared (02 section 7) and printed with their denominators;
a pass only allows an attempt, it proves nothing.

The census reads the loaded companion index and the snapshot only -- no disk scan, no solve.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from . import contracts as C
from . import lineage as LG
from . import operators as O
from . import precedents as P

SCHEMA = C.SCHEMAS["census"]
DI6_FORWARD = {"min_l2": 300, "min_runs": 10, "min_campaigns": 2}
DI6_DELTA = {"min_groups": 20}
_EXCLUSION_CODES = ("no_metrics_json", "metrics_unreadable", "solve_failed_or_refused",
                    "tier_collision_not_replayed")


def _family(row: dict) -> str:
    return str(row.get("family") or "unknown")


def _rows_by_family(rows: list[dict]) -> dict[str, int]:
    c = Counter(_family(r) for r in rows)
    return dict(sorted(c.items()))


def _l2_rows(snap, rows: list[dict] | None = None) -> list[dict]:
    out = []
    pool = snap.obs if rows is None else rows
    for o in pool:
        i = snap.by_key.get(o.get("key"))
        if i is None:
            continue
        if o.get("dup_of") or o.get("exclusion") is not None:
            continue
        if (o.get("features") or {}).get("status") != "ok":
            continue
        if o.get("curve_shape_ok") is False:
            continue
        if snap.curve(i) is None:
            continue
        out.append(o)
    return out


def _cohort(row: dict) -> str:
    f = row.get("features") or {}
    return f"{f.get('conv_key') or 'unknown'}|{row.get('grid') or 'unknown'}"


def _group_count(pairs: list[dict], snap) -> int:
    """Independent parent groups: merge references sharing a parent or a run (union-find)."""
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for p in pairs:
        ref = str(p.get("reference") or "")
        if not ref:
            continue
        node = f"key:{ref}"
        run = p.get("run")
        if not run:
            row = snap.obs[snap.by_key[ref]] if ref in snap.by_key else {}
            run = row.get("run")
        if run:
            union(node, f"run:{run}")
    return len({find(x) for x in list(parent)})


def _pair_compat_ok(p: dict, *, review_manifest: bool = False) -> bool:
    compat = p.get("compatibility") or {}
    fields = ("family", "conv_key", "grid", "tier", "brief_sha")
    if review_manifest:
        # P1 requires explicit control and arm provenance as well as proven checks.
        setup = p.get("setup") or {}
        if (not setup.get("manifest") or not p.get("role") or not p.get("reference")
                or not p.get("changed") or p.get("reference") == p.get("changed")):
            return False
        # Manifest setup values are identities, not equality checks. Even a
        # reviewed record cannot prove a match without explicit booleans.
        return all(compat.get(f) is True for f in fields)
    return all(compat.get(f) is True for f in fields)


def census(snap, root, index) -> dict:
    """The ``di-census-v1`` DTO for one generation (snapshot + loaded index only).

    A bounded index (``manifest.inputs.scope.mode == "bounded"``) is censused on the scoped
    rows only; L0 is the raw occurrence count IN THAT SCOPE and the notes state the scope and
    the full-generation raw count. Every level is computed on the same scoped pool, so a
    scoped L0 is never presented as the fleet L0.
    """
    root = Path(root)
    if index is None or getattr(index, "edges", None) is None:
        raise C.DIError("unsupported_route",
                        "the census needs the companion index; run build-index first")
    manifest = getattr(index, "manifest", None) or {}
    scope = ((manifest.get("inputs") or {}).get("scope") or {})
    bounded = scope.get("mode") == "bounded"
    if bounded:
        runs_set = {str(r or "").replace("\\", "/") for r in (scope.get("runs") or []) if r}
        keys_set = {str(k) for k in (scope.get("keys") or []) if k}
        l0 = [o for o in snap.obs
              if str(o.get("run") or "").replace("\\", "/") in runs_set
              or o.get("key") in keys_set]
        scoped_keys = {o["key"] for o in l0}
    else:
        l0 = list(snap.obs)
        scoped_keys = None
    l1 = [o for o in l0 if not o.get("dup_of")]
    conflicts = [o for o in l0 if o.get("physical_id_conflict")]
    l2 = _l2_rows(snap, rows=l0) if bounded else _l2_rows(snap)
    cohorts: dict[str, list[dict]] = defaultdict(list)
    for o in l2:
        cohorts[_cohort(o)].append(o)

    def _in_scope(p: dict) -> bool:
        if scoped_keys is None:
            return True
        return p.get("reference") in scoped_keys and p.get("changed") in scoped_keys

    p1_all = list(getattr(index, "p1", None) or [])
    p2_all = list(getattr(index, "p2", None) or [])
    p1 = [p for p in p1_all if _in_scope(p)]
    p2 = [p for p in p2_all if _in_scope(p)]
    p3_all = set()
    for key, nbrs in (getattr(index, "p3", None) or {}).items():
        for other in nbrs or {}:
            p3_all.add(tuple(sorted((key, other))))
    p3_unique = {pair for pair in p3_all
                 if scoped_keys is None or (pair[0] in scoped_keys and pair[1] in scoped_keys)}
    fidelity_all = [e for e in index.edges if e.get("relationship") == "fidelity_pair"]
    fidelity = [e for e in fidelity_all
                if scoped_keys is None or (e.get("src") in scoped_keys and e.get("dst") in scoped_keys)]
    outside = ((len(p1_all) - len(p1)) + (len(p2_all) - len(p2))
               + (len(p3_all) - len(p3_unique)) + (len(fidelity_all) - len(fidelity)))

    l4_by = {"P1": len(p1), "P2": len(p2), "P3": len(p3_unique), "fidelity_pair": len(fidelity)}
    l4_total = sum(l4_by.values())
    def _p3_compat(pair):
        # P3 remains useful contextual evidence with incomplete compatibility, but L5
        # states that every recorded compatibility check passed; unknown is not a pass.
        a, b = (snap.obs[snap.by_key[k]] if k in snap.by_key else {} for k in pair)
        def equal_known(x, y):
            return bool(x not in (None, "") and y not in (None, "") and x == y)
        return {"family": equal_known(a.get("family"), b.get("family")),
                "conv_key": equal_known((a.get("features") or {}).get("conv_key"),
                                        (b.get("features") or {}).get("conv_key")),
                "grid": equal_known(a.get("grid"), b.get("grid")),
                "tier": equal_known(a.get("tier"), b.get("tier")),
                "brief_sha": equal_known(a.get("brief_sha"), b.get("brief_sha"))}
    p3_checks = [_p3_compat(pair) for pair in p3_unique]
    p1_compatible = [p for p in p1 if _pair_compat_ok(p, review_manifest=True)]
    p2_compatible = [p for p in p2 if _pair_compat_ok(p)]
    l5_by = {
        "P1": len(p1_compatible),
        "P2": len(p2_compatible),
        "P3": sum(1 for checks in p3_checks if all(checks.values())),
        # a fidelity pair is same geometry at a different fidelity, never a causal pair
        "fidelity_pair": 0,
    }
    l5_total = sum(l5_by.values())
    causal = p1_compatible + p2_compatible
    l6 = _group_count(causal, snap)

    # ---------------------------------------------------------------- breakdowns
    def _count(rows, field):
        c = Counter(str((r.get("features") or {}).get(field) if field in ("source_motion", "distance_m")
                        else r.get(field)) for r in rows)
        return dict(sorted(c.items(), key=lambda kv: (-kv[1], kv[0])))

    pairs_by_family_role: dict[str, dict[str, int]] = defaultdict(Counter)
    for p in p2:
        knob = str(p.get("operator") or "")
        role = O.role_for(str(p.get("family") or ""), knob.split(":", 1)[-1]) if knob else "unknown"
        pairs_by_family_role[str(p.get("family") or "unknown")][role] += 1
    p1_by_kind = Counter(((p.get("setup") or {}).get("kind") or "unknown") for p in p1)

    breakdowns = {
        "l2_by_family": _rows_by_family(l2),
        "l2_by_tier": _count(l2, "tier"),
        "l2_by_source_motion": _count(l2, "source_motion"),
        "l2_by_distance_m": _count(l2, "distance_m"),
        "l2_by_cohort": {k: len(v) for k, v in sorted(cohorts.items(),
                                                     key=lambda kv: (-len(kv[1]), kv[0]))[:40]},
        "pairs_by_family_role": {fam: dict(sorted(roles.items()))
                                 for fam, roles in sorted(pairs_by_family_role.items())},
        "p1_by_manifest_kind": dict(sorted(p1_by_kind.items())),
    }

    # ---------------------------------------------------------------- exclusions
    excl = Counter(str(o.get("exclusion")) for o in l0 if o.get("exclusion"))
    exclusions = {code: int(excl.get(code, 0)) for code in _EXCLUSION_CODES}
    for code, n in sorted(excl.items()):
        exclusions.setdefault(code, int(n))
    manifest_counts = getattr(index, "manifest", None) or {}
    exclusions["descriptors"] = dict(((manifest_counts.get("counts") or {}).get("descriptors")
                                      or {}))
    exclusions["p1_refused_or_unresolved"] = dict(
        ((manifest_counts.get("counts") or {}).get("p1_excluded") or {}))
    exclusions["p2_rejected"] = dict(((manifest_counts.get("counts") or {}).get("p2_excluded")
                                      or {}))
    exclusions["p3_l5_unverified_or_mismatch"] = dict(sorted(Counter(
        field for checks in p3_checks for field, passed in checks.items() if not passed).items()))
    if bounded:
        exclusions["pairs_outside_scope"] = int(outside)

    # ---------------------------------------------------------------- thresholds
    forward = []
    for cohort, rows in sorted(cohorts.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        runs = {r.get("run") for r in rows if r.get("run")}
        # The archive records no campaign id; a run is the only independent unit available.
        n_campaigns = len(runs)
        met = (len(rows) >= DI6_FORWARD["min_l2"] and len(runs) >= DI6_FORWARD["min_runs"]
               and n_campaigns >= DI6_FORWARD["min_campaigns"])
        forward.append({"cohort": cohort, "family": _family(rows[0]), "n_l2": len(rows),
                        "n_runs": len(runs), "n_campaigns_proxy": n_campaigns,
                        "campaign_basis": "run counted as the campaign proxy; no campaign id is "
                                          "recorded in the archive",
                        "threshold_met": bool(met)})
        if len(forward) >= 40:
            break
    any_forward = any(
        len(rows) >= DI6_FORWARD["min_l2"]
        and len({r.get("run") for r in rows if r.get("run")}) >= DI6_FORWARD["min_runs"]
        for rows in cohorts.values())
    delta_roles = []
    roles = sorted({str(p.get("operator")) for p in causal if p.get("operator")})
    for operator in roles:
        subset = [p for p in causal if p.get("operator") == operator]
        knob = operator.split(":", 1)[-1]
        fams = Counter(str(p.get("family") or "unknown") for p in subset)
        groups = _group_count(subset, snap)
        delta_roles.append({
            "operator": operator, "family": fams.most_common(1)[0][0] if fams else None,
            "role": O.role_for(fams.most_common(1)[0][0] if fams else "", knob),
            "n_pairs": len(subset),
            "n_independent_parent_groups": groups,
            "threshold": DI6_DELTA["min_groups"],
            "threshold_met": bool(groups >= DI6_DELTA["min_groups"]),
        })
    delta_roles.sort(key=lambda r: (-r["n_independent_parent_groups"], r["operator"]))
    any_delta = any(r["threshold_met"] for r in delta_roles)
    thresholds = {
        "rules_version": "di-thresholds-v1",
        "forward_model": {"predeclared": DI6_FORWARD, "cohorts": forward,
                          "any_cohort_met": any_forward},
        "delta_model": {"predeclared": DI6_DELTA, "operators": delta_roles,
                        "any_operator_met": any_delta},
        "decision": ("eligible_to_attempt_DI6_modeling" if (any_forward or any_delta)
                     else "publish_census_keep_case_based_advisor"),
        "note": ("A pass only allows an attempt; it proves nothing. Below both thresholds the "
                 "census is the result and the deterministic case-based advisor stays."),
    }

    # ---------------------------------------------------------------- pilots / advisor
    pilots = []
    pfile = root / "docs/evidence/design_intelligence_2026-12-02/pilot_set.json"
    pilot_keys = []
    if pfile.is_file():
        try:
            pilot_keys = [x["key"] for x in json.loads(pfile.read_text(encoding="utf-8")).get("pilots") or []
                          if x.get("key") in snap.by_key]
        except Exception:  # noqa: BLE001
            pilot_keys = []
    for key in pilot_keys:
        desc = (getattr(index, "descriptors", None) or {}).get(key)
        has_pair = any(key in (p.get("reference"), p.get("changed")) for p in p2) or \
            any(key in (p.get("reference"), p.get("changed")) for p in p1) or \
            bool((getattr(index, "p3", None) or {}).get(key))
        in_scope = True if scoped_keys is None else key in scoped_keys
        pilots.append({"key": key, "family": _family(snap.obs[snap.by_key[key]]),
                       "in_scope": in_scope,
                       "descriptor_status": (desc or {}).get("status", "absent"),
                       "has_any_precedent": bool(has_pair)})
    inside = [p for p in pilots if p["in_scope"]]
    pilot_summary = {
        "n_pilots": len(pilots),
        "n_in_scope": len(inside),
        "n_out_of_scope": len(pilots) - len(inside),
        "n_descriptor_ok": sum(1 for p in inside if p["descriptor_status"] == "ok"),
        "n_descriptor_refused": sum(1 for p in inside if p["descriptor_status"] == "refused"),
        "n_descriptor_error_or_absent": sum(1 for p in inside
                                            if p["descriptor_status"] not in ("ok", "refused")),
        "n_with_any_precedent": sum(1 for p in inside if p["has_any_precedent"]),
        "rows": pilots,
        "advisor_abstention": {
            "status": "not_computed",
            "reason": ("the case-based advisor's abstention is measured by the diagnosis + "
                       "recommendation path on a goal, which the census does not run; the "
                       "precedent-coverage proxy above is what this build can state"),
        },
    }

    notes = [
        "L1 folds only same physical_solve_id AND identical stored curves; a "
        "physical_id_conflict row stays a separate observation.",
        "L2 requires features.status == ok and a stored curve; absent arrays are never imputed.",
        "L4 counts fidelity pairs but they are never causal and never enter L6.",
        "L6 uses only L5-compatible P1/P2; P1 unknown or unverified checks remain outside L5/L6 even with manifest provenance.",
        "L6 merges pairs that share a reference observation or a run.",
        "Campaign counts use a run as the proxy because the archive records no campaign id.",
        "P2 candidates come from sweeps and banks; CMA random multi-knob steps mostly fail the "
        "dominance rule (counted in exclusions.p2_rejected).",
        "The advisor abstention is not computed here (typed not_computed, never zero).",
    ]
    if bounded:
        notes = [
            f"scope: bounded; runs={scope.get('runs') or []}; keys={scope.get('keys') or []}; "
            f"L0 is the raw occurrence count IN THIS SCOPE ({len(l0)}), not the fleet L0 "
            f"(full generation {len(snap.obs)}).",
            "All funnel levels use the same scoped pool; scoped counts are never presented as "
            "fleet counts.",
            "thresholds are evaluated on the scoped cohort; they are not a fleet statement.",
        ] + notes
        breakdowns["scope"] = {
            "mode": "bounded", "runs": list(scope.get("runs") or []),
            "keys": list(scope.get("keys") or []),
            "n_raw_occurrences": len(l0), "full_generation_raw_occurrences": len(snap.obs),
        }
    breakdowns["pilot_coverage"] = pilot_summary
    tag = " (bounded scope)" if bounded else ""
    payload = {"schema": SCHEMA, "generation": snap.generation,
               "funnel": {
                   "L0": {"definition": "raw occurrences in the pinned generation" + tag,
                          "n": len(l0), "by_family": _rows_by_family(l0)},
                   "L1": {"definition": "representative physical responses" + tag,
                          "n": len(l1), "by_family": _rows_by_family(l1),
                          "physical_id_conflict_rows": len(conflicts)},
                   "L2": {"definition": "L1 with usable curves and feature_status == ok" + tag,
                          "n": len(l2), "by_family": _rows_by_family(l2)},
                   "L3": {"definition": "L2 partitioned by conv_key x grid" + tag,
                          "n": len(l2), "n_cohorts": len(cohorts),
                          "rows_without_cohort": sum(
                              1 for o in l2 if not (o.get("features") or {}).get("conv_key"))},
                   "L4": {"definition": "candidate pairs by relationship type" + tag,
                          "n": l4_total, "by_relationship": l4_by},
                   "L5": {"definition": "L4 pairs passing every recorded compatibility check" + tag,
                          "n": l5_total, "by_relationship": l5_by},
                   "L6": {"definition": "independent parent groups (parent or run shared = one)" + tag,
                          "n": l6, "basis": "L5-compatible P1 + P2 parent groups"},
               },
               "breakdowns": breakdowns, "exclusions": exclusions,
               "thresholds": thresholds,
               "notes": notes,
               }
    return C.make_census(payload)


__all__ = ["SCHEMA", "DI6_FORWARD", "DI6_DELTA", "census"]
