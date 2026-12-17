"""Deterministic coarse-to-fine geometry frontier (WP7a section 2.3).

Geometry only: each pose is a horn translation ``(0, dy, dz)`` and a woofer centre
``y_w``.  For each coarse ``(dz, y_w)`` the lowest feasible ``dy`` is found by bisection
on F1 (exact clearance) and F2 (keep-outs), then F3/F4 are evaluated at that height.
The infeasible rows are kept in a ledger; nothing is dropped silently.

The clearance method is injectable (``"v1"`` for replay, ``"v2"`` for the policy
frontier); the report runs both.  Missing compression-driver / motor / surround / mass
data is UNPROVEN and does not silently disappear: it is recorded per candidate and the
search uses only the declared solids.  Selection (WP7a section 4) is not part of this
module; no scalar winner is produced.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Any, Callable, Mapping, Sequence

import numpy as np

from hornlab_search.system import contracts as C
from hornlab_search.system import assembly_pose
from hornlab_search.system.boundarylab import collision
from hornlab_search.system.placement import feasibility as F
from hornlab_search.system.placement.contract import (
    DEFAULT_POLICY,
    FIXED_POSE_POLICY_ID,
    PASS,
    PLACEMENT_POLICY_ID,
    UNPROVEN,
    VIOLATION,
    PlacementCandidateV1,
    PlacementPolicy,
    PredicateResult,
)

__all__ = ["FrontierRequest", "FrontierResult", "run_frontier", "fixed_pose_control",
           "max_inradius_mm", "dz_bounds"]


def max_inradius_mm(surface: collision.Surface) -> float:
    """Largest triangle inradius (mm).  The vertex bound can overstate the clearance by it."""
    pts = surface.points
    tris = surface.triangles
    a, b, c = (pts[tris[:, i]] for i in range(3))
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    sides = (np.linalg.norm(b - a, axis=1) + np.linalg.norm(c - b, axis=1)
             + np.linalg.norm(a - c, axis=1))
    semi = 0.5 * sides
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(semi > 0.0, area / np.where(semi > 0.0, semi, 1.0), 0.0)
    return float(np.max(r) * 1e3)


def dz_bounds(request: "FrontierRequest") -> tuple[float, float]:
    """Signed depth bounds.

    Legacy flush (D-06): mouth at ``forward_projection_mm``, rear at the
    cabinet back plane.  Freestanding (owner 2026-12-14): the finite explicit
    translation bounds carried by the policy (from the caller's existing
    spec) -- no forced ``mouth_z <= 0``, no forced rear extent inside the
    cabinet, and no larger magic projection number.
    """
    if request.policy.profile == "freestanding":
        lo, hi = request.policy.dz_bounds_mm
        return float(lo), float(hi)
    z = request.horn.points[:, 2] * 1e3
    z_max = float(z.max())
    z_min = float(z.min())
    rear_extent = -z_min
    if (request.include_compression and request.compression is not None
            and request.compression.body_length_mm is not None):
        rear_extent += float(request.compression.body_length_mm)
    dz_max = float(request.policy.forward_projection_mm) - z_max
    dz_min = -(request.cabinet.depth_mm - rear_extent - float(request.policy.rear_margin_mm))
    if dz_min > dz_max:
        raise C.DataQualityError(
            f"placement dz bounds are empty: dz_min {dz_min:.3f} > dz_max {dz_max:.3f}")
    return dz_min, dz_max


@dataclass(frozen=True)
class FrontierRequest:
    horn: collision.Surface
    cabinet: F.Cabinet
    driver: F.DriverGeometry
    compression: F.CompressionDriverGeometry | None
    support: F.SupportGeometry
    policy: PlacementPolicy = DEFAULT_POLICY
    horn_mesh_sha256: str = ""
    horn_design_hash: str = ""
    clearance: str = "v2"
    dz_mm: tuple[float, ...] | None = None
    y_w_mm: tuple[float, ...] | None = None
    include_frame: bool = True
    include_motor: bool = True
    include_compression: bool = True
    refine_dz: bool = True
    label: str = ""
    #: Explicit sampled heights for the freestanding profile (bounded dy
    #: sampling).  ``None`` derives the grid from ``policy.dy_bounds_mm``.
    #: Legacy bisection ignores this field.
    dy_mm: tuple[float, ...] | None = None

    def __post_init__(self) -> None:
        if self.clearance not in ("v1", "v2"):
            raise C.DataQualityError(f"clearance must be 'v1' or 'v2', got {self.clearance!r}")

    # ------------------------------------------------------------------ grids
    def max_legal_y_w_mm(self) -> float:
        """Frame-aware bound: half height - frame radius - c_req (WP7a section 2.1)."""
        radius = self.driver.frame_radius_mm
        if radius is None:
            raise C.DataQualityError(
                "the woofer frame outer diameter is missing; a frame-aware y_w bound "
                "cannot be derived (D-06: missing driver data is UNPROVEN)")
        return self.cabinet.height_mm / 2.0 - radius - self.policy.c_req_mm

    def default_y_w_grid(self) -> tuple[float, ...]:
        top = self.max_legal_y_w_mm()
        if top <= 0.0:
            raise C.DataQualityError(
                f"no legal woofer height: half height {self.cabinet.height_mm / 2:.1f} mm, "
                f"frame radius {self.driver.frame_radius_mm}")
        step = self.policy.y_w_step_mm
        values = np.arange(-top, top + 1e-9, step)
        if values.size == 0 or abs(values[-1] - top) > 1e-9:
            values = np.append(values, top)
        return tuple(float(v) for v in values)

    def default_dz_grid(self) -> tuple[float, ...]:
        lo, hi = dz_bounds(self)
        step = self.policy.dz_coarse_step_mm
        values = np.arange(lo, hi + 1e-9, step)
        if values.size == 0 or abs(values[-1] - hi) > 1e-9:
            values = np.append(values, hi)
        return tuple(float(v) for v in values)

    def y_w_values(self) -> tuple[float, ...]:
        return self.y_w_mm if self.y_w_mm is not None else self.default_y_w_grid()

    def dz_values(self) -> tuple[float, ...]:
        return self.dz_mm if self.dz_mm is not None else self.default_dz_grid()

    def dy_values(self) -> tuple[float, ...]:
        """Freestanding explicit dy grid (never the min_legal_dy gate)."""
        if self.dy_mm is not None:
            return tuple(float(v) for v in self.dy_mm)
        if self.policy.profile != "freestanding":
            raise C.DataQualityError("dy_values exists only for the freestanding profile")
        lo, hi = (float(v) for v in self.policy.dy_bounds_mm)
        step = float(self.policy.y_w_step_mm)
        values = np.arange(lo, hi + 1e-9, step)
        if values.size == 0 or abs(values[-1] - hi) > 1e-9:
            values = np.append(values, hi)
        return tuple(float(v) for v in values)

    # ------------------------------------------------------------------ solids
    def solids(self, *, dy_mm: float, dz_mm: float, y_w_mm: float
               ) -> tuple[list[tuple[str, Any, float]], list[tuple[str, str]]]:
        policy = self.policy
        c_req = policy.c_req_mm / 1e3
        solids: list[tuple[str, Any, float]] = [("cabinet", self.cabinet.box(), c_req)]
        missing: list[tuple[str, str]] = []
        if self.include_frame:
            if self.driver.frame_radius_mm is None:
                missing.append(("woofer_frame", "frame outer diameter missing"))
            else:
                depth = self.driver.depth_mm
                if depth is None:
                    missing.append(("woofer_frame", "driver depth missing"))
                else:
                    solids.append(("woofer_frame", F.Prism(
                        centre_xy_mm=(0.0, y_w_mm), radius_mm=self.driver.frame_radius_mm,
                        z0_mm=-depth, z1_mm=0.0, label="woofer_frame"), c_req))
        if self.include_motor:
            missing.append(("woofer_motor", "motor body diameter/length not declared"))
        if self.include_compression:
            if self.compression is None:
                missing.append(("compression_driver", "compression-driver geometry missing"))
            elif (self.compression.body_diameter_mm is None
                  or self.compression.body_length_mm is None):
                missing.append(("compression_driver",
                                "compression-driver body diameter/length missing"))
            elif policy.profile == "freestanding":
                # The driver body moves *with* the horn and mates to it by
                # design, so horn-vs-own-driver is not a clearance predicate.
                # _evaluate_pose checks the body prism against cabinet /
                # woofer frame / support instead.  Missing dimensions above
                # still record UNPROVEN.
                pass
            else:
                solids.append(("compression_driver", F.Prism(
                    centre_xy_mm=(0.0, dy_mm),
                    radius_mm=self.compression.body_diameter_mm / 2.0,
                    z0_mm=dz_mm - self.compression.body_length_mm, z1_mm=dz_mm,
                    label="compression_driver"), c_req))
        if self.support.model == "bracket_modeled" and self.support.bracket_box_mm is not None:
            solids.append(("support_bracket", collision.Box(
                lo=tuple(float(v) / 1e3 for v in self.support.bracket_box_mm[:3]),
                hi=tuple(float(v) / 1e3 for v in self.support.bracket_box_mm[3:])),
                policy.support_solid_gap_mm / 1e3))
        elif self.support.model == "seated_contact" and self.support.spacer_rect_mm is not None \
                and self.support.spacer_height_mm is not None:
            x0, x1, z0, z1 = self.support.spacer_rect_mm
            y0 = self.cabinet.height_mm / 2.0
            solids.append(("support_spacer", collision.Box(
                lo=(x0 / 1e3, y0 / 1e3, z0 / 1e3),
                hi=(x1 / 1e3, (y0 + self.support.spacer_height_mm) / 1e3, z1 / 1e3)),
                policy.support_solid_gap_mm / 1e3))
        return solids, missing

    def digest(self) -> str:
        return C.domain_sha16("system.placement_frontier_request_v1", {
            "policy": self.policy.digest(),
            "horn": self.horn_mesh_sha256 or self.horn_design_hash,
            "cabinet": self.cabinet.digest(),
            "driver": self.driver.digest(),
            "compression": None if self.compression is None else self.compression.digest(),
            "support": self.support.digest(),
            "clearance": self.clearance,
            "frame": self.include_frame, "motor": self.include_motor,
            "compression_included": self.include_compression,
        })


@dataclass(frozen=True)
class FrontierResult:
    request: FrontierRequest
    candidates: tuple[PlacementCandidateV1, ...]
    ledger: tuple[Mapping[str, Any], ...]
    refinement: Mapping[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {"kind": "placement_frontier_v1",
                "policy": self.request.policy.to_dict(),
                "clearance_method": self.request.clearance,
                "request_digest": self.request.digest(),
                "candidates": [c.to_dict() for c in self.candidates],
                "ledger": [dict(row) for row in self.ledger],
                "refinement": dict(self.refinement)}


# --------------------------------------------------------------------------- internals

def _declared_clearance_ok(f1: PredicateResult, policy: PlacementPolicy) -> bool:
    """Geometry search predicate: every measured solid is at >= its required gap.

    UNPROVEN caused by *missing* solids does not stop the geometry search (that would
    hide the frontier the plan asks to report); it is recorded on the candidate and in
    the ledger.  A measured VIOLATION, a missing row below c_req, or a non-exact lower
    bound below c_req does stop it.
    """
    for row in f1.measured.get("solids", {}).values():
        if "min_distance_mm" not in row:
            continue
        if row["status"] == VIOLATION:
            return False
        if row["status"] == UNPROVEN and not row.get("exact", False):
            if float(row["min_distance_mm"]) < float(row["required_gap_mm"]):
                return False
        if float(row["min_distance_mm"]) + 1e-9 < float(row["required_gap_mm"]):
            return False
    return True


def _f2_search_ok(f2: PredicateResult) -> bool:
    return f2.status != VIOLATION


def _evaluate_pose(request: FrontierRequest, *, dy_mm: float, dz_mm: float,
                   y_w_mm: float) -> tuple[PredicateResult, PredicateResult,
                                           PredicateResult, PredicateResult, list[tuple[str, str]]]:
    solids, missing = request.solids(dy_mm=dy_mm, dz_mm=dz_mm, y_w_mm=y_w_mm)
    surface = collision.transform_surface(request.horn,
                                          translation_mm=(0.0, dy_mm, dz_mm))
    f1 = F.evaluate_f1(surface, solids, method=request.clearance, missing=missing)
    obstacles = [("cabinet", request.cabinet.box())]
    if request.driver.frame_radius_mm is not None and request.driver.depth_mm is not None:
        obstacles.append(("woofer_frame", collision.Box(
            lo=(-request.driver.frame_radius_mm / 1e3,
                (y_w_mm - request.driver.frame_radius_mm) / 1e3,
                -request.driver.depth_mm / 1e3),
            hi=(request.driver.frame_radius_mm / 1e3,
                (y_w_mm + request.driver.frame_radius_mm) / 1e3, 0.0))))
    f2 = F.evaluate_f2(surface, cabinet=request.cabinet, driver=request.driver,
                       y_w_mm=y_w_mm, policy=request.policy,
                       obstacles=obstacles, method=request.clearance)
    f3 = F.evaluate_f3(request.horn, cabinet=request.cabinet, driver=request.driver,
                       compression=request.compression, support=request.support,
                       dy_mm=dy_mm, dz_mm=dz_mm, y_w_mm=y_w_mm, policy=request.policy)
    f4 = F.evaluate_f4(request.horn, driver=request.driver, dy_mm=dy_mm, dz_mm=dz_mm,
                       y_w_mm=y_w_mm, policy=request.policy)
    if request.policy.profile == "freestanding" and request.include_compression \
            and request.compression is not None \
            and request.compression.body_diameter_mm is not None \
            and request.compression.body_length_mm is not None:
        # Compression-driver body as a moving-with-horn solid, checked against
        # cabinet / woofer frame / support (not against its own horn).
        body = F.Prism(centre_xy_mm=(0.0, float(dy_mm)),
                       radius_mm=float(request.compression.body_diameter_mm) / 2.0,
                       z0_mm=float(dz_mm) - float(request.compression.body_length_mm),
                       z1_mm=float(dz_mm), label="compression_driver_body")
        body_solids: list[tuple[str, Any, float]] = []
        for name, solid, gap_m in solids:
            if name == "compression_driver":
                continue
            body_solids.append((f"compression_body_vs_{name}", solid, gap_m))
        if body_solids:
            body_f1 = F.evaluate_f1(F.prism_surface(body), body_solids,
                                    method=request.clearance)
            rows = dict(f1.measured.get("solids", {}))
            rows.update(body_f1.measured.get("solids", {}))
            status = F.worst_status((f1.status, body_f1.status))
            witness = dict(f1.witness)
            if body_f1.status == VIOLATION or (
                    status == VIOLATION and body_f1.witness.get("worst_solid")):
                witness = {"worst_solid": body_f1.witness.get("worst_solid"),
                           "min_distance_mm": body_f1.witness.get("min_distance_mm"),
                           "solid": body_f1.witness.get("worst_solid"),
                           "witness_horn_mm": body_f1.witness.get("witness_horn_mm"),
                           "witness_solid_mm": body_f1.witness.get("witness_solid_mm"),
                           "horn_solid": dict(f1.witness)}
            witness["compression_driver_body"] = {
                "status": body_f1.status,
                "solids": body_f1.measured.get("solids", {})}
            f1 = PredicateResult(
                predicate=f1.predicate, status=status,
                measured={"solids": rows}, witness=witness,
                detail={**dict(f1.detail),
                        "compression_driver_body": body_f1.measured.get("solids", {})})
    return f1, f2, f3, f4, missing


def _bisect_dy(request: FrontierRequest, *, dy_hi: float, dy_lo: float, dz_mm: float,
               y_w_mm: float, max_inradius: float) -> tuple[float, dict[str, Any]]:
    policy = request.policy
    tol = policy.dy_bisect_tol_mm
    scan = policy.dy_scan_step_mm
    lo, hi = float(dy_lo), float(dy_hi)
    f1, f2, _f3, _f4, _ = _evaluate_pose(request, dy_mm=hi, dz_mm=dz_mm, y_w_mm=y_w_mm)
    upper_failed = not (_declared_clearance_ok(f1, policy) and _f2_search_ok(f2))
    if upper_failed:
        # v2 sees triangle interiors closer than the vertex bound, so the analytic upper
        # bound is not always feasible.  The whole-horn height above the cabinet top is a
        # guaranteed cabinet-clear bracket; evaluate it once, then bisect.  Never scan in
        # tiny steps (the earlier 0.25 mm scan was O(600) evals per row on real meshes).
        points_y_mm = request.horn.points[:, 1] * 1e3
        safe_hi = (request.cabinet.height_mm / 2.0 + policy.c_req_mm
                   + max_inradius - float(points_y_mm.min()))
        if safe_hi <= hi:
            safe_hi = hi + max_inradius + 10.0
        f1, f2, _f3, _f4, _ = _evaluate_pose(request, dy_mm=safe_hi, dz_mm=dz_mm,
                                             y_w_mm=y_w_mm)
        if not (_declared_clearance_ok(f1, policy) and _f2_search_ok(f2)):
            return float("nan"), {"status": "upper_bound_failed",
                                  "detail": "no feasible dy at the whole-horn bracket",
                                  "f1": f1.status, "f2": f2.status,
                                  "bracket_limit_mm": float(safe_hi)}
        lo, hi = hi, safe_hi
    f1, f2, _f3, _f4, _ = _evaluate_pose(request, dy_mm=lo, dz_mm=dz_mm, y_w_mm=y_w_mm)
    steps = 0
    while _declared_clearance_ok(f1, policy) and _f2_search_ok(f2) and lo > scan:
        lo -= scan
        steps += 1
        f1, f2, _f3, _f4, _ = _evaluate_pose(request, dy_mm=lo, dz_mm=dz_mm, y_w_mm=y_w_mm)
        if steps >= 200:
            break
    if _declared_clearance_ok(f1, policy) and _f2_search_ok(f2):
        return float("nan"), {"status": "no_false_bracket", "scan_steps": steps}
    monotone = {"status": "ok" if not upper_failed else "upward_bracket",
                "scan_steps": steps, "upward_bracket": bool(upper_failed),
                "bracket_mm": [float(lo), float(hi)],
                "vertex_bound_minus_inradius_mm": float(dy_hi - max_inradius)}
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        f1, f2, _f3, _f4, _ = _evaluate_pose(request, dy_mm=mid, dz_mm=dz_mm,
                                             y_w_mm=y_w_mm)
        if _declared_clearance_ok(f1, policy) and _f2_search_ok(f2):
            hi = mid
        else:
            lo = mid
    confirm = {}
    for offset in policy.dy_confirm_offsets_mm:
        dy = hi + offset
        f1, f2, _f3, _f4, _ = _evaluate_pose(request, dy_mm=dy, dz_mm=dz_mm, y_w_mm=y_w_mm)
        confirm[str(offset)] = bool(_declared_clearance_ok(f1, policy) and _f2_search_ok(f2))
    monotone["confirm_offsets_mm"] = confirm
    if not all(confirm.values()):
        monotone["status"] = "confirm_failed"
    return float(hi), monotone


def _spacing_mm(horn_axis_y_mm: float, woofer_axis_y_mm: float) -> float:
    """Vertical acoustic-centre spacing: ``|y_h - y_w|``, never absolute y (WP7a 2.1)."""
    return abs(float(horn_axis_y_mm) - float(woofer_axis_y_mm))


def _pose_record(request: FrontierRequest, *, dy: float, dz: float, y_w: float,
                 f1: PredicateResult, f2: PredicateResult, f3: PredicateResult,
                 f4: PredicateResult, missing: list[tuple[str, str]],
                 monotone: Mapping[str, Any], status: str,
                 policy_id: str | None = None,
                 policy_digest: str | None = None) -> PlacementCandidateV1:
    z = request.horn.points[:, 2] * 1e3
    translation = (0.0, float(dy), float(dz))
    transform = ((1.0, 0.0, 0.0, translation[0] / 1e3),
                 (0.0, 1.0, 0.0, translation[1] / 1e3),
                 (0.0, 0.0, 1.0, translation[2] / 1e3),
                 (0.0, 0.0, 0.0, 1.0))
    mouth_z = float(z.max()) + dz
    rear_z = float(z.min()) + dz
    reasons: list[str] = []
    for predicate in (f1, f2, f3, f4):
        if predicate.status != PASS:
            reasons.append(f"{predicate.predicate}:{predicate.status}")
    for name, why in missing:
        reasons.append(f"{name}:{why}")
    geometry_proxy = tuple(name for name, _ in missing)
    pose_payload = {
        "dx_mm": 0.0, "dy_mm": float(dy), "dz_mm": float(dz), "y_w_mm": float(y_w),
        "translation_mm": [float(v) for v in translation],
        "s_y_mm": _spacing_mm(dy, y_w),
        "s_x_mm": 0.0, "mouth_z_mm": float(mouth_z), "rear_z_mm": float(rear_z),
        "projection_mm": float(max(0.0, mouth_z)),
    }
    pose_id = C.domain_sha16("system.placement_pose_v1", {
        "policy": policy_digest if policy_digest is not None else request.policy.digest(),
        "policy_id": policy_id if policy_id is not None else request.policy.id,
        "clearance": request.clearance,
        "horn": request.horn_mesh_sha256 or request.horn_design_hash,
        "cabinet": request.cabinet.digest(), "driver": request.driver.digest(),
        "support": request.support.digest(),
        "dx": 0.0, "dy": round(float(dy), 9), "dz": round(float(dz), 9),
        "y_w": round(float(y_w), 9)})
    return PlacementCandidateV1(
        pose_id=pose_id,
        placement_policy_id=policy_id if policy_id is not None else request.policy.id,
        placement_policy_digest=(policy_digest if policy_digest is not None
                                 else request.policy.digest()),
        clearance_method="exact_triangle_box_v2" if request.clearance == "v2"
        else "exact_triangle_box_v1",
        support_model_id=request.support.model,
        horn_mesh_sha256=request.horn_mesh_sha256,
        horn_design_hash=request.horn_design_hash,
        cabinet_sha256=request.cabinet.digest(),
        driver_geometry_digest=request.driver.digest(),
        compression_driver_digest="" if request.compression is None
        else request.compression.digest(),
        support_geometry_digest=request.support.digest(),
        pose=pose_payload,
        clearance={"solids": f1.measured.get("solids", {}),
                   "status": f1.status},
        keepouts={"rows": f2.measured, "status": f2.status},
        support={"model": request.support.model, "status": f3.status,
                 "measured": dict(f3.measured)},
        predicates={"F1": f1, "F2": f2, "F3": f3, "F4": f4},
        placement_status=status, refusal_reasons=tuple(reasons),
        monotone_check=dict(monotone),
        frontier_refinement={"method": ("freestanding_explicit_grid_v1"
                                        if request.policy.profile == "freestanding"
                                        else "coarse_to_fine_v1"),
                             "clearance_method": request.clearance},
        geometry_proxy=geometry_proxy)


def _evaluate_row(request: FrontierRequest, *, dz: float, y_w: float,
                  max_inradius: float) -> tuple[PlacementCandidateV1 | None,
                                                Mapping[str, Any]]:
    points_mm = request.horn.points * 1e3
    dy_hi = assembly_pose.min_legal_dy_mm(
        points_mm, dz_mm=float(dz),
        cabinet={"external_width_mm": request.cabinet.width_mm,
                 "external_height_mm": request.cabinet.height_mm,
                 "external_depth_mm": request.cabinet.depth_mm},
        clearance_mm=request.policy.c_req_mm)
    if dy_hi is None:
        return None, {"dz_mm": float(dz), "y_w_mm": float(y_w),
                      "reason": "no horn part remains over the cabinet top"}
    dy_lo = float(dy_hi) - max_inradius - 1e-9
    dy, monotone = _bisect_dy(request, dy_hi=float(dy_hi), dy_lo=dy_lo, dz_mm=float(dz),
                              y_w_mm=float(y_w), max_inradius=max_inradius)
    if not math.isfinite(dy):
        return None, {"dz_mm": float(dz), "y_w_mm": float(y_w),
                      "reason": monotone.get("status", "no feasible dy"),
                      "monotone_check": dict(monotone)}
    f1, f2, f3, f4, missing = _evaluate_pose(request, dy_mm=dy, dz_mm=float(dz),
                                             y_w_mm=float(y_w))
    statuses = (f1.status, f2.status, f3.status, f4.status)
    # A measured VIOLATION is never relabelled proxy_only merely because some
    # other solid is missing (owner 2026-12-14).
    if VIOLATION in statuses:
        status = "refused"
    elif UNPROVEN in statuses:
        status = "proxy_only" if missing else "refused"
    else:
        status = "optimized_v1"
    candidate = _pose_record(request, dy=dy, dz=float(dz), y_w=float(y_w), f1=f1, f2=f2,
                             f3=f3, f4=f4, missing=missing, monotone=monotone,
                             status=status)
    row = {"dz_mm": float(dz), "y_w_mm": float(y_w), "dy_min_mm": float(dy),
           "s_y_mm": float(abs(dy - y_w)), "status": status,
           "predicates": {k: getattr(p, "status") for k, p in
                          (("F1", f1), ("F2", f2), ("F3", f3), ("F4", f4))},
           "pose_id": candidate.pose_id}
    return candidate, row


def _refine_dz_rows(request: FrontierRequest, rows: list[Mapping[str, Any]],
                    max_inradius: float) -> tuple[list[Mapping[str, Any]], dict[str, Any]]:
    """Refine status changes, vertex events and ``s_y`` kinks in dz (WP7a section 2.3)."""
    policy = request.policy
    by_key = {(round(float(r["dz_mm"]), 9), round(float(r["y_w_mm"]), 9)): r for r in rows}
    ordered = sorted(rows, key=lambda r: (r["y_w_mm"], r["dz_mm"]))
    added: list[Mapping[str, Any]] = []
    refined = 0
    golden = 0
    events_used = 0

    def evaluate(dz: float, y_w: float) -> Mapping[str, Any] | None:
        candidate, row = _evaluate_row(request, dz=dz, y_w=y_w, max_inradius=max_inradius)
        return row if candidate is not None else None

    def add(row: Mapping[str, Any] | None) -> None:
        if row is None:
            return
        key = (round(float(row["dz_mm"]), 9), round(float(row["y_w_mm"]), 9))
        if key not in by_key:
            by_key[key] = row
            added.append(row)

    # Vertex events: a horn vertex crosses the c_req plane, or the rear extent crosses the
    # cabinet back plane.  Thinned to the dz refine tolerance (WP7a section 2.3 step 4).
    z_vertices = np.unique(np.round(request.horn.points[:, 2] * 1e3, 9))
    events = np.concatenate([
        policy.c_req_mm - z_vertices,
        -request.cabinet.depth_mm - z_vertices,
    ])
    events = np.unique(np.round(events / policy.dz_refine_tol_mm) * policy.dz_refine_tol_mm)

    groups: dict[float, list[Mapping[str, Any]]] = {}
    for row in ordered:
        groups.setdefault(float(row["y_w_mm"]), []).append(row)
    for y_w, group in groups.items():
        group = sorted(group, key=lambda r: r["dz_mm"])
        for left, right in zip(group, group[1:]):
            if right["dz_mm"] - left["dz_mm"] > policy.dz_coarse_step_mm + 1e-9:
                continue
            inside = events[(events > left["dz_mm"] + 1e-9)
                            & (events < right["dz_mm"] - 1e-9)]
            for event in inside:
                row = evaluate(float(event), y_w)
                events_used += 1
                add(row)
            if left["status"] != right["status"]:
                lo, hi = float(left["dz_mm"]), float(right["dz_mm"])
                while hi - lo > policy.dz_refine_tol_mm:
                    mid = 0.5 * (lo + hi)
                    row = evaluate(mid, y_w)
                    refined += 1
                    if row is None or row["status"] != left["status"]:
                        lo = mid
                    else:
                        hi = mid
                add(evaluate(0.5 * (lo + hi), y_w))
        for i in range(1, len(group) - 1):
            s_prev = float(group[i]["s_y_mm"]) - float(group[i - 1]["s_y_mm"])
            s_next = float(group[i + 1]["s_y_mm"]) - float(group[i]["s_y_mm"])
            if s_prev < 0.0 < s_next or s_prev > 0.0 > s_next:
                lo, hi = float(group[i - 1]["dz_mm"]), float(group[i + 1]["dz_mm"])
                phi = (math.sqrt(5.0) - 1.0) / 2.0
                a, b = lo, hi
                x1, x2 = b - phi * (b - a), a + phi * (b - a)
                for _ in range(14):
                    r1, r2 = evaluate(x1, y_w), evaluate(x2, y_w)
                    golden += 2
                    if r1 is None or r2 is None:
                        break
                    if float(r1["s_y_mm"]) <= float(r2["s_y_mm"]):
                        b, x2 = x2, x1
                        x1 = b - phi * (b - a)
                    else:
                        a, x1 = x1, x2
                        x2 = a + phi * (b - a)
                add(evaluate(0.5 * (a + b), y_w))
    return sorted(added, key=lambda r: (r["y_w_mm"], r["dz_mm"])), {
        "status_change_bisections": refined, "golden_section_evaluations": golden,
        "vertex_event_evaluations": events_used, "added_rows": len(added)}


def _evaluate_freestanding_grid(
        request: FrontierRequest) -> FrontierResult:
    """Explicit bounded (dz, y_w, dy) sampling for the freestanding profile.

    ``min_legal_dy_mm`` is a seed only here, never a gate: a pose whose horn
    points all sit forward of the baffle (seed ``None``) is sampled like any
    other, F1/F2/driver-body physical safety and F3 support stay separate,
    F4 shares the exact F2 sweep, and multiple legal heights are preserved
    (the minimum dy is not necessarily the acoustically best).
    """
    candidates: list[PlacementCandidateV1] = []
    ledger: list[Mapping[str, Any]] = []
    for dz in request.dz_values():
        for y_w in request.y_w_values():
            for dy in request.dy_values():
                f1, f2, f3, f4, missing = _evaluate_pose(
                    request, dy_mm=float(dy), dz_mm=float(dz), y_w_mm=float(y_w))
                statuses = (f1.status, f2.status, f3.status, f4.status)
                if VIOLATION in statuses:
                    status = "refused"
                elif UNPROVEN in statuses:
                    status = "proxy_only"
                else:
                    status = "freestanding_legal"
                monotone = {"status": "freestanding_explicit_grid",
                            "dy_mm": float(dy), "dz_mm": float(dz),
                            "seed_min_legal_dy_mm": assembly_pose.min_legal_dy_mm(
                                request.horn.points * 1e3, dz_mm=float(dz),
                                cabinet={"external_width_mm": request.cabinet.width_mm,
                                         "external_height_mm": request.cabinet.height_mm,
                                         "external_depth_mm": request.cabinet.depth_mm},
                                clearance_mm=request.policy.c_req_mm)}
                candidate = _pose_record(
                    request, dy=float(dy), dz=float(dz), y_w=float(y_w), f1=f1, f2=f2,
                    f3=f3, f4=f4, missing=missing, monotone=monotone, status=status)
                candidates.append(candidate)
                ledger.append({
                    "dz_mm": float(dz), "y_w_mm": float(y_w), "dy_mm": float(dy),
                    "s_y_mm": float(abs(dy - y_w)), "status": status,
                    "predicates": {k: p.status for k, p in
                                   (("F1", f1), ("F2", f2), ("F3", f3), ("F4", f4))},
                    "pose_id": candidate.pose_id})
    refinement = {"method": "freestanding_explicit_grid_v1",
                  "coarse_rows": len(ledger),
                  "feasible_rows": len(candidates),
                  "infeasible_rows": sum(1 for r in ledger
                                         if r["status"] == "refused"),
                  "added_rows": 0}
    return FrontierResult(request=request, candidates=tuple(candidates),
                          ledger=tuple(ledger), refinement=refinement)


def run_frontier(request: FrontierRequest) -> FrontierResult:
    """Run the deterministic coarse-to-fine frontier and keep the whole ledger."""
    if request.policy.profile == "freestanding":
        return _evaluate_freestanding_grid(request)
    max_inradius = max_inradius_mm(request.horn)
    candidates: list[PlacementCandidateV1] = []
    rows: list[Mapping[str, Any]] = []
    ledger: list[Mapping[str, Any]] = []
    for dz in request.dz_values():
        for y_w in request.y_w_values():
            candidate, row = _evaluate_row(request, dz=float(dz), y_w=float(y_w),
                                          max_inradius=max_inradius)
            rows.append(row)
            if candidate is None:
                ledger.append(row)
            else:
                candidates.append(candidate)
    if request.refine_dz:
        added, refinement = _refine_dz_rows(request, rows, max_inradius)
    else:
        added, refinement = [], {"status": "coarse_grid_only", "added_rows": 0}
    for row in added:
        f1, f2, f3, f4, missing = _evaluate_pose(
            request, dy_mm=float(row["dy_min_mm"]), dz_mm=float(row["dz_mm"]),
            y_w_mm=float(row["y_w_mm"]))
        candidates.append(_pose_record(
            request, dy=float(row["dy_min_mm"]), dz=float(row["dz_mm"]),
            y_w=float(row["y_w_mm"]), f1=f1, f2=f2, f3=f3, f4=f4, missing=missing,
            monotone={"status": "refined", "row": dict(row)},
            status=str(row["status"])))
    refinement = dict(refinement)
    refinement.update({"coarse_rows": len(rows), "feasible_rows": len(candidates),
                       "infeasible_rows": len(ledger)})
    return FrontierResult(request=request, candidates=tuple(candidates),
                          ledger=tuple(ledger), refinement=refinement)


def fixed_pose_control(request: FrontierRequest, *, dy_mm: float, dz_mm: float,
                       y_w_mm: float) -> PlacementCandidateV1:
    """Evaluate one historical pose as a control (never an optimized product)."""
    max_inr = max_inradius_mm(request.horn)
    f1, f2, f3, f4, missing = _evaluate_pose(request, dy_mm=dy_mm, dz_mm=dz_mm,
                                             y_w_mm=y_w_mm)
    if request.policy.profile == "freestanding":
        # Same pose, same policy: a freestanding fixed pose must not be
        # silently relabelled as the historical flush control by this layer.
        return _pose_record(
            request, dy=dy_mm, dz=dz_mm, y_w=y_w_mm, f1=f1, f2=f2, f3=f3, f4=f4,
            missing=missing,
            monotone={"status": "fixed_pose_freestanding",
                      "max_inradius_mm": max_inr},
            status="fixed_pose_control")
    candidate = _pose_record(
        request, dy=dy_mm, dz=dz_mm, y_w=y_w_mm, f1=f1, f2=f2, f3=f3, f4=f4,
        missing=missing,
        monotone={"status": "fixed_pose", "max_inradius_mm": max_inr},
        status="fixed_pose_control",
        policy_id=FIXED_POSE_POLICY_ID,
        policy_digest=C.domain_sha16("system.placement_fixed_pose_policy_v0", {
            "label": FIXED_POSE_POLICY_ID, "rim_gap_mm": 20.0, "mouth": "flush"}))
    return candidate
