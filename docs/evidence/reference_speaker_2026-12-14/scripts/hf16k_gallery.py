"""Gallery of the HF16K selection grouped by family: H (solid) and V (dashed) inner meridians, radius vs axial distance (record route, mm), with the
throat region (z <= 70 mm) inset-free on a common scale. Read-only; design dir taken from the pool path (no globbing)."""
import json, sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT)); D16 = Path(__file__).resolve().parents[1]/"data/hf16k"
from hornlab_search.config import load_config; from hornlab_search.types import Design; from hornlab_search.geometry.record import record_for_design, descriptors
S = pd.read_csv(D16/"final_selection_v1.csv").rename(columns={"design_path": "path"}).dropna(subset=["path"])
n = len(S); cols = 6; rows = int(np.ceil(n/cols)); fig, ax = plt.subplots(rows, cols, figsize=(cols*2.6, rows*2.4), constrained_layout=True); ax = np.atleast_2d(ax)
for a, (_, r) in zip(ax.flat, S.iterrows()):
    d = ROOT/r.path; cfgp = d.parent.parent/"config.yaml"
    try:
        js = json.loads((d/"design.json").read_text()); rec = record_for_design(Design(family=js["family"], params=js["params"]), load_config(cfgp)); Dd = descriptors(rec, n_curve=120)
        for pl, ls in (("h", "-"), ("v", "--")): a.plot(Dd[f"{pl}_z_mm"] - Dd[f"{pl}_z_mm"][0], Dd[f"{pl}_halfwidth_mm"], ls, lw=1)
    except Exception as e: a.text(.05, .5, f"record n/a", transform=a.transAxes, fontsize=7)
    a.set_title(f"{str(r.group)[:22]}\n{r.hash} w{r.worst:.1f} {'' if pd.isna(r.W) else int(r.W)}mm", fontsize=6); a.tick_params(labelsize=5); a.set_xlim(0, 300); a.set_ylim(0, 300)
for a in list(ax.flat)[n:]: a.axis("off")
fig.savefig(D16/"final_selection_v1_gallery.png", dpi=100); print("ok", n)
