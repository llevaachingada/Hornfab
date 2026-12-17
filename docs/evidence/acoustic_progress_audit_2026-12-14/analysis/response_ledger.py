"""Build response_ledger.csv and refusal/unmatched tables from the frozen replay JSON (read-only)."""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DATA = HERE / "data"
MONTH_START = "2026-11-14"


def fl(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def main():
    payload = json.loads((DATA / "w1_replay_all.json").read_text(encoding="utf-8"))
    rows = payload["rows"]
    out = []
    for r in rows:
        h = r.get("design_hash")
        if not h:
            continue
        load = r.get("loading") or {}
        out.append({
            "run": r.get("run"),
            "design_hash": h,
            "physical_key": r.get("physical_key"),
            "profile_id": r.get("profile_id"),
            "fidelity": r.get("fidelity"),
            "family": r.get("family"),
            "typology": r.get("typology"),
            "lineage": r.get("lineage"),
            "brief_name": r.get("brief_name"),
            "brief_hash": r.get("brief_hash"),
            "implementation_sha256": r.get("implementation_sha256"),
            "status": r.get("status"),
            "reason": r.get("reason"),
            "h_mean_deg": fl(r.get("h_mean_deg")),
            "h_rms_deg": fl(r.get("h_rms_deg")),
            "v_mean_deg": fl(r.get("v_mean_deg")),
            "v_rms_deg": fl(r.get("v_rms_deg")),
            "worst_rms_deg": fl(r.get("worst_rms_deg")),
            "loading_700_900_min": fl(load.get("re_z_700_900_min")),
            "loading_at_900": fl(load.get("re_z_at_900")),
            "loading_status": load.get("status"),
            "recorded_f": fl(r.get("recorded_f")),
            "recorded_w1_worst": fl(r.get("recorded_w1_worst")),
            "dims_mm": "x".join(f"{v:.1f}" for v in (r.get("dims_mm") or [])) or "",
            "dims_source": r.get("dims_source"),
            "corridor_ok": (fl(r.get("h_mean_deg")) is not None and 75 <= fl(r.get("h_mean_deg")) <= 85
                            and fl(r.get("v_mean_deg")) is not None and 45 <= fl(r.get("v_mean_deg")) <= 55),
            "within_4deg": (fl(r.get("worst_rms_deg")) is not None and fl(r.get("worst_rms_deg")) <= 4.0),
        })
    fields = list(out[0].keys())
    with (DATA / "response_ledger.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    print("response rows", len(out))
    print("status", Counter(r["status"] for r in out))
    print("fidelity", Counter(r["fidelity"] for r in out))
    print("corridor_ok", sum(1 for r in out if r["corridor_ok"]), "within_4deg", sum(1 for r in out if r["within_4deg"]))

    # refusals / unsupported by reason and by run
    ref_rows = []
    counts = Counter()
    for r in out:
        if r["status"] != "valid":
            reason = (r["reason"] or r["status"] or "").split(";")[0].strip()
            counts[(r["status"], reason)] += 1
    with (DATA / "unmatched_refusals.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["status", "reason", "count"])
        for (status, reason), n in counts.most_common():
            w.writerow([status, reason, n])
            ref_rows.append((status, reason, n))
    print("refusal groups", len(ref_rows))


if __name__ == "__main__":
    main()
