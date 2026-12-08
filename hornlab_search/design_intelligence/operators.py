"""Agent B: registered operator catalog, knob roles, geometric authority, feasibility
(02 section 4).

An operator is a registered, versioned way to change one existing horn (``op-v1``):

* ``knob:<param>`` -- one searched knob of the horn's own run config;
* ``edit:<name>``  -- one U3 record-space edit (preview-only route);
* ``xfam:<family>``/``s8:<a>+<b>`` -- plan-only; their geometric authority is never a knob
  column, so :func:`authority` returns ``not_computed`` for them.

Knob roles (``di-knob-roles-v1``) are assigned ONLY where the parameter catalog's ``label`` or
``summary``, or a generator module docstring, states the role concept; the exact text is kept
in :data:`ROLE_EVIDENCE` and rendered into ``tests/data/di/lineage/knob_roles_review.md``. A
knob without a positively supported role stays ``unknown`` and can appear only in the
"other knobs with geometric authority" list, never as the fix for a mechanism.

Geometric authority is measured at the parent point with
``geometry.sensitivity.jacobian`` (mm surface RMS per FULL knob range) and
``feasible_steps``. Thresholds are 02 section 4: ``< 0.05`` inactive, ``< 1.0`` weak, else
active. It is a geometric statement, not acoustic sensitivity. The table
takes seconds to about a minute per horn, so it is computed only on an explicit request
(:func:`ensure_authority`) and kept in this process's memory. :func:`operators_for` only reads
it; without it the status is ``not_computed`` and nothing expensive runs on a GET.
"""

from __future__ import annotations

import copy
import hashlib
import math
import threading
from dataclasses import replace
from pathlib import Path

from .contracts import DIError, KNOB_ROLES as KNOB_ROLES_VOCAB, KNOB_ROLES_VOCAB as ROLES_VERSION

OPERATOR_VERSION = "op-v1"
AUTHORITY_SCHEMA = "di-authority-v1"
DOSE_TARGET_RMS_MM = 3.0          # 02 section 4 default dose rule (owner-revisable)
DOSE_UNIT_MIN = 0.02
DOSE_UNIT_MAX = 0.25
SIG_FIGS = 4

_lock = threading.Lock()
_compute_lock = threading.Lock()
_AUTH: dict[tuple[str, str, str], tuple[dict, str, dict]] = {}
_AUTH_MAX = 64
_HOST: dict[tuple[str, str, str], dict] = {}
_HOST_MAX = 256

# --------------------------------------------------------------------------- role table

#: ``(family, knob) -> role``. Only positively supported assignments appear here; every other
#: searched knob is ``unknown`` by default (never inferred from the knob name alone).
KNOB_ROLES: dict[tuple[str, str], str] = {}

#: ``(family, knob) -> {"role", "label", "summary", "note"?}`` with the catalog text that
#: justifies the assignment. ``label``/``summary`` are compared verbatim against
#: ``design.params.describe(<a documented typology of the family>, knob)`` by
#: ``tests/test_di_operators.py``.
ROLE_EVIDENCE: dict[tuple[str, str], dict] = {}


def _assign(family: str, knob: str, role: str, label: str, summary: str, note: str | None = None) -> None:
    if role not in KNOB_ROLES_VOCAB:
        raise ValueError(f"{family}/{knob}: {role!r} is outside {ROLES_VERSION}")
    KNOB_ROLES[(family, knob)] = role
    ROLE_EVIDENCE[(family, knob)] = {"role": role, "label": label, "summary": summary,
                                     **({"note": note} if note else {})}


_THROAT_LOCK = ("FAMILY_LAWS section 4: aspect_ratio 1 and exponent 2 are round-driver coupling "
                "locks at the throat, not free shape controls; a dose must keep the coupling round "
                "unless the experiment is explicitly about the throat coupling")

# OSSE (native OSSE / OSSE rows). Catalog typology family OSSE.
_assign("OSSE", "a0_deg", "throat_entry_angle", "Throat half-angle",
        "Wall half-angle at the throat, passed to the OSSE, R-OSSE and ICW meridian.")
_assign("OSSE", "r0_mm", "throat_radius", "Throat radius",
        "Throat radius every native family starts its meridian from.")
_assign("OSSE", "L_mm", "depth", "OSSE main-section length",
        "Length of the main OSSE section; extension and slot may add to the total.",
        note="the run's total axial depth also contains the optional extension and slot")
_assign("OSSE", "exponent", "section_shape", "Family-level cross-section exponent",
        "Here exponent is the OSSE-family cross-section key, not a FREEFORM station field.",
        note=_THROAT_LOCK)
_assign("OSSE", "aspect_ratio", "section_shape", "Cross-section aspect ratio",
        "Width-to-height scaling of the cross-section relative to the meridian radius.",
        note=_THROAT_LOCK)
_assign("OSSE", "k", "flare_shape", "OS-SE shape factor",
        "Blends the OS-SE base radius between its radius term and its tangent term.")
_assign("OSSE", "throat_ext_angle_deg", "throat_entry_angle", "Throat extension angle",
        "Taper angle of the prepended throat extension, measured from the axis.",
        note="a prepended extension tube ahead of the main throat, not the main-wall entry angle")
_assign("OSSE", "morph_width_mm", "mouth_width", "Morph target width",
        "Full target width of a rectangular or superellipse morph at the mouth.")
_assign("OSSE", "morph_height_mm", "mouth_height", "Morph target height",
        "Full target height of a rectangular or superellipse morph at the mouth.")
_assign("OSSE", "morph_corner_mm", "section_shape", "Morph corner radius",
        "Corner radius of a rounded-rectangle morph target.")

# R-OSSE (catalog typology family R-OSSE).
_assign("R-OSSE", "a0_deg", "throat_entry_angle", "Throat half-angle",
        "Wall half-angle at the throat, passed to the OSSE, R-OSSE and ICW meridian.")
_assign("R-OSSE", "r0_mm", "throat_radius", "Throat radius",
        "Throat radius every native family starts its meridian from.")
_assign("R-OSSE", "exponent", "section_shape", "Family-level cross-section exponent",
        "Here exponent is the cross-section key, not a FREEFORM station field.", note=_THROAT_LOCK)
_assign("R-OSSE", "aspect_ratio", "section_shape", "Cross-section aspect ratio",
        "Width-to-height scaling of the cross-section relative to the meridian radius.",
        note=_THROAT_LOCK)
_assign("R-OSSE", "k", "flare_shape", "OS-SE shape factor",
        "Blends the OS-SE base radius between its radius term and its tangent term.")

# ICW (catalog typology family ICW).
_assign("ICW", "a0_deg", "throat_entry_angle", "Throat half-angle",
        "Wall half-angle at the throat, passed to the OSSE, R-OSSE and ICW meridian.")
_assign("ICW", "L_mm", "depth", "ICW axial depth",
        "Axial depth x(1) targeted by an ICW flat-baffle solve.")
_assign("ICW", "r0_mm", "throat_radius", "Throat radius",
        "Throat radius every native family starts its meridian from.")

# FREEFORM (native FREEFORM, typology generators, rows/grid generators).
_assign("FREEFORM", "L_mm", "depth", "Depth",
        "Axial depth shared by both meridians, throat to mouth.")
_assign("FREEFORM", "g_L_mm", "depth", "Depth (rows)",
        "Shared axial depth of both meridians used by the GRID radius field.")
_assign("FREEFORM", "g_depth_mm", "depth", "Depth (rows)",
        "Axial depth of a rolled-family rows construction.")
_assign("FREEFORM", "g_a_h_deg", "wall_angle_h", "Horizontal coverage half-angle (rows)",
        "Horizontal coverage half-angle of a per-azimuth OSSE rows kind.")
_assign("FREEFORM", "g_a_v_deg", "wall_angle_v", "Vertical coverage half-angle (rows)",
        "Vertical coverage half-angle of a per-azimuth OSSE rows kind.")
_assign("FREEFORM", "h_a_deg", "wall_angle_h", "H-plane OSSE coverage half-angle",
        "Far-field wall half-angle of the OSSE meridian; the throat angle is the driver exit.")
_assign("FREEFORM", "v_a_deg", "wall_angle_v", "V-plane OSSE coverage half-angle",
        "Far-field wall half-angle of the OSSE meridian; the throat angle is the driver exit.")
_assign("FREEFORM", "h_stop_deg", "wall_angle_h", "H-plane FREEFORM stop angle",
        "Wall-angle stop for a Le Cleac'h or spherical-wave FREEFORM meridian.")
_assign("FREEFORM", "h_max_wall_deg", "wall_angle_h", "H-plane spherical-salmon stop angle",
        "Stop angle of the spherical-salmon march; this type uses max_wall_deg, not stop_deg.")
_assign("FREEFORM", "profileH.mouthAngleDeg", "wall_angle_h",
        "Only the mouth angle is searched here [profileH.mouthAngleDeg]",
        "The horizontal anchors are pinned; the config searches the horizontal mouth angle.")
_assign("FREEFORM", "profileV.mouthAngleDeg", "wall_angle_v",
        "Only the mouth angle is searched here [profileV.mouthAngleDeg]",
        "The vertical anchors are pinned; the config searches the vertical mouth angle.")
_assign("FREEFORM", "h_rm_mm", "mouth_width", "H-plane mouth radius",
        "Per-plane target mouth radius for conical, exponential and hypex walls.",
        note="the catalog variable is a radius; the role names the horizontal mouth aperture")
_assign("FREEFORM", "v_rm_mm", "mouth_height", "V-plane mouth radius",
        "Per-plane target mouth radius for conical, exponential and hypex walls.",
        note="the catalog variable is a radius; the role names the vertical mouth aperture")
_assign("FREEFORM", "g_width_mm", "mouth_width", "Mouth width (rows)",
        "Full mouth width target of a rolled-family rows construction.")
_assign("FREEFORM", "g_height_mm", "mouth_height", "Mouth height (rows)",
        "Full mouth height target of a rolled-family rows construction.")
_assign("FREEFORM", "g_r_lip_mm", "lip_radius", "Torus lip radius (rows)",
        "Tangent-continuous circular lip radius on the rollback rows; zero leaves the wall.")
_assign("FREEFORM", "g_wrap_deg", "lip_radius", "Lip wrap angle (rows)",
        "How far the curled mouth lip wraps around.",
        note="an angle, not a radius; the role names the lip-curvature family")
_assign("FREEFORM", "g_r", "termination_rollback", "Rollback radius (rows)",
        "R-OSSE rollback radius of the rolled mouth.")
_assign("FREEFORM", "g_tmax", "termination_rollback", "Rollback extent (rows)",
        "Normalised extent of the R-OSSE rollback.")
_assign("FREEFORM", "g_terminal_deg", "termination_rollback", "Terminal roll angle (rows)",
        "Final roll turn of the rolled-rectangle mouth.")
_assign("FREEFORM", "exponent", "section_shape", "Alias into the superellipse station",
        "The searched exponent is the superellipse station's field, reached through the FREEFORM alias.")
_assign("FREEFORM", "g_rect_exponent", "section_shape", "Rectangle corner exponent (rows)",
        "Superellipse corner exponent of the rectangular mouth.")
_assign("FREEFORM", "g_rect_turn_deg", "section_shape", "Rectangle transition angle (rows)",
        "Roll turn where the rolled-rectangle cross-section becomes rectangular.")
_assign("FREEFORM", "mouth_exponent", "section_shape", "Mouth superellipse exponent",
        "Superellipse exponent of a superellipse mouth cross-section.")
_assign("FREEFORM", "mouth_corner_mm", "section_shape", "Mouth corner radius",
        "Corner radius of a rounded-rectangle mouth cross-section.")
_assign("FREEFORM", "g_ar_m", "section_shape", "Iwata mouth aspect ratio (rows)",
        "Mouth aspect ratio of the iwata_ar stretch on the verified march.")
_assign("FREEFORM", "g_ar_p", "section_shape", "Iwata AR exponent (rows)",
        "Exponent of the iwata_ar aspect-ratio evolution.")
_assign("FREEFORM", "g_sf_ab", "section_shape", "Superformula a/b ratio (rows)",
        "Anisotropy ratio of the two Gielis superformula radii.")
_assign("FREEFORM", "g_sf_amt", "section_shape", "X-crease amplitude (rows)",
        "Amplitude of the superformula X modulation on the wall.")
_assign("FREEFORM", "g_junction_power", "section_shape", "Corner junction exponent (rows)",
        "Exponent of the Crowe section's corner junction blend.")
_assign("FREEFORM", "g_crown_mm", "section_shape", "Crown rise (rows)",
        "Crown rise of the Crowe section surface between its profiles.")
_assign("FREEFORM", "g_x_amp", "section_shape", "Diagnostic-out X amplitude (rows)",
        "Positive X amplitude keeps the shipped diagonal-out reading.")
_assign("FREEFORM", "g_x_fc", "section_shape", "X growth fraction (rows)",
        "How fast the diagonal X term grows toward the mouth in this hypothesis config.")
_assign("FREEFORM", "h_T", "flare_shape", "H-plane hypex T factor",
        "Selects the hyperbolic-exponential member between catenoidal and exponential.")
_assign("FREEFORM", "v_T", "flare_shape", "V-plane hypex T factor",
        "Selects the hyperbolic-exponential member between catenoidal and exponential.")
_assign("FREEFORM", "g_T", "flare_shape", "Rows family factor (rows)",
        "Salmon family T on the Salmon rows; Fourcade area-law T on the Le Cleac'h rows.")
_assign("FREEFORM", "h_n", "flare_shape", "H-plane bi-radial flare exponent",
        "Power-series flare exponent of the Keele/JBL bi-radial wall contour.")
_assign("FREEFORM", "v_n", "flare_shape", "V-plane bi-radial flare exponent",
        "Power-series flare exponent of the Keele/JBL bi-radial wall contour.")
_assign("FREEFORM", "g_k", "flare_shape", "Throat expansion (rows)",
        "OS throat-expansion exponent in the OSSE and R-OSSE rows kinds.")
_assign("FREEFORM", "g_fc_hz", "flare_shape", "Axisymmetric rows cutoff (rows)",
        "Single cutoff of an axisymmetric Le Cleac'h rows march.")
_assign("FREEFORM", "h_fc_hz", "flare_shape", "H-plane cutoff frequency",
        "Plane-wave cutoff that fixes the flare constant or the tractrix mouth size.")
_assign("FREEFORM", "v_fc_hz", "flare_shape", "V-plane cutoff frequency",
        "Plane-wave cutoff that fixes the flare constant or the tractrix mouth size.")
_assign("FREEFORM", "g_fc_h_hz", "flare_shape", "Horizontal cutoff frequency (rows)",
        "Horizontal-plane Salmon cutoff in the per-azimuth cutoff blend.")
_assign("FREEFORM", "g_fc_v_hz", "flare_shape", "Vertical cutoff frequency (rows)",
        "Vertical-plane Salmon cutoff in the per-azimuth cutoff blend.")
_assign("FREEFORM", "g_decay", "flare_shape", "Spiral decay (rows)",
        "Exponential-spiral decay rate of the rolled-rectangle kind.")
_assign("FREEFORM", "h_R_arc_mm", "throat_radius", "H-plane throat arc radius",
        "Radius of the circular throat arc in the QTW arc rule; the mouth radius is derived.",
        note="an arc radius in the QTW rule, not the throat aperture")
_assign("FREEFORM", "v_R_arc_mm", "throat_radius", "V-plane throat arc radius",
        "Radius of the circular throat arc in the QTW arc rule; the mouth radius is derived.",
        note="an arc radius in the QTW rule, not the throat aperture")


#: The five U3 record-space edits. Roles are *operator roles* taken from the 02 section 4
#: operator table and the ``geometry/edits.py`` construction docstrings; they are NOT knob
#: roles from a catalog label and are flagged as such in the review file.
EDIT_OPERATORS: tuple[dict, ...] = (
    {"name": "vertical_timing", "role": "v_timing", "param": "mouth_height_mm", "unit": "mm",
     "parent": "record", "doses": [-3.0, 3.0],
     "dose_basis": "3 mm target mouth-height change (02 section 4 default target; the edit's "
                   "parameter is a target height, not an increment)",
     "law": "geometry.edits.vertical_timing(rec, mouth_height_mm=parent+delta, hold=0.6, strength=0.5)"},
    {"name": "termination_split", "role": "termination_rollback", "param": "extra_mm",
     "unit": "mm", "parent": 0.0, "doses": [-3.0, 3.0],
     "dose_basis": "3 mm extra outward lip flare (02 section 4 default target)",
     "law": "geometry.edits.termination_split(rec, side='h'|'v', extra_mm=delta)"},
    {"name": "section_steering", "role": "section_shape", "param": "exponent", "unit": None,
     "parent": None, "doses": [-0.5, 0.5],
     "dose_basis": "fixed preview ladder; a dimensionless superellipse exponent has no "
                   "measured mm calibration in this archive",
     "law": "geometry.edits.section_steering(rec, timing='early'|'late', exponent=2+delta)"},
    {"name": "diagonal_pull", "role": "wall_angle_diag", "param": "pull_mm", "unit": "mm",
     "parent": 0.0, "doses": [-3.0, 3.0],
     "dose_basis": "3 mm diagonal radial change (02 section 4 default target)",
     "law": "geometry.edits.diagonal_pull(rec, pull_mm=delta, start=0.7)"},
    {"name": "vertical_beak", "role": "beak_projection", "param": "projection_mm", "unit": "mm",
     "parent": 0.0, "doses": [-3.0, 3.0],
     "dose_basis": "3 mm axial lip projection (02 section 4 default target)",
     "law": "geometry.edits.vertical_beak(rec, projection_mm=delta, start=0.7)"},
)

_EDIT_NOTE = ("termination-overlay negative control: outer shell and source patch not preserved")


def role_for(family: str, knob: str) -> str:
    return KNOB_ROLES.get((str(family), str(knob)), "unknown")


def role_evidence() -> list[dict]:
    """Rows for ``tests/data/di/lineage/knob_roles_review.md`` (deterministic order)."""
    out = []
    for (family, knob), ev in sorted(ROLE_EVIDENCE.items()):
        out.append({"family": family, "knob": knob, **ev})
    return out


# --------------------------------------------------------------------------- host + catalog

def _row(snap, obs_ref: dict) -> dict:
    key = str((obs_ref or {}).get("key") or "")
    i = snap.by_key.get(key)
    if i is None:
        raise DIError("unknown_key", f"no observation {key!r} in generation {snap.generation}")
    return snap.obs[i]


def _host(snap, root, obs_ref: dict) -> dict:
    """Resolve the horn's own run config and seed space; typed reason when it cannot."""
    cache_key_value = (str(Path(root).resolve()), str(getattr(snap, "generation", "")),
                       str((obs_ref or {}).get("key") or ""))
    with _lock:
        hit = _HOST.get(cache_key_value)
    if hit is not None:
        try:
            if hit.get("ok") and hit["_config_inputs"] == _host_source_identity(hit):
                return hit
        except OSError:
            pass
        # Failed hosts may become available, and changed files require a fresh cfg/space.
        with _lock:
            _HOST.pop(cache_key_value, None)
    result = _host_uncached(snap, root, obs_ref)
    if result.get("ok"):
        with _lock:
            if len(_HOST) >= _HOST_MAX:
                _HOST.pop(next(iter(_HOST)))
            _HOST[cache_key_value] = result
    return result


def clear_host_cache() -> None:
    with _lock:
        _HOST.clear()


def _host_uncached(snap, root, obs_ref: dict) -> dict:
    from ..config import ConfigError, load_config
    from ..design.space import DesignSpace
    from ..explorer import launchpad as L
    from ..geometry.record import RecordRefusal, record_for_design

    row = _row(snap, obs_ref)
    key = row["key"]
    try:
        _o, cfg_file, _ddir, design = L._source(Path(root), snap, key)
    except (L.LaunchpadError, FileNotFoundError, OSError) as exc:
        return {"ok": False, "row": row, "status": "not_supported", "code": "no_source_config",
                "reason": str(exc)[:300], "key": key}
    config_inputs: dict[Path, str | None] = {}
    # Launchpad may fall back to the parent run config for a tier directory.
    # Bind the absent higher-priority candidate as well as the loaded bytes.
    tier_config = _ddir.parent.parent / "config.yaml"
    if cfg_file != tier_config:
        config_inputs[tier_config.absolute()] = None
    try:
        cfg = load_config(cfg_file, input_hashes=config_inputs)
    except (ConfigError, OSError, ValueError) as exc:
        return {"ok": False, "row": row, "status": "not_supported", "code": "config_unreadable",
                "reason": f"{type(exc).__name__}: {str(exc)[:260]}", "key": key,
                "config_path": str(cfg_file)}
    try:
        space = DesignSpace.from_config(cfg)
    except Exception as exc:  # noqa: BLE001 - a special-purpose run has no search space
        return {"ok": False, "row": row, "status": "not_supported", "code": "no_design_space",
                "reason": f"{type(exc).__name__}: {str(exc)[:260]}", "key": key,
                "config_path": str(cfg_file)}
    h = str(row.get("design_hash") or "")
    try:
        seed_hash = space.seed.hash()
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "row": row, "status": "not_supported", "code": "seed_unavailable",
                "reason": f"{type(exc).__name__}: {str(exc)[:260]}", "key": key}
    gate = seed_hash[:len(h)] == h if h else False
    if h and not gate:
        # A horn a search FOUND is not its config's seed. Start from its stored parameters, the way
        # Launchpad's Refine does (06 section 1.3). Only an exact hash match is accepted.
        found = _found_horn(cfg, design, h)
        if found is not None:
            cfg, space, seed_hash = found
            gate = True
            design_file = (_ddir / "design.json").absolute()
            config_inputs[design_file] = hashlib.sha256(design_file.read_bytes()).hexdigest()
    record_ok, record_reason, mouth_height = False, None, None
    if gate:
        try:
            from ..geometry.record import descriptors, record_for_design
            rec = record_for_design(space.seed, cfg)
            record_ok = True
            mouth_height = _fin(descriptors(rec).get("mouth_height_mm"))
        except RecordRefusal as exc:
            record_reason = exc.reason
        except Exception as exc:  # noqa: BLE001
            record_reason = f"{type(exc).__name__}: {str(exc)[:160]}"
    return {"ok": True, "row": row, "key": key, "cfg": cfg, "cfg_file": Path(cfg_file),
            "space": space, "family": str(cfg.family), "seed_gate": gate,
            "_config_inputs": config_inputs,
            "seed_hash": seed_hash, "record_ok": record_ok, "record_reason": record_reason,
            "record_mouth_height_mm": mouth_height}


def _found_horn(cfg, design: dict, design_hash: str):
    """``(cfg, space, seed_hash)`` seeded with a stored design's own parameters, or None."""
    from ..design.space import DesignSpace

    gen = design.get("generator")
    if cfg.generator and isinstance(gen, dict) and isinstance(gen.get("knobs"), dict):
        seed = copy.deepcopy(gen["knobs"])
    elif cfg.generator:
        return None                 # params hold generated geometry, not this config's knobs
    else:
        seed = copy.deepcopy(design["params"])
    raw = copy.deepcopy(cfg.raw)
    raw["seed_params"] = copy.deepcopy(seed)
    bounds = copy.deepcopy(dict(cfg.bounds_raw))
    for key, b in bounds.items():
        value = _fin(seed.get(key))
        lo, hi = _fin((b or {}).get("lo")), _fin((b or {}).get("hi"))
        if value is None or lo is None or hi is None:
            continue
        searched = b.get("search", True) is not False and hi > lo
        if not searched and not lo <= value <= hi:      # a frozen knob must hold this horn's value
            bounds[key] = {**b, "lo": value, "hi": value, "search": False}
    raw["bounds"] = copy.deepcopy(bounds)
    try:
        new = replace(cfg, seed_params=seed, bounds_raw=bounds, raw=raw)
        space = DesignSpace.from_config(new)
        seed_hash = space.seed.hash()
    except Exception:  # noqa: BLE001 - an unreproducible design keeps the typed seed refusal
        return None
    return (new, space, seed_hash) if seed_hash[:len(design_hash)] == design_hash else None


def _catalog_typologies(family: str) -> list[str]:
    try:
        from ..design.params import _catalog
        cat = _catalog()
    except Exception:  # noqa: BLE001 - an absent catalog only means no extra metadata
        return []
    return [n for n, t in (cat.get("typologies") or {}).items()
            if str(t.get("family")) == str(family)]


def _agree(values):
    present = [v for v in values if v not in (None, "", {})]
    if not present:
        return None
    first = present[0]
    return first if all(v == first for v in present) else None


def knob_meta(cfg, family: str, key: str) -> dict:
    """Label/unit/summary/hard limits for one searched knob (never guessed).

    Values are used only when every documented typology that lists the knob agrees; the
    run's own typology (``cfg.name``) is consulted first. Disagreement means "not stated".
    """
    from ..design.params import bounds_for, describe
    from ..explorer import launchpad as L
    names = _catalog_typologies(family)
    typed = [n for n in names if key in (((_typology_knobs(n)) or []))]
    own = getattr(cfg, "name", None)
    order = ([own] if own in typed else []) + [n for n in typed if n != own]
    docs = []
    for n in order:
        try:
            d = describe(n, key)
        except Exception:  # noqa: BLE001
            continue
        if d.get("documented") and str(d.get("knob")) == str(key):
            docs.append(d)
    label = _agree([d.get("label") for d in docs])
    unit = _agree([d.get("unit") for d in docs])
    summary = _agree([d.get("summary") for d in docs])
    hard_lo = _agree([((bounds_for(n, key) or {}).get("hard") or {}).get("lo") for n in order])
    hard_hi = _agree([((bounds_for(n, key) or {}).get("hard") or {}).get("hi") for n in order])
    if hard_lo is None or hard_hi is None:
        # launchpad's family-agreed hard limits (same "all documented typologies agree" rule)
        cat = L._catalog(family, key)
        hard_lo = cat.get("hard_lo") if hard_lo is None else hard_lo
        hard_hi = cat.get("hard_hi") if hard_hi is None else hard_hi
    return {"label": label, "unit": unit, "summary": summary,
            "hard_lo": _fin(hard_lo), "hard_hi": _fin(hard_hi),
            "documented": bool(docs), "typologies": order[:8]}


def _typology_knobs(name: str) -> list[str]:
    try:
        from ..design.params import _catalog
        return list(((_catalog().get("typologies") or {}).get(name) or {}).get("knob_names") or [])
    except Exception:  # noqa: BLE001
        return []


def _fin(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _seed_value(space, key: str):
    if hasattr(space, "seed_knobs"):
        return space.seed_knobs.get(key)
    from ..design import families
    try:
        return families.param_get(space.family, space.seed.params, key)
    except KeyError:
        return None


# --------------------------------------------------------------------------- authority

def compute_authority(space, cfg, x0=None, *, feasible: bool = True) -> dict:
    """One Jacobian (+ feasible steps) at the parent point for every searched knob.

    Expensive by design (V-11: 13.5 s Jacobian, 29 s feasible steps on the pilot); never
    call it from a GET.
    """
    import time

    from ..geometry import sensitivity

    x0 = sensitivity.seed_unit(space) if x0 is None else x0
    t0 = time.perf_counter()
    jac = sensitivity.jacobian(space, cfg, x0)
    t1 = time.perf_counter()
    feas = sensitivity.feasible_steps(space, cfg, x0) if feasible else {}
    t2 = time.perf_counter()
    knobs = {}
    for i, key in enumerate(jac.keys):
        rms = _fin(jac.col_rms_mm[i])
        mx = _fin(jac.col_max_mm[i]) if jac.col_max_mm is not None else None
        if key in jac.failed and (rms is None or rms == 0.0):
            knobs[key] = {"status": "refused", "reason": str(jac.failed[key])[:200],
                          "rms_mm_per_unit": rms, "max_mm_per_unit": mx, "index": i}
        elif rms is None:
            knobs[key] = {"status": "not_computed", "reason": "no column", "index": i}
        elif rms < sensitivity.INACTIVE_MM:
            knobs[key] = {"status": "inactive", "rms_mm_per_unit": rms, "max_mm_per_unit": mx,
                          "index": i}
        elif rms < sensitivity.WEAK_MM:
            knobs[key] = {"status": "weak", "rms_mm_per_unit": rms, "max_mm_per_unit": mx,
                          "index": i}
        else:
            knobs[key] = {"status": "active", "rms_mm_per_unit": rms, "max_mm_per_unit": mx,
                          "index": i}
        if key in feas and key in knobs:
            f = feas[key]
            lo = _fin(f.get("feasible_unit_lo"))
            hi = _fin(f.get("feasible_unit_hi"))
            knobs[key]["feasible_unit"] = {
                "x0": float(x0[i]),
                "plus": None if hi is None else max(0.0, hi - float(x0[i])),
                "minus": None if lo is None else max(0.0, float(x0[i]) - lo),
                "lo_frac": _fin(f.get("lo_frac")), "hi_frac": _fin(f.get("hi_frac")),
            }
    return {"schema": AUTHORITY_SCHEMA, "design_hash": str(getattr(space.seed, "hash", lambda: "")()),
            "x0": [float(v) for v in x0], "keys": list(jac.keys), "knobs": knobs,
            "thresholds": {"inactive_mm": sensitivity.INACTIVE_MM,
                           "weak_mm": sensitivity.WEAK_MM},
            "timings_s": {"jacobian": round(t1 - t0, 3),
                          "feasible_steps": round(t2 - t1, 3)},
            "axis": "surface RMS mm per FULL knob range (geometric, not acoustic)"}


def _host_source_identity(host: dict) -> dict[Path, str | None]:
    import hashlib

    current = {}
    for path, expected in host["_config_inputs"].items():
        if expected is None and not path.exists():
            current[path] = None
        else:
            current[path] = hashlib.sha256(path.read_bytes()).hexdigest()
    return current


def _authority_key(snap, root, host: dict) -> tuple:
    return (str(Path(root).resolve()), str(snap.generation), str(host["key"]))


def remember_authority(snap, root, host: dict, table: dict) -> None:
    """Keep one table for this process, bound to the config bytes it was computed from."""
    with _lock:
        key = _authority_key(snap, root, host)
        _AUTH.pop(key, None)
        if len(_AUTH) >= _AUTH_MAX:
            _AUTH.pop(next(iter(_AUTH)))
        _AUTH[key] = (dict(host["_config_inputs"]), host["seed_hash"], table)


def cached_authority(snap, root, host: dict) -> dict | None:
    """The computed table for this exact host, or None. Never computes."""
    with _lock:
        hit = _AUTH.get(_authority_key(snap, root, host))
    if hit is None or hit[0] != host.get("_config_inputs") or hit[1] != host.get("seed_hash"):
        return None
    return hit[2]


def clear_authority_cache() -> None:
    with _lock:
        _AUTH.clear()


def authority_digest(table: dict) -> str:
    """Content identity of a table; the wall-clock timings are not part of it."""
    from . import contracts as C
    return C.digest({k: v for k, v in table.items() if k != "timings_s"})


def authority_refusal(host: dict) -> str | None:
    """Why this horn can never get a table, or None when it can."""
    if not host.get("ok"):
        return str(host.get("reason") or host.get("status"))
    if not host.get("seed_gate"):
        return "parent_seed_mismatch"
    if not host.get("record_ok"):
        return str(host.get("record_reason") or "record_unavailable")
    return None


def authority_state(snap, root, obs_ref: dict) -> dict:
    """``computed`` / ``not_computed`` / ``refused`` for one horn. Never computes."""
    host = _host(snap, root, obs_ref)
    reason = authority_refusal(host)
    if reason is not None:
        return {"status": "refused", "reason": reason}
    table = cached_authority(snap, root, host)
    if table is None:
        return {"status": "not_computed"}
    return {"status": "computed", "digest": authority_digest(table), "knobs": len(table["knobs"])}


def ensure_authority(snap, root, obs_ref: dict) -> dict:
    """Compute this horn's table on an explicit request and keep it in memory.

    One computation runs at a time, so a second click waits and then reads the first result.
    """
    with _compute_lock:
        host = _host(snap, root, obs_ref)
        reason = authority_refusal(host)
        if reason is not None:
            return {"status": "refused", "reason": reason}
        if cached_authority(snap, root, host) is None:
            try:
                table = compute_authority(host["space"], host["cfg"])
            except Exception as exc:  # noqa: BLE001 - a refused parent is typed, not a crash
                return {"status": "refused", "reason": f"{type(exc).__name__}: {str(exc)[:240]}"}
            try:
                changed = _host_source_identity(host) != host["_config_inputs"]
            except OSError:
                changed = True
            if changed:
                raise DIError("inputs_changed", "the run's config changed while knob doses were "
                                                "being computed; compute them again")
            remember_authority(snap, root, host, table)
    return authority_state(snap, root, obs_ref)


def authority(snap, root, obs_ref: dict, operator_id: str) -> dict:
    """Geometric authority of one operator at the parent point (02 section 4).

    ``knob:<param>`` reads the in-memory table, computing it when absent (offline path, up to
    about a minute). ``edit:``/``xfam:``/``s8:`` return ``not_computed`` with the reason.
    """
    if operator_id.startswith("edit:"):
        return {"status": "not_computed", "evaluated_at": "not_applicable",
                "reason": "record-space edit: geometric authority is established by the DI4 "
                          "preview, not by a knob column"}
    if operator_id.startswith(("xfam:", "s8:")):
        return {"status": "not_computed", "evaluated_at": "not_applicable",
                "reason": "plan-only operator: no knob column exists for this route"}
    if not operator_id.startswith("knob:"):
        raise DIError("unknown_operator", f"not a registered operator id: {operator_id!r}")
    knob = operator_id[len("knob:"):]
    state = ensure_authority(snap, root, obs_ref)
    if state["status"] != "computed":
        return {**state, "evaluated_at": "parent"}
    table = cached_authority(snap, root, _host(snap, root, obs_ref))
    if table is None:
        raise DIError("inputs_changed", "the run's config changed; compute knob doses again")
    entry = (table.get("knobs") or {}).get(knob)
    if entry is None:
        return {"status": "not_computed", "evaluated_at": "parent",
                "reason": f"{knob!r} is not a searched knob of this horn's run"}
    return {"status": entry["status"], "rms_mm_per_unit": entry.get("rms_mm_per_unit"),
            "max_mm_per_unit": entry.get("max_mm_per_unit"),
            "failed": entry.get("reason"), "evaluated_at": "parent",
            "design_hash": table.get("design_hash"),
            "axis": table.get("axis"),
            "feasible_unit": entry.get("feasible_unit")}


# --------------------------------------------------------------------------- dose rule

def _sig4(v: float) -> float:
    """Four significant figures, rounded toward zero so a dose never leaves its limit."""
    out = float(f"{v:.{SIG_FIGS}g}")
    if abs(out) > abs(v):
        step = 10.0 ** (math.floor(math.log10(abs(v))) - SIG_FIGS + 1)
        out = float(f"{math.copysign(abs(out) - step, v):.{SIG_FIGS}g}")
    return out


def _dose_pair(space, x0, index: int, knob: str, authority_entry: dict | None) -> dict:
    """Two-sided doses in knob units per 02 section 4 (target 3 mm RMS wall displacement)."""
    out = {"doses": None, "dose_basis": None, "dose_unit": None, "reasons": []}
    if not authority_entry:
        out["reasons"].append("knob doses not computed yet")
        return out
    status = authority_entry.get("status")
    if status in ("inactive", "refused", "not_computed"):
        out["reasons"].append(f"authority {status}: no dose")
        return out
    rms = _fin(authority_entry.get("rms_mm_per_unit"))
    if rms is None or rms <= 0.0:
        out["reasons"].append("non-positive authority column: no dose")
        return out
    want = DOSE_TARGET_RMS_MM / rms
    feas = authority_entry.get("feasible_unit") or {}
    bound = space.bounds.get(knob)
    if bound is None:
        out["reasons"].append("knob not in the run's bound table")
        return out
    doses = []
    for sign, side in ((-1.0, "minus"), (1.0, "plus")):
        cap = _fin(feas.get(side))
        if cap is None:
            out["reasons"].append(f"feasible step ({side}) not computed: no dose")
            return out
        limit = min(cap, DOSE_UNIT_MAX)
        if limit < DOSE_UNIT_MIN:
            out["reasons"].append(f"feasible step ({side}) {cap:.3g} unit < {DOSE_UNIT_MIN}")
            return out
        step = min(max(want, DOSE_UNIT_MIN), limit)
        delta = float(bound.from_unit(float(x0[index]) + sign * step) - bound.from_unit(float(x0[index])))
        if not math.isfinite(delta) or delta == 0.0:
            out["reasons"].append(f"zero/non-finite knob delta ({side})")
            return out
        doses.append(_sig4(delta if sign > 0 else -abs(delta)))
    out.update(doses=sorted(doses),
               dose_basis=(f"target {DOSE_TARGET_RMS_MM:g} mm RMS wall displacement from the "
                           f"Jacobian (col_rms_mm {rms:.6g} mm/unit); clipped to "
                           f"[{DOSE_UNIT_MIN}, min(feasible, {DOSE_UNIT_MAX})] unit steps"),
               dose_unit="knob unit (log-bound)" if getattr(bound, "log", False) else "knob unit")
    return out


# --------------------------------------------------------------------------- catalog

def catalog_for(snap, root, obs_ref: dict, roles: list[str] | None = None) -> dict:
    """Operators + the omitted list with reasons (01 section 4.4).

    Returns ``{"status": "ok"|"not_supported", "items": [...], "omitted": [...],
    "host": {...}}``. ``roles=None``/``[]`` means every searched knob (the "other knobs with
    geometric authority" list).
    """
    wanted = [str(r) for r in (roles or []) if r]
    bad = [r for r in wanted if r not in KNOB_ROLES_VOCAB]
    if bad:
        raise DIError("bad_value", f"unknown knob role(s) {sorted(set(bad))} outside {ROLES_VERSION}")
    host = _host(snap, root, obs_ref)
    if not host["ok"]:
        return {"status": "not_supported", "items": [], "omitted": [],
                "host": {"key": host.get("key"), "code": host.get("code"),
                         "reason": host.get("reason"), "config_path": host.get("config_path")}}
    space, cfg, row = host["space"], host["cfg"], host["row"]
    from ..geometry import sensitivity
    x0 = sensitivity.seed_unit(space)
    table = cached_authority(snap, root, host)
    auth_knobs = (table or {}).get("knobs") or {}
    family = host["family"]
    items, omitted = [], []
    keys = space.keys()
    for i, knob in enumerate(keys):
        role = role_for(family, knob)
        if wanted and role not in wanted:
            continue
        meta = knob_meta(cfg, family, knob)
        parent_value = _seed_value(space, knob)
        bound = space.bounds.get(knob)
        source_span = None if bound is None else [_fin(bound.lo), _fin(bound.hi)]
        entry = auth_knobs.get(knob)
        auth = ({"status": "not_computed", "rms_mm_per_unit": None, "evaluated_at": "parent",
                 "reason": "knob doses not computed yet"}
                if entry is None else
                {"status": entry["status"], "rms_mm_per_unit": entry.get("rms_mm_per_unit"),
                 "max_mm_per_unit": entry.get("max_mm_per_unit"),
                 "failed": entry.get("reason"), "evaluated_at": "parent"})
        dose = _dose_pair(space, x0, i, knob, entry)
        if dose["doses"] and _fin(parent_value) is not None and any(
                (meta["hard_lo"] is not None and parent_value + d < meta["hard_lo"])
                or (meta["hard_hi"] is not None and parent_value + d > meta["hard_hi"])
                for d in dose["doses"]):
            dose.update(doses=None, dose_basis=None)
            dose["reasons"].append("suggested dose leaves the documented hard limits: no dose")
        route = "exact_parent_refine" if host["seed_gate"] else "not_supported"
        feasibility = {
            "route": route,
            "parent_seed_gate": "pass" if host["seed_gate"] else "fail",
            "size_policy": "unknown",
            "size_policy_note": ("feasible_steps uses the brief's legacy hard build box; new "
                                 "campaigns use the size5 soft policy (DI5 campaign_size_policy)"),
            "feasible_unit_step": None if entry is None else entry.get("feasible_unit"),
            "notes": [] if host["seed_gate"] else [
                f"the draft seed {host['seed_hash'][:12]} does not reproduce this horn's hash "
                f"({row.get('design_hash')})"],
        }
        op = {"id": f"knob:{knob}", "version": OPERATOR_VERSION, "family": family,
              "knob": knob, "unit": meta.get("unit"), "role": role,
              "label": meta.get("label"), "summary": meta.get("summary"),
              "parent_value": _fin(parent_value) if isinstance(parent_value, (int, float)) else parent_value,
              "doses": dose["doses"], "dose_basis": dose["dose_basis"],
              "hard_lo": meta.get("hard_lo"), "hard_hi": meta.get("hard_hi"),
              "source_span": source_span,
              "authority": auth, "feasibility": feasibility,
              "notes": [n for n in (ROLE_EVIDENCE.get((family, knob), {}).get("note"),) if n]}
        if dose["reasons"]:
            op["dose_notes"] = dose["reasons"]
        if entry is not None and entry.get("status") == "inactive":
            omitted.append({"operator": op["id"],
                            "reason": f"inactive at this point ({entry.get('rms_mm_per_unit')} mm "
                                      f"RMS per unit)"})
            continue
        items.append(op)
    if host["record_ok"]:
        for spec in EDIT_OPERATORS:
            role = spec["role"]
            if wanted and role not in wanted:
                continue
            parent = spec["parent"]
            if parent == "record":
                parent = host.get("record_mouth_height_mm")
            items.append({
                "id": f"edit:{spec['name']}", "version": OPERATOR_VERSION, "family": family,
                "operator": spec["name"], "parameter": spec["param"], "unit": spec["unit"],
                "role": role, "label": f"record edit: {spec['name']}",
                "summary": spec["law"], "parent_value": parent,
                "doses": list(spec["doses"]), "dose_basis": spec["dose_basis"],
                "hard_lo": None, "hard_hi": None, "source_span": None,
                "authority": {"status": "not_computed", "evaluated_at": "not_applicable",
                              "reason": "record-space edit: authority is established by the DI4 preview"},
                "feasibility": {"route": "changed_child_preview_only",
                                "parent_seed_gate": "pass" if host["seed_gate"] else "fail",
                                "size_policy": "unknown",
                                "feasible_unit_step": None,
                                "notes": [_EDIT_NOTE]},
                "notes": [_EDIT_NOTE],
            })
    return {"status": "ok", "items": items, "omitted": omitted,
            "host": {"key": host["key"], "family": family, "config_path": host["cfg_file"].as_posix(),
                     "seed_gate": bool(host["seed_gate"]),
                     "record": ("ok" if host["record_ok"] else
                                (f"refused: {host['record_reason']}" if host["record_reason"]
                                 else "not_checked: seed gate failed")),
                     "authority": "cached" if table is not None else "not_computed"}}


def operators_for(snap, root, obs_ref: dict, roles: list[str]) -> list[dict]:
    """Registered operators (``op-v1``) carrying any requested role (all when empty)."""
    return catalog_for(snap, root, obs_ref, roles)["items"]


__all__ = ["OPERATOR_VERSION", "AUTHORITY_SCHEMA", "DOSE_TARGET_RMS_MM", "KNOB_ROLES",
           "ROLE_EVIDENCE", "EDIT_OPERATORS", "role_for", "role_evidence", "knob_meta",
           "compute_authority", "ensure_authority", "authority_state", "authority_digest",
           "remember_authority", "cached_authority",
           "clear_authority_cache", "clear_host_cache", "authority", "catalog_for", "operators_for"]
