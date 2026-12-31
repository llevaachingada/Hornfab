import numpy as np
from scipy.optimize import least_squares
def to_p(ang_of_u, S, K=6): u = np.linspace(0, 1, K + 1)[:-1]; return np.r_[S, np.radians([ang_of_u(x) for x in u])]
def named(half, K=6, S=.19):
    """angle along the wall (deg) for textbook starts; all end flush with the baffle"""
    h = half
    from wavefit import wall_from
    cone = lambda u: h if u < .62 else h + (90 - h) * ((u - .62) / .38) ** 1.3
    def os(u):                                                   # hyperbola r^2 = a^2 + (x tan h)^2 (Winston flow line = Geddes OS), then flare
        s = u * S; x = np.linspace(0, .4, 4000); r = np.sqrt(.018 ** 2 + (x * np.tan(np.radians(h))) ** 2); l = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(r)))]; a = np.degrees(np.arctan(np.gradient(r, x)))
        return np.interp(s, l, a) + max(0, (u - .62) / .38) ** 1.3 * (90 - h)
    expo = lambda u: 6 + 84 * u ** 1.6
    pinch = lambda u: np.interp(u, [0, .12, .25, .4, .62, .8, 1], [-14, 0, 22, h - 6, h, h + 14, 90])
    return {k: to_p(f, S, K) for k, f in dict(cone=cone, hyperbola=os, exponential=expo, pinched=pinch).items()}
