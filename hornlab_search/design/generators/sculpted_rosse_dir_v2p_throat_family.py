"""H-only directional throat waist on a resolved sculpted R-OSSE v2p parent (2026-12-01, owner-directed).

Why: the converged 4-16 kHz P2 data (docs/evidence/p2_v11_finalists_2026-12-01/) show the compact R-OSSE v2p horns
narrow horizontally above ~8 kHz (H 77 -> 40 deg at 16 kHz). The directional-sculpt lane measured that an H-only throat
waist (no V channel) widens high-frequency H coverage without a neck mode (`H_only_r10p5` +3.5 deg H at 5.3-7.5 kHz;
docs/knowledge/typologies/directional_sculpt_rx.md), while a V channel at the waist couples an ~8.5 kHz neck mode.
FAV-010's owner note asks for the AudioHorn-style throat on this lineage.

Construction: identical overlay arithmetic to ``sculpted_rosse_throat_family`` (same ``_directional_throat_v1`` kernel,
same H-waist/extension law, same guards) with the parent swapped to ``sculpted_rosse_dir_v2p`` (a frozen v2p grid block,
knobs included). Only the H half of the forward core changes: the source row, the protected 45-90 deg (diagonal/V)
half and the return are asserted byte-identical to the parent, and with no active term the parent is returned
unchanged (neutral parity). Separate identity; the parent families and their digests are untouched.
LABELED HYPOTHESIS; no published replica.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline

from . import _directional_throat_v1 as throat
from . import lame_shell
from . import sculpted_rosse_dir_v2p_family as parent
from . import sculpted_rosse_family as P
from .registry import GeneratorError

KIND = "sculpted_rosse_dir_v2p_throat_v1"
SCHEMA = "sculpted-rosse-dir-v2p-throat-v1"
KNOBS = {"g_dst_h_radius_mm": ("h_waist", "radius_mm"),
         "g_dst_h_curv_per_mm": ("h_waist", "curvature_per_mm"),
         "g_dst_ext_amp_mm": ("h_extension", "amp_mm")}


def is_family_spec(spec):
    return isinstance(spec, dict) and isinstance(spec.get("rows"), dict) and spec["rows"].get("type") == KIND


def implementation_digest():
    h = sha256(KIND.encode())
    h.update(parent.implementation_digest().encode())
    for m in (__file__, throat.__file__, throat.K.__file__):
        b = Path(m).read_bytes().replace(b"\r\n", b"\n")
        h.update(len(b).to_bytes(8, "big"))
        h.update(b)
    return h.hexdigest()


def _terms(rows, knobs):
    terms = {k: None for k in throat.KINDS}
    if set(rows["terms"]) - {"h_waist", "h_extension"}:
        raise GeneratorError("only H waist and extension admitted in v1")
    terms.update(deepcopy(rows["terms"]))
    for k, v in knobs.items():
        if k not in KNOBS or not np.isfinite(v):
            raise GeneratorError("unknown or nonfinite throat knob")
        t, key = KNOBS[k]
        if terms[t] is None:
            raise GeneratorError("inactive throat knob")
        terms[t][key] = float(v)
    if terms["h_extension"] and not terms["h_waist"]:
        raise GeneratorError("extension requires H waist")
    return terms


def resolve_grid(block, brief):
    validate_grid_params(block)
    rows = block["rows"]
    original = parent.resolve_grid(rows["parent_spec"], brief)
    terms = _terms(rows, block["knobs"])
    if not any(terms.values()):
        return original
    inner0 = original["inner_points"]
    inner = inner0.copy()
    phi = np.linspace(0, np.pi / 2, len(inner))
    peaks = np.argmax(inner0[..., 2], axis=1)
    info = []
    for i, peak in enumerate(peaks):
        row = inner0[i, :peak + 1]
        z, r = row[:, 2], np.linalg.norm(row[:, :2], axis=1)
        if np.any(np.diff(z) <= 0):
            raise GeneratorError("nonmonotone parent forward branch")
        zz = np.linspace(z[0], z[-1], 1501)
        info.append({"dense_forward": (zz, CubicSpline(z, r)(zz))})
    hp, ext = terms["h_waist"], terms["h_extension"]
    a, b, c = hp["knots_mm"]
    if not (8 <= a < b < c and 0 < hp["radius_mm"] <= 18 and hp["curvature_per_mm"] > 0 and hp["end_offset_mm"] == 0):
        raise GeneratorError("invalid H waist or non-C2 endpoint")
    end = c
    if ext:
        if not (a <= ext["on_mm"] < ext["peak_mm"] < ext["end_mm"] and ext["amp_mm"] >= 0):
            raise GeneratorError("invalid H extension")
        end = max(end, ext["end_mm"])
    if any(end >= inner0[i, peak - 2, 2] for i, peak in enumerate(peaks)):
        raise GeneratorError("overlay reaches protected apex")
    try:
        _, _, _, _, modify = throat.axes_and_modifier(info, terms)
        forward = []
        for i, (p, peak) in enumerate(zip(phi, peaks)):
            z, r = info[i]["dense_forward"]
            rr = r + modify(z, r, p)
            if not np.isfinite(rr).all() or np.min(rr) <= 0:
                raise ValueError("nonpositive dense forward radius")
            forward.append((z, rr))
            row = inner[i, :peak + 1]
            rho = np.linalg.norm(row[:, :2], axis=1)
            delta = modify(row[:, 2], rho, p)
            mask = delta != 0
            row[mask, :2] *= (1 + delta[mask] / rho[mask])[:, None]
        outer, _ = lame_shell.offset_quarter_surface(inner, 3.0)
        clearance = P._check_surface(inner, outer)
    except (ValueError, ArithmeticError) as e:
        raise GeneratorError(str(e)) from e
    if not np.array_equal(inner[:, 0], inner0[:, 0]) or not np.array_equal(inner[len(phi) // 2:], inner0[len(phi) // 2:]):
        raise GeneratorError("source or protected diagonal/V half changed")
    for i, peak in enumerate(peaks):
        if (not np.array_equal(inner[i, peak - 1:], inner0[i, peak - 1:])
                or not np.array_equal(outer[i, peak - 1:], original["outer_points"][i, peak - 1:])):
            raise GeneratorError("protected return changed")
    if not np.array_equal(outer[:, 0], original["outer_points"][:, 0]):
        raise GeneratorError("outer source changed")
    combined = np.concatenate((inner.reshape(-1, 3), outer.reshape(-1, 3)))
    meta = dict(original["meta"], construction_label=SCHEMA,
                mouth_w_mm=2 * float(combined[:, 0].max()), mouth_h_mm=2 * float(combined[:, 1].max()),
                x_span_mm=float(np.ptp(combined[:, 2])), sampled_clearance_mm=clearance,
                directional_throat=terms, neck=throat.neck_descriptors(forward, 18.0))
    return {"inner_points": inner, "outer_points": outer, "meta": meta}


def validate_grid_params(block):
    if not is_family_spec(block) or set(block) - {"rows", "knobs", "span", "wall_thickness_mm", "n_phi", "n_s", "size_policy"}:
        raise GeneratorError("invalid v2p throat recipe")
    rows = block["rows"]
    if (set(rows) != {"type", "parent_spec", "terms", "schema", "implementation_sha256"} or rows["schema"] != SCHEMA
            or rows["implementation_sha256"] != implementation_digest()):
        raise GeneratorError("v2p throat recipe digest mismatch")
    if (block.get("span"), block.get("wall_thickness_mm"), block.get("n_phi"), block.get("n_s"), block.get("size_policy")) \
            != ("quarter", 3.0, 49, 96, "report_only"):
        raise GeneratorError("v2p throat requires the parent grid")
    if not parent.is_family_spec(rows["parent_spec"]):
        raise GeneratorError("v2p throat parent must be a sculpted_rosse_dir_v2p recipe")
    _terms(rows, block["knobs"])


def design_params(spec, knobs, brief):
    if set(spec) - {"name", "seed_policy", "rows", "span", "wall_thickness_mm", "n_phi", "n_s", "size_policy"}:
        raise GeneratorError("unexpected generator fields")
    block = {k: deepcopy(spec[k]) for k in ("rows", "span", "wall_thickness_mm", "n_phi", "n_s", "size_policy")}
    block["rows"].update(schema=SCHEMA, implementation_sha256=implementation_digest())
    block["knobs"] = dict(knobs)
    resolve_grid(block, brief)
    return {"grid": block}


def validate_search_config(spec, seed, bounds, brief):
    if set(seed) != set(bounds):
        raise GeneratorError("bounds and seed differ")
    for k, b in bounds.items():
        if b.log or not b.lo <= seed[k] <= b.hi or (not b.search and not b.lo == b.hi == seed[k]):
            raise GeneratorError("invalid throat bound")
    design_params(spec, seed, brief)
