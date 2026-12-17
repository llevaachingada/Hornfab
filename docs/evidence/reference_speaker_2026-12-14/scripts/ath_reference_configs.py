"""The real ATH ST260-BLD and the same horn without its pinch, as solver configs (exact 36 mm enlargement). Built on the R-OSSE formula that matches the CAD to 0.17 mm or better; only the first 6 mm follows the driver's 2 deg."""
import sys, yaml; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import variant_geo as VG, numpy as np, math; from wall_vs_ath import ath, err
CF = Path(__file__).resolve().parents[1]/"configs/handoff"; S = 18/12.7
P = dict(waist=0, a0=8., a_h=39.5, a_d=39.5, a_v=39.5, k=3., q=4.5, rx=130*S, ry=130*S, n=2., corner=0., corner_a=0., ridge=0., pow=4., entry=6., rho=13*S, end=195.)
def lip(amp):
    """lip radius per azimuth (enlarged mm) so that the rolled mouth edge reaches ATH's 130 mm like the original rollback"""
    from hornlab_search.design.generators import _directional_sculpt_v2 as DS; s, kn = VG.spec(P, amp); s = VG.N.spec_of(s, kn); s["laws"].update(r=.25, m=.82, b=.29); s["join_deg"] = 80.; o = []
    for q in (0, 22.5, 45, 67.5, 90):
        z, r, _ = DS.forward_row(DS.row_params(s["laws"], math.radians(q), 18.), 80., s["entry"], None, 0.); th = DS._wall_angle(z, r); a = np.r_[0, np.cumsum(np.hypot(np.diff(z), np.diff(r)))]; k0 = float(np.mean(np.gradient(np.radians(th), a)[-15:])); lo, hi = 8., 80.
        for _ in range(40): m = (lo+hi)/2; R = DS.return_arc(z[-1], r[-1], float(th[-1]), k0, m, 181., 12.)[1].max(); lo, hi = (m, hi) if R < 130*S else (lo, m)
        o.append(round(m, 2))
    return o
def config(name, amp, text):
    s, kn = VG.spec(P, amp); s["join_deg"] = 80.; s["return"]["rho_mm"] = dict(anchors=lip(amp)); print(name, "lip radii, real mm", [round(x/S, 1) for x in s["return"]["rho_mm"]["anchors"]]); s["laws"].update(r=.25, m=.82, b=.29); y = yaml.safe_load((CF/"TB_native_bld.yaml").read_text(encoding="utf8")); y.update(name=name, brief_file="brief_handoff2_v60_x18_16k.yaml", description=text); y["generator"]["rows"]["parent_spec"] = s; y["seed_params"] = kn; y["bounds"] = {q: dict(lo=x, hi=x, search=False) for q, x in kn.items()}; y["bounds"]["g_dp_a_h"] = dict(lo=kn["g_dp_a_h"]-1, hi=kn["g_dp_a_h"]+1, search=True); y["bounds"]["g_dp_a_v"] = dict(lo=kn["g_dp_a_v"]-1, hi=kn["g_dp_a_v"]+1, search=True)
    y["search"].update(fitness="home_handoff_16k_r4v60_x18", budget=1, max_attempts=40, popsize=6, sigma0=.2, seed=121899); (CF/f"{name}.yaml").write_text(yaml.safe_dump(y, sort_keys=False), encoding="utf8"); return VG.N.D.build(dict({k: v for k, v in y["generator"].items() if k not in ("name", "seed_policy")}, knobs=kn), yaml.safe_load((CF/y["brief_file"]).read_text(encoding="utf8")))
if __name__ == "__main__":
    for n, amp, t in (("R1_ath_bld", 35., "REFERENCE: ATH ST260-BLD (Batik), R-OSSE formula, 1-inch, 260 x 260 mm"), ("R2_ath_no_pinch", 0., "REFERENCE CONTROL: the same ATH body without the throat pinch")):
        I = config(n, amp, t)[0]/S; print(n, "size", [round(2*float(I[..., i].max())) for i in (0, 1)], "lip side/45/top", I[[0, 24, 48], :, 2].max(1).round(1), "waist", round(float(np.hypot(I[0, :100, 0], I[0, :100, 1]).min()), 2))
        if amp:
            for i, p in ((0, 0.), (24, math.pi/4), (48, math.pi/2)): z, r = ath(p); q = I[i]; k = int(q[:, 2].argmax()); j = int(np.argmax(np.hypot(q[:, 0], q[:, 1]))); e = err(q[8:j, 2], np.hypot(q[8:j, 0], q[8:j, 1]), z, r); print("   row", i, "distance to the ATH wall: rms", round(float(np.sqrt((e**2).mean())), 2), "max", round(float(e.max()), 2), "mm")
