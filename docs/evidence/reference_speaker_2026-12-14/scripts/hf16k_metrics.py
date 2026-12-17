"""HF16K mechanism study on EXISTING evidence only (no solves). For every design hash with native >= 12.7 kHz evidence in the pinned inventory:
-6 dB full widths (first connected crossing, both sides averaged, signed cuts) at native 8 / 8.98 / 10.08 / 11.31 / 12.7 / 14.25 / 16 / 17.96 kHz (nearest native within 3 %,
else missing; never interpolated), edge levels H40 / V25 re on-axis, axial-dip indicator (max over +-30 deg minus on-axis), the horn's own plateau (W1 means
from the senior replay), and near-throat geometry from the contract-v2 record (geometry.record.record_for_design + descriptors; no meshing):
H/V half-width and local wall half-angle at physical z = 5, 10, 20, 30, 40, 55, 70 mm from the throat. Observation preference: A10 EPW8 audit > F1 ext >
other; every observation's path is kept. Ideal-source results; not a universal limit."""
import glob, json, os, sys, numpy as np, pandas as pd; from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; OUT = Path(__file__).resolve().parents[1]/"data/hf16k"; sys.path.insert(0, str(ROOT))
TF = [8000, 8980, 10079, 11314, 12699, 14254, 16000, 17959]; ZS = [5, 10, 20, 30, 40, 55, 70]
def width(S, a, k):
    n = S[k] - S[k, int(np.argmin(abs(a)))]; w = []
    for side in (a >= 0, a <= 0):
        aa, v = np.abs(a[side]), n[side]; o = np.argsort(aa); aa, v = aa[o], v[o]; j = np.where(v < -6)[0]
        w.append(aa[-1] if not len(j) else aa[j[0]-1] + (aa[j[0]]-aa[j[0]-1])*(-6-v[j[0]-1])/(v[j[0]]-v[j[0]-1]))
    return sum(w)
def obs_dirs(inv, h):
    rows = inv[inv.hash == h].copy()
    rows["rank"] = rows.path.str.contains("A10").map({True: 0, False: 2}) - rows.path.str.contains("hf/f1").astype(int)
    rows["dir"] = rows.path.map(lambda p: str(Path(p).parent.parent.parent) if "bands" in Path(p).parts else (str(Path(p).parent) if str(p).endswith(".npz") else str(p)))
    rows = rows[~rows.path.str.contains("hornlab-runtime-rev6")]          # runtime trees mirror canonical runs/ through junctions
    return rows.sort_values(["rank", "fmax"], ascending=[True, False])
def load_obs(rows):
    d = rows.iloc[0]["dir"]; ps = rows[rows["dir"] == d].path
    fix = lambda p: (Path(p) if os.path.isabs(p) else ROOT/p) / ("" if str(p).endswith(".npz") else "response.npz")
    zs = [np.load(fix(p)) for p in ps]
    f = np.concatenate([z["freqs_hz"] for z in zs]); H = np.concatenate([z["spl_h_db"] for z in zs]); V = np.concatenate([z["spl_v_db"] for z in zs])
    f, k = np.unique(f, return_index=True); return d, f, H[k], V[k], zs[0]["h_angles_deg"], zs[0]["v_angles_deg"]
DESIGN_GLOBS = ["runs/*/designs/{h}", "runs/*/*/designs/{h}", "runs/*/*/*/designs/{h}"]
def find_design(h):
    for g in DESIGN_GLOBS:
        for d in glob.glob(str(ROOT/g.format(h=h))):
            if (Path(d)/"design.json").exists():
                run = Path(d).parent.parent
                cfgp = run/"config.yaml" if (run/"config.yaml").exists() else run.parent/"config.yaml"
                if cfgp.exists(): return Path(d), cfgp
    return None, None
def geometry(h, design_dir=None):
    from hornlab_search.config import load_config; from hornlab_search.types import Design; from hornlab_search.geometry.record import record_for_design, descriptors
    if design_dir is not None:
        d = ROOT/design_dir; run = d.parent.parent; cfgp = run/"config.yaml" if (run/"config.yaml").exists() else run.parent/"config.yaml"
        if not ((d/"design.json").exists() and cfgp.exists()): d, cfgp = find_design(h)
    else: d, cfgp = find_design(h)
    if d is None: return {"geom_status": "no design.json found"}
    js = json.loads((d/"design.json").read_text()); des = Design(family=str(js["family"]), params=dict(js["params"]))
    out = {"design_dir": str(d.relative_to(ROOT)), "family": js["family"]}
    g = js["params"].get("grid", {}); rows = g.get("rows", {}) if isinstance(g, dict) else {}
    out["type"] = rows.get("type") if isinstance(rows, dict) else None
    drv = rows.get("driver", {}) if isinstance(rows, dict) else {}
    out["exit_radius_mm"] = drv.get("radius_mm"); out["exit_angle_deg"] = drv.get("angle_deg")
    try:
        rec = record_for_design(des, load_config(cfgp)); D = descriptors(rec, n_curve=200)
        for pl in ("h", "v"):
            z = D[f"{pl}_z_mm"] - D[f"{pl}_z_mm"][0]; r = D[f"{pl}_halfwidth_mm"]; a = D[f"{pl}_wall_angle_deg"]
            fwd = np.r_[True, np.diff(z) > 0].cumprod().astype(bool)       # canonical forward branch only, no extrapolation
            for zz in ZS:
                out[f"{pl}_r{zz}"] = float(np.interp(zz, z[fwd], r[fwd])) if zz <= z[fwd].max() else np.nan
                out[f"{pl}_a{zz}"] = float(np.interp(zz, z[fwd], a[fwd])) if zz <= z[fwd].max() else np.nan
            out[f"{pl}_r0"] = float(r[0])
        out.update(mouth_w=D["mouth_width_mm"], mouth_h=D["mouth_height_mm"], depth=D["depth_mm"], rollback=D["rollback"], geom_status="ok")
    except Exception as e: out["geom_status"] = f"record refused: {repr(e)[:80]}"
    return out
if __name__ == "__main__":
    inv = pd.read_csv(OUT/"hf_inventory.csv", low_memory=False); byh = pd.read_csv(OUT/"hf_inventory_by_hash.csv")
    F = pd.read_csv(ROOT/"runs/analysis/senior_review_2026-12-14/full.csv", low_memory=False); F["hash"] = F.path.str.split("/").str[-1]
    W1 = F[F.status == "valid"].sort_values(["tier", "n_f"], ascending=False).drop_duplicates("hash").set_index("hash")
    out = []
    for h in byh[byh.has_12k7].hash:
        try:
            d, f, H, V, ha, va = load_obs(obs_dirs(inv, h)); r = dict(hash=h, obs_dir=d, n_hf=int((f > 8500).sum()), fmax=float(f.max()))
            for t in TF:
                k = int(np.argmin(abs(f - t)))
                if abs(f[k] - t)/t > .03: continue
                r[f"H{t}"] = width(H, ha, k); r[f"V{t}"] = width(V, va, k); i0 = int(np.argmin(abs(ha)))
                r[f"eH40_{t}"] = float(H[k, int(np.argmin(abs(ha-40)))] - H[k, i0]); r[f"eV25_{t}"] = float(V[k, int(np.argmin(abs(va-25)))] - V[k, i0])
                win = np.abs(ha) <= 30; r[f"axdip_{t}"] = float(max(H[k, win].max(), V[k, np.abs(va) <= 30].max()) - H[k, i0])
            if h in W1.index: w = W1.loc[h]; r.update(h_plat=w.h_mean, h_rms=w.h_rms, v_plat=w.v_mean, v_rms=w.v_rms, w1_tier=w.tier, rez=w.re900_5600, W=w.w, Hh=w.h, Dd=w.d)
            r.update(geometry(h)); out.append(r)
        except Exception as e: print("skip", h, repr(e)[:120], file=sys.stderr)
    D = pd.DataFrame(out); D.to_csv(OUT/"hf16k_existing.csv", index=False)
    print(f"designs {len(D)}; with 16 kHz {int(D['H16000'].notna().sum())}; geometry ok {int((D.geom_status == 'ok').sum())}")
    print(D[["H12699", "V12699", "H16000", "V16000"]].describe().round(1).to_string())
    c = ["hash", "type", "exit_radius_mm", "exit_angle_deg", "h_plat", "v_plat", "H12699", "V12699", "H16000", "V16000", "eH40_16000", "axdip_16000", "h_a10", "h_a20", "v_a10", "W"]
    print(D.sort_values("H16000", ascending=False)[[x for x in c if x in D]].round(1).head(25).to_string(index=False))
