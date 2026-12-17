"""R1: which field broke the translation estimate? Solved posed case vs (a) control woofer field, (b) translated standalone horn field.
Preregistered: woofer-field change rms over vertical +-20 deg, 700-1200 Hz (> 1 dB = shadowing/scattering); horn-field residual <= 1 dB / 10 deg.
Hybrids attribute the verdict: estimate with the solved woofer, and solved horn with the control woofer. Robust search: 25 points, gate v2."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"crowex_1in_system_2026-12-14/scripts"))
import r6_spacing_estimate as S6; from modes import *; import estimate as E; import pandas as pd; from concurrent.futures import ProcessPoolExecutor
B = Path("C:/Users/hunte/Hrns/hornlab-search/system_runs/campaign_home_2026-12-11_epw8/cases"); CTL = B/"7432736f593c__12in"; POS = B/"7432736f593c__12in__pose_dz80_dym103_r1b/case"
P1 = (.508184326301248-.103, -.21112704565019622+.080)
def build(name):
    s, c = ss._prepare_case(POS), ss._prepare_case(CTL); e = E.swapped(CTL, E.horn_of(CTL), *P1)
    def mix(h, w): x = dict(s); i = dict(s["inst"]); i["p_horn"] = h["inst"]["p_horn"]; i["p_woofer"] = w["inst"]["p_woofer"]; x["inst"] = i; return x
    return rebind({"control solved": c, "R1 estimate": e, "R1 solved": s, "est horn + solved woofer": mix(e, s), "solved horn + control woofer": mix(s, c)}[name])
NAMES = ["control solved", "R1 estimate", "R1 solved", "est horn + solved woofer", "solved horn + control woofer"]
def job(a): return dict(case=a[0], **S6.robust(build(a[0]), a[1]))
if __name__ == "__main__":
    s, c, e = build("R1 solved"), build("control solved"), build("R1 estimate"); f = np.asarray(s["inst"]["freqs"], float); ang = np.asarray(s["inst"]["angles"], float); V = np.asarray(s["inst"]["obs"].vertical); Hh = np.asarray(s["inst"]["obs"].horizontal)
    assert np.allclose(f, c["inst"]["freqs"]); band = (f >= 700) & (f <= 1200); rep = {}
    def res(A_, B_, sel):
        r = A_[band][:, sel]/B_[band][:, sel]; r0 = r*np.exp(-1j*np.angle(r.sum(1)))[:, None]; return round(float(np.sqrt(np.mean((20*np.log10(np.abs(r)))**2))), 2), round(float(np.degrees(np.sqrt(np.mean(np.angle(r0)**2)))), 1)
    for lab, idx, m in (("V +-20", V, 20), ("V +-40", V, 40), ("H +-40", Hh, 40)):
        sel = idx[np.abs(ang) <= m]
        rep[lab] = {"woofer solved/control dB,deg": res(s["inst"]["p_woofer"], c["inst"]["p_woofer"], sel), "horn solved/estimate dB,deg": res(s["inst"]["p_horn"], e["inst"]["p_horn"], sel)}
    print(json.dumps(rep, indent=1)); o = int(s["inst"]["i0"])
    T = pd.DataFrame({"f": f, **{f"W{a:+d}": 20*np.log10(np.abs(s["inst"]["p_woofer"][:, V[np.argmin(abs(ang-a))]]/c["inst"]["p_woofer"][:, V[np.argmin(abs(ang-a))]])) for a in (-40, -20, 0, 20, 40)},
        **{f"H{a:+d}": 20*np.log10(np.abs(s["inst"]["p_horn"][:, V[np.argmin(abs(ang-a))]]/e["inst"]["p_horn"][:, V[np.argmin(abs(ang-a))]])) for a in (-40, -20, 0, 20, 40)}})
    print("\nlevel change dB (W = woofer solved/control, H = horn solved/estimate), vertical angle:"); print(T[T.f.between(300, 2100)].round(1).iloc[::2].to_string(index=False))
    with ProcessPoolExecutor(6) as ex: D = pd.DataFrame(ex.map(job, [(n, fc) for n in NAMES for fc in (800, 850, 900, 1000)]))
    out = Path(__file__).resolve().parents[1]/"data/r1_verification"; D.to_csv(out/"r1_robust_decomposition.csv", index=False); T.to_csv(out/"r1_field_changes.csv", index=False); json.dump(rep, open(out/"r1_residuals.json", "w"), indent=1)
    print("\nrobust worst corner (blank = not robust):"); print(D.pivot(index="case", columns="fc", values="worst").reindex(NAMES).round(2).to_string()); print("\nbest nominal drop:"); print(D.pivot(index="case", columns="fc", values="best_nominal").reindex(NAMES).round(2).to_string())
