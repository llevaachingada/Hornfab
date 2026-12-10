"""Read completed screen rows only. No replay."""
import sys
from pathlib import Path
import statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "reseed_2026-12-08"))
import follow_on as base

fig, axes = plt.subplots(2, 3, figsize=(13, 6), layout="constrained")
for run in [Path("runs/20261209T031550Z-screen-fd61c9"), *sorted(base.bench.OUT.glob("*/rep*"))]:
    rows = [r for r in base.ndjson(run/"search.ndjson") if r["ok"]]
    ms = [m for r in rows if (m := base.measure(r))]
    if not ms:
        continue
    family = "fav008" if run.name.startswith("2026") else run.parent.name
    name = "stock CMA" if run.name.startswith("2026") else run.name
    ax = axes[int(family == "crowe_x")]
    j = [m["J"] for m in ms]
    def compact(m):
        return m["size_mm"][0] <= 500.000001
    def eligible(m):
        return compact(m) and m["angle_miss"] == 0
    best = min(ms, key=base.rank)
    med = statistics.median(r["seconds"]["total"] for r in rows if not r["cached"])
    print(family, name, len(ms), "median s", round(med,1), "eligible", sum(map(eligible,ms)))
    print("J", [round(min(j[:i]),3) for i in range(20,len(j)+1,20)], "J best at", np.argmin(j)+1)
    print("compact", best["design"], best["n"], [round(x,2) for x in (*best["size_mm"],best["h_deg"],best["h_rms_deg"],best["v_deg"],best["v_rms_deg"])])
    traces = [j, [m["angle_miss"] if compact(m) else np.nan for m in ms],
              [m["worst_rms_deg"] if eligible(m) else np.nan for m in ms]]
    for panel, values in zip(ax,traces):
        panel.step(range(1,len(ms)+1),np.fmin.accumulate(values),where="post",label=name)
for family, panels in zip(["FAV-008","Crowe-X"],axes):
    for panel,title in zip(panels,["Screen J","Compact angle miss (°)","In-window compact worst RMS (°)"]):
        panel.set_title(f"{family} · {title}",fontsize=11)
        panel.set_xlabel("Valid evaluations")
        panel.grid(alpha=.22)
        if not panel.has_data() or not any(np.isfinite(line.get_ydata()).any() for line in panel.lines):
            panel.text(.5,.5,"No eligible screen",ha="center",transform=panel.transAxes)
    panels[0].legend(fontsize=8)
fig.suptitle("Home 80 × 50°   /   Best so far within each arm   /   9 Dec snapshot")
fig.savefig(HERE/"curves.png",dpi=112)
