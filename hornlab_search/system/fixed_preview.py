"""Bounded, read-only screening. No installed launch, shared cache or study writes."""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import threading
import time

import numpy as np
import yaml

from . import bass_reference as bass, compatibility, contracts as C, drivers
from . import preview_identity as identity, woofer_seed as W
from .placement.contract import FREESTANDING_POLICY_ID, PLACEMENT_POLICY_ID
from .placement.preview import SURFACE_PREDICATES, panel_pose

_PLACEMENT_PROFILES = ("legacy_flush", "freestanding")
#: Receipt label for each preview profile (the policy id string, never a made-up digest).
_PLACEMENT_POLICY_IDS = {"legacy_flush": PLACEMENT_POLICY_ID,
                         "freestanding": FREESTANDING_POLICY_ID}

_SLOT = threading.BoundedSemaphore(1)
_WARNINGS = [
    "Research samples only. The source brief and requested beamwidth are separate, unverified intents.",
    "Stored magnitude vs Sd piston. No installed phase, crossover, loading or output validation.",
    "Conservative envelope above cabinet. Positive mouth z projects forward of the flush policy.",
    "Partial fit only. Displacement, flare, port exit, supports, clearances and motion need verification.",
    "Examples prefer the depth policy, closest vertical spacing, lowest F3 and smallest footprint. "
    "XO prefers matched bands then lowest worst-plane error. Empty samples do not establish infeasibility.",
]

def _resolve_profile(explicit=None, body=None) -> str:
    """Resolve the placement profile for a NEW discovery request.

    Senior integration decision (2026-12-14 follow-up): freestanding is the
    normal profile for new requests.  ``legacy_flush`` is preserved only for
    explicitly selected controls and historical replay (argument or body).
    """
    profile = explicit
    if profile is None and isinstance(body, dict):
        profile = body.get("placement_profile")
    if profile is None:
        return "freestanding"
    if profile not in _PLACEMENT_PROFILES:
        raise ValueError(f"placement_profile must be one of {_PLACEMENT_PROFILES}, "
                         f"got {profile!r}")
    return str(profile)


def _warnings_for(profile: str) -> list:
    if profile != "freestanding":
        return list(_WARNINGS)
    warnings = [w for w in _WARNINGS if "depth policy" not in w
                and "Conservative envelope" not in w]
    warnings.insert(2, "Freestanding placement (owner 2026-12-14): front-view overlap "
                       "and cone shadow are diagnostics, not collisions; mechanical "
                       "clearance, excursion and support statuses are reported "
                       "separately and stay UNPROVEN until exact checks pass.")
    warnings.insert(3, "Examples prefer closest vertical spacing, lowest F3 and "
                       "smallest footprint across all placement variants. "
                       "XO prefers matched bands then lowest worst-plane error. "
                       "Empty samples do not establish infeasibility.")
    return warnings


def _plain(value):
    return json.loads(json.dumps(value, allow_nan=False))


def _recipe():
    """Capture working-tree code, including uncommitted preview changes."""
    package = Path(__file__).resolve().parent
    files = ("fixed_preview.py", "preview_identity.py", "bass_reference.py", "woofer_seed.py",
             "placement/preview.py", "placement/contract.py", "placement/feasibility.py",
             "placement/frontier.py", "boundarylab/collision.py", "contracts.py", "drivers.py",
             "horn_assets.py", "geometry/rules.py", "compatibility.py", "../meh/drivers.py",
             "../../tools/bassbox.py", "../mesh/build.py", "../constants.py")
    return identity.digest({name: hashlib.sha256((package / name).read_bytes()).hexdigest()
                            for name in files})


def _catalog_snapshot(base, selected):
    folders = [base / name for name in ("driver_ts", "driver_geometry")]
    paths = {(p.stem, folder.name): p for folder in folders for p in folder.glob("*.yaml")}
    known = {stem for stem, _ in paths}
    if selected is None:
        selected = sorted(known)
    if (not isinstance(selected, list) or not selected or len(selected) > 19 or
            any(not isinstance(x, str) or x not in known for x in selected) or
            len(set(selected)) != len(selected)):
        raise ValueError("Expected 1–19 distinct catalog driver IDs")
    return {stem: {folder: hashlib.sha256(p.read_bytes()).hexdigest()
                   for (name, folder), p in paths.items() if name == stem}
            for stem in sorted(selected)}


def _support(asset, spec):
    h, v = spec.target.listening_angle_h_deg, spec.target.listening_angle_v_deg
    if any(lo != -hi or hi <= 0 for lo, hi in (h, v)):
        raise ValueError("Only symmetric listening windows are supported")
    fps = compatibility.extract_horn_fingerprints(asset, listening_h_deg=h[1], listening_v_deg=v[1])
    for plane, window in (("H", h), ("V", v)):
        fp = fps.get(plane)
        if fp is None or not fp.accepted:
            raise ValueError(f"Missing usable {plane} support: {fp.reasons if fp else 'absent'}")
        a = fp.angles_deg
        if (len(a) < 3 or not np.all(np.diff(a) > 0) or not np.any(a == 0)
                or a[0] > window[0] or a[-1] < window[1]
                or not np.all(np.diff(fp.freqs_hz) > 0)):
            raise ValueError(f"Incomplete {plane} listening or frequency support")
    return fps


def _xo(fps, cone, bounds, reasons):
    common = set(fps["H"].freqs_hz).intersection(fps["V"].freqs_hz)
    centers = sorted(f for f in common if bounds[0] <= f <= bounds[1])
    screen = compatibility.screen_xo_bands(fps, math.sqrt(cone.sd_m2 / math.pi),
                                            candidate_centers_hz=centers)
    rows = []
    for c in screen.candidates:
        h, v = c.mismatches["H"], c.mismatches["V"]
        if not c.accepted or tuple(h.band.freqs_hz) != tuple(v.band.freqs_hz):
            reasons.update(c.reasons or ["H/V overlap support differs"])
            continue
        if (min(common) > h.band.f_lo_hz or max(common) < h.band.f_hi_hz or
                not h.band.freqs_hz[0] < c.f_x_hz < h.band.freqs_hz[-1]):
            reasons["incomplete crossover support on one or both sides"] += 1
            continue
        rows.append(dict(hz=c.f_x_hz, h_db2=h.e_shape_db2, v_db2=v.e_shape_db2,
                         band_hz=list(h.band.freqs_hz), null_fraction=[h.null_fraction, v.null_fraction],
                         good_match=c.good_match))
    if not rows:
        reasons["no supported crossover band"] += 1
    return rows


def _per_volt(cone, box):
    f = bass.LF_FREQS_HZ
    state = bass.evaluate(f, cone, box, volts=1.0)
    z = np.abs(state.z_in_ohm)
    return dict(band_hz=[float(f[0]), float(f[-1])], samples=len(f), volts_rms=1.,
                impedance_ohm=[float(z.min()), float(z.max())],
                excursion_peak_mm=float(np.max(state.x_peak_mm)),
                port_peak_mps=float(np.max(state.port_v_peak_mps)))


def _enclosures(entry, spec, quick, limit):
    grid = {}
    boxes = bass.rectangular_boxes(entry.cone, spec.cabinet, quick=quick,
                                   limit_boxes=limit, ledger=grid)
    reports = [(box, W.evaluate_box(entry.driver, box,
                f3_target_hz=spec.target.low_freq_f3_hz_max)) for box in boxes]
    return grid, reports, {}


def _pose_counts(boxes):
    """Explicit pose-status and variant counts for a freestanding receipt.

    ``within_depth_policy`` is a legacy flush-policy counter (``pose.within_frontier_depth``)
    and is not written under the freestanding profile: a pose status is not a depth policy,
    and reporting one as the other silently reproduced ``panel_pass``.  Names are flat
    ``<scope>_<status>`` integers so the JSON receipt and the GUI's generic count line stay
    readable and comparable across runs.

    A retained pose may be either an expanded variant candidate (carrying ``variant_name``,
    which is how ``_screen`` retains freestanding variants) or a base pose carrying its own
    ``variants`` list; both shapes are counted, never dropped.
    """
    statuses = ("PASS", "UNPROVEN", "FAIL")

    def ordered(observed):
        return statuses + tuple(sorted(set(observed) - set(statuses)))

    poses = [b["pose"] for b in boxes]
    counts = {}
    for status in ordered(p.get("status") for p in poses):
        counts[f"pose_{status.lower()}"] = sum(p.get("status") == status for p in poses)
    counts["poses_retained"] = len(poses)
    named = [(p["variant_name"], p.get("status")) for p in poses if p.get("variant_name")]
    if not named:
        named = [(v["name"], v["status"]) for p in poses for v in (p.get("variants") or ())]
    for name in sorted({n for n, _ in named}):
        for status in ordered(s for n, s in named if n == name):
            counts[f"variant_{name}_{status.lower()}"] = sum(
                1 for n, s in named if n == name and s == status)
    return counts


def _screen(entry, base, spec, env, fps, geometry_key, quick, limit, lf,
            placement_profile=None):
    placement_profile = _resolve_profile(placement_profile)
    reasons = Counter()
    counts = dict(sampled=0, lf_pass=0, panel_pass=0, pairs=0)
    row = dict(driver_id=entry.driver_id, counts=counts, reasons=reasons, representative=None,
               boxes=[], crossovers=[], grid={}, missing=list(entry.missing_geometry_fields))
    g = entry.driver.geometry_mm
    if not g or drivers.load_driver_geometry(base / "driver_geometry" / entry.geometry_file).driver_id != entry.driver_id:
        reasons["missing or mismatched geometry identity"] += 1
        return row
    if (not g.frame_od_mm or not g.depth_mm or
            (g.frame_od_mm, g.depth_mm) != (entry.cone.frame_od_mm, entry.cone.depth_mm)
            or (entry.cone.cutout_mm is not None and g.cutout_mm != entry.cone.cutout_mm)):
        reasons["T/S and geometry dimensions disagree"] += 1
        return row
    xs = row["crossovers"] = _xo(fps, entry.cone, spec.dsp.xo_hz_range, reasons)
    if entry.driver_id not in lf:
        lf[entry.driver_id] = _enclosures(entry, spec, quick, limit)
    row["grid"], boxes, lf_cache = lf[entry.driver_id]
    counts["sampled"] = len(boxes)
    if not boxes:
        reasons["empty enclosure sample"] += 1
    for box, result in boxes:
        if result["lf"]["f3_hz"] is None:
            reasons["F3 unavailable on sampled LF band"] += 1
            continue
        if not result["feasible"] or result["skips"]:
            reasons.update(result["reasons"] + result["skips"])
            continue
        counts["lf_pass"] += 1
        try:
            pose = panel_pose(env, entry.driver, box, spec.assembly,
                              profile=placement_profile)
        except C.DataQualityError as exc:
            reasons[str(exc)] += 1
            continue
        key = (box.net_volume_l, box.requested_tuning_hz, box.port_throat_area_cm2)
        if key not in lf_cache:
            lf_cache[key] = _per_volt(entry.cone, box)
        # Freestanding: every sampled variant (above-top control, forward
        # below-top, cone-overlap) is a selectable/rankable candidate
        # assembly in its own right, not a diagnostic illustration.
        if placement_profile == "freestanding" and pose.get("variants"):
            row.setdefault("pose_variants", [v["name"] for v in pose["variants"]])
            candidate_poses = []
            for variant in pose["variants"]:
                vpose = {k: v for k, v in pose.items() if k != "variants"}
                vpose.update({
                    "variant_name": variant["name"],
                    "horn_y_mm": variant["horn_y_mm"],
                    "horn_z_mm": variant["horn_z_mm"],
                    "mouth_z_mm": variant["mouth_z_mm"],
                    "status": variant["status"],
                    "qualification": variant.get("qualification",
                                                  vpose.get("qualification")),
                    "vertical_spacing_mm": abs(variant["horn_y_mm"]
                                               - pose["woofer_y_mm"]),
                    "origin_distance_mm": math.hypot(
                        variant["horn_y_mm"] - pose["woofer_y_mm"],
                        variant["horn_z_mm"]),
                })
                candidate_poses.append(vpose)
        else:
            candidate_poses = [pose]
        for candidate_pose in candidate_poses:
            resolved = dict(box=asdict(box), pose=candidate_pose,
                            f3_hz=result["lf"]["f3_hz"],
                            per_volt=lf_cache[key],
                            aes_probe_fits=result["port_velocity_fits"])
            resolved["assembly_sha256"] = identity.digest(_plain(
                ["preview.pose.v1", geometry_key, entry.driver_id,
                 {k: v for k, v in resolved["box"].items() if k != "fits"},
                 candidate_pose]))
            row["boxes"].append(resolved)
    counts["panel_pass"] = len(row["boxes"])
    if placement_profile == "freestanding":
        # Freestanding: the legacy flush depth counter has no meaning and must not be
        # republished as a pose-status tally; report the pose and variant statuses.
        counts.update(_pose_counts(row["boxes"]))
    else:
        counts["within_depth_policy"] = sum(b["pose"]["within_frontier_depth"] for b in row["boxes"])
    # Mechanically failed (FAIL) variants are retained above for research but
    # can never become an eligible representative; UNPROVEN variants remain
    # eligible with their explicit qualification.  Cone-shadow overlap is a
    # diagnostic and plays no part in eligibility.
    eligible = [b for b in row["boxes"] if b["pose"].get("status") != "FAIL"]
    counts["eligible"] = len(eligible)
    counts["pairs"] = len(xs) * len(eligible)
    if counts["pairs"]:
        def order(r):
            b = r["box"]
            depth_key = (0 if placement_profile == "freestanding"
                         else not r["pose"]["within_frontier_depth"])
            return (depth_key, r["pose"]["vertical_spacing_mm"], r["f3_hz"],
                    b["external_width_mm"] * b["external_depth_mm"], r["assembly_sha256"])
        best = min(eligible, key=order)
        xo = min(xs, key=lambda x: (not x["good_match"], max(x["h_db2"], x["v_db2"]), x["hz"]))
        row["representative"] = dict(best, xo=xo)
    return row


def preview(root, body, *, quick=True, limit=64, placement_profile=None):
    """Factorized product of all supported XO samples and retained poses per driver.

    New requests default to ``freestanding``; pass ``legacy_flush`` explicitly
    only for controls/historical replay.
    """
    return _preview(root, body, quick=quick, limit=limit, enclosure_cache={},
                    placement_profile=_resolve_profile(placement_profile, body))


def _preview(root, body, *, quick, limit, enclosure_cache,
             placement_profile=None):
    placement_profile = _resolve_profile(placement_profile, body)
    start = time.monotonic()
    if not isinstance(body, dict) or not {"run", "design", "spec"} <= body.keys() or (
            body.keys() - {"run", "design", "asset_id", "spec", "drivers",
                           "placement_profile"}):
        raise ValueError("Expected run, design, spec and optional asset_id, drivers "
                         "and placement_profile")
    if not isinstance(body["spec"], dict) or type(limit) is not int or not 1 <= limit <= (256 if quick else 2205):
        raise ValueError("Invalid spec or sample budget")
    spec = C.parse_system_spec_dict(body["spec"])
    if spec.mode != "fixed_horn" or spec.fidelity != "screen_only":
        raise ValueError("Requires fixed_horn and screen_only")
    base = Path(root) / "examples/systems"
    asset = identity.exact_asset(Path(root) / "runs", body["run"], body["design"], body.get("asset_id"))
    if spec.horn.asset_id not in ("SELECT_FROM_REAL_INVENTORY", asset.asset_id):
        raise ValueError("Spec and observation asset IDs disagree")
    source = identity.observation_digest(asset)
    catalog = _catalog_snapshot(base, body.get("drivers"))
    recipe = _recipe()
    key = identity.digest(_plain(["fixed-preview-v1", recipe, source, asdict(spec), catalog, quick, limit]
                                 + ([] if placement_profile == "legacy_flush"
                                    else [placement_profile])))
    mesh = hashlib.sha256(Path(asset.mesh_path).read_bytes()).hexdigest() if asset.mesh_path else None
    scope = identity.digest(_plain([catalog, asdict(spec.cabinet), spec.target.low_freq_f3_hz_max,
                                    quick, limit]))
    lf = enclosure_cache.setdefault(scope, {})
    env = W.derive_horn_envelope(asset, search_root=Path(asset.response_path))
    fps = _support(asset, spec)
    loaded = W.load_driver_catalog(list(catalog), ts_dir=base / "driver_ts",
                                   geometry_dir=base / "driver_geometry")
    rows = [dict(driver_id=r["driver_id"], counts={}, reasons={r["reason"]: 1},
                 representative=None) for r in loaded.rejected]
    for entry in loaded.entries:
        if time.monotonic() - start > (60 if quick else 900):
            raise ValueError("CPU preview budget reached. Reduce the driver sample.")
        hashes = catalog[entry.driver_id]
        if (entry.ts_sha256 != hashes.get("driver_ts") or
                entry.geometry_sha256 != hashes.get("driver_geometry")):
            raise ValueError("Catalog changed during load")
        rows.append(_screen(entry, base, spec, env, fps, [mesh, hashes], quick, limit, lf,
                            placement_profile=placement_profile))
    if (source != identity.observation_digest(asset) or recipe != _recipe() or
            catalog != _catalog_snapshot(base, body.get("drivers"))):
        raise ValueError("Preview inputs changed during evaluation")
    return _plain(dict(asset_id=asset.asset_id, run=body["run"], design=asset.design_hash,
                       quality=asset.quality, brief_id=asset.geometry.brief_id, target=asdict(spec.target),
                       request_sha256=key, observation_sha256=source, catalog=catalog, quick=quick,
                       placement_profile=placement_profile,
                       placement_policy_id=_PLACEMENT_POLICY_IDS[placement_profile],
                       mesh_sha256=mesh, family=asset.geometry.family, recipe_sha256=recipe,
                       support={p: dict(fp.summary(), angles_deg=fp.angles_deg.tolist())
                                for p, fp in fps.items()},
                       warnings=_warnings_for(placement_profile),
                       drivers=sorted(rows, key=lambda r: r["driver_id"])))


def frontier_for_preview(root, body, driver_id, *, limit=64,
                         placement_profile=None):
    """Inspect one illustrative pose. Never carry the broad-phase badge forward.

    With a real surface the representative pose is also re-evaluated through
    ``panel_pose`` (the wired preview path) and every returned pose carries the
    independent ``surface_predicates`` body, so a pose evaluated on a surface has
    its own per-predicate PASS/FAIL and a pose without one stays UNPROVEN.
    """
    from ..mesh.build import read_msh_summary
    from .boundarylab.collision import surface_from_arrays
    from .placement.preview import inspect_frontier
    from .speaker_solve import check_closed, mirror_quarter

    placement_profile = _resolve_profile(placement_profile, body)
    result = preview(root, body, limit=limit, placement_profile=placement_profile)
    row = next((r for r in result["drivers"] if r["driver_id"] == driver_id), None)
    if not row or not row["representative"]:
        raise ValueError("no representative for this driver")
    rep = row["representative"]
    spec = C.parse_system_spec_dict(body["spec"])
    asset = identity.exact_asset(Path(root) / "runs", body["run"], body["design"], result["asset_id"])
    base = Path(root) / "examples/systems"
    entry, = W.load_driver_catalog([driver_id], ts_dir=base / "driver_ts",
                                   geometry_dir=base / "driver_geometry").entries
    if (entry.ts_sha256 != result["catalog"][driver_id]["driver_ts"] or
            entry.geometry_sha256 != result["catalog"][driver_id]["driver_geometry"]):
        raise ValueError("driver inputs changed before frontier")
    if placement_profile == "freestanding" and (
            not asset.mesh_path or not Path(asset.mesh_path).is_file()):
        # Missing mesh is UNPROVEN, not a physical failure (owner 2026-12-14).
        return _plain(dict(request_sha256=result["request_sha256"], driver_id=driver_id,
                           placement_profile="freestanding",
                           unresolved=["support", "port exit", "compression driver",
                                       "motion", "horn mesh missing"],
                           diagnostic={"status": "UNPROVEN",
                                       "reason": "stored horn mesh missing; "
                                                 "exact clearance cannot be proven",
                                       "fixed": None,
                                       "frontier": [],
                                       "variants": rep["pose"].get("variants", [])}))
    _, p, t = read_msh_summary(Path(asset.mesh_path), return_arrays=True)
    if np.all(p[:, :2] >= -1e-9):
        p, t, _ = mirror_quarter(p, t, np.zeros(len(t), dtype=int))
    check_closed(p, t, "preview horn")
    surface = surface_from_arrays(p, t, label=asset.design_hash)
    policy = None
    if placement_profile == "freestanding":
        from .placement.preview import freestanding_policy_for
        policy = freestanding_policy_for(spec.assembly,
                                         float(rep["box"]["external_height_mm"]))
    report = inspect_frontier(surface, result["mesh_sha256"], asset.design_hash,
                              entry.driver, C.BoxPoint(**rep["box"]), rep["pose"],
                              spec.assembly, policy=policy)
    if identity.observation_digest(asset) != result["observation_sha256"]:
        raise ValueError("source changed before frontier completed")
    # Same pose, same policy, through the wired preview path: with a real surface
    # panel_pose now returns independent per-predicate statuses instead of a bare
    # UNPROVEN badge.  Without a surface this stays the envelope screen.
    env = W.derive_horn_envelope(asset, search_root=Path(asset.response_path))
    posed = panel_pose(env, entry.driver, C.BoxPoint(**rep["box"]), spec.assembly,
                       profile=placement_profile,
                       surface=(surface if placement_profile == "freestanding" else None),
                       mesh_sha256=result["mesh_sha256"], design_hash=asset.design_hash)
    return _plain(dict(request_sha256=result["request_sha256"], driver_id=driver_id,
                       placement_profile=placement_profile,
                       placement_policy_id=_PLACEMENT_POLICY_IDS[placement_profile],
                       unresolved=["support", "port exit", "compression driver", "motion"],
                       diagnostic=report, posed=posed))


def predicate_run(root, body, *, limit=8, placement_profile=None):
    """Per-predicate status counts for one run/design (deep, CPU only, bounded).

    For each explicitly selected driver the representative pose is evaluated by the
    frontier inspector and again through ``panel_pose`` on the stored surface.  The
    counts are reported per independent predicate -- collision, clearance,
    excursion, support, structural_stability, keepouts -- so a single merged badge
    can never hide which predicate is unproven.  Nothing is solved, meshed or
    written; ``unresolved`` names the solids that are absent (UNPROVEN, never PASS).
    """
    profile = _resolve_profile(placement_profile, body)
    if profile != "freestanding":
        raise ValueError("per-predicate surface counts need the freestanding profile")
    drivers = list(body.get("drivers") or ())
    if not drivers:
        raise ValueError("select 1-19 drivers with --drivers for the predicate report")
    rows = []
    for driver_id in drivers:
        deep = frontier_for_preview(root, body, driver_id, limit=limit,
                                    placement_profile=profile)
        diagnostic = deep.get("diagnostic") or {}
        bodies = []
        for row in [diagnostic.get("fixed")] + list(diagnostic.get("frontier") or ()):
            if row and row.get("surface_predicates"):
                bodies.append(row["surface_predicates"])
        posed = deep.get("posed") or {}
        if posed.get("surface_predicates"):
            bodies.append(posed["surface_predicates"])
        for variant in posed.get("variants") or ():
            if variant.get("surface_predicates"):
                bodies.append(variant["surface_predicates"])
        counts = Counter()
        for item in bodies:
            for name, status in item["statuses"].items():
                counts[f"{name}_{status.lower()}"] += 1
        rows.append(dict(driver_id=driver_id, poses_evaluated=len(bodies),
                         counts=dict(sorted(counts.items())),
                         unresolved=sorted({solid for item in bodies
                                            for solid in item["unresolved_solids"]}),
                         status=(posed.get("surface_predicates") or {}).get("status")))
    return dict(kind="surface_predicate_report_v1", run=body["run"], design=body["design"],
                placement_profile=profile, limit=int(limit),
                predicates=list(SURFACE_PREDICATES), drivers=rows)


def exact_row(root, body):
    """Resolve a deep link without inserting an observation into the manual inventory."""
    if not isinstance(body, dict) or set(body) != {"run", "design"}:
        raise ValueError("Expected exact run and design")
    a = identity.exact_asset(Path(root) / "runs", body["run"], body["design"])
    return dict(asset_id=a.asset_id, design_hash=a.design_hash, runs=[body["run"]],
                name=a.geometry.brief_id or a.geometry.family or a.design_hash,
                brief_id=a.geometry.brief_id, quality=a.quality, preview_only=True,
                full_domain_mesh=False, band_hz=[a.freqs_hz[0], a.freqs_hz[-1]])


def web_preview(root, body):
    if not _SLOT.acquire(blocking=False):
        raise ValueError("CPU preview busy. Retry after it finishes.")
    try:
        result = preview(root, body)
        for row in result["drivers"]:
            row.pop("boxes", None)
        return result
    finally:
        _SLOT.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True)
    parser.add_argument("--design", required=True)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--drivers", nargs="+")
    parser.add_argument("--deep", action="store_true")
    parser.add_argument("--limit", type=int, default=64)
    parser.add_argument("--placement-profile", choices=_PLACEMENT_PROFILES,
                        default=None,
                        help="freestanding (owner amendment 2026-12-14, default for "
                             "new requests) or legacy_flush (explicit historical "
                             "control/replay only)")
    parser.add_argument("--predicates", action="store_true",
                        help="deep CPU-only per-predicate surface status counts "
                             "(implies reading the stored horn mesh)")
    parser.add_argument("--scaling", action="store_true",
                        help="append the bounded front-scaling table to --predicates")
    args = parser.parse_args()
    body = dict(run=args.run, design=args.design, spec=yaml.safe_load(args.spec.read_text(encoding="utf8")))
    if args.drivers:
        body["drivers"] = args.drivers
    if args.predicates:
        report = predicate_run(W.REPO_ROOT, body, limit=args.limit,
                               placement_profile=args.placement_profile)
        if args.scaling:
            from .portfolio import front_scaling_table
            report["scaling"] = front_scaling_table()
        print(json.dumps(report, allow_nan=False))
        return
    print(json.dumps(preview(W.REPO_ROOT, body, quick=not args.deep, limit=args.limit,
                             placement_profile=args.placement_profile), allow_nan=False))


if __name__ == "__main__":
    main()
