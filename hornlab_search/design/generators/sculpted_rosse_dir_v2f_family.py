"""v2f = v2 + the v1 kernel's mouth FINISH as knobs (H-edge setback, V projection, rim roundover, finish start), 2026-11-30.

Why: FAV-010 keeps a 64 deg H dip at 0.8-1.1 kHz that v2 body knobs only shift; Geddes/Keele attribute it to single-slit
mouth diffraction (fix: mouth flare / roundover ~lambda/4-lambda/2) and Manta-Ray to radial walls (fix: non-radial edge,
mouth flare). A staggered (non-planar) rim spreads edge-diffraction arrival times. Finish = geometry/_sculpted_rosse_v1.Finish
(axial (-h, -0.375 h, +v), roundover normal bump, gate from finish_start). Separate identity from v2.

Original v2 description:
Directivity search adapter on the sculpted R-OSSE meridian kernel (v2, experimental, 2026-11-30).

Why: v1 (``sculpted_rosse_meridians_v1``) exposes only sweep / diagonal delta / aperture scale on the measured
FAV-008/010 bodies. The owner's 80x50 goal (V control to 1 kHz, H waistband at 0.8-1.1 kHz, off-axis smoothness)
needs the physical levers the literature names: mouth height and width independently (Keele: V low limit),
per-plane opening angle (coverage), section exponent (corner fill), R-OSSE k/q (throat-to-mouth flare law),
tmax (rollback amount) and apex radius / shift (lip radius and position: mouth termination diffraction).
Size is NOT refused here: the brief's envelope policy (enforce: false + soft_penalty, objective/size_penalty.py)
scores oversize designs worse; only the brief's own hard ceiling (max_utilization) refuses.

Same kernel (``geometry/_sculpted_rosse_v1.surface``), same round 36 mm / 2 deg source, same quarter 49 x 97 grid
and 3 mm shell, same surface checks as v1. v1 files and identities are unchanged; v2 is a separate task identity
and is never pooled with v1 rows. The parent body (FAV-008 or FAV-010) is part of the recipe; knobs REPLACE the
corresponding body fields (bend and finish are inherited from the parent).
"""
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import math
from pathlib import Path

from ...geometry import _sculpted_rosse_v1 as sculpt
from . import lame_shell, sculpted_rosse_family as P
from .registry import GeneratorError

KIND = "sculpted_rosse_dir_v2f"
SCHEMA = "sculpted-rosse-dir-v2f"
KNOBS = ("g_height_mm", "g_width_mm", "g_angle_h_deg", "g_angle_v_deg", "g_angle_d_deg", "g_exponent",
         "g_k", "g_q", "g_tmax", "g_apex_radius", "g_apex_shift",
         "g_h_setback_mm", "g_v_projection_mm", "g_roundover_mm", "g_finish_start")
SPEC_KEYS = P.SPEC_KEYS


def is_family_spec(spec):
    return isinstance(spec, dict) and isinstance(spec.get("rows"), dict) and spec["rows"].get("type") == KIND


def implementation_digest():
    import hornlab_mesher.profile_formulas as formulas
    h = sha256(SCHEMA.encode())
    for m in (__file__, P.__file__, sculpt.__file__, lame_shell.__file__, formulas.__file__):
        b = Path(m).read_bytes().replace(b"\r\n", b"\n")
        h.update(len(b).to_bytes(8, "big"))
        h.update(b)
    return h.hexdigest()


def _inputs(block):
    if not is_family_spec(block) or set(block) - SPEC_KEYS - {"knobs"}:
        raise GeneratorError("invalid sculpted R-OSSE v2 recipe")
    if (block.get("span") != "quarter" or block.get("size_policy") != "report_only"
            or block.get("n_phi") != 49 or block.get("n_s") != 96 or block.get("wall_thickness_mm") != 3.0):
        raise GeneratorError("v2 requires the recorded quarter 49 by 97 grid and 3 mm shell")
    rows = block["rows"]
    if set(rows) != {"type", "body", "finish_start", "parent_id", "schema", "implementation_sha256", "driver"}:
        raise GeneratorError("unexpected v2 rows fields")
    if rows["schema"] != SCHEMA or rows["implementation_sha256"] != implementation_digest():
        raise GeneratorError("v2 generator differs from saved recipe")
    knobs = block.get("knobs") or {}
    if set(knobs) != set(KNOBS) or not all(
            isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in knobs.values()):
        raise GeneratorError("v2 requires the exact finite knob set")
    try:
        body = dict(rows["body"])
        for key in ("angle_deg", "apex_shift", "apex_radius", "bend"):
            body[key] = sculpt.Planes(**body[key])
        body = sculpt.Body(**body)
        start = sculpt.Planes(**rows["finish_start"])
    except (TypeError, ValueError, KeyError) as exc:
        raise GeneratorError(f"invalid v2 parent body: {exc}") from exc
    return body, start, knobs, rows["driver"]


def body_from_knobs(body, k):
    """Knobs replace the parent body fields (apex radius/shift uniform over azimuth; bend inherited)."""
    return replace(body, width_mm=float(k["g_width_mm"]), height_mm=float(k["g_height_mm"]),
                   exponent=float(k["g_exponent"]), k=float(k["g_k"]), q=float(k["g_q"]), tmax=float(k["g_tmax"]),
                   angle_deg=sculpt.Planes(k["g_angle_h_deg"], k["g_angle_d_deg"], k["g_angle_v_deg"]),
                   apex_radius=sculpt.Planes(*(3 * [float(k["g_apex_radius"])])),
                   apex_shift=sculpt.Planes(*(3 * [float(k["g_apex_shift"])])))


def resolve_grid(block, brief):
    body, start, knobs, driver = _inputs(block)
    if driver != P._source(brief):
        raise GeneratorError("v2 source differs from saved recipe")
    try:
        b = body_from_knobs(body, knobs)
        h, v, ro, st = (float(knobs[k]) for k in ("g_h_setback_mm", "g_v_projection_mm", "g_roundover_mm", "g_finish_start"))
        fin = sculpt.Finish(axial_mm=sculpt.Planes(-h, -0.375 * h, v), roundover_mm=sculpt.Planes(ro, ro, ro),
                            start_arc=sculpt.Planes(st, st, st))
        inner, outer = sculpt.surface(b, fin, radius_mm=driver["radius_mm"],
                                      source_angle_deg=driver["angle_deg"], wall_mm=3.0, collar_mm=(8, 42),
                                      n_phi=block["n_phi"], n_s=block["n_s"] + 1)
        clearance = P._check_surface(inner, outer)
    except (ValueError, FloatingPointError, RuntimeError) as exc:
        raise GeneratorError(f"invalid v2 meridian: {exc}") from exc
    import numpy as np
    combined = np.concatenate((inner.reshape(-1, 3), outer.reshape(-1, 3)))
    meta = {"quarter": True, "row_span": "quarter", "source_auto_angle_deg": driver["angle_deg"],
            "throat_radius_mm": driver["radius_mm"], "mouth_w_mm": 2 * float(combined[:, 0].max()),
            "mouth_h_mm": 2 * float(combined[:, 1].max()), "x_span_mm": float(np.ptp(combined[:, 2])),
            "sampled_clearance_mm": clearance, "construction_label": SCHEMA, "schema": SCHEMA,
            "parent_id": block["rows"]["parent_id"], "size_policy": "report_only"}
    return {"inner_points": inner, "outer_points": outer, "meta": meta}


def validate_grid_params(block):
    _inputs(block)


def design_params(spec, knobs, brief):
    extra = set(spec) - SPEC_KEYS - {"name", "seed_policy"}
    if extra or not is_family_spec(spec):
        raise GeneratorError(f"invalid v2 generator fields: {sorted(extra)}")
    recipe = {key: deepcopy(spec[key]) for key in SPEC_KEYS}
    recipe["rows"].update(schema=SCHEMA, implementation_sha256=implementation_digest(), driver=P._source(brief))
    recipe["knobs"] = {k: float(v) for k, v in sorted(knobs.items())}
    resolve_grid(recipe, brief)
    return {"grid": recipe}


def validate_search_config(spec, seed, bounds, brief):
    if set(seed) != set(KNOBS) or set(bounds) != set(KNOBS):
        raise GeneratorError("v2 seed/bounds require the exact knob set")
    for key, bound in bounds.items():
        if bound.log or not bound.lo <= seed[key] <= bound.hi:
            raise GeneratorError(f"{key}: expected linear bounds containing the seed")
    design_params(spec, seed, brief)
