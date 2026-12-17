"""25 true-pinch horns with rectangular / superellipse mouths (owner 2026-12-16 09:25). size = real 1-inch W x H mm (solved for). asym = lower edge fitted round the woofer, centre spacing S."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from variant_geo import *; from concurrent.futures import ProcessPoolExecutor
C = dict(n=5., corner=14., corner_a=6.)
V = {
 "01_real_throat": ("Real BLD throat, rectangular mouth", 60, dict(C, size=(263, 222), waist=5.2, k=3.6, a0=11, a_v=28), None),
 "02_medium_throat": ("Same, medium pinch", 60, dict(C, size=(263, 222), waist=7., k=4., a_v=28), None),
 "03_gentle_throat": ("Same, gentle long pinch", 60, dict(C, size=(263, 222), waist=8.6, k=5.5, a_h=38, a_v=28), None),
 "04_fast_top_bottom": ("Top and bottom open early, like the real part", 60, dict(C, size=(263, 225), waist=5.5, k=3.4, a0=13, a_v=33, a_d=36), None),
 "05_corners_far_back": ("Corners swept well back", 60, dict(size=(268, 222), n=6., corner=18., corner_a=10., waist=6., a_v=28), None),
 "06_crisp_rectangle": ("Crisp rectangle", 60, dict(size=(268, 218), n=8., corner=8., corner_a=6., waist=6., a_v=28), None),
 "07_soft_superellipse": ("Soft superellipse", 60, dict(size=(263, 224), n=3.2, corner=8., corner_a=5., waist=6., a_v=28), None),
 "08_flat_front": ("Flat front, like the photos", 60, dict(size=(272, 220), n=6., corner=12., corner_a=3., waist=6., a_v=28, ridge=3., plane=True), None),
 "09_ridge_to_mouth": ("Ridge runs to the mouth sides", 60, dict(C, size=(268, 222), waist=6.5, ridge=4., corner_a=5., a_v=28), None),
 "10_ridge_flat_front": ("Long ridge, flat front", 60, dict(size=(275, 220), n=6., corner=13., corner_a=3., waist=6.5, ridge=7., a_v=28, plane=True), None),
 "11_broad_ridge": ("Broad soft ridge", 60, dict(C, size=(268, 222), waist=7., ridge=4., pow=3., a_v=28), None),
 "12_broad_ridge_flat": ("Broad ridge, flat front, gentle pinch", 60, dict(size=(275, 220), n=5., corner=13., corner_a=3., waist=8., ridge=5., pow=3., a_v=28, plane=True), None),
 "13_best60_body": ("Our best 60-degree horn's body + pinch", 60, dict(C, size=(247, 226), a_h=39, a_d=32, a_v=25, waist=6.5, k=3.6, q=2.6), None),
 "14_best50_body": ("Our best 50-degree horn's body + pinch", 50, dict(C, size=(266, 231), a_h=41, a_d=31, a_v=23.5, waist=6.5, k=3.7, q=2.6), None),
 "15_fav013_body": ("FAV-013 body + pinch", 50, dict(C, size=(329, 220), a_h=40, a_d=30, a_v=25, waist=6., k=3.6, q=2.4), None),
 "16_fav011_pinch": ("FAV-011 body + pinch", 60, dict(C, size=(262, 243), a_h=38, a_d=33, a_v=25, waist=6., k=3.6, q=2.4, ridge=2.), None),
 "17_fav010_rollback": ("FAV-010 idea: pinch, smaller, more rollback", 60, dict(C, size=(272, 228), waist=6.5, a_v=27, rho=36., end=225.), None),
 "18_asym10_best60": ("Best 60-degree body, fitted round the 10-inch", 60, dict(C, size=(247, 226), a_h=39, a_d=32, a_v=25, waist=6.5, k=3.6, q=2.6), dict(w="10", S=205.)),
 "19_asym10_real_throat": ("Real throat, fitted round the 10-inch", 60, dict(C, size=(268, 228), waist=5.2, k=3.6, a0=11, a_v=28), dict(w="10", S=220.)),
 "20_asym10_flat_ridge": ("Flat front, long ridge, round the 10-inch", 60, dict(size=(275, 226), n=6., corner=13., corner_a=3., waist=6.5, ridge=6., a_v=28, plane=True), dict(w="10", S=205.)),
 "21_asym10_fav013": ("FAV-013 body, round the 10-inch", 50, dict(C, size=(329, 228), a_h=40, a_d=30, a_v=25, waist=6., k=3.6, q=2.4), dict(w="10", S=220.)),
 "22_asym10_gentle": ("Gentle pinch, taller top, round the 10-inch", 60, dict(C, size=(265, 240), waist=8., k=4.8, a_h=39, a_v=27, ridge=2.), dict(w="10", S=210.)),
 "23_asym12_best60": ("Best 60-degree body, round the 12-inch", 60, dict(C, size=(255, 232), a_h=39, a_d=32, a_v=25, waist=6.5, k=3.6, q=2.6), dict(w="12", S=245.)),
 "24_asym12_wide": ("Wide rectangle, round the 12-inch", 60, dict(size=(335, 236), n=6., corner=14., corner_a=6., waist=6., a_h=42, a_d=33, a_v=26, k=3.8), dict(w="12", S=250.)),
 "25_asym12_ridge": ("Long ridge, round the 12-inch", 60, dict(C, size=(285, 236), waist=6.5, ridge=4., corner_a=5., a_v=27), dict(w="12", S=245.))}
OUT = H.ROOT/"docs/evidence/reference_speaker_2026-12-14/geometry_pinch/v25"
def resolve(k):
    """iterate mouth radii to the real target size and pinch strength to the target waist"""
    p = {a: b for a, b in V[k][2].items() if a != "size"}; W, Hh = V[k][2]["size"]; p.update(rx=W/F/2/.87, ry=Hh/F/2/1.05)
    for _ in range(4):
        a = solve_amp(p); I, O, _ = build(p, a); w, h = 2*O[..., 0].max()*F, 2*O[..., 1].max()*F
        if abs(w-W) < 1 and abs(h-Hh) < 1: break
        p["rx"] *= 1+(W/w-1)*.95; p["ry"] *= 1+(Hh/h-1)*.95
    return p, a, I*F, O*F
def one(k):
    try:
        p, a, I, O = resolve(k); m = metrics(I, O); d = dict(inner=I, outer=O)
        if V[k][3]:
            from hornlab_search.design.generators import grid; h = lower(I, V[k][3]["w"], V[k][3]["S"]); d["half"] = h; d["half_outer"] = grid.grid_outer_points(h, 3., half=True)
            import speaker_loop as SL; m["forward"] = round(float(SL.position(h[:, ::2], dict(woofer=V[k][3]["w"], x=dict(S=V[k][3]["S"], dp=0.)))[0])); m["low"] = round(float(-h[0, :, 1].min()))
        np.savez_compressed(OUT/f"{k}.npz", **d); return k, dict(params={a_: (float(b) if not isinstance(b, bool) else b) for a_, b in p.items()}, amp=float(a), **{q: (float(x) if isinstance(x, np.floating) else x) for q, x in m.items()})
    except Exception as e: return k, dict(fail=repr(e)[:200])
if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(6) as ex: D = dict(ex.map(one, V))
    (OUT/"variants.json").write_text(json.dumps(D, indent=1))
    for k, d in D.items(): print(k, d.get("fail") or {q: d[q] for q in ("waist", "at", "steepest", "reach", "crease", "size", "lip", "area", "amp", "forward", "low") if q in d})
