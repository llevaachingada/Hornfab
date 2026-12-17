"""HF16K step 3: bounded candidate pool from the pinned W1 replay (full.csv sha in hf_inventory.txt). Read-only.
Eligible: W1 'valid' on a grid that brackets the band; angle-window miss <= 5 deg in both planes (near-target kept, labelled); worst RMS <= 8 deg
(no 3 deg cutoff). One row per design hash (verify tier, then denser grid). Family read from design.json (generator rows.type, else family).
Existing HF evidence (inventory) is attached, not used to exclude. Output: data/hf16k/pool.csv"""
import json, numpy as np, pandas as pd; from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; OUT = Path(__file__).resolve().parents[1]/"data/hf16k"
F = pd.read_csv(ROOT/"runs/analysis/senior_review_2026-12-14/full.csv", low_memory=False); F = F[F.status == "valid"].copy()
F["hash"] = F.path.str.split("/").str[-1]; F["run"] = F.path.str.split("/").str[1]
F["miss"] = np.maximum.reduce([75-F.h_mean, F.h_mean-85, 45-F.v_mean, F.v_mean-55, 0*F.h_mean])
F = F[(F.miss <= 5) & (F.worst <= 8)].sort_values(["tier", "n_f"], ascending=False).drop_duplicates("hash")
def fam(p):
    try:
        d = json.loads((ROOT/p/"design.json").read_text()); g = d["params"].get("grid"); t = None
        if isinstance(g, dict) and isinstance(g.get("rows"), dict): t = g["rows"].get("type")
        drv = (g or {}).get("rows", {}).get("driver", {}) if isinstance(g, dict) and isinstance(g.get("rows"), dict) else {}
        return t or d["family"], d["family"], drv.get("radius_mm"), drv.get("angle_deg")
    except Exception as e: return None, None, None, None
F[["kind", "family", "exit_r", "exit_a"]] = pd.DataFrame([fam(p) for p in F.path], index=F.index)
inv = pd.read_csv(OUT/"hf_inventory_by_hash.csv").set_index("hash")
F["hf_fmax"] = F.hash.map(inv.fmax); F["hf_16k"] = F.hash.map(inv.has_16k).fillna(False)
F.to_csv(OUT/"pool.csv", index=False)
print(f"pool {len(F)} unique horns (in-window {int((F.miss <= 0).sum())}, near-window {int((F.miss > 0).sum())}); with >=16k evidence {int(F.hf_16k.sum())}")
print(F.groupby("kind").agg(n=("hash", "size"), in_win=("miss", lambda x: int((x <= 0).sum())), best_worst=("worst", "min"), med_worst=("worst", "median"), best_rez=("re900_5600", "max"),
      min_w=("w", "min"), hf16=("hf_16k", "sum"), runs=("run", "nunique")).sort_values("n", ascending=False).round(2).to_string())
