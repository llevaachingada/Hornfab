"""Frozen-cohort builder: stored design rows -> audited v11 term breakdown.

Reads ONLY stored artefacts (no solver, no cache writes). For each `run_dir:design_hash`:
  * the authoritative ndjson row (objective, terms, mesh/solve hashes, cached flag, bbox, dofs),
  * `run.json` (resolved config, objective version, brief identity),
  * the run config's objective weights through `gui/data_breakdown.score_breakdown` (the same
    dispatch the GUI uses), never a hand-written sum.

Audit per row: `terms.total` must equal the stored `objective`; the breakdown's weighted sum plus
unattributed must equal J. A mismatch is reported, not repaired.

Usage:
  python tools/ath_benchmark/cohort.py --spec RUN:DESIGN [--spec ...] --out DIR
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from hornlab_search.gui.data_breakdown import score_breakdown  # noqa: E402


def load_row(run_dir: Path, design: str) -> dict:
    rows = [json.loads(ln) for ln in (run_dir / "search.ndjson").read_text(encoding="utf-8").splitlines() if ln.strip()]
    hits = [r for r in rows if r.get("design_hash") == design]
    if not hits:
        raise KeyError(f"{design} not in {run_dir}/search.ndjson")
    # A design can appear more than once (cached repeats); the last row is the freshest record.
    return hits[-1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", action="append", required=True, metavar="RUN:DESIGN")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    out_rows, audits = [], []
    for spec in args.spec:
        run_raw, design = spec.rsplit(":", 1)
        run_dir = Path(run_raw)
        row = load_row(run_dir, design)
        run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
        cfg = run.get("config") or {}
        version = int(run.get("objective_version") or cfg.get("objective", {}).get("version") or 0)
        terms = row.get("terms") or {}

        j = float(row["objective"])
        total = float(terms.get("total", float("nan")))
        br = score_breakdown(cfg, version, terms, terms)
        contributions = {}
        if br.get("available"):
            for r in br["rows"]:
                if r["key"] == "unattributed":
                    contributions["unattributed"] = r["best"]
                else:
                    contributions[r["key"]] = r["best"]
        s = float(sum(v for v in contributions.values() if v is not None))
        audit = {
            "spec": spec,
            "J": j,
            "terms_total": total,
            "total_matches_J": abs(total - j) <= 1e-9,
            "breakdown_sum": s,
            "sum_matches_J": abs(s - j) <= 1e-9,
            "breakdown_available": bool(br.get("available")),
        }
        audits.append(audit)

        freqs = (row.get("metrics") or {}).get("freqs_hz") or []
        out_rows.append(
            {
                "spec": spec,
                "design_hash": design,
                "config_name": run.get("config_name"),
                "brief": (cfg.get("brief") or {}).get("name"),
                "objective_version": version,
                "J": j,
                "n_freqs": len(freqs),
                "cached": row.get("cached"),
                "mesh_hash": row.get("mesh_hash"),
                "solve_hash": row.get("solve_hash"),
                "n_dof": row.get("n_dof"),
                "bbox_m": row.get("bbox_m"),
                "eval_n": row.get("n"),
                **{f"raw_{k}": v for k, v in terms.items()},
                **{f"contrib_{k}": v for k, v in contributions.items()},
            }
        )

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "cohort.json").write_text(json.dumps(out_rows, indent=2), encoding="utf-8")
    (args.out / "cohort_audit.json").write_text(json.dumps(audits, indent=2), encoding="utf-8")
    keys = sorted({k for r in out_rows for k in r})
    with (args.out / "cohort.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(out_rows)
    print(json.dumps(audits, indent=2))
    bad = [a for a in audits if not a["sum_matches_J"] or not a["total_matches_J"]]
    if bad:
        print(f"AUDIT FAILURES: {len(bad)}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
