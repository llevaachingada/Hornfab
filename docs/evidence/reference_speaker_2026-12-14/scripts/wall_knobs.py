"""Does one knob move one property? Finite steps on a seed; prints the change of each measured shape property (real mm, deg)."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from wall_geo import *; from shape_rule import release
STEP = dict(waist=1., pinch_in=4., turn_h=.25, turn_v=.2, a_h=4., a_d=3., a_v=2.5, ridge=4., pow=1.5, v_in=5., w=15., h=12., depth=12., lead=8., sweep=8., n=1.5, rho_h=5., rho_v=5., wrap=25., blend=.4, pre=15.)
def props(p):
    c = check(p); I = WL.inner(p)[0]; f = lambda i: np.c_[I[i, :, 2], np.hypot(I[i, :, 0], I[i, :, 1])]; a = lambda i, fr: release(f(i), .33, fr)[0].mean()
    return dict(waist=c["waist"], waist_at=c["at"], steep=c["steepest"], area=c["area"], H_hi=a(0, [10000, 12700, 16000]), H_mid=a(0, [3150, 4000, 5000]), V_hi=a(48, [10000, 12700, 16000]), V_mid=a(48, [3150, 4000, 5000]), D45_mid=a(24, [4000, 6300]), lip_side=c["lip"][0], lip_corner=c["lip"][2], lip_top=c["lip"][4], W=c["size"][0], Ht=c["size"][1])
if __name__ == "__main__":
    S = dict(WL.BASE, waist=8.5, pinch_in=20., turn_h=1.5, turn_v=.9, v_in=18., a_h=43., a_d=41., w=250., h=230., depth=140., lead=16., sweep=10., blend=.5); b = props(S); print("seed     ", {k: round(float(v), 1) for k, v in b.items()}); print(check(S)); print(f"{'knob':9s}"+"".join(f"{k:>10s}" for k in b))
    for k, d in STEP.items():
        try: q = props(dict(S, **{k: S[k]+d})); print(f"{k:9s}"+"".join(f"{q[j]-b[j]:10.1f}" if abs(q[j]-b[j]) > .05 else f"{'.':>10s}" for j in b))
        except Exception as e: print(k, e)
    import collections; r = np.random.default_rng(1); bad = collections.Counter(); n = 150
    for _ in range(n):
        try: WL.inner({k: max(0., S[k]+(r.uniform(-1.2, 1.2)*STEP[k] if k != "waist" else r.uniform(-1.2, 2.))) for k in S})
        except Exception as e: bad[str(e)[:60]] += 1
    print("random horns refused:", sum(bad.values()), "of", n, bad)
