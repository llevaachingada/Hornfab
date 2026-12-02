"""WP1 - actual loading consequences for the HF16K finalists (p65, p60, c2, neutral).

Reuses the 2026-11-27 infrastructure: `hornlab_search.driver.coupling` (driver-coupled same-voltage and
same-target scenarios, complex pressure, Linkwitz-Riley transfer) and `hornlab_search.metrics.reflection`
(port reflection proxy). CPU only, read-only over stored response.npz.

Every driver model here is an [inferred] bracket from
`docs/evidence/throat_loading_coupling_2026-11-27/coupling_pilot/REPORT.md`; no parameter is a measured
HF1440/HF146 property. Unknown real-driver parameters (xmax, AES power, chamber volumes, two-port
calibration) stay unresolved and are reported as such.
"""
import glob
import json
import os

import numpy as np

from hornlab_search.driver import CompressionDriver
from hornlab_search.driver.catalog import InterfaceSpec
from hornlab_search.driver.coupling import couple, filtered_transfer, same_acoustic_target
from hornlab_search.metrics.loading import SourcePortSpec
from hornlab_search.metrics.reflection import port_reflection
from hornlab_search.solve.cache import load_response

ARMS = {
    "neutral": "runs/20261201T205748Z-screen-d05e90",
    "c2": "runs/20261201T215300Z-screen-28561b",
    "p65": "runs/20261201T222615Z-screen-4e3f3e",
    "p60h25": "runs/20261201T234231Z-screen-a2f35d",
}
DENSE = {
    "neutral": "runs/20261202T002022Z-screen-adfc77",
    "p65": "runs/20261202T001825Z-screen-3484f1",
    "p60h25": "runs/20261202T001923Z-screen-64cae7",
    "c2": "runs/20261202T010330Z-screen-e30e60",
}
DRIVERS = {
    "HF1440-class[inferred]": {"name": "HF1440-class [inferred]", "re_ohm": 6.8, "sd_cm2": 10.0,
                               "mmd_g": 1.5, "fs_hz": 600.0, "qms": 3.0, "bl_tm": 12.0, "le_mh": 0.08},
    "HF200-class[inferred]": {"name": "HF200-class [inferred]", "re_ohm": 5.6, "sd_cm2": 12.0,
                              "mmd_g": 1.8, "fs_hz": 500.0, "qms": 3.0, "bl_tm": 11.0, "le_mh": 0.10},
}
IFACE = InterfaceSpec(nominal_exit="1.4 in", actual_exit_diameter_mm=35.888, exit_angle_deg=None,
                      exit_angle_convention="unknown", adaptation_throat="none",
                      adaptation_throat_length_mm=None, mounting="4 x M6",
                      reference_plane="driver exit", port_velocity_basis="unknown")
BANDS = {"4-8": (3990, 8010), "8-12.7": (8010, 12710), "12.7-16": (12710, 16010)}
BANDS_DENSE = {"0.3-1": (299, 1001), "1-2": (1001, 1991), "2-4": (1991, 3991), "4-8": (3990, 8010)}


def load_resp(run):
    p = glob.glob(os.path.join(run, "designs", "*", "response.npz"))
    if len(p) != 1:
        raise SystemExit(f"{run}: expected one design, found {len(p)}")
    return load_response(p[0])


def z_throat(resp):
    return np.asarray(resp.z_throat).reshape(len(resp.freqs_hz), -1)[:, 0]


def band(f, lo, hi):
    return (np.asarray(f) >= lo) & (np.asarray(f) <= hi)


def arm_report(run, driver, target_db):
    resp = load_resp(run)
    src = SourcePortSpec.from_response(resp)
    res = couple(driver, resp, IFACE, src, volts_rms=2.83, ref_distance_m=1.0)
    sv = res.same_voltage
    tgt = same_acoustic_target(res, target_db, 0.0, 1.0)
    f = np.asarray(sv["freqs_hz"], dtype=float)
    z = z_throat(resp)
    try:
        refl = port_reflection(resp)
        refl_abs = np.abs(np.asarray(refl.get("reflection") if isinstance(refl, dict) else refl, dtype=complex))
        if refl_abs.size != f.size:
            refl_abs = None
    except Exception:  # noqa: BLE001 - proxy is optional
        refl_abs = None
    out = {"run": run, "driver": driver.name, "freqs_hz": f.tolist(),
           "re_z": np.real(z).tolist(), "im_z": np.imag(z).tolist(),
           "spl_onaxis_db": np.asarray(sv["spl_onaxis_db"], dtype=float).tolist(),
           "acoustic_power_w": np.asarray(sv["acoustic_power_w"], dtype=float).tolist(),
           "electrical_power_w": np.asarray(sv["electrical_power_w"], dtype=float).tolist(),
           "efficiency_pct": np.asarray(sv["efficiency_pct"], dtype=float).tolist(),
           "excursion_mm_peak": np.asarray(sv["excursion_mm_peak"], dtype=float).tolist(),
           "power_factor": np.asarray(sv["power_factor"], dtype=float).tolist(),
           "volume_velocity_abs": np.abs(np.asarray(sv["volume_velocity_m3s_complex"])).tolist(),
           "pressure_phase_rad": np.angle(np.asarray(sv["pressure_onaxis_pa_complex"])).tolist(),
           "eq_target_voltage_v": np.asarray(tgt["required_voltage_v_rms"], dtype=float).tolist(),
           "eq_target_excursion_mm": np.asarray(tgt["required_excursion_mm_peak"], dtype=float).tolist(),
           "eq_target_power_w": np.asarray(tgt["required_acoustic_power_w"], dtype=float).tolist(),
           "reflection_proxy": None if refl_abs is None else refl_abs.tolist(),
           "unresolved": list(res.unresolved), "target_spl_db": target_db}
    hp = filtered_transfer(res, 1000.0, "LR4")
    out["crossover_1k_lr4"] = {k: (np.asarray(v).tolist() if hasattr(v, "__len__") else v)
                               for k, v in hp.items() if k in ("freqs_hz", "highpass_db", "highpass_phase_rad")}
    return out


def bands(rep):
    f = np.asarray(rep["freqs_hz"])
    rows = {}
    for name, (lo, hi) in BANDS.items():
        m = band(f, lo, hi)
        if not m.any():
            continue
        rows[name] = {
            "n": int(m.sum()),
            "re_z_mean": round(float(np.mean(rep["re_z"]) if False else np.mean(np.asarray(rep["re_z"])[m])), 3),
            "re_z_detrended_std": round(float(np.std(np.asarray(rep["re_z"])[m] -
                                                     np.mean(np.asarray(rep["re_z"])[m]))), 3),
            "spl_mean": round(float(np.mean(np.asarray(rep["spl_onaxis_db"])[m])), 2),
            "acoustic_power_mean_w": round(float(np.mean(np.asarray(rep["acoustic_power_w"])[m])), 3),
            "electrical_power_mean_w": round(float(np.mean(np.asarray(rep["electrical_power_w"])[m])), 3),
            "efficiency_mean_pct": round(float(np.mean(np.asarray(rep["efficiency_pct"])[m])), 2),
            "excursion_max_mm": round(float(np.max(np.asarray(rep["excursion_mm_peak"])[m])), 4),
            "eq_target_voltage_mean_v": round(float(np.mean(np.asarray(rep["eq_target_voltage_v"])[m])), 3),
            "eq_target_excursion_max_mm": round(float(np.max(np.asarray(rep["eq_target_excursion_mm"])[m])), 4),
        }
    return rows


def dense_bands(rep):
    """Midband/crossover bands with raw versus detrended Re(Z) statistics (WP0.5 distinction)."""
    f = np.asarray(rep["freqs_hz"], dtype=float)
    rez = np.asarray(rep["re_z"], dtype=float)
    spl = np.asarray(rep["spl_onaxis_db"], dtype=float)
    exc = np.asarray(rep["excursion_mm_peak"], dtype=float)
    vol = np.asarray(rep["eq_target_voltage_v"], dtype=float)
    lf = np.log2(f)
    resid = np.empty_like(rez)
    for i, x in enumerate(lf):
        m = np.abs(lf - x) <= 0.5
        resid[i] = rez[i] - float(np.mean(rez[m]))
    rows = {}
    for name, (lo, hi) in BANDS_DENSE.items():
        m = (f >= lo) & (f <= hi)
        if not m.any():
            continue
        interior = m & (np.abs(lf - np.log2(lo)) > 0.5) & (np.abs(lf - np.log2(hi)) > 0.5)
        rows[name] = {
            "n": int(m.sum()),
            "re_z_mean": round(float(rez[m].mean()), 3),
            "re_z_raw_std": round(float(rez[m].std()), 3),
            "re_z_detrended_std": round(float(resid[m].std()), 3),
            "re_z_interior_pts": int(interior.sum()),
            "spl_mean": round(float(spl[m].mean()), 2),
            "excursion_max_mm": round(float(exc[m].max()), 5),
            "eq_target_voltage_mean_v": round(float(vol[m].mean()), 3),
        }
    return rows


def main():
    out = {"drivers": {k: {kk: vv for kk, vv in v.items()} for k, v in DRIVERS.items()},
           "interface": {"actual_exit_diameter_mm": 35.888, "nominal_exit": "1.4 in", "match": "area-equivalent 36 mm"},
           "target_spl_db": 104.0, "arms": {}, "dense": {}}
    arms = {}
    for dname, dd in DRIVERS.items():
        drv = CompressionDriver.from_dict(dd)
        for name, run in ARMS.items():
            rep = arm_report(run, drv, 104.0)
            rep["bands"] = bands(rep)
            arms[f"{name}|{dname}"] = rep
    out["arms"] = arms
    for dname, dd in DRIVERS.items():
        drv = CompressionDriver.from_dict(dd)
        for name, run in DENSE.items():
            rep = arm_report(run, drv, 104.0)
            out["dense"][f"{name}|{dname}"] = {"freqs_hz": rep["freqs_hz"], "re_z": rep["re_z"],
                                               "spl_onaxis_db": rep["spl_onaxis_db"],
                                               "excursion_mm_peak": rep["excursion_mm_peak"],
                                               "eq_target_voltage_v": rep["eq_target_voltage_v"], "pressure_phase_rad": rep["pressure_phase_rad"],
                                               "crossover_1k_lr4": rep["crossover_1k_lr4"],
                                               "bands": dense_bands(rep)}

    os.makedirs("docs/evidence/hf16k_wp1_loading_2026-12-01", exist_ok=True)
    p = "docs/evidence/hf16k_wp1_loading_2026-12-01/loading.json"
    json.dump(out, open(p, "w"), indent=1, default=float)
    print("written", p)

    # compact console table: one driver, band means, arms as rows
    for dname in DRIVERS:
        print(f"\n=== {dname} | 2.83 V rms | equal-output target 104 dB @1 m ===")
        print(f"{'arm':10s} {'band':8s} {'ReZ':>6s} {'SPL':>6s} {'Pac':>7s} {'Pelec':>7s} {'eff%':>5s} "
              f"{'xmax_mm':>8s} {'V@tgt':>6s}")
        for name in ARMS:
            rep = arms[f"{name}|{dname}"]
            for bname, r in rep["bands"].items():
                print(f"{name:10s} {bname:8s} {r['re_z_mean']:6.2f} {r['spl_mean']:6.1f} "
                      f"{r['acoustic_power_mean_w']:7.3f} {r['electrical_power_mean_w']:7.2f} "
                      f"{r['efficiency_mean_pct']:5.2f} {r['excursion_max_mm']:8.4f} "
                      f"{r['eq_target_voltage_mean_v']:6.2f}")
    for dname in DRIVERS:
        print(f"\n=== {dname} | dense 300-8000 Hz | Re(Z) raw vs detrended ===")
        print(f"{'arm':10s} {'band':8s} {'n':>3s} {'ReZ':>6s} {'raw sd':>7s} {'detr sd':>8s} {'SPL':>6s} {'V@tgt':>6s}")
        for name in DENSE:
            key = f"{name}|{dname}"
            for bname, r in out["dense"][key]["bands"].items():
                print(f"{name:10s} {bname:8s} {r['n']:3d} {r['re_z_mean']:6.2f} {r['re_z_raw_std']:7.3f} "
                      f"{r['re_z_detrended_std']:8.3f} {r['spl_mean']:6.1f} {r['eq_target_voltage_mean_v']:6.2f}")


if __name__ == "__main__":
    main()
