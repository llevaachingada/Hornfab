"""Track B (plan 05 sec. 2): emit continuous signed-a0 R-OSSE screen configs keyed by REALISED geometry. CPU only.

Construction = directional-sculpt v2 kernel via the registered canonical-route family `directional_parent_v1`
(no new generator code, historical digests untouched). Per meridian (psi 0 = H; a0 is a HALF-angle, KH-020):

    a0(psi) = anchors(psi) - A_pinch * |cos psi|^n          anchors = [8, 8, 8, 8, 8 + dV]  (cos-series, 5 anchors)

* the H constriction is native to the profile law and develops into the rolled mouth (no parent to rejoin;
  vocabulary `native_continuous_constriction`, `signed_start_angle_a0`);
* `dV` is the signed opposite-plane opening (sign test 2026-12-01: slowing V near the throat widens all planes
  4-10.7 kHz, narrows V/D >= 11.6 kHz);
* area mode `free` uses the commanded dV; `coordinated` solves dV so the section area AT THE WAIST equals the
  unpinched body's area there (x `--area-min`): an area-preserving constriction (scalar; a per-z law needs a kernel term);
* the physical interface layer is the kernel `entry` C2 match (36 mm, theta_d, length L_i).

Search/report coordinate is realised w_min/d (constant-z, interpolated per meridian on a common z grid), never
commanded A_pinch. Geometry descriptors are written next to each config.

    .venv\\Scripts\\python.exe tools/geometry/trackb_configs.py --name tb1_m70 --wd 0.70 --out examples/typologies/hf16k_trackb_2026-12-01
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hornlab_search.design.generators import _directional_sculpt_v2 as K  # noqa: E402
from hornlab_search.design.generators import _directional_sculpt_v4 as V4  # noqa: E402
from hornlab_search.design.generators import directional_parent_family as F  # noqa: E402
from hornlab_search.design.generators import directional_parent_v4_family as F4  # noqa: E402

TEMPLATE = ROOT / "examples/typologies/hf16k_entry_2026-12-01/hf16k_entry__v04w_vm6__s0.yaml"
EXCEPTION = ("owner/senior 2026-12-01: HF16K preferred envelope 400x340x300 (W x H x D), size5 soft cost kept, "
             "hard ceiling 1.10x; owner-directed 80x50 H-priority HF16K diagnostic brief")
R0 = 18.0
ZG = np.linspace(0.0, 150.0, 601)


def body(args) -> dict:
    aH, aV = args.a_h, args.a_v
    fall = (1.0, 0.8, 0.46, 0.17, 0.0)
    c0 = args.a0c
    a0 = {"anchors": [c0, c0, c0, c0, c0 + args.dv]}
    return {"r0": R0, "wall_thickness_mm": 3.0, "n_phi": 49, "n_core": 140, "n_ret": 40, "station_gamma": 1.35,
            "join_deg": 72.0, "entry": {"length_mm": args.li, "angle_deg": args.theta_d},
            "return": {"rho_mm": args.rho, "end_deg": 200.0, "blend_mm": 12.0},
            "laws": {"R": {"superellipse": {"a": args.ra, "b": args.rb, "n": 2.0}},
                     "a": {"anchors": [round(aV + (aH - aV) * f, 4) for f in fall]},
                     "a0": a0, "k": args.k, "q": args.q, "r": 0.25, "m": 0.82, "b": 0.29}}


def with_pinch(spec, amp, pw, dv=None):
    s = copy.deepcopy(spec)
    if dv is not None:
        s["laws"]["a0"]["anchors"][-1] = s["laws"]["a0"]["anchors"][0] + dv
    if amp > 0:
        s["laws"]["a0"]["pinch"] = {"amp": float(amp), "pow": float(pw), "axis": "h"}
    else:
        s["laws"]["a0"].pop("pinch", None)
    return s


def sections(spec, n_phi=25):
    """Constant-z sections: each meridian's dense forward wall interpolated onto the common z grid."""
    psis = np.linspace(0.0, 0.5 * math.pi, n_phi)
    R = []
    for psi in psis:
        p = K.row_params(spec["laws"], float(psi), R0)
        z, r, _ = K.forward_row(p, spec["join_deg"], spec.get("entry"), spec.get("slot"), float(psi))
        R.append(np.interp(ZG, z, r, right=np.nan))
    return psis, np.array(R)


def realised(spec) -> dict:
    ZG0 = ZG
    psis, R = sections(spec) if "downstream" not in spec else _sections_v4(spec)
    return _descriptors(psis, R)


def _sections_v4(spec, n_phi=None):
    """Constant-z sections of the v4 rows (downstream window included), on the same z grid as v2 sections."""
    rows, psis, info, _ = V4.build_rows(spec, R0)
    Z = []
    for z, r in rows:
        Z.append(np.interp(ZG, z, r, right=np.nan))
    return psis, np.array(Z)


def _descriptors(psis, R) -> dict:
    rh, rv = R[0], R[-1]
    i = int(np.nanargmin(rh))
    area = 4 * 0.5 * np.trapezoid(R ** 2, psis, axis=0)
    ok = np.isfinite(area)
    a0 = math.pi * R0 ** 2
    j45 = len(psis) // 2
    narrow = ZG[(rh <= 1.10 * R0) & np.isfinite(rh)]
    return {"_area": area, "_iw": i,
            "passage_len_mm_w_le_1p1d": float(narrow.max() - narrow.min()) if narrow.size else 0.0,
            "w_min_over_d": float(rh[i] / R0), "z_wmin_mm": float(ZG[i]), "z_wmin_over_d": float(ZG[i] / (2 * R0)),
            "v_at_waist_mm": float(2 * rv[i]), "aspect_v_over_h_at_waist": float(rv[i] / rh[i]),
            "r45_at_waist_mm": float(R[j45, i]),
            "diag_excess_at_waist_mm": float(R[j45, i] - max(rh[i], rv[i])),
            "A_min_over_A0": float(np.nanmin(area[ok]) / a0), "z_Amin_mm": float(ZG[ok][int(np.nanargmin(area[ok]))]),
            "area_monotone": bool(np.all(np.diff(area[ok]) >= -1e-6)),
            "recovery_z_mm": (lambda w: None if w.size == 0 else float(ZG[w[0]]))(np.where((ZG > ZG[i]) & (rh >= R0))[0])}


def bisect(f, lo, hi, target, it=40):
    """f increasing or decreasing; find x in [lo, hi] with f(x) = target."""
    flo = f(lo)
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        fm = f(mid)
        if (fm - target) * (flo - target) > 0:
            lo, flo = mid, fm
        else:
            hi = mid
    return 0.5 * (lo + hi)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--wd", type=float, default=1.0, help="target realised w_min/d (1.0 = no pinch)")
    ap.add_argument("--pow", type=float, default=4.0)
    ap.add_argument("--dv", type=float, default=0.0, help="signed V start-angle change (deg); free mode")
    ap.add_argument("--area", choices=("free", "coordinated"), default="free")
    ap.add_argument("--dv-max", type=float, default=15.0, help="coordinated: largest V opening (deg) searched")
    ap.add_argument("--area-min", type=float, default=1.0, help="coordinated: A(z_w) / A_unpinched(z_w) target")
    ap.add_argument("--li", type=float, default=6.0)
    ap.add_argument("--theta-d", type=float, default=2.0)
    ap.add_argument("--a-h", type=float, default=40.0)
    ap.add_argument("--a-v", type=float, default=25.0)
    ap.add_argument("--k", type=float, default=2.5)
    ap.add_argument("--q", type=float, default=3.0)
    ap.add_argument("--ra", type=float, default=200.0)
    ap.add_argument("--rb", type=float, default=155.0)
    ap.add_argument("--rho", type=float, default=30.0)
    ap.add_argument("--alpha", action="store_true", help="also write the Psi01 bracket arm (source_profile_alpha 1)")
    ap.add_argument("--a0c", type=float, default=8.0, help="native start half-angle (deg) at every anchor before pinch/dV")
    ap.add_argument("--cap", type=float, default=None, help="explicit source cap radius mm (holds the source fixed; Track D F1)")
    ap.add_argument("--family", default="trackb", help="name prefix: trackb | trackD")
    ap.add_argument("--slot-h", type=float, default=0.0, help="Track C: H flare-onset delay depth (mm, kernel slot)")
    ap.add_argument("--slot-v", type=float, default=0.0)
    ap.add_argument("--slot-rec", type=float, default=60.0, help="slot recovery length (mm)")
    ap.add_argument("--purpose", default="")
    ap.add_argument("--kernel", choices=("v1", "v4"), default="v1",
                    help="v4 = new versioned kernel with a downstream V/area window and diagonal policies")
    ap.add_argument("--diag-policy", choices=("d1_45", "v_protect_675", "physical_only"), default="d1_45")
    ap.add_argument("--dv-down", type=float, default=0.0, help="v4: downstream V opening (mm)")
    ap.add_argument("--down-z", type=float, default=None, help="v4: downstream window centre (mm)")
    ap.add_argument("--down-width", type=float, default=40.0, help="v4: downstream window width (mm)")
    ap.add_argument("--down-pow", type=float, default=2.0, help="v4: angular split exponent")
    ap.add_argument("--cv", type=float, default=0.0, help="v4: area compensation 0=free, 1=full")
    ap.add_argument("--h-down", type=float, default=0.0,
                    help="v4: explicit downstream H amplitude (mm, normally negative = diagonal contraction)")
    a = ap.parse_args(argv)

    base = body(a)
    if a.slot_h > 0 or a.slot_v > 0:
        base["slot"] = {"depth_h_mm": a.slot_h, "depth_v_mm": a.slot_v, "recover_mm": a.slot_rec, "pow": 2.0, "k": 1.0}
    amp = 0.0
    if a.wd < 0.999:
        amp = bisect(lambda x: realised(with_pinch(base, x, a.pow))["w_min_over_d"], 0.0, 48.0, a.wd)
    dv = a.dv
    coord_achieved = None
    if a.area == "coordinated":
        # area-preserving constriction: V solved so A(z_waist) equals the UNPINCHED body's A at that z (x area_min)
        r0d = realised(with_pinch(base, amp, a.pow, dv))
        iw = r0d["_iw"]
        a_ref = realised(with_pinch(base, 0.0, a.pow, 0.0))["_area"][iw] * a.area_min
        f = lambda d: realised(with_pinch(base, amp, a.pow, d))["_area"][iw] / a_ref  # noqa: E731
        dv = a.dv_max if f(a.dv_max) < 1.0 else bisect(f, -15.0, a.dv_max, 1.0)   # legal V range only (owner D-1)
        coord_achieved = f(dv)
    spec = with_pinch(base, amp, a.pow, dv)
    kernel_v4 = a.kernel == "v4"
    comp = None
    if kernel_v4:
        if a.down_z is None:
            raise SystemExit("--kernel v4 needs --down-z (the downstream window centre in mm)")
        spec["diagonal_policy"] = a.diag_policy
        spec["downstream"] = {"v_amp_mm": float(a.dv_down), "h_amp_mm": float(a.h_down),
                              "z_centre_mm": float(a.down_z),
                              "width_mm": float(a.down_width), "pow": float(a.down_pow), "cv": float(a.cv)}
        if a.h_down != 0.0 and a.cv > 0.0:
            raise SystemExit("--h-down and --cv are exclusive: cv solves h_amp")
        if a.dv_down < 0.0:
            raise SystemExit("--dv-down must be >= 0 (use --h-down for a contraction)")
        if a.dv_down == 0.0 and a.h_down == 0.0:
            raise SystemExit("--kernel v4 needs --dv-down > 0 or --h-down != 0")
        if a.dv_down <= 0.0 and a.cv > 0.0:
            raise SystemExit("area compensation needs --dv-down > 0")
        if a.cv > 0.0:
            h, audit = V4.solve_h_amp(copy.deepcopy(spec), R0)
            spec["downstream"]["h_amp_mm"] = h
            comp = V4.verify_compensation(copy.deepcopy(spec), R0)
            comp.update({"h_amp_mm": h, "cv": a.cv, "roots": audit["roots"], "bracket": audit["bracket"]})
            if not comp["ok"]:
                raise SystemExit(f"area compensation did not verify: {comp}")
    desc = realised(spec)
    desc.pop("_area"), desc.pop("_iw")
    desc["area_at_waist_over_unpinched"] = coord_achieved
    if kernel_v4:
        desc.update(diagonal_policy=a.diag_policy, downstream=dict(spec["downstream"]),
                    area_compensation=comp)

    T = yaml.safe_load(TEMPLATE.read_text(encoding="utf-8"))
    T["brief"]["envelope"]["max_depth_mm"] = 300.0
    T["brief"]["driver"]["exit_angle_deg"] = a.theta_d
    if a.cap is not None:
        T["brief"]["source"]["cap"] = float(a.cap)
    T["bounds"], T["seed_params"] = {}, {}
    T["generator"] = {"name": "grid", "seed_policy": "explicit", "span": "quarter", "wall_thickness_mm": 3.0,
                      "size_policy": "report_only",
                      "rows": {"type": F4.KIND if kernel_v4 else F.KIND, "parent_spec": spec, "parent_id": a.name}}
    block = {k: v for k, v in T["generator"].items() if k not in ("seed_policy",)}
    fam = F4 if kernel_v4 else F
    meta = fam.resolve_grid(fam.design_params(block, {}, T["brief"])["grid"], T["brief"])["meta"]
    desc.update(A_pinch_deg=round(amp, 4), pow=a.pow, dV_deg=round(dv, 4), area_mode=a.area, L_i_mm=a.li,
                theta_d_deg=a.theta_d, mouth_w_mm=meta["mouth_w_mm"], mouth_h_mm=meta["mouth_h_mm"],
                depth_mm=meta["x_span_mm"], min_self_approach_mm=meta["min_self_approach_mm"],
                envelope_violations=meta["envelope_violations"], kernel=a.kernel,
                commanded_w_min_over_d=a.wd)
    a.out.mkdir(parents=True, exist_ok=True)
    arms = [("s0", None)] + ([("alpha_p1", 1.0)] if a.alpha else [])
    for arm, alpha in arms:
        c = copy.deepcopy(T)
        c["name"] = f"hf16k_{a.family}__{a.name}__{arm}"
        c["description"] = (f"HF16K Track B DIAGNOSTIC (not a score identity; J not comparable across tracks): native "
                            f"continuous signed-a0 R-OSSE, rx_inspired_continuous_v1 (RX-inspired, not RX/BLD). "
                            f"a0(psi)=anchors[{a.a0c:g}x4,{a.a0c + dv:.3f}] - {amp:.3f}|cos psi|^{a.pow:g} (psi 0 = H, half-angle); "
                            f"realised w_min/d {desc['w_min_over_d']:.3f} at z {desc['z_wmin_mm']:.1f} mm; area {a.area} "
                            f"(A_min/A0 {desc['A_min_over_A0']:.3f}); entry 36 mm / {a.theta_d:g} deg / {a.li:g} mm; source cap {a.cap or 'auto'}. "
                            + (f"v4 downstream: V +{a.dv_down:g} mm at z {a.down_z:g} +/- {a.down_width / 2:g} mm, "
                               f"cv {a.cv:g}, diagonal policy {a.diag_policy}. " if kernel_v4 else "")
                            + f"{'Psi01 bracket alpha +1.' if alpha else 'Piston source.'} {a.purpose}")
        if alpha:
            c["solve"]["source_profile_alpha"] = alpha
        else:
            c["solve"].pop("source_profile_alpha", None)
        (a.out / f"{c['name']}.yaml").write_text(yaml.safe_dump(c, sort_keys=False, width=110), encoding="utf-8")
    (a.out / f"{a.name}.geometry.json").write_text(json.dumps(desc, indent=1), encoding="utf-8")
    print(a.name, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in desc.items()}))


if __name__ == "__main__":
    main()
