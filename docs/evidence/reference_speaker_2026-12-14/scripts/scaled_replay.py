"""CPU: every stored Nov-Dec response scaled to a 12.7 mm exit (exact similarity: lengths * s, frequencies / s) and scored with r3 at V 50 and V 60. Top of the judged band = min(12.7 kHz, what the solve covers); rows under 10.5 kHz are dropped."""
from handoff_cma import *; import json, os, pandas as pd, dataclasses; from concurrent.futures import ProcessPoolExecutor
def run(p):
    o = []; seen = set()
    for l in open(p, encoding="utf8", errors="ignore"):
        try:
            r = json.loads(l); h = r["design_hash"]; g = r["params"].get("grid") or {}; rr = g.get("rows") or {}; z = r["size_feasibility"]; b = (r.get("generator") or {}).get("brief") or {}; r0 = (rr.get("driver") or g.get("driver") or (b.get("driver") if isinstance(b, dict) else None) or {}); r0 = r0.get("radius_mm") or r0.get("exit_radius_mm"); f = Path(p).parent/"designs"/h/"response.npz"
            if not r0 or h in seen or not z.get("height_mm") or not f.exists(): continue
            seen.add(h); s = 12.7/float(r0); y = np.load(f); q = types.SimpleNamespace(**{k: y[k] for k in ("h_angles_deg", "v_angles_deg", "spl_h_db", "spl_v_db", "z_throat")}); q.freqs_hz = y["freqs_hz"]/s; top = float(q.freqs_hz[-1])
            if top < 10500 or q.freqs_hz[0] > 790 or len(q.freqs_hz) < 14: continue
            W, H, D = (z[k]*s for k in ("width_mm", "height_mm", "depth_mm")); c = .6*(max(0., max(H/200, W/500, D/300)-1)/.3)**2
            for i in R3:
                P = HF.POLICIES[i]; HF.POLICIES[i] = replace(P, h=replace(P.h, band_hi_hz=min(12699.21, top*.9999)), v=replace(P.v, band_hi_hz=min(12699.21, top*.9999)))
                try: n, t = fitness(q, c, fitness_id=i)
                finally: HF.POLICIES[i] = P
                if n < 12: o.append(dict(v=i[-3:], family=rr.get("type") or g.get("name"), hash=h, run=Path(p).parent.name, s=s, score=n, angle=t["fit_A1"], miss=t["fit_angle_miss"], load=t["fit_load"]*2/3, res=t["fit_resonance"], woofer=t["handoff_rms_db"]/2, size=c, dB=t["handoff_rms_db"], H=t["w1_h_mean_deg"], Hr=t["w1_h_rms_deg"], V=t["w1_v_mean_deg"], Vr=t["w1_v_rms_deg"], H900=t["handoff_h900_deg"], z830=t["rez_830"], zmin=t["fit_min_re_z"], zmax=t["rez_max"], W=W, Hgt=H, D=D, top=top))
        except Exception: continue
    return o
if __name__ == "__main__":
    P = [Path(r.path)/"search.ndjson" for r in os.scandir(ROOT/"runs") if r.name[:6] in ("202610", "202611", "202612")]; P = [p for p in P if p.exists()]
    with ProcessPoolExecutor(14) as ex: L = [r for o in ex.map(run, P, chunksize=4) for r in o]
    D = pd.DataFrame(L).sort_values("score").drop_duplicates(["v", "hash"]); D.to_csv(ROOT/"docs/evidence/reference_speaker_2026-12-14/data/handoff/scaled_replay.csv", index=False); pd.set_option("display.width", 280, "display.max_columns", 40); c = [k for k in D.columns if k not in ("v", "run", "D", "top")]
    for v in ("v50", "v60"): d = D[D.v == v]; print(v, len(d)); print(d[c].groupby("family").head(3).head(20).round(2).to_string(index=False))
    print("X08"); print(D[D.hash == "570524569ede"][["v"]+c].round(2).to_string(index=False))
