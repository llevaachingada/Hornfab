"""Low, wide horn for the 12-inch with a 1.4-inch driver: what the archive already holds, and an estimate of its up-and-down behaviour. CPU only, no solve.

    .venv\\Scripts\\python.exe -B docs/handoffs/two_way_six_2026-12-29/scripts/low_wide.py        (writes data/low_wide.json, figures/low_wide_shapes.png)

Estimate = field of the stored horn alone, put where it would sit in front of the box, + field of the 12-inch solved under tuned W3 at 220 mm, ideal 48 dB per octave filters.
The place enters as phase k (dy sin a + dz (cos a - 1)), dy and dz from the horn's position to the centre of the microphones; fitted on five solved speakers it is right within 20 mm.
First lines of the output: the same trick for W1, W2 and W3 next to their real solves. The box's effect on the horn and the new horn's shadow on the cone are missing."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import crossover40 as X, vertical_null as VN, two_way_set as TW, speaker_loop as SL
RUN = "20261030T064105Z-screen-1206a5"; NAMES = ("1f61e74ce934", "5eaf55c8e385", "500f4e165eb9", "64f3f4152233", "2c29a3f9653a"); DRIVER_R = 62.     # mm, HF1440 is 124 mm across (retail data, 75 mm deep); other 1.4-inch bodies 132 to 145


def alone(p):
    """vertical cut of a horn alone on the grid of vertical_null.py, travel time removed"""
    z = np.load(Path(p) / "response.npz"); f, a, y = z["freqs_hz"].astype(float), z["v_angles_deg"].astype(float), np.asarray(z["p_v"]).conj(); o = int(np.argmin(abs(a))); k = 2 * np.pi * f / VN.C0
    y = y / y[:, [o]]; m, ph = np.log(abs(y) + 1e-12), np.angle(y); ph = np.concatenate([np.unwrap(ph[:, o::-1], axis=1)[:, :0:-1], np.unwrap(ph[:, o:], axis=1)], 1); H = np.exp(np.array([np.interp(np.log(VN.F), np.log(f), q) for q in m.T]).T + 1j * np.array([np.interp(VN.F, f, q) for q in ph.T]).T); return a, H


def estimate(q, a, H, fx, dy, dz):
    """q = solved speaker that lends its woofer. dy, dz: horn throat re the microphone centre of that solve, mm"""
    g = q["a"]; k = (g >= a.min()) & (g <= a.max()); t = np.radians(g[k]); h = np.array([np.interp(g[k], a, r.real) + 1j * np.interp(g[k], a, r.imag) for r in H]) * np.exp(1j * (2 * np.pi * VN.F / VN.C0)[:, None] * (dy * np.sin(t) + dz * (np.cos(t) - 1)) / 1e3); p = dict(q, a=g[k], H=h, W=q["W"][:, k], o=int(np.argmin(abs(g[k])))); return p, VN.ideal(p, fx, 8)


def wall(h): TW.HORNS["x"] = (RUN, h, ""); P = TW.quarter("x"); return P if P[..., 1].min() < -1 else SL.half(P)


def main():
    S = X.speakers(); out = {}; r = lambda p, HW: VN.read(p, HW); C = lambda n: json.loads((Path(S[n]["case"]) / "case.json").read_text())
    for n in ("tune_w1_3h", "tune_w2_1", "tune_w3_2", "tune_w3_2S220"):
        c = C(n); q = X.plane(X.engine(S[n]["case"], S[n]["standalone"], False)); a, H = alone(S[n]["standalone"]); po = c["pose"]["translation_mm"]
        for fx in (700, 750, 833): p, HW = estimate(q, a, H, fx, po[1] - c["frame_origin_m"][1] * 1e3, po[2]); out[f"check {n} {fx} Hz"] = dict(estimate=r(p, HW), solved=r(q, VN.ideal(q, fx, 8))); print(f"check {n}, {fx} Hz: estimate", r(p, HW), "solved", r(q, VN.ideal(q, fx, 8)))
    y0 = c["frame_origin_m"][1] * 1e3
    from tools.horn_sections import check
    for h in NAMES:
        P = wall(h); best = None
        for s in range(160, 262, 5):
            try: best = (s, SL.position(P, dict(woofer="12", x=dict(S=float(s), dp=0.)))[0]); break
            except RuntimeError: pass
        s, pose = best; throat = pose - np.ptp(P[..., 2]); over = 140 + s - 310; c = check(P); o = dict(spacing=s, ahead=pose, throat_behind_box_front=round(-throat, 1), axis_above_box_top=over, driver_into_box=round(max(0., DRIVER_R - over), 1), edge={k: round(float(v)) for k, v in c["edge_mm"].items()}, warnings=c["warnings"]); a, H = alone(Path("runs") / RUN / "designs" / h)
        for fx in (700, 750): p, HW = estimate(q, a, H, fx, 140. + s - y0, throat); o[f"estimate {fx} Hz"] = r(p, HW)
        out[h] = o; print(h, o)
    (X.H / "data/low_wide.json").write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf8", newline="\n"); figure(out)


def figure(out):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from tools.horn_sections import section
    import tune12 as T
    L = [("tuned W3", T.wall("w3_2"))] + [(h, wall(h)) for h in NAMES]; fig, ax = plt.subplots(2, len(L), figsize=(3.3 * len(L), 6.4), facecolor="white")
    for j, (n, P) in enumerate(L):
        k = len(P) // 2; side = P[k, :, 2].max(); zt = P[..., 2].max(); a = ax[0, j]
        for z in np.linspace(.08, .97, 13) * zt: s = section(P, z); a.plot(np.r_[s[:, 0], np.nan, -s[:, 0]], np.r_[s[:, 1], np.nan, s[:, 1]], color="#257de0" if z < side else "#e07a25", lw=1)
        a.plot(np.r_[P[:, -1, 0], np.nan, -P[:, -1, 0]], np.r_[P[:, -1, 1], np.nan, P[:, -1, 1]], color="#777", lw=1); a.set_xlim(-200, 200); a.set_ylim(-150, 150); a.set_title(f"{n}\n{2 * P[..., 0].max():.0f} x {np.ptp(P[..., 1]):.0f} x {np.ptp(P[..., 2]):.0f} mm inside", fontsize=10, loc="left"); b = ax[1, j]
        b.plot(P[k, :, 2], P[k, :, 0], color="#257de0", label="side wall, from above"); b.plot(P[-1, :, 2], P[-1, :, 1], color="#e07a25", label="top wall, from the side"); b.set_xlim(-5, 215); b.set_ylim(0, 200)
        for q in (a, b): q.set_aspect("equal"); [q.spines[v].set_visible(False) for v in ("top", "right")]
    ax[1, 0].legend(frameon=False, fontsize=8); fig.suptitle("Slices from the front (orange: past the side edge) and wall lines, mm", x=.01, ha="left"); fig.tight_layout(); fig.savefig(X.H / "figures/low_wide_shapes.png", dpi=80); plt.close(fig)


if __name__ == "__main__": main()
