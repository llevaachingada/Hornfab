"""Conservative separate-above placement for read-only rectangular screening.

All y coordinates are relative to the baffle centre. The z input translates
the horn's native frame, not its mouth. The envelope is not an assembly proof.
"""
from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import replace

from .. import contracts as C
from .. import woofer_seed as W
from . import feasibility as F
from . import frontier
from .contract import freestanding_policy


def freestanding_policy_for(ranges: C.AssemblyRanges, box_height_mm: float):
    """Canonical freestanding policy for a preview/stage request.

    One derivation everywhere (panel preview, frontier inspection, stage
    pose) so the policy id/digest carried by a selected assembly is the
    same object at every layer: dz bounds are the caller's explicit spec
    range; dy bounds span the cabinet height.
    """
    zlo, zhi = (float(v) for v in ranges.horn_mounting_offset_z_mm_range)
    height = float(box_height_mm)
    return freestanding_policy(dz_bounds_mm=(zlo, zhi),
                               dy_bounds_mm=(-height, 2.0 * height))


def qualification(*, mechanical_status: str, cone_shadow=None,
                  excursion_status: str = "UNPROVEN",
                  support_status: str = "UNPROVEN",
                  mechanical_basis: str = "") -> dict:
    """Qualified clearance reporting (senior item 6): never a bare CLEAR."""
    shadow_fraction = None
    if isinstance(cone_shadow, Mapping):
        shadow_fraction = cone_shadow.get("overlap_fraction")
    return {
        "mechanical_clearance_status": mechanical_status,
        "mechanical_clearance_basis": mechanical_basis,
        "cone_shadow": {
            "status": "DIAGNOSTIC_ONLY",
            "overlap_fraction": shadow_fraction,
            "detail": cone_shadow,
        },
        "excursion_status": excursion_status,
        "support_status": support_status,
    }


def panel_pose(envelope: W.HornEnvelope, driver: C.WooferDriver, box: C.BoxPoint,
               ranges: C.AssemblyRanges, *, profile: str = "legacy_flush") -> dict:
    """Resolve greatest legal y at x=0 and a legal translation.

    Profile-default resolution (parent-integrator decision, 2026-12-14):
    discovery callers must pass the resolved profile from
    ``fixed_preview._resolve_profile`` (freestanding for new requests);
    this helper's own ``legacy_flush`` default exists only so explicit
    legacy controls/replay keep their historical poses.

    Legacy: nearest-to-flush ``dz`` (historical control, unchanged).
    Freestanding (owner 2026-12-14): ``dz`` is the midpoint of the caller's
    explicit spec range -- never nearest-flush -- and the result carries
    sampled above-top / forward-below-top / cone-overlap variants.  Envelope
    overlaps are broad-phase notes only; without a full surface the status
    stays UNPROVEN, never a physical PASS or FAIL.
    """
    if profile not in ("legacy_flush", "freestanding"):
        raise C.DataQualityError(f"unknown preview profile {profile!r}")
    ranges.validate()
    if ranges.horn_layout != "separate_above":
        raise C.DataQualityError("preview supports separate_above only")
    if not ranges.woofer_center_x_mm_range[0] <= 0 <= ranges.woofer_center_x_mm_range[1]:
        raise C.DataQualityError("preview requires a centred woofer (x=0)")
    g = driver.geometry_mm
    if not g or not g.frame_od_mm or not g.cutout_mm or not g.depth_mm:
        raise C.DataQualityError("frame, cutout or rear depth unknown")
    if not 0 < g.cutout_mm < g.frame_od_mm:
        raise C.DataQualityError("cutout must fit inside the frame")
    depth = g.mounting_depth_behind_baffle_mm or g.depth_mm
    # Feed the OUTER frame as a conservative circle, never as a radiating area.
    # The same panel limits apply to both circles. The lip and wall are proxies.
    lip = W.BL_DEMO_PORT_ROUNDOVER_M if box.port_type == "round_flared" else 0.0
    options = dict(driver_moving_diameter_m=g.frame_od_mm / 1000,
                   cone_depth_m=depth / 1000, port_roundover_m=lip)
    gap = W.BL_VALIDATE_CLEARANCE_M * 1000
    top = box.external_height_mm / 2 - box.wall_mm - g.frame_od_mm / 2 - gap
    lo, hi = ranges.woofer_center_y_mm_range
    # Stay inside the strict wall bound at the precision actually displayed.
    y = min(hi, (math.ceil(top * 10) - 1) / 10)
    if y < lo or y <= -top:
        raise C.DataQualityError("woofer y range conflicts with frame and walls")
    # Put the port on the opposite end, allowing either side of a low woofer.
    panel = W.bl_panel_fit_separation(box, driver_y_m=y / 1000, **options)
    port_y = math.ceil(panel["port_y_m"] * 10000) / 10
    if y < 0:
        port_y = -port_y
    panel = W.bl_panel_fit_separation(box, driver_y_m=y / 1000,
                                      port_y_m=port_y / 1000, **options)
    if not panel["feasible"] or not panel["port_length_checked"]:
        raise C.DataQualityError(panel["reason"] or "unverified port length")
    z0, z1 = ranges.horn_mounting_offset_z_mm_range
    moving_diameter_mm = 2.0 * math.sqrt(driver.cone.sd_m2 / math.pi) * 1000.0 \
        if driver.cone.sd_m2 and driver.cone.sd_m2 > 0 else None
    if profile == "freestanding":
        dz = 0.5 * (float(z0) + float(z1))
        dy = W.derive_min_center_spacing_mm(envelope, box)
        top = box.external_height_mm / 2.0

        def variant(name: str, v_dy: float, v_dz: float) -> dict:
            v_check = W.placement_legality(
                envelope, box, dy_mm=float(v_dy), dz_mm=float(v_dz),
                woofer_frame_radius_mm=g.frame_od_mm / 2,
                woofer_rear_depth_mm=depth, woofer_frame_center_y_mm=y,
                woofer_moving_diameter_mm=moving_diameter_mm,
                placement_policy="freestanding")
            return {"name": name, "horn_y_mm": float(v_dy), "horn_z_mm": float(v_dz),
                    "mouth_z_mm": float(v_dz + envelope.z_max_mm),
                    "status": v_check.status, "reasons": list(v_check.reasons),
                    "notes": list(v_check.notes),
                    "qualification": qualification(
                        mechanical_status=v_check.status,
                        mechanical_basis=("exact stored-surface check"
                                          if any("exact gaps" in n
                                                 for n in v_check.notes)
                                          else "envelope screening only")),
                    "min_clearance_mm": v_check.min_clearance_mm}

        variants = [variant("above_top_control", dy, dz)]
        variants.append(variant(
            "forward_below_top", top - 40.0 - envelope.y_min_mm, float(z1)))
        if moving_diameter_mm is not None:
            variants.append(variant(
                "cone_overlap_candidate",
                y + moving_diameter_mm / 2.0 - 10.0 - envelope.y_min_mm,
                float(z1)))
        main_check = W.placement_legality(
            envelope, box, dy_mm=dy, dz_mm=dz,
            woofer_frame_radius_mm=g.frame_od_mm / 2,
            woofer_rear_depth_mm=depth, woofer_frame_center_y_mm=y,
            woofer_moving_diameter_mm=moving_diameter_mm,
            placement_policy="freestanding")
        policy = freestanding_policy_for(ranges, box.external_height_mm)
        return dict(woofer_y_mm=y, port_y_mm=port_y, horn_y_mm=dy, horn_z_mm=dz,
                    within_frontier_depth=bool(z0 <= dz <= z1),
                    placement_profile="freestanding",
                    placement_policy=policy.to_dict(),
                    horn_x_mm=0., woofer_x_mm=0., port_x_mm=0.,
                    mouth_z_mm=dz + envelope.z_max_mm,
                    vertical_spacing_mm=abs(dy - y),
                    origin_distance_mm=math.hypot(dy - y, dz),
                    port_length_mm=panel["port_length_m"] * 1000,
                    port_lip_mm=lip * 1000, port_wall_mm=W.BL_DEMO_PORT_WALL_M * 1000,
                    clearance_mm=main_check.clearance_mm,
                    qualification=qualification(
                        mechanical_status=main_check.status,
                        mechanical_basis=(
                            "exact stored-surface cabinet/frame/cone-sweep "
                            "check" if any("exact gaps" in n
                                           for n in main_check.notes)
                            else "envelope screening only; AABB overlap is "
                                 "broad-phase uncertainty, exact check pending"),
                        cone_shadow={"status": "UNPROVEN",
                                     "reason": "computed only on the exact "
                                               "placed surface (frontier F2); "
                                               "envelope preview has no "
                                               "material projection"}),
                    status=main_check.status, variants=variants)
    dz = min(z1, max(z0, -envelope.z_max_mm))
    dy = W.derive_min_center_spacing_mm(envelope, box)
    check = W.placement_legality(envelope, box, dy_mm=dy, dz_mm=dz,
                                 woofer_frame_radius_mm=g.frame_od_mm / 2,
                                 woofer_rear_depth_mm=depth, woofer_frame_center_y_mm=y)
    if not check.accepted:
        raise C.DataQualityError(", ".join(check.reasons))
    policy = frontier.DEFAULT_POLICY
    within_depth = (dz + envelope.z_max_mm <= policy.forward_projection_mm and
                    dz + envelope.z_min_mm >= -box.external_depth_mm + policy.rear_margin_mm)
    return dict(woofer_y_mm=y, port_y_mm=port_y, horn_y_mm=dy, horn_z_mm=dz,
                within_frontier_depth=within_depth, horn_x_mm=0., woofer_x_mm=0., port_x_mm=0.,
                mouth_z_mm=dz + envelope.z_max_mm, vertical_spacing_mm=abs(dy - y),
                origin_distance_mm=math.hypot(dy - y, dz),
                port_length_mm=panel["port_length_m"] * 1000,
                port_lip_mm=lip * 1000, port_wall_mm=W.BL_DEMO_PORT_WALL_M * 1000,
                clearance_mm=check.clearance_mm, status="UNPROVEN")


def inspect_frontier(surface, mesh_sha256: str, design_hash: str,
                     driver: C.WooferDriver, box: C.BoxPoint, pose: dict,
                     ranges: C.AssemblyRanges, *, policy=None,
                     dy_mm_values=None, dz_mm_values=None) -> dict:
    """Optional narrow-phase comparison on a verified full surface, CPU only.

    No front-port keepout, surround or support is inferred. Never promote a
    proxy candidate on the strength of placement_status alone.

    With a freestanding ``policy`` the same pose propagates through the
    explicit-grid frontier (multiple dz/dy, min_legal_dy as seed only) and
    ``fixed_pose_control`` under that policy -- no layer moves it back flush.
    """
    g = driver.require_geometry()
    moving_diameter_mm = 2.0 * math.sqrt(driver.cone.sd_m2 / math.pi) * 1000.0 \
        if driver.cone.sd_m2 and driver.cone.sd_m2 > 0 else None
    req = frontier.FrontierRequest(
        horn=surface, horn_mesh_sha256=mesh_sha256, horn_design_hash=design_hash,
        cabinet=F.Cabinet(box.external_width_mm, box.external_height_mm,
                          box.external_depth_mm, box.wall_mm),
        driver=F.DriverGeometry(driver.driver_id, frame_od_mm=g.frame_od_mm,
                                cutout_mm=g.cutout_mm, depth_mm=g.depth_mm,
                                moving_diameter_mm=(moving_diameter_mm
                                                    if policy is not None else None),
                                xmax_mm=driver.cone.xmax_mm, port_position="front"),
        compression=None, support=F.SupportGeometry("support_unverified"),
        policy=policy if policy is not None else frontier.DEFAULT_POLICY,
        y_w_mm=(pose["woofer_y_mm"],), refine_dz=False)
    zlo, zhi = frontier.dz_bounds(req)
    lo, hi = ranges.horn_mounting_offset_z_mm_range
    low, high = max(lo, zlo), min(hi, zhi)
    if low > high:
        raise C.DataQualityError("requested translation outside frontier depth policy")
    if not low <= pose["horn_z_mm"] <= high:
        raise C.DataQualityError("fixed translation outside frontier depth policy")
    if policy is not None and policy.profile == "freestanding":
        dz_grid = tuple(sorted({float(v) for v in dz_mm_values})) \
            if dz_mm_values is not None else tuple(sorted({low, float(pose["horn_z_mm"]), high}))
        if dy_mm_values is not None:
            dy_grid = tuple(float(v) for v in dy_mm_values)
        else:
            from .. import assembly_pose as AP
            pts_mm = surface.points * 1e3
            above_top_dy = (box.external_height_mm / 2.0 + policy.c_req_mm
                            - float(pts_mm[:, 1].min()))
            seed = AP.min_legal_dy_mm(
                pts_mm, dz_mm=float(pose["horn_z_mm"]),
                cabinet={"external_width_mm": box.external_width_mm,
                         "external_height_mm": box.external_height_mm,
                         "external_depth_mm": box.external_depth_mm},
                clearance_mm=policy.c_req_mm)
            dy_candidates = {float(pose["horn_y_mm"]), float(above_top_dy)}
            if seed is not None:
                dy_candidates.add(float(seed))
            if moving_diameter_mm is not None:
                dy_candidates.add(float(pose["woofer_y_mm"])
                                  + moving_diameter_mm / 2.0 - 10.0
                                  - float(pts_mm[:, 1].min()))
            dy_grid = tuple(sorted(dy_candidates))
        req = replace(req, dz_mm=dz_grid, dy_mm=dy_grid)
    else:
        req = replace(req, dz_mm=tuple(sorted({low, high})))
    fixed = frontier.fixed_pose_control(req, dy_mm=pose["horn_y_mm"], dz_mm=pose["horn_z_mm"],
                                        y_w_mm=pose["woofer_y_mm"])
    result = frontier.run_frontier(req)

    def report(candidate):
        row = {"pose": dict(candidate.pose), "pose_id": candidate.pose_id,
               "clearance": dict(candidate.clearance),
               "predicates": {k: v.status for k, v in candidate.predicates.items()},
               "reasons": candidate.refusal_reasons, "status": candidate.placement_status}
        if policy is not None and policy.profile == "freestanding":
            row["keepouts"] = dict(candidate.keepouts)
            row["placement_policy_id"] = candidate.placement_policy_id
            row["placement_policy_digest"] = candidate.placement_policy_digest
            preds = candidate.predicates
            row["qualification"] = qualification(
                mechanical_status=preds["F1"].status,
                mechanical_basis="exact F1 solids (cabinet/frame/driver body)",
                cone_shadow=candidate.keepouts.get("rows", {}).get("cone_shadow"),
                excursion_status=preds["F4"].status,
                support_status=preds["F3"].status)
        return row

    result_dict = {"fixed": report(fixed),
                   "frontier": [report(c) for c in result.candidates],
                   "ledger": list(result.ledger)}
    if policy is not None and policy.profile == "freestanding":
        result_dict["placement_profile"] = "freestanding"
        result_dict["placement_policy"] = policy.to_dict()
        result_dict["cone_shadow"] = (
            fixed.keepouts.get("rows", {}).get("cone_shadow")
            if isinstance(fixed.keepouts, Mapping) else None)
    return result_dict
