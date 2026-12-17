"""Matched-source validation of the 10in_28L cabinet-only reference against installed cases.

Compares, on identical native 51-frequency / 73-angle / 2048-balloon grids and the same frame
origin, the independent cabinet-only cone channel (tag 3) and standalone horn against the installed
X04 cases (control nominal, p80, p120), then compares the approximate total preview with the
installed total at identical DSP points.  Source conventions are matched before comparison:
solver-native exp(-iwt) unit axial acceleration is converted once to canonical exp(+jwt) Pa per
1 m/s (the same seam as horn_import/component_assembly).  No ranking or gated pass claim is made:
the standalone horn grid shares only one native frequency with the 51-point installed grid, so
native frequency support is unqualified and interpolation is labelled approximate.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
CABINET_MANIFEST = (REPO / "system_runs" / "component_artifacts"
                    / "cabinet_10in_28L_reference.json")
CASES = {
    "control_nominal": (REPO / "system_runs" / "campaign_home_2026-12-11_epw8" / "cases"
                        / "40a696512195__10in_28L__control_nominal" / "case"),
    "spacing220_p80": (REPO / "system_runs" / "campaign_home_2026-12-11_epw8" / "cases"
                       / "40a696512195__10in_28L__spacing220_p80" / "case"),
    "spacing220_p120": (REPO / "system_runs" / "campaign_home_2026-12-11_epw8" / "cases"
                        / "40a696512195__10in_28L__spacing220_p120" / "case"),
}
POINTS = [
    {"xo_hz": 900.0, "slope": "LR8", "delay_channel": "woofer", "delay_ms": 0.0,
     "horn_gain_db": 0.0, "woofer_polarity": 1, "woofer_peq": []},
    {"xo_hz": 900.0, "slope": "LR4", "delay_channel": "woofer", "delay_ms": 0.0,
     "horn_gain_db": 0.0, "woofer_polarity": 1, "woofer_peq": []},
    {"xo_hz": 1000.0, "slope": "LR4", "delay_channel": "woofer", "delay_ms": 0.0,
     "horn_gain_db": 0.0, "woofer_polarity": -1, "woofer_peq": []},
]


def _rel(a: np.ndarray, b: np.ndarray) -> dict:
    a = np.asarray(a, dtype=np.complex128)
    b = np.asarray(b, dtype=np.complex128)
    if a.shape != b.shape:
        raise ValueError(f"shape mismatch {a.shape} vs {b.shape}")
    den = float(np.linalg.norm(b))
    diff = a - b
    rel = float(np.linalg.norm(diff) / den) if den else None
    max_abs = float(np.max(np.abs(diff))) if diff.size else 0.0
    return {"relative_rms": rel, "max_abs": max_abs,
            "max_abs_over_max_ref": (float(np.max(np.abs(diff)) / np.max(np.abs(b)))
                                     if b.size and np.max(np.abs(b)) > 0 else None)}


def _case_arrays(case_dir: Path) -> dict:
    from hornlab_search.system import speaker_score as ss

    case, data, _ = ss._load_case(case_dir)
    z = np.load(case_dir / "fields.npz")
    pressure = np.asarray(z["pressure"])
    tags = [int(t) for t in np.asarray(z["channel_tags"]).ravel()]
    return {
        "case": case, "freqs": np.asarray(z["freqs_hz"], dtype=float),
        "angles": np.asarray(z["angles_deg"], dtype=float),
        "tags": tags, "pressure": pressure,
        "balloon_dirs": np.asarray(z["balloon_dirs"], dtype=float),
        "balloon_pressure": np.asarray(z["balloon_pressure"]),
    }


def _installed_velocity_channels(case_dir: Path) -> dict:
    """Installed channels converted once from native exp(-iwt) acceleration to canonical velocity."""
    from hornlab_search.compare.hornfab_side import accel_to_canonical

    raw = _case_arrays(case_dir)
    f = raw["freqs"]
    out = {}
    for tag in (2, 3, 4):
        if tag not in raw["tags"]:
            continue
        idx = raw["tags"].index(tag)
        h = accel_to_canonical(raw["pressure"][:, idx, 0, :], f)
        v = accel_to_canonical(raw["pressure"][:, idx, 1, :], f)
        ball = accel_to_canonical(raw["balloon_pressure"][:, idx, :], f)
        out[str(tag)] = {"H": h, "V": v, "balloon": ball}
    return out


def _installed_total_velocity(case_dir: Path, point: dict) -> np.ndarray:
    """Installed total in canonical velocity basis at the same relative-at-fc DSP point."""
    from hornlab_search.system import dsp, speaker_score as ss

    raw = _case_arrays(case_dir)
    f = raw["freqs"]
    conv = _installed_velocity_channels(case_dir)
    horn = np.concatenate([conv["2"]["H"], conv["2"]["V"], conv["2"]["balloon"]], axis=1)
    woofer = np.concatenate([conv["3"]["H"], conv["3"]["V"], conv["3"]["balloon"]], axis=1)
    i0 = int(np.argmin(np.abs(raw["angles"])))
    point_obj = __import__("hornlab_search.system.installed_replay",
                           fromlist=["point_from_dict"]).point_from_dict(point)
    bank = dsp.filter_bank(
        __import__("hornlab_search.system.installed_replay",
                   fromlist=["_dsp_point"])._dsp_point(point_obj), f)
    lh, _ = ss._level_at_fc(horn, f, point_obj.xo_hz, i0)
    lw, _ = ss._level_at_fc(woofer, f, point_obj.xo_hz, i0)
    return horn * lh * bank["horn"][:, None] + woofer * lw * bank["woofer"][:, None]


def _preview_total_velocity(case_dir: Path, manifest: Path, point: dict) -> dict:
    from hornlab_search.system import component_assembly as CA

    preview = CA.preview_for_case(
        case_dir, point=point, detail="preview", root=REPO, runs_root=REPO / "runs",
        include_fields=True, artifact_ref=str(manifest))
    if not preview.get("ok"):
        return {"ok": False, "refusal": preview.get("refusal")}
    fields = preview["fields"]
    return {"ok": True, "total": np.asarray(fields["p_total"]),
            "dirs": np.asarray(fields["dirs_xyz"]),
            "freqs": np.asarray(fields["frequencies_hz"]),
            "native_support_qualified": bool((preview.get("frequency") or {}).get(
                "native_support_qualified")),
            "frequency": preview.get("frequency"),
            "metrics": preview.get("metrics"), "gate": preview.get("gate"),
            "warnings": preview.get("warnings"), "scene_digest": preview.get("scene_digest")}


def validate(manifest: Path = CABINET_MANIFEST) -> dict:
    from hornlab_search.system import component_assembly as CA

    manifest = Path(manifest).resolve()
    cabinet = CA.load_component_artifact(manifest, root=REPO, runs_root=REPO / "runs")
    artifact = cabinet["artifact"]
    origin = [float(v) for v in (artifact.get("basis", {}).get("origin_xyz_m") or [0, 0, 0])]
    report = {
        "schema": "hornlab.component_cabinet_validation.v1",
        "cabinet_manifest": str(manifest.relative_to(REPO)),
        "cabinet_component_id": cabinet.get("component_id"),
        "cabinet_identity": artifact.get("cabinet_identity"),
        "frame_origin_m": origin,
        "cases": {},
        "points": POINTS,
        "claims": {
            "installed_pass_badge": False, "ranking_claim": False,
            "native_total_comparison_qualified": False,
            "note": ("the standalone horn response shares one native frequency with the 51-point "
                     "installed grid; total-preview curves use labelled frequency interpolation "
                     "and are diagnostic only"),
        },
        "limitations": [
            "Same-horn pose variants (control/p80/p120) are not independent geometry families; "
            "no generalization or rank-quality claim.",
            "The installed reference includes horn+cabinet mutual scattering; the independent "
            "cabinet field has no horn geometry, so the difference is the missing installation "
            "physics plus mesh/topology difference.",
            "The standalone horn response is a symmetry-reduced quarter mesh (quadrants='1'); "
            "the installed reference uses the expanded full exterior (quadrants='1234').",
            "No measurement validation (error C) is attempted.",
        ],
    }
    # Horn standalone component (exact occurrence binding through the case)
    for name, case_dir in CASES.items():
        case_dir = Path(case_dir)
        row: dict = {"case": str(case_dir.relative_to(REPO))}
        if not (case_dir / "case.json").is_file():
            row["skipped"] = "missing case"
            report["cases"][name] = row
            continue
        rec = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
        row["design_hash"] = rec.get("design_hash")
        row["box"] = rec.get("box")
        row["frame_origin_m"] = rec.get("frame_origin_m")
        row["pose_offset_mm"] = rec.get("pose_offset_mm")
        raw = _case_arrays(case_dir)
        if (not np.allclose(raw["freqs"], cabinet["freqs_hz"])
                or not np.allclose(raw["angles"], cabinet["h_angles_deg"])
                or not np.allclose(raw["balloon_dirs"], cabinet["balloon_dirs"])
                or [float(v) for v in rec.get("frame_origin_m", [])] != origin):
            row["skipped"] = "observation/frequency/frame mismatch with the matched cabinet solve"
            report["cases"][name] = row
            continue
        conv = _installed_velocity_channels(case_dir)
        # Cabinet cone channel (tag 3) vs installed mounted cone channel (tag 3)
        n_h = int(cabinet["h_n"])
        n_v = int(cabinet["v_n"])
        woofer_inst = np.concatenate([conv["3"]["H"], conv["3"]["V"], conv["3"]["balloon"]], axis=1)
        cab_all = cabinet["pressure_pa"]
        f = raw["freqs"]
        front = np.abs(raw["angles"]) <= 90.0
        h_sel = np.where(front)[0]
        v_sel_sep = np.where(front)[0]
        v_sel = n_h + np.where(front)[0]
        bands = {"500_2500": (f >= 500) & (f <= 2500),
                 "700_1200": (f >= 700) & (f <= 1200),
                 "native_all": np.ones(f.size, dtype=bool)}
        ch_rows = {}
        for label, mask in bands.items():
            # H/V front cut comparison and full sphere comparison
            cab_hv = np.concatenate([cab_all[np.ix_(mask, h_sel)],
                                     cab_all[np.ix_(mask, v_sel)]], axis=1)
            inst_hv = np.concatenate([woofer_inst[np.ix_(mask, h_sel)],
                                      woofer_inst[np.ix_(mask, v_sel)]], axis=1)
            cab_ball = cab_all[np.ix_(mask, np.arange(n_h + n_v, cab_all.shape[1]))]
            inst_ball = woofer_inst[np.ix_(mask, np.arange(n_h + n_v, woofer_inst.shape[1]))]
            ch_rows[label] = {
                "n_freqs": int(mask.sum()),
                "woofer_HV": _rel(cab_hv, inst_hv),
                "woofer_sphere": _rel(cab_ball, inst_ball),
            }
        i0 = int(np.argmin(np.abs(raw["angles"])))
        idx900 = int(np.argmin(np.abs(f - 900.0)))
        c900 = complex(cab_all[idx900, i0])
        i900 = complex(woofer_inst[idx900, i0])
        row["woofer_native"] = {
            "bands": ch_rows,
            "on_axis_900": {
                "frequency_hz": float(f[idx900]),
                "isolated_level_pa": abs(c900), "installed_level_pa": abs(i900),
                "level_ratio_db": float(20 * math.log10(abs(i900) / abs(c900))),
                "phase_diff_deg": float(np.degrees(np.angle(i900 / c900))),
            },
        }
        # Horn standalone vs installed horn channel on exact common native frequencies
        horn_comp = CA.prepare_horn_component(case_dir=case_dir, design_hash=rec.get("design_hash"),
                                              root=REPO, runs_root=REPO / "runs")
        common = np.intersect1d(f, horn_comp["freqs_hz"])
        horn_native = {"common_native_frequencies": [float(x) for x in common], "n_common": int(common.size)}
        if common.size:
            # Compare on H/V front directions for those exact frequencies (installed horn tag 2)
            inst_idx = [int(np.argmin(np.abs(f - x))) for x in common]
            h_idx = [int(np.argmin(np.abs(horn_comp["freqs_hz"] - x))) for x in common]
            h_h = horn_comp["pressure_pa"][np.ix_(h_idx, h_sel)]
            h_v = horn_comp["pressure_pa"][np.ix_(h_idx, n_h + v_sel_sep)]
            i_h = conv["2"]["H"][np.ix_(inst_idx, h_sel)]
            i_v = conv["2"]["V"][np.ix_(inst_idx, v_sel_sep)]
            horn_native["HV_front"] = _rel(
                np.concatenate([h_h, h_v], axis=1), np.concatenate([i_h, i_v], axis=1))
        row["horn_native"] = horn_native
        # Total preview vs installed on installed native grid, identical DSP points
        totals = []
        for point in POINTS:
            prev = _preview_total_velocity(case_dir, manifest, point)
            if not prev.get("ok"):
                totals.append({"point": point, "ok": False, "refusal": prev.get("refusal")})
                continue
            inst_total_full = _installed_total_velocity(case_dir, point)
            # The preview evaluates the cabinet's finest grid inside the overlap band
            # (horn native band starts at 250 Hz); every requested frequency is an exact
            # installed/cabinet native sample, so subset the installed total by frequency.
            pfreq = prev["freqs"]
            idx = [int(np.argmin(np.abs(f - v))) for v in pfreq]
            if any(abs(float(f[i]) - float(v)) > 1e-9 * max(1.0, abs(float(v)))
                   for i, v in zip(idx, pfreq)):
                totals.append({"point": point, "ok": False,
                               "reason": "preview requested a non-native installed frequency"})
                continue
            inst_total = inst_total_full[idx]
            if prev["total"].shape != inst_total.shape:
                totals.append({"point": point, "ok": False,
                               "reason": f"shape mismatch {prev['total'].shape} vs {inst_total.shape}"})
                continue
            f = np.asarray(pfreq, dtype=float)
            n_total = prev["total"].shape[1]
            h_sel_all = h_sel
            v_sel_all = v_sel
            ball_sel = np.arange(n_h + n_v, n_total)
            point_bands = {"500_2500": (f >= 500) & (f <= 2500),
                           "700_1200": (f >= 700) & (f <= 1200),
                           "native_all": np.ones(f.size, dtype=bool)}
            band_rows = {}
            for label, mask in point_bands.items():
                band_rows[label] = {
                    "HV_front": _rel(
                        np.concatenate([prev["total"][np.ix_(mask, h_sel_all)],
                                        prev["total"][np.ix_(mask, v_sel_all)], ], axis=1),
                        np.concatenate([inst_total[np.ix_(mask, h_sel_all)],
                                        inst_total[np.ix_(mask, v_sel_all)], ], axis=1)),
                    "sphere": _rel(prev["total"][np.ix_(mask, ball_sel)],
                                   inst_total[np.ix_(mask, ball_sel)]),
                }
            ref_idx = int(np.argmin(np.abs(f - point["xo_hz"])))
            ref_mag = abs(inst_total[ref_idx, i0]) or 1.0
            db_prev = 20 * np.log10(np.maximum(np.abs(prev["total"]), 1e-30) / ref_mag)
            db_inst = 20 * np.log10(np.maximum(np.abs(inst_total), 1e-30) / ref_mag)
            band = (f >= point["xo_hz"] * 2 ** -0.5) & (f <= point["xo_hz"] * 2 ** 0.5)
            on_axis = {
                "max_abs_db": float(np.max(np.abs(db_prev[band, i0] - db_inst[band, i0])))
                if np.any(band) else None,
                "mean_abs_db": float(np.mean(np.abs(db_prev[band, i0] - db_inst[band, i0])))
                if np.any(band) else None,
                "band_native_samples": int(band.sum()),
            }
            sphere_rel = []
            for i in range(f.size):
                d = prev["total"][i, ball_sel] - inst_total[i, ball_sel]
                den = float(np.linalg.norm(inst_total[i, ball_sel]))
                sphere_rel.append(float(np.linalg.norm(d) / den) if den else None)
            totals.append({
                "ok": True, "point": point, "bands": band_rows, "on_axis_band": on_axis,
                "native_support_qualified": prev["native_support_qualified"],
                "metrics": prev["metrics"], "gate": prev["gate"],
                "scene_digest": prev["scene_digest"],
                "warnings": prev["warnings"],
                "series": {
                    "freqs_hz": [float(v) for v in f],
                    "preview_on_axis_db": [float(v) for v in db_prev[:, i0]],
                    "installed_on_axis_db": [float(v) for v in db_inst[:, i0]],
                    "sphere_relative_rms_per_freq": sphere_rel,
                },
            })
        row["total_preview_vs_installed"] = totals
        report["cases"][name] = row
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--manifest", default=str(CABINET_MANIFEST))
    ap.add_argument("--out", default=str(REPO / "docs" / "evidence"
                                         / "component_assembly_2026-12-16"
                                         / "matched_cabinet_validation.json"))
    ap.add_argument("--plot", default=None, help="optional PNG comparison plot path")
    args = ap.parse_args(argv)
    report = validate(Path(args.manifest))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(report, indent=1, default=str) + "\n", encoding="utf-8")
    if args.plot:
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
            for name, row in report["cases"].items():
                totals = row.get("total_preview_vs_installed") or []
                if not totals or not totals[0].get("ok"):
                    continue
                s = totals[0]["series"]
                axes[0].semilogx(s["freqs_hz"], s["preview_on_axis_db"], label=f"{name} preview")
                axes[0].semilogx(s["freqs_hz"], s["installed_on_axis_db"], "--", label=f"{name} installed")
                axes[1].semilogx(s["freqs_hz"], s["sphere_relative_rms_per_freq"], label=name)
            axes[0].set_title("On-axis relative dB (900 Hz LR8, preview vs installed)")
            axes[0].set_xlabel("Hz")
            axes[0].set_ylabel("dB (re on-axis ref)")
            axes[0].grid(True, which="both", alpha=0.3)
            axes[0].legend(fontsize=7)
            axes[1].set_title("Spherical complex relative RMS error per frequency")
            axes[1].set_xlabel("Hz")
            axes[1].set_ylabel("relative RMS")
            axes[1].grid(True, which="both", alpha=0.3)
            axes[1].legend(fontsize=7)
            fig.tight_layout()
            Path(args.plot).parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(args.plot, dpi=140)
            plt.close(fig)
            print(f"plot: {Path(args.plot).resolve()}")
        except Exception as exc:  # noqa: BLE001 - plot is optional evidence
            print(f"plot skipped: {type(exc).__name__}: {exc}")
    print(json.dumps({
        "out": str(Path(args.out).resolve()),
        "cases": {k: {"woofer_500_2500_HV": (v.get("woofer_native") or {}).get("bands", {}).get("500_2500", {}).get("woofer_HV"),
                      "woofer_500_2500_sphere": (v.get("woofer_native") or {}).get("bands", {}).get("500_2500", {}).get("woofer_sphere"),
                      "on_axis_900": (v.get("woofer_native") or {}).get("on_axis_900"),
                      "horn_common_native": (v.get("horn_native") or {}).get("n_common"),
                      "total_points_ok": sum(1 for t in (v.get("total_preview_vs_installed") or []) if t.get("ok"))}
                  for k, v in report["cases"].items()},
    }, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
