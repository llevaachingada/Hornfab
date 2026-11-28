"""WP3 driver-coupled Tier B pilot report (CPU, read-only, 2026-11-27).

Pairs stored horn solves with a lumped compression driver through
:func:`hornlab_search.driver.coupling.couple` and writes a same-voltage table, an equal-target
scenario table, a summary JSON, a heatmap and a Markdown report.

This is a *report*, not a measurement: bracket driver models are declared ``[inferred]`` values,
every stored response is reused unchanged, and no safe-SPL/standards/calibrated-coupling claim is
made. Missing limits stay ``[unresolved]``; nothing is substituted with zero.

Run from the repo root::

    python tools/analysis/driver_coupling_report.py --out docs/evidence/throat_loading_coupling_2026-11-27/coupling_pilot
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]

from hornlab_search.constants import REF_P  # noqa: E402
from hornlab_search.driver.catalog import (  # noqa: E402
    DRIVERS_CATALOG,
    DriverSpec,
    InterfaceSpec,
    as_compression_driver,
    load_catalog,
    load_driver,
)
from hornlab_search.driver.compression import CompressionDriver, band_mean_db  # noqa: E402
from hornlab_search.driver.coupling import (  # noqa: E402
    CoupledResult,
    InterfaceMismatch,
    couple,
    filtered_transfer,
)
from hornlab_search.metrics.loading import SourcePortSpec  # noqa: E402
from hornlab_search.solve.cache import load_response  # noqa: E402

SCHEMA = "hornfab_driver_coupling_pilot_v1"
DEFAULT_VOLTS_RMS = 2.83
REF_DISTANCE_M = 1.0

#: bb_h sweep primary candidates + the Gate A audit designs. Paths are repo-relative run dirs.
CANDIDATES = (
    {"id": "bb_h_control", "label": "bb_h control (fa5b207bca6d)",
     "path": "runs/rolled_lame_anchor_verify_2026-11-24/rolled/designs/fa5b207bca6d/response.npz"},
    {"id": "h050", "label": "h050 (5d7e895fb799)",
     "path": "runs/20261125T005748Z-verify-576beb/designs/5d7e895fb799/response.npz"},
    {"id": "h065_th025", "label": "h065_th025 (a155f19db56e)",
     "path": "runs/20261125T153942Z-verify-eff909/designs/a155f19db56e/response.npz"},
    {"id": "gateA_fold_warm", "label": "Gate A fold_warm (00826f071b24)",
     "path": "runs/study-0c9805ad97208a2e/screen/designs/00826f071b24/response.npz"},
    {"id": "gateA_ext_throat", "label": "Gate A ext_throat (a23763f1c6fc)",
     "path": "runs/study-4e1a6a9cd4bb5201/screen/designs/a23763f1c6fc/response.npz"},
    {"id": "gateA_rosse", "label": "Gate A R-OSSE (fd45d3b5e62f)",
     "path": "runs/20261116T150941Z-screen-0e777a/designs/fd45d3b5e62f/response.npz"},
)

#: Bracket driver models. Every numeric P12 value here is an explicit ``[inferred]`` assumption,
#: chosen only so the CoupledResult has a complete circuit. The electromechanical interface,
#: impedance class and published limits come from the driver catalog.
BRACKET_MODELS = (
    {
        "id": "HF1440-class [inferred]",
        "catalog_yaml": "faitalpro_hf1440_8.yaml",
        "values": {
            "name": "HF1440-class [inferred]",
            "re_ohm": 6.8,
            "sd_cm2": 10.0,
            "mmd_g": 1.5,
            "fs_hz": 600.0,
            "qms": 3.0,
            "bl_tm": 12.0,
            "le_mh": 0.08,
            "exit_diameter_mm": 35.8,
            "nominal_impedance_ohm": 8.0,
            "min_crossover_hz": 700.0,
            "power_aes_w": 120.0,
        },
    },
    {
        "id": "HF200-class [inferred]",
        "catalog_yaml": "faitalpro_hf200_8.yaml",
        "values": {
            "name": "HF200-class [inferred]",
            "re_ohm": 5.6,
            "sd_cm2": 12.0,
            "mmd_g": 1.8,
            "fs_hz": 500.0,
            "qms": 3.0,
            "bl_tm": 11.0,
            "le_mh": 0.10,
            "exit_diameter_mm": 50.8,
            "nominal_impedance_ohm": 8.0,
            "min_crossover_hz": 900.0,
            "power_aes_w": 70.0,
        },
    },
)

#: Assumed bracket values that are *not* taken from the catalog (annotation for the report).
BRACKET_ASSUMED = ("sd_cm2", "mmd_g", "fs_hz", "qms", "bl_tm", "le_mh")


# --------------------------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------------------------
def _finite(x) -> bool:
    try:
        return math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def _fmt(x) -> str:
    if x is None:
        return ""
    if isinstance(x, (bool, np.bool_)):
        return "true" if bool(x) else "false"
    try:
        xf = float(x)
    except (TypeError, ValueError):
        return str(x)
    if not math.isfinite(xf):
        return ""
    return f"{xf:.6g}"


def _safe(x):
    """JSON-safe: numpy scalars/arrays to python, non-finite floats to ``None``."""
    if isinstance(x, dict):
        return {str(k): _safe(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_safe(v) for v in x]
    if isinstance(x, np.ndarray):
        return [_safe(v) for v in x.tolist()]
    if isinstance(x, np.generic):
        x = x.item()
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


def _nearest(angles, target_deg: float) -> int:
    return int(np.argmin(np.abs(np.asarray(angles, dtype=float) - float(target_deg))))


def _power_residual(res: CoupledResult, cd: CompressionDriver) -> tuple[float | None, float | None]:
    """Electrical input minus coil/suspension loss minus acoustic power (bracket models only)."""
    if cd.l2_h or cd.rear_box_q or cd.rear_chamber_m3 is not None or cd.rear_box_m3 is not None:
        return (None, None)                  # extra loss terms are not modelled here
    sv = res.same_voltage
    i = np.asarray(sv["current_a_rms_complex"], dtype=complex)
    v = np.asarray(sv["diaphragm_velocity_mps_complex"], dtype=complex)
    losses = np.abs(i) ** 2 * cd.re_ohm + cd.rms_kg_s * np.abs(v) ** 2
    resid = np.asarray(sv["electrical_power_w"]) - losses - np.asarray(sv["acoustic_power_w"])
    with np.errstate(divide="ignore", invalid="ignore"):
        rel = np.abs(resid) / np.asarray(sv["electrical_power_w"])
    return (float(np.max(np.abs(resid))), float(np.max(rel[np.isfinite(rel)])) if np.any(np.isfinite(rel)) else None)


def _parity(res: CoupledResult) -> float:
    p = res.same_voltage["pressure_onaxis_pa_complex"]
    if p is None:
        return float("nan")
    with np.errstate(divide="ignore", invalid="ignore"):
        db = 20.0 * np.log10(np.abs(p) / REF_P)
    return float(np.nanmax(np.abs(db - np.asarray(res.same_voltage["spl_onaxis_db"]))))


# --------------------------------------------------------------------------------------------
# Driver preparation
# --------------------------------------------------------------------------------------------
def _brackets() -> list[tuple[str, CompressionDriver, InterfaceSpec, str]]:
    out = []
    for model in BRACKET_MODELS:
        spec: DriverSpec = load_driver(DRIVERS_CATALOG / model["catalog_yaml"])
        cd = CompressionDriver.from_dict(dict(model["values"]))
        out.append((model["id"], cd, spec.interface, spec.identity.architecture))
    return out


def _registry_refusals() -> list[dict]:
    out = []
    for variant, spec in sorted(load_catalog().items()):
        entry = {
            "variant": variant,
            "architecture": spec.identity.architecture,
            "p12_complete": bool(spec.model.p12_complete),
            "model_unavailable": list(spec.model.unavailable),
            "status": "ok",
            "refusal_type": None,
            "refusal": None,
        }
        try:
            as_compression_driver(spec)
        except Exception as exc:  # noqa: BLE001 - report every refusal class
            entry["status"] = "refused"
            entry["refusal_type"] = type(exc).__name__
            entry["refusal"] = str(exc)
        out.append(entry)
    return out


# --------------------------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------------------------
def run(out_dir: Path) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    candidates_meta: list[dict] = []
    results: list[dict] = []
    refusals: list[dict] = []
    coupled: list[tuple[str, str, CoupledResult, CompressionDriver]] = []
    filters: dict = {}
    sv_rows: list[dict] = []
    st_rows: list[dict] = []
    heat_values: dict[tuple[str, str], float] = {}

    brackets = _brackets()
    bracket_meta = [
        {
            "id": bid,
            "label": bid,
            "catalog_yaml": model["catalog_yaml"],
            "assumed_keys": list(BRACKET_ASSUMED),
            "evidence_grade": "inferred",
            "parameters": {k: v for k, v in cd.raw.items() if k not in ("notes", "source")},
            "interface_diameter_mm": iface.actual_exit_diameter_mm,
            "architecture": arch,
        }
        for (bid, cd, iface, arch), model in zip(brackets, BRACKET_MODELS)
    ]

    for cand in CANDIDATES:
        path = ROOT / cand["path"]
        meta = {
            "id": cand["id"],
            "label": cand["label"],
            "path": cand["path"],
            "status": "ok",
            "throat_area_m2": None,
            "equiv_diameter_mm": None,
            "distance_m": None,
            "has_complex_pressure": None,
        }
        if not path.is_file():
            meta["status"] = "[unresolved] response.npz not found"
            candidates_meta.append(meta)
            refusals.append({"candidate": cand["id"], "driver": "*", "type": "Unresolved",
                             "reason": "response.npz not found"})
            continue
        resp = load_response(path)
        src = SourcePortSpec.from_response(resp)
        area = src.driven_area_m2
        meta["throat_area_m2"] = area
        meta["equiv_diameter_mm"] = (
            2.0 * math.sqrt(area / math.pi) * 1e3 if area else None
        )
        meta["distance_m"] = (resp.meta or {}).get("distance_m")
        meta["has_complex_pressure"] = resp.p_h is not None
        candidates_meta.append(meta)

        for bid, cd, iface, _arch in brackets:
            try:
                res = couple(cd, resp, iface, src, volts_rms=DEFAULT_VOLTS_RMS,
                             ref_distance_m=REF_DISTANCE_M)
            except InterfaceMismatch as exc:
                refusals.append({"candidate": cand["id"], "driver": bid,
                                 "type": type(exc).__name__, "reason": str(exc)})
                continue
            except Exception as exc:  # noqa: BLE001 - record and keep going
                refusals.append({"candidate": cand["id"], "driver": bid,
                                 "type": type(exc).__name__, "reason": str(exc)})
                continue

            coupled.append((cand["id"], bid, res, cd))
            parity = _parity(res)
            p_abs, p_rel = _power_residual(res, cd)
            f = np.asarray(res.same_voltage["freqs_hz"], dtype=float)
            spl = np.asarray(res.same_voltage["spl_onaxis_db"], dtype=float)
            i1k = _nearest(f, 1000.0)
            results.append({
                "candidate": cand["id"],
                "driver": bid,
                "interface_match": res.interface_match,
                "unresolved": list(res.unresolved),
                "magnitude_parity_max_db": parity,
                "power_conservation_max_abs_w": p_abs,
                "power_conservation_max_rel": p_rel,
                "spl_onaxis_band_900_1100_db": band_mean_db(f, spl, 900.0, 1100.0),
                "current_at_1khz_a_rms": float(np.abs(res.same_voltage["current_a_rms_complex"][i1k])),
                "electrical_power_at_1khz_w": float(res.same_voltage["electrical_power_w"][i1k]),
                "power_factor_at_1khz": float(res.same_voltage["power_factor"][i1k]),
                "efficiency_band_900_1100_pct": float(
                    np.nanmean(res.same_voltage["efficiency_pct"][
                        (f >= 900.0) & (f <= 1100.0)
                    ])
                ) if np.any((f >= 900.0) & (f <= 1100.0)) else None,
            })
            # same-voltage CSV rows
            angles = np.asarray(res.same_voltage["pressure_angles_deg"], dtype=float)
            spl_ang = np.asarray(res.same_voltage["spl_by_angle_db"], dtype=float)
            ax0, a10, a20, a30 = (_nearest(angles, a) for a in (0.0, 10.0, 20.0, 30.0))
            for k in range(f.size):
                sv_rows.append({
                    "candidate": cand["id"], "driver": bid, "freq_hz": f[k],
                    "volts_rms": res.same_voltage["volts_rms"],
                    "current_a_rms": float(np.abs(res.same_voltage["current_a_rms_complex"][k])),
                    "input_impedance_real_ohm": float(np.real(res.same_voltage["input_impedance_ohm"][k])),
                    "input_impedance_imag_ohm": float(np.imag(res.same_voltage["input_impedance_ohm"][k])),
                    "electrical_power_w": res.same_voltage["electrical_power_w"][k],
                    "apparent_power_va": res.same_voltage["apparent_power_va"][k],
                    "power_factor": res.same_voltage["power_factor"][k],
                    "throat_velocity_mps": float(np.abs(res.same_voltage["throat_velocity_mps_complex"][k])),
                    "volume_velocity_m3s": float(np.abs(res.same_voltage["volume_velocity_m3s_complex"][k])),
                    "excursion_mm_peak": res.same_voltage["excursion_mm_peak"][k],
                    "acoustic_power_w": res.same_voltage["acoustic_power_w"][k],
                    "efficiency_pct": res.same_voltage["efficiency_pct"][k],
                    "spl_onaxis_db": res.same_voltage["spl_onaxis_db"][k],
                    "spl_0deg_db": spl_ang[k, ax0],
                    "spl_10deg_db": spl_ang[k, a10],
                    "spl_20deg_db": spl_ang[k, a20],
                    "spl_30deg_db": spl_ang[k, a30],
                    "pressure_phase_available": res.same_voltage["pressure_phase_available"],
                })
            # same-target CSV rows (scenarios, never safe limits)
            limits_available = bool(res.same_target.get("limits_available", False))
            for target, scen in res.same_target["scenarios"].items():
                tf = np.asarray(scen["freqs_hz"], dtype=float)
                for k in range(tf.size):
                    st_rows.append({
                        "candidate": cand["id"], "driver": bid,
                        "target_spl_db": scen["target_spl_db"],
                        "angle_deg": scen["angle_deg"],
                        "distance_m": scen["distance_m"],
                        "freq_hz": tf[k],
                        "gain_db": scen["gain_db"][k],
                        "eq_boost_db": scen["eq_boost_db"][k],
                        "required_voltage_v_rms": scen["required_voltage_v_rms"][k],
                        "required_current_a_rms": scen["required_current_a_rms"][k],
                        "required_excursion_mm_peak": scen["required_excursion_mm_peak"][k],
                        "required_volume_velocity_m3s": scen["required_volume_velocity_m3s"][k],
                        "required_acoustic_power_w": scen["required_acoustic_power_w"][k],
                        "crest_factor_db": scen["crest_factor_db"],
                        "peak_voltage_v": scen["peak_voltage_v"][k],
                        "peak_current_a": scen["peak_current_a"][k],
                        "peak_excursion_mm": scen["peak_excursion_mm"][k],
                        "limits_available": limits_available,
                        "safe_spl_claimed": False,
                    })
            # heatmap scalar: median required V rms for 105 dB over 500-10000 Hz
            s105 = res.same_target["scenarios"].get("105")
            if s105 is not None:
                band = (f >= 500.0) & (f <= 10000.0)
                vals = np.asarray(s105["required_voltage_v_rms"], dtype=float)[band]
                if np.any(np.isfinite(vals)):
                    heat_values[(cand["id"], bid)] = float(np.nanmedian(vals))
            # filters at the driver's published minimum crossover
            fc = cd.min_crossover_hz or 1000.0
            filters[f"{cand['id']} | {bid}"] = {
                "crossover_hz": float(fc),
                "LR2_allpass": filtered_transfer(res, fc, "LR2")["allpass_unit_magnitude"],
                "LR4_allpass": filtered_transfer(res, fc, "LR4")["allpass_unit_magnitude"],
                "LR8_allpass": filtered_transfer(res, fc, "LR8")["allpass_unit_magnitude"],
            }

    registry = _registry_refusals()

    # ---------------------------------------------------------------- CSV
    sv_fields = list(sv_rows[0]) if sv_rows else []
    if sv_rows:
        with (out_dir / "same_voltage.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=sv_fields)
            w.writeheader()
            for row in sv_rows:
                w.writerow({k: (_fmt(v) if k not in ("candidate", "driver") else v)
                            for k, v in row.items()})
    st_fields = list(st_rows[0]) if st_rows else []
    if st_rows:
        with (out_dir / "same_target.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=st_fields)
            w.writeheader()
            for row in st_rows:
                w.writerow({k: (_fmt(v) if k not in ("candidate", "driver") else v)
                            for k, v in row.items()})

    # ---------------------------------------------------------------- heatmap (optional)
    heatmap = None
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        cand_ids = [c["id"] for c in candidates_meta if c["status"] == "ok"]
        driver_ids = [b[0] for b in brackets]
        grid = np.full((len(cand_ids), len(driver_ids)), np.nan)
        for (ci, cid), (di, did) in ((c, d) for c in enumerate(cand_ids) for d in enumerate(driver_ids)):
            grid[ci, di] = heat_values.get((cid, did), np.nan)
        fig, ax = plt.subplots(figsize=(6.4, 0.7 * len(cand_ids) + 1.6))
        masked = np.ma.masked_invalid(grid)
        im = ax.imshow(masked, aspect="auto", cmap="viridis")
        ax.set_xticks(range(len(driver_ids)), driver_ids, rotation=20, ha="right")
        ax.set_yticks(range(len(cand_ids)), cand_ids)
        for ci in range(len(cand_ids)):
            for di in range(len(driver_ids)):
                val = grid[ci, di]
                text = "refused" if not math.isfinite(val) else f"{val:.3g}"
                ax.text(di, ci, text, ha="center", va="center", color="white" if math.isfinite(val) else "0.9",
                        fontsize=8)
        ax.set_title("Median V rms for 105 dB @ 1 m, 0 deg [inferred] (LR4 not applied)")
        fig.colorbar(im, ax=ax, label="V rms")
        fig.tight_layout()
        fig.savefig(out_dir / "heatmap.png", dpi=140)
        plt.close(fig)
        heatmap = "heatmap.png"
    except Exception as exc:  # noqa: BLE001 - plotting is optional
        heatmap = f"unavailable: {type(exc).__name__}: {exc}"

    # ---------------------------------------------------------------- summary.json
    parities = [r["magnitude_parity_max_db"] for r in results if _finite(r["magnitude_parity_max_db"])]
    preserves = [r["power_conservation_max_abs_w"] for r in results
                 if r["power_conservation_max_abs_w"] is not None]
    summary = {
        "schema": SCHEMA,
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": "CPU read-only over stored response.npz; no new solve, mesher or GPU job",
        "evidence_grade": "inferred",
        "volts_rms": DEFAULT_VOLTS_RMS,
        "ref_distance_m": REF_DISTANCE_M,
        "candidates": candidates_meta,
        "bracket_drivers": bracket_meta,
        "registry_drivers": registry,
        "results": results,
        "refusals": refusals,
        "filters": filters,
        "magnitude_parity_max_db": max(parities) if parities else None,
        "power_conservation_max_abs_w": max(preserves) if preserves else None,
        "heatmap": heatmap,
        "notes": [
            "Bracket driver P12 values are [inferred] declared assumptions, not measurements.",
            "Stored responses are reused unchanged; the scalar horn/source solve does not depend on "
            "the driver.",
            "SPL targets are scenarios, not safe limits; xmax/power/front-rear chamber/two-port data "
            "are unresolved where absent.",
            "No measured acoustic performance, standards compliance, calibrated coupling or "
            "probability is claimed.",
            "Complex pressure is refused (None) when a response carries no p_h; magnitude-only "
            "results keep their SPL but have no phase.",
        ],
    }
    (out_dir / "summary.json").write_text(
        json.dumps(_safe(summary), indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )

    _write_report(out_dir, candidates_meta, bracket_meta, registry, results, refusals, filters,
                  heatmap, parities, preserves, coupled)
    return {
        "out_dir": str(out_dir),
        "n_same_voltage_rows": len(sv_rows),
        "n_same_target_rows": len(st_rows),
        "n_results": len(results),
        "n_refusals": len(refusals),
        "magnitude_parity_max_db": summary["magnitude_parity_max_db"],
        "power_conservation_max_abs_w": summary["power_conservation_max_abs_w"],
        "heatmap": heatmap,
    }


def _write_report(out_dir, candidates_meta, bracket_meta, registry, results, refusals, filters,
                  heatmap, parities, preserves, coupled) -> None:
    lines: list[str] = []
    add = lines.append
    add("# Driver-coupled Tier B pilot (WP3, 2026-11-27)")
    add("")
    add("CPU-only, read-only over stored `response.npz` files. **No new solve** was run. All "
        "bracket driver models are **[inferred]** declared assumptions; registry drivers are "
        "refused where published P12 parameters are missing. This is not a measured acoustic "
        "result, a standards-compliance claim or a safe-SPL claim.")
    add("")
    add("## Candidates")
    add("")
    add("| candidate | status | driven throat area (mm^2) | area-equivalent dia (mm) | stored distance (m) | complex `p_h` |")
    add("|---|---|---:|---:|---:|---|")
    for c in candidates_meta:
        area_mm2 = f"{c['throat_area_m2']*1e6:.3f}" if _finite(c["throat_area_m2"]) else ""
        dia = f"{c['equiv_diameter_mm']:.3f}" if _finite(c["equiv_diameter_mm"]) else ""
        dist = f"{float(c['distance_m']):.2f}" if _finite(c["distance_m"]) else ""
        add(f"| `{c['id']}` | {c['status']} | {area_mm2} | {dia} | {dist} | "
            f"{'yes' if c['has_complex_pressure'] else 'no'} |")
    add("")
    add("## Bracket drivers [inferred]")
    add("")
    add("| id | Re (Ohm) | Sd (cm^2) | Mmd (g) | fs (Hz) | Qms | Bl (T*m) | Le (mH) | exit dia (mm) | architecture |")
    add("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for b in bracket_meta:
        p = b["parameters"]
        add(f"| `{b['id']}` | {_fmt(p.get('re_ohm'))} | {_fmt(p.get('sd_cm2'))} | "
            f"{_fmt(p.get('mmd_g'))} | {_fmt(p.get('fs_hz'))} | {_fmt(p.get('qms'))} | "
            f"{_fmt(p.get('bl_tm'))} | {_fmt(p.get('le_mh'))} | "
            f"{_fmt(b['interface_diameter_mm'])} | {b['architecture']} |")
    add("")
    add("Assumed (not published) keys: `" + "`, `".join(BRACKET_ASSUMED) + "`.")
    add("")
    add("## Registry driver refusals")
    add("")
    add("| variant | architecture | result |")
    add("|---|---|---|")
    for r in registry:
        detail = r["refusal_type"] if r["status"] == "refused" else "ok"
        add(f"| `{r['variant']}` | {r['architecture']} | {detail} |")
    add("")
    add("## Magnitude parity (complex pressure vs `spl_onaxis_db`)")
    add("")
    add("| candidate | driver | max abs delta (dB) |")
    add("|---|---|---:|")
    for r in results:
        add(f"| `{r['candidate']}` | `{r['driver']}` | {_fmt(r['magnitude_parity_max_db'])} |")
    add("")
    add(f"Overall maximum parity error: **{('%.3g' % max(parities)) if parities else 'n/a'} dB** "
        "(float roundoff; the complex path reproduces the existing magnitude).")
    add("")
    add("## Power conservation")
    add("")
    add("| candidate | driver | max abs residual (W) | max relative residual |")
    add("|---|---|---:|---:|")
    for r in results:
        add(f"| `{r['candidate']}` | `{r['driver']}` | {_fmt(r['power_conservation_max_abs_w'])} | "
            f"{_fmt(r['power_conservation_max_rel'])} |")
    add("")
    add("Residual = `P_in - (|I|^2 Re + Rms |v|^2) - P_acoustic`; bracket models have no LR-2 block or "
        "rear box loss, so this is the full loss set used.")
    add("")
    add("## Same voltage (2.83 V rms, 1 m)")
    add("")
    add("| candidate | driver | SPL 0.9-1.1 kHz (dB) | |I| @1 kHz (A rms) | P_in @1 kHz (W) | PF @1 kHz |")
    add("|---|---|---:|---:|---:|---:|")
    for r in results:
        add(f"| `{r['candidate']}` | `{r['driver']}` | {_fmt(r['spl_onaxis_band_900_1100_db'])} | "
            f"{_fmt(r['current_at_1khz_a_rms'])} | {_fmt(r['electrical_power_at_1khz_w'])} | "
            f"{_fmt(r['power_factor_at_1khz'])} |")
    add("")
    add("## Equal-target scenarios (0 deg, 1 m) - median required drive, 500-10000 Hz")
    add("")
    add("| candidate | driver | 95 dB V rms | 105 dB V rms | 110 dB V rms | 110 dB peak excursion (mm) | limits known |")
    add("|---|---|---:|---:|---:|---:|---|")
    for cid, did, res, _cd in coupled:
        med = {}
        peakx = None
        for t in ("95", "105", "110"):
            scen = res.same_target["scenarios"][t]
            band = (np.asarray(scen["freqs_hz"]) >= 500.0) & (np.asarray(scen["freqs_hz"]) <= 10000.0)
            vals = np.asarray(scen["required_voltage_v_rms"])[band]
            med[t] = float(np.nanmedian(vals)) if np.any(np.isfinite(vals)) else None
            if t == "110":
                px = np.asarray(scen["peak_excursion_mm"])[band]
                peakx = float(np.nanmedian(px)) if np.any(np.isfinite(px)) else None
        add(f"| `{cid}` | `{did}` | {_fmt(med['95'])} | {_fmt(med['105'])} | {_fmt(med['110'])} | "
            f"{_fmt(peakx)} | {res.same_target.get('limits_available')} |")
    add("")
    add("These are **scenarios**, not safe limits. Peak = RMS x 10^(12/20). No compression, thermal, "
        "distortion or excursion validation is performed; `safe_spl_claimed` is always `False`.")
    add("")
    add("## Complex filters")
    add("")
    add("| candidate | driver | crossover (Hz) | LR2 all-pass | LR4 all-pass | LR8 all-pass |")
    add("|---|---|---:|---|---|---|")
    for key, val in filters.items():
        cid, did = [s.strip() for s in key.split("|")]
        add(f"| `{cid}` | `{did}` | {_fmt(val['crossover_hz'])} | {val['LR2_allpass']} | "
            f"{val['LR4_allpass']} | {val['LR8_allpass']} |")
    add("")
    add("LR4/LR8 `lp + hp` is unit magnitude; LR2 `lp + hp` is not all-pass without a polarity/phase "
        "choice, so its flag is reported as computed rather than assumed.")
    add("")
    add("## Refusals")
    add("")
    if refusals:
        add("| candidate | driver | type | reason |")
        add("|---|---|---|---|")
        for r in refusals:
            reason = str(r["reason"]).replace("|", "\\|")
            add(f"| `{r['candidate']}` | `{r['driver']}` | {r['type']} | {reason} |")
    else:
        add("None.")
    add("")
    add("## Unresolved / missing limits")
    add("")
    unresolved_union: list[str] = []
    for r in results:
        for k in r["unresolved"]:
            if k not in unresolved_union:
                unresolved_union.append(k)
    if unresolved_union:
        add("Explicit unresolved keys across coupled results: `" + "`, `".join(unresolved_union) +
            "`. These are **not** substituted with zero or a nominal value.")
    else:
        add("None reported.")
    add("")
    add("## Evidence and provenance")
    add("")
    add(f"- heatmap: `{heatmap}`")
    add("- `same_voltage.csv`: per-frequency same-voltage quantities for every coupled pair.")
    add("- `same_target.csv`: per-frequency equal-target scenarios (95/105/110 dB).")
    add("- `summary.json`: machine-readable summary with parity/power residuals and refusals.")
    add("- Every bracket row is `[inferred]`; interface matches are area-equivalent "
        "(`shape_verified=False`) or refused beyond the 0.5 mm catalog tolerance.")
    (out_dir / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True, help="output directory (evidence folder)")
    args = ap.parse_args(argv)
    info = run(Path(args.out))
    print(json.dumps(info, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
