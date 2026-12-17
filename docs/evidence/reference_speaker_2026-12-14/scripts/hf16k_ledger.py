"""HF16K candidate ledger rows from stored artifacts only (no meshing, no solves). For each hash: run and design path, recipe (config path + digest),
family/kind, source (driver exit radius/angle/cap), mounting (brief mounting/baffle keys if present), native grid, W1 H/V mean and RMS, size, loading
(Re z min 900-5600), 5.5-8 kHz trend (width change per octave from the stored response; a weak HF proxy only), existing HF evidence (inventory),
installed evidence (robust_v2 cohort and Queue 2 screen), geometry near the throat (z = 5..70 mm half-widths and wall half-angles, record route)."""
import hashlib, json, sys, numpy as np, pandas as pd; from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; DATA = Path(__file__).resolve().parents[1]/"data"; sys.path.insert(0, str(Path(__file__).resolve().parent))
import hf16k_metrics as M
POOL = pd.read_csv(DATA/"hf16k/pool.csv", low_memory=False).set_index("hash")
INV = pd.read_csv(DATA/"hf16k/hf_inventory_by_hash.csv").set_index("hash")
RV2 = pd.read_csv(DATA/"robust_v2.csv"); RV2["hash"] = RV2.case.str.split("__").str[0]
Q2 = pd.read_csv(DATA/"queue2/robust_q2.csv") if (DATA/"queue2/robust_q2.csv").exists() else pd.DataFrame(columns=["hash", "fc", "robust"])
def trend(path):
    z = np.load(ROOT/path/"response.npz"); f = z["freqs_hz"]; m = (f >= 5400) & (f <= 8100)
    if m.sum() < 2: return np.nan, np.nan, np.nan, np.nan
    H = np.array([M.width(z["spl_h_db"], z["h_angles_deg"], k) for k in np.where(m)[0]]); V = np.array([M.width(z["spl_v_db"], z["v_angles_deg"], k) for k in np.where(m)[0]])
    x = np.log2(f[m]); return float(H[-1]), float(V[-1]), float(np.polyfit(x, H, 1)[0]), float(np.polyfit(x, V, 1)[0])
def row(h):
    p = POOL.loc[h]; out = dict(hash=h, kind=p.kind, family=p.family, run=p.run, design_path=p.path, tier=p.tier, n_f=int(p.n_f), grid=f"{p.fmin:.0f}-{p.fmax:.0f} Hz, {int(p.n_f)} pts",
        h_mean=p.h_mean, h_rms=p.h_rms, v_mean=p.v_mean, v_rms=p.v_rms, worst=p.worst, window_miss=p.miss, rez_900_5600=p.re900_5600, W=p.w, H=p.h, D=p.d)
    cfg = ROOT/p.path/".."/".."/"config.yaml"; cfg = cfg.resolve()
    out["recipe"] = str(cfg.relative_to(ROOT)) if cfg.exists() else "missing"; out["recipe_sha"] = hashlib.sha256(cfg.read_bytes()).hexdigest()[:12] if cfg.exists() else None
    try:
        import yaml; c = yaml.safe_load(cfg.read_text()); b = c.get("brief", {}) or {}; drv = b.get("driver", {}) or {}
        out["source"] = f"exit r {drv.get('exit_radius_mm', p.exit_r)} mm, angle {drv.get('exit_angle_deg', p.exit_a)} deg"; out["mounting"] = str(b.get("mounting", b.get("baffle", "brief default")))[:40]; out["brief"] = b.get("name")
    except Exception as e: out["source"] = f"exit r {p.exit_r}"; out["mounting"] = "unknown"
    out["H8k"], out["V8k"], out["dH_oct_5k5_8k"], out["dV_oct_5k5_8k"] = trend(p.path)
    out["hf_evidence"] = "none" if h not in INV.index else f"fmax {INV.loc[h].fmax:.0f} Hz ({INV.loc[h].origins})"
    r = RV2[RV2.hash == h]; q = Q2[Q2.hash == h]
    out["installed"] = "; ".join([f"51pt {c.split('__')[1]} robust@{','.join(str(int(x)) for x in r[(r.case == c) & r.robust].fc) or 'none'}" for c in r.case.unique()] +
                                 ([f"Q2 28pt 12in robust@{','.join(str(int(x)) for x in q[q.robust].fc) or 'none'}"] if len(q) else [])) or "none"
    g = M.geometry(h, p.path); out.update({k: g.get(k) for k in ("h_r5", "h_r20", "h_r40", "h_a10", "h_a20", "h_a40", "v_r20", "v_a10", "v_a20", "geom_status")})
    return out
if __name__ == "__main__":
    hs = sys.argv[2].split(","); D = pd.DataFrame([row(h) for h in hs]); D.to_csv(DATA/f"hf16k/{sys.argv[1]}.csv", index=False)
    print(D[["hash", "kind", "worst", "h_mean", "v_mean", "rez_900_5600", "W", "H8k", "dH_oct_5k5_8k", "hf_evidence", "installed", "h_a10", "h_a20", "geom_status"]].round(2).to_string(index=False))
