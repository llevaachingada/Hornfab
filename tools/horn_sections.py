"""Slice a horn front to back and check the owner's shape rules. CPU only; warns, never refuses.

    .venv\\Scripts\\python.exe tools/horn_sections.py CONFIG.yaml [RUN_DIR | RUN_DIR/designs/HASH ...] [--png OUT.png]

A config means its seed; a run directory means its best design. Research modules that register their own family call
``check(inner)`` directly with the inner grid, rows from -90 to 90 degrees (half) or 0 to 90 (quarter), millimetres.

Rules (owner, 2026-12-16 and 2026-12-17; docs/knowledge/typologies/throat_constriction.md):
  front edge   top and bottom reach at least as far forward as the sides, and the corners are never ahead of the top
  centrelines  a wall centreline may pinch IN toward the driver axis; it must not bulge OUT into a trench

Bulge = how far the centreline sits outside an ellipse through the wall beside it, in percent of its height:
0 is elliptical, negative is flat or pinched in, above BULGE_PCT is a trench (plus-shaped section).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DEPTHS = (0.1, 0.2, 0.35, 0.5, 0.65, 0.8, 0.93)
BULGE_PCT = 10.0
LEAD_TOL_MM = 2.0
SIDE_X = 0.45


def as_half(inner) -> np.ndarray:
    """(rows -90..90, points, 3) from a half or quarter inner grid."""
    h = np.asarray(inner, float)
    if h.ndim != 3 or h.shape[2] != 3 or not np.isfinite(h).all():
        raise ValueError("inner grid must be finite with shape (rows, points, 3)")
    if h[..., 1].min() < -1.0:
        return h
    return np.vstack([h[:0:-1] * [1, -1, 1], h])


def section(h: np.ndarray, z: float) -> np.ndarray:
    """(x, y) of every row at depth z, on the way to the lip; NaN where the wall has already ended."""
    out = np.full((len(h), 2), np.nan)
    for i, row in enumerate(h):
        q = row[: int(row[:, 2].argmax()) + 1]
        if z <= q[-1, 2]:
            out[i] = np.interp(z, q[:, 2], q[:, 0]), np.interp(z, q[:, 2], q[:, 1])
    return out


def bulge(c: np.ndarray, wall: str) -> float:
    """percent; see the module docstring. wall: top, bottom or side."""
    if np.isnan(c).any():
        return float("nan")
    mid = len(c) // 2
    if wall == "side":
        along, out, tip = np.r_[c[mid:, 1]], c[mid:, 0], c[mid, 0]
        reach = c[-1, 1]
    else:
        half = c[mid:] if wall == "top" else c[: mid + 1] * [1, -1]
        along, out = half[:, 0], half[:, 1]
        tip = out[-1] if wall == "top" else out[0]
        reach = c[:, 0].max()
    k = np.argsort(along)
    beside = np.interp(SIDE_X * reach, along[k], out[k])
    return float(100 * (tip - beside / np.sqrt(1 - SIDE_X**2)) / tip)


def check(inner) -> dict:
    h = as_half(inner)
    tip, n = h[:, :, 2].max(1), len(h)
    mid = n // 2
    diag = slice(mid + (n - 1 - mid) // 4, mid + 3 * (n - 1 - mid) // 4 + 1)
    low = slice((mid) // 4, 3 * mid // 4 + 1)
    edge = dict(top=tip[-1], bottom=tip[0], side=tip[mid], corner=max(tip[diag].max(), tip[low].max()))
    edge = {k: round(float(v), 1) for k, v in edge.items()}
    z0 = min(tip[-1], tip[0], tip[mid])
    depths = [round(float(f * z0), 1) for f in DEPTHS]
    bulges = {w: [round(bulge(section(h, z), w), 1) for z in depths] for w in ("top", "bottom", "side")}
    warn = []
    for w in ("top", "bottom"):
        if edge[w] < edge["side"] - LEAD_TOL_MM:
            warn.append(f"{w} edge is {edge['side'] - edge[w]:.0f} mm behind the sides")
    low_edge = min(edge["top"], edge["bottom"])
    if edge["corner"] > low_edge + LEAD_TOL_MM and edge["corner"] > edge["side"] + LEAD_TOL_MM:
        warn.append(f"corners are {edge['corner'] - low_edge:.0f} mm ahead of the top or bottom")
    for w, v in bulges.items():
        bad = [(z, b) for z, b in zip(depths, v) if b > BULGE_PCT]
        if bad:
            z, b = max(bad, key=lambda t: t[1])
            warn.append(f"{w} centreline bulges out {b:.0f}% at {z:.0f} mm (trench)")
    return dict(edge_mm=edge, depths_mm=depths, bulge_pct=bulges, warnings=warn)


def load(path: str) -> tuple[str, np.ndarray]:
    from hornlab_search.config import load_config
    from hornlab_search.design.space import Design, DesignSpace
    from hornlab_search.geometry.record import record_for_design

    p = Path(path)
    if p.is_file():
        cfg = load_config(p)
        design, label = DesignSpace.from_config(cfg).seed, p.stem
    else:
        if p.parent.name != "designs":
            best = json.loads((p / "best.json").read_text(encoding="utf8"))
            p = p / "designs" / str(best.get("design_hash") or best.get("hash"))
        cfg = load_config(p.parents[1] / "config.yaml")
        g = json.loads((p / "design.json").read_text(encoding="utf8"))
        design, label = Design(params=g["params"], family=g["family"]), p.name
    return label, np.asarray(record_for_design(design, cfg, n_phi=121, n_s=97).inner, float)


def plot(items, out) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(2, len(items), figsize=(5 * len(items), 9), squeeze=False)
    for k, (label, inner) in enumerate(items):
        h, r = as_half(inner), check(inner)
        for i, z in enumerate(r["depths_mm"]):
            c = section(h, z)
            c = c[~np.isnan(c).any(1)]
            ax[0, k].plot(np.r_[c[:, 0], -c[::-1, 0]], np.r_[c[:, 1], c[::-1, 1]], color=plt.cm.viridis(i / 7), label=f"{z:.0f} mm")
        ax[0, k].set_title(f"{label}\nsections, throat to mouth")
        ax[0, k].legend(fontsize=7)
        top = h[len(h) // 2:]
        j = top[:, :, 2].argmax(1)
        x, z = top[np.arange(len(top)), j, 0], top[:, :, 2].max(1)
        ax[1, k].plot(np.r_[-x[::-1], x], np.r_[z[::-1], z], "C3", lw=2.5, label="front edge")
        for s in (1, -1):
            ax[1, k].plot(s * top[0, :, 0], top[0, :, 2], "k", lw=1)
        ax[1, k].set_title("from above: " + ", ".join(f"{a} {b:.0f}" for a, b in r["edge_mm"].items()), fontsize=9)
        for a in ax[:, k]:
            a.set_aspect("equal")
    fig.tight_layout()
    fig.savefig(out, dpi=80)
    plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("targets", nargs="+")
    ap.add_argument("--png")
    args = ap.parse_args(argv)
    items = [load(t) for t in args.targets]
    for label, inner in items:
        r = check(inner)
        print(f"{label}: reaches (mm) " + ", ".join(f"{k} {v:.0f}" for k, v in r["edge_mm"].items()))
        for w, v in r["bulge_pct"].items():
            print(f"  {w:6s} bulge % " + "  ".join(f"{z:.0f}mm {b:+.0f}" for z, b in zip(r["depths_mm"], v)))
        print("  " + ("WARN " + "; ".join(r["warnings"]) if r["warnings"] else "OK: no shape warning"))
    if args.png:
        plot(items, args.png)
        print("wrote", args.png)
    return 0


if __name__ == "__main__":
    sys.exit(main())
