"""Section-constrained ES600-drawing reconstruction, v3: swept panels + junction + diagonal.

What this is (and is not)
------------------------
The base surface is the FROZEN :mod:`_crowe_section_v2` mechanism, unchanged at
``diagonal_expansion_mm == 0``: the top wall is the real intersection
``z = sqrt((z_v + P)**2 - x**2) - P`` of the independently swept H and V
surfaces, with the inferred transverse crown and the rounded junction.  The
mechanism is a genuine swept-panel construction.  The limitation is the INPUT:
the H/V meridians are sparse raster readings of the published ES-600 drawing
1148-01-001, not original CAD and not Crowe's proprietary ES equation.  Label
it "ES600-drawing section reconstruction with a genuine swept-panel
mechanism"; do not call it a genuine Crowe ES450 reconstruction (Crowe's ES450
page publishes external geometry, a 39 mm TAD-specific throat and paid
IGES/STL halves, not the section law) and do not call it Crowe's original ES
equation.

v3 mechanism
------------
Exactly one new geometric control is implemented:

``diagonal_expansion_mm``
    A direction-dependent radial expansion inside the round-to-panel throat
    blend.  The radial addition is ``A * bump(t) * sin(2*phi)**2`` with
    ``t = (z_v - real_start) / (throat_blend_mm - real_start)``,
    ``bump(t) = smoothstep(t / 0.4) * smoothstep((1 - t) / 0.6)`` (maximum 1
    at ``t = 0.4``), and ``phi = 0`` on the H axis.  It is exactly zero at
    the source, exactly zero at the end of the throat blend (so the crown and
    the returned lip/edges are untouched), and exactly zero on the H and V
    axes.  It is a radial overlay on the v2 surface, not a replacement of the
    swept-panel law.

The diagnosis that places it on the throat-blend window (not on
``junction_power``) is measured at ``z = 15 mm`` on the 417x203 seed:
H = 20.20 mm, V = 18.93 mm, diagonal = 26.46 mm.  Sweeping
``junction_power`` 16/24/32/48 moves the diagonal only
26.04/26.34/26.46/26.54 mm (0.50 mm over the whole legal range); ``crown``
0/10/20/40 leaves it unchanged at 15 mm; ``throat_blend_mm`` 10/15/20/30
gives 26.89/26.89/26.46/22.67 mm.  The diagonal at that station is the
swept-panel corner exposed through the throat blend.  The p-norm is a small
corner-rounding effect, not the cause of the 26 mm value.  A new reference
section law is NOT added here; the remaining input uncertainty is the sparse
drawing.  A genuine change of the panel-intersection law is a new construction
and is staged after a research packet, not hidden in this kernel.

Staged deliberately absent
---------------------------
* ATH CORE (``a(p) = 5 + 35*SF(...) - 15*cos(p)**10``, ``n(p) = 6 +
  1.5*cos(p)**2``, ``s(p) = 0.6 + 0.23*cos(p)**2``) is a published OS-SE
  recipe; the native OSSE family already implements it.  Do not bolt it onto
  this section kernel.
* The documented BLD near-throat H restriction (ATH/Batik
  ``a0(psi) = 8 - 35*cos(psi)**4``, CAD H waist ``r/r0 = 0.378`` at
  ``z = 25.5 mm``, V open at ``22.25 mm``, total area/source 1.868,
  ``min A/A_hull = 0.876``) needs a BLD-inspired label and a total-area guard
  in a later pass.  It is not implemented here.
* A slower expansion or a late body relief is not a constriction.
"""
from functools import lru_cache
import math
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator

from ._rolled_rect_v1 import smoothstep
from . import _crowe_section_v2 as _v2

SCHEMA = 'crowe-section-study-v3'
REFERENCE = _v2.REFERENCE
SHAPE_KEYS = frozenset(set(_v2.SHAPE_KEYS) | {'diagonal_expansion_mm'})
#: Fixed window peak as a fraction of the throat blend.  The 40 % peak keeps
#: the transverse-area proxy within the 2e-4 numerical allowance at the 4 mm
#: design amplitude on every v3 seed (measured) while keeping the dense
#: diagonal curvature below ~0.4/mm; a 20 % peak at 6 mm reaches ~1.4/mm and is
#: not used.
DIAGONAL_PEAK_FRAC = 0.4


@lru_cache(maxsize=1)
def reference():
    return _v2.reference()


def _base_shape(shape):
    """The v2 parent shape.  The v3-only key is removed before any v2 call."""
    return {k: shape[k] for k in _v2.SHAPE_KEYS}


def validate_shape(shape):
    if set(shape) != SHAPE_KEYS:
        raise ValueError(f'section shape keys: missing={sorted(SHAPE_KEYS-set(shape))}, '
                         f'unknown={sorted(set(shape)-SHAPE_KEYS)}')
    _v2.validate_shape(_base_shape(shape))
    amp = shape['diagonal_expansion_mm']
    if isinstance(amp, bool) or not isinstance(amp, (int, float)) or not math.isfinite(amp):
        raise ValueError('diagonal_expansion_mm must be finite')
    if not 0 <= amp <= .15*shape['height_mm']:
        raise ValueError('diagonal_expansion_mm must be in [0, 15 percent of height]')


def section_profiles(shape, driver):
    """Dense (H,V) arrays [radius,z] before the driver throat blend (v2 law)."""
    return _v2.section_profiles(_base_shape(shape), driver)


def _sweep(shape, driver):
    """The frozen v2 sweep reconstruction; v3 does not alter it."""
    return _v2._sweep(_base_shape(shape), driver)


def _bump(t):
    """C1 window on the throat blend, max 1 at ``DIAGONAL_PEAK_FRAC``."""
    t = np.asarray(t, float)
    a = DIAGONAL_PEAK_FRAC
    return smoothstep(np.clip(t, 0.0, 1.0)/a)*smoothstep(np.clip((1.0-t)/(1.0-a), 0.0, 1.0))


def _evaluate(shape, driver, stations, phis, sweep):
    base = _v2._evaluate(_base_shape(shape), driver, stations, phis, sweep)
    amp = float(shape['diagonal_expansion_mm'])
    if amp == 0.0:
        return base
    s = np.asarray(stations, float)
    if s.ndim != 1 or np.any((s < 0) | (s > 1)):
        raise ValueError('stations must lie in [0,1]')
    ds, v, joint, pivot, crown, real_start = sweep
    zv = PchipInterpolator(ds, v, axis=0)(s)[:, 1]
    t = (zv-real_start)/(shape['throat_blend_mm']-real_start)
    bump = _bump(t)
    phi = np.asarray(phis, float).reshape(-1)
    ang = np.sin(2.0*phi)**2
    delta = amp*ang[:, None]*bump[None, :]
    rho = np.hypot(base[..., 0], base[..., 1])
    out = base.copy()
    factor = 1.0+delta/rho
    out[..., 0] *= factor
    out[..., 1] *= factor
    return out


def surface_at(shape, driver, stations, phis):
    return _evaluate(shape, driver, stations, phis, _sweep(shape, driver))


def _area_proxy(rho):
    """Quarter-area proxy per station; used only for the constriction guard."""
    dphi = (math.pi/2)/max(rho.shape[0]-1, 1)
    w = np.ones(rho.shape[0])
    w[0] = w[-1] = 0.5
    return 0.5*dphi*(w[:, None]*rho**2).sum(axis=0)


def _guard(pts):
    """No passage constriction: strict minimum radius, bounded area ripple.

    The physical passage criterion is the minimum wall radius: it must not
    decrease on the forward branch (``-1e-6 mm`` numerical slack, the family
    convention).  The transverse-area proxy is also checked, but with a
    ``2e-4`` relative allowance: at the directed depth-235 seed the 4 mm
    overlay has a converged local area ripple of ``1.3e-4`` relative while the
    minimum radius stays strictly monotone; that is shape redistribution, not
    a narrowing passage.  A strictly monotone *diagonal-only* radius is not
    claimed.
    """
    z = pts[..., 2]
    forward = int(np.argmax(z[pts.shape[0]//2]))+1
    rho = np.hypot(pts[..., 0], pts[..., 1])[:, :forward]
    area = _area_proxy(rho)
    minr = np.min(rho, axis=0)
    if np.any(np.diff(minr) < -1e-6):
        raise ValueError('diagonal expansion constricts the minimum wall radius')
    if np.any(np.diff(area) < -2e-4*max(float(area[-1]), 1.0)):
        raise ValueError('diagonal expansion constricts the transverse area')


def make_grid(shape, brief):
    """Return the quarter inner grid (n_phi, n_s+1, 3) in mm and metadata.

    At ``diagonal_expansion_mm == 0`` this is bit-identical to
    :func:`_crowe_section_v2.make_grid`; the v3 overlay is added only at the
    same v2 station sampling, so the source and returned attachment do not
    move.
    """
    validate_shape(shape)
    parent = _base_shape(shape)
    original, meta = _v2.make_grid(parent, brief)
    amp = float(shape['diagonal_expansion_mm'])
    if amp == 0.0:
        meta = dict(meta)
    else:
        stations = np.asarray(meta['stations'], float)
        pts = _evaluate(shape, brief['driver'], stations,
                        np.linspace(0, math.pi/2, int(shape['n_phi'])), _sweep(shape, brief['driver']))
        _guard(pts)
        original = pts
        meta = dict(meta)
    meta.update(construction_label=SCHEMA, shape=dict(shape),
                diagonal_expansion_mm=amp,
                diagonal_expansion_peak_frac=DIAGONAL_PEAK_FRAC,
                junction_power=float(shape['junction_power']),
                crown_mm=float(shape['crown_mm']),
                source_auto_angle_deg=float(brief['driver']['exit_angle_deg']))
    if 'junction' in meta:
        meta['reference_junction'] = meta.pop('junction')
    return original, meta


def outer_points(inner, shape):
    """The v2 explicit rear body on the v3 inner surface (unchanged law)."""
    return _v2.outer_points(inner, _base_shape(shape))
