"""Fit one row of the wall law to the ATH ST260-BLD rows, with the even turn (blend 0) and with the ATH-type turn (blend free). Position error in real mm, beyond the first 12 mm of wall (ours starts at the driver's 2 deg, the BLD at -28)."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from wall_vs_ath import *
X = np.linspace(0, 1, 2001); S5 = W._S5; _e = lambda k: (lambda k: np.r_[0, np.cumsum((k[1:]+k[:-1])/2*np.diff(X))])(k/np.trapezoid(k, X))
T0 = _e(S5(X/.3)*S5((1-X)/.3)); T1 = _e(S5(X/.18)*(1+((X-.22)/.20)**2)**-1.5*S5((1-X)/.25))
def wall(v, blend):
    dip, pin, op, cov, rho, sf, Lb = v; s = np.arange(0, 260, .25); tn = lambda x: np.interp(np.clip(x, 0, 1), X, (1-blend)*T0+blend*T1); th = W.DRV+(dip-W.DRV)*W.turn(s/pin)+(cov-dip)*tn((s-pin)/op)+W.roll(s-sf, rho, Lb); k = int(np.argmax(th >= 178)) or len(s); z, r = W.integrate(th, .25); return z[:k], r[:k]+12.7, th[:k]
if __name__ == "__main__":
    for nm, p, x0 in (("side", 0., (-30, 14, 60, 42, 18, 60, 120)), ("45", math.pi/4, (2, 8, 50, 40, 18, 50, 120)), ("top", math.pi/2, (12, 8, 50, 40, 18, 50, 120))):
        z, r = ath(p); s, th = theta(z, r); g = np.arange(12, s[th < 170][-1], 2.); zz, rr = np.interp(g, s, z), np.interp(g, s, r)
        for lab, fixed in (("even turn", 0.), ("ATH turn", None)):
            lo, hi = [-60, 4, 15, 15, 5, 5, 5], [40, 30, 200, 60, 45, 180, 400]; best = None
            for m in (1., 1.4):
                x = list(x0); x[2] *= m; x = x+([.7] if fixed is None else []); f = lambda v: err(zz, rr, *wall(v[:7], fixed if fixed is not None else v[7])[:2]); q = least_squares(f, x, bounds=(lo+([0] if fixed is None else []), hi+([1.] if fixed is None else [])), x_scale=np.maximum(np.abs(x), 1), diff_step=1e-3, max_nfev=150)
                if best is None or q.cost < best.cost: best = q
            print(f"{nm:5s} {lab:10s} rms {np.sqrt(np.mean(best.fun**2)):.2f} max {best.fun.max():.2f} mm | dip {best.x[0]:.0f} pin {best.x[1]:.0f} open {best.x[2]:.0f} cov {best.x[3]:.0f} rho {best.x[4]:.0f} flare at {best.x[5]:.0f} length {best.x[6]:.0f}"+(f" blend {best.x[7]:.2f}" if fixed is None else ""))
