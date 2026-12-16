"""Second variant set (owner 2026-12-16 10:02-10:10): top and bottom walls reach further forward than the sides, corners sweep back, every knob is one physical property (wall_law_family.py).
Most entries change ONE idea from W01, so the solves tell which idea helps. W04 has no pinch: the control. Real 1-inch mm."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from wall_geo import *; from concurrent.futures import ProcessPoolExecutor
B = dict(WL.BASE, waist=8.5, pinch_in=20., turn_h=1.5, turn_v=.9, blend=.5, a_h=43., a_d=41., a_v=27.5, v_in=18., w=250., h=230., depth=140., lead=16., sweep=10., n=4.5, rho_h=20., rho_v=20.); M = dict(B, a_v=23.5, depth=158., h=235.)
V = {
 "W01_base60": ("Base: 80 x 60, throat 17 mm wide, top and bottom lead", 60, {}, None),
 "W02_bld_waist": ("Throat as narrow as the real BLD", 60, dict(waist=4.8), None),
 "W03_strong_waist": ("Stronger pinch", 60, dict(waist=6.5), None),
 "W29_mild_waist": ("Mildest pinch", 60, dict(waist=10.5), None),
 "W30_long_throat": ("25 mm longer throat", 60, dict(pre=25.), None),
 "W31_longer_throat": ("50 mm longer throat, AudioHorn style", 60, dict(pre=50.), None),
 "W04_no_pinch": ("CONTROL: same horn, no pinch", 60, dict(waist=12.7), None),
 "W05_early_pinch": ("Pinch close to the driver, as on the real BLD", 60, dict(pinch_in=11.), None),
 "W06_quick_open": ("Opens faster after the pinch", 60, dict(turn_h=2.1), None),
 "W07_flat_front": ("CONTROL: no lead, sides as long as top and bottom", 60, dict(lead=1., sweep=2., a_d=36.), None),
 "W08_big_lead": ("Top and bottom lead by 28 mm", 60, dict(lead=28., a_h=44., depth=146., h=234.), None),
 "W09_long_ridge": ("Pinch ridge runs into the mouth sides", 60, dict(ridge=11., a_h=46.), None),
 "W10_broad_ridge": ("Broad soft ridge into the mouth", 60, dict(ridge=11., a_h=46., pow=2.6), None),
 "W11_crisp_rect": ("Crisp rectangle", 60, dict(n=7.5, a_d=43., sweep=12.), None),
 "W12_soft_mouth": ("Soft superellipse", 60, dict(n=3., a_d=38.), None),
 "W13_corners_back": ("Corners swept far back", 60, dict(sweep=24., a_d=44.), None),
 "W14_fifty": ("80 x 50: longer top and bottom", 50, {k: M[k] for k in ("a_v", "depth", "h")}, None),
 "W15_fifty_lead": ("80 x 50, lead 28 mm", 50, dict(a_v=23.5, depth=164., h=238., lead=28.), None),
 "W16_compact": ("Compact", 60, dict(w=225., h=212., depth=128., rho_h=16., rho_v=16.), None),
 "W17_wide": ("Wide mouth, deeper sides", 60, dict(w=300., h=232., a_d=39., lead=8., sweep=12.), None),
 "W18_deep_load": ("Tall and deep for throat loading", 60, dict(h=250., depth=158., w=262., lead=18.), None),
 "W19_big_roll": ("Large soft lip roll", 60, dict(rho_h=30., rho_v=28., w=266., h=240., depth=138., wrap=215.), None),
 "W20_slow_top": ("CONTROL: top and bottom open slowly", 60, dict(v_in=11., turn_v=.45), None),
 "W26_ath_throat": ("The real ATH throat and blend, our 80 x 60 mouth", 60, dict(waist=4.8, pinch_in=13., turn_h=1.65, turn_v=1.05, blend=.67, v_in=13., a_h=47., a_d=44., a_v=30.), None),
 "W27_even_turn": ("CONTROL: even turn, then straight walls (no ATH blend)", 60, dict(blend=0.), None),
 "W28_full_blend": ("Longest, slowest blend into the mouth", 60, dict(blend=1., a_h=46., a_d=43.), None),
 "W21_ten_60": ("80 x 60 round the 10-inch", 60, dict(h=236.), dict(w="10", S=212.)),
 "W22_ten_50": ("80 x 50 round the 10-inch", 50, dict(a_v=23.5, depth=160., h=242.), dict(w="10", S=214.)),
 "W23_ten_ridge": ("Long ridge, big lead, round the 10-inch", 60, dict(ridge=9., a_h=45., lead=24., h=238.), dict(w="10", S=212.)),
 "W24_twelve_60": ("80 x 60 round the 12-inch", 60, dict(h=246., depth=146., w=262.), dict(w="12", S=246.)),
 "W25_twelve_50": ("80 x 50 round the 12-inch", 50, dict(a_v=23.5, depth=166., h=250., w=262.), dict(w="12", S=248.))}
OUT = Path(__file__).resolve().parents[1]/"geometry_pinch/w25"
def params(k): return dict(B, **V[k][2])
def one(k):
    try:
        from hornlab_search.design.generators import grid; from shape_rule import release; p = params(k); m = check(p); I = np.array(WL.inner(p)[0]); d = dict(inner=I, outer=grid.grid_outer_points(I, 3., check=False)); r = lambda i: [round(float(x)) for x in release(np.c_[I[i, :, 2], np.hypot(I[i, :, 0], I[i, :, 1])], .33, [2000, 4000, 8000, 12700, 16000])[0]]
        if V[k][3]: from variant_geo import lower; import speaker_loop as SL; a = V[k][3]; h = lower(I, a["w"], a["S"]); d["half"] = h; d["half_outer"] = grid.grid_outer_points(h, 3., half=True); m["forward"] = round(float(SL.position(h[:, ::2], dict(woofer=a["w"], x=dict(S=a["S"], dp=0.)))[0])); m["low"] = round(float(-h[0, :, 1].min()))
        np.savez_compressed(OUT/f"{k}.npz", **d); return k, dict(params=p, guess_h=r(0), guess_v=r(48), **{q: (float(x) if isinstance(x, np.floating) else x) for q, x in m.items()})
    except Exception as e: return k, dict(fail=repr(e)[:300])
if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(5) as ex: D = dict(ex.map(one, V))
    (OUT/"variants.json").write_text(json.dumps(D, indent=1))
    for k, d in D.items(): print(k, d.get("fail") or {q: d[q] for q in ("waist", "at", "steepest", "lip", "lead", "short", "size", "guess_h", "guess_v", "forward", "low") if q in d})
