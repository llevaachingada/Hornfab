"""Slower top/bottom expansion near the driver, sides untouched (owner archive study 2026-12-16: directional throat expansion length).
Every wall point of the top/bottom moves forward by delay_v mm at a quarter of the depth, fading smoothly to 0 at the driver and at 95 % of the depth, weight sin^4 round the axis.
Mouth, lip, depth and the side walls do not move. 0 = unchanged; positive = slower, negative = faster. Keep it under about 14 mm: more makes a steep S-bend, which the owner rejects."""
import numpy as np
S5 = lambda t: (lambda q: q**3*(10+q*(6*q-15)))(np.clip(t, 0, 1))
BOX = (-6., 14.)
def apply(I, d):
    if not d: return I
    from hornlab_search.design.generators.registry import GeneratorError
    O = I.copy(); ph = np.linspace(0, np.pi/2, len(I))
    for i, p in enumerate(ph):
        z = I[i, :, 2]; j = int(z.argmax()); u = z[:j+1]/z[j]; n = z[:j+1]+d*np.sin(p)**4*S5(u/.25)*(1-S5((u-.25)/.70))
        if (np.diff(n) <= 0).any(): raise GeneratorError("top/bottom delay folds the wall")
        O[i, :j+1, 2] = n
    return O
