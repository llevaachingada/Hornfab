"""Plain readings of a solved body: beam widths, woofer-to-horn match, level drops. Fields are the solver's own (one source at a time, 10 m). No score identity, nothing here replaces the scoring in force.
Every width is the angle where the level has dropped 6 dB from the axis, left side plus right side (or down plus up). A side that never drops 6 dB inside 90 degrees counts as 90."""
import numpy as np
HORN, WOOFER, H, V = 0, 1, 0, 1; db = lambda p: 20*np.log10(np.abs(p)+1e-30)
def load(f): z = np.load(f); o = np.argsort(z["freqs_hz"]); return dict(f=z["freqs_hz"][o], a=z["angles_deg"], p=z["pressure"][o].astype(complex), dirs=z["balloon_dirs"], b=z["balloon_pressure"][o].astype(complex), z=z["impedance"][o], area=z["tag_areas_m2"] if "tag_areas_m2" in z.files else None)
def edge(a, v, side, drop=6.):
    """angle on one side (+1 or -1) where the level is first `drop` dB below the axis"""
    s = a*side >= 0; x, y = np.abs(a[s]), (v-v[np.argmin(np.abs(a))])[s]; k = np.argsort(x); x, y = x[k], y[k]; j = np.flatnonzero(y < -drop); return 90. if not len(j) else float(np.interp(-drop, [y[j[0]], y[j[0]-1]], [x[j[0]], x[j[0]-1]]))
def width(a, p, drop=6.): v = db(p); return edge(a, v, 1, drop)+edge(a, v, -1, drop)
def widths(d, src, plane): return np.array([width(d["a"], d["p"][i, src, plane]) for i in range(len(d["f"]))])
def mismatch(d, plane, half, i):
    """rms difference in dB between the woofer's and the horn's own pattern (each set to 0 dB on the axis) inside +-half degrees at frequency index i"""
    k = np.abs(d["a"]) <= half+.01; i0 = int(np.argmin(np.abs(d["a"]))); w, h = (db(d["p"][i, s, plane])-db(d["p"][i, s, plane, i0]) for s in (WOOFER, HORN)); return float(np.sqrt(np.mean((w[k]-h[k])**2)))
def match(d, lo, hi, plane=H, half=60.):
    """mean of that mismatch over a frequency band, on a log-frequency scale"""
    g = np.geomspace(lo, hi, 25); return float(np.mean(np.interp(np.log(g), np.log(d["f"]), [mismatch(d, plane, half, i) for i in range(len(d["f"]))])))
def at(d, y, f): return float(np.interp(np.log(f), np.log(d["f"]), y))
