"""v2p + distributed, smooth H/V wall-shape corrections (2026-12-12, G4; LABELED HYPOTHESIS).

Why this family exists, and how it differs from the settled negatives
--------------------------------------------------------------------
The v2p body controls are 13 global meridian parameters; the three wall add-ons each modify a
*FROZEN* parent at one place: ``..._throat_v1`` at the throat, ``..._midbody_v1`` as one H-only
C2 bulge, ``..._entry_v1`` as one V-plane throat wall-angle change.  This family instead puts a
smooth, low-order radial correction on the whole forward wall at FOUR stations between throat and
mouth, separately in H and V, and searches those corrections **together with the 13 body knobs**
(not on a frozen parent).  It does not repeat the settled tests:

* mid-body H wall-angle (``docs/evidence/midbody_2026-12-01``): that was one C2 H-half angle bulge
  on a frozen parent and the dip core was insensitive to it.  Here the correction is distributed
  (four stations), radial (not an angle-dose), and both planes; no dip-core claim is made.
* mouth lip / termination sharpening (``docs/evidence/sixh_night_2026-12-02`` N2-N3): the correction
  is exactly zero at the lip apex margin, so the mouth and termination are unchanged.
* V entry wall angle (``docs/evidence/hf16k_entry_2026-12-01``): that was one throat-local V angle
  change; here the first station is at 20 % of the forward wall and the H plane is independent.

Construction
------------
For each meridian (azimuth phi, phi = 0 is H, phi = pi/2 is V), on the forward branch only:

    u(z) = z / (z_apex(phi) - APEX_MARGIN_MM)            in [0, 1]
    B(t) = (1 - t^2)^3 for |t| < 1, else 0                C2 compact bump
    b_k(u) = B((u - u_k) / W)                            u_k = 0.2, 0.4, 0.6, 0.8, W = 0.2
    dr(z, phi) = cos^2(phi) * sum_k g_wall_h{k} b_k(u)
               + sin^2(phi) * sum_k g_wall_v{k} b_k(u)   [mm, radial in the cross-section plane]

B(0)=0 at u=0 (the source ring) and at u=1 (APEX_MARGIN_MM before the lip), so every end bump is
exactly zero at the throat and the termination.  At station u_k the neighbouring bumps vanish
(|t| = 1), so the knob is the radial displacement at that station.  The inner wall is scaled
radially (``* (1 + dr / rho)``) and the outer wall is rebuilt by the 3 mm normal offset; the mouth
width/height and the returned lip stay the parent's.  All knobs zero returns the parent surface
**bit-for-bit** (neutral parity, short-circuit).

Source grounding: the body is the published R-OSSE evaluator wrapped by the v2p hypothesis family
(``docs/knowledge/typologies/sculpted_rosse_crowe.md``, FAMILY_LAWS); the distributed wall
correction is OUR construction [inferred], not a published shape law.  No new objective, target or
threshold; no published name is claimed.
"""
from copy import deepcopy
from hashlib import sha256
import math
from pathlib import Path

import numpy as np

from . import lame_shell
from . import sculpted_rosse_dir_v2p_family as V
from . import sculpted_rosse_family as P
from .registry import GeneratorError

KIND = "sculpted_rosse_dir_v2p_wall_v1"
SCHEMA = "sculpted-rosse-dir-v2p-wall-v1"
STATIONS = (0.2, 0.4, 0.6, 0.8)
WIDTH = 0.2
APEX_MARGIN_MM = 20.0
MAX_ABS_MM = 8.0
KNOBS = tuple(f"g_wall_{plane}{i}" for plane in ("h", "v") for i in range(1, 5))
_BODY_ROWS = {"body", "finish_start", "parent_id", "schema", "implementation_sha256", "driver", "type"}


def is_family_spec(spec):
    return isinstance(spec, dict) and isinstance(spec.get("rows"), dict) and spec["rows"].get("type") == KIND


def implementation_digest():
    h = sha256(KIND.encode())
    h.update(V.implementation_digest().encode())
    b = Path(__file__).read_bytes().replace(b"\r\n", b"\n")
    h.update(len(b).to_bytes(8, "big"))
    h.update(b)
    return h.hexdigest()


def _knobs(block):
    k = block.get("knobs") or {}
    need = set(KNOBS) | set(V.KNOBS)
    if set(k) != need or not all(
            isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
            for v in k.values()):
        raise GeneratorError("v2p-wall requires the exact finite knob set")
    wall = {name: float(k[name]) for name in KNOBS}
    for name, value in wall.items():
        if abs(value) > MAX_ABS_MM:
            raise GeneratorError(f"{name} outside +-{MAX_ABS_MM:g} mm")
    return wall


def _basis(u):
    """(4, len(u)) compact C2 bumps; b_k(u_k) = 1, zero outside its span."""
    u = np.asarray(u, dtype=float)
    out = np.zeros((len(STATIONS), u.size), dtype=float)
    for i, centre in enumerate(STATIONS):
        t = (u - centre) / WIDTH
        m = np.abs(t) < 1.0 - 1e-9
        out[i, m] = (1.0 - t[m] ** 2) ** 3
    return out


def _v2p_block(block):
    rows = block["rows"]
    vrows = {k: deepcopy(rows[k]) for k in _BODY_ROWS if k != "type"}
    vrows.update(type="sculpted_rosse_dir_v2p", schema=V.SCHEMA,
                 implementation_sha256=V.implementation_digest())
    return {"span": block["span"], "size_policy": block["size_policy"],
            "n_phi": block["n_phi"], "n_s": block["n_s"],
            "wall_thickness_mm": block["wall_thickness_mm"],
            "rows": vrows,
            "knobs": {k: float(block["knobs"][k]) for k in V.KNOBS}}


def validate_grid_params(block):
    if not is_family_spec(block) or set(block) - {"rows", "knobs", "span", "wall_thickness_mm",
                                                  "n_phi", "n_s", "size_policy"}:
        raise GeneratorError("invalid v2p-wall recipe")
    rows = block["rows"]
    if set(rows) != _BODY_ROWS or rows.get("schema") != SCHEMA \
            or rows.get("implementation_sha256") != implementation_digest():
        raise GeneratorError("v2p-wall recipe digest mismatch")
    if (block.get("span"), block.get("wall_thickness_mm"), block.get("n_phi"), block.get("n_s"),
            block.get("size_policy")) != ("quarter", 3.0, 49, 96, "report_only"):
        raise GeneratorError("v2p-wall requires the v2p quarter 49 by 97 grid and 3 mm shell")
    V.validate_grid_params(_v2p_block(block))
    _knobs(block)


def resolve_grid(block, brief):
    validate_grid_params(block)
    original = V.resolve_grid(_v2p_block(block), brief)
    knobs = _knobs(block)
    if not any(knobs.values()):
        return original
    inner0 = original["inner_points"]
    inner = inner0.copy()
    n_phi = inner.shape[0]
    phi = np.linspace(0.0, math.pi / 2.0, n_phi)
    w_h, w_v = np.cos(phi) ** 2, np.sin(phi) ** 2
    amp_h = np.array([knobs[f"g_wall_h{i}"] for i in range(1, 5)])
    amp_v = np.array([knobs[f"g_wall_v{i}"] for i in range(1, 5)])
    peaks = np.argmax(inner0[..., 2], axis=1)
    for i in range(n_phi):
        pk = int(peaks[i])
        z = inner0[i, :pk + 1, 2]
        z_end = z[pk] - APEX_MARGIN_MM
        if z_end <= 0.0:
            continue
        u = np.clip(z / z_end, 0.0, 1.0)
        basis = _basis(u)
        delta = w_h[i] * (amp_h @ basis) + w_v[i] * (amp_v @ basis)
        row = inner[i, :pk + 1]
        rho = np.linalg.norm(row[:, :2], axis=1)
        if np.any(rho + delta <= 0.0):
            raise GeneratorError("v2p-wall correction collapses the radius")
        mask = delta != 0.0
        row[mask, :2] *= (1.0 + delta[mask] / rho[mask])[:, None]
    inner[0, :, 1] = 0.0
    try:
        outer, _ = lame_shell.offset_quarter_surface(inner, 3.0)
        clearance = P._check_surface(inner, outer)
    except (ValueError, ArithmeticError) as exc:
        raise GeneratorError(str(exc)) from exc
    if not np.array_equal(inner[:, 0], inner0[:, 0]):
        raise GeneratorError("source ring changed by the wall correction")
    for i, pk in enumerate(peaks):
        if not np.array_equal(inner[i, pk:], inner0[i, pk:]):
            raise GeneratorError("returned lip changed by the wall correction")
    for axis in (0, 1):
        if not math.isclose(float(inner[..., axis].max()), float(inner0[..., axis].max()), abs_tol=1e-9):
            raise GeneratorError("mouth dimension changed by the wall correction")
    combined = np.concatenate((inner.reshape(-1, 3), outer.reshape(-1, 3)))
    meta = dict(original["meta"], construction_label=SCHEMA,
                mouth_w_mm=2 * float(combined[:, 0].max()), mouth_h_mm=2 * float(combined[:, 1].max()),
                x_span_mm=float(np.ptp(combined[:, 2])), sampled_clearance_mm=clearance,
                wall_corrections={**{f"h{i}": float(knobs[f"g_wall_h{i}"]) for i in range(1, 5)},
                                  **{f"v{i}": float(knobs[f"g_wall_v{i}"]) for i in range(1, 5)}},
                wall_stations=list(STATIONS))
    return {"inner_points": inner, "outer_points": outer, "meta": meta}


def design_params(spec, knobs, brief):
    if set(spec) - {"name", "seed_policy", "rows", "span", "wall_thickness_mm", "n_phi", "n_s",
                    "size_policy"}:
        raise GeneratorError("unexpected generator fields")
    block = {k: deepcopy(spec[k]) for k in ("rows", "span", "wall_thickness_mm", "n_phi", "n_s",
                                            "size_policy")}
    block["rows"].update(schema=SCHEMA, implementation_sha256=implementation_digest(),
                         driver=P._source(brief))
    block["knobs"] = {k: float(v) for k, v in sorted(knobs.items())}
    resolve_grid(block, brief)
    return {"grid": block}


def validate_search_config(spec, seed, bounds, brief):
    need = set(KNOBS) | set(V.KNOBS)
    if set(seed) != need or set(bounds) != need:
        raise GeneratorError("v2p-wall seed/bounds require the exact body + wall knob set")
    for key, bound in bounds.items():
        if bound.log or not bound.lo <= seed[key] <= bound.hi:
            raise GeneratorError(f"{key}: expected linear bounds containing the seed")
    design_params(spec, seed, brief)
