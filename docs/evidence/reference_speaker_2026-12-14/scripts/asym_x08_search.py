"""Equal-budget crossover search on the asymmetric X08 arms (fixed throat axis, +80/70/90 mm). Arm fields replace the full X08 case's fields; above 4 kHz every arm uses the symmetric X08 standalone
curve (no standalone asymmetric solve exists), so L_spk differences come only from 300 Hz-4 kHz."""
import final220 as F; from final220 import *; import json
def arms(): 
    o = {}
    for p in sorted(B_.glob("w48_9a4efec481a3__10in_28L__*/**/fields.npz")):
        d = p.parent if p.parent.name != "case" else p.parent.parent; o["X08 "+d.name.split("__")[-1].replace("_r2", "").replace("220_p", "220/+").replace("_", " ", 1)] = p.parent
    return o
class Arm(Best):
    def __init__(s, path):
        z = np.load(Path(path)/"fields.npz"); c0 = json.load(open(Path(path)/"case.json")); real = ss._prepare_case
        def sw(p):
            c = dict(real(p)); i = dict(c["inst"]); f = lambda q, t: np.concatenate([q["pressure"][:, t, 0], q["pressure"][:, t, 1], q["balloon_pressure"][:, t]], 1); own = np.load(Path(p)/"fields.npz"); th, tw = [list(z["channel_tags"]).index(k) for k in (2, 3)]
            assert np.allclose(z["balloon_dirs"], own["balloon_dirs"]) and np.allclose(z["freqs_hz"], i["freqs"]) and np.allclose(f(own, th), i["p_horn"]); i["p_horn"], i["p_woofer"] = f(z, th), f(z, tw); c["inst"] = i; c["case"] = dict(c["case"], tag_areas_m2=dict(c["case"]["tag_areas_m2"])); return c
        ss._prepare_case = sw
        try: super().__init__(str(MAIN["X08 220/+80"]))
        finally: ss._prepare_case = real
A_ = {}
def jobx(a):
    n, path, fx, sl, seed = a; base = dict(case=n, fx_target=fx, slopes=f"{sl[0]}/{sl[1]}{'' if sl[2] > 0 else ' inv'}", seed=seed)
    try:
        if n not in A_: A_.clear(); A_[n] = Arm(path)
        c = A_[n]; return base | row(c, F.solve_g(c, float(fx), sl, 10., seed))
    except Exception as e: return base | dict(error=repr(e)[:300])
if __name__ == "__main__":
    a = {k: v for k, v in arms().items() if json.load(open(v/"case.json"))["status"] == "solved" and (sys.argv[1:2] or [""])[0] in k}; print(list(a)); J = [(n, str(p), fx, sl, s) for n, p in a.items() for fx in (800, 850, 900, 1000) for sl in SL[:2]+SL[4:7] for s in (3, 11)]
    with ProcessPoolExecutor(20) as ex: D = pd.DataFrame(ex.map(jobx, J))
    D.to_csv(OUT/(sys.argv[2] if len(sys.argv) > 2 else "asym_x08.csv"), index=False); print("errors", D.get("error", pd.Series(dtype=object)).dropna().unique()[:3]); V = D[(D.sym_tol <= 6.1) & (abs(D.fx/D.fx_target-1) < .025) & (D.loss_w <= 6)]; g = V.loc[V.groupby(["case", "fx_target"]).L_mean.idxmin()]
    print(g.pivot(index="case", columns="fx_target", values="L_mean").round(2).to_string()); print(g[["case", "fx_target", "slopes", "L_mean", "L_worst", "fh", "fw", "delay", "gain", "sym_nom", "sym_f", "sym_deg", "loss_w", "ripple_w", "drop_w"]].round(2).to_string(index=False))
