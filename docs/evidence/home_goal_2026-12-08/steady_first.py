"""Owner rule, 2026-12-08: hold a constant angle; that angle may sit within 5 degrees of target. Read-only.

1. What the current scorer charges a beam that wobbles inside the window, against one that is constant.
2. What the stored library holds at 500 mm width or less, measured directly from stored widths.

H is judged 900-8000 Hz. V is judged above a knee, because a short mouth cannot hold 50 degrees lower down;
below the knee it must widen smoothly. Level = log-frequency mean; wobble = rms distance from that level.
"""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "docs/evidence/explorer_alignment_2026-12-08")]
from common import favorites, lw, snap  # noqa: E402

H_BAND, V_TOP, WINDOW = (880.0, 8100.0), 8100.0, 5.0
out = {}

# ---- 1. the production steadiness and coverage terms on synthetic beams
import yaml  # noqa: E402
from hornlab_search.config import load_brief  # noqa: E402
from hornlab_search.objective import scalar_v9 as S  # noqa: E402
from hornlab_search.targets.spec import Target  # noqa: E402
path = ROOT / "docs/evidence/explorer_alignment_2026-12-08/proposed_home700_pm5.yaml"
raw = yaml.safe_load(path.read_text(encoding="utf-8"))
target = Target.from_dict(raw["target"])
p = SimpleNamespace(constancy=raw["objective"]["constancy"], cov_v_weight=raw["objective"]["cov_v_weight"],
                    cov_narrow_ratio=raw["objective"]["cov_narrow_ratio"], cov_below_f0=raw["objective"]["cov_below_f0"], score_grid=None)
f = np.geomspace(700, 8000, 36)
band = np.ones(len(f), bool)
rng = np.random.default_rng(0)
cases = {"V constant 50": (80 + 0 * f, 50 + 0 * f), "V constant 46": (80 + 0 * f, 46 + 0 * f),
         "V random 45-55": (80 + 0 * f, rng.uniform(45, 55, len(f))), "V jumps 45/55": (80 + 0 * f, np.where(np.arange(len(f)) % 2, 45.0, 55.0)),
         "H random 75-85": (rng.uniform(75, 85, len(f)), 50 + 0 * f), "H jumps 75/85": (np.where(np.arange(len(f)) % 2, 75.0, 85.0), 50 + 0 * f)}
out["scorer"] = {}
for name, (h, v) in cases.items():
    m = SimpleNamespace(freqs_hz=f, bw_h_deg=h, bw_v_deg=v)
    out["scorer"][name] = {"steadiness_J": round(p.constancy["weight"] * S._constancy_term(m, target, f, band, p) / p.constancy["tolerance"], 3),
                           "coverage_J": round(S._cov_profile_term(m, target, f, band, p) / raw["objective"]["tolerances"]["cov_profile"], 3)}

# ---- 2. the library
s = snap()
rows = []
for g in s.grids.values():
    f, idx = np.asarray(g["freqs"], float), g["rows"].astype(int)
    mh = (f >= H_BAND[0]) & (f <= H_BAND[1])
    if f.min() > 900 or f.max() < 7500 or mh.sum() < 6:
        continue
    BH, BV = g["bw_h"].astype(float), g["bw_v"].astype(float)
    w = lw(f[mh]); w /= w.sum()
    hl = BH[:, mh] @ w
    hw = np.sqrt(((BH[:, mh] - hl[:, None]) ** 2) @ w)
    best = {}
    for knee in (1000.0, 1250.0, 1600.0, 2000.0):
        mv = (f >= 0.98 * knee) & (f <= V_TOP)
        u = lw(f[mv]); u /= u.sum()
        vl = BV[:, mv] @ u
        best[knee] = (vl, np.sqrt(((BV[:, mv] - vl[:, None]) ** 2) @ u))
    z = g["re_z"].astype(float) if "re_z" in g else np.full(BH.shape, np.nan)
    ml = (f >= 800) & (f <= 1100)
    at = int(np.argmin(np.abs(np.log(f / 900))))
    for k, i in enumerate(idx):
        d = s.obs[i].get("dims_mm")
        if not d or s.obs[i].get("dup_of"):
            continue
        rows.append((int(i), d[0], d[1], d[2], hl[k], hw[k], *[x for kn in best for x in (best[kn][0][k], best[kn][1][k])], z[k, ml].min(), BV[k, at]))
R = np.array(rows, float)
W, HT, D, HL, HW = R[:, 1], R[:, 2], R[:, 3], R[:, 4], R[:, 5]
V = {kn: (R[:, 6 + 2 * j], R[:, 7 + 2 * j]) for j, kn in enumerate((1000, 1250, 1600, 2000))}
h_ok = lambda t: (np.abs(HL - 80) <= WINDOW) & (HW <= t)  # noqa: E731
out["library"] = {"with_band_and_size": len(R), "width_500_or_less": int((W <= 505).sum())}
for limit in (505, 605):
    for t in (2.0, 3.0, 4.0):
        key = f"width<={limit - 5}, wobble<={t:g} deg"
        out["library"][key] = {"H only": int(((W <= limit) & h_ok(t)).sum())}
        for kn, (vl, vw) in V.items():
            out["library"][key][f"H and V above {kn} Hz"] = int(((W <= limit) & h_ok(t) & (np.abs(vl - 50) <= WINDOW) & (vw <= t)).sum())
vl, vw = V[1600]
miss = HW + vw + np.maximum(0, np.abs(HL - 80) - WINDOW) + np.maximum(0, np.abs(vl - 50) - WINDOW)     # equal weight on H and V
def show(n):  # noqa: E302
    o = s.obs[int(R[n, 0])]
    return {"design": o["design_hash"], "family": o.get("family"), "size_mm": [round(x) for x in R[n, 1:4]], "H": f"{HL[n]:.0f} +-{HW[n]:.1f}",
            "V_above_1600": f"{vl[n]:.0f} +-{vw[n]:.1f}", "V_at_900": round(R[n, 15]), "load_800_1100": round(R[n, 14], 2), "miss": round(miss[n], 1),
            "run": o["run"]}
order, seen, top = np.argsort(np.where(W <= 505, miss, np.inf)), set(), []
for n in order:                                         # one row per run, so one search cannot fill the list
    o = s.obs[int(R[n, 0])]
    if o["run"] not in seen:
        seen.add(o["run"]); top.append(show(n))
    if len(top) == 15:
        break
out["best_500mm_one_per_run"] = top
by = {}
for n in range(len(R)):
    by.setdefault(s.obs[int(R[n, 0])]["design_hash"], n)
out["favorites"] = [{"id": i, **(show(by[h]) if h in by else {"design": h, "note": "no row with this band"})} for i, h, *_ in favorites()]
(Path(__file__).with_name("results.json")).write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
print(json.dumps({k: out[k] for k in ("scorer", "library")}, indent=0))
for r in out["best_500mm_one_per_run"] + out["favorites"]:
    print(r)
