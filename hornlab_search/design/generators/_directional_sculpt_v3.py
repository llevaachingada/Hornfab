"""Versioned native-return driver transition for the CPU directional-sculpt lane."""
from __future__ import annotations

import math

import numpy as np
from scipy.interpolate import BPoly, CubicSpline

from . import _directional_sculpt_v2 as prior

SCHEMA = "directional-sculpt-v3-native-entry"


def _require_keys(mapping, allowed, name):
    if not isinstance(mapping, dict) or set(mapping) - set(allowed):
        raise ValueError(f"invalid {name} keys")


def validate(spec, r0):
    """Reject malformed or inactive controls before calling the pinned profile."""
    _require_keys(spec, ("laws", "n_phi", "n_core", "n_ret", "station_gamma", "join_deg",
                         "entry", "slot", "front_plane", "return", "r0", "wall_thickness_mm"), "spec")
    for key, default, minimum in (("n_phi", 49, 3), ("n_core", 140, 20), ("n_ret", 40, 4)):
        n = spec.get(key, default)
        if type(n) is not int or n < minimum:
            raise ValueError(f"{key} must be an integer >= {minimum}")
    if not math.isfinite(r0) or r0 <= 0 or not 0 < float(spec.get("station_gamma", 1.35)) <= 4:
        raise ValueError("invalid source radius or station exponent")
    entry = spec.get("entry")
    if entry is not None:
        _require_keys(entry, ("length_mm", "angle_deg"), "entry")
        if not math.isfinite(float(entry["length_mm"])) or not 0 < float(entry["length_mm"]):
            raise ValueError("entry length must be finite and positive")
        if not 0 < float(entry.get("angle_deg", 2.0)) < 45:
            raise ValueError("entry angle must be between 0 and 45 degrees")
    ret = spec.get("return", {})
    _require_keys(ret, ("native", "rho_mm", "end_deg", "blend_mm"), "return")
    if type(ret.get("native", False)) is not bool:
        raise ValueError("return.native must be boolean")
    if ret.get("native"):
        if set(ret) != {"native"} or spec.get("slot") is not None or spec.get("front_plane") is not None:
            raise ValueError("native return cannot be combined with slot, front_plane or independent return settings")
    else:
        join = float(spec.get("join_deg", 72.0))
        if not 0 < join < 90 or not max(90, join) < float(ret.get("end_deg", 200.0)) < 270:
            raise ValueError("invalid independent return angle")
        blend = float(ret.get("blend_mm", 12.0))
        if not math.isfinite(blend) or blend <= 0:
            raise ValueError("return blend must be finite and positive")
    slot = spec.get("slot")
    if slot is not None:
        _require_keys(slot, ("depth_h_mm", "depth_v_mm", "recover_mm", "pow", "k"), "slot")
        depth = [float(slot[key]) for key in ("depth_h_mm", "depth_v_mm") if key in slot]
        recovery = float(slot["recover_mm"])
        positive = [float(slot.get("pow", 2.0)), float(slot.get("k", 1.0)), recovery]
        if entry is None or "depth_h_mm" not in slot or not all(math.isfinite(d) and 0 <= d < recovery for d in depth):
            raise ValueError("slot requires driver entry and finite depths below recovery")
        if not all(math.isfinite(v) and v > 0 for v in positive):
            raise ValueError("slot exponent, ramp and recovery must be finite and positive")
    laws = spec["laws"]
    if set(laws) != set(prior.ROSSE_KEYS):
        raise ValueError("expected exactly the R-OSSE angular laws")
    psi = np.linspace(0, math.pi / 2, 1441)
    laws = laws if ret.get("native") else dict(laws, rho_mm=ret.get("rho_mm", 30.0))
    for key, law in laws.items():
        _validate_law(key, law, psi)


def _validate_law(key, law, psi):
    if isinstance(law, dict):
        _require_keys(law, ("anchors", "superellipse", "value", "pinch", "lobes"), key)
        if len(set(law) & {"anchors", "superellipse", "value"}) != 1:
            raise ValueError(f"{key} needs one base angular law")
        if "superellipse" in law:
            se = law["superellipse"]
            _require_keys(se, ("a", "b", "n"), "superellipse")
            if not all(math.isfinite(float(se[k])) and float(se[k]) > 0 for k in ("a", "b", "n")) or float(se["n"]) < 2:
                raise ValueError("invalid superellipse axes or exponent")
        if "pinch" in law:
            pin = law["pinch"]
            _require_keys(pin, ("amp", "axis", "pow"), "pinch")
            power = float(pin.get("pow", 4.0))
            if pin.get("axis", "h") not in ("h", "v") or not math.isfinite(power) or power < 2:
                raise ValueError("invalid pinch axis or power")
        for lobe in law.get("lobes", []):
            _require_keys(lobe, ("amp", "psi_deg", "width_deg"), "lobe")
            if not 0 <= float(lobe["psi_deg"]) <= 90 or not 0 < float(lobe["width_deg"]) <= 90:
                raise ValueError("invalid lobe centre or width")
    values = prior.angular_law(law, psi)
    if not np.all(np.isfinite(values)):
        raise ValueError(f"{key} angular law must be finite")
    if key in {"R", "rho_mm", "q", "k", "b"} and np.min(values) <= 0:
        raise ValueError(f"{key} angular law must stay positive between anchors")
    if key in {"a", "a0"} and np.max(np.abs(values)) >= 90:
        raise ValueError(f"{key} angular law must stay within (-90, 90) degrees")


def native_entry(z, r, radius, length, angle):
    """C2 entry fitted to the native forward branch around the transition."""
    j = int(np.searchsorted(z, length))
    # Wider knot spacing limits cancellation in the second derivative at the join.
    stride = 8
    lo, hi = j - 4 * stride, j + 4 * stride
    if lo < 0 or hi >= len(z) or not np.all(np.diff(z[:hi + 1]) > 0):
        raise ValueError("entry transition requires a resolved, single-valued forward branch")
    native = CubicSpline(z[lo:hi + 1:stride], r[lo:hi + 1:stride])
    return BPoly.from_derivatives(
        [0.0, length],
        [[radius, math.tan(math.radians(angle)), 0.0], [float(native(length, n)) for n in range(3)]],
        extrapolate=False,
    )


def build_rows(spec, r0):
    validate(spec, r0)
    if not spec.get("return", {}).get("native"):
        raise ValueError("use the frozen v2 kernel for the independent-return comparison")
    entry = spec.get("entry")
    n_s = int(spec.get("n_core", 140)) + int(spec.get("n_ret", 40))
    psis = np.linspace(0, math.pi / 2, spec.get("n_phi", 49))
    u = np.linspace(0, 1, n_s + 1) ** float(spec.get("station_gamma", 1.35))
    rows, info = [], []
    for psi in psis:
        params = prior.row_params(spec["laws"], psi, r0)
        t, z, r = prior._rosse_dense(params)
        apex = int(np.argmax(z))
        if not (np.isfinite(z).all() and np.isfinite(r).all() and np.min(r) > 0 and
                np.all(np.diff(z[:apex + 1]) > 0) and np.all(np.diff(z[apex:]) < 0)):
            raise ValueError("native return requires finite positive radii and one axial turning point")
        x, y = np.interp(u, t, z), np.interp(u, t, r)
        forward_z, forward_r = z[:apex + 1].copy(), r[:apex + 1].copy()
        native = math.degrees(math.atan2(r[1] - r[0], z[1] - z[0]))
        metadata = {"psi_deg": math.degrees(psi), "native_entry_deg": native,
                    "apex_z_mm": float(z[apex]), "apex_r_mm": float(r[apex])}
        if entry is not None:
            length, angle = float(entry["length_mm"]), float(entry.get("angle_deg", 2.0))
            if length >= 0.5 * z[apex]:
                raise ValueError("entry length must be inside the first half of the native forward branch")
            transition = native_entry(forward_z, forward_r, r0, length, angle)
            adapt = (u <= t[apex]) & (x < length)
            y[adapt] = transition(x[adapt])
            forward_r[forward_z < length] = transition(forward_z[forward_z < length])
            if np.min(forward_r) <= 0:
                raise ValueError("driver transition produced a nonpositive radius")
            metadata["entry_match"] = {"z_mm": length, "angle_deg": angle}
        metadata["dense_forward"] = (forward_z, forward_r)
        rows.append((x, y))
        info.append(metadata)
    return rows, psis, info, n_s
