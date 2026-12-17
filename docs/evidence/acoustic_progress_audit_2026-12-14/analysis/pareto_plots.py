"""Pareto scatter and candidate curve overlays for the acoustic progress audit (CPU, read-only).

Outputs in data/plots/:
  pareto_F_worst.png     F vs worst-plane RMS (month designs with home_w1_v1 F)
  pareto_width_worst.png mouth width vs worst-plane RMS by cohort
  curves_hv.png          H/V -6 dB bandwidth vs frequency for named candidates, corridor shaded
  curves_di.png          DI vs frequency for the same candidates
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DATA = Path(__file__).resolve().parents[1] / "data"
PLOTS = DATA / "plots"

CANDIDATES = [
    # label, run, hash
    ("Home finalist e914", "20261211T144842Z-screen-f95f7c", "e914a2d42736"),
    ("Home alt 0e53", "20261211T144842Z-screen-f95f7c", "0e53d881a4a2"),
    ("Old 570c (Nov16 v7)", "20261116T145634Z-screen-e4c778", "570c5fce85a0"),
    ("Old 4b1c (Nov16)", "20261116T093400Z-screen-56681d", "4b1ce3e8b146"),
    ("RX 34c1 (Dec01)", "20261201T002755Z-screen-4fbb0f", "34c1edbce8ec"),
    ("Compact 0bd4", "20261212T033943Z-screen-e1d1be", "0bd4e9795ca3"),
]


def fl(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def find_metrics(run, h):
    for p in (ROOT / "runs" / run / "designs" / h / "metrics.json",
              ROOT / "runs" / run / "verify" / "designs" / h / "metrics.json"):
        if p.exists():
            return p
    return None


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    PLOTS.mkdir(parents=True, exist_ok=True)

    designs = list(csv.DictReader((DATA / "cohort_designs.csv").open(encoding="utf-8")))
    valid = [d for d in designs if d["status"] == "valid" and fl(d["worst_rms_deg"]) is not None]
    month = [d for d in valid if d["cohort"] in ("m1_1114_1124", "m2_1125_1129", "w1_1130_1206", "w2_1207_cutoff")]

    # ---- width vs worst -----------------------------------------------------
    colours = {"m1_1114_1124": "#1f77b4", "m2_1125_1129": "#17becf",
               "w1_1130_1206": "#ff7f0e", "w2_1207_cutoff": "#2ca02c"}
    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    for coh, col in colours.items():
        xs = [fl(d["width_mm"]) for d in month if d["cohort"] == coh and fl(d["width_mm"]) is not None]
        ys = [fl(d["worst_rms_deg"]) for d in month if d["cohort"] == coh and fl(d["width_mm"]) is not None]
        ax.scatter(xs, ys, s=16, alpha=0.7, label=f"{coh} (n={len(xs)})", color=col)
    for label, run, h in CANDIDATES:
        hit = next((d for d in month if d["design_hash"] == h), None)
        if hit and fl(hit["width_mm"]) is not None:
            ax.annotate(label.split()[0], (fl(hit["width_mm"]), fl(hit["worst_rms_deg"])),
                        textcoords="offset points", xytext=(4, 4), fontsize=7)
    ax.axhline(4.0, color="red", lw=0.8, ls="--", label="compact 4.0 deg gate")
    ax.axvline(500.0, color="grey", lw=0.8, ls=":", label="Home 500 mm")
    ax.axvline(355.6, color="black", lw=0.8, ls=":", label="Compact 355.6 mm")
    ax.set_xlabel("mouth width (mm)")
    ax.set_ylabel("W1 worst-plane RMS (deg)")
    ax.set_title("Month window: mouth width vs worst-plane wobble")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, loc="upper left")
    ax.set_ylim(0, 8)
    fig.tight_layout()
    fig.savefig(PLOTS / "pareto_width_worst.png", dpi=140)
    plt.close(fig)

    # ---- F vs worst (Dec home-fitness designs only) -------------------------
    pc = list(csv.DictReader((DATA / "physical_comparison.csv").open(encoding="utf-8")))
    pts = [r for r in pc if fl(r["F"]) is not None and fl(r["w1_worst"]) is not None]
    fig, ax = plt.subplots(figsize=(7.0, 4.4))
    ax.scatter([fl(r["F"]) for r in pts], [fl(r["w1_worst"]) for r in pts], s=28, color="#2ca02c")
    for r in pts:
        if fl(r["w1_worst"]) < 2.2:
            ax.annotate(r["label"], (fl(r["F"]), fl(r["w1_worst"])), textcoords="offset points",
                        xytext=(4, 3), fontsize=6)
    ax.set_xlabel("home_w1_v1 fitness F (lower is better)")
    ax.set_ylabel("W1 worst-plane RMS (deg)")
    ax.set_title("Home fitness vs measured worst-plane wobble (Dec designs)")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(PLOTS / "pareto_F_worst.png", dpi=140)
    plt.close(fig)

    # ---- curves -------------------------------------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.2), sharex=True)
    axh, axv = axes
    axh.axhspan(75, 85, color="#d9ead3", alpha=0.6)
    axv.axhspan(45, 55, color="#cfe2f3", alpha=0.6)
    for label, run, h in CANDIDATES:
        p = find_metrics(run, h)
        if p is None:
            print("missing metrics", label)
            continue
        m = json.loads(p.read_text(encoding="utf-8"))
        f = m.get("freqs_hz") or []
        bh = m.get("bw_h_deg") or []
        bv = m.get("bw_v_deg") or []
        if not f or not bh:
            print("no bw arrays", label)
            continue
        axh.plot(f, bh, lw=1.1, label=label)
        axv.plot(f, bv, lw=1.1, label=label)
    for ax, title in ((axh, "H -6 dB width (900-8000 Hz judged)"), (axv, "V -6 dB width (1600-8000 Hz judged)")):
        ax.set_xscale("log")
        ax.set_xlim(300, 9000)
        ax.set_ylim(0, 190)
        ax.set_xlabel("frequency (Hz)")
        ax.set_ylabel("bandwidth (deg)")
        ax.set_title(title)
        ax.grid(alpha=0.3, which="both")
        ax.legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(PLOTS / "curves_hv.png", dpi=140)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    for label, run, h in CANDIDATES:
        p = find_metrics(run, h)
        if p is None:
            continue
        m = json.loads(p.read_text(encoding="utf-8"))
        f = m.get("freqs_hz") or []
        di = m.get("di_db") or []
        if f and di:
            ax.plot(f, di, lw=1.1, label=label)
    ax.set_xscale("log")
    ax.set_xlim(300, 9000)
    ax.set_xlabel("frequency (Hz)")
    ax.set_ylabel("DI (dB)")
    ax.set_title("Directivity index, stored balloon/cuts values")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(PLOTS / "curves_di.png", dpi=140)
    plt.close(fig)
    print("wrote", PLOTS)


if __name__ == "__main__":
    main()
