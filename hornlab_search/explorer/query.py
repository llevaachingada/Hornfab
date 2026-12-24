"""Normalised, validated Explorer queries over one pinned snapshot generation (query schema v2).

Semantics (ADR sections 4 and 10):

* Hard filters are three-valued: pass, fail (``excluded`` with reason) or unknown (``unknown``
  bucket with reason). Unknown is never treated as passing or failing.
* Exactness: every ranking is exhaustive over all eligible observations of the pinned
  generation. No shortlist, no early termination, no approximate index.
* Coverage corridor (``corridor-v2``) uses only stored bins. The support policy applies to the
  WHOLE requested band, edges included: ``edge_gap_oct`` (band edge to nearest in-band bin) and
  the largest internal gap are both checked against a caller-declared ``max_gap_oct``. Three
  compliance numbers are reported and never conflated:

  - ``frac``           share of in-band stored BINS inside the corridor (sampled-bin count);
  - ``wfrac_observed`` log-frequency trapezoid share of the OBSERVED span (first..last in-band
                       bin) inside the corridor -- each bin's pass/fail is attributed to half of
                       each adjacent interval;
  - ``wfrac_band``     the same compliant log-frequency measure divided by the REQUESTED band
                       width. The unobserved edge intervals count as not demonstrated, so this is
                       a lower bound on demonstrated compliance, not an interpolated estimate.

  ``corridor_min_frac`` gates ``frac`` (legacy sampled-bin gate, labelled);
  ``corridor_min_wfrac`` gates ``wfrac_band``. Neither is proof of a continuous response.
* Preference ranking (``rank=pref``): augmented weighted Chebyshev achievement function
  R = max_i(w_i d_i) + rho * sum_i(w_i d_i), d_i = s_i (f_i - r_i) / tau_i, s_i = +1 when lower is
  better and -1 when higher is better. tau_i and r_i are declared by the caller in the
  criterion's own unit (never a filter-dependent observed range); w_i > 0; rho > 0. With complete
  values R is strictly increasing in every oriented criterion, so a dominating observation always
  ranks strictly ahead. A missing criterion value puts the row in ``unranked`` (weights are never
  renormalised per row). R is a selection score, not J and not a perceptual rating.
* The legacy stored beamwidth is the outermost -6 dB crossing; detached lobes can make it look
  wide. ``n_multilobe_*`` is shown and filterable.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import re
import threading
import time
from pathlib import Path

import numpy as np

from ..metrics.throat_swing import load_swing, swing_rows
from . import METRIC_CONTENT_SCHEMA, QUERY_SCHEMA, SNAPSHOT_SCHEMA
from .build import current_snapshot_path

GRADES = ("E1", "E2", "E3", "E4")
MAX_PAGE = 200
MAX_PREF = 6
CORRIDOR_SCHEMA = "corridor-v2"
RANKING_SCHEMA = "asf-augmented-chebyshev-v1"
GEN_RE = re.compile(r"^\d{8}T\d{6}Z-[0-9a-f]{10}$")
_SCOPES_RECORDED = ("mounted_solve_domain", "freestanding_solve_domain")

# key -> (label, unit, direction) ; direction +1 = smaller is better, -1 = larger is better.
SORT_KEYS: dict[str, tuple[str, str, int]] = {
    # owner's home two-way goal, docs/evidence/home_goal_2026-12-08/README.md
    "home_fit_deg": ("Home two-way fit: H and V wobble, plus any miss outside 75-85 x 45-55", "deg", 1),
    "h_wobble_deg": ("H wobble about the horn's own angle, 900 Hz-8 kHz", "deg rms", 1),
    "v_wobble_deg": ("V wobble about the horn's own angle, 1.6-8 kHz", "deg rms", 1),
    "canonical_j": ("Home700 V11 canonical J (CPU replay; V11 ledger rows only)", "", 1),
    "brief_a_j_total": ("Home400A J incl. size cost (replay; ledger rows only)", "", 1),
    "brief_b_j_total": ("Home400B J incl. size cost (replay; ledger rows only)", "", 1),
    "corridor_mean_dev": ("Corridor mean deviation (log-f weighted, observed span)", "deg", 1),
    "corridor_worst_dev": ("Corridor worst deviation (stored bins)", "deg", 1),
    "corridor_frac": ("Corridor share of stored bins inside", "", -1),
    "corridor_wfrac": ("Corridor share of requested band demonstrated inside", "", -1),
    "width_mm": ("Outer width (mirrored solve-domain bbox)", "mm", 1),
    "height_mm": ("Outer height (mirrored solve-domain bbox)", "mm", 1),
    "depth_mm": ("Depth (mirrored solve-domain bbox)", "mm", 1),
    "box_volume_l": ("Bounding-box volume", "L", 1),
    "f_load_hz": ("Loading frequency (stored scalar)", "Hz", 1),
    "di_slope_db_per_dec": ("DI slope (stored legacy scalar, brief band)", "dB/dec", 0),
    "di_mean_db": ("Mean DI (stored legacy scalar)", "dB", 0),
    # response-derived (features-v1, acoustic_v2), evaluated over the query band
    "di_band_mean_db": ("Full-sphere DI, log-f mean over band", "dB", 0),
    "di_band_slope_db_per_dec": ("Full-sphere DI slope over band", "dB/dec", 0),
    "outside_peak_db": ("Strongest detached lobe above the -6 dB threshold in band (H/V cuts; -6 = none)", "dB re axis", 1),
    "loading_onset_hz": ("Loading onset: Re(z_throat) sustained >= threshold", "Hz", 1),
    # metrics/throat_swing.py; a description, in no score
    "load_swing_db": ("Load swing: largest fall of throat resistance after a peak, 700 Hz-8 kHz", "dB", 1),
}
#: Columns that need a query band (band_lo/band_hi) and response-derived features.
_BAND_KEYS = ("di_band_mean_db", "di_band_slope_db_per_dec", "outside_peak_db")
#: The main-lobe threshold. Outside-the-main-lobe levels below it are the lobe skirt as sampled by
#: the cut's angular grid, not a detached lobe, so the measure is clipped here (a declared tie).
OUTSIDE_FLOOR_DB = -6.0
_FEATURE_FIELD = {"di_band_mean_db": "di_band_mean", "di_band_slope_db_per_dec": "di_band_slope",
                  "outside_peak_db": "outside_peak", "loading_onset_hz": "loading_onset"}
_CORR_KEYS = ("frac", "wfrac_observed", "wfrac_band", "mean_dev", "worst_dev", "n_indeterminate")
_FEAT_KEYS = ("di_band_mean", "di_band_slope", "outside_peak", "balloon_outside_peak", "loading_onset")
_CORR_FIELD = {"corridor_mean_dev": "mean_dev", "corridor_worst_dev": "worst_dev",
               "corridor_frac": "frac", "corridor_wfrac": "wfrac_band"}

_SCALAR_FIELDS = {"w_max", "h_max", "d_max", "w_min", "h_min", "d_min", "tier", "grade_max", "evidence", "cohort", "dedup",
                  "size_basis", "band_lo", "band_hi", "h_lo", "h_hi", "v_lo", "v_hi",
                  "corridor_min_frac", "corridor_min_wfrac", "max_gap_oct", "require_endpoints",
                  "no_multilobe", "rank", "sort", "rho", "width_basis", "max_outside_db",
                  "max_balloon_outside_db", "load_threshold", "load_dwell", "load_onset_max", "conv",
                  "distance", "source_motion", "px", "py", "page", "page_size", "show", "gen", "one_per", "run",
                  "load_swing_max"}
_LIST_FIELDS = {"family", "method", "pref"}
_ALLOWED = _SCALAR_FIELDS | _LIST_FIELDS
_TRUE, _FALSE = ("1", "true", "yes", "on"), ("0", "false", "no", "off", "")


#: Home goal: (plane, first Hz, lowest and highest allowed angle). Last stored bin may be a hair over 8 kHz.
HOME_PLANES = (("h", 880.0, 75.0, 85.0), ("v", 1568.0, 45.0, 55.0))
HOME_TOP_HZ = 8100.0
#: ``one_per=kind`` folds a horn into a better one of the same family when size and both angles are this close.
#: ``one_per=run`` keeps each run's best horn, then folds near-copies; ``one_per=family`` keeps one per typology.
KIND_SIZE_MM, KIND_ANGLE_DEG = 15.0, 3.0


class QueryError(ValueError):
    pass


# ---------------------------------------------------------------- held angle (one definition for every page)

def home_band_covered(freqs) -> bool:
    """Whether a stored grid spans the band the held angles are measured over."""
    f = np.asarray(freqs, float)
    return bool(f.size and f.min() <= 900.0 and f.max() >= 7500.0)


def plane_hold(freqs, widths, lo_hz: float) -> tuple[np.ndarray, np.ndarray] | None:
    """Each row's own angle (log-frequency mean width) and wobble (rms about it) from ``lo_hz`` to 8 kHz.

    This is the owner's "one constant angle" reading. The Explorer ranking, the run list and the run
    page all call it, so one horn cannot show two different angles. None = fewer than five stored bins.
    """
    f = np.asarray(freqs, float)
    use = (f >= lo_hz) & (f <= HOME_TOP_HZ)
    if use.sum() < 5:
        return None
    x, w = np.log2(f[use]), np.zeros(int(use.sum()))
    w[:-1] += np.diff(x) / 2
    w[1:] += np.diff(x) / 2
    w /= w.sum()
    width = np.asarray(widths)[:, use].astype(float)
    level = width @ w
    return level, np.sqrt(((width - level[:, None]) ** 2) @ w)


def home_hold(freqs, bw_h, bw_v) -> dict:
    """One horn's held angles in the shape of an Explorer row's ``home``, or ``{"reason": ...}``.

    A band the solve does not reach, or a width it could not measure, is reported as unmeasured.
    """
    nums = lambda a: np.array([np.nan if v is None else v for v in (a if a is not None else [])], float)  # noqa: E731
    f, h, v = nums(freqs), nums(bw_h), nums(bw_v)
    if not f.size or f.size != h.size or f.size != v.size or not np.all(np.isfinite(f)):
        return {"reason": "no stored beamwidth samples"}
    if not home_band_covered(f):
        return {"reason": f"solved {f.min():.0f}-{f.max():.0f} Hz, which does not cover 900 Hz-8 kHz"}
    held = [plane_hold(f, w[None, :], lo_hz) for w, (_ax, lo_hz, _lo, _hi) in zip((h, v), HOME_PLANES)]
    if any(x is None for x in held):
        return {"reason": "fewer than five stored frequencies in the band"}
    (hl, hw), (vl, vw) = [(float(a[0]), float(b[0])) for a, b in held]
    if not all(math.isfinite(x) for x in (hl, hw, vl, vw)):
        return {"reason": "beamwidth missing at one or more frequencies in the band"}
    v900 = float(v[int(np.argmin(np.abs(np.log(f / 900.0))))])
    return {"h_deg": hl, "h_wobble": hw, "v_deg": vl, "v_wobble": vw,
            "v_900_deg": v900 if math.isfinite(v900) else None}


# ---------------------------------------------------------------- snapshot cache

class Snapshot:
    def __init__(self, path: Path):
        self.path = Path(path)
        with gzip.open(self.path, "rt", encoding="utf-8") as fh:
            snap = json.load(fh)
        cpath = self.path.with_name(self.path.name.replace(".json.gz", ".curves.npz"))
        expected = snap.get("curves_sha256")
        grids: dict[str, dict] | None = None
        verified: bool | None = None
        if cpath.is_file():
            if expected:
                # The arrays are the ranked data; a mismatch means the published generation can no
                # longer be trusted, so refuse rather than silently re-rank (H08).
                actual = hashlib.sha256(cpath.read_bytes()).hexdigest()
                if actual != expected:
                    raise QueryError(
                        f"curve arrays for generation {snap.get('generation')} "
                        f"do not match the manifest (expected {expected[:16]}, found {actual[:16]})")
                verified = True
            with np.load(cpath) as z:
                grids = {gid: {k.split("__", 1)[1]: z[k] for k in z.files if k.startswith(gid + "__")}
                         for gid in {k.split("__")[0] for k in z.files}}
        elif any(o.get("grid") for o in snap.get("observations") or []):
            raise FileNotFoundError(f"curve arrays {cpath.name} missing for generation {snap.get('generation')}")
        self._init(snap, grids=grids, curves_verified=verified)

    @classmethod
    def from_state(cls, snap: dict, grids: dict[str, dict] | None = None) -> "Snapshot":
        """A Snapshot over an in-memory state (the live index) with no file on disk.

        ``snap`` has the published-snapshot shape (observations, proposals, tiers, generation, ...).
        Curves arrive as the same per-grid arrays the ``.curves.npz`` file holds. There is no
        published file to verify, so ``path`` is None and ``curves_verified`` is None - callers that
        demand a pinned generation must keep reading the published snapshot instead.
        """
        self = cls.__new__(cls)
        self.path = None
        self._init(snap, grids=grids, curves_verified=None)
        return self

    def _init(self, snap: dict, *, grids: dict[str, dict] | None, curves_verified: bool | None) -> None:
        self.meta = {k: v for k, v in snap.items() if k not in ("observations", "proposals", "tiers")}
        self.tiers = snap.get("tiers") or []
        self.generation = snap["generation"]
        self.obs: list[dict] = snap["observations"]
        self.proposals: list[dict] = snap.get("proposals") or []
        self.by_key = {o["key"]: i for i, o in enumerate(self.obs)}
        self.by_hash: dict[str, list[int]] = {}
        for i, o in enumerate(self.obs):
            self.by_hash.setdefault(o["design_hash"], []).append(i)
        self.families = sorted({o.get("family") or "?" for o in self.obs})
        self.methods = sorted({o.get("method") or "unknown" for o in self.obs})
        self.distances = sorted({(o.get("features") or {}).get("distance_m") for o in self.obs}
                                - {None})
        self.curves_verified: bool | None = curves_verified
        self.grids = {}
        self.row_grid = {}
        for gid, g in (grids or {}).items():
            self.grids[gid] = g
            for pos, i in enumerate(g["rows"].tolist()):
                self.row_grid[int(i)] = (gid, pos)
        self._cols = self._columns()
        self.home = self._home_goal()

    def _home_goal(self) -> dict[str, np.ndarray]:
        """Each plane's own angle (log-frequency mean) and wobble (rms about it), then the combined fit.

        A constant 47 and a constant 50 score the same; a beam wandering between 45 and 55 does not.
        Rows whose stored grid does not cover the bands stay NaN, so they are counted as unranked.
        """
        c = {k: np.full(len(self.obs), np.nan) for k in ("h_level", "v_level", "v_900")}
        fit = np.zeros(len(self.obs))
        for g in self.grids.values():
            f, rows = np.asarray(g["freqs"], float), g["rows"].astype(int)
            covered = home_band_covered(f)
            for ax, lo_hz, lo, hi in HOME_PLANES:
                held = plane_hold(f, g[f"bw_{ax}"], lo_hz) if covered else None
                if held is None:
                    fit[rows] = np.nan
                    continue
                level, wobble = held
                c[f"{ax}_level"][rows], self._cols[f"{ax}_wobble_deg"][rows] = level, wobble
                fit[rows] += wobble + np.maximum(0.0, lo - level) + np.maximum(0.0, level - hi)
            if covered:
                c["v_900"][rows] = g["bw_v"][:, int(np.argmin(np.abs(np.log(f / 900.0))))]
        self._cols["home_fit_deg"][:] = np.where(np.isfinite(c["h_level"]), fit, np.nan)
        return c

    def _columns(self) -> dict[str, np.ndarray]:
        n = len(self.obs)
        c = {k: np.full(n, np.nan) for k in SORT_KEYS if not k.startswith("corridor_")}
        for i, o in enumerate(self.obs):
            d = o.get("dims_mm")
            if d:
                c["width_mm"][i], c["height_mm"][i], c["depth_mm"][i] = d
                c["box_volume_l"][i] = d[0] * d[1] * d[2] / 1e6
            led = o.get("ledger") or {}
            for key, blk, fld in (("canonical_j", "canonical", "j_acoustic"),
                                  ("brief_a_j_total", "brief_a", "j_total"),
                                  ("brief_b_j_total", "brief_b", "j_total")):
                b = led.get(blk) or {}
                if b.get("status") == "exact_complete" and b.get(fld) is not None:
                    c[key][i] = b[fld]
            sc = o.get("scalars") or {}
            for key in ("f_load_hz", "di_slope_db_per_dec", "di_mean_db"):
                if sc.get(key) is not None:
                    c[key][i] = sc[key]
        for g in self.grids.values():
            swing = swing_rows(g["freqs"], g["re_z"]) if "re_z" in g else None
            if swing is not None:
                c["load_swing_db"][g["rows"].astype(int)] = swing[0]
        return c

    def curve(self, i: int) -> dict | None:
        loc = self.row_grid.get(int(i))
        if loc is None:
            return None
        g = self.grids[loc[0]]
        tolist = lambda a: [None if not math.isfinite(x) else float(x) for x in a]  # noqa: E731
        out = {"grid": loc[0], "freqs_hz": g["freqs"].tolist(), "bw_h_deg": tolist(g["bw_h"][loc[1]]),
               "bw_v_deg": tolist(g["bw_v"][loc[1]]), "di_db": tolist(g["di"][loc[1]])}
        for k, name in (("ml_h", "main_lobe_h_deg"), ("ml_v", "main_lobe_v_deg"), ("ml_h_cens", "main_lobe_h_censored"),
                        ("ml_v_cens", "main_lobe_v_censored"), ("fdi", "di_fullsphere_db"), ("re_z", "re_z_throat"),
                        ("cut_out_h", "outside_peak_h_db"), ("cut_out_v", "outside_peak_v_db")):
            if k in g:
                vals = tolist(g[k][loc[1]])
                out[name] = vals if any(v is not None for v in vals) else None
        return out


_cache_lock = threading.Lock()
_cache: dict[str, Snapshot] = {}


def load_snapshot(root: Path, path: Path | None = None, *, generation: str | None = None) -> Snapshot:
    """Resolve one pinned generation, or CURRENT when no generation is supplied (no silent fallback)."""
    if generation:
        if not GEN_RE.fullmatch(str(generation)):
            raise QueryError("gen: invalid generation token")
        p = (Path(root) / "runs/explorer").resolve() / f"snapshot-{generation}.json.gz"
        if not p.is_file():
            raise FileNotFoundError(f"Explorer generation {generation} is no longer available")
    else:
        p = path or current_snapshot_path(root)
    if p is None:
        raise FileNotFoundError("no Explorer snapshot published; run `python -m hornlab_search.explorer build`")
    key = str(Path(p).resolve())
    with _cache_lock:
        s = _cache.get(key)
        if s is None:
            s = Snapshot(Path(p))
            while len(_cache) >= 2:          # bounded: current + one pinned older generation
                _cache.pop(next(iter(_cache)))
            _cache[key] = s
        return s


# ---------------------------------------------------------------- validation

def _num(raw, name, lo=None, hi=None):
    if raw is None or (isinstance(raw, str) and raw.strip() == ""):
        return None
    if isinstance(raw, bool):
        raise QueryError(f"{name}: not a number ({raw!r})")
    try:
        v = float(raw)
    except (TypeError, ValueError) as exc:
        raise QueryError(f"{name}: not a number ({raw!r})") from exc
    if not math.isfinite(v):
        raise QueryError(f"{name}: must be finite")
    if (lo is not None and v < lo) or (hi is not None and v > hi):
        raise QueryError(f"{name}: {v:g} outside [{lo}, {hi}]")
    return v


def _int(raw, name, lo, hi, default):
    v = _num(raw, name, lo, hi)
    if v is None:
        return default
    if v != int(v):
        raise QueryError(f"{name}: must be an integer ({raw!r})")
    return int(v)


def _bool(raw, name):
    s = str(raw if raw is not None else "").strip().lower()
    if s in _TRUE:
        return True
    if s in _FALSE:
        return False
    raise QueryError(f"{name}: expected true/false, got {raw!r}")


def _choice(raw, name, options, default):
    v = default if raw in (None, "") else str(raw)
    if v not in options:
        raise QueryError(f"{name}: one of {list(options)}")
    return v


def _parse_pref(items: list[str], has_corr: bool) -> list[dict]:
    out, seen = [], set()
    for raw in items:
        parts = str(raw).split(":")
        if len(parts) not in (4, 5):
            raise QueryError(f"pref: expected criterion:aspiration:tolerance:weight[:lower|higher|target], got {raw!r}")
        mode = parts[4] if len(parts) == 5 else None
        crit = parts[0]
        if crit not in SORT_KEYS:
            raise QueryError(f"pref: unknown criterion {crit!r}; one of {sorted(SORT_KEYS)}")
        if crit.startswith("corridor_") and not has_corr:
            raise QueryError(f"pref {crit} needs a corridor")
        natural = SORT_KEYS[crit][2]
        if mode is None:
            if natural == 0:
                raise QueryError(f"pref {crit}: no inherent better direction; add :target (two-sided), :lower or :higher")
            mode = "lower" if natural == 1 else "higher"
        if mode not in ("lower", "higher", "target"):
            raise QueryError(f"pref {crit}: mode must be lower, higher or target")
        if crit in seen:
            raise QueryError(f"pref: criterion {crit} given twice")
        seen.add(crit)
        asp = _num(parts[1], f"pref {crit} aspiration")
        tol = _num(parts[2], f"pref {crit} tolerance")
        w = _num(parts[3], f"pref {crit} weight", 0.0, 1e6)
        if asp is None or tol is None or w is None:
            raise QueryError(f"pref {crit}: aspiration, tolerance and weight are all required")
        if tol <= 0:
            raise QueryError(f"pref {crit}: tolerance must be > 0 (same unit as the criterion)")
        if w == 0:
            continue                         # zero weight removes the criterion entirely
        out.append({"key": crit, "aspiration": asp, "tolerance": tol, "weight": w, "mode": mode,
                    "direction": {"lower": 1, "higher": -1, "target": 0}[mode], "unit": SORT_KEYS[crit][1]})
    if items and not out:
        raise QueryError("pref: every weight is zero; give at least one positive weight")
    if len(out) > MAX_PREF:
        raise QueryError(f"pref: at most {MAX_PREF} criteria")
    return out


def normalize(params: dict, snap: Snapshot) -> dict:
    """Flat params (str or list values) -> canonical query dict. Raises QueryError, never coerces."""
    flat = {k: (list(v) if isinstance(v, (list, tuple)) else [v]) for k, v in (params or {}).items()}
    unknown = sorted(set(flat) - _ALLOWED)
    if unknown:
        raise QueryError(f"unknown query field(s): {', '.join(unknown)}")
    dup = sorted(k for k in _SCALAR_FIELDS if len(flat.get(k) or []) > 1)
    if dup:
        raise QueryError(f"field(s) given more than once: {', '.join(dup)}")
    one = lambda k: (flat.get(k) or [None])[0]  # noqa: E731
    q: dict = {"schema": QUERY_SCHEMA, "corridor_schema": CORRIDOR_SCHEMA}
    for k in ("w_max", "h_max", "d_max", "w_min", "h_min", "d_min"):
        q[k] = _num(one(k), k, 1.0, 5000.0)
    for lo, hi in (("w_min", "w_max"), ("h_min", "h_max"), ("d_min", "d_max")):
        if q[lo] is not None and q[hi] is not None and q[lo] > q[hi]:
            raise QueryError(f"{lo} > {hi}")
    fams = sorted({f for v in flat.get("family") or [] for f in str(v).split(",") if f})
    bad = [f for f in fams if f not in snap.families]
    if bad:
        raise QueryError(f"family: unknown {bad}")
    q["family"] = fams
    meths = sorted({m for v in flat.get("method") or [] for m in str(v).split(",") if m})
    bad = [m for m in meths if m not in snap.methods]
    if bad:
        raise QueryError(f"method: unknown {bad}; one of {snap.methods}")
    q["method"] = meths
    q["tier"] = _choice(one("tier"), "tier", ("any", "screen", "verify"), "any")
    g = one("grade_max")
    q["grade_max"] = None if g in (None, "", "any") else _choice(g, "grade_max", GRADES, None)
    q["evidence"] = _choice(one("evidence"), "evidence", ("measured", "all"), "measured")
    q["cohort"] = _choice(one("cohort"), "cohort", ("all", "v11_ledger"), "all")
    q["dedup"] = _bool(one("dedup") if one("dedup") is not None else "true", "dedup")
    q["size_basis"] = _choice(one("size_basis"), "size_basis", ("browse", "recorded_scope"), "browse")
    q["band_lo"] = _num(one("band_lo"), "band_lo", 20.0, 40000.0)
    q["band_hi"] = _num(one("band_hi"), "band_hi", 20.0, 40000.0)
    for a, b in (("h_lo", "h_hi"), ("v_lo", "v_hi")):
        q[a], q[b] = _num(one(a), a, 0.0, 360.0), _num(one(b), b, 0.0, 360.0)
        if (q[a] is None) != (q[b] is None):
            raise QueryError(f"{a}/{b}: give both or neither")
        if q[a] is not None and q[a] > q[b]:
            raise QueryError(f"{a} > {b}")
    has_corr = q["h_lo"] is not None or q["v_lo"] is not None
    if has_corr and (q["band_lo"] is None or q["band_hi"] is None):
        raise QueryError("a coverage corridor needs band_lo and band_hi")
    if q["band_lo"] is not None and q["band_hi"] is not None and q["band_lo"] >= q["band_hi"]:
        raise QueryError("band_lo must be < band_hi")
    for k in ("corridor_min_frac", "corridor_min_wfrac"):
        q[k] = _num(one(k), k, 0.0, 1.0)
        if q[k] is not None and not has_corr:
            raise QueryError(f"{k} needs a corridor")
    q["max_gap_oct"] = _num(one("max_gap_oct"), "max_gap_oct", 1e-6, 24.0)
    if q["max_gap_oct"] is not None and not has_corr:
        raise QueryError("max_gap_oct needs a corridor")
    q["require_endpoints"] = _bool(one("require_endpoints"), "require_endpoints")
    if q["require_endpoints"] and not has_corr:
        raise QueryError("require_endpoints needs a corridor")
    gen = one("gen")
    if gen not in (None, "") and not GEN_RE.fullmatch(str(gen)):
        raise QueryError("gen: invalid generation token")
    q["gen"] = str(gen) if gen not in (None, "") else None
    q["no_multilobe"] = _bool(one("no_multilobe"), "no_multilobe")
    q["width_basis"] = _choice(one("width_basis"), "width_basis", ("legacy", "main_lobe"), "legacy")
    has_band = q["band_lo"] is not None and q["band_hi"] is not None
    for k in ("max_outside_db", "max_balloon_outside_db"):
        q[k] = _num(one(k), k, OUTSIDE_FLOOR_DB, 30.0)
        if q[k] is not None and not has_band:
            raise QueryError(f"{k} needs band_lo and band_hi")
    q["load_threshold"] = _num(one("load_threshold"), "load_threshold", 0.05, 5.0) if one("load_threshold") not in (None, "") else 0.7
    q["load_dwell"] = _int(one("load_dwell"), "load_dwell", 1, 10, 2)
    q["load_onset_max"] = _num(one("load_onset_max"), "load_onset_max", 20.0, 40000.0)
    conv = one("conv")
    if conv not in (None, "") and conv not in (snap.meta.get("conventions") or {}):
        raise QueryError(f"conv: unknown convention key {conv!r}; one of {sorted(snap.meta.get('conventions') or {})}")
    q["conv"] = conv or None
    q["distance"] = _num(one("distance"), "distance", 0.01, 1000.0)
    if q["distance"] is not None and q["distance"] not in snap.distances:
        raise QueryError(f"distance: no observations at {q['distance']:g} m; recorded {snap.distances}")
    q["source_motion"] = _choice(one("source_motion"), "source_motion", ("any", "normal", "axial"), "any")
    q["rank"] = _choice(one("rank"), "rank", ("sort", "pref"), "sort")
    q["pref"] = _parse_pref(flat.get("pref") or [], has_corr)
    if q["rank"] == "pref" and not q["pref"]:
        raise QueryError("rank=pref needs at least one pref=criterion:aspiration:tolerance:weight")
    if q["rank"] == "sort" and q["pref"]:
        raise QueryError("pref given but rank=sort; set rank=pref")
    q["rho"] = _num(one("rho"), "rho", 1e-6, 1.0) if one("rho") not in (None, "") else 0.01
    sort = one("sort") or "canonical_j"     # ledger rows only; others are counted as unranked
    if sort not in SORT_KEYS:
        raise QueryError(f"sort: one of {sorted(SORT_KEYS)}")
    used = [sort] + [x["key"] for x in q["pref"]] + [v for v in (one("px"), one("py")) if v]
    for k in used:
        if k in _BAND_KEYS and not has_band:
            raise QueryError(f"{k} needs band_lo and band_hi")
    if sort.startswith("corridor_") and not has_corr:
        raise QueryError(f"sort {sort} needs a corridor")
    q["sort"] = sort
    px, py = one("px"), one("py")
    px = None if px in (None, "") else px
    py = None if py in (None, "") else py
    if (px is None) != (py is None):
        raise QueryError("px/py: give both or neither")
    for k, v in (("px", px), ("py", py)):
        if v is not None and v not in SORT_KEYS:
            raise QueryError(f"{k}: one of {sorted(SORT_KEYS)}")
        if v is not None and v.startswith("corridor_") and not has_corr:
            raise QueryError(f"{k} {v} needs a corridor")
    if px is not None and px == py:
        raise QueryError("px and py must differ")
    for k, v in (("px", px), ("py", py)):
        if v is not None and SORT_KEYS[v][2] == 0:
            raise QueryError(f"{k} {v}: no inherent better direction, so Pareto dominance is undefined")
    q["px"], q["py"] = px, py
    if one("one_per") not in (None, ""):          # absent = no key, so earlier query hashes are unchanged
        q["one_per"] = _choice(one("one_per"), "one_per", ("kind", "run", "family"), None)
    if one("run") not in (None, ""):              # likewise; a run id as the run pages write it, its verify folder included
        q["run"] = str(one("run"))
    if one("load_swing_max") not in (None, ""):   # likewise
        q["load_swing_max"] = _num(one("load_swing_max"), "load_swing_max", 0.0, 60.0)
    q["page"] = _int(one("page"), "page", 0, 1e6, 0)
    q["page_size"] = _int(one("page_size"), "page_size", 1, MAX_PAGE, 50)
    q["show"] = _choice(one("show"), "show", ("ranked", "unknown", "excluded"), "ranked")
    return q


def query_hash(q: dict) -> str:
    return hashlib.sha256(json.dumps(q, sort_keys=True).encode()).hexdigest()[:16]


# ---------------------------------------------------------------- corridor (corridor-v2)

def band_support(freqs, q: dict) -> dict:
    """Support of the requested band on one stored grid. ``status`` ok | insufficient_support | invalid."""
    f = np.asarray([np.nan if x is None else x for x in freqs], float)
    lo, hi = q["band_lo"], q["band_hi"]
    if f.size == 0 or not np.all(np.isfinite(f)):
        return {"status": "invalid", "reason": "frequency grid missing or non-finite"}
    if f.size != np.unique(f).size or np.any(np.diff(f) <= 0.0):
        return {"status": "invalid", "reason": "frequency grid is duplicated or nonmonotonic"}
    if f.min() > lo * (1 + 1e-9) or f.max() < hi * (1 - 1e-9):
        return {"status": "insufficient_support",
                "reason": f"stored grid {f.min():.0f}-{f.max():.0f} Hz does not span {lo:.0f}-{hi:.0f} Hz"}
    m = (f >= lo * (1 - 1e-9)) & (f <= hi * (1 + 1e-9))
    fb = f[m]
    if fb.size < 3:
        return {"status": "insufficient_support", "reason": f"only {fb.size} stored bins in band (minimum 3)"}
    lf = np.log2(fb)
    gaps = np.diff(lf)
    req = math.log2(hi / lo)
    edge = {"lo": float(max(lf[0] - math.log2(lo), 0.0)), "hi": float(max(math.log2(hi) - lf[-1], 0.0))}
    info = {"mask": m, "n_bins": int(fb.size), "requested_span_oct": req,
            "observed_span_oct": float(lf[-1] - lf[0]), "max_internal_gap_oct": float(gaps.max()),
            "edge_gap_oct": edge, "endpoint_missing": {"lo": edge["lo"] > 1e-9, "hi": edge["hi"] > 1e-9}}
    w = np.zeros_like(lf)
    w[:-1] += gaps / 2
    w[1:] += gaps / 2
    info["w"] = w
    if q.get("require_endpoints") and (info["endpoint_missing"]["lo"] or info["endpoint_missing"]["hi"]):
        return {"status": "insufficient_support", "reason": "band endpoint(s) absent from stored grid",
                **_public_support(info)}
    cap = q.get("max_gap_oct")
    worst = max(info["max_internal_gap_oct"], edge["lo"], edge["hi"])
    if cap is not None and worst > cap * (1 + 1e-9):
        return {"status": "insufficient_support",
                "reason": (f"largest unsupported log-frequency interval {worst:.3f} oct (edges "
                           f"{edge['lo']:.3f}/{edge['hi']:.3f}, internal {info['max_internal_gap_oct']:.3f}) "
                           f"> declared {cap:g} oct"), **_public_support(info)}
    info["status"] = "ok"
    return info


def _public_support(info: dict) -> dict:
    return {k: info[k] for k in ("n_bins", "requested_span_oct", "observed_span_oct", "max_internal_gap_oct",
                                 "edge_gap_oct", "endpoint_missing") if k in info}


def _corridor_rows(sup: dict, H: np.ndarray | None, V: np.ndarray | None, q: dict,
                   CH: np.ndarray | None = None, CV: np.ndarray | None = None) -> dict:
    """Vectorised corridor metrics for rows sharing one grid (arrays are rows x all-bins).

    ``CH``/``CV`` mark censored main-lobe bins (no -6 dB crossing inside the cut, so the stored
    width is only a LOWER bound). Such a bin is a determinate violation only when even the lower
    bound exceeds the corridor maximum; otherwise it is *indeterminate*: it counts as not
    demonstrated in every share and is excluded from the deviation statistics. Nothing is imputed.
    """
    m, w = sup["mask"], sup["w"]
    nrows = (H if H is not None else V).shape[0]
    nb = int(m.sum())
    e = np.zeros((nrows, nb))
    indet = np.zeros((nrows, nb), bool)
    viol = np.zeros((nrows, nb), bool)
    valid = np.ones(nrows, bool)
    for Y, C, a, b in ((H, CH, q["h_lo"], q["h_hi"]), (V, CV, q["v_lo"], q["v_hi"])):
        if a is None:
            continue
        yb = Y[:, m]
        valid &= np.all(np.isfinite(yb), axis=1)
        y0 = np.nan_to_num(yb, nan=a)
        ea = np.maximum(np.maximum(a - y0, 0.0), y0 - b)
        if C is not None:
            cb = np.nan_to_num(C[:, m], nan=1.0) > 0.5
            over = cb & (y0 > b)                 # even the lower bound is too wide: determinate
            ind = cb & ~over
            ea = np.where(ind, 0.0, ea)
            indet |= ind
            viol |= over
        e = np.maximum(e, ea)
    indet &= ~(viol | (e > 0))                   # any determinate violation decides the bin
    det = ~indet
    ok = (e == 0.0) & det
    wsum = float(w.sum())
    req_ln = sup["requested_span_oct"]
    wd = det * w
    wdsum = wd.sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean_dev = np.where(wdsum > 0, (e * det) @ w / np.where(wdsum > 0, wdsum, 1), np.nan)
    worst = np.where(det.any(axis=1), np.where(det, e, -np.inf).max(axis=1), np.nan)
    valid &= det.any(axis=1)
    return {"valid": valid, "frac": ok.mean(axis=1),
            "wfrac_observed": (ok @ w) / wsum if wsum > 0 else ok.mean(axis=1),
            "wfrac_band": (ok @ w) / req_ln if req_ln > 0 else np.full(nrows, np.nan),
            "mean_dev": mean_dev, "worst_dev": worst, "n_indeterminate": indet.sum(axis=1).astype(float)}


def _corr_policy(q):
    return {"schema": CORRIDOR_SCHEMA, "max_gap_oct": q.get("max_gap_oct"),
            "require_endpoints": bool(q.get("require_endpoints")),
            "grid": "stored bins only; no interpolation or extrapolation",
            "weights": "log-frequency trapezoid; wfrac_band counts unobserved band as not demonstrated",
            "width_basis": q.get("width_basis", "legacy"),
            "censored": ("main-lobe bins with no crossing in the cut are lower bounds: a violation only if the "
                         "bound already exceeds the maximum, else not demonstrated")
            if q.get("width_basis") == "main_lobe" else None}


def corridor_eval(freqs, bw_h, bw_v, q: dict) -> dict:
    """Single-observation corridor result (same code path as the vectorised query)."""
    sup = band_support(freqs, q)
    if sup["status"] != "ok":
        return sup
    nf = len(freqs)
    mats = []
    for vals, a in ((bw_h, q["h_lo"]), (bw_v, q["v_lo"])):
        if a is None:
            mats.append(None)
            continue
        if vals is None:
            return {"status": "invalid", "reason": "beamwidth curve missing"}
        y = np.asarray([np.nan if x is None else x for x in vals], float)
        if y.size != nf:
            return {"status": "invalid", "reason": "beamwidth/frequency length mismatch"}
        mats.append(y[None, :])
    r = _corridor_rows(sup, mats[0], mats[1], q)
    if not r["valid"][0]:
        return {"status": "invalid", "reason": "non-finite beamwidth in band"}
    return {"status": "ok", **_public_support(sup), "frac": float(r["frac"][0]),
            "wfrac_observed": float(r["wfrac_observed"][0]), "wfrac_band": float(r["wfrac_band"][0]),
            "weighted_frac": float(r["wfrac_observed"][0]),     # legacy name (observed-span normalised)
            "mean_dev": float(r["mean_dev"][0]), "worst_dev": float(r["worst_dev"][0]),
            "policy": _corr_policy(q),
            "basis": "legacy outermost -6 dB beamwidth; detached lobes are not re-derived here"}


# ---------------------------------------------------------------- pareto / preference

def skyline_2d(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Boolean mask of non-dominated points, both axes minimised. Exact ties are all kept."""
    n = x.size
    out = np.zeros(n, bool)
    if n == 0:
        return out
    order = np.lexsort((y, x))
    best = math.inf
    i = 0
    while i < n:
        j = i
        while j + 1 < n and x[order[j + 1]] == x[order[i]]:
            j += 1
        grp = order[i:j + 1]
        gy = y[grp].min()
        if gy < best:
            out[grp[y[grp] == gy]] = True
            best = gy
        i = j + 1
    return out


def asf_scores(values: np.ndarray, pref: list[dict], rho: float) -> tuple[np.ndarray, np.ndarray]:
    """(R per row, weighted terms w_i d_i per row x criterion). ``values`` is rows x criteria."""
    s = np.array([p["direction"] for p in pref], float)
    r = np.array([p["aspiration"] for p in pref], float)
    t = np.array([p["tolerance"] for p in pref], float)
    w = np.array([p["weight"] for p in pref], float)
    # lower/higher: signed one-sided-direction deviation; target: two-sided |f - r| / tau
    dev = np.where(s == 0, np.abs(values - r), s * (values - r))
    wd = w * dev / t
    return wd.max(axis=1) + rho * wd.sum(axis=1), wd


# ---------------------------------------------------------------- run

def _row_public(o: dict, extra: dict) -> dict:
    led = o.get("ledger") or {}
    can = led.get("canonical") or {}
    sc = o.get("scalars") or {}
    return {"key": o["key"], "run": o["run"], "design_hash": o["design_hash"], "tier": o.get("tier"),
            "family": o.get("family"), "method": o.get("method"), "grade": led.get("grade"),
            "native_brief": (led.get("native") or {}).get("brief"), "native_j": o.get("native_j"),
            "dims_mm": o.get("dims_mm"), "dims_source": o.get("dims_source"),
            "size_scope": (o.get("size") or {}).get("scope"),
            "canonical_j": can.get("j_acoustic") if can.get("status") == "exact_complete" else None,
            "canonical_status": can.get("status"),
            "n_multilobe_h": sc.get("n_multilobe_h"), "n_multilobe_v": sc.get("n_multilobe_v"),
            "physical_id": o.get("physical_id"), "n_dup_links": len(o.get("dup_keys") or []),
            "physical_id_conflict": o.get("physical_id_conflict"),
            "n_study_links": len(o.get("study_links") or []),
            "exclusion": o.get("exclusion"), **extra}


def _home_row(snap: Snapshot, i: int) -> dict | None:
    """One horn's held angles and wobble, or None when its solve cannot support the reading."""
    if not np.isfinite(snap._cols["home_fit_deg"][i]):
        return None
    return {"h_deg": float(snap.home["h_level"][i]), "h_wobble": float(snap._cols["h_wobble_deg"][i]),
            "v_deg": float(snap.home["v_level"][i]), "v_wobble": float(snap._cols["v_wobble_deg"][i]),
            "v_900_deg": float(snap.home["v_900"][i])}


def find_designs(snap: Snapshot, prefix: str, limit: int = 20) -> tuple[list[dict], int]:
    """Every stored solve whose design code starts with ``prefix``, newest run first, and how many there are."""
    hits = sorted((i for i, o in enumerate(snap.obs) if str(o.get("design_hash") or "").startswith(prefix)),
                  key=lambda i: snap.obs[i]["key"], reverse=True)
    rows = []
    for i in hits[:limit]:
        o = snap.obs[i]
        rows.append({**{k: o.get(k) for k in ("key", "run", "design_hash", "tier", "family", "dims_mm")},
                     "run_id": _run_id_for(o["key"].split("/designs/")[0])[0], "home": _home_row(snap, i)})
    return rows, len(hits)


def _bool_arr(xs) -> np.ndarray:
    return np.array(xs, dtype=bool)


def _filter(snap: Snapshot, q: dict, skip: str | None = None):
    """Apply every hard filter except ``skip``. Returns (alive, funnel, excluded, unknown, corr)."""
    n = len(snap.obs)
    alive = np.ones(n, bool)
    funnel = [{"stage": "observations in snapshot", "remaining": n}]
    excluded: dict[str, list[int]] = {}
    unknown: dict[str, list[int]] = {}

    def drop(mask_fail, label, bucket):
        idx = np.nonzero(alive & mask_fail)[0]
        if idx.size:
            bucket.setdefault(label, []).extend(idx.tolist())
        alive[idx] = False

    def stage(label):
        funnel.append({"stage": label, "remaining": int(alive.sum())})

    obs = snap.obs
    scope = None
    if q.get("run"):                       # a scope, not a limit: horns of other runs did not fail anything
        scope = _bool_arr([_run_id_for(o["run"])[0] == q["run"] for o in obs])
        alive &= scope
        stage(f"designs of run {q['run']}")
    if q["evidence"] == "measured" and skip != "evidence":
        ex = _bool_arr([o.get("exclusion") is not None for o in obs])
        for i in np.nonzero(ex & alive)[0]:
            excluded.setdefault("evidence: " + str(obs[i]["exclusion"]), []).append(int(i))
        alive &= ~ex
        stage("evidence: measured (metrics.json present, solve not failed)")
    if q["dedup"] and skip != "dedup":
        # Inside one run only its own repeats fold; a solve it shares with an earlier run is still its design.
        own = lambda head: scope is None or (head in snap.by_key and bool(scope[snap.by_key[head]]))   # noqa: E731
        drop(_bool_arr([o.get("dup_of") is not None and own(o["dup_of"]) for o in obs]),
             "duplicate occurrence of an already-counted physical solve", excluded)
        stage("one row per physical solve (identical response links folded)")
    if q["cohort"] == "v11_ledger" and skip != "cohort":
        drop(_bool_arr([((o.get("ledger") or {}).get("row_status") != "replayed") for o in obs]),
             "not a replayed V11 ledger observation", excluded)
        stage("cohort: V11 common ledger, replayed")
    if q["grade_max"] and skip != "grade_max":
        gidx = {g: k for k, g in enumerate(GRADES)}
        gr = np.array([gidx.get((o.get("ledger") or {}).get("grade"), 99) for o in obs])
        drop(gr == 99, "evidence grade unknown (ledger-only)", unknown)
        drop(gr > gidx[q["grade_max"]], f"grade worse than {q['grade_max']}", excluded)
        stage(f"evidence grade <= {q['grade_max']}")
    if q["tier"] != "any" and skip != "tier":
        drop(_bool_arr([o.get("tier") != q["tier"] for o in obs]), f"tier != {q['tier']}", excluded)
        stage(f"tier = {q['tier']}")
    if q["method"] and skip != "method":
        ms = set(q["method"])
        drop(_bool_arr([(o.get("method") or "unknown") not in ms for o in obs]), "method not selected", excluded)
        stage(f"discovery method in {q['method']}")
    if q["family"] and skip != "family":
        fam = set(q["family"])
        drop(_bool_arr([(o.get("family") or "?") not in fam for o in obs]), "family not selected", excluded)
        stage(f"family in {q['family']}")
    for k, col, lab in (("w_max", "width_mm", "width"), ("h_max", "height_mm", "height"),
                        ("d_max", "depth_mm", "depth")):
        if q[k] is None or skip == k:
            continue
        v = snap._cols[col]
        drop(~np.isfinite(v), f"{lab} unknown", unknown)
        drop(np.isfinite(v) & (v > q[k]), f"{lab} > {q[k]:g} mm", excluded)
        stage(f"{lab} <= {q[k]:g} mm")
    for k, col, lab in (("w_min", "width_mm", "width"), ("h_min", "height_mm", "height"),
                        ("d_min", "depth_mm", "depth")):
        if q[k] is None or skip == k:
            continue
        v = snap._cols[col]
        drop(~np.isfinite(v), f"{lab} unknown", unknown)
        drop(np.isfinite(v) & (v < q[k]), f"{lab} < {q[k]:g} mm", excluded)
        stage(f"{lab} >= {q[k]:g} mm")
    if q["size_basis"] == "recorded_scope" and skip != "size_basis":
        drop(_bool_arr([(o.get("size") or {}).get("scope") not in _SCOPES_RECORDED for o in obs]),
             "size scope not recorded (solve-domain bbox only)", unknown)
        stage("size scope recorded (mounted/freestanding)")
    if q["no_multilobe"] and skip != "no_multilobe":
        sc = [o.get("scalars") or {} for o in obs]
        drop(_bool_arr([s.get("n_multilobe_h") is None or s.get("n_multilobe_v") is None for s in sc]),
             "multi-lobe flag unknown", unknown)
        drop(_bool_arr([(s.get("n_multilobe_h") or 0) > 0 or (s.get("n_multilobe_v") or 0) > 0 for s in sc]),
             "multi-lobe pattern at some stored frequency", excluded)
        stage("no multi-lobe frequencies")

    corr: dict[str, np.ndarray] = {}
    corr_reason: dict[int, str] = {}
    if q["h_lo"] is not None or q["v_lo"] is not None:
        for name in ("frac", "wfrac_observed", "wfrac_band", "mean_dev", "worst_dev", "n_indeterminate"):
            corr[name] = np.full(n, np.nan)
        ml = q["width_basis"] == "main_lobe"
        unk = np.zeros(n, bool)
        in_grid = np.zeros(n, bool)
        for gid, g in snap.grids.items():
            rows = g["rows"]
            sel = alive[rows]
            if not sel.any():
                continue
            ridx = rows[sel]
            in_grid[ridx] = True
            sup = band_support(g["freqs"].tolist(), q)
            if sup["status"] != "ok":
                unk[ridx] = True
                for i in ridx.tolist():
                    corr_reason[i] = sup["reason"]
                continue
            if ml and "ml_h" not in g:
                unk[ridx] = True
                for i in ridx.tolist():
                    corr_reason[i] = "main-lobe width not derived for this grid"
                continue
            hk, vk = ("ml_h", "ml_v") if ml else ("bw_h", "bw_v")
            r = _corridor_rows(sup, g[hk][sel] if q["h_lo"] is not None else None,
                               g[vk][sel] if q["v_lo"] is not None else None, q,
                               g["ml_h_cens"][sel] if ml and q["h_lo"] is not None else None,
                               g["ml_v_cens"][sel] if ml and q["v_lo"] is not None else None)
            bad = ~r["valid"]
            unk[ridx[bad]] = True
            for i in ridx[bad].tolist():
                corr_reason[i] = ("main-lobe width missing (features not derived) or every in-band bin censored"
                                  if ml else "non-finite or missing beamwidth in band")
            good = ridx[r["valid"]]
            for name in corr:
                corr[name][good] = r[name][r["valid"]]
        unk |= alive & ~in_grid
        drop(unk, "corridor: insufficient frequency support or invalid curve", unknown)
        stage(f"corridor evaluable on stored grid ({CORRIDOR_SCHEMA}, {q['width_basis']} width)")
        if q["corridor_min_frac"] is not None and skip != "corridor_min_frac":
            drop(np.nan_to_num(corr["frac"], nan=-1.0) < q["corridor_min_frac"] - 1e-12,
                 f"corridor sampled-bin share < {q['corridor_min_frac']:g}", excluded)
            stage(f"corridor sampled-bin share >= {q['corridor_min_frac']:g}")
        if q["corridor_min_wfrac"] is not None and skip != "corridor_min_wfrac":
            drop(np.nan_to_num(corr["wfrac_band"], nan=-1.0) < q["corridor_min_wfrac"] - 1e-12,
                 f"corridor band share demonstrated < {q['corridor_min_wfrac']:g}", excluded)
            stage(f"corridor band share demonstrated >= {q['corridor_min_wfrac']:g}")
    feat = _feature_columns(snap, q, alive)
    corr.update(feat)
    if q["max_outside_db"] is not None and skip != "max_outside_db":
        v = feat["outside_peak"]
        drop(~np.isfinite(v), "detached-lobe level unknown (features not derived or band unsupported)", unknown)
        drop(np.isfinite(v) & (v > q["max_outside_db"]), f"level outside main lobe > {q['max_outside_db']:g} dB", excluded)
        stage(f"no H/V level outside the main lobe above {q['max_outside_db']:g} dB in band")
    if q["max_balloon_outside_db"] is not None and skip != "max_balloon_outside_db":
        v = feat["balloon_outside_peak"]
        drop(~np.isfinite(v), "balloon lobe level unknown", unknown)
        drop(np.isfinite(v) & (v > q["max_balloon_outside_db"]),
             f"full-sphere level outside main region > {q['max_balloon_outside_db']:g} dB", excluded)
        stage(f"no full-sphere level outside the main region above {q['max_balloon_outside_db']:g} dB in band")
    if q["distance"] is not None and skip != "distance":
        dm = [(o.get("features") or {}).get("distance_m") for o in snap.obs]
        drop(_bool_arr([d is None for d in dm]), "observation distance unknown (features not derived)", unknown)
        drop(_bool_arr([d is not None and d != q["distance"] for d in dm]),
             f"observation distance != {q['distance']:g} m", excluded)
        stage(f"observation distance = {q['distance']:g} m")
    if q["source_motion"] != "any" and skip != "source_motion":
        sm = [(o.get("features") or {}).get("source_motion") for o in snap.obs]
        drop(_bool_arr([v is None for v in sm]), "source motion unknown (features not derived)", unknown)
        drop(_bool_arr([v is not None and v != q["source_motion"] for v in sm]),
             f"source motion != {q['source_motion']}", excluded)
        stage(f"source motion = {q['source_motion']}")
    if q["conv"] and skip != "conv":
        drop(_bool_arr([((o.get("features") or {}).get("conv_key") != q["conv"]) for o in snap.obs]),
             "different source/impedance convention", excluded)
        stage(f"convention {q['conv']}")
    if q["load_onset_max"] is not None and skip != "load_onset_max":
        v, st = feat["loading_onset"], feat["loading_status"]
        drop(st == "missing", "loading unknown (no throat impedance / features)", unknown)
        drop(st == "not_reached", f"Re(z) never stays >= {q['load_threshold']:g}", excluded)
        drop(np.isfinite(v) & (v > q["load_onset_max"]), f"loading onset > {q['load_onset_max']:g} Hz", excluded)
        stage(f"loading onset <= {q['load_onset_max']:g} Hz (Re(z) >= {q['load_threshold']:g}, dwell {q['load_dwell']})")
    if q.get("load_swing_max") is not None and skip != "load_swing_max":
        v, most = snap._cols["load_swing_db"], q["load_swing_max"]
        drop(~np.isfinite(v), "load swing unknown (no throat resistance stored over 700 Hz-8 kHz)", unknown)
        drop(np.isfinite(v) & (v > most), f"load swing > {most:g} dB", excluded)
        stage(f"load swing <= {most:g} dB")
    return alive, funnel, excluded, unknown, (corr, corr_reason)


def _sustained_onset_rows(freqs: np.ndarray, ok: np.ndarray, dwell: int) -> tuple[np.ndarray, np.ndarray]:
    """Row-vectorised ``acoustic_v2._sustained_onset``: (onset_hz, status) per row."""
    n = ok.shape[1]
    tail = np.flip(np.logical_and.accumulate(np.flip(ok, axis=1), axis=1), axis=1)
    has = tail.any(axis=1)
    first = np.where(has, np.argmax(tail, axis=1), n)
    reached = has & ((n - first) >= dwell)
    onset = np.where(reached, freqs[np.minimum(first, n - 1)], np.nan)
    status = np.where(~reached, "not_reached", np.where(first == 0, "censored_low", "valid")).astype(object)
    return onset, status


def _feature_columns(snap: Snapshot, q: dict, alive: np.ndarray) -> dict:
    """Band DI mean/slope, detached-lobe level and loading onset from response-derived arrays."""
    n = len(snap.obs)
    out = {k: np.full(n, np.nan) for k in ("di_band_mean", "di_band_slope", "outside_peak",
                                            "balloon_outside_peak", "loading_onset")}
    out["loading_status"] = np.full(n, "missing", dtype=object)
    has_band = q["band_lo"] is not None and q["band_hi"] is not None
    if q["h_lo"] is not None or q["v_lo"] is not None:
        axes = [k for k, a in (("cut_out_h", q["h_lo"]), ("cut_out_v", q["v_lo"])) if a is not None]
    else:
        axes = ["cut_out_h", "cut_out_v"]
    for g in snap.grids.values():
        if "re_z" not in g:
            continue
        rows = g["rows"]
        sel = alive[rows]
        if not sel.any():
            continue
        ridx = rows[sel]
        f = g["freqs"]
        rz = g["re_z"][sel]
        have = np.any(np.isfinite(rz), axis=1)
        ok = np.isfinite(rz) & (rz >= q["load_threshold"])
        on, st = _sustained_onset_rows(f, ok, q["load_dwell"])
        out["loading_onset"][ridx] = np.where(have, on, np.nan)
        out["loading_status"][ridx] = np.where(have, st, "missing")
        if not has_band:
            continue
        sup = band_support(f.tolist(), q)
        if sup["status"] != "ok":
            continue
        m, w = sup["mask"], sup["w"]
        di = g["fdi"][sel][:, m]
        good = np.all(np.isfinite(di), axis=1)
        lx = np.log10(f[m])
        W = w / w.sum()
        mu = di @ W
        xm = float(lx @ W)
        slope = ((di - mu[:, None]) * (lx - xm)) @ W / float(((lx - xm) ** 2) @ W)
        out["di_band_mean"][ridx] = np.where(good, mu, np.nan)
        out["di_band_slope"][ridx] = np.where(good, slope, np.nan)
        ml_ok = np.ones(ridx.size, bool)
        worst = np.full(ridx.size, OUTSIDE_FLOOR_DB)
        for k in axes:
            ml_ok &= np.all(np.isfinite(g[k.replace("cut_out", "ml")][sel][:, m]), axis=1)
            co = g[k][sel][:, m]
            worst = np.maximum(worst, np.nanmax(np.where(np.isfinite(co), co, -np.inf), axis=1))
        out["outside_peak"][ridx] = np.where(ml_ok, np.maximum(worst, OUTSIDE_FLOOR_DB), np.nan)
        bl = g["lobe_out"][sel][:, m]
        bok = np.all(np.isfinite(g["fdi"][sel][:, m]), axis=1)
        bw = np.maximum(np.nanmax(np.where(np.isfinite(bl), bl, -np.inf), axis=1), OUTSIDE_FLOOR_DB)
        out["balloon_outside_peak"][ridx] = np.where(bok, bw, np.nan)
    return out


def _col(snap: Snapshot, corr: dict, key: str) -> np.ndarray:
    if key.startswith("corridor_"):
        return corr.get(_CORR_FIELD[key], np.full(len(snap.obs), np.nan))
    if key in _FEATURE_FIELD:
        return corr.get(_FEATURE_FIELD[key], np.full(len(snap.obs), np.nan))
    return snap._cols[key]


_RELAXABLE = ("w_max", "h_max", "d_max", "w_min", "h_min", "d_min", "size_basis", "no_multilobe", "corridor_min_frac",
              "corridor_min_wfrac", "family", "method", "tier", "grade_max", "cohort", "max_outside_db",
              "max_balloon_outside_db", "load_onset_max", "load_swing_max", "conv")


def _relaxations(snap: Snapshot, q: dict, score_key: str | None) -> list[dict]:
    """For an empty result: what removing ONE active constraint would admit (never applied)."""
    out = []
    for c in _RELAXABLE:
        v = q.get(c)
        if v is None or v is False or v in ([], "any", "browse", "all"):          # a limit of 0 is a limit
            continue
        alive, *_rest, (corr, _r) = _filter(snap, q, skip=c)
        n_ok = int(alive.sum())
        item = {"constraint": c, "current": q[c], "admitted_if_removed": n_ok}
        if n_ok and c in ("w_max", "h_max", "d_max"):
            col = {"w_max": "width_mm", "h_max": "height_mm", "d_max": "depth_mm"}[c]
            v = snap._cols[col][alive]
            v = v[np.isfinite(v)]
            if v.size:
                item["smallest_value_needed"] = float(v.min())
        if n_ok and c in ("corridor_min_frac", "corridor_min_wfrac"):
            fld = "frac" if c == "corridor_min_frac" else "wfrac_band"
            v = corr[fld][alive]
            v = v[np.isfinite(v)]
            if v.size:
                item["largest_value_admitting_one"] = float(v.max())
        out.append(item)
    return out


def _summaries(snap: Snapshot, eligible: np.ndarray, ranked: np.ndarray, sv: np.ndarray, field: str) -> list[dict]:
    pos = {int(i): r for r, i in enumerate(ranked.tolist())}
    agg: dict[str, dict] = {}
    for i in eligible.tolist():
        k = snap.obs[i].get(field) or ("?" if field == "family" else "unknown")
        a = agg.setdefault(k, {field: k, "n_eligible": 0, "n_ranked": 0, "best_key": None, "best_rank": None,
                               "best_value": None})
        a["n_eligible"] += 1
        if i in pos:
            a["n_ranked"] += 1
            if a["best_rank"] is None or pos[i] < a["best_rank"]:
                a["best_rank"], a["best_key"], a["best_value"] = pos[i], snap.obs[i]["key"], float(sv[i])
    return sorted(agg.values(), key=lambda a: (a["best_rank"] is None, a["best_rank"] or 0, a[field]))


_PATTERN_KEYS = {"corridor_mean_dev", "corridor_worst_dev", "corridor_frac", "corridor_wfrac", "di_slope_db_per_dec",
                 "di_mean_db", "di_band_mean_db", "di_band_slope_db_per_dec", "outside_peak_db"}


def _comparability(snap: Snapshot, q: dict, ranked: np.ndarray) -> dict:
    """Observation distance / source-motion mix of the RANKED set, with explicit warnings.

    Widths and DI are finite-radius pressures (no far-field validation), so distance matters for
    pattern quantities; loading is measured at the throat (distance-independent) but depends on the
    source model. Mixing is reported, never silently split or pooled.
    """
    dist: dict = {}
    motion: dict = {}
    for i in ranked.tolist():
        f = snap.obs[i].get("features") or {}
        dist[str(f.get("distance_m"))] = dist.get(str(f.get("distance_m")), 0) + 1
        motion[str(f.get("source_motion"))] = motion.get(str(f.get("source_motion")), 0) + 1
    used = {q["sort"]} if q["rank"] == "sort" else {p["key"] for p in q["pref"]}
    used |= {k for k in (q["px"], q["py"]) if k}
    pattern = bool(used & _PATTERN_KEYS) or q["h_lo"] is not None or q["v_lo"] is not None \
        or q["max_outside_db"] is not None or q["max_balloon_outside_db"] is not None
    loading = bool(used & {"loading_onset_hz", "load_swing_db"}) or q["load_onset_max"] is not None or "load_swing_max" in q
    warnings = []
    if pattern and len([k for k in dist if k != "None"]) > 1:
        warnings.append("ranked set mixes observation distances " + ", ".join(f"{k} m ({v})" for k, v in sorted(dist.items())
                                                                              if k != "None")
                        + "; widths/DI are finite-radius pressures. Filter distance= for a like-for-like ranking.")
    if loading and len([k for k in motion if k != "None"]) > 1:
        warnings.append("ranked set mixes source motions " + ", ".join(f"{k} ({v})" for k, v in sorted(motion.items()))
                        + "; throat loading depends on the source model. Filter source_motion=.")
    return {"distance_m": dist, "source_motion": motion, "warnings": warnings,
            "note": "source_motion 'normal' for responses predating the recorded field is inferred from code history"}


def _one_per_kind(snap: Snapshot, ranked: np.ndarray) -> np.ndarray:
    """Keep the best-ranked horn of each kind. A horn without stored home angles is never folded.

    The tree only finds the neighbours to look at; the exact limit test below decides, so the result is
    the same as comparing every pair (which took 27 s on 48,000 horns).
    """
    if not ranked.size:
        return ranked
    from scipy.spatial import cKDTree
    family = np.array([snap.obs[i].get("family") or "?" for i in ranked.tolist()])
    limit = np.array([KIND_SIZE_MM] * 3 + [KIND_ANGLE_DEG] * 2)
    x = np.column_stack([snap._cols[k][ranked] for k in ("width_mm", "height_mm", "depth_mm")]
                        + [snap.home[k][ranked] for k in ("h_level", "v_level")]) / limit
    known = np.isfinite(x).all(axis=1)
    keep = ~known
    for name in np.unique(family[known]):
        rows = np.nonzero(known & (family == name))[0]
        pts = x[rows]
        tree, open_ = cKDTree(pts), np.ones(rows.size, bool)
        for n in range(rows.size):
            if open_[n]:
                keep[rows[n]] = True
                near = np.asarray(tree.query_ball_point(pts[n], 1.0 + 1e-6, p=np.inf))
                near = near[near > n]
                open_[near[(np.abs(pts[near] - pts[n]) <= 1.0).all(axis=1)]] = False
    return ranked[keep]


def _one_per_group(snap: Snapshot, ranked: np.ndarray, field: str) -> np.ndarray:
    """The best-ranked horn of each run (its verify folder counts as the same run) or typology."""
    names = np.array([str(snap.obs[i].get(field) or "?").removesuffix("/verify") for i in ranked.tolist()])
    return ranked[np.sort(np.unique(names, return_index=True)[1])] if ranked.size else ranked


def run_query(snap: Snapshot, params: dict, *, _rank_consumer=None) -> dict:
    t0 = time.perf_counter()
    q = normalize(params, snap)
    if q["gen"] is not None and q["gen"] != snap.generation:
        raise QueryError(f"gen: pinned generation {q['gen']} does not match loaded {snap.generation}")
    n = len(snap.obs)
    alive, funnel, excluded, unknown, (corr, corr_reason) = _filter(snap, q)
    eligible = np.nonzero(alive)[0]
    terms = None
    if q["rank"] == "pref":
        vals = np.column_stack([_col(snap, corr, p["key"]) for p in q["pref"]])
        sv, wd = asf_scores(vals, q["pref"], q["rho"])
        sv = np.where(np.all(np.isfinite(vals), axis=1), sv, np.nan)
        terms = (vals, wd)
        label, unit, direction = "Preference achievement R (augmented Chebyshev)", "", 1
        natural = 1
    else:
        sv = _col(snap, corr, q["sort"])
        label, unit, direction = SORT_KEYS[q["sort"]]
        natural = direction
        direction = direction or 1           # no inherent better: ascending, labelled as such
    has = np.isfinite(sv[eligible])
    unranked = eligible[~has]
    ranked = eligible[has]
    keys = np.array([snap.obs[i]["key"] for i in ranked])
    order = np.lexsort((keys, direction * sv[ranked])) if ranked.size else np.array([], int)
    ranked = ranked[order]
    folded = 0
    if q.get("one_per"):
        kept = ranked if q["one_per"] == "kind" else _one_per_group(snap, ranked, q["one_per"])
        if q["one_per"] != "family":        # each run's own best first, then near-copies between runs
            kept = _one_per_kind(snap, kept)
        folded, ranked = int(ranked.size - kept.size), kept
    if _rank_consumer is not None:
        _rank_consumer(q, ranked, sv)

    pareto_mask = None
    scatter = None
    if q["px"]:
        xs, ys = _col(snap, corr, q["px"]), _col(snap, corr, q["py"])
        ok = eligible[np.isfinite(xs[eligible]) & np.isfinite(ys[eligible])]
        dx, dy = SORT_KEYS[q["px"]][2], SORT_KEYS[q["py"]][2]
        nd = skyline_2d(dx * xs[ok], dy * ys[ok])
        pareto_mask = set(ok[nd].tolist())
        scatter = {"x": q["px"], "y": q["py"], "n_plotted": int(ok.size),
                   "n_missing_axis": int(eligible.size - ok.size), "n_pareto": int(nd.sum()),
                   "points": [[snap.obs[i]["key"], float(xs[i]), float(ys[i]), bool(p), snap.obs[i].get("method")]
                              for i, p in zip(ok.tolist(), nd.tolist())]}

    rank_pos = {int(i): r for r, i in enumerate(ranked.tolist())}

    def extra(i):
        e = {"rank": rank_pos.get(int(i)), "sort_value": None if not np.isfinite(sv[i]) else float(sv[i])}
        if "frac" in corr:
            if np.isfinite(corr["frac"][i]):
                e["corridor"] = {k: float(corr[k][i]) for k in _CORR_KEYS}
            elif int(i) in corr_reason:
                e["corridor"] = {"status": "unknown", "reason": corr_reason[int(i)]}
        if (home := _home_row(snap, i)):
            e["home"] = home
        if np.isfinite(swing := snap._cols["load_swing_db"][i]):
            e["load_swing_db"] = float(swing)
        fv = {k: float(corr[k][i]) for k in _FEAT_KEYS if k in corr and np.isfinite(corr[k][i])}
        if "loading_status" in corr and corr["loading_status"][i] != "missing":
            fv["loading_status"] = str(corr["loading_status"][i])
        if fv:
            e["features"] = fv
        if terms is not None:
            vals, wd = terms
            binding = int(np.nanargmax(wd[i])) if np.all(np.isfinite(wd[i])) else None
            e["pref_terms"] = [{"key": p["key"], "value": None if not np.isfinite(vals[i, k]) else float(vals[i, k]),
                                "aspiration": p["aspiration"], "tolerance": p["tolerance"], "weight": p["weight"],
                                "weighted_deviation": None if not np.isfinite(wd[i, k]) else float(wd[i, k]),
                                "binding": k == binding}
                               for k, p in enumerate(q["pref"])]
        if pareto_mask is not None:
            e["pareto"] = int(i) in pareto_mask
        return e

    if q["show"] == "ranked":
        pool = ranked.tolist()
        reasons = None
    else:
        bucket = unknown if q["show"] == "unknown" else excluded
        why = {i: lab for lab, v in bucket.items() for i in v}
        pool = sorted(why, key=lambda i: snap.obs[i]["key"])
        reasons = why
    start = q["page"] * q["page_size"]
    rows = []
    for i in pool[start:start + q["page_size"]]:
        r = _row_public(snap.obs[i], extra(i))
        if reasons is not None:
            r["why"] = reasons.get(i)
        rows.append(r)
    ranking = {"mode": q["rank"] + ("+pareto" if q["px"] else ""), "key": q["sort"] if q["rank"] == "sort" else "pref",
               "label": label, "unit": unit,
               "better": "lower" if natural == 1 else "higher" if natural == -1 else "none (ascending order shown)",
               "tiebreak": "observation key (artifact path)", "exact": True,
               "note": "exhaustive over every eligible observation in this generation"}
    if q["rank"] == "pref":
        ranking.update(schema=RANKING_SCHEMA, rho=q["rho"], criteria=q["pref"],
                       definition="R = max_i(w_i d_i) + rho*sum_i(w_i d_i); d_i = s_i (f_i - r_i)/tau_i; "
                                  "lower R is better; missing criterion -> unranked")
    resp = {
        "generation": snap.generation, "content_identity": snap.meta.get("content_identity"),
        "schema": SNAPSHOT_SCHEMA, "metric_content_schema": METRIC_CONTENT_SCHEMA,
        "pinned": q["gen"] is not None, "cohort": snap.meta.get("cohort"),
        "query": q, "query_hash": query_hash(q), "ranking": ranking,
        "corridor_policy": _corr_policy(q) if "frac" in corr else None,
        "counts": {"total": n, "eligible": int(eligible.size), "ranked": int(ranked.size),
                   "unranked_missing_sort_value": int(unranked.size), "folded_similar": folded,
                   "unknown": sum(len(v) for v in unknown.values()),
                   "excluded": sum(len(v) for v in excluded.values())},
        "funnel": funnel,
        "unknown_reasons": {k: len(v) for k, v in sorted(unknown.items())},
        "excluded_reasons": {k: len(v) for k, v in sorted(excluded.items())},
        "by_method": _summaries(snap, eligible, ranked, sv, "method"),
        "by_family": _summaries(snap, eligible, ranked, sv, "family"),
        "summary_note": "best observed under THIS query and the archive's uneven sampling; not intrinsic "
                        "family or optimizer superiority",
        "relaxations": _relaxations(snap, q, None) if ranked.size == 0 else None,
        "comparability": _comparability(snap, q, ranked),
        "page": q["page"], "page_size": q["page_size"], "n_pool": len(pool),
        "has_more": start + q["page_size"] < len(pool),
        "rows": rows, "scatter": scatter,
    }
    resp["latency_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    return resp


def curves(snap: Snapshot, params: dict) -> dict:
    """Stored H/V beamwidth samples for up to ``MAX_PAGE`` horns: what the result cards draw.

    A separate route, so a query, its hash and its export stay exactly as they were. Nothing is
    interpolated, and a key without samples is listed with its reason instead of being left out.
    """
    flat = {k: (v if isinstance(v, list) else [v]) for k, v in (params or {}).items()}
    bad = sorted(set(flat) - {"key", "gen"})
    if bad:
        raise QueryError(f"unknown curve field(s): {', '.join(bad)}")
    keys = list(dict.fromkeys(str(k) for k in flat.get("key") or [] if k))
    if not keys:
        raise QueryError("key: at least one observation key is required")
    if len(keys) > MAX_PAGE:
        raise QueryError(f"key: at most {MAX_PAGE} at once")
    grids, out, missing = {}, {}, {}
    for key in keys:
        i = snap.by_key.get(key)
        c = snap.curve(i) if i is not None else None
        if c is None:
            missing[key] = "not in this generation" if i is None else "no stored beamwidth samples"
            continue
        grids[c["grid"]] = c["freqs_hz"]
        out[key] = {"grid": c["grid"], **{k: [None if v is None else round(v, 2) for v in c[k]]
                                          for k in ("bw_h_deg", "bw_v_deg")}}
    folders = {key.split("/designs/")[0] for key in out}
    return {"generation": snap.generation, "grids": grids, "curves": out, "missing": missing,
            "run_ids": {f: rid for f in sorted(folders) if (rid := _run_id_for(f)[0])}}


def manifest(snap: Snapshot, params: dict, limit: int = 200) -> dict:
    """Reproducible export: normalized query, generation, ranking definition and top ranked rows."""
    p = {k: v for k, v in (params or {}).items() if k not in ("page", "page_size", "show")}
    p["page_size"] = str(min(int(limit), MAX_PAGE))
    r = run_query(snap, p)
    return {"manifest_schema": "horn_explorer_manifest_v1", "generation": r["generation"],
            "content_identity": r["content_identity"], "query": r["query"], "query_hash": r["query_hash"],
            "ranking": r["ranking"], "corridor_policy": r["corridor_policy"], "counts": r["counts"],
            "funnel": r["funnel"],
            "rows": [{k: row.get(k) for k in ("rank", "key", "design_hash", "physical_id", "method", "family",
                                              "tier", "dims_mm", "dims_source", "sort_value", "corridor",
                                              "pref_terms")}
                     | {"metrics_sha256": snap.obs[snap.by_key[row["key"]]].get("metrics_sha256")}
                     for row in r["rows"]],
            "reproduce": "load this generation and run the same query; source bytes are pinned by metrics_sha256"}


def _run_id_for(tier_root: str) -> tuple[str | None, str]:
    """GUI run id (``~``-joined parts below ``runs/``) and tier for an occurrence's tier folder."""
    parts = tier_root.split("/")[1:]
    if not parts:
        return None, "screen"
    if len(parts) > 1 and parts[-1] == "verify":
        return "~".join(parts[:-1]), "verify"          # <run>/verify/designs/<h>: parent run, verify tier
    return "~".join(parts), "screen"


def run_links(snap: Snapshot, o: dict, resolve=None) -> dict:
    """Where the full analysis pages can show this horn.

    ``resolve(run_id) -> bool`` says whether the GUI's run pages can address a run id (the server
    passes ``gui.data._direct_run_path``). If this occurrence's own run is not addressable (a study
    package folder, or nested too deep), an occurrence holding the IDENTICAL response (same
    physical_solve_id and curves, the Explorer's folded links) is used instead and named as such.
    Nothing is guessed: no addressable copy means ``run_id`` None and an explicit note.
    """
    head = snap.obs[snap.by_key[o["dup_of"]]] if o.get("dup_of") in snap.by_key else o
    group = [o] + [snap.obs[snap.by_key[k]] for k in [head["key"], *(head.get("dup_keys") or [])]
                   if k in snap.by_key and k != o["key"]]
    studies = sorted({lk.get("study_id") for c in group for lk in (c.get("study_links") or []) if lk.get("study_id")})
    out = {"run_id": None, "tier": None, "via": None, "note": None,
           "studies": [{"study_id": s, "href": f"#/bayes/study/{s}/horns"} for s in studies]}
    for c in group:
        rid, tier = _run_id_for(c["run"])
        if rid and (resolve is None or resolve(rid)):
            h = c["design_hash"]
            out.update(run_id=rid, tier=tier, via=None if c is o else c["key"],
                       run=f"#/run/{rid}",   # the run page; its 3D tab shows the run's BEST design, so no 3D link
                       balloon=f"#/run/{rid}/balloon?design={h}" if tier == "screen" else None,
                       design_api=f"/api/design/{rid}/{h}?tier={tier}")
            if c is not o:
                out["note"] = "shown from an identical stored response in another folder"
            return out
    out["note"] = ("the run pages cannot address this folder (study package or nested too deep) and no "
                   "identical stored copy is addressable; everything here comes from the Explorer")
    return out


def observation_detail(snap: Snapshot, key: str, resolve=None) -> dict:
    i = snap.by_key.get(key)
    if i is None:
        raise FileNotFoundError(f"no observation {key!r} in generation {snap.generation}")
    o = snap.obs[i]
    att = {link.get("attempt_id") for link in o.get("study_links") or []}
    same_geometry = [{"key": snap.obs[j]["key"], "tier": snap.obs[j].get("tier"), "method": snap.obs[j].get("method"),
                      "physical_id": snap.obs[j].get("physical_id"), "dup_of": snap.obs[j].get("dup_of")}
                     for j in snap.by_hash.get(o["design_hash"], []) if j != i]
    curve = snap.curve(i)
    return {"generation": snap.generation, "content_identity": snap.meta.get("content_identity"),
            "schema": SNAPSHOT_SCHEMA, "observation": o, "curves": curve,
            "home": home_hold(*(curve[k] for k in ("freqs_hz", "bw_h_deg", "bw_v_deg"))) if curve
            else {"reason": "no stored beamwidth samples"},
            "load_swing": load_swing(curve["freqs_hz"], curve.get("re_z_throat")) if curve else load_swing(None, None),
            "proposals": [p for p in snap.proposals if p.get("attempt_id") in att],
            "same_geometry": same_geometry,
            "links": run_links(snap, o, resolve)}


MESH_PREVIEW_TRIS = 6000


def mesh_locator(snap: Snapshot, root: Path, key: str) -> tuple[Path, Path, str]:
    """(design dir, tier dir, design hash) for a 3D preview of one observation in this generation.

    Only keys published in the pinned snapshot resolve; the path must stay inside ``runs/`` and hold
    a stored ``mesh.msh``. Nothing is meshed or solved: the caller only reads the stored surface.
    """
    i = snap.by_key.get(key)
    if i is None:
        raise FileNotFoundError(f"no observation {key!r} in generation {snap.generation}")
    runs = (Path(root) / "runs").resolve()
    d = (Path(root) / key).resolve()
    if runs not in d.parents:
        raise QueryError("observation key escapes the runs folder")
    if not (d / "mesh.msh").is_file():
        raise FileNotFoundError(f"no stored mesh.msh for {key}")
    return d, d.parent.parent, snap.obs[i]["design_hash"]


def proposals(snap: Snapshot, params: dict) -> dict:
    """Recorded study proposals (never observations). Filter by state/policy; paginated."""
    flat = {k: (v if isinstance(v, list) else [v]) for k, v in (params or {}).items()}
    bad = sorted(set(flat) - {"state", "policy", "page", "page_size", "gen"})
    if bad:
        raise QueryError(f"unknown proposal field(s): {', '.join(bad)}")
    st = (flat.get("state") or [None])[0]
    pol = (flat.get("policy") or [None])[0]
    page = _int((flat.get("page") or [None])[0], "page", 0, 1e6, 0)
    size = _int((flat.get("page_size") or [None])[0], "page_size", 1, MAX_PAGE, 50)
    pool = [p for p in snap.proposals if (st in (None, "") or p.get("state") == st)
            and (pol in (None, "") or p.get("policy") == pol)]
    states: dict[str, int] = {}
    for p in snap.proposals:
        states[p.get("state")] = states.get(p.get("state"), 0) + 1
    return {"generation": snap.generation, "n_total": len(snap.proposals), "n_pool": len(pool), "states": states,
            "note": ("recorded model predictions and acquisition values are model outputs, never measured "
                     "acoustic results; they are not ranked with observations"),
            "rows": pool[page * size:(page + 1) * size]}


def meta(snap: Snapshot) -> dict:
    method_counts: dict[str, int] = {}
    for o in snap.obs:
        method_counts[o.get("method") or "unknown"] = method_counts.get(o.get("method") or "unknown", 0) + 1
    return {"generation": snap.generation, "content_identity": snap.meta.get("content_identity"),
            "schema": SNAPSHOT_SCHEMA, "metric_content_schema": METRIC_CONTENT_SCHEMA,
            "query_schema": QUERY_SCHEMA, "corridor_schema": CORRIDOR_SCHEMA, "ranking_schema": RANKING_SCHEMA,
            "cohort": snap.meta.get("cohort"), "built_utc": snap.meta.get("built_utc"),
            "sources": snap.meta.get("sources"), "scan_stats": snap.meta.get("scan_stats"),
            "size_stats": snap.meta.get("size_stats"), "dedup": snap.meta.get("dedup"),
            "n_observations": len(snap.obs), "n_proposals": len(snap.proposals),
            "families": snap.families, "methods": snap.methods, "method_counts": method_counts,
            "distances": snap.distances, "conventions": snap.meta.get("conventions"),
            "feature_stats": snap.meta.get("feature_stats"),
            "grades": list(GRADES),
            "sort_keys": {k: {"label": v[0], "unit": v[1],
                              "better": "lower" if v[2] == 1 else "higher" if v[2] == -1 else "none",
                              "needs_band": k in _BAND_KEYS}
                          for k, v in SORT_KEYS.items()},
            "max_page_size": MAX_PAGE, "max_pref": MAX_PREF}
