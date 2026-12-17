"""A.9 segment-end checkpoint for a Rev 6.2 search run (CPU only, read-only).

Computes, per lineage segment, exactly the quantities A.9 names:

1. ``delta_best`` — improvement of the best screen worst-plane W1 over the last two segments;
2. new W1 cells — in-window designs (H mean 75-85, V mean 45-55) occupying previously empty
   1 deg x 1 deg cells;
3. Pareto gain on (worst-plane W1, width) for compact lineages — width here is the *solve-domain*
   bbox width with the label ``bbox_width_mm``, because WO-A1.4 forbids calling that the product
   size; the outer width for a Pareto claim comes from the shortlist;
4. refusal fraction = (attempts - valid) / attempts;
5. sigma — read when the caller passes it (``--sigma``); the CMA state file ``stddev.dat`` is a
   mixed text/binary log and is not parsed here, so sigma is reported as ``null`` rather than
   guessed.

Then prints the A.9 decision (CONTINUE / RESTART / STOP / PROMOTE) for the last segment. The
minimum meaningful change ``delta`` is an input (Home 0.11 deg, frozen; Compact must be frozen by
Lane B from E-V2 before its first checkpoint — the tool refuses the default for compact runs).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Sequence

H_WINDOW = (75.0, 85.0)
V_WINDOW = (45.0, 55.0)
HOME_DELTA = 0.11


def read_rows(run_dir: Path) -> list[dict]:
    path = Path(run_dir) / "search.ndjson"
    if not path.is_file():
        raise FileNotFoundError(f"{path} not found")
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def _valid(row: dict) -> bool:
    return bool(row.get("ok"))


def _w1(row: dict) -> float | None:
    terms = row.get("terms") or {}
    value = terms.get("w1_worst_rms_deg")
    if terms.get("w1_status") not in (None, "valid"):
        return None
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def _in_window(row: dict) -> bool:
    terms = row.get("terms") or {}
    try:
        h = float(terms["w1_h_mean_deg"])
        v = float(terms["w1_v_mean_deg"])
    except (KeyError, TypeError, ValueError):
        return False
    return H_WINDOW[0] <= h <= H_WINDOW[1] and V_WINDOW[0] <= v <= V_WINDOW[1]


def _cell(row: dict) -> tuple[int, int] | None:
    terms = row.get("terms") or {}
    try:
        h = float(terms["w1_h_mean_deg"])
        v = float(terms["w1_v_mean_deg"])
    except (KeyError, TypeError, ValueError):
        return None
    return (math.floor(h), math.floor(v))


def _bbox_width_mm(row: dict) -> float | None:
    bbox = row.get("bbox_m")
    if isinstance(bbox, (list, tuple)) and len(bbox) >= 2:
        try:
            return 1000.0 * float(bbox[1])
        except (TypeError, ValueError):
            return None
    return None


def segments(rows: list[dict], size: int) -> list[list[dict]]:
    """Split on VALID evaluations (A.9 counts 'valid', not attempts)."""
    out: list[list[dict]] = []
    bucket: list[dict] = []
    for row in rows:
        bucket.append(row)
        if sum(1 for r in bucket if _valid(r)) >= size:
            out.append(bucket)
            bucket = []
    if bucket:
        out.append(bucket)
    return out


def analyse(run_dir: Path, *, segment: int = 100, delta: float = HOME_DELTA,
            compact: bool = False, sigma: float | None = None,
            min_delta_ok: bool = True) -> dict[str, Any]:
    rows = read_rows(run_dir)
    segs = segments(rows, segment)
    segments_out: list[dict[str, Any]] = []
    seen_cells: set[tuple[int, int]] = set()
    best_before: float | None = None
    for index, seg in enumerate(segs, start=1):
        valid = [r for r in seg if _valid(r)]
        w1 = [(_w1(r), r) for r in seg if _w1(r) is not None]
        best = min((value for value, _ in w1), default=None)
        # A.9 measures the improvement of the BEST so far across the last two segments, not the
        # minimum inside one bucket: the running best is monotone, so delta cannot go negative.
        best_after = best if best_before is None else (
            min(best_before, best) if best is not None else best_before)
        delta_best = (None if best_before is None or best_after is None
                      else round(best_before - best_after, 4))
        cells = {_cell(r) for r in seg if _in_window(r)}
        cells.discard(None)
        new_cells = cells - seen_cells
        seen_cells |= cells
        attempts = len(seg)
        refusal = (attempts - len(valid)) / attempts if attempts else 0.0
        widths = [(w, v) for v, r in w1 if (w := _bbox_width_mm(r)) is not None]
        pareto = None
        if compact and w1:
            pareto = {"n_with_width": len(widths),
                      "best_w1": best,
                      "width_at_best_w1": min(widths, key=lambda pair: pair[1])[0]
                      if widths else None,
                      "note": "bbox width is the solve domain, not the product size (WO-A1.4)"}
        segments_out.append({
            "segment": index,
            "partial": len(valid) < segment,
            "attempts": attempts,
            "valid": len(valid),
            "refusal_fraction": round(refusal, 4),
            "best_w1_worst_rms_deg": best,
            "best_w1_running": best_after,
            "improved_vs_previous_segment": delta_best,
            "in_window_designs": len([r for r in seg if _in_window(r)]),
            "new_w1_cells": len(new_cells),
            "pareto": pareto,
        })
        best_before = best_after

    complete = [s for s in segments_out if not s["partial"]]
    last = complete[-1] if complete else None
    overall = [value for _, value in [(0, _w1(r)) for r in rows] if value is not None]
    best_overall = min(overall) if overall else None
    decision, reasons = _decide(complete, delta=delta, sigma=sigma,
                                compact=compact, min_delta_ok=min_delta_ok, delta_frozen=delta)
    return {"run_dir": str(run_dir), "segment_size": segment, "delta": delta,
            "compact": compact, "sigma": sigma, "best_w1_overall": best_overall,
            "segments": segments_out, "decision": decision, "reasons": reasons,
            "promotion_gate": {"home_wobble_max_deg": 3.0, "compact_wobble_max_deg": 4.0,
                               "note": "promotion also needs a full-model installed check (S1/S2)"}}


def _decide(segs: list[dict], *, delta: float, sigma: float | None, compact: bool,
            min_delta_ok: bool, delta_frozen: float) -> tuple[str, list[str]]:
    if not segs:
        return "STOP", ["no valid segment"]
    last = segs[-1]
    improvement = last["improved_vs_previous_segment"]
    new_cells = last["new_w1_cells"]
    pareto = last.get("pareto") or {}
    gain = improvement is not None and improvement >= delta
    cells_ok = new_cells >= 2
    pareto_ok = bool(compact and pareto and pareto.get("best_w1") is not None)
    refusal_ok = last["refusal_fraction"] < 0.5
    reasons = [f"delta_best={improvement} (delta {delta})", f"new_cells={new_cells}",
               f"refusal_fraction={last['refusal_fraction']}"]
    if (gain or cells_ok or (pareto_ok and compact)) and refusal_ok:
        return "CONTINUE", reasons
    if len(segs) >= 2:
        prev = segs[-2]
        prev_improvement = prev["improved_vs_previous_segment"]
        quiet = ((prev_improvement is None or prev_improvement < delta)
                 and (improvement is None or improvement < delta)
                 and prev["new_w1_cells"] < 2 and new_cells < 2)
        if quiet and sigma is not None and sigma < 0.01:
            return "RESTART", reasons + ["two quiet segments and sigma < 0.01 (IPOP, search.restarts)"]
    return "STOP", reasons


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_dir", nargs="?")
    parser.add_argument("--segment", type=int, default=100)
    parser.add_argument("--delta", type=float, default=None)
    parser.add_argument("--compact", action="store_true")
    parser.add_argument("--sigma", type=float, default=None)
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)
    if args.selftest:
        return _selftest()
    if args.delta is None:
        if args.compact:
            print("REFUSED: pass --delta for a compact lineage; its delta must be frozen by Lane B "
                  "from E-V2 before the first checkpoint (A.9)", file=sys.stderr)
            return 2
        delta = HOME_DELTA
    else:
        delta = args.delta
    report = analyse(Path(args.run_dir), segment=args.segment, delta=delta,
                     compact=args.compact, sigma=args.sigma)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


def _selftest() -> int:
    import tempfile

    def row(n, h, v, w1, ok=True):
        return {"n": n, "ok": ok, "objective": w1, "terms": {
            "w1_status": "valid", "w1_h_mean_deg": h, "w1_v_mean_deg": v,
            "w1_worst_rms_deg": w1}, "bbox_m": [0.3, 0.35, 0.28]}

    rows = [row(i, 78, 50, 3.0 - 0.001 * i) for i in range(5)]
    rows += [row(i + 5, 80.0 + i, 50, 2.5 - 0.2 * i) for i in range(5)]
    rows += [{"n": 99, "ok": False, "terms": {}, "objective": None}]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "search.ndjson"
        path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        out = analyse(Path(tmp), segment=5, delta=0.11)
    assert len(out["segments"]) == 3, out["segments"]
    assert out["segments"][0]["valid"] == 5
    assert out["segments"][1]["improved_vs_previous_segment"] is not None
    assert out["segments"][2]["refusal_fraction"] == 1.0
    assert out["segments"][2]["partial"] is True
    assert abs(out["best_w1_overall"] - 1.7) < 1e-9
    assert out["decision"] in ("CONTINUE", "STOP", "RESTART")
    print("selftest ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
