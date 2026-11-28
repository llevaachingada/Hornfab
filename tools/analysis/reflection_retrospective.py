"""WP6 R0 retrospective reflection report (CPU only; no solve, no mesher, no GPU).

Reads *stored* run responses and reports the plane-wave reference mismatch proxy
``|Gamma| = |(z - 1)/(z + 1)|`` and accepted-power proxy ``1 - |Gamma|^2`` from the already
stored ``z_throat``.  Nothing is solved, re-meshed, interpolated or extrapolated.  A missing
run/design/response is recorded as ``[unresolved]`` and the report continues.

Safety labels on every row: ``proxy_only=True``, ``port_mode_verified=False``,
``sparse_grid=True``, ``impulse_available=False``.  There is no IFFT, group delay, impulse,
ETC, CSD, causal localization, "first bounce", measured reflectance or standards-compliance
claim anywhere in this report.

Usage (repo root)::

    .venv\\Scripts\\python.exe tools/analysis/reflection_retrospective.py \\
        --out docs/evidence/throat_loading_coupling_2026-11-27/reflection_r0
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from hornlab_search.metrics.evidence import write_sidecar  # noqa: E402
from hornlab_search.metrics.loading import SourcePortSpec  # noqa: E402
from hornlab_search.metrics.reflection import (  # noqa: E402
    REFLECTION_ALGORITHM_VERSION,
    ReflectionMeasurementSpec,
    reflection_result,
)
from hornlab_search.solve.cache import load_response  # noqa: E402

SCHEMA = "reflection_retrospective.r0.v1"

LABELS = {
    "proxy_only": True,
    "port_mode_verified": False,
    "sparse_grid": True,
    "impulse_available": False,
}

COMMAND = (
    ".venv\\Scripts\\python.exe tools/analysis/reflection_retrospective.py --out "
    "docs/evidence/throat_loading_coupling_2026-11-27/reflection_r0"
)

#: Gate A reference trio, plan "WP5 + WP6 R0" / section 2.4. Values are the exact design
#: directories recorded in ``docs/evidence/xo_loading_gateA_2026-11-19``.
GATE_A_TRIO = (
    ("gate_a/fold_warm", "gate_a_trio", "runs/study-0c9805ad97208a2e",
     "runs/study-0c9805ad97208a2e/screen/designs/00826f071b24", "00826f071b24"),
    ("gate_a/ext_throat", "gate_a_trio", "runs/study-4e1a6a9cd4bb5201",
     "runs/study-4e1a6a9cd4bb5201/screen/designs/a23763f1c6fc", "a23763f1c6fc"),
    ("gate_a/r_osse", "gate_a_trio", "runs/20261116T150941Z-screen-0e777a",
     "runs/20261116T150941Z-screen-0e777a/designs/fd45d3b5e62f", "fd45d3b5e62f"),
)

#: bb_h sweep manifest, plan section 2.4 (job, run dir, design hash, historical J).
BBH_MANIFEST = (
    ("control", "runs/rolled_lame_anchor_verify_2026-11-24/rolled", "fa5b207bca6d",
     8.120908895342117),
    ("h050", "runs/20261125T005748Z-verify-576beb", "5d7e895fb799",
     5.406979987985896),
    ("h100", "runs/20261125T005859Z-verify-a8c159", "7ccb8ca2d05f",
     5.559357432168108),
    ("lame_h050", "runs/20261125T010025Z-verify-9884a8", "5356b7b8ff3b",
     7.856915856839918),
    ("lame_h100", "runs/20261125T010117Z-verify-31638b", "b95a5bd14d89",
     7.9943012212322575),
    ("h050_epw9", "runs/20261125T010331Z-verify-972a9e", "5d7e895fb799",
     5.377030809139798),
    ("h035", "runs/20261125T130851Z-verify-38c04e", "987d88259433",
     6.473473808745943),
    ("h045", "runs/20261125T131005Z-verify-1cac90", "a211fd8aec61",
     5.7429473498970385),
    ("h065", "runs/20261125T131111Z-verify-1f727a", "aaccb6c1b730",
     4.6755183089792665),
    ("h065_th025", "runs/20261125T153942Z-verify-eff909", "a155f19db56e",
     4.678685677764932),
    ("h065_th030", "runs/20261125T154048Z-verify-727459", "9e540821574a",
     5.005758989471142),
    ("h065_ri022", "runs/20261125T154149Z-verify-d92d5e", "b4e499b42a45",
     4.348819331702018),
    ("h065_ri038", "runs/20261125T154255Z-verify-07c9c4", "47790d111bf1",
     5.232931088347361),
    ("h050_th025", "runs/20261125T154402Z-verify-94038c", "cda0da0fe14f",
     5.2719479184923745),
    ("h080_th030", "runs/20261125T154554Z-verify-4a2a3b", "c9c809221014",
     4.874625938572689),
    ("h065_th025_epw9", "runs/20261125T154757Z-verify-9417e2", "a155f19db56e",
     4.662802279420937),
)

#: FAV-001 and stored FAV/matched-family variants discovered under ``runs/``.  A missing one
#: is reported ``[unresolved]``; nothing is re-solved.
FAV_AND_VARIANTS = (
    ("fav001/FAV-001", "fav001_variants", "runs/20261120T185832Z-verify-e5de4a",
     "runs/20261120T185832Z-verify-e5de4a/designs/4140768780f0", "4140768780f0"),
    ("fav001/favL1__2in_single", "fav001_variants",
     "runs/20261120T225123Z-screen-506116",
     "runs/20261120T225123Z-screen-506116/designs/028827251d7c", "028827251d7c"),
    ("fav001/favL1__kv3_single", "fav001_variants",
     "runs/20261120T225224Z-screen-7e813c",
     "runs/20261120T225224Z-screen-7e813c/designs/cacf2c5181c1", "cacf2c5181c1"),
    ("fav001/favL1__2in_kv2_single", "fav001_variants",
     "runs/20261120T225322Z-screen-fe9a9b",
     "runs/20261120T225322Z-screen-fe9a9b/designs/ff9b96d2e9de", "ff9b96d2e9de"),
    ("fav001/favL__2in_home", "fav001_variants",
     "runs/20261120T225416Z-screen-bdadec",
     "runs/20261120T225416Z-screen-bdadec/designs/7d60f705c030", "7d60f705c030"),
    ("fav001/favL__2in_c500", "fav001_variants",
     "runs/20261121T003823Z-screen-75c147",
     "runs/20261121T003823Z-screen-75c147/designs/0ae816f04c06", "0ae816f04c06"),
    ("fav001/favL__2in_c500_open115", "fav001_variants",
     "runs/20261125T204727Z-screen-02b4bf",
     "runs/20261125T204727Z-screen-02b4bf/designs/6552f5c8c536", "6552f5c8c536"),
)

#: Cases drawn in ``rx_reference_cases.png`` (matplotlib only).
PLOT_CASES = (
    "gate_a/fold_warm",
    "gate_a/ext_throat",
    "gate_a/r_osse",
    "fav001/FAV-001",
    "bb_h/h065",
)

NOT_DONE = (
    "no new solve, remesh, mesher run or GPU job",
    "no calibration, no measured reflectance and no impedance-tube measurement",
    "no IFFT, impulse response, ETC, CSD, group delay, causal localization or first-bounce claim",
    "no interpolation between samples and no extrapolation outside the stored grid",
    "no clipping of Re(z) or of the accepted-power proxy",
    "no port-mode verification: a surface cap is not a planar port",
    "no WP6 R1/R2, no broadband transient and no standards-compliance claim",
)


class MissingInputError(RuntimeError):
    """A required stored input (run directory / response) is absent."""


# ------------------------------------------------------------------ helpers


def _plain(value):
    if value is None or isinstance(value, (str, bool)):
        return value
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        number = float(value)
        return number if math.isfinite(number) else None
    if isinstance(value, np.ndarray):
        return [_plain(v) for v in value.tolist()]
    if isinstance(value, Path):
        return value.as_posix()
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return str(value)


def _num(value) -> str:
    if value is None:
        return ""
    number = float(value)
    return repr(number) if math.isfinite(number) else ""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _locate_design_dir(repo_root: Path, run_rel: str, design_hash: str) -> Path | None:
    run_dir = repo_root / run_rel
    for candidate in (
        run_dir / "designs" / design_hash,
        run_dir / "verify" / "designs" / design_hash,
        run_dir / "screen" / "designs" / design_hash,
    ):
        if candidate.is_dir():
            return candidate
    return None


def _inventory(repo_root: Path) -> list[dict]:
    entries: list[dict] = []
    for case_id, group, run_rel, design_rel, design_hash in GATE_A_TRIO:
        entries.append({
            "case_id": case_id,
            "group": group,
            "run_dir": run_rel,
            "design_dir": design_rel,
            "design_hash": design_hash,
            "source": "gate_a_evidence",
            "historical_j": None,
        })
    for job, run_rel, design_hash, historical_j in BBH_MANIFEST:
        entries.append({
            "case_id": f"bb_h/{job}",
            "group": "bb_h_sweep",
            "run_dir": run_rel,
            "design_dir": None,
            "design_hash": design_hash,
            "source": "plan_section_2_4",
            "historical_j": historical_j,
        })
    for case_id, group, run_rel, design_rel, design_hash in FAV_AND_VARIANTS:
        entries.append({
            "case_id": case_id,
            "group": group,
            "run_dir": run_rel,
            "design_dir": design_rel,
            "design_hash": design_hash,
            "source": "runs",
            "historical_j": None,
        })
    return entries


# ------------------------------------------------------------------ per-case


def _case_report(repo_root: Path, entry: dict) -> tuple[dict, list[dict]]:
    """Analyse one stored design; return (summary, long CSV rows)."""
    design_dir_rel = entry["design_dir"]
    design_dir = (
        repo_root / design_dir_rel
        if design_dir_rel is not None
        else _locate_design_dir(repo_root, entry["run_dir"], entry["design_hash"])
    )
    summary = {
        "case_id": entry["case_id"],
        "group": entry["group"],
        "run_dir": entry["run_dir"],
        "design_dir": None if design_dir is None else design_dir.relative_to(
            repo_root).as_posix(),
        "design_hash": entry["design_hash"],
        "source": entry["source"],
        "historical_j": entry["historical_j"],
        "status": "ok",
        "reason": None,
        "source_port_id": None,
        "measurement_id": None,
        "algorithm_version": REFLECTION_ALGORITHM_VERSION,
        "labels": dict(LABELS),
        "n_frequencies": None,
        "evaluation_band": None,
        "r_bands": None,
        "coverage": None,
        "ripple_candidates": None,
        "missing": [],
        "reasons": {},
    }

    if design_dir is None:
        summary["status"] = "[unresolved]"
        summary["reason"] = "design directory not found"
        return summary, [_unresolved_csv_row(entry, summary["reason"], summary["design_dir"])]
    response_path = design_dir / "response.npz"
    if not response_path.is_file():
        summary["status"] = "[unresolved]"
        summary["reason"] = "response.npz not found"
        return summary, [_unresolved_csv_row(entry, summary["reason"], summary["design_dir"])]

    try:
        response = load_response(response_path)
    except Exception as exc:  # noqa: BLE001 - report-only; a bad file is unresolved
        summary["status"] = "[unresolved]"
        summary["reason"] = f"response.npz unreadable ({type(exc).__name__}: {exc})"
        return summary, [_unresolved_csv_row(entry, summary["reason"], summary["design_dir"])]

    source = SourcePortSpec.from_response(response)
    spec = ReflectionMeasurementSpec(
        evaluation_band_hz=(450.0, 1800.0),
        plane_mode_verified=False,
        evidence_grade="sampled",
        provenance={
            "case_id": entry["case_id"],
            "run_dir": entry["run_dir"],
            "design_hash": entry["design_hash"],
        },
    )
    result = reflection_result(response, source, spec)

    summary.update({
        "source_port_id": result["source_port_id"],
        "measurement_id": result["measurement_id"],
        "n_frequencies": result["coverage"]["n_frequencies"],
        "evaluation_band": result["evaluation_band"],
        "r_bands": result["comparison_bands"],
        "coverage": result["coverage"],
        "ripple_candidates": result["ripple_candidates"],
        "missing": result["missing"],
        "reasons": result["reasons"],
        "power_reason": result["power_reason"],
    })

    rows: list[dict] = []
    freqs = result["freqs_hz"]
    for i, hz in enumerate(freqs):
        r_value = result["R"][i]
        x_value = result["X"][i]
        mismatch = result["reflection_mismatch"][i]
        accepted = result["accepted_power_proxy"][i]
        finite = r_value is not None and x_value is not None
        rows.append({
            "case_id": entry["case_id"],
            "group": entry["group"],
            "run_dir": entry["run_dir"],
            "design_dir": summary["design_dir"],
            "design_hash": entry["design_hash"],
            "freq_hz": hz,
            "R": r_value,
            "X": x_value,
            "reflection_mismatch": mismatch,
            "accepted_power_proxy": accepted,
            "support": "sampled_finite" if finite else "non_finite",
            "reason": None if finite else "non-finite stored z sample",
        })
    return summary, rows


def _unresolved_csv_row(entry: dict, reason: str, design_dir) -> dict:
    return {
        "case_id": entry["case_id"],
        "group": entry["group"],
        "run_dir": entry["run_dir"],
        "design_dir": design_dir,
        "design_hash": entry["design_hash"],
        "freq_hz": None,
        "R": None,
        "X": None,
        "reflection_mismatch": None,
        "accepted_power_proxy": None,
        "support": "[unresolved]",
        "reason": reason,
    }


# ------------------------------------------------------------------ report


def compute_report(repo_root: Path = REPO_ROOT) -> tuple[dict, list[dict]]:
    root = Path(repo_root).resolve()
    inventory = _inventory(root)
    summaries: list[dict] = []
    csv_rows: list[dict] = []
    for entry in inventory:
        summary, rows = _case_report(root, entry)
        summaries.append(summary)
        csv_rows.extend(rows)

    counts = {
        "cases": len(summaries),
        "resolved": sum(1 for s in summaries if s["status"] == "ok"),
        "unresolved": sum(1 for s in summaries if s["status"] != "ok"),
        "by_group": {},
    }
    for summary in summaries:
        group = summary["group"]
        bucket = counts["by_group"].setdefault(group, {"cases": 0, "resolved": 0,
                                                      "unresolved": 0})
        bucket["cases"] += 1
        if summary["status"] == "ok":
            bucket["resolved"] += 1
        else:
            bucket["unresolved"] += 1

    report = {
        "schema": SCHEMA,
        "command": COMMAND,
        "algorithm_version": REFLECTION_ALGORITHM_VERSION,
        "labels": dict(LABELS),
        "method": {
            "input": "stored response.npz z_throat (normalized specific impedance at a surface cap)",
            "mismatch": "|Gamma| = |(z - 1)/(z + 1)|, plane-wave reference only",
            "accepted_power_proxy": "1 - |Gamma|^2, not clipped",
            "power": "unit source velocity; repo default rho/c; see reflection_result",
            "interpolation": "none",
            "extrapolation": "none",
            "clipping": "none",
        },
        "inventory": inventory,
        "cases": summaries,
        "counts": counts,
        "not_done": list(NOT_DONE),
    }
    return report, csv_rows


# ------------------------------------------------------------------ writers

CSV_FIELDS = (
    "case_id", "group", "run_dir", "design_dir", "design_hash", "freq_hz", "R", "X",
    "reflection_mismatch", "accepted_power_proxy", "support", "reason",
)


def _csv_cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "True" if value else "False"
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        return _num(value)
    return str(value)


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=list(CSV_FIELDS), extrasaction="ignore",
            lineterminator="\n",
        )
        writer.writeheader()
        for row in rows:
            writer.writerow({field: _csv_cell(row.get(field)) for field in CSV_FIELDS})


def write_png(path: Path, report: dict) -> tuple[bool, str]:
    try:
        import matplotlib
        matplotlib.use("Agg", force=True)
        import matplotlib.pyplot as plt
    except Exception as exc:  # noqa: BLE001 - optional artefact
        return False, f"not generated: matplotlib unavailable ({type(exc).__name__}: {exc})"

    by_id = {case["case_id"]: case for case in report["cases"] if case["status"] == "ok"}
    fig, axes = plt.subplots(2, 1, figsize=(10.0, 7.0), sharex=True)
    plotted = 0
    for case_id in PLOT_CASES:
        case = by_id.get(case_id)
        if case is None:
            continue
        design_dir = REPO_ROOT / case["design_dir"]
        try:
            response = load_response(design_dir / "response.npz")
        except Exception:  # noqa: BLE001 - plot-only
            continue
        freqs = np.asarray(response.freqs_hz, dtype=float)
        z = np.asarray(response.z_throat, dtype=complex) if response.z_throat is not None \
            else np.full(freqs.shape, np.nan + 1j * np.nan)
        axes[0].semilogx(freqs, np.real(z), marker="o", markersize=3, linewidth=1.2,
                         label=case_id)
        axes[1].semilogx(freqs, np.imag(z), marker="o", markersize=3, linewidth=1.2,
                         label=case_id)
        plotted += 1
    if plotted == 0:
        plt.close(fig)
        return False, "not generated: no resolved stored responses"
    for ax in axes:
        ax.grid(True, which="both", alpha=0.25)
    axes[0].set_ylabel("R = Re(z)")
    axes[1].set_ylabel("X = Im(z)")
    axes[1].set_xlabel("frequency (Hz)")
    axes[0].set_title("R0 plane-wave reference proxy from stored z_throat (no measured reflectance)")
    axes[0].legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return True, "generated"


def _band_text(case: dict, name: str) -> tuple[str, str]:
    bands = case.get("r_bands") or {}
    band = bands.get(name) or {}
    return _num(band.get("min")), _num(band.get("min_hz"))


def write_readme(path: Path, report: dict, hashes: dict, terminal_lines: list[str]) -> None:
    inputs = []
    for entry in report["inventory"]:
        case = next(c for c in report["cases"] if c["case_id"] == entry["case_id"])
        inputs.append(
            "| `{case}` | {group} | `{run}` | `{design}` | `{hash}` | {status} |".format(
                case=entry["case_id"], group=entry["group"], run=entry["run_dir"],
                design=case["design_dir"] or "", hash=entry["design_hash"],
                status=case["status"],
            )
        )

    summary_rows = []
    for case in report["cases"]:
        rmin, rmin_hz = _band_text(case, "lf_450_1800")
        summary_rows.append(
            "| `{case}` | {n} | {rmin} | {rmin_hz} | {status} |".format(
                case=case["case_id"], n=_csv_cell(case["n_frequencies"]),
                rmin=rmin, rmin_hz=rmin_hz, status=case["status"],
            )
        )

    unresolved = [c for c in report["cases"] if c["status"] != "ok"]
    unresolved_text = (
        "none"
        if not unresolved
        else "\n".join(
            f"- `{c['case_id']}`: `[unresolved]` - {c['reason']}" for c in unresolved
        )
    )

    terminal_block = "\n".join(terminal_lines)

    text = """# WP6 R0 retrospective reflection diagnostics

CPU-only, retrospective, stored-response diagnostic. No solve, remesh, mesher, GPU job,
calibration or measurement was performed. This is **not** a measured reflectance and carries no
standards-compliance claim.

## Exact command

```powershell
{command}
```

## Evidence labels

- `[repo reported]` - run directories, design hashes and historical J frozen in the plan
  (section 2.4) and the Gate A evidence.
- `[replayed]` - R = Re(z), X = Im(z), `|Gamma| = |(z-1)/(z+1)|` and `1 - |Gamma|^2` computed
  from the stored `response.npz`.
- `[inferred]` - band coverage fractions and the descriptor interpretation; no physical
  reflection is inferred.
- `[unresolved]` - a missing run/design/response, a non-finite sample, or missing source data.

## Safety labels (every row)

`proxy_only=True`, `port_mode_verified=False`, `sparse_grid=True`, `impulse_available=False`.
A stored `z_throat` is a normalized specific impedance at a surface cap. A surface cap area is
not automatically a planar port area, so the result is a **plane-wave reference mismatch**, not
measured reflectance.

## Exact inputs `[repo reported]`

| Case | Group | Run dir | Design dir | Design hash | Status |
|---|---|---|---|---|---|
{inputs}

## Sampled R summary `[replayed]`

Minimum sampled `R = Re(z)` over the 450-1800 Hz band (no interpolation, no extrapolation):

| Case | n freqs | min R | at Hz | Status |
|---|---:|---:|---:|---|
{summary_rows}

Unresolved cases:

{unresolved}

## Actual terminal output

```text
{terminal_block}
```

## What was NOT done

- no new solve, no mesh, no GPU job and no calibration;
- no impulse response, ETC, CSD, group delay, causal localization or "first bounce";
- no measured reflectance and no standards-compliance claim;
- no interpolation between samples and no extrapolation outside the stored grid;
- no clipping of Re(z) or of the accepted-power proxy;
- no port-mode verification and no WP6 R1/R2.

## Outputs

- `reflection_table.csv` - long-format sampled R/X, mismatch and accepted-power proxy.
- `summary.json` - per-case band coverage, labels, missing fields and reasons.
- `rx_reference_cases.png` - {png_status}.
- File SHA-256: `reflection_table.csv` {csv_sha}; `summary.json` {json_sha}.
""".format(
        command=COMMAND,
        inputs="\n".join(inputs),
        summary_rows="\n".join(summary_rows),
        unresolved=unresolved_text,
        terminal_block=terminal_block,
        png_status=hashes["rx_reference_cases.png"]["status"],
        csv_sha=hashes["reflection_table.csv"]["sha256"],
        json_sha=hashes["summary.json"]["sha256"],
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# ------------------------------------------------------------------ CLI


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True,
                        help="output directory (all writes go here)")
    parser.add_argument("--skip-png", action="store_true",
                        help="skip rx_reference_cases.png (CSV/JSON are unaffected)")
    args = parser.parse_args(argv)

    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    report, csv_rows = compute_report(REPO_ROOT)

    csv_path = out / "reflection_table.csv"
    summary_path = out / "summary.json"
    readme_path = out / "README.md"
    png_path = out / "rx_reference_cases.png"

    write_csv(csv_path, csv_rows)

    write_sidecar(summary_path, _plain(report))

    hashes = {
        "reflection_table.csv": {"sha256": _sha256_file(csv_path),
                                 "bytes": csv_path.stat().st_size},
        "summary.json": {"sha256": _sha256_file(summary_path),
                         "bytes": summary_path.stat().st_size},
    }

    if args.skip_png:
        png_ok, png_status = False, "skipped by --skip-png"
    else:
        png_ok, png_status = write_png(png_path, report)
    hashes["rx_reference_cases.png"] = {"generated": bool(png_ok), "status": png_status}

    # Build the exact lines that are printed and embedded in README (same bytes).
    terminal_lines = [
        f"[reflection-r0] cases={report['counts']['cases']} "
        f"resolved={report['counts']['resolved']} "
        f"unresolved={report['counts']['unresolved']}",
        "[reflection-r0] labels proxy_only=True port_mode_verified=False "
        "sparse_grid=True impulse_available=False",
    ]
    for case in report["cases"]:
        if case["status"] == "ok":
            band = (case["r_bands"] or {}).get("lf_450_1800") or {}
            terminal_lines.append(
                f"[reflection-r0] {case['case_id']}: status=ok "
                f"n_frequencies={case['n_frequencies']} "
                f"min_R={_num(band.get('min'))} "
                f"min_R_hz={_num(band.get('min_hz'))}"
            )
        else:
            terminal_lines.append(
                f"[reflection-r0] {case['case_id']}: status=[unresolved] "
                f"reason={case['reason']}"
            )
    terminal_lines.append(
        f"[reflection-r0] wrote {out.as_posix()}/reflection_table.csv, "
        f"summary.json, README.md; png={png_status}"
    )

    write_readme(readme_path, report, hashes, terminal_lines)
    for line in terminal_lines:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
