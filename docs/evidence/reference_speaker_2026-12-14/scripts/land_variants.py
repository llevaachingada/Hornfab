"""Wide, short set (owner 2026-12-16 10:56: the near-square mouths look wrong for 80 x 50-60; less tall helps woofer spacing, wider is fine). Deliberately different horns, one solve each.
P* = our own best wide solved horns, exact shape at 1-inch size, solved to 16 kHz for the first time. L* = wall-law horns started from the P1 proportions (sides that open early and keep opening), corners swept back. Real 1-inch mm."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from wall_geo import *; from concurrent.futures import ProcessPoolExecutor
B = dict(WL.BASE, waist=8.5, pinch_in=14., turn_h=1.9, turn_v=.7, blend=.45, a_h=49., a_d=46., a_v=21.5, v_in=10., w=300., h=180., depth=134., lead=14., sweep=7., n=3.6, rho_h=16., rho_v=15., wide=3.2)
OPEN = dict(waist=12.7, pinch_in=8., a_h=46.)
V = {
 "L01_best_body": ("Our best wide horn's size, corners swept back, no pinch", 50, dict(OPEN, w=322., h=211., depth=152., lead=28.), None),
 "L02_best_body_pinch": ("Same with the pinch", 50, dict(w=322., h=211., depth=156., lead=22.), None),
 "L03_short_open": ("300 x 180, no pinch", 50, dict(OPEN), None),
 "L04_short_pinch": ("300 x 180, pinch", 50, {}, None),
 "L05_short_ath": ("300 x 180, real ATH throat width", 50, dict(waist=5., blend=.67, pinch_in=15., depth=140.), None),
 "L06_sixty": ("290 x 185, 60 degrees vertical, pinch", 60, dict(w=290., h=185., a_v=26., depth=119., waist=9., lead=12.), None),
 "L07_slim": ("320 x 160, as low as it goes", 50, dict(w=320., h=160., a_v=19., depth=124., lead=11., turn_h=2., rho_v=13.), None),
 "L08_wide": ("370 x 185, very wide", 50, dict(w=370., h=185., a_v=20., depth=152., a_h=52., turn_h=2., lead=13., n=4.2), None),
 "L09_compact": ("255 x 160, small", 60, dict(w=255., h=160., a_v=25., depth=104., waist=9., lead=10., rho_h=14., rho_v=13.), None),
 "L10_long_throat": ("300 x 180, 45 mm longer throat, pinch", 50, dict(pre=45.), None),
 "L11_long_open": ("300 x 180, 45 mm longer throat, no pinch", 50, dict(OPEN, pre=45.), None),
 "L12_crisp": ("330 x 190, crisp rectangle, flat front", 50, dict(w=330., h=190., n=7., lead=2., sweep=0., depth=148., a_d=41., a_h=45.), None),
 "L13_oval": ("340 x 195, oval, large soft roll", 50, dict(w=340., h=195., n=2.5, rho_h=26., rho_v=21., depth=142., lead=18., sweep=3., a_d=42.), None),
 "L14_ridge": ("310 x 180, strong ridge into the sides", 50, dict(w=310., ridge=13., a_h=55., pow=3., depth=138., lead=10.), None),
 "L15_ten": ("300 x 185, fitted round the 10-inch, 195 mm spacing", 50, dict(h=185., depth=138.), dict(w="10", S=195.)),
 "L16_twelve": ("340 x 200, fitted round the 12-inch, 228 mm spacing", 50, dict(w=340., h=200., depth=152., a_h=50.), dict(w="12", S=228.))}
PAR = {"P1": ("Solved before: best wide horn", 50), "P2": ("Solved before: best small wide horn", 60), "P3": ("Solved before: shallow, 60 degrees", 60), "P4": ("Solved before: long narrow throat, strong loading", 50), "P5": ("Solved before: very wide, beak lip", 50)}
OUT = Path(__file__).resolve().parents[1]/"geometry_pinch/land"
def params(k): return dict(B, **V[k][2])
if __name__ == "__main__":
    import wall_variants as W; W.V, W.OUT, W.params = V, OUT, params; D = {k: W.one(k)[1] for k in V}
    from hornlab_search.design.generators import grid
    for k, (t, v) in PAR.items():
        z = dict(np.load(OUT/f"{k}.npz")); I = z["inner"]; z["outer"] = grid.grid_outer_points(I, 3., check=False); np.savez_compressed(OUT/f"{k}.npz", **z); m = dict(size=[round(2*float(I[..., 0].max())+6), round(2*float(I[..., 1].max())+6), round(float(np.ptp(I[..., 2])))], lead=round(float(I[-1, :, 2].max()-I[0, :, 2].max()), 1), waist=12.7); D[k] = m
    for k, d in D.items(): print(k, d.get("fail") or {q: d[q] for q in ("waist", "at", "steepest", "area", "lip", "lead", "short", "size", "forward", "low") if q in d})
    (OUT/"variants.json").write_text(json.dumps(D, indent=1, default=float))
