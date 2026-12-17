"""Versioned rows-family adapter for the Keele/JBL sweep construction.

Registered family kind: ``keele_sweep_v1`` (new identity, NOT ``biradial``).
The kernel is :mod:`._keele_sweep_v1`; this layer owns the rows-block contract,
the driver/brief binding, the implementation digest and the replay guard.

The module deliberately does not import ``family_registry``: dispatch stays
unchanged until the parent integrator adds the one-line registration.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

import numpy as np

from . import _keele_sweep_v1 as kernel
from . import profiles
from .registry import GeneratorError

KINDS = (kernel.ROWS_TYPE,)
SCHEMA = kernel.SCHEMA
SPEC_KEYS = frozenset({"name", "rows", "n_phi", "n_s", "wall_thickness_mm", "span", "knobs"})
ROW_KEYS = frozenset({"type", "schema", "implementation_sha256", "driver"})


def is_family_spec(spec) -> bool:
    """True only for this construction; a profile loft is never matched."""
    return (isinstance(spec, dict) and isinstance(spec.get("rows"), dict)
            and spec["rows"].get("type") in KINDS)


def shape_keys() -> frozenset:
    return kernel.SHAPE_KEYS


def default_shape() -> dict:
    return kernel.default_shape()


def implementation_digest() -> str:
    digest = hashlib.sha256()
    for path in (Path(__file__), Path(kernel.__file__), Path(profiles.__file__)):
        data = path.read_bytes().replace(b"\r\n", b"\n")
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()


def _driver(brief) -> dict:
    if not isinstance(brief, dict):
        raise GeneratorError("keele-sweep family: the brief is required (driver + envelope)")
    try:
        return kernel.driver_spec(brief.get("driver"))
    except GeneratorError:
        raise
    except Exception as exc:
        raise GeneratorError(f"keele-sweep family: invalid driver: {exc}") from exc


def _grid_values(spec: dict) -> dict:
    out = {}
    for key in ("n_phi", "n_s", "wall_thickness_mm"):
        if key not in spec:
            raise GeneratorError(f"keele-sweep family: missing grid key {key!r}")
        value = spec[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise GeneratorError(f"keele-sweep family: {key} must be a finite number")
        out[key] = int(value) if key in ("n_phi", "n_s") else float(value)
    if out["n_phi"] < 9:
        raise GeneratorError("keele-sweep family: n_phi must be >= 9")
    if out["n_s"] < 8:
        raise GeneratorError("keele-sweep family: n_s must be >= 8")
    if out["wall_thickness_mm"] <= 0.0:
        raise GeneratorError("keele-sweep family: wall_thickness_mm must be positive")
    return out


def _shape(spec: dict, knobs: dict, *, require_digest: bool = False, brief=None):
    if not is_family_spec(spec) or set(spec) - SPEC_KEYS:
        # A profile-loft block (typology anchors) is not this construction.
        if isinstance(spec, dict) and ({"profile_h", "profile_v"} & set(spec)
                                      or (isinstance(spec.get("rows"), dict)
                                          and spec["rows"].get("type") not in KINDS)):
            raise GeneratorError(
                "keele-sweep family: a profile loft (independent H/V meridians) is not the "
                "Keele sweep construction: it has no rotational sweep, no intersection/trim, "
                "no round-to-profile connector and no gap.  Use typology: biradial and label "
                "it KEELE_PROFILE_LOFT; never call it a Bi-Radial.")
        raise GeneratorError("keele-sweep family: invalid generator specification")
    rows = spec["rows"]
    if set(rows) - {"type", "schema", "implementation_sha256", "driver"}:
        raise GeneratorError("keele-sweep family: unknown rows metadata")
    if spec.get("span", "quarter") != "quarter":
        raise GeneratorError("keele-sweep family requires quarter symmetry (two wall pairs)")
    if require_digest or "implementation_sha256" in rows:
        if rows.get("schema") != SCHEMA or rows.get("implementation_sha256") != implementation_digest():
            raise GeneratorError(
                "keele-sweep family: saved recipe schema/digest does not match this implementation")
        saved = rows.get("driver")
        if brief is not None and saved != _driver(brief):
            raise GeneratorError("keele-sweep family: saved driver differs from the brief driver")
    else:
        saved = rows.get("driver")
    if not isinstance(knobs, dict):
        raise GeneratorError("keele-sweep family: knobs must be a mapping")
    expected = {"g_" + k for k in kernel.SHAPE_KEYS}
    if set(knobs) != expected:
        raise GeneratorError(
            f"keele-sweep family knob mismatch: expected {sorted(expected)}, "
            f"got {sorted(knobs)}")
    shape = {k: knobs["g_" + k] for k in kernel.SHAPE_KEYS}
    if brief is not None:
        driver = _driver(brief)
    elif saved is not None:
        # A persisted recipe carries its own driver; validate_grid_params has no
        # brief by contract, so the saved driver is the authoritative one.
        driver = kernel.driver_spec(saved)
    else:
        raise GeneratorError("keele-sweep family: a driver (brief or saved recipe) is required")
    try:
        shape = kernel.validate_shape(shape, driver)
    except GeneratorError as exc:
        raise GeneratorError(f"keele-sweep family shape: {exc}") from exc
    return shape, driver, _grid_values(spec)


def design_params(spec: dict, knobs: dict, brief: dict) -> dict:
    """Generator block + knobs -> ``{"grid": block}`` (recipe, JSON-safe)."""
    shape, driver, grid = _shape(spec, knobs, brief=brief)
    rows = {
        "type": KINDS[0],
        "schema": SCHEMA,
        "implementation_sha256": implementation_digest(),
        "driver": driver,
    }
    block = {"rows": rows, **grid, "knobs": {k: v for k, v in knobs.items()}, "span": "quarter"}
    resolve_grid(block, brief)
    return {"grid": block}


def validate_grid_params(block: dict) -> None:
    _shape(block, block.get("knobs"), require_digest=True)


def _envelope_check(meta: dict, brief: dict, outer: np.ndarray) -> None:
    extents = [2.0 * float(np.max(np.abs(outer[..., 0]))),
               2.0 * float(np.max(np.abs(outer[..., 1]))),
               float(np.ptp(outer[..., 2]))]
    for actual, key in zip(extents, ("max_mouth_w_mm", "max_mouth_h_mm", "max_depth_mm")):
        limit = ((brief or {}).get("envelope") or {}).get(key)
        if limit is not None and actual > float(limit):
            raise GeneratorError(f"invalid_envelope: {key} {actual:.3f} exceeds {limit}")


def resolve_grid(block: dict, brief: dict) -> dict:
    """Materialize the exact acoustic inner AND mitered exterior shell, CPU only."""
    if isinstance(block, dict) and ({"profile_h", "profile_v"} & set(block)):
        raise GeneratorError(
            "keele-sweep family: a profile loft (independent H/V meridians) is not the "
            "Keele sweep construction: no sweep, no intersection/trim, no connector, no gap.")
    shape, driver, grid = _shape(block, block.get("knobs"), require_digest=True, brief=brief)
    inner, outer, meta = kernel.build_grid(shape, driver, grid["n_phi"], grid["n_s"],
                                          grid["wall_thickness_mm"])
    _envelope_check(meta, brief, outer)
    meta.update(construction_label=SCHEMA, implementation_sha256=implementation_digest(),
                driver=driver, shape=dict(shape))
    return {"inner_points": inner, "outer_points": outer, "meta": meta}


def validate_search_config(spec: dict, seed: dict, bounds: dict, brief: dict) -> None:
    """Every physical knob needs one explicit matching bound; refuse dormant keys."""
    from hornlab_search.design.space import Bound  # local: avoids a config import cycle
    _shape(spec, seed, brief=brief)
    expected = {"g_" + k for k in kernel.SHAPE_KEYS}
    if set(bounds) != expected:
        raise GeneratorError("keele-sweep family: every physical knob needs a matching bound")
    for key in expected:
        bound, value = bounds[key], seed[key]
        if not isinstance(bound, Bound):
            raise GeneratorError(f"keele-sweep family: {key} bound is not a Bound")
        if not bound.lo <= value <= bound.hi:
            raise GeneratorError(f"keele-sweep family: {key} seed is outside its bounds")
        if not bound.search and not (bound.lo == bound.hi == value):
            raise GeneratorError(f"keele-sweep family: {key} fixed bound must equal its seed")
        if bound.log:
            raise GeneratorError("keele-sweep family: use explicit linear physical bounds")
        for endpoint in (bound.lo, bound.hi):
            _shape(spec, {**seed, key: endpoint}, brief=brief)
