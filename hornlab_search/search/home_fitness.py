"""Opt-in Home research search fitness ``home_w1_v1`` (close-out plan D-21, Phase S).

Why: on the 2026-12-09/10 Home campaigns the stored v11 J ranked rows only loosely like the W1
contract measurement (Spearman 0.47 / 0.58 on cma_a / cma_b), and cma_a improved J without
improving W1. This module gives CMA a fitness built from the contract measurement itself.

It is NOT an objective version: nothing is registered in ``objective/versions.py`` and no default
changes. A config opts in with ``search.fitness: home_w1_v1``; the evaluator then replaces the value
the optimiser sees and keeps the v11 J (including any size5 penalty) in ``terms["J_v11"]``.

Definition (V12-A A1 + A6 subset, Rev2 dossier section 5 / Appendix A; weights BW 3 : load 1):

    A1   = 0.5 * max(rms_H, rms_V) / 3 deg + 0.5 * sqrt((rms_H^2 + rms_V^2) / 2) / 3 deg
    LOAD = (0.6 * rms(d) + 0.4 * max(d)) / 0.15,  d = max(0, 0.5 - Re z_throat) over 900-5600 Hz
    MISS = 2 * ((miss_H / 5 deg)^2 + (miss_V / 5 deg)^2)     (angle outside the H/V windows)
    F    = min(A1 + LOAD / 3 + MISS + size_penalty, FITNESS_CAP)

W1 = ``metrics.home_measurement`` with ``HOME_POLICY_V1`` (first connected -6 dB width, H 900-8000,
V 1600-8000 Hz, log-frequency trapezoid mean/RMS about the horn's own angle). Ordering guarantees:
every valid measurement scores <= FITNESS_CAP (500) < UNMEASURED_FITNESS (700) < the evaluator's
failure penalty (1000), so a solved-but-unmeasurable horn never beats a measured one and never
ties a failure. The raw value and a saturation flag are stored. Additive ``fit_load_status`` /
``fit_load_n_*`` / ``fit_load_min_re_z`` / ``fit_size_status`` keys report typed input support;
they never change the numeric value or any pre-existing key, so ``home_w1_v1`` keeps its identity.
"""
from __future__ import annotations

import math

import numpy as np

from ..metrics import home_measurement as hm

FITNESS_ID = "home_w1_v1"
FITNESS_CAP = 500.0
UNMEASURED_FITNESS = 700.0
LOAD_BAND_HZ = (900.0, 5600.0)
LOAD_THRESHOLD = 0.5
LOAD_SCALE = 0.15
RMS_SCALE_DEG = 3.0
MISS_SCALE_DEG = 5.0
MISS_WEIGHT = 2.0
LOAD_WEIGHT = 1.0 / 3.0           # V12-A BW 3 : load 1


def _finite(x) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def load_deficit(freqs_hz, z_throat) -> tuple[float, float | None]:
    """V12-A A6 load deficit (0 when Re z >= 0.5 throughout 900-5600 Hz) and the band minimum."""
    if z_throat is None:
        return 0.0, None
    f = np.asarray(freqs_hz, dtype=float)
    re = np.real(np.asarray(z_throat))
    band = (f >= LOAD_BAND_HZ[0]) & (f <= LOAD_BAND_HZ[1]) & np.isfinite(re)
    if not band.any():
        return 0.0, None
    d = np.clip(LOAD_THRESHOLD - re[band], 0.0, None)
    value = (0.6 * math.sqrt(float(np.mean(d * d))) + 0.4 * float(d.max())) / LOAD_SCALE
    return float(value), float(re[band].min())


def home_w1_fitness(resp, size_penalty: float = 0.0) -> tuple[float, dict]:
    """``(fitness, terms)`` for one solved response. Never raises on a valid ``resp``."""
    m = hm.measure_home(h_freqs_hz=resp.freqs_hz, h_angles_deg=resp.h_angles_deg, h_spl_db=resp.spl_h_db,
                        v_freqs_hz=resp.freqs_hz, v_angles_deg=resp.v_angles_deg, v_spl_db=resp.spl_v_db,
                        policy=hm.HOME_POLICY_V1)
    terms: dict = {"fitness_id": FITNESS_ID, "w1_profile_id": m.policy_id, "w1_status": m.status}
    support = hm.fit_input_support(
        resp.freqs_hz, getattr(resp, "z_throat", None), size_penalty,
        band_lo_hz=LOAD_BAND_HZ[0], band_hi_hz=LOAD_BAND_HZ[1],
    )
    terms.update({
        "fit_load_status": support.load_status,
        "fit_load_n_band": support.load_n_band_bins,
        "fit_load_n_finite": support.load_n_finite,
        "fit_load_min_re_z": support.load_min_re_z,
        "fit_load_support_reason": support.load_reason,
        "fit_size_status": support.size_status,
        "fit_size_support_reason": support.size_reason,
    })
    for name, plane in (("h", m.h), ("v", m.v)):
        terms[f"w1_{name}_status"] = plane.status
        terms[f"w1_{name}_mean_deg"] = _finite(plane.mean.value) if plane.status == hm.STATUS_VALID else None
        terms[f"w1_{name}_rms_deg"] = _finite(plane.rms.value) if plane.status == hm.STATUS_VALID else None
        terms[f"w1_{name}_miss_deg"] = _finite(plane.miss.value) if plane.status == hm.STATUS_VALID else None
    size = _finite(size_penalty) or 0.0
    key = hm.measurement_order_key(m)
    if key.worst_plane_rms_deg is None:
        terms.update({"fit_raw": UNMEASURED_FITNESS, "fit_saturated": False, "fit_size": size,
                      "fit_reason": key.reason or m.reason})
        return UNMEASURED_FITNESS, terms
    worst, sym = float(key.worst_plane_rms_deg), float(key.symmetric_rms_deg)
    a1 = 0.5 * worst / RMS_SCALE_DEG + 0.5 * sym / RMS_SCALE_DEG
    miss_h = terms["w1_h_miss_deg"] or 0.0
    miss_v = terms["w1_v_miss_deg"] or 0.0
    miss = MISS_WEIGHT * ((miss_h / MISS_SCALE_DEG) ** 2 + (miss_v / MISS_SCALE_DEG) ** 2)
    load, min_re = load_deficit(resp.freqs_hz, getattr(resp, "z_throat", None))
    raw = a1 + LOAD_WEIGHT * load + miss + size
    fit = min(raw, FITNESS_CAP)
    terms.update({"w1_worst_rms_deg": worst, "w1_sym_rms_deg": sym, "fit_A1": a1,
                  "fit_load": load, "fit_min_re_z": min_re, "fit_angle_miss": miss, "fit_size": size,
                  "fit_raw": raw, "fit_saturated": raw > FITNESS_CAP})
    return float(fit), terms
