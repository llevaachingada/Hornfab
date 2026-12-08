"""ObservationRef and GoalRef builders (DI 01 section 4.1-4.2).

Pure, read-only. Everything here is derived from the pinned Explorer snapshot plus the run's
own ``config.yaml``; nothing is written and no solver/mesher/job module is imported.

``goal_ref`` builds the three goal kinds the Improve tab can ask for:

* ``historical_brief`` - the run's own scored targets, reconstructed exactly as the run detail
  page does (``brief``/``target``/``objective``/``weights`` sourcing; then
  ``targets.scoring_view.build_scoring_view``). A view it cannot build is a *typed* unresolved
  goal, never an exception.
* ``selection`` - the Explorer search filters the user arrived with, normalised through
  ``explorer.query.normalize`` so the vocabulary and limits are identical to search.
* ``explicit`` - the same fields typed in the Improve form, plus optional DI slope fields that
  are validated by ``http.py`` before they reach here.

The DI-only slope fields are deliberately NOT passed to ``normalize`` (they are not Explorer
query fields); they are copied into ``goal["di"]``.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from . import contracts as C

GOAL_KINDS = ("historical", "selection", "explicit")
_DI_ONLY_GOAL_FIELDS = ("di_slope", "di_slope_tol")

_HISTORICAL_SCORING_VIEW = "targets.scoring_view.build_scoring_view"


# --------------------------------------------------------------------------- helpers

def _sha(obj) -> str | None:
    if obj is None:
        return None
    if isinstance(obj, bytes):
        return hashlib.sha256(obj).hexdigest()
    return hashlib.sha256(str(obj).encode("utf-8")).hexdigest()


def _finite(x) -> float | None:
    try:
        f = float(x)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _yaml(path: Path) -> dict:
    try:
        import yaml

        data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _scoring_inputs(cfg: dict) -> tuple[object, object, object]:
    """(target, objective, weights) with the run-detail sourcing rule (gui/data.py::_scoring_inputs)."""
    brief = cfg.get("brief") if isinstance(cfg.get("brief"), dict) else {}
    return (cfg.get("target") or brief.get("target"),
            cfg.get("objective") or brief.get("objective"),
            cfg.get("weights") or brief.get("weights"))


def _objective_version(cfg: dict, run_dir: Path) -> int:
    obj = cfg.get("objective") or (cfg.get("brief") or {}).get("objective") or {}
    version = (obj or {}).get("version")
    if not isinstance(version, bool) and version is not None:
        try:
            return int(version)
        except (TypeError, ValueError):
            pass
    rj = _yaml(run_dir / "run.json")
    version = rj.get("objective_version")
    try:
        return int(version) if version is not None else 1
    except (TypeError, ValueError):
        return 1


def _conventions(snap, feat: dict, conv_key: str | None) -> dict:
    """Stored observation conventions for this horn (never inferred from a name)."""
    block = ((snap.meta.get("conventions") or {}).get(conv_key) or {}).get("conventions") or {}
    return {
        "conv_key": conv_key,
        "distance_m": _finite(block.get("distance_m")) if block.get("distance_m") is not None
        else _finite(feat.get("distance_m")),
        "source_motion": block.get("source_motion") or feat.get("source_motion"),
        "z_throat_convention": block.get("z_throat_convention"),
        "balloon_layout": block.get("balloon_layout"),
    }


def _representative(snap, key: str) -> tuple[int, str, str | None]:
    """(row index, representative key, requested key when a folded mirror was resolved)."""
    i = snap.by_key.get(key)
    if i is None:
        raise C.DIError("unknown_key", f"no observation {key!r} in generation {snap.generation}")
    o = snap.obs[i]
    dup = o.get("dup_of")
    if not dup:
        return i, key, None
    if dup in snap.by_key:
        return snap.by_key[dup], dup, key
    # A representative recorded by hash: the first row with that design hash and no dup_of.
    for j, other in enumerate(snap.obs):
        if other.get("design_hash") == dup and not other.get("dup_of"):
            return j, other["key"], key
    raise C.DIError("unknown_key", f"folded mirror {key!r} names a missing representative {dup!r}")


# --------------------------------------------------------------------------- ObservationRef

def observation_ref(snap, key: str) -> dict:
    """Build the frozen ``di-observation-ref-v1`` for one pinned snapshot row."""
    i, rep_key, resolved_from = _representative(snap, key)
    o = snap.obs[i]
    feat = o.get("features") or {}
    conv_key = feat.get("conv_key")
    conv = _conventions(snap, feat, conv_key)
    status = feat.get("status")
    ref = {
        "schema": C.SCHEMAS["observation_ref"],
        "generation": snap.generation,
        "snapshot_content_identity": snap.meta.get("content_identity"),
        "key": rep_key,
        "run": o.get("run"),
        "tier": o.get("tier"),
        "family": o.get("family"),
        "method": o.get("method"),
        "design_hash": o.get("design_hash"),
        "physical_id": o.get("physical_id"),
        "metrics_sha256": o.get("metrics_sha256"),
        # D-04: the generation predates R2's response digest binding; never compute a file hash
        # on the HTTP path. The bounded pilot records raw hashes in pilot_set.json instead.
        "response_sha256": o.get("response_sha256"),
        "dup_of": o.get("dup_of"),
        "resolved_from": resolved_from,
        "physical_id_conflict": bool(o.get("physical_id_conflict")),
        "conventions": conv,
        "feature_status": status,
    }
    return C.make_observation_ref(ref)


# --------------------------------------------------------------------------- GoalRef

def _plane_h_from_profile(profile: dict) -> dict:
    anchors = []
    for f, pref, mn, mx in zip(profile["freqs_hz"], profile["h_pref"], profile["h_min"], profile["h_max"]):
        anchors.append([_finite(f), _finite(pref), _finite(mn), _finite(mx)])
    return {"mode": "corridor", "anchors": anchors, "basis": "total_angle"}


def _plane_v_from_profile(profile: dict) -> dict:
    anchors = []
    for f, pref, mn, mx in zip(profile["freqs_hz"], profile["v_pref"], profile["v_min"], profile["v_max"]):
        anchors.append([_finite(f), _finite(pref), _finite(mn), _finite(mx)])
    return {"mode": "corridor", "anchors": anchors, "basis": "total_angle"}


def _unresolved(kind: str, *, source: dict | None = None, note: str | None = None,
                band: list | None = None, mapping: str = "unsupported") -> dict:
    notes = [note] if note else []
    return C.make_goal_ref({
        "schema": C.SCHEMAS["goal_ref"],
        "kind": "historical_brief" if kind == "historical" else kind,
        "status": "unresolved",
        "source": source,
        "band_hz": band or [None, None],
        "coverage": {"plane_h": {"mode": "none", "anchors": [], "basis": "total_angle"},
                     "plane_v": {"mode": "none", "anchors": [], "basis": "total_angle"},
                     "onset_hz": {"h": None, "v": None}, "derivation": "unknown"},
        "di": {"slope_target_db_per_dec": None, "slope_tolerance": None, "roughness_tolerance": None},
        "observation": {"distance_m": None, "width_basis_default": "legacy"},
        "mapping": {"status": mapping, "note": note or "goal could not be resolved from stored data"},
        "notes": notes,
    })


def _historical(root: Path, snap, obs_ref: dict) -> dict:
    root = Path(root).resolve()
    key = obs_ref["key"]
    try:
        from ..explorer import launchpad as L

        o, cfg_path, ddir, _design = L._source(Path(root), snap, key)
    except Exception as exc:  # noqa: BLE001 - a missing config is a typed unresolved goal
        return _unresolved("historical", note=f"run config or design not resolvable: {exc}")
    cfg = _yaml(cfg_path)
    if not cfg:
        return _unresolved("historical", note=f"run config {cfg_path} is missing or unreadable")
    target, objective, weights = _scoring_inputs(cfg)
    version = _objective_version(cfg, ddir)
    brief = cfg.get("brief") if isinstance(cfg.get("brief"), dict) else {}
    source = {
        "run_config": str(cfg_path.relative_to(Path(root)).as_posix()),
        "config_sha256": _sha(cfg_path.read_bytes()),
        "brief_name": brief.get("name") or cfg.get("name"),
        "brief_sha256": _sha((cfg_path.parent / str(cfg["brief_file"])).read_bytes())
        if cfg.get("brief_file") and (cfg_path.parent / str(cfg["brief_file"])).is_file() else None,
        "objective_version": version,
        "scoring_view": _HISTORICAL_SCORING_VIEW,
    }
    curve = snap.curve(snap.by_key[key]) or {}
    view = None
    try:
        from ..targets.scoring_view import build_scoring_view

        view = build_scoring_view(
            target, objective, weights, version,
            design_scalars=o.get("scalars"), design_params=_design.get("params"),
            freqs_hz=curve.get("freqs_hz"), bw_h_deg=curve.get("bw_h_deg"),
            bw_v_deg=curve.get("bw_v_deg"), di_db=curve.get("di_db"))
    except Exception:  # noqa: BLE001 - display truth must never raise
        view = None
    if not isinstance(view, dict) or not isinstance(view.get("coverage"), dict):
        return _unresolved(
            "historical", source=source,
            note=f"build_scoring_view could not build this run's v{version} scoring view from captured inputs",
        )
    cov = view["coverage"]
    band = [_finite(cov.get("band_lo_hz")), _finite(cov.get("band_hi_hz"))]
    profile = view.get("profile") if isinstance(view.get("profile"), dict) else None
    if profile:
        if version in (10, 11):
            # Plotting samples are not the scorer's interpolation knots, and may have
            # None below the later plane onset. Use the canonical exact anchors instead.
            mode = profile["mode"]
            plane_h = {"mode": mode, "anchors": profile["anchors_h"], "basis": "total_angle"}
            plane_v = {"mode": mode, "anchors": profile["anchors_v"], "basis": "total_angle"}
            derivation = "profile_corridor" if mode == "corridor" else "unknown"
        else:
            plane_h, plane_v = _plane_h_from_profile(profile), _plane_v_from_profile(profile)
            derivation = "profile_corridor"
        onsets = {"h": _finite(profile.get("onset_h_hz")), "v": _finite(profile.get("onset_v_hz"))}
    else:
        h_deg, v_deg = _finite(cov.get("h_deg")), _finite(cov.get("v_deg"))
        anchors_h = [[band[0], h_deg, None, None], [band[1], h_deg, None, None]]
        anchors_v = [[band[0], v_deg, None, None], [band[1], v_deg, None, None]]
        plane_h = {"mode": "target", "target_deg": h_deg, "anchors": anchors_h, "basis": "total_angle"}
        plane_v = {"mode": "target", "target_deg": v_deg, "anchors": anchors_v, "basis": "total_angle"}
        derivation = "unknown"   # no registered coverage tolerance in a v1-v8 target block
        onsets = {"h": _finite(cov.get("h_lo_hz")), "v": _finite(cov.get("v_lo_hz"))}
    di = view.get("di") if isinstance(view.get("di"), dict) else {}
    slope_scored = bool(di.get("slope_scored"))
    tolerances = (objective if isinstance(objective, dict) else {}).get("tolerances") or {}
    rough_tol = _finite(tolerances.get("di_roughness")) if isinstance(tolerances, dict) else None
    feat = o.get("features") or {}
    conv = _conventions(snap, feat, feat.get("conv_key"))
    distance = conv.get("distance_m")
    if distance is None:
        solve = cfg.get("solve") if isinstance(cfg.get("solve"), dict) else {}
        distance = _finite(solve.get("distance_m"))
    loading = {}
    if version in (10, 11):
        loading = view.get("loading") or {}
        rough_tol = di.get("roughness_tolerance")
    elif isinstance(objective, dict):
        z_min = _finite(objective.get("z_min"))
        if z_min is not None:
            loading = {"z_min": z_min, "band_hz": band}
    goal = {
        "schema": C.SCHEMAS["goal_ref"],
        "kind": "historical_brief",
        "status": "resolved",
        "source": source,
        "band_hz": band,
        "coverage": {"plane_h": plane_h, "plane_v": plane_v, "onset_hz": onsets,
                     "derivation": derivation},
        "di": {
            "slope_target_db_per_dec": _finite(di.get("slope_db_per_dec")) if slope_scored else None,
            "slope_tolerance": None,
            "roughness_tolerance": rough_tol,
        },
        "loading": loading,
        "observation": {"distance_m": distance,
                        "width_basis_default": "main_lobe" if obs_ref.get("feature_status") == "ok" else "legacy"},
        "mapping": {"status": "historical_exact", "note": "targets are the run's own scored targets"},
        "notes": [
            "Coverage is TOTAL included angle (KH-011).",
            *(["Historical diagnosis uses the stored observation bins, not a recomputed objective score.",
               "Below-onset one-sided scoring is not a DI corridor violation; Objective CD/polar ripple terms are not diagnosed here."]
              if version in (10, 11) else []),
            *(["No registered coverage tolerance in this target-mode objective; coverage findings are incomplete."]
              if derivation == "unknown" else []),
        ],
    }
    return C.make_goal_ref(goal)


def _selection(root: Path, snap, obs_ref: dict, params: dict, *, kind: str) -> dict:
    di_slope = params.get("di_slope")
    di_tol = params.get("di_slope_tol")
    query = {k: v for k, v in (params or {}).items() if k not in _DI_ONLY_GOAL_FIELDS}
    query.pop("di_slope", None)
    query.pop("di_slope_tol", None)
    try:
        from ..explorer.query import normalize

        q = normalize(query, snap)
    except Exception as exc:  # noqa: BLE001 - invalid selection is a typed bad value
        raise C.DIError("bad_value", f"selection goal: {exc}") from exc
    band = [q.get("band_lo"), q.get("band_hi")]
    has_band = band[0] is not None and band[1] is not None
    corridors = {}
    for plane, lo_key, hi_key in (("plane_h", "h_lo", "h_hi"), ("plane_v", "v_lo", "v_hi")):
        lo, hi = q.get(lo_key), q.get(hi_key)
        if lo is None or hi is None or not has_band:
            corridors[plane] = {"mode": "none", "anchors": [], "basis": "total_angle"}
        else:
            corridors[plane] = {
                "mode": "corridor",
                "anchors": [[band[0], hi, lo, hi], [band[1], hi, lo, hi]],
                "basis": "total_angle",
            }
    if not has_band or all(v["mode"] == "none" for v in corridors.values()):
        return _unresolved(kind, band=band, note="the selection has no coverage band/corridor",
                           mapping="selection_only_not_an_objective" if kind == "selection"
                           else "pending_universal_scoring_R4")
    feat = obs_ref.get("conventions") or {}
    distance = feat.get("distance_m") if feat.get("distance_m") is not None else 10.0
    goal = {
        "schema": C.SCHEMAS["goal_ref"],
        "kind": kind,
        "status": "resolved",
        "band_hz": band,
        "coverage": {**corridors,
                     "onset_hz": {"h": band[0], "v": band[0]},
                     "derivation": "target_plus_tolerance"},
        "di": {"slope_target_db_per_dec": _finite(di_slope),
               "slope_tolerance": _finite(di_tol), "roughness_tolerance": None},
        "loading": {"z_min": q.get("load_threshold"), "band_hz": band},
        "observation": {"distance_m": distance,
                        "width_basis_default": (q["width_basis"] if params.get("width_basis") is not None
                                                else ("main_lobe" if obs_ref.get("feature_status") == "ok" else "legacy"))},
        "mapping": {
            "status": "selection_only_not_an_objective" if kind == "selection"
            else "pending_universal_scoring_R4",
            "note": ("these are your search filters, not what this horn was optimised for"
                     if kind == "selection" else
                     "typed requirements; DI does not translate them into a brief until the "
                     "universal-scoring R4 mapping gate lands"),
        },
        "notes": ["Coverage is TOTAL included angle (KH-011).",
                  f"max_gap_oct={q.get('max_gap_oct') if q.get('max_gap_oct') is not None else 0.5}",
                  *([f"width_basis_override={q['width_basis']}"] if params.get("width_basis") is not None else [])],
    }
    return C.make_goal_ref(goal)


def goal_ref(root: Path, snap, obs_ref: dict, *, kind: str = "historical",
             params: dict | None = None) -> dict:
    """Build the frozen ``di-goal-ref-v1`` for one of the three goal kinds."""
    if kind not in GOAL_KINDS:
        raise C.DIError("bad_value", f"goal kind must be one of {GOAL_KINDS}")
    if kind == "historical":
        return _historical(Path(root), snap, obs_ref)
    return _selection(Path(root), snap, obs_ref, dict(params or {}), kind=kind)


def goal_options(goal: dict) -> dict:
    """Recover recorded selection/explicit diagnosis options without assuming an
    automatic width basis was an explicit override. Historical goals stay exact."""
    if goal.get("kind") not in ("selection", "explicit"):
        return {}
    options = {}
    for note in goal.get("notes") or []:
        if note.startswith("max_gap_oct="):
            options["max_gap_oct"] = float(note.split("=", 1)[1])
        elif note.startswith("width_basis_override="):
            options["width_basis"] = note.split("=", 1)[1]
    return options
