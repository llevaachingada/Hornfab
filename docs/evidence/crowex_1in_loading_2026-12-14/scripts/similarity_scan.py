"""Acoustic similarity: a stored rigid-wall horn with exit radius r0, shrunk by s = rt/r0, is an exact horn with exit rt at f/s.
Re-measures every stored response at 1-inch scale (rt 12.7). CPU, read-only. H from 900 Hz, V from 1600 Hz, top = min(12.7k, stored)."""
import csv, json, sys, time, glob
from dataclasses import replace
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, yaml
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT))
from hornlab_search.metrics import home_measurement as hm
Y = getattr(yaml, "CSafeLoader", yaml.SafeLoader); RT = 12.7
COLS = "path family rows r0 a0 s top hm hr vm vr z800 z900 z1000 z1200 w h d fmin fmax".split()
def one(a):
    p, fam, rows, r0, a0, w, h, d = a; s = RT/r0; r = dict(path=p, family=fam, rows=rows, r0=r0, a0=a0, s=s)
    try:
        z = np.load(ROOT/p/"response.npz"); f = z["freqs_hz"]/s; r["fmin"], r["fmax"] = float(f[0]), float(f[-1])
        top = min(12699.2, float(f[-1])*0.99999); r["top"] = top
        if top < 11000 or f[0] > 900: return None
        pol = replace(hm.HOME_POLICY_V1, h=replace(hm.HOME_POLICY_V1.h, band_hi_hz=top), v=replace(hm.HOME_POLICY_V1.v, band_hi_hz=top))
        m = hm.measure_home(h_freqs_hz=f, h_angles_deg=z["h_angles_deg"], h_spl_db=z["spl_h_db"], v_freqs_hz=f, v_angles_deg=z["v_angles_deg"], v_spl_db=z["spl_v_db"], policy=pol)
        if m.status != "valid": return None
        r.update(hm=m.h.mean.value, hr=m.h.rms.value, vm=m.v.mean.value, vr=m.v.rms.value)
        for q in (800, 900, 1000, 1200): r[f"z{q}"] = float(np.interp(np.log(q), np.log(f), np.real(z["z_throat"])))
        for k, v in zip("whd", (w, h, d)): r[k] = float(v)*s if v else ""
        return r
    except Exception as e: return dict(r, family="ERR "+repr(e)[:60])
if __name__ == "__main__":
    L = list(csv.DictReader(open(ROOT/"runs/analysis/senior_review_2026-12-14/full.csv", encoding="utf8"))); cfgs = {}; J = []; nodrv = 0
    for x in L:
        run = "/".join(x["path"].split("/")[:2])
        if run not in cfgs:
            try:
                c = yaml.load(open(ROOT/run/"config.yaml", encoding="utf8"), Y); b = c.get("brief") if isinstance(c.get("brief"), dict) else {}
                g = c.get("generator") or {}; dr = b.get("driver") or {}
                if not dr and c.get("brief_file"):
                    q = glob.glob(str(ROOT/"examples/briefs/**"/Path(c["brief_file"]).name), recursive=True)
                    if len(q) == 1: dr = (yaml.load(open(q[0], encoding="utf8"), Y).get("driver") or {})
                cfgs[run] = (g.get("name") or c.get("family"), (g.get("rows") or {}).get("type", ""), float(dr["exit_radius_mm"]), float(dr.get("exit_angle_deg", -1)))
            except Exception: cfgs[run] = None
        k = cfgs[run]
        if k is None or k[2] < 5: nodrv += 1; continue
        J.append((x["path"], *k, x["w"], x["h"], x["d"]))
    print("responses", len(L), "with exit radius", len(J), "without", nodrv, flush=True); t = time.time()
    with ProcessPoolExecutor(6) as ex, open(sys.argv[1], "w", newline="", encoding="utf8") as o:
        w = csv.DictWriter(o, COLS); w.writeheader(); n = 0
        for r in ex.map(one, J, chunksize=64):
            if r: w.writerow(r); n += 1
    print("usable at 1-inch scale", n, round(time.time()-t), "s")
