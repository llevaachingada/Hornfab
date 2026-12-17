"""Seed/best/median optimizer-efficacy summary per run (from run.json + search.ndjson)."""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]

RUNS = [
    ("home_fad467", "20261209T204746Z-screen-fad467"),
    ("home_cb8e6f", "20261210T081511Z-screen-cb8e6f"),
    ("home_ad8ae2", "20261211T002017Z-screen-ad8ae2"),
    ("home_b5551e", "20261211T003653Z-screen-b5551e"),
    ("home_24eb2d", "20261211T011003Z-screen-24eb2d"),
    ("home_0b19f9", "20261211T015220Z-screen-0b19f9"),
    ("home_c0ec91", "20261211T022459Z-screen-c0ec91"),
    ("home_f95f7c", "20261211T144842Z-screen-f95f7c"),
    ("compact_cl1", "20261212T033943Z-screen-e1d1be"),
    ("compact_cl3", "20261212T060645Z-screen-54599b"),
]


def main():
    out = []
    for label, run in RUNS:
        d = ROOT / "runs" / run
        rj = json.loads((d / "run.json").read_text(encoding="utf-8"))
        seed = rj.get("seed") or {}
        st = (seed.get("terms") or {})
        rows = []
        with (d / "search.ndjson").open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                t = r.get("terms") or {}
                rows.append((r, t))
        ok = [(r, t) for r, t in rows if r.get("ok")]
        def val(t, k):
            v = t.get(k)
            try:
                return float(v)
            except (TypeError, ValueError):
                return None
        Fs = [val(t, "fit_A1") for _, t in ok if val(t, "fit_A1") is not None]
        Js = [val(t, "J_v11") for _, t in ok if val(t, "J_v11") is not None]
        Ws = [val(t, "w1_worst_rms_deg") for _, t in ok if val(t, "w1_worst_rms_deg") is not None]
        best = (rj.get("best") or {})
        # best by F among rows if present, else recorded best
        if Fs:
            bi = min(range(len(ok)), key=lambda i: val(ok[i][1], "fit_A1") if val(ok[i][1], "fit_A1") is not None else 1e9)
            br, bt = ok[bi]
            bestF = val(bt, "fit_A1")
            bestW = val(bt, "w1_worst_rms_deg")
            bestHash = br.get("design_hash")
        else:
            bestF = bestW = None
            bestHash = best.get("design_hash")
        rec = {
            "label": label, "run": run, "family": rj.get("family"), "mode": rj.get("mode"),
            "status": rj.get("status"), "budget": rj.get("budget"), "rows": len(rows), "ok": len(ok),
            "seed_hash": seed.get("design_hash"), "seed_F": val(st, "fit_A1"),
            "seed_J": val(st, "J_v11"), "seed_worst": val(st, "w1_worst_rms_deg"),
            "best_hash": bestHash, "best_F": bestF, "best_J": Js and min(Js),
            "best_worst": bestW,
            "median_F": statistics.median(Fs) if Fs else None,
            "min_F": min(Fs) if Fs else None,
            "median_worst": statistics.median(Ws) if Ws else None,
            "n_F": len(Fs), "n_W": len(Ws),
            "resumes": len(rj.get("resumes") or []),
        }
        out.append(rec)
        print(json.dumps(rec, default=str))
    OUT = Path(__file__).resolve().parents[1] / "data"
    (OUT / "optimizer_efficacy.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
