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
from .contract import PASS, UNPROVEN, VIOLATION, freestanding_policy

#: Preview-facing status vocabulary (``fixed_preview`` receipts count these names).
_FAIL = "FAIL"
#: Contract status -> preview status.  A measured violation is a FAIL; absent
#: evidence is UNPROVEN and never becomes either PASS or FAIL.
_PREVIEW = {PASS: PASS, VIOLATION: _FAIL, UNPROVEN: UNPROVEN}
_WORST_PREVIEW = (_FAIL, UNPROVEN, PASS)

#: Every independent surface-backed predicate, in report order.  None of these is
#: a merged badge: a penetration, a sub-``c_req`` clearance, the moving sweep,
#: support and structural stability each keep their own status and witness.
SURFACE_PREDICATES = ("collision", "clearance", "excursion", "support",
                      "structural_stability", "keepouts")


def worst_preview_status(statuses) -> str:
    """FAIL > UNPROVEN > PASS over preview statuses (absence never reads as a pass)."""
    found = set(statuses)
    for status in _WORST_PREVIEW:
        if status in found:
            return status
    return PASS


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


def _row_witness(name: str, row: dict) -> dict:
    """One F1 solid row as a witness: offending surface name + exact distance."""
    return {"solid": name,
            "status": _PREVIEW.get(str(row.get("status")), UNPROVEN),
            "min_distance_mm": (None if "min_distance_mm" not in row
                                else float(row["min_distance_mm"])),
            "required_gap_mm": (None if "required_gap_mm" not in row
                                else float(row["required_gap_mm"])),
            "intersecting": bool(row.get("intersecting", False)),
            "exact": bool(row.get("exact", False)),
            "witness_horn_mm": row.get("witness_horn_mm"),
            "witness_solid_mm": row.get("witness_solid_mm"),
            "method": row.get("method")}


def split_predicates(candidate) -> dict:
    """Split one evaluated candidate's F1-F4 into independent predicate statuses.

    Uses only the predicates ``frontier`` already computed on the placed surface:
    no collision routine, solid set or sweep is reimplemented here, and the
    reducer is not duplicated because there is nothing to reduce -- each status
    is carried separately.

    * ``collision``   -- finite 3-D penetration of a declared solid (F1
      ``intersecting`` row) is FAIL, with the offending surface and the witness
      distance/points.  Two-dimensional silhouette overlap is never a collision.
    * ``clearance``   -- a declared solid measured below ``c_req`` is FAIL with the
      measured clearance; a non-exact lower bound below ``c_req`` is UNPROVEN.
    * ``excursion``   -- F4, the finite cone sweep (surround + excursion + c_req).
    * ``support``     -- F3, the declared support model/contact.
    * ``structural_stability`` -- the F3 projected-COM check when a contact
      polygon was modelled; UNPROVEN when none was.
    * ``keepouts``    -- F2 port/aperture/cone-keepout membership.

    Absent evidence is reported per predicate as UNPROVEN and per solid in
    ``unresolved``; it never becomes PASS and never FAIL.
    """
    predicates = dict(candidate.predicates)
    f1, f2 = predicates["F1"], predicates["F2"]
    f3, f4 = predicates["F3"], predicates["F4"]
    rows = dict(f1.measured.get("solids", {}))

    penetrating: list[dict] = []
    below: list[dict] = []
    unprovable: list[dict] = []
    clear: list[dict] = []
    unresolved: list[dict] = []
    for name, row in rows.items():
        if "min_distance_mm" not in row:
            unresolved.append({"solid": name,
                               "reason": row.get("reason", "not measured")})
            continue
        witness = _row_witness(name, row)
        if witness["intersecting"]:
            penetrating.append(witness)
        elif (witness["min_distance_mm"] + 1e-9 < witness["required_gap_mm"]):
            if witness["exact"]:
                below.append(witness)
            else:
                unprovable.append(witness)
        else:
            clear.append(witness)

    def nearest(rows_):
        return min(rows_, key=lambda r: r["min_distance_mm"]) if rows_ else None

    if penetrating:
        collision_status = _FAIL
    elif clear or below:
        collision_status = PASS
    else:
        collision_status = UNPROVEN
    collision = {
        "status": collision_status,
        "predicate_status": f1.status,
        "contract_status": {"FAIL": VIOLATION, "PASS": PASS}.get(collision_status,
                                                                UNPROVEN),
        "scope": "finite 3-D solid penetration of the declared solids",
        "offending_surface": penetrating[0]["solid"] if penetrating else None,
        "measured": {"solids": {name: _row_witness(name, row) for name, row
                                in rows.items() if "min_distance_mm" in row}},
        "witness": (penetrating[0] if penetrating else nearest(clear)
                    or {"solid": None,
                        "reason": "no declared solid has a separation >= c_req; "
                                  "see the clearance predicate"}),
        "penetrating_solids": [row["solid"] for row in penetrating],
        "note": "front-view silhouette / AABB / cabinet-envelope overlap is a "
                "broad-phase note, never a collision",
    }

    if below:
        clearance_status = _FAIL
    elif unprovable:
        clearance_status = UNPROVEN
    elif penetrating and not clear:
        clearance_status = UNPROVEN
    else:
        clearance_status = PASS
    measured_min = nearest(clear + below + unprovable)
    clearance = {
        "status": clearance_status,
        "predicate_status": f1.status,
        "contract_status": {"FAIL": VIOLATION, "PASS": PASS}[clearance_status]
        if clearance_status != UNPROVEN else UNPROVEN,
        "scope": "solid separation >= c_req on the declared solids",
        "c_req_mm": (measured_min["required_gap_mm"] if measured_min else None),
        "measured_clearance_mm": (measured_min["min_distance_mm"]
                                  if measured_min else None),
        "witness": (below[0] if below else nearest(unprovable + clear)
                    or {"solid": None, "reason": "no clearance measurement"}),
        "below_solids": [row["solid"] for row in below],
        "unprovable_solids": [row["solid"] for row in unprovable],
    }

    def status_of(predicate) -> str:
        return _PREVIEW.get(str(predicate.status), UNPROVEN)

    excursion = {"status": status_of(f4),
                 "predicate_status": f4.status,
                 "measured": dict(f4.measured),
                 "witness": dict(f4.witness)}
    support = {"status": status_of(f3), "predicate_status": f3.status,
               "model": f3.measured.get("model"),
               "measured": dict(f3.measured), "witness": dict(f3.witness)}
    stability_witness = dict(f3.witness)
    if "inside_x" in stability_witness and "inside_z" in stability_witness:
        stable = bool(stability_witness["inside_x"]) and \
            bool(stability_witness["inside_z"])
        structural = {"status": PASS if stable else _FAIL,
                      "contract_status": PASS if stable else VIOLATION,
                      "measured": {k: v for k, v in f3.measured.items()
                                   if k in ("com_mm", "contact_polygon_mm",
                                            "margin_fraction")},
                      "witness": stability_witness}
    else:
        structural = {"status": UNPROVEN, "contract_status": UNPROVEN,
                      "measured": {"model": f3.measured.get("model")},
                      "witness": {"reason": "no projected-COM / contact-polygon "
                                            "model was evaluated for this support "
                                            "model",
                                  "model": f3.measured.get("model")}}

    keepout_rows = {}
    for name, row in dict(f2.measured).items():
        if name == "cone_shadow":
            # A diagnostic row, never a keep-out status (kept visible, never counted).
            keepout_rows[name] = "DIAGNOSTIC_ONLY"
        else:
            keepout_rows[name] = (row.get("status") if isinstance(row, Mapping)
                                  else UNPROVEN)
    keepouts = {"status": status_of(f2), "predicate_status": f2.status,
                "rows": keepout_rows,
                "measured": dict(f2.measured), "witness": dict(f2.witness)}

    shadow = None
    if isinstance(f2.measured, Mapping):
        shadow = f2.measured.get("cone_shadow")
    if isinstance(shadow, Mapping):
        silhouette = {"status": "DIAGNOSTIC_ONLY",
                      "overlap_fraction": shadow.get("overlap_fraction"),
                      "is_collision": False,
                      "reason": "front-view silhouette overlap is a diagnostic; "
                                "only finite 3-D penetration refuses a pose"}
    else:
        silhouette = {"status": "DIAGNOSTIC_ONLY", "overlap_fraction": None,
                      "is_collision": False,
                      "reason": "no front-projection shadow was computed"}

    body = {
        "collision": collision, "clearance": clearance, "excursion": excursion,
        "support": support, "structural_stability": structural,
        "keepouts": keepouts,
    }
    statuses = [body[name]["status"] for name in SURFACE_PREDICATES]
    status = worst_preview_status(statuses + ([UNPROVEN] if unresolved else []))
    return {
        "kind": "surface_pose_predicates_v1",
        "pose_id": candidate.pose_id,
        "placement_policy_id": candidate.placement_policy_id,
        "placement_policy_digest": candidate.placement_policy_digest,
        "clearance_method": candidate.clearance_method,
        "status": status,
        "predicates": body,
        "statuses": {name: body[name]["status"] for name in SURFACE_PREDICATES},
        "notes": {"silhouette_overlap": silhouette},
        "unresolved": unresolved,
        "unresolved_solids": [row["solid"] for row in unresolved],
        "source": "F1/F2/F3/F4 on the placed horn surface (no new geometry routine)",
    }


def _request(surface, mesh_sha256: str, design_hash: str,
             driver: C.WooferDriver, box: C.BoxPoint, y_w_mm: float, policy):
    """The one frontier request used by both the preview and the deep inspector."""
    g = driver.require_geometry()
    moving_diameter_mm = 2.0 * math.sqrt(driver.cone.sd_m2 / math.pi) * 1000.0 \
        if driver.cone.sd_m2 and driver.cone.sd_m2 > 0 else None
    return frontier.FrontierRequest(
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
        y_w_mm=(float(y_w_mm),), refine_dz=False)


def _dz_window(request, ranges: C.AssemblyRanges) -> tuple[float, float]:
    zlo, zhi = frontier.dz_bounds(request)
    lo, hi = ranges.horn_mounting_offset_z_mm_range
    return max(float(lo), zlo), min(float(hi), zhi)


def surface_pose_predicates(surface, *, mesh_sha256: str, design_hash: str,
                            driver: C.WooferDriver, box: C.BoxPoint, pose: dict,
                            ranges: C.AssemblyRanges, policy=None) -> dict:
    """Independent surface-backed predicate statuses for ONE pose.

    ``surface`` is the stored horn mesh in its native frame; the pose supplies
    ``horn_y_mm``/``horn_z_mm``/``woofer_y_mm``.  The solids, the sweep prism and
    the exact distances come from :mod:`hornlab_search.system.placement.frontier`
    and the collision routines it already uses -- nothing is rebuilt here.
    """
    request = _request(surface, mesh_sha256, design_hash, driver, box,
                       float(pose["woofer_y_mm"]), policy)
    low, high = _dz_window(request, ranges)
    if low > high:
        raise C.DataQualityError("requested translation outside frontier depth policy")
    dz = float(pose["horn_z_mm"])
    if not low <= dz <= high:
        raise C.DataQualityError("fixed translation outside frontier depth policy")
    candidate = frontier.fixed_pose_control(
        request, dy_mm=float(pose["horn_y_mm"]), dz_mm=dz,
        y_w_mm=float(pose["woofer_y_mm"]))
    return split_predicates(candidate)


def panel_pose(envelope: W.HornEnvelope, driver: C.WooferDriver, box: C.BoxPoint,
               ranges: C.AssemblyRanges, *, profile: str = "legacy_flush",
               surface=None, mesh_sha256: str = "",
               design_hash: str = "") -> dict:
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

    ``surface`` (optional, freestanding only) is the stored horn mesh in its
    native frame.  With it every returned pose and variant carries
    ``surface_predicates`` -- independent collision / clearance / excursion /
    support / structural-stability / keepout statuses -- and the pose
    ``status`` is that body's worst status (PASS, FAIL or UNPROVEN).  Without
    it nothing changes: the envelope screen stays UNPROVEN.  The legacy flush
    profile has no surface-backed path and refuses a surface rather than
    silently ignoring it, so its poses stay byte-identical.
    """
    if profile not in ("legacy_flush", "freestanding"):
        raise C.DataQualityError(f"unknown preview profile {profile!r}")
    if surface is not None and profile != "freestanding":
        raise C.DataQualityError(
            "surface-backed predicates exist only for the freestanding profile; "
            "the legacy flush poses are a historical control")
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
        policy = freestanding_policy_for(ranges, box.external_height_mm)

        def pose_predicates(v_dy: float, v_dz: float):
            """Independent surface-backed statuses, or None without a surface."""
            if surface is None:
                return None
            return surface_pose_predicates(
                surface, mesh_sha256=mesh_sha256, design_hash=design_hash,
                driver=driver, box=box,
                pose={"horn_y_mm": float(v_dy), "horn_z_mm": float(v_dz),
                      "woofer_y_mm": y},
                ranges=ranges, policy=policy)

        def variant(name: str, v_dy: float, v_dz: float) -> dict:
            v_check = W.placement_legality(
                envelope, box, dy_mm=float(v_dy), dz_mm=float(v_dz),
                woofer_frame_radius_mm=g.frame_od_mm / 2,
                woofer_rear_depth_mm=depth, woofer_frame_center_y_mm=y,
                woofer_moving_diameter_mm=moving_diameter_mm,
                placement_policy="freestanding")
            v_predicates = pose_predicates(v_dy, v_dz)
            v_status = (v_predicates["status"] if v_predicates is not None
                        else v_check.status)
            row = {"name": name, "horn_y_mm": float(v_dy), "horn_z_mm": float(v_dz),
                   "mouth_z_mm": float(v_dz + envelope.z_max_mm),
                   "status": v_status, "reasons": list(v_check.reasons),
                   "notes": list(v_check.notes),
                   "qualification": qualification(
                       mechanical_status=v_status,
                       mechanical_basis=("exact stored-surface check"
                                         if any("exact gaps" in n
                                                for n in v_check.notes)
                                         else "envelope screening only")),
                   "min_clearance_mm": v_check.min_clearance_mm}
            if v_predicates is not None:
                split = v_predicates["predicates"]
                row["surface_predicates"] = v_predicates
                row["qualification"] = qualification(
                    mechanical_status=worst_preview_status(
                        (split["collision"]["status"], split["clearance"]["status"])),
                    mechanical_basis="independent F1/F2/F3/F4 predicates on the "
                                     "placed stored surface",
                    cone_shadow=v_predicates["notes"]["silhouette_overlap"],
                    excursion_status=split["excursion"]["status"],
                    support_status=split["support"]["status"])
            return row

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
        main_predicates = pose_predicates(dy, dz)
        body = dict(woofer_y_mm=y, port_y_mm=port_y, horn_y_mm=dy, horn_z_mm=dz,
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
        if main_predicates is not None:
            split = main_predicates["predicates"]
            body["surface_predicates"] = main_predicates
            body["status"] = main_predicates["status"]
            body["qualification"] = qualification(
                mechanical_status=worst_preview_status(
                    (split["collision"]["status"], split["clearance"]["status"])),
                mechanical_basis="independent F1/F2/F3/F4 predicates on the placed "
                                 "stored surface",
                cone_shadow=main_predicates["notes"]["silhouette_overlap"],
                excursion_status=split["excursion"]["status"],
                support_status=split["support"]["status"])
        return body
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
    Every reported pose also carries ``surface_predicates`` (the independent
    collision / clearance / excursion / support / structural / keepout body
    from :func:`split_predicates`), so a surface-evaluated pose has its own
    PASS/FAIL per predicate, never one merged badge.
    """
    g = driver.require_geometry()
    moving_diameter_mm = 2.0 * math.sqrt(driver.cone.sd_m2 / math.pi) * 1000.0 \
        if driver.cone.sd_m2 and driver.cone.sd_m2 > 0 else None
    req = _request(surface, mesh_sha256, design_hash, driver, box,
                   pose["woofer_y_mm"], policy)
    low, high = _dz_window(req, ranges)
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
               "surface_predicates": split_predicates(candidate),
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
