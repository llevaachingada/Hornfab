"""V12-A research-only diagnostic layer (additive; no production path).

This module implements the A1-A7 formulas of the 2026-12-09 V12-A architecture dossier
(``docs/handoffs/acoustic_intelligence_2026-12-09/
HornFab_Integrated_Opus_Architecture_Review_Rev2_2026-12-09.md``, section 5 / Appendix A)
as a **research diagnostic**, not an objective version.  Nothing here is registered in
``objective/versions.py``, imported by an evaluator, or used to rank a live search.

The layer exists to close the R03-R05 measurement defects without touching the frozen
V11 path:

* R03: ``detached_lobe_power`` is the scoped ``above & ~main`` power fraction with an
  explicit numerator/denominator and threshold identity.  The legacy all-outside
  fraction is retained separately (``outside_all_fraction``) and never reused as a
  detached-lobe term.
* R04: every balloon goes through ONE adapter that validates the layout string, grid
  shape, unit directions, theta-major ordering, phi seam, pole rows, finite rows and
  strictly increasing unique frequencies, and computes normalised sin(theta)
  solid-angle weights.  It refuses rather than interpolates or assumes coordinates.
* R05: the detached/main topology welds the two pole rows (a pole is one direction) and
  wraps phi, so a south-polar cap is not miscounted and a seam-straddling lobe is one
  island.  Grid/threshold sensitivity is reported, never hidden.

A1 reuses the existing ``home_w1_v1`` A1 term verbatim.  A2/A3/A4/A5/A6/A7 follow the
Appendix A formulas; the choices the dossier leaves open are declared in the term
``detail``/``support`` records and in :data:`CAVEATS`.  Unsupported/refused inputs are
never coerced to zero.

Pure numpy.  No solver, mesher, file I/O or run-directory writes.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from typing import Any

import numpy as np

from .acoustic_v2 import (
    _flood_main,
    _islands,
    balloon_di,
    loading_onset,
    sphere_weights,
)
from .home_measurement import STATUS_FAILED, STATUS_MISSING, STATUS_UNSUPPORTED, STATUS_VALID
from .home_measurement import HOME_POLICY_V1, fit_input_support, measure_home
from .polar import _threshold_db

__all__ = [
    "METHOD_VERSION",
    "CANONICAL_BALLOON_LAYOUT",
    "COMPOSITE_WEIGHTS",
    "TERM_ORDER",
    "CAVEATS",
    "STATUS_VALID", "STATUS_UNSUPPORTED", "STATUS_MISSING", "STATUS_FAILED",
    "V12DiagnosticError", "BalloonGridError", "UnsupportedBalloonLayout",
    "DuplicateFrequencyError",
    "BalloonGrid", "TermResult",
    "GRID_SUPPORT_SUPPORTED", "GRID_SUPPORT_COARSE", "GRID_STEP_LIMIT_DEG",
    "MIN_ACTUAL_DIRECTIONS", "MIN_EDGE_DIRECTIONS",
    "RESPONSE_DIGEST_VERSION", "response_content_digest",
    "parse_balloon_layout", "balloon_grid_from_arrays", "balloon_grid_from_response",
    "detached_lobe_power", "grid_sensitivity", "subset_dense_balloon",
    "seat_term", "edge_term", "beam_integrity_term", "axial_term", "load_term",
    "di_term", "a1_term", "composite_from_terms", "evaluate_response", "jsonable",
]

METHOD_VERSION = "v12_diagnostics.v1"
SCHEMA = "v12_diagnostics.v1"

#: The one layout string the adapter understands.  It is the exact wording stored by the
#: solver in ``Response.meta["balloon_layout"]``; the parser is deliberately narrow.
CANONICAL_BALLOON_LAYOUT = (
    "theta-major; theta 0..180 from +Z, phi 0..360 from +X toward +Y; "
    "NOT equal-area: weight by sin(theta)"
)

#: V12-A Appendix A coefficients.  They sum to 10 by construction; that is a numerical
#: convention, not a claim of equivalence with historical V11 scores.
COMPOSITE_WEIGHTS = {
    "A1": 3.0,
    "A2": 1.5,
    "A3": 1.0,
    "A4": 1.5,
    "A5": 1.5,
    "A6": 1.0,
    "A7": 0.5,
}
TERM_ORDER = ("A1", "A2", "A3", "A4", "A5", "A6", "A7")

TERM_LABELS = {
    "A1": "A1 beamwidth constancy",
    "A2": "A2 listening-area spectral consistency",
    "A3": "A3 coverage-edge spectral consistency",
    "A4": "A4 three-dimensional beam integrity",
    "A5": "A5 axial spectral quality",
    "A6": "A6 acoustic loading",
    "A7": "A7 directivity-index stability",
}

#: Common-support policy proposal from dossier section 5.1 (three in-band bins, 0.5 oct
#: maximum full raw gap).  It is a screening policy, not evidence of sufficient
#: resolution; every term reports the actual support.
MIN_BINS = 3
MAX_GAP_OCT = 0.5
#: Repeated pole samples are the same physical direction.  A larger spread than this is
#: a data inconsistency, not an acoustic finding (dense 45x91 neck runs show <= 0.0036 dB).
POLE_SPL_TOL_DB = 0.01
#: Unit-vector / angle-ordering tolerance.
_DIRECTION_TOL = 1e-6
_ANGLE_TOL = 1e-9

#: Preregistered support rule (PREREGISTRATION.md section 4 / Amendment 1 item 5):
#: an A2/A4 mask with fewer than 12 actual directions, or a grid step > 5 deg, is
#: COARSE_GRID.  The value is still reported; it is not used for a promotion decision.
GRID_SUPPORT_SUPPORTED = "SUPPORTED"
GRID_SUPPORT_COARSE = "COARSE_GRID"
GRID_STEP_LIMIT_DEG = 5.0
MIN_ACTUAL_DIRECTIONS = 12

#: A3 requires at least THREE directions per side of each plane (prereg section 4).
MIN_EDGE_DIRECTIONS = 3

#: Canonical response-identity digest scope.  It intentionally excludes path aliases,
#: compression, timings, VRAM and other non-content provenance so identical copies from
#: different runs collapse.  It includes every array the V12 diagnostics read plus the
#: observation/source/grid identity fields.
RESPONSE_DIGEST_VERSION = "v12_response_identity.v1"
DIGEST_ARRAY_FIELDS = (
    "freqs_hz", "h_angles_deg", "v_angles_deg", "spl_h_db", "spl_v_db",
    "spl_balloon_db", "balloon_dirs", "z_throat",
)
DIGEST_META_FIELDS = (
    "balloon_layout", "balloon_grid", "distance_m", "mesh_scale", "source_motion",
    "quadrants", "symmetry_plane", "angle_convention", "angle_count", "is_partial",
    "z_throat_convention", "spl_reference",
)
#: A2/A4 masks and the fixed inner ellipse from Appendix A A4.
SEAT_H_HALF_DEG = 30.0
SEAT_V_HALF_DEG = 10.0
INNER_H_HALF_DEG = 32.0
INNER_V_HALF_DEG = 20.0
#: A3 edge intervals from Appendix A A3.
EDGE_H_INTERVAL_DEG = (30.0, 40.0)
EDGE_V_INTERVAL_DEG = (10.0, 25.0)

THRESHOLD_6DB = float(_threshold_db(6.0))
THRESHOLD_CONVENTION = (
    "half-pressure 20*log10(0.5) = -6.0206 dB for the nominal -6 dB threshold; "
    "-9 and -12 dB are literal because metrics/polar.py only special-cases 6 and 3 dB"
)

#: Declared interpretations where Appendix A is silent or deliberately open (dossier
#: section 5.2).  They travel with every readout; they are not silently assumed facts.
CAVEATS = (
    "research_only: not an objective version, no winner, no ranking, weights provisional",
    "A4 detached-lobe power is above-threshold & not boresight-connected, weighted by "
    "normalised solid angle and linear power q=10**(D/10); the legacy all-outside "
    "fraction is a separate diagnostic (R03).",
    "A4/A2 frequency aggregation uses the actual stored in-band bins, no interpolation; "
    "the realised band and edge gaps are reported.",
    "A3 is research-only and NOT dossier-exact: Appendix A leaves r_Omega under-specified. "
    "The declared choice is E = D - <D>_f (A2 per-direction frequency mean removed); the "
    "literal RMS_f(D) variant is reported as a3_raw and is a sensitivity, not the term.",
    "A2/A4 support follows the preregistered rule: a mask with fewer than 12 actual "
    "directions or a grid step > 5 deg is COARSE_GRID; the value is reported but is not "
    "used for a promotion decision.",
    "A4 subcomponents use per-frequency directional weighted RMS followed by a "
    "log-frequency weighted RMS; the detached fraction also reports its integrated "
    "value. The 1% / 1 dB scales are initial references, not calibrated facts.",
    "Coarse-grid support is a declared sampling policy: hard refusal if one theta/phi "
    "step exceeds the full requested angular window; 'coarse' if fewer than ~5 samples "
    "span that window. It is not an acoustic threshold.",
    "A6 reuses home_w1_v1's equal-weight in-band load deficit for parity; it is not a "
    "new trapezoid weighting.",
    "A7 is on-axis-referenced full-sphere balloon DI. Listening-window sound-power DI, "
    "NACC and DI roughness are not computed; the on-axis DI slope is reported.",
    "An unresolved narrow lobe is not absent: the A4 support reports theta/phi steps and "
    "coarse-grid status, and a detached island narrower than one grid cell is not "
    "resolved by that stored balloon.",
    "Grid sensitivity is an every-other-sample decimation of the dense solve, near but "
    "not an exact 23x45 replica; it is a resolution sensitivity, not a coarse measurement "
    "and not a ranking.",
    "Current stored balloons are finite-radius pressure at the meta distance (10 m in this "
    "cohort) with an ideal normal source; far-field convergence is not validated and this "
    "is not a driver-informed, excursion-limited or thermal measurement.",
)


# --------------------------------------------------------------------------- errors


class V12DiagnosticError(ValueError):
    """Base class for a refused V12 diagnostic input."""


class BalloonGridError(V12DiagnosticError):
    """The stored balloon is structurally unusable."""


class UnsupportedBalloonLayout(V12DiagnosticError):
    """The meta layout is missing, equal-area, or not the supported theta-major layout."""


class DuplicateFrequencyError(V12DiagnosticError):
    """The frequency grid contains a duplicate sample (R06)."""


# --------------------------------------------------------------------------- adapter


@dataclass(frozen=True)
class BalloonGrid:
    """Validated theta-major balloon and its normalised solid-angle weights.

    ``spl_balloon_db`` has shape ``(n_freq, n_theta*n_phi)`` (theta-major).  Rows with a
    non-finite sample or inconsistent pole samples are present but typed ``invalid`` in
    ``row_status``; terms refuse those rows, never fill them.
    """

    freqs_hz: np.ndarray
    spl_balloon_db: np.ndarray
    dirs: np.ndarray
    theta_deg: np.ndarray
    phi_deg: np.ndarray
    weights: np.ndarray
    grid: tuple[int, int]
    layout: str
    theta_step_deg: float
    phi_step_deg: float
    row_status: tuple[str, ...]
    row_reason: tuple[str, ...]
    meta: dict
    derived: bool = False
    parent_grid: tuple[int, int] | None = None

    @property
    def n_theta(self) -> int:
        return int(self.grid[0])

    @property
    def n_phi(self) -> int:
        return int(self.grid[1])

    @property
    def n_dirs(self) -> int:
        return int(self.dirs.shape[0])

    def summary(self) -> dict:
        return {
            "grid": [int(self.grid[0]), int(self.grid[1])],
            "layout": self.layout,
            "derived_subset": bool(self.derived),
            "parent_grid": None if self.parent_grid is None else list(self.parent_grid),
            "n_freq": int(self.freqs_hz.size),
            "n_dirs": int(self.n_dirs),
            "theta_step_deg": float(self.theta_step_deg),
            "phi_step_deg": float(self.phi_step_deg),
            "weights_sum": float(np.sum(self.weights)),
            "valid_rows": int(sum(s == STATUS_VALID for s in self.row_status)),
            "invalid_rows": int(sum(s != STATUS_VALID for s in self.row_status)),
            "row_status": list(self.row_status),
            "row_reason": list(self.row_reason),
        }


def _layout_range(text: str) -> tuple[float, float] | None:
    """Parse a ``theta 0..180`` / ``phi 0..360`` phrase (tolerant separators)."""
    pattern = (
        r"(?:theta|phi)\s*0(?:\.0+)?\s*(?:\.\.|\.{3}|to|through|-|–)\s*"
        r"(180|360)(?:\.0+)?"
    )
    m = re.search(pattern, text)
    if not m:
        return None
    return 0.0, float(m.group(1))


def _normalise_weighting(weighting: Any) -> str:
    """Accept only sin(theta) weighting variants; refuse cos/equal/unknown."""
    s = str(weighting).strip().lower().replace("_", " ").replace("-", " ")
    s = " ".join(s.split())
    if not s:
        raise UnsupportedBalloonLayout("empty balloon weighting")
    if "cos" in s:
        raise UnsupportedBalloonLayout(
            f"cos_theta weighting is not supported (got {weighting!r}); need sin(theta)")
    if "equal" in s and "not equal" not in s:
        raise UnsupportedBalloonLayout("equal-area balloon weighting is not supported")
    if "sin" in s and "theta" in s:
        return "sin_theta"
    if s in ("sin", "sine", "sinusoidal"):
        return "sin_theta"
    raise UnsupportedBalloonLayout(
        f"unsupported balloon weighting {weighting!r}; only sin(theta) is accepted")


def parse_balloon_layout(layout: Any) -> dict:
    """Parse and validate ``meta['balloon_layout']``.

    Only the supported theta-major, theta 0..180 from +Z, phi 0..360 from +X, sin(theta)
    convention is accepted.  A dict form is accepted for callers that store the same facts
    structurally.  Equal-area, Fibonacci and cos(theta) weighting are refused because
    their weighting is not sin(theta); a value is never relabelled as sin_theta.
    """
    if isinstance(layout, dict):
        order = str(layout.get("order") or layout.get("layout") or "").lower()
        theta = layout.get("theta_range") or layout.get("theta")
        phi = layout.get("phi_range") or layout.get("phi")
        weighting = _normalise_weighting(layout.get("weighting", "sin_theta"))
        if "theta" not in order or "major" not in order:
            raise UnsupportedBalloonLayout(f"unsupported balloon order {order!r}")
        try:
            th = (float(theta[0]), float(theta[1]))
            ph = (float(phi[0]), float(phi[1]))
        except (TypeError, ValueError, IndexError) as exc:
            raise UnsupportedBalloonLayout("dict layout needs theta_range/phi_range") from exc
        if th != (0.0, 180.0) or ph != (0.0, 360.0):
            raise UnsupportedBalloonLayout(
                f"unsupported ranges theta={th!r} phi={ph!r}; need 0..180 and 0..360")
        return {"layout": str(layout), "weighting": weighting}

    if not isinstance(layout, str) or not layout.strip():
        raise UnsupportedBalloonLayout(
            "response meta has no balloon_layout; refusing to infer weighting")
    raw = layout.strip()
    s = raw.lower().replace("_", " ").replace("-", " ")
    s = " ".join(s.split())
    if "theta major" not in s and "theta first" not in s and "theta first index" not in s:
        raise UnsupportedBalloonLayout(f"unsupported balloon order in {raw!r}")
    if not re.search(r"theta\s*0(?:\.0+)?\s*(?:\.\.|\.{3}|to|through|-|–)\s*180", s):
        raise UnsupportedBalloonLayout(f"theta range 0..180 not declared in {raw!r}")
    if not re.search(r"phi\s*0(?:\.0+)?\s*(?:\.\.|\.{3}|to|through|-|–)\s*360", s):
        raise UnsupportedBalloonLayout(f"phi range 0..360 not declared in {raw!r}")
    if "cos" in s and "sin" not in s:
        raise UnsupportedBalloonLayout(
            f"cos(theta) weighting is not supported in {raw!r}")
    if "equal area" in s and "not equal area" not in s:
        raise UnsupportedBalloonLayout("equal-area balloon weighting is not supported")
    return {"layout": raw, "weighting": "sin_theta"}


def _validate_frequencies(freqs_hz) -> np.ndarray:
    f = np.asarray(freqs_hz, dtype=float)
    if f.ndim != 1 or f.size == 0:
        raise BalloonGridError(f"freqs_hz must be a non-empty 1-D array, got {f.shape}")
    if not np.all(np.isfinite(f)):
        raise BalloonGridError("freqs_hz contains non-finite values")
    if np.any(f <= 0.0):
        raise BalloonGridError("freqs_hz must be positive")
    d = np.diff(f)
    if np.any(d < 0.0):
        raise BalloonGridError("freqs_hz must be non-decreasing in stored order")
    if np.any(d == 0.0):
        dup = np.flatnonzero(d == 0.0)
        raise DuplicateFrequencyError(
            f"duplicate stored frequency at index {int(dup[0])}: {float(f[dup[0]]):g} Hz")
    return f


def _validate_balloon_geometry(dirs: np.ndarray, grid: tuple[int, int]) -> tuple[
        np.ndarray, np.ndarray, float, float]:
    n_t, n_p = grid
    n = n_t * n_p
    if dirs.ndim != 2 or dirs.shape != (n, 3):
        raise BalloonGridError(f"balloon_dirs must be ({n}, 3), got {dirs.shape}")
    if not np.all(np.isfinite(dirs)):
        raise BalloonGridError("balloon_dirs contains non-finite values")
    norms = np.linalg.norm(dirs, axis=1)
    if np.any(np.abs(norms - 1.0) > _DIRECTION_TOL):
        bad = int(np.argmax(np.abs(norms - 1.0)))
        raise BalloonGridError(
            f"balloon_dirs row {bad} is not a unit vector (|v|-1={float(norms[bad]-1.0):.3g})")

    z = np.clip(dirs[:, 2], -1.0, 1.0)
    theta = np.degrees(np.arccos(z))
    phi = np.degrees(np.arctan2(dirs[:, 1], dirs[:, 0])) % 360.0
    th2 = theta.reshape(n_t, n_p)
    ph2 = phi.reshape(n_t, n_p)

    block_theta = th2.mean(axis=1)
    if np.any(np.ptp(th2, axis=1) > _DIRECTION_TOL):
        raise BalloonGridError("theta is not constant inside a theta-major row block")
    if np.any(np.diff(block_theta) <= 0.0):
        raise BalloonGridError("theta blocks are not strictly increasing")
    if abs(float(block_theta[0])) > _DIRECTION_TOL:
        raise BalloonGridError(f"first theta block starts at {block_theta[0]:g} deg, not 0")
    if abs(float(block_theta[-1]) - 180.0) > _DIRECTION_TOL:
        raise BalloonGridError(
            f"last theta block ends at {block_theta[-1]:g} deg, not 180")
    d_theta = np.diff(block_theta)
    if np.ptp(d_theta) > _DIRECTION_TOL:
        raise BalloonGridError("theta grid is not uniformly spaced")

    for i in range(n_t):
        p = ph2[i]
        if i in (0, n_t - 1):
            continue
        if abs(float(p[0])) > _DIRECTION_TOL:
            raise BalloonGridError(
                f"theta block {i} does not start at phi=0 (starts {p[0]:g})")
        dp = np.diff(p)
        if np.any(dp <= 0.0):
            raise BalloonGridError(f"phi ordering is not strictly increasing in block {i}")
        if np.ptp(dp) > _DIRECTION_TOL:
            raise BalloonGridError(f"phi is not uniformly spaced in block {i}")
        if abs(float(p[-1] + dp[0]) - 360.0) > _DIRECTION_TOL:
            raise BalloonGridError(
                f"phi seam is not 0..360 exclusive in block {i} "
                f"(last={p[-1]:g}, step={dp[0]:g})")

    north = dirs[:n_p]
    south = dirs[-n_p:]
    if np.ptp(north, axis=0).max() > _DIRECTION_TOL or not np.allclose(
            north, (0.0, 0.0, 1.0), atol=_DIRECTION_TOL):
        raise BalloonGridError("north pole row is not the single +Z direction")
    if np.ptp(south, axis=0).max() > _DIRECTION_TOL or not np.allclose(
            south, (0.0, 0.0, -1.0), atol=_DIRECTION_TOL):
        raise BalloonGridError("south pole row is not the single -Z direction")

    th_r = np.radians(theta)
    ph_r = np.radians(phi)
    expected = np.column_stack((
        np.sin(th_r) * np.cos(ph_r),
        np.sin(th_r) * np.sin(ph_r),
        np.cos(th_r),
    ))
    dev = float(np.max(np.abs(expected - dirs)))
    if dev > _DIRECTION_TOL:
        raise BalloonGridError(
            f"stored directions do not match theta-major +Z/+X mapping (max dev {dev:.3g})")

    # ``block_theta`` is already in degrees.
    return theta, phi, float(d_theta[0]), float(360.0 / n_p)


def balloon_grid_from_arrays(spl_balloon_db, balloon_dirs, freqs_hz, meta) -> BalloonGrid:
    """Validate one stored balloon and return the canonical adapter.

    Structural defects (layout, shape, non-finite/unit directions, ordering, seam, poles,
    duplicate frequencies) raise :class:`V12DiagnosticError` subclasses.  A frequency row
    with a non-finite sample or inconsistent repeated pole samples is kept but typed
    ``invalid`` so terms can refuse that row without inventing a value.
    """
    if not isinstance(meta, dict):
        raise UnsupportedBalloonLayout("response meta is not a dict")
    layout = meta.get("balloon_layout")
    parsed = parse_balloon_layout(layout)
    grid_raw = meta.get("balloon_grid")
    try:
        n_t, n_p = int(grid_raw[0]), int(grid_raw[1])
    except (TypeError, ValueError, IndexError) as exc:
        raise BalloonGridError(f"invalid balloon_grid {grid_raw!r}") from exc
    if n_t < 3 or n_p < 3:
        raise BalloonGridError(f"balloon grid {n_t}x{n_p} too small for quadrature")

    f = _validate_frequencies(freqs_hz)
    b = np.asarray(spl_balloon_db, dtype=float)
    if b.ndim == 1:
        b = b[None, :]
    if b.ndim != 2 or b.shape != (f.size, n_t * n_p):
        raise BalloonGridError(
            f"spl_balloon_db shape {b.shape} does not match ({f.size}, {n_t * n_p})")
    d = np.asarray(balloon_dirs, dtype=float)
    theta, phi, theta_step, phi_step = _validate_balloon_geometry(d, (n_t, n_p))

    th_nodes = np.radians(theta.reshape(n_t, n_p).mean(axis=1))
    dth = np.diff(th_nodes)
    wt = np.zeros(n_t)
    wt[0] = dth[0] / 2.0
    wt[-1] = dth[-1] / 2.0
    if n_t > 2:
        wt[1:-1] = (dth[:-1] + dth[1:]) / 2.0
    w = np.repeat(wt * np.sin(th_nodes), n_p) / float(n_p)
    total = float(w.sum())
    if not math.isfinite(total) or total <= 0.0:
        raise BalloonGridError("solid-angle weights are not positive/finite")
    w = w / total
    if abs(float(w.sum()) - 1.0) > 1e-12:
        raise BalloonGridError("solid-angle weights are not normalised")

    row_status: list[str] = []
    row_reason: list[str] = []
    for i in range(f.size):
        row = b[i]
        finite = np.isfinite(row)
        if not np.all(finite):
            k = int(np.count_nonzero(~finite))
            row_status.append(STATUS_FAILED)
            row_reason.append(
                f"{k} of {row.size} balloon samples are non-finite; row refused")
            continue
        north = row[:n_p]
        south = row[-n_p:]
        spread = max(float(np.ptp(north)), float(np.ptp(south)))
        if spread > POLE_SPL_TOL_DB:
            row_status.append(STATUS_FAILED)
            row_reason.append(
                f"repeated pole samples disagree by {spread:.4g} dB "
                f"(tolerance {POLE_SPL_TOL_DB:g} dB); row refused")
            continue
        row_status.append(STATUS_VALID)
        row_reason.append("")

    return BalloonGrid(
        freqs_hz=f,
        spl_balloon_db=b,
        dirs=d,
        theta_deg=theta,
        phi_deg=phi,
        weights=w,
        grid=(n_t, n_p),
        layout=parsed["layout"],
        theta_step_deg=theta_step,
        phi_step_deg=phi_step,
        row_status=tuple(row_status),
        row_reason=tuple(row_reason),
        meta=dict(meta),
    )


def balloon_grid_from_response(resp) -> BalloonGrid:
    """Adapter from a stored ``Response`` (read-only, no file access)."""
    spl = getattr(resp, "spl_balloon_db", None)
    dirs = getattr(resp, "balloon_dirs", None)
    freqs = getattr(resp, "freqs_hz", None)
    meta = getattr(resp, "meta", None) or {}
    if spl is None or dirs is None:
        raise BalloonGridError("response carries no spl_balloon_db/balloon_dirs")
    return balloon_grid_from_arrays(spl, dirs, freqs, meta)


def _canonical_array(value) -> bytes:
    """Canonical bytes for one response array (dtype, shape and C-order payload)."""
    if value is None:
        return b"<none>"
    arr = np.asarray(value)
    dtype = np.complex128 if np.iscomplexobj(arr) else np.float64
    arr = np.ascontiguousarray(arr.astype(dtype, copy=False))
    return b"|".join((
        str(arr.shape).encode("ascii"),
        np.dtype(dtype).str.encode("ascii"),
        arr.tobytes(order="C"),
    ))


def response_content_digest(resp) -> str:
    """SHA-256 of the canonical response identity (arrays + identity meta).

    The digest deliberately excludes file paths, compression, timings, VRAM and other
    non-content provenance, so byte-identical copies from different runs collapse to one
    identity.  It includes every array the V12 diagnostics read and the observation/source/
    grid identity fields listed in :data:`DIGEST_META_FIELDS`, plus backend and n_dof.
    """
    h = hashlib.sha256()
    h.update(RESPONSE_DIGEST_VERSION.encode("ascii") + b"\n")
    for name in DIGEST_ARRAY_FIELDS:
        h.update(name.encode("ascii") + b":")
        h.update(_canonical_array(getattr(resp, name, None)))
        h.update(b"\n")
    meta = getattr(resp, "meta", None)
    if not isinstance(meta, dict):
        meta = {}
    identity = {key: meta.get(key) for key in DIGEST_META_FIELDS}
    identity["backend"] = getattr(resp, "backend", None)
    identity["n_dof"] = getattr(resp, "n_dof", None)
    h.update(json.dumps(identity, sort_keys=True, separators=(",", ":"),
                        default=str).encode("utf-8"))
    return h.hexdigest()


# --------------------------------------------------------------------------- helpers


@dataclass(frozen=True)
class TermResult:
    """One V12-A term: a value or a typed refusal, plus support and provenance."""

    term: str
    label: str
    value: float | None
    unit: str
    status: str
    reason: str
    support: dict
    detail: dict


def _empty_support() -> dict:
    return {
        "n_dirs": None,
        "n_freq": None,
        "max_gap_oct": None,
        "grid": None,
        "grid_support": None,
        "band_hz": None,
        "realized_hz": None,
        "edge_gap_oct": None,
        "reason": "",
    }


def _nonvalue(term: str, status: str, reason: str, support: dict | None = None) -> TermResult:
    s = _empty_support()
    if support:
        s.update(support)
    s["reason"] = reason
    return TermResult(term=term, label=TERM_LABELS[term], value=None, unit="normalized",
                      status=status, reason=reason, support=s, detail={})


def _support_from_band(band: dict, *, n_dirs=None, grid=None, grid_support=None,
                       extra: dict | None = None) -> dict:
    s = {
        "n_dirs": n_dirs,
        "n_freq": int(band.get("n_in_band") or 0),
        "max_gap_oct": band.get("max_gap_oct"),
        "grid": grid,
        "grid_support": grid_support,
        "band_hz": list(band.get("band_hz") or []),
        "realized_hz": band.get("realized_hz"),
        "edge_gap_oct": band.get("edge_gap_oct"),
        "reason": band.get("reason") or "",
    }
    if extra:
        s.update(extra)
    return s


def _band_support(freqs, lo: float, hi: float, *, min_bins: int = MIN_BINS,
                  max_gap_oct: float = MAX_GAP_OCT) -> dict:
    """Actual-bin band support with a real bracket; no interpolation is performed."""
    lo = float(lo)
    hi = float(hi)
    out = {
        "status": STATUS_UNSUPPORTED,
        "reason": "",
        "band_hz": [lo, hi],
        "realized_hz": None,
        "n_in_band": 0,
        "n_grid": 0,
        "first_index": None,
        "last_index": None,
        "max_gap_oct": None,
        "edge_gap_oct": None,
        "bracketed": False,
        "interpolated": False,
    }
    f = np.asarray(freqs, dtype=float)
    if f.ndim != 1 or f.size < 2:
        out["reason"] = "frequency grid has fewer than two samples"
        return out
    if not np.all(np.isfinite(f)) or np.any(f <= 0.0) or np.any(np.diff(f) <= 0.0):
        out["reason"] = "frequency grid must be finite, positive and strictly increasing"
        return out
    out["n_grid"] = int(f.size)

    def _close(x, y):
        return abs(float(x) - float(y)) <= 1e-9 * max(1.0, abs(float(x)), abs(float(y)))

    i_lo = int(np.searchsorted(f, lo, side="left"))
    left_exact = i_lo < f.size and _close(float(f[i_lo]), lo)
    if left_exact:
        left_idx = first_in = i_lo
    else:
        left_idx = i_lo - 1
        first_in = i_lo
        if left_idx < 0 or first_in >= f.size:
            out["reason"] = f"stored grid does not bracket the lower band edge {lo:g} Hz"
            return out

    i_hi = int(np.searchsorted(f, hi, side="left"))
    right_exact = i_hi < f.size and _close(float(f[i_hi]), hi)
    if right_exact:
        right_idx = last_in = i_hi
    else:
        right_idx = i_hi
        last_in = i_hi - 1
        if right_idx >= f.size or last_in < 0:
            out["reason"] = f"stored grid does not bracket the upper band edge {hi:g} Hz"
            return out

    if first_in > last_in:
        out["reason"] = f"no real stored bin inside {lo:g}-{hi:g} Hz"
        return out
    n_in = int(last_in - first_in + 1)
    if n_in < int(min_bins):
        out["reason"] = (
            f"only {n_in} real stored bin(s) inside {lo:g}-{hi:g} Hz "
            f"(minimum {int(min_bins)})")
        return out

    seg = f[left_idx:right_idx + 1]
    gaps = np.diff(np.log2(seg))
    max_full = float(gaps.max()) if gaps.size else 0.0
    if max_full > float(max_gap_oct) * (1.0 + 1e-12):
        out["reason"] = (
            f"largest full raw log-frequency gap {max_full:.3f} oct exceeds the "
            f"{float(max_gap_oct):g} oct screening cap")
        return out

    edge_lo = 0.0 if left_exact else float(math.log2(float(f[first_in]) / lo))
    edge_hi = 0.0 if right_exact else float(math.log2(hi / float(f[last_in])))
    out.update({
        "status": STATUS_VALID,
        "realized_hz": [float(f[first_in]), float(f[last_in])],
        "n_in_band": n_in,
        "first_index": int(first_in),
        "last_index": int(last_in),
        "max_gap_oct": max_full,
        "edge_gap_oct": [edge_lo, edge_hi],
        "bracketed": True,
    })
    return out


def _log_weights(freqs) -> np.ndarray | None:
    f = np.asarray(freqs, dtype=float)
    if f.ndim != 1 or f.size < 2 or np.any(np.diff(f) <= 0.0):
        return None
    d = np.diff(np.log2(f))
    total = float(d.sum())
    if not math.isfinite(total) or total <= 0.0:
        return None
    w = np.zeros_like(f)
    w[:-1] += d / 2.0
    w[1:] += d / 2.0
    w /= total
    if not np.all(np.isfinite(w)):
        return None
    return w


def _weighted_quantile(values, weights, q: float) -> float:
    """Linear interpolation of the weighted CDF (declared provisional)."""
    v = np.asarray(values, dtype=float)
    w = np.asarray(weights, dtype=float)
    ok = np.isfinite(v) & np.isfinite(w) & (w > 0.0)
    v, w = v[ok], w[ok]
    if v.size == 0:
        return float("nan")
    order = np.argsort(v, kind="stable")
    v, w = v[order], w[order]
    cdf = np.cumsum(w) / float(w.sum())
    q = min(1.0, max(0.0, float(q)))
    if q <= cdf[0]:
        return float(v[0])
    idx = int(np.searchsorted(cdf, q, side="left"))
    if idx >= v.size:
        return float(v[-1])
    if cdf[idx] == q:
        return float(v[idx])
    prev = cdf[idx - 1] if idx > 0 else 0.0
    span = cdf[idx] - prev
    if span <= 0.0:
        return float(v[idx])
    t = (q - prev) / span
    return float(v[idx - 1] + t * (v[idx] - v[idx - 1]))


def _fit_linear(x, y, w) -> tuple[float, float, np.ndarray]:
    """Weighted least-squares ``y = intercept + slope*x`` and residuals."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    w = np.asarray(w, dtype=float)
    xbar = float(np.sum(w * x))
    ybar = float(np.sum(w * y))
    dx = x - xbar
    denom = float(np.sum(w * dx * dx))
    if not math.isfinite(denom) or denom <= 0.0:
        return float("nan"), float("nan"), np.full_like(y, np.nan)
    slope = float(np.sum(w * dx * (y - ybar)) / denom)
    intercept = float(ybar - slope * xbar)
    return slope, intercept, y - (intercept + slope * x)


def _relative_levels(adapter: BalloonGrid) -> np.ndarray:
    """D(f, Omega) = L - L(axis), axis = mean of the theta=0 pole row."""
    n_p = adapter.n_phi
    ref = np.mean(adapter.spl_balloon_db[:, :n_p], axis=1)
    return adapter.spl_balloon_db - ref[:, None]


def _hv_angles(adapter: BalloonGrid) -> tuple[np.ndarray, np.ndarray]:
    x, y, z = adapter.dirs[:, 0], adapter.dirs[:, 1], adapter.dirs[:, 2]
    h = np.degrees(np.arctan2(x, z))
    v = np.degrees(np.arctan2(y, z))
    return h, v


def _invalid_rows(adapter: BalloonGrid, first: int, last: int) -> list[int]:
    return [i for i in range(first, last + 1) if adapter.row_status[i] != STATUS_VALID]


def _grid_support(adapter: BalloonGrid, h_half_deg: float, v_half_deg: float,
                  n_actual_dirs: int) -> dict:
    """Preregistered A2/A4 support rule (not an acoustic threshold).

    A mask with fewer than 12 actual (positive-solid-angle) directions, or a grid step
    > 5 deg, is ``COARSE_GRID``: the value is still reported but is not usable for a
    promotion decision.  There is no hard grid-step refusal; only an unusable/empty mask
    is refused by the caller before this point.
    """
    th = float(adapter.theta_step_deg)
    ph = float(adapter.phi_step_deg)
    step_bad = th > GRID_STEP_LIMIT_DEG + 1e-9 or ph > GRID_STEP_LIMIT_DEG + 1e-9
    dirs_bad = int(n_actual_dirs) < MIN_ACTUAL_DIRECTIONS
    if step_bad or dirs_bad:
        bits = []
        if dirs_bad:
            bits.append(f"mask has {int(n_actual_dirs)} actual directions "
                        f"(< {MIN_ACTUAL_DIRECTIONS})")
        if step_bad:
            bits.append(f"grid step theta {th:.4f} deg / phi {ph:.4f} deg "
                        f"(> {GRID_STEP_LIMIT_DEG:g} deg)")
        return {
            "status": GRID_SUPPORT_COARSE,
            "decision_usable": False,
            "reason": "COARSE_GRID: " + "; ".join(bits),
            "theta_step_deg": th,
            "phi_step_deg": ph,
            "n_actual_dirs": int(n_actual_dirs),
        }
    return {
        "status": GRID_SUPPORT_SUPPORTED,
        "decision_usable": True,
        "reason": "",
        "theta_step_deg": th,
        "phi_step_deg": ph,
        "n_actual_dirs": int(n_actual_dirs),
    }


def _mask_weight(adapter: BalloonGrid, mask: np.ndarray, *, label: str) -> tuple[np.ndarray, dict]:
    wm = adapter.weights[mask]
    total = float(wm.sum())
    n_pos = int(np.count_nonzero(wm > 0.0))
    if not math.isfinite(total) or total <= 0.0 or n_pos < 3:
        return wm, {
            "status": STATUS_UNSUPPORTED,
            "reason": f"{label} mask has no usable solid-angle support "
                      f"(sum_w={total:g}, positive-weight cells={n_pos})",
        }
    return wm, {"status": STATUS_VALID, "reason": "", "sum_w": total,
                "n_positive_weight_cells": n_pos}


def _detached_components(rel2d: np.ndarray, weights2d: np.ndarray, thr: float) -> dict:
    """Above-threshold components with welded pole rows and phi-wrapped topology."""
    above = rel2d >= thr
    # A pole is one physical direction: decide the whole row from its mean, not from
    # per-phi numerical noise.  This is the R05 polar-cap fix.
    for i in (0, rel2d.shape[0] - 1):
        above[i, :] = bool(np.mean(rel2d[i, :]) >= thr)
    main = _flood_main(above)
    detached = above & ~main
    q = 10.0 ** (rel2d / 10.0)
    denom = float(np.sum(weights2d * q))
    if not math.isfinite(denom) or denom <= 0.0:
        return {
            "status": STATUS_FAILED,
            "reason": "non-positive or non-finite radiated power under the quadrature",
            "fraction": float("nan"),
            "numerator": float("nan"),
            "denominator": float("nan"),
            "outside_all_fraction": float("nan"),
            "outside_numerator": float("nan"),
            "outside_denominator": float("nan"),
            "island_count": -1,
            "max_detached_db": float("nan"),
        }
    numerator = float(np.sum(weights2d * q * detached))
    outside_numerator = float(np.sum(weights2d * q * ~main))
    out = {
        "status": STATUS_VALID,
        "reason": "",
        "fraction": float(numerator / denom),
        "numerator": numerator,
        "denominator": denom,
        "outside_all_fraction": float(outside_numerator / denom),
        "outside_numerator": outside_numerator,
        "outside_denominator": denom,
        "island_count": int(_islands(detached)),
        "max_detached_db": float("nan"),
    }
    if detached.any():
        out["max_detached_db"] = float(np.max(rel2d[detached]))
    return out


def detached_lobe_power(adapter: BalloonGrid, drop_db: float = 6.0) -> dict:
    """Scoped per-frequency detached-lobe power (R03) and -9/-12 dB diagnostics.

    For each frequency the main region is the connected above-threshold region that
    contains boresight (phi-wrapped, pole rows welded).  The detached fraction is

        sum(w * q over (above & ~main)) / sum(w * q over all valid cells),  q=10**(D/10)

    where ``w`` is the normalised sin(theta) solid-angle weight and ``D`` is relative to
    the theta=0 pole row.  The linear-power numerator and denominator are reported
    separately per frequency, as is ``outside_all_fraction`` (all cells outside main),
    which is retained as a separate legacy diagnostic and is NOT the detached term.

    Per frequency it also reports the detached island count, the maximum detached level,
    and the same island/fraction diagnostics at -9 and -12 dB.
    """
    thr = float(_threshold_db(drop_db))
    thr9 = float(_threshold_db(9.0))
    thr12 = float(_threshold_db(12.0))
    n_t, n_p = adapter.grid
    w2d = adapter.weights.reshape(n_t, n_p)
    rel = _relative_levels(adapter)
    out: dict[str, list] = {
        "status": [],
        "reason": [],
        "detached_fraction": [],
        "detached_power_numerator": [],
        "detached_power_denominator": [],
        "outside_all_fraction": [],
        "outside_all_power_numerator": [],
        "outside_all_power_denominator": [],
        "island_count": [],
        "max_detached_db": [],
        "max_detached_theta_deg": [],
        "max_detached_phi_deg": [],
        "main_solid_angle_sr": [],
        "detached_fraction_9db": [],
        "detached_fraction_12db": [],
        "island_count_9db": [],
        "island_count_12db": [],
        "max_detached_db_9db": [],
        "max_detached_db_12db": [],
    }
    def _invalid_placeholder(key: str):
        if "island_count" in key:
            return -1
        return float("nan")

    for i in range(rel.shape[0]):
        if adapter.row_status[i] != STATUS_VALID:
            out["status"].append(STATUS_FAILED)
            out["reason"].append(adapter.row_reason[i])
            for key in out:
                if key not in ("status", "reason"):
                    out[key].append(_invalid_placeholder(key))
            continue
        r = rel[i].reshape(n_t, n_p)
        primary = _detached_components(r, w2d, thr)
        nine = _detached_components(r, w2d, thr9)
        twelve = _detached_components(r, w2d, thr12)
        if primary["status"] != STATUS_VALID:
            out["status"].append(STATUS_FAILED)
            out["reason"].append(primary["reason"])
            for key in out:
                if key not in ("status", "reason"):
                    out[key].append(_invalid_placeholder(key))
            continue
        above = r >= thr
        for pole in (0, n_t - 1):
            above[pole, :] = bool(np.mean(r[pole, :]) >= thr)
        main = _flood_main(above)
        detached = above & ~main
        max_db = float("nan")
        max_th = float("nan")
        max_ph = float("nan")
        if detached.any():
            flat = int(np.argmax(np.where(detached, r, -np.inf)))
            max_db = float(r.flat[flat])
            max_th = float(adapter.theta_deg[flat])
            max_ph = float(adapter.phi_deg[flat])
        out["status"].append(STATUS_VALID)
        out["reason"].append("")
        out["detached_fraction"].append(primary["fraction"])
        out["detached_power_numerator"].append(primary["numerator"])
        out["detached_power_denominator"].append(primary["denominator"])
        out["outside_all_fraction"].append(primary["outside_all_fraction"])
        out["outside_all_power_numerator"].append(primary["outside_numerator"])
        out["outside_all_power_denominator"].append(primary["outside_denominator"])
        out["island_count"].append(primary["island_count"])
        out["max_detached_db"].append(max_db)
        out["max_detached_theta_deg"].append(max_th)
        out["max_detached_phi_deg"].append(max_ph)
        out["main_solid_angle_sr"].append(float(4.0 * np.pi * np.sum(w2d[main])))
        out["detached_fraction_9db"].append(nine["fraction"])
        out["detached_fraction_12db"].append(twelve["fraction"])
        out["island_count_9db"].append(nine["island_count"])
        out["island_count_12db"].append(twelve["island_count"])
        out["max_detached_db_9db"].append(nine["max_detached_db"])
        out["max_detached_db_12db"].append(twelve["max_detached_db"])
    out.update({
        "freqs_hz": adapter.freqs_hz.copy(),
        "grid": [int(n_t), int(n_p)],
        "theta_step_deg": float(adapter.theta_step_deg),
        "phi_step_deg": float(adapter.phi_step_deg),
        "resolution_note": (
            f"theta step {adapter.theta_step_deg:.3f} deg, phi step "
            f"{adapter.phi_step_deg:.3f} deg; an island narrower than one grid cell is "
            "not resolved and is not reported as absent"),
        "threshold_db": thr,
        "threshold_9db": thr9,
        "threshold_12db": thr12,
        "threshold_convention": THRESHOLD_CONVENTION,
        "weighting": "sin_theta_solid_angle_normalised",
        "reference": "theta0_pole_row_mean",
        "connected": "boresight-connected above-threshold region; phi wrapped; pole rows welded",
        "method": METHOD_VERSION,
    })
    return out


def subset_dense_balloon(adapter: BalloonGrid) -> BalloonGrid:
    """Every-other-sample decimation of a 45x91 dense theta-major balloon.

    ``theta[::2]`` (23 rows including both poles) and ``phi[::2][:45]`` (45 columns).
    Weights are the nominal 23x45 sin(theta) weights (``sphere_weights((23, 45))``), as
    requested for the resolution-sensitivity check.  This is near but NOT an exact 23x45
    replica: the selected phi step is 7.9121 deg and the seam is 11.8681 deg, not 8 deg.
    Those actual values are reported by :func:`grid_sensitivity`.
    """
    if adapter.derived:
        raise V12DiagnosticError("subset_dense_balloon needs an original dense adapter")
    if adapter.grid != (45, 91):
        raise V12DiagnosticError(
            f"grid sensitivity needs a 45x91 dense balloon, got {adapter.grid}")
    theta_idx = np.arange(0, 45, 2)
    phi_idx = np.arange(0, 91, 2)[:45]
    sel = (theta_idx[:, None] * 91 + phi_idx[None, :]).ravel()
    n_t, n_p = 23, 45
    return BalloonGrid(
        freqs_hz=adapter.freqs_hz.copy(),
        spl_balloon_db=adapter.spl_balloon_db[:, sel].copy(),
        dirs=adapter.dirs[sel].copy(),
        theta_deg=adapter.theta_deg[sel].copy(),
        phi_deg=adapter.phi_deg[sel].copy(),
        weights=sphere_weights((n_t, n_p)),
        grid=(n_t, n_p),
        layout=adapter.layout + " | every_other_sample_theta2_phi2_first45",
        theta_step_deg=180.0 / float(n_t - 1),
        phi_step_deg=360.0 / float(n_p),
        row_status=tuple(adapter.row_status),
        row_reason=tuple(adapter.row_reason),
        meta=dict(adapter.meta),
        derived=True,
        parent_grid=(45, 91),
    )


# --------------------------------------------------------------------------- A2


def seat_term(adapter: BalloonGrid) -> TermResult:
    """A2 listening-area spectral consistency (ellipse +/-30 deg H, +/-10 deg V)."""
    band = _band_support(adapter.freqs_hz, 1600.0, 8000.0)
    if band["status"] != STATUS_VALID:
        return _nonvalue("A2", STATUS_UNSUPPORTED, band["reason"],
                         _support_from_band(band))
    first, last = int(band["first_index"]), int(band["last_index"])
    bad = _invalid_rows(adapter, first, last)
    if bad:
        i = bad[0]
        return _nonvalue(
            "A2", STATUS_UNSUPPORTED,
            f"non-finite/invalid balloon row at {float(adapter.freqs_hz[i]):g} Hz: "
            f"{adapter.row_reason[i]}", _support_from_band(band))
    h, v = _hv_angles(adapter)
    mask = ((h / SEAT_H_HALF_DEG) ** 2 + (v / SEAT_V_HALF_DEG) ** 2
            <= 1.0 + 1e-9)
    wm, mstat = _mask_weight(adapter, mask, label="A2 seat ellipse")
    if mstat["status"] != STATUS_VALID:
        return _nonvalue("A2", STATUS_UNSUPPORTED, mstat["reason"],
                         _support_from_band(band, grid=list(adapter.grid),
                                            grid_support=None))
    n_actual = int(mstat["n_positive_weight_cells"])
    gs = _grid_support(adapter, SEAT_H_HALF_DEG, SEAT_V_HALF_DEG, n_actual)
    coarse_reason = gs["reason"]
    wm = wm / float(wm.sum())
    rel = _relative_levels(adapter)[first:last + 1][:, mask]
    if not np.all(np.isfinite(rel)):
        return _nonvalue("A2", STATUS_UNSUPPORTED, "non-finite levels inside the seat mask",
                         _support_from_band(band, grid=list(adapter.grid),
                                            grid_support=gs["status"]))
    wf = _log_weights(adapter.freqs_hz[first:last + 1])
    if wf is None:
        return _nonvalue("A2", STATUS_UNSUPPORTED, "invalid in-band frequency weights",
                         _support_from_band(band, grid=list(adapter.grid),
                                            grid_support=gs["status"]))
    # Appendix A A2: for EACH DIRECTION remove its mean attenuation across frequency,
    # E(f,Omega) = D - <D>_f.  This is a per-direction frequency mean, not a
    # per-frequency direction mean.
    d_mean_dir = np.sum(rel * wf[:, None], axis=0)
    e = rel - d_mean_dir[None, :]
    e2_f = np.sum(wm[None, :] * e * e, axis=1)
    value = float(math.sqrt(float(np.sum(wf * e2_f))))
    if not math.isfinite(value):
        return _nonvalue("A2", STATUS_FAILED, "A2 value is not finite",
                         _support_from_band(band, grid=list(adapter.grid),
                                            grid_support=gs["status"]))
    support = _support_from_band(
        band, n_dirs=n_actual, grid=list(adapter.grid),
        grid_support=gs["status"],
        extra={
            "mask": "ellipse H +/-30 deg, V +/-10 deg (fixed)",
            "angular_weighting": "normalised solid angle inside the ellipse",
            "frequency_weighting": "log2 trapezoid, normalised in band",
            "reference": "theta0 pole row mean per frequency",
            "residual": "E = D - <D>_f per direction (per-direction frequency mean removed)",
            "aggregation": "sqrt(sum_f w_f * sum_Omega w_Omega E^2)",
            "interpolation": False,
            "grid_support_reason": gs["reason"],
            "decision_usable": bool(gs["decision_usable"]),
            "n_actual_directions": n_actual,
            "actual_directions_definition":
                "cells inside the mask with positive normalised solid-angle weight",
            "grid_step_limit_deg": GRID_STEP_LIMIT_DEG,
            "min_actual_directions": MIN_ACTUAL_DIRECTIONS,
        })
    detail = {
        "per_frequency_e2_db2": [float(x) for x in e2_f],
        "per_direction_mean_d_db": [float(x) for x in d_mean_dir],
        "freqs_hz": [float(x) for x in adapter.freqs_hz[first:last + 1]],
        "mask_n_dirs": n_actual,
        "grid_support": gs["status"],
        "grid_support_reason": gs["reason"],
    }
    return TermResult("A2", TERM_LABELS["A2"], value, "normalized", STATUS_VALID,
                      coarse_reason, support, detail)


# --------------------------------------------------------------------------- A3


def _cut_inputs(resp, plane: str) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """Validate one dense cut family and locate its exact 0-degree sample."""
    f = np.asarray(getattr(resp, "freqs_hz", None), dtype=float)
    a = np.asarray(getattr(resp, f"{plane}_angles_deg", None), dtype=float)
    s = np.asarray(getattr(resp, f"spl_{plane}_db", None), dtype=float)
    if f.ndim != 1 or a.ndim != 1 or s.ndim != 2:
        raise V12DiagnosticError("cut input must be 1-D frequencies/angles and 2-D levels")
    if s.shape != (f.size, a.size):
        raise V12DiagnosticError(f"{plane} cut shape {s.shape} does not match {f.size}x{a.size}")
    if f.size == 0 or a.size < 3:
        raise V12DiagnosticError("cut input is empty or has fewer than three angles")
    if not np.all(np.isfinite(f)) or np.any(f <= 0.0) or np.any(np.diff(f) <= 0.0):
        raise V12DiagnosticError("frequencies must be finite, positive and strictly increasing")
    if not np.all(np.isfinite(a)) or np.any(np.diff(a) <= 0.0):
        raise V12DiagnosticError("angles must be finite and strictly ascending")
    zero = np.flatnonzero(np.abs(a) < _ANGLE_TOL)
    if zero.size != 1:
        raise V12DiagnosticError(f"{plane} cut needs exactly one exact 0-degree sample")
    return f, a, s, int(zero[0])


def _edge_plane(freqs, angles, spl, i0: int, interval: tuple[float, float],
                band_lo: float, band_hi: float) -> dict:
    band = _band_support(freqs, band_lo, band_hi)
    if band["status"] != STATUS_VALID:
        return {"status": STATUS_UNSUPPORTED, "reason": band["reason"], "band": band}
    lo, hi = float(interval[0]), float(interval[1])
    edge = (np.abs(angles) >= lo - 1e-9) & (np.abs(angles) <= hi + 1e-9)
    pos = edge & (angles > 0.0)
    neg = edge & (angles < 0.0)
    n_pos = int(np.count_nonzero(pos))
    n_neg = int(np.count_nonzero(neg))
    if n_pos < MIN_EDGE_DIRECTIONS or n_neg < MIN_EDGE_DIRECTIONS:
        return {
            "status": STATUS_UNSUPPORTED,
            "reason": (
                f"edge interval {lo:g}-{hi:g} deg has {n_pos} positive / {n_neg} "
                f"negative direction(s); need >= {MIN_EDGE_DIRECTIONS} per side"),
            "band": band,
        }
    first, last = int(band["first_index"]), int(band["last_index"])
    s = spl[first:last + 1]
    if not np.all(np.isfinite(s[:, i0])):
        return {"status": STATUS_UNSUPPORTED,
                "reason": "non-finite on-axis reference in the band", "band": band}
    if not np.all(np.isfinite(s[:, edge])):
        return {"status": STATUS_UNSUPPORTED,
                "reason": "non-finite off-axis sample in the edge interval", "band": band}
    wf = _log_weights(freqs[first:last + 1])
    if wf is None:
        return {"status": STATUS_UNSUPPORTED, "reason": "invalid frequency weights",
                "band": band}
    d = s - s[:, [i0]]
    d_edge = d[:, edge]
    mean_d = np.sum(wf[:, None] * d_edge, axis=0)
    e = d_edge - mean_d[None, :]
    r = np.sqrt(np.sum(wf[:, None] * e * e, axis=0))
    # Literal RMS_f(D) sensitivity: same trend, no per-direction mean removal.
    r_raw = np.sqrt(np.sum(wf[:, None] * d_edge * d_edge, axis=0))
    if not (np.all(np.isfinite(r)) and np.all(np.isfinite(r_raw))):
        return {"status": STATUS_FAILED, "reason": "edge directional RMS is not finite",
                "band": band}
    # Dense uniform cuts: equal weight per actual direction within one plane.
    mean_r = float(np.mean(r))
    q90 = _weighted_quantile(r, np.ones_like(r), 0.90)
    mean_r_raw = float(np.mean(r_raw))
    q90_raw = _weighted_quantile(r_raw, np.ones_like(r_raw), 0.90)
    return {
        "status": STATUS_VALID,
        "reason": "",
        "band": band,
        "n_dirs": int(r.size),
        "n_pos": n_pos,
        "n_neg": n_neg,
        "mean_r_db": mean_r,
        "q90_r_db": q90,
        "max_r_db": float(np.max(r)),
        "max_r_angle_deg": float(angles[edge][int(np.argmax(r))]),
        "mean_r_raw_db": mean_r_raw,
        "q90_r_raw_db": q90_raw,
        "max_r_raw_db": float(np.max(r_raw)),
        "max_r_raw_angle_deg": float(angles[edge][int(np.argmax(r_raw))]),
        "r_db": [float(x) for x in r],
        "r_raw_db": [float(x) for x in r_raw],
        "angles_deg": [float(x) for x in angles[edge]],
        "angular_step_deg": float(np.median(np.diff(angles))),
        "residual": "E = D - <D>_f (A2 E; declared interpretation)",
        "raw_sensitivity": "literal RMS_f(D), reported as a3_raw; not the term",
        "quantile": "weighted linear CDF, q=0.90, equal direction weights",
    }


def edge_term(resp) -> TermResult:
    """A3 coverage-edge spectral consistency on dense H/V cuts (not the balloon)."""
    try:
        fh, ah, sh, ih = _cut_inputs(resp, "h")
        fv, av, sv, iv = _cut_inputs(resp, "v")
        if fh.shape != fv.shape or not np.allclose(fh, fv, rtol=0.0, atol=1e-9):
            return _nonvalue("A3", STATUS_UNSUPPORTED,
                             "H and V cuts do not share one frequency grid")
        h = _edge_plane(fh, ah, sh, ih, EDGE_H_INTERVAL_DEG, 900.0, 8000.0)
        v = _edge_plane(fv, av, sv, iv, EDGE_V_INTERVAL_DEG, 1600.0, 8000.0)
    except (V12DiagnosticError, TypeError, ValueError) as exc:
        return _nonvalue("A3", STATUS_UNSUPPORTED, f"dense-cut input refused: {exc}")
    if h["status"] != STATUS_VALID or v["status"] != STATUS_VALID:
        reasons = [f"H: {h['reason']}" if h["status"] != STATUS_VALID else "",
                   f"V: {v['reason']}" if v["status"] != STATUS_VALID else ""]
        reason = "; ".join(x for x in reasons if x)
        support = _empty_support()
        support.update({"grid": "dense_hv_cuts", "reason": reason,
                        "band_hz": [900.0, 8000.0]})
        return _nonvalue("A3", STATUS_UNSUPPORTED, reason, support)
    mean_all = 0.5 * (h["mean_r_db"] + v["mean_r_db"])
    q90_all = 0.5 * (h["q90_r_db"] + v["q90_r_db"])
    value = float(0.5 * mean_all + 0.5 * q90_all)
    # Literal RMS_f(D) sensitivity, same plane-equal / mean+Q90 combination.
    raw_mean_all = 0.5 * (h["mean_r_raw_db"] + v["mean_r_raw_db"])
    raw_q90_all = 0.5 * (h["q90_r_raw_db"] + v["q90_r_raw_db"])
    a3_raw = float(0.5 * raw_mean_all + 0.5 * raw_q90_all)
    if not (math.isfinite(value) and math.isfinite(a3_raw)):
        return _nonvalue("A3", STATUS_FAILED, "A3 value is not finite")
    support = {
        "n_dirs": {"H": h["n_dirs"], "V": v["n_dirs"]},
        "n_freq": {"H": h["band"]["n_in_band"], "V": v["band"]["n_in_band"]},
        "max_gap_oct": max(float(h["band"]["max_gap_oct"]),
                           float(v["band"]["max_gap_oct"])),
        "grid": {"kind": "dense_hv_cuts",
                 "H_step_deg": h["angular_step_deg"],
                 "V_step_deg": v["angular_step_deg"],
                 "grid_support": "dense" if max(h["angular_step_deg"],
                                                v["angular_step_deg"]) <= 2.5 + 1e-9
                 else "sparse"},
        "grid_support": "dense" if max(h["angular_step_deg"], v["angular_step_deg"]) <= 2.5 + 1e-9
        else "sparse",
        "band_hz": {"H": [900.0, 8000.0], "V": [1600.0, 8000.0]},
        "realized_hz": {"H": h["band"]["realized_hz"], "V": v["band"]["realized_hz"]},
        "edge_gap_oct": {"H": h["band"]["edge_gap_oct"], "V": v["band"]["edge_gap_oct"]},
        "reason": "",
        "interpolation": False,
        "plane_weighting": "H and V equal influence; equal weight per actual direction",
        "quantile": "weighted linear CDF, q=0.90",
        "residual": "E = D - <D>_f (A2 E; declared choice)",
        "a3_dossier_exact": False,
        "a3_research_only": True,
        "min_directions_per_side": MIN_EDGE_DIRECTIONS,
    }
    detail = {
        "H": {k: h[k] for k in ("mean_r_db", "q90_r_db", "max_r_db", "max_r_angle_deg",
                                "r_db", "angles_deg", "n_dirs", "n_pos", "n_neg")},
        "V": {k: v[k] for k in ("mean_r_db", "q90_r_db", "max_r_db", "max_r_angle_deg",
                                "r_db", "angles_deg", "n_dirs", "n_pos", "n_neg")},
        "mean_combined_db": mean_all,
        "q90_combined_db": q90_all,
        "a3_e": value,
        "a3_raw": a3_raw,
        "a3_raw_mean_combined_db": raw_mean_all,
        "a3_raw_q90_combined_db": raw_q90_all,
        "a3_definition": (
            "E = D - <D>_f (declared research choice); a3_raw is the literal RMS_f(D) "
            "sensitivity and is NOT used by the composite"),
        "a3_dossier_exact": False,
        "a3_research_only": True,
        "grid_support": support["grid_support"],
        "source": "dense H/V cuts (2.5 deg nominal), not the balloon",
    }
    return TermResult("A3", TERM_LABELS["A3"], value, "normalized", STATUS_VALID,
                      "research-only: not dossier-exact; a3_raw is the literal RMS_f(D) "
                      "sensitivity", support, detail)


# --------------------------------------------------------------------------- A4


def beam_integrity_term(adapter: BalloonGrid, detached: dict | None = None) -> TermResult:
    """A4 three-dimensional beam integrity (30% excess, 35% detached, 35% interior)."""
    band = _band_support(adapter.freqs_hz, 1600.0, 8000.0)
    if band["status"] != STATUS_VALID:
        return _nonvalue("A4", STATUS_UNSUPPORTED, band["reason"],
                         _support_from_band(band))
    first, last = int(band["first_index"]), int(band["last_index"])
    bad = _invalid_rows(adapter, first, last)
    if bad:
        i = bad[0]
        return _nonvalue(
            "A4", STATUS_UNSUPPORTED,
            f"non-finite/invalid balloon row at {float(adapter.freqs_hz[i]):g} Hz: "
            f"{adapter.row_reason[i]}", _support_from_band(band))
    det = detached if detached is not None else detached_lobe_power(adapter)
    det_status = det["status"][first:last + 1]
    if any(s != STATUS_VALID for s in det_status):
        idx = first + next(i for i, s in enumerate(det_status) if s != STATUS_VALID)
        return _nonvalue(
            "A4", STATUS_UNSUPPORTED,
            f"detached-lobe analysis invalid at {float(adapter.freqs_hz[idx]):g} Hz",
            _support_from_band(band, grid=list(adapter.grid), grid_support=None))

    rel = _relative_levels(adapter)[first:last + 1]
    w = adapter.weights
    wf = _log_weights(adapter.freqs_hz[first:last + 1])
    if wf is None:
        return _nonvalue("A4", STATUS_UNSUPPORTED, "invalid in-band frequency weights",
                         _support_from_band(band, grid=list(adapter.grid),
                                            grid_support=None))

    h, v = _hv_angles(adapter)
    interior = ((h / INNER_H_HALF_DEG) ** 2 + (v / INNER_V_HALF_DEG) ** 2
                <= 1.0 + 1e-9)
    wm, mstat = _mask_weight(adapter, interior, label="A4 inner ellipse")
    if mstat["status"] != STATUS_VALID:
        return _nonvalue("A4", STATUS_UNSUPPORTED, mstat["reason"],
                         _support_from_band(band, grid=list(adapter.grid),
                                            grid_support=None))
    n_actual = int(mstat["n_positive_weight_cells"])
    gs = _grid_support(adapter, INNER_H_HALF_DEG, INNER_V_HALF_DEG, n_actual)
    coarse_reason = gs["reason"]
    wm = wm / float(wm.sum())

    excess = np.maximum(0.0, rel - 0.5)
    oa_f = np.sqrt(np.sum(w[None, :] * excess * excess, axis=1))
    det_f = np.asarray(det["detached_fraction"][first:last + 1], dtype=float)
    dep = np.maximum(0.0, THRESHOLD_6DB - rel[:, interior])
    def_f = np.sqrt((dep * dep) @ wm)
    if not (np.all(np.isfinite(oa_f)) and np.all(np.isfinite(det_f))
            and np.all(np.isfinite(def_f))):
        return _nonvalue("A4", STATUS_FAILED, "A4 subcomponent is not finite",
                         _support_from_band(band, grid=list(adapter.grid),
                                            grid_support=gs["status"]))

    oa_rms = float(math.sqrt(float(np.sum(wf * oa_f * oa_f))))
    det_rms = float(math.sqrt(float(np.sum(wf * det_f * det_f))))
    def_rms = float(math.sqrt(float(np.sum(wf * def_f * def_f))))
    oa_norm = oa_rms / 1.0
    det_norm = det_rms / 0.01
    def_norm = def_rms / 1.0
    value = float(0.30 * oa_norm + 0.35 * det_norm + 0.35 * def_norm)
    if not math.isfinite(value):
        return _nonvalue("A4", STATUS_FAILED, "A4 value is not finite",
                         _support_from_band(band, grid=list(adapter.grid),
                                            grid_support=gs["status"]))

    support = _support_from_band(
        band, n_dirs=n_actual, grid=list(adapter.grid),
        grid_support=gs["status"],
        extra={
            "mask": "inner 80% ellipse H +/-32 deg, V +/-20 deg",
            "angular_weighting": "normalised solid angle; outer sphere for excess/detached",
            "frequency_weighting": "log2 trapezoid, normalised in band",
            "reference": "theta0 pole row mean per frequency",
            "threshold_6db": THRESHOLD_6DB,
            "threshold_convention": THRESHOLD_CONVENTION,
            "excess_threshold_db": 0.5,
            "subcomponent_weights": {"offaxis_excess": 0.30, "detached_power": 0.35,
                                     "interior_depression": 0.35},
            "interpolation": False,
            "grid_support_reason": gs["reason"],
            "decision_usable": bool(gs["decision_usable"]),
            "n_actual_directions": n_actual,
            "actual_directions_definition":
                "cells inside the mask with positive normalised solid-angle weight",
            "grid_step_limit_deg": GRID_STEP_LIMIT_DEG,
            "min_actual_directions": MIN_ACTUAL_DIRECTIONS,
        })
    detail = {
        "subcomponents": {
            "offaxis_excess_rms_db": oa_rms,
            "offaxis_excess_normalized": oa_norm,
            "offaxis_excess_scale_db": 1.0,
            "detached_fraction_rms": det_rms,
            "detached_fraction_normalized": det_norm,
            "detached_fraction_scale": 0.01,
            "interior_deficit_rms_db": def_rms,
            "interior_deficit_normalized": def_norm,
            "interior_deficit_scale_db": 1.0,
        },
        "offaxis_excess_per_freq_db": [float(x) for x in oa_f],
        "detached_fraction_per_freq": [float(x) for x in det_f],
        "interior_deficit_per_freq_db": [float(x) for x in def_f],
        "detached_integrated_fraction": float(np.sum(wf * det_f)),
        "detached_mean_fraction": float(np.mean(det_f)),
        "detached_max_fraction": float(np.max(det_f)),
        "detached_island_count_per_freq": [int(x) for x in
                                           det["island_count"][first:last + 1]],
        "detached_9db_island_count_per_freq": [int(x) for x in
                                               det["island_count_9db"][first:last + 1]],
        "detached_12db_island_count_per_freq": [int(x) for x in
                                                det["island_count_12db"][first:last + 1]],
        "outside_all_fraction_per_freq": [float(x) for x in
                                          det["outside_all_fraction"][first:last + 1]],
        "mask_n_dirs": n_actual,
        "grid_support": gs["status"],
        "grid_support_reason": gs["reason"],
        "decision_usable": bool(gs["decision_usable"]),
        "freqs_hz": [float(x) for x in adapter.freqs_hz[first:last + 1]],
    }
    return TermResult("A4", TERM_LABELS["A4"], value, "normalized", STATUS_VALID,
                      coarse_reason, support, detail)


# --------------------------------------------------------------------------- A5


def axial_term(resp) -> TermResult:
    """A5 axial spectral quality on the H (fallback V) on-axis cut."""
    try:
        f, a, s, i0 = _cut_inputs(resp, "h")
        source = "h_cut_0deg"
    except (V12DiagnosticError, TypeError, ValueError):
        try:
            f, a, s, i0 = _cut_inputs(resp, "v")
            source = "v_cut_0deg"
        except (V12DiagnosticError, TypeError, ValueError) as exc:
            return _nonvalue("A5", STATUS_UNSUPPORTED, f"on-axis cut refused: {exc}")
    band = _band_support(f, 900.0, 8000.0)
    if band["status"] != STATUS_VALID:
        return _nonvalue("A5", STATUS_UNSUPPORTED, band["reason"],
                         _support_from_band(band))
    first, last = int(band["first_index"]), int(band["last_index"])
    axis = s[first:last + 1, i0]
    if not np.all(np.isfinite(axis)):
        return _nonvalue("A5", STATUS_UNSUPPORTED,
                         "non-finite on-axis sample in 900-8000 Hz",
                         _support_from_band(band))
    fb = f[first:last + 1]
    wf = _log_weights(fb)
    if wf is None:
        return _nonvalue("A5", STATUS_UNSUPPORTED, "invalid in-band frequency weights",
                         _support_from_band(band))
    x = np.log2(fb)
    slope, intercept, residual = _fit_linear(x, axis, wf)
    if not (math.isfinite(slope) and math.isfinite(intercept)
            and np.all(np.isfinite(residual))):
        return _nonvalue("A5", STATUS_FAILED, "log-frequency trend fit is not finite",
                         _support_from_band(band))
    r_all = float(math.sqrt(float(np.sum(wf * residual * residual))))
    # The low sub-band must be bracketed on the ORIGINAL stored grid: the 900 Hz
    # bracket neighbour is outside the realised 900-8000 Hz selection.
    low = _band_support(f, 900.0, 3000.0)
    if low["status"] != STATUS_VALID:
        return _nonvalue("A5", STATUS_UNSUPPORTED, f"low sub-band: {low['reason']}",
                         _support_from_band(band))
    l0, l1 = int(low["first_index"]), int(low["last_index"])
    r_low_vec = residual[l0 - first:l1 - first + 1]
    w_low = _log_weights(f[l0:l1 + 1])
    if w_low is None:
        return _nonvalue("A5", STATUS_UNSUPPORTED, "invalid low-band frequency weights",
                         _support_from_band(band))
    r_low = float(math.sqrt(float(np.sum(w_low * r_low_vec * r_low_vec))))
    p95 = _weighted_quantile(np.abs(residual), wf, 0.95)
    value = float(0.45 * r_all / 1.5 + 0.35 * r_low / 1.5 + 0.20 * p95 / 3.0)
    if not math.isfinite(value):
        return _nonvalue("A5", STATUS_FAILED, "A5 value is not finite",
                         _support_from_band(band))
    support = _support_from_band(
        band, n_dirs=int(a.size), grid={"kind": "on_axis_cut", "source": source,
                                        "angle_step_deg": float(np.median(np.diff(a)))},
        grid_support="dense" if float(np.median(np.diff(a))) <= 2.5 + 1e-9 else "sparse",
        extra={
            "low_band_hz": [900.0, 3000.0],
            "low_realized_hz": low["realized_hz"],
            "low_max_gap_oct": low["max_gap_oct"],
            "frequency_weighting": "log2 trapezoid, normalised in each sub-band",
            "fit": "single weighted linear fit SPL vs log2(f) over 900-8000 Hz",
            "residual": "SPL - (intercept + slope*log2 f)",
            "quantile": "weighted linear CDF of |residual|, q=0.95",
            "interpolation": False,
        })
    detail = {
        "slope_db_per_oct": slope,
        "intercept_db": intercept,
        "R_all_db": r_all,
        "R_low_db": r_low,
        "P95_abs_residual_db": p95,
        "peak_positive_residual_db": float(np.max(residual)),
        "peak_negative_residual_db": float(np.min(residual)),
        "freqs_hz": [float(x) for x in fb],
        "residual_db": [float(x) for x in residual],
        "source": source,
    }
    return TermResult("A5", TERM_LABELS["A5"], value, "normalized", STATUS_VALID, "",
                      support, detail)


# --------------------------------------------------------------------------- A6


def load_term(resp) -> TermResult:
    """A6 acoustic loading: 0.6*RMS + 0.4*max positive deficit below Re z=0.5."""
    from ..search.home_fitness import load_deficit  # noqa: PLC0415

    z = getattr(resp, "z_throat", None)
    if z is None:
        return _nonvalue("A6", STATUS_MISSING, "response has no z_throat")
    try:
        f = np.asarray(resp.freqs_hz, dtype=float)
    except (TypeError, ValueError) as exc:
        return _nonvalue("A6", STATUS_FAILED, f"frequency input is not numeric: {exc}")
    band = _band_support(f, 900.0, 5600.0)
    if band["status"] != STATUS_VALID:
        return _nonvalue("A6", STATUS_UNSUPPORTED, band["reason"],
                         _support_from_band(band))
    support_in = fit_input_support(f, z, None, band_lo_hz=900.0, band_hi_hz=5600.0)
    if support_in.load_status != STATUS_VALID:
        status = support_in.load_status
        if status not in (STATUS_MISSING, STATUS_UNSUPPORTED, STATUS_FAILED):
            status = STATUS_FAILED
        return _nonvalue("A6", status, support_in.load_reason,
                         _support_from_band(band))
    value, min_re = load_deficit(f, z)
    if not math.isfinite(value):
        return _nonvalue("A6", STATUS_FAILED, "load deficit is not finite",
                         _support_from_band(band))
    first, last = int(band["first_index"]), int(band["last_index"])
    z_sel = np.asarray(z)[first:last + 1]
    re = np.real(z_sel)
    im = np.imag(z_sel)
    d = np.clip(0.5 - re, 0.0, None)
    rms = float(math.sqrt(float(np.mean(d * d)))) if d.size else float("nan")
    dmax = float(d.max()) if d.size else float("nan")
    onset02 = loading_onset(f[first:last + 1], np.asarray(z)[first:last + 1],
                            threshold=0.2, dwell=2)
    onset05 = loading_onset(f[first:last + 1], np.asarray(z)[first:last + 1],
                            threshold=0.5, dwell=2)
    support = _support_from_band(
        band, n_dirs=None, grid="stored_freq_bins", grid_support="stored",
        extra={
            "threshold_re_z": 0.5,
            "scale": 0.15,
            "frequency_weighting": "equal weight over stored in-band bins (home_w1_v1 parity)",
            "normalization": "Re(z_throat) as stored; no rho*c renormalization applied",
            "source_basis": "response meta (per-response convention)",
            "n_finite_re_z": int(support_in.load_n_finite),
        })
    detail = {
        "min_re_z": None if min_re is None else float(min_re),
        "rms_positive_deficit": rms,
        "max_positive_deficit": dmax,
        "onset_0p2": onset02,
        "onset_0p5": onset05,
        "load_rms_component": float(0.6 * rms / 0.15),
        "load_max_component": float(0.4 * dmax / 0.15),
        "re_z_min": float(np.min(re)),
        "re_z_max": float(np.max(re)),
        "re_z_std": float(np.std(re)),
        "im_z_min": float(np.min(im)),
        "im_z_max": float(np.max(im)),
        "im_z_mean": float(np.mean(im)),
        "diagnostics_note": (
            "onsets are sustained (dwell=2) over the realised 900-5600 Hz bins; Re/Im "
            "are reported on the stored z_throat basis (no rho*c renormalization is "
            "invented here); the existing reflection proxy is not computed in this layer"),
    }
    return TermResult("A6", TERM_LABELS["A6"], float(value), "normalized", STATUS_VALID,
                      "", support, detail)


# --------------------------------------------------------------------------- A7


def di_term(adapter: BalloonGrid) -> TermResult:
    """A7 full-sphere on-axis-referenced DI stability (sigma_DI / 1 dB, 1600-8000 Hz)."""
    band = _band_support(adapter.freqs_hz, 1600.0, 8000.0)
    if band["status"] != STATUS_VALID:
        return _nonvalue("A7", STATUS_UNSUPPORTED, band["reason"],
                         _support_from_band(band, grid=list(adapter.grid)))
    first, last = int(band["first_index"]), int(band["last_index"])
    bad = _invalid_rows(adapter, first, last)
    if bad:
        i = bad[0]
        return _nonvalue(
            "A7", STATUS_UNSUPPORTED,
            f"non-finite/invalid balloon row at {float(adapter.freqs_hz[i]):g} Hz: "
            f"{adapter.row_reason[i]}", _support_from_band(band, grid=list(adapter.grid)))
    di = balloon_di(adapter.spl_balloon_db, adapter.grid)
    di_db = np.asarray(di["di_db"], dtype=float)
    di_status = np.asarray(di["status"], dtype=object)
    sel = slice(first, last + 1)
    if not np.all(di_status[sel] == STATUS_VALID) or not np.all(np.isfinite(di_db[sel])):
        idx = first + next(i for i, s in enumerate(di_status[sel]) if s != STATUS_VALID)
        return _nonvalue(
            "A7", STATUS_UNSUPPORTED,
            f"invalid balloon DI at {float(adapter.freqs_hz[idx]):g} Hz",
            _support_from_band(band, grid=list(adapter.grid)))
    fb = adapter.freqs_hz[sel]
    wf = _log_weights(fb)
    if wf is None:
        return _nonvalue("A7", STATUS_UNSUPPORTED, "invalid in-band frequency weights",
                         _support_from_band(band, grid=list(adapter.grid)))
    d = di_db[sel]
    mu = float(np.sum(wf * d))
    sigma = float(math.sqrt(float(np.sum(wf * (d - mu) ** 2))))
    value = sigma / 1.0
    slope, _intercept, _res = _fit_linear(np.log2(fb), d, wf)
    support = _support_from_band(
        band, n_dirs=int(adapter.n_dirs), grid=list(adapter.grid),
        grid_support=GRID_SUPPORT_SUPPORTED,
        extra={
            "quadrature": di["quadrature"],
            "reference": "theta0 pole row mean",
            "di_source": "balloon",
            "frequency_weighting": "log2 trapezoid, normalised in band",
            "theta_step_deg": float(adapter.theta_step_deg),
            "phi_step_deg": float(adapter.phi_step_deg),
            "diagnostics_not_computed": "listening-window sound-power DI, NACC, roughness",
            "slope_reported": "di_slope_db_per_oct",
        })
    detail = {
        "di_db": [float(x) for x in d],
        "di_status": [str(x) for x in di_status[sel]],
        "freqs_hz": [float(x) for x in fb],
        "di_mean_db": mu,
        "di_min_db": float(np.min(d)),
        "di_max_db": float(np.max(d)),
        "di_slope_db_per_oct": float(slope),
        "quadrature": di["quadrature"],
        "reference": "theta0 pole row mean",
    }
    return TermResult("A7", TERM_LABELS["A7"], value, "normalized", STATUS_VALID, "",
                      support, detail)


# --------------------------------------------------------------------------- A1


def a1_term(resp) -> TermResult:
    """A1 beamwidth constancy, reusing the existing ``home_w1_v1`` A1 term verbatim."""
    from ..search.home_fitness import home_w1_fitness  # noqa: PLC0415

    try:
        _fit, terms = home_w1_fitness(resp)
    except Exception as exc:  # noqa: BLE001 - typed refusal, never a value
        return _nonvalue("A1", STATUS_FAILED, f"home_w1_fitness failed: {exc}")
    try:
        m = measure_home(
            h_freqs_hz=resp.freqs_hz, h_angles_deg=resp.h_angles_deg,
            h_spl_db=resp.spl_h_db, v_freqs_hz=resp.freqs_hz,
            v_angles_deg=resp.v_angles_deg, v_spl_db=resp.spl_v_db,
            policy=HOME_POLICY_V1,
        )
    except Exception as exc:  # noqa: BLE001
        return _nonvalue("A1", STATUS_FAILED, f"home measurement failed: {exc}")
    if "fit_A1" not in terms or m.status != STATUS_VALID:
        status = m.status
        if status not in (STATUS_MISSING, STATUS_UNSUPPORTED, STATUS_FAILED):
            status = STATUS_UNSUPPORTED
        reason = str(terms.get("fit_reason") or m.reason or "A1 unavailable")
        support = _empty_support()
        support.update({
            "n_freq": {"H": m.h.n_bins_used, "V": m.v.n_bins_used},
            "max_gap_oct": max(float(m.h.support.max_full_gap_oct),
                               float(m.v.support.max_full_gap_oct)),
            "grid": "home_w1_v1 dense H/V cuts",
            "band_hz": {"H": [900.0, 8000.0], "V": [1600.0, 8000.0]},
            "reason": reason,
        })
        return _nonvalue("A1", status, reason, support)
    value = float(terms["fit_A1"])
    if not math.isfinite(value):
        return _nonvalue("A1", STATUS_FAILED, "fit_A1 is not finite")
    try:
        n_dir_h = int(np.asarray(resp.h_angles_deg).size)
        n_dir_v = int(np.asarray(resp.v_angles_deg).size)
    except (TypeError, ValueError):
        n_dir_h = n_dir_v = None
    support = {
        "n_dirs": {"H": n_dir_h, "V": n_dir_v},
        "n_freq": {"H": int(m.h.n_bins_used), "V": int(m.v.n_bins_used)},
        "max_gap_oct": max(float(m.h.support.max_full_gap_oct),
                           float(m.v.support.max_full_gap_oct)),
        "grid": "home_w1_v1 dense H/V cuts",
        "grid_support": "dense",
        "band_hz": {"H": [900.0, 8000.0], "V": [1600.0, 8000.0]},
        "realized_hz": {"H": [m.h.support.bracket_lo_hz, m.h.support.bracket_hi_hz],
                        "V": [m.v.support.bracket_lo_hz, m.v.support.bracket_hi_hz]},
        "edge_gap_oct": {"H": m.h.support.edge_gap_oct, "V": m.v.support.edge_gap_oct},
        "reason": "",
        "source": "home_w1_fitness.fit_A1 (home_w1_v1)",
        "interpolation": "boundary width interpolated in log2(f) by home_w1_v1",
        "threshold_db": m.h.threshold_db,
        "threshold_convention": THRESHOLD_CONVENTION,
    }
    detail = {
        "fit_A1": value,
        "w1_worst_rms_deg": terms.get("w1_worst_rms_deg"),
        "w1_sym_rms_deg": terms.get("w1_sym_rms_deg"),
        "w1_h_mean_deg": terms.get("w1_h_mean_deg"),
        "w1_h_rms_deg": terms.get("w1_h_rms_deg"),
        "w1_v_mean_deg": terms.get("w1_v_mean_deg"),
        "w1_v_rms_deg": terms.get("w1_v_rms_deg"),
        "w1_profile_id": terms.get("w1_profile_id"),
        "w1_status": terms.get("w1_status"),
        "source": "home_w1_fitness.fit_A1 (home_w1_v1)",
    }
    return TermResult("A1", TERM_LABELS["A1"], value, "normalized", STATUS_VALID, "",
                      support, detail)


# --------------------------------------------------------------------------- composite


def composite_from_terms(terms: dict) -> dict:
    """Apply the fixed 3/1.5/1/1.5/1.5/1/0.5 coefficients, refusing partial sums."""
    missing = []
    for key in TERM_ORDER:
        t = terms.get(key)
        if t is None or t.status != STATUS_VALID or t.value is None:
            missing.append(key)
    if missing:
        return {
            "status": STATUS_UNSUPPORTED,
            "value": None,
            "reason": "composite requires all seven valid terms; not valid: "
                      + ", ".join(missing),
            "missing_terms": missing,
            "weights": dict(COMPOSITE_WEIGHTS),
            "coefficient_sum": float(sum(COMPOSITE_WEIGHTS.values())),
            "contributions": {k: None for k in TERM_ORDER},
            "partial_sum_ignored": True,
        }
    contributions = {k: float(COMPOSITE_WEIGHTS[k] * terms[k].value)
                     for k in TERM_ORDER}
    value = float(sum(contributions.values()))
    if not math.isfinite(value):
        return {
            "status": STATUS_FAILED,
            "value": None,
            "reason": "composite is not finite",
            "missing_terms": [],
            "weights": dict(COMPOSITE_WEIGHTS),
            "coefficient_sum": float(sum(COMPOSITE_WEIGHTS.values())),
            "contributions": contributions,
            "partial_sum_ignored": True,
        }
    return {
        "status": STATUS_VALID,
        "value": value,
        "reason": "",
        "missing_terms": [],
        "weights": dict(COMPOSITE_WEIGHTS),
        "coefficient_sum": float(sum(COMPOSITE_WEIGHTS.values())),
        "contributions": contributions,
        "partial_sum_ignored": False,
    }


# --------------------------------------------------------------------------- grid sensitivity


def _delta(full: TermResult, coarse: TermResult) -> dict:
    if (full.status == STATUS_VALID and coarse.status == STATUS_VALID
            and full.value is not None and coarse.value is not None):
        return {
            "status": STATUS_VALID,
            "full": float(full.value),
            "coarse": float(coarse.value),
            "delta": float(coarse.value - full.value),
            "reason": "",
        }
    return {
        "status": STATUS_UNSUPPORTED,
        "full": None if full.value is None else float(full.value),
        "coarse": None if coarse.value is None else float(coarse.value),
        "delta": None,
        "reason": f"full: {full.status} {full.reason}; coarse: {coarse.status} {coarse.reason}",
    }


def grid_sensitivity(adapter: BalloonGrid) -> dict:
    """Compute A2/A4/A7 on a full 45x91 balloon and an every-other-sample decimation.

    The decimation reuses the dense solve's samples at ``theta[::2]`` and
    ``phi[::2][:45]`` with ``sphere_weights((23,45))``.  It is near but NOT an exact
    23x45 replica: the selected phi step is 7.9121 deg and the seam is 360 - phi_last =
    11.8681 deg, while a true coarse grid is 8 deg.  It is a resolution sensitivity, not
    a standalone 23x45 measurement and not a ranking.
    """
    if adapter.derived or adapter.grid != (45, 91):
        return {
            "applicable": False,
            "reason": f"needs a dense 45x91 original balloon, got "
                      f"{adapter.grid[0]}x{adapter.grid[1]}"
                      + (" (derived)" if adapter.derived else ""),
            "label": "resolution_sensitivity_not_a_ranking",
        }
    coarse = subset_dense_balloon(adapter)
    full_a2, coarse_a2 = seat_term(adapter), seat_term(coarse)
    full_a4, coarse_a4 = beam_integrity_term(adapter), beam_integrity_term(coarse)
    full_a7, coarse_a7 = di_term(adapter), di_term(coarse)
    sub_deltas = {}
    if (full_a4.status == STATUS_VALID and coarse_a4.status == STATUS_VALID
            and full_a4.detail.get("subcomponents") and coarse_a4.detail.get("subcomponents")):
        for key in ("offaxis_excess_rms_db", "detached_fraction_rms",
                    "interior_deficit_rms_db"):
            fv = float(full_a4.detail["subcomponents"][key])
            cv = float(coarse_a4.detail["subcomponents"][key])
            sub_deltas[key] = {"full": fv, "coarse": cv, "delta": cv - fv}
    phi_row = coarse.phi_deg.reshape(23, 45)[1]
    phi_last = float(phi_row[-1])
    phi_step_actual = float(np.median(np.diff(phi_row)))
    phi_step_nominal = float(coarse.phi_step_deg)
    seam_actual = float(360.0 - phi_last)
    return {
        "applicable": True,
        "label": "resolution_sensitivity_not_a_ranking",
        "subset": "every-other-sample decimation theta[::2], phi[::2][:45]; "
                  "near but not an exact 23x45 replica",
        "full_grid": [45, 91],
        "coarse_grid": [23, 45],
        "decimated_grid": [23, 45],
        "coarse_weights": "normalised sin(theta) on the decimated 23x45 sample set",
        "coarse_theta_step_deg": float(coarse.theta_step_deg),
        "coarse_phi_step_deg_actual": phi_step_actual,
        "coarse_phi_step_deg_nominal": phi_step_nominal,
        "coarse_phi_last_deg": phi_last,
        "coarse_phi_seam_deg": seam_actual,
        "terms": {
            "A2": _delta(full_a2, coarse_a2),
            "A4": _delta(full_a4, coarse_a4),
            "A7": _delta(full_a7, coarse_a7),
        },
        "a4_subcomponents": sub_deltas,
        "coarse_support": {
            "A2": coarse_a2.support.get("grid_support"),
            "A4": coarse_a4.support.get("grid_support"),
            "A7": coarse_a7.support.get("grid_support"),
        },
        "full_support": {
            "A2": full_a2.support.get("grid_support"),
            "A4": full_a4.support.get("grid_support"),
            "A7": full_a7.support.get("grid_support"),
        },
        "notes": (
            "The decimation drops the dense grid's last phi column; the actual selected "
            f"phi step is {phi_step_actual:.7f} deg and the seam is {seam_actual:.7f} deg, "
            f"not the nominal {phi_step_nominal:.1f} deg. It simulates what a coarser "
            "sampling saw on the same design. Differences are resolution sensitivity, not "
            "a ranking or a defect verdict."),
    }


# --------------------------------------------------------------------------- assemble


def _term_to_dict(term: TermResult) -> dict:
    return {
        "term": term.term,
        "label": term.label,
        "value": term.value,
        "unit": term.unit,
        "status": term.status,
        "reason": term.reason,
        "support": term.support,
        "detail": term.detail,
    }


def evaluate_response(resp, *, include_grid_sensitivity: bool = False) -> dict:
    """Run A1-A7 and the composite for one stored response (read-only).

    The composite is returned only when all seven terms are valid.  A partial sum is
    never presented as the V12 composite.
    """
    adapter = None
    adapter_error = None
    try:
        adapter = balloon_grid_from_response(resp)
    except (V12DiagnosticError, TypeError, ValueError) as exc:
        adapter_error = {"error_type": type(exc).__name__, "error": str(exc)}

    detached = (
        detached_lobe_power(adapter) if adapter is not None else
        {"status": "refused", "error": adapter_error, "method": METHOD_VERSION}
    )

    terms: dict[str, TermResult] = {}
    terms["A1"] = a1_term(resp)
    terms["A2"] = (seat_term(adapter) if adapter is not None else
                   _nonvalue("A2", STATUS_UNSUPPORTED,
                             f"balloon refused: {adapter_error['error']}"))
    terms["A3"] = edge_term(resp)
    terms["A4"] = (beam_integrity_term(adapter, detached=detached)
                   if adapter is not None else
                   _nonvalue("A4", STATUS_UNSUPPORTED,
                             f"balloon refused: {adapter_error['error']}"))
    terms["A5"] = axial_term(resp)
    terms["A6"] = load_term(resp)
    terms["A7"] = (di_term(adapter) if adapter is not None else
                   _nonvalue("A7", STATUS_UNSUPPORTED,
                             f"balloon refused: {adapter_error['error']}"))

    out = {
        "schema": SCHEMA,
        "method": METHOD_VERSION,
        "labels": {
            "research_only": True,
            "winner": None,
            "ranking": None,
            "weights": "provisional",
        },
        "weights": dict(COMPOSITE_WEIGHTS),
        "coefficient_sum": float(sum(COMPOSITE_WEIGHTS.values())),
        "terms": {k: _term_to_dict(v) for k, v in terms.items()},
        "composite": composite_from_terms(terms),
        "balloon_grid": adapter.summary() if adapter is not None else None,
        "balloon_error": adapter_error,
        "detached_lobe_power": detached,
        "a3_research_only": True,
        "a3_dossier_exact": False,
        "coarse_grid_terms": [
            k for k in TERM_ORDER
            if terms[k].support.get("grid_support") == GRID_SUPPORT_COARSE
        ],
        "caveats": list(CAVEATS),
    }
    if include_grid_sensitivity:
        out["grid_sensitivity"] = (
            grid_sensitivity(adapter) if adapter is not None else
            {"applicable": False, "reason": f"balloon refused: {adapter_error['error']}",
             "label": "resolution_sensitivity_not_a_ranking"}
        )
    return out


def jsonable(value: Any) -> Any:
    """Recursively convert numpy values/arrays and non-finite floats for JSON output."""
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    if isinstance(value, np.ndarray):
        return [jsonable(v) for v in value.tolist()]
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        value = float(value)
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value
