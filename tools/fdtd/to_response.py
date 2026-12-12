"""HornFab-shaped response and ``hf_report_v1`` comparison for the Lane B spike.

BEM-side module (canonical ``.venv`` + worktree ``PYTHONPATH``).  It builds a
``Response``-shaped object from the far-field complex pressure, compares per-frequency
H/V -6 dB widths with a reference (BEAT ``hf_ext``), and runs Lane A's
``hornlab_search.metrics.hf_report.compute``.

Width definitions are the repo's two public, distinct ones -- never conflated:

* :func:`hornlab_search.metrics.pattern_quality.connected_main_lobe` -- the
  boresight-connected interval ending at the FIRST crossing on each side; this is the
  ``home_measurement`` kernel's definition and the primary delta reported here;
* :func:`hornlab_search.metrics.pattern_quality.legacy_outermost_width` -- the legacy
  OUTERMOST crossing pair; reported as a diagnostic only.

A missing width is ``None`` with a status, never a number.  ``hf_report.compute`` is
pure and report-only; the FDTD response is always the single stacked HF response, so the
profile's per-band DOF/provenance guards do not apply to it.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

__all__ = [
    "P_REF_PA", "DB_FLOOR", "ResponseShaped", "build_response", "load_response_npz",
    "load_far_field", "stack_reference", "width_table", "score", "main",
]

P_REF_PA = 20.0e-6
DB_FLOOR = -120.0
_FREQ_RTOL = 1e-9


@dataclass(frozen=True)
class ResponseShaped:
    """The five fields ``hf_report`` requires, plus optional provenance.

    ``hf_report._is_response`` checks exactly ``freqs_hz``, ``h_angles_deg``,
    ``v_angles_deg``, ``spl_h_db`` and ``spl_v_db``; ``backend`` and ``meta`` are read
    only through ``getattr``.
    """

    freqs_hz: np.ndarray
    h_angles_deg: np.ndarray
    v_angles_deg: np.ndarray
    spl_h_db: np.ndarray
    spl_v_db: np.ndarray
    backend: str = ""
    meta: dict[str, Any] = field(default_factory=dict)


def _require(arrays: dict, keys, where: str) -> None:
    missing = [k for k in keys if k not in arrays]
    if missing:
        raise ValueError(f"{where}: missing array(s) {missing}")


def load_response_npz(path: str | Path) -> ResponseShaped:
    """Load a stored ``Response`` npz (legacy run or Lane A band response)."""
    data = np.load(Path(path), allow_pickle=False)
    keys = ("freqs_hz", "h_angles_deg", "v_angles_deg", "spl_h_db", "spl_v_db")
    _require(data.files, keys, f"to_response: {path}")
    backend = ""
    if "backend" in data.files:
        try:
            backend = str(np.asarray(data["backend"]).reshape(-1)[0])
        except (IndexError, TypeError):
            backend = ""
    meta: dict[str, Any] = {"source_path": str(path)}
    if "meta" in data.files:
        try:
            raw = np.asarray(data["meta"]).reshape(-1)[0]
            decoded = json.loads(str(raw))
            if isinstance(decoded, dict):
                meta.update(decoded)
        except (ValueError, TypeError, IndexError):
            pass
    return ResponseShaped(
        freqs_hz=np.asarray(data["freqs_hz"], dtype=float),
        h_angles_deg=np.asarray(data["h_angles_deg"], dtype=float),
        v_angles_deg=np.asarray(data["v_angles_deg"], dtype=float),
        spl_h_db=np.asarray(data["spl_h_db"], dtype=float),
        spl_v_db=np.asarray(data["spl_v_db"], dtype=float),
        backend=backend, meta=meta)


def load_far_field(path: str | Path) -> dict:
    data = np.load(Path(path), allow_pickle=False)
    keys = ("freqs_hz", "h_angles_deg", "v_angles_deg", "p_h", "p_v")
    _require(data.files, keys, f"to_response: {path}")
    return {k: np.asarray(data[k]) for k in data.files}


def build_response(far_field: dict, *, backend: str = "", meta: dict | None = None) -> ResponseShaped:
    """dB SPL cuts from the complex far-field pressures.

    The source is an ideal piston with an arbitrary velocity amplitude, so the absolute
    level is arbitrary; widths and the on-axis relative level are unaffected (``hf_report``
    normalises the on-axis sample per frequency).
    """
    f = np.asarray(far_field["freqs_hz"], dtype=float)
    h_ang = np.asarray(far_field["h_angles_deg"], dtype=float)
    v_ang = np.asarray(far_field["v_angles_deg"], dtype=float)
    p_h = np.asarray(far_field["p_h"], dtype=np.complex128)
    p_v = np.asarray(far_field["p_v"], dtype=np.complex128)
    if p_h.shape != (f.size, h_ang.size) or p_v.shape != (f.size, v_ang.size):
        raise ValueError(
            "to_response: far-field shapes do not match the frequency/angle grids; got "
            f"{p_h.shape}, {p_v.shape} for {f.size} x ({h_ang.size}, {v_ang.size})")
    with np.errstate(divide="ignore", invalid="ignore"):
        spl_h = 20.0 * np.log10(np.abs(p_h) / P_REF_PA)
        spl_v = 20.0 * np.log10(np.abs(p_v) / P_REF_PA)
    meta_out = {"p_ref_pa": P_REF_PA, "level_note": "absolute level is source-amplitude "
                "dependent; an ideal piston with arbitrary velocity was used"}
    if meta:
        meta_out.update(meta)
    return ResponseShaped(freqs_hz=f, h_angles_deg=h_ang, v_angles_deg=v_ang,
                          spl_h_db=spl_h, spl_v_db=spl_v, backend=str(backend),
                          meta=meta_out)


def _same_grid(a: np.ndarray, b: np.ndarray) -> bool:
    return a.shape == b.shape and np.allclose(a, b, rtol=_FREQ_RTOL, atol=1e-9)


def stack_reference(responses: list[ResponseShaped], *, keep: str = "first") -> ResponseShaped:
    """Concatenate band responses, keeping ONE value per duplicated seam frequency.

    Mirrors ``hf_extension.stack_responses``' dedup rule without importing the solver: a
    duplicate frequency is kept from the earlier band (``keep='first'``).  Angle grids
    must agree.
    """
    responses = [r for r in responses if r is not None]
    if not responses:
        raise ValueError("to_response: no reference responses to stack")
    if len(responses) == 1:
        return responses[0]
    h_ang = np.asarray(responses[0].h_angles_deg, dtype=float)
    v_ang = np.asarray(responses[0].v_angles_deg, dtype=float)
    freqs: list[float] = []
    rows_h: list[np.ndarray] = []
    rows_v: list[np.ndarray] = []
    for resp in responses:
        if not (_same_grid(np.asarray(resp.h_angles_deg, dtype=float), h_ang)
                and _same_grid(np.asarray(resp.v_angles_deg, dtype=float), v_ang)):
            raise ValueError("to_response: reference angle grids differ between bands")
        for i, f in enumerate(np.asarray(resp.freqs_hz, dtype=float)):
            if freqs and abs(f - freqs[-1]) <= _FREQ_RTOL * max(1.0, abs(f)):
                continue
            if freqs and f < freqs[-1]:
                raise ValueError("to_response: reference frequencies are not ascending")
            freqs.append(float(f))
            rows_h.append(np.asarray(resp.spl_h_db, dtype=float)[i])
            rows_v.append(np.asarray(resp.spl_v_db, dtype=float)[i])
    return ResponseShaped(freqs_hz=np.asarray(freqs, dtype=float), h_angles_deg=h_ang,
                          v_angles_deg=v_ang, spl_h_db=np.asarray(rows_h),
                          spl_v_db=np.asarray(rows_v), backend="reference_stack",
                          meta={"stacked_from": [r.meta.get("source_path", "") for r in responses]})


def _cut_widths(angles, spl_row, drop_db: float) -> dict:
    from hornlab_search.metrics.pattern_quality import (connected_main_lobe,
                                                        legacy_outermost_width)
    connected = connected_main_lobe(angles, spl_row, drop_db)
    outermost = legacy_outermost_width(angles, spl_row, drop_db)
    return {
        "connected_width_deg": connected["width_deg"],
        "connected_status": connected["status"],
        "connected_island_count": connected.get("island_count"),
        "outermost_width_deg": outermost["width_deg"],
        "outermost_status": outermost["status"],
    }


def width_table(fdtd: ResponseShaped, reference: ResponseShaped, *,
                drop_db: float = 6.0) -> list[dict]:
    """Per-frequency H/V -6 dB width deltas (FDTD minus reference).

    The two responses must share the frequency grid; the caller evaluates the FDTD at the
    reference frequencies.  ``delta`` is ``None`` when either width is missing.
    """
    f_fdtd = np.asarray(fdtd.freqs_hz, dtype=float)
    f_ref = np.asarray(reference.freqs_hz, dtype=float)
    if not _same_grid(f_fdtd, f_ref):
        raise ValueError(
            "to_response: FDTD and reference frequency grids differ; evaluate the FDTD at "
            f"the reference frequencies (got {f_fdtd.tolist()} vs {f_ref.tolist()})")
    if not (_same_grid(np.asarray(fdtd.h_angles_deg, dtype=float),
                       np.asarray(reference.h_angles_deg, dtype=float))
            and _same_grid(np.asarray(fdtd.v_angles_deg, dtype=float),
                           np.asarray(reference.v_angles_deg, dtype=float))):
        raise ValueError("to_response: FDTD and reference angle grids differ")
    rows: list[dict] = []
    for i, f in enumerate(f_fdtd):
        row: dict[str, Any] = {"hz": float(f)}
        for plane, spl_fdtd, spl_ref, angles in (
                ("h", fdtd.spl_h_db, reference.spl_h_db, fdtd.h_angles_deg),
                ("v", fdtd.spl_v_db, reference.spl_v_db, fdtd.v_angles_deg)):
            wf = _cut_widths(angles, np.asarray(spl_fdtd[i], dtype=float), drop_db)
            wr = _cut_widths(angles, np.asarray(spl_ref[i], dtype=float), drop_db)
            delta = None
            if wf["connected_width_deg"] is not None and wr["connected_width_deg"] is not None:
                delta = float(wf["connected_width_deg"] - wr["connected_width_deg"])
            outer_delta = None
            if wf["outermost_width_deg"] is not None and wr["outermost_width_deg"] is not None:
                outer_delta = float(wf["outermost_width_deg"] - wr["outermost_width_deg"])
            row[plane] = {
                "fdtd": wf, "reference": wr,
                "delta_connected_deg": delta,
                "delta_outermost_deg": outer_delta,
            }
        rows.append(row)
    return rows


def score(fdtd: ResponseShaped, legacy: ResponseShaped | None, *, epw_a: float,
          epw_b: float) -> dict:
    """Run Lane A's ``hf_report.compute`` with the FDTD response as the HF response."""
    from hornlab_search.metrics import hf_report
    from hornlab_search.search.hf_profiles import hf18k_ext_draft
    profile = hf18k_ext_draft(float(epw_a), float(epw_b))
    return hf_report.compute(legacy, fdtd, profile)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="FDTD response, widths and hf_report")
    parser.add_argument("--far-field", required=True)
    parser.add_argument("--legacy", default=None, help="legacy <= 8 kHz response .npz")
    parser.add_argument("--reference", action="append", default=[],
                        help="BEAT hf_ext band response .npz (repeatable)")
    parser.add_argument("--epw-a", type=float, default=None)
    parser.add_argument("--epw-b", type=float, default=None)
    parser.add_argument("--fidelity", default=None,
                        help="fidelity label, e.g. fdtd_kwave_ppw4")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    far = load_far_field(args.far_field)
    fdtd = build_response(far, backend=args.fidelity or "",
                          meta={"fidelity": args.fidelity or "",
                                "far_field_path": str(args.far_field)})
    out: dict[str, Any] = {
        "fidelity": args.fidelity,
        "response": {
            "freqs_hz": fdtd.freqs_hz.tolist(),
            "h_angles_deg": fdtd.h_angles_deg.tolist(),
            "v_angles_deg": fdtd.v_angles_deg.tolist(),
            "shape_h": list(fdtd.spl_h_db.shape),
            "shape_v": list(fdtd.spl_v_db.shape),
        },
        "width_deltas": None,
        "hf_report": None,
    }
    reasons: list[str] = []
    if args.reference:
        refs = [load_response_npz(p) for p in args.reference]
        reference = stack_reference(refs)
        if _same_grid(np.asarray(fdtd.freqs_hz, dtype=float),
                      np.asarray(reference.freqs_hz, dtype=float)):
            out["width_deltas"] = width_table(fdtd, reference)
        else:
            reasons.append("FDTD and reference frequency grids differ; width deltas skipped")
    else:
        reasons.append("no --reference response; width deltas skipped")
    if args.legacy and args.epw_a is not None and args.epw_b is not None:
        legacy = load_response_npz(args.legacy)
        out["hf_report"] = score(fdtd, legacy, epw_a=args.epw_a, epw_b=args.epw_b)
    elif args.legacy:
        reasons.append("hf_report skipped: --epw-a and --epw-b are required")
    else:
        reasons.append("hf_report skipped: no --legacy response")
    out["reasons"] = reasons
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n",
                        encoding="utf-8")
    print(f"RESULT_RESPONSE status=ok n_freqs={fdtd.freqs_hz.size} "
          f"n_angles={fdtd.h_angles_deg.size} hf_report={out['hf_report'] is not None} "
          f"width_deltas={out['width_deltas'] is not None} out={out_path}")
    if reasons:
        print("RESULT_RESPONSE reasons=" + "; ".join(reasons))
    return 0


if __name__ == "__main__":
    sys.exit(main())
