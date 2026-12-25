"""Agent A: target-relative diagnosis on stored arrays (di-rules-v1).

Implements the diagnostic rules of
``docs/plan/design_intelligence_2026-12-02/02_SCIENCE_RULEBOOK.md`` section 1, exactly and only:
R-SUPPORT, R-COV, R-LOBE, R-BASIS, R-DI, R-LOAD, R-RIPPLE, R-SIZE, plus the caveat table and the
report-status vocabulary. Every number comes from the pinned snapshot's stored arrays
(``Snapshot.curve``) or from the resolved GoalRef; nothing is re-derived from a brief, and no rule
is invented here. A missing value is ``unknown``/``missing``, never zero and never a health word.

Pure and read-only: no solver, mesher, GPU, job or network call; the only files read are the
design directory's recorded ``mesh_meta.json`` and the run's recorded ``config.yaml`` snapshot,
and only to read the source radius the caveat table needs (decision D-08). Same inputs give a
byte-identical ``canon(report)``.

Width basis (D-06): ``main_lobe`` when features are ok and the plane's main-lobe array exists,
else ``legacy`` with the ``LEGACY_WIDTH_ONLY`` caveat. Per-bin corridor states follow the exact
``explorer.query._corridor_rows`` semantics (ADR 11.1.4 censoring); the tests reconstruct the
``corridor_eval`` aggregates from these states as the equality check.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from ..explorer.query import OUTSIDE_FLOOR_DB, _public_support, band_support
from . import contracts as C
from . import mechanisms

MAX_GAP_OCT_DEFAULT = 0.5       # D-05: recorded in every result; user-changeable in the explicit form
SPARSE_GRID_MIN_BINS = 6        # SPARSE_GRID caveat trigger (rulebook R-SUPPORT)
MIN_EPISODE_FAILS = 2           # an episode with >= 2 fail bins is observed (rulebook R-COV step 4)
WIDTH_DIVERGENCE_DEG = 1.0      # R-BASIS trigger (rulebook)
DI_MIN_BINS = 3                 # R-DI needs >= 3 finite in-band bins (rulebook; 0.0 is never measured)
SOURCE_MODE_LIMIT_FACTOR = 0.9  # SOURCE_MODE_LIMIT trigger: band reaches >= 0.9 x f_c (rulebook)
FIRST_RADIAL_ZERO = 3.8317      # (0,1) radial cut-on constant (rulebook SOURCE_MODE_LIMIT)
SPEED_OF_SOUND_M_S = 343.0      # rulebook f_c example: 11 620.7 Hz at a = 18 mm
LOAD_ONSET_GAP_FACTOR = 1.5     # onset max gap = 1.5 x median delta-log2 f (adjudication N5)
SIZE_UTILIZATION_OVER = 1.0     # R-SIZE trigger (rulebook)
TOP_THIRD = 2.0 / 3.0           # "top third of the band in octaves" (rulebook section 6)
HF_SCREEN_RADIUS_KHZ = 10.0     # SOURCE_RADIUS_UNKNOWN trigger: band_hi > 10 kHz (rulebook)

#: Method notes / trade-offs never make ``findings_present`` and never drive an intervention
#: (rulebook R-BASIS / R-SIZE); the frozen Finding schema has no kind field, so codes carry it.
_NOT_COUNTED_CODES = mechanisms.NOT_COUNTED_CODES

_OPTIONS_ALLOWED = ("max_gap_oct", "width_basis")
_PLANES = ("h", "v")


# --------------------------------------------------------------------------- small helpers

def _fin(x):
    """float or None; NaN/inf never enter a payload (contracts refuse them)."""
    if isinstance(x, bool) or x is None:
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _arr(seq):
    """1-D float array with NaN for None entries; None when the stored array is absent."""
    if seq is None:
        return None
    return np.array([np.nan if x is None else float(x) for x in seq], dtype=float)


def _read_json(path: Path):
    try:
        return json.loads(path.read_bytes().decode("utf-8"))
    except (OSError, ValueError):
        return None


def _check_options(options):
    if options is None:
        return {}
    if not isinstance(options, dict):
        raise C.DIError("bad_value", "options must be an object")
    unknown = [k for k in options if k not in _OPTIONS_ALLOWED]
    if unknown:
        raise C.DIError("unknown_field", f"options: unknown key(s) {sorted(unknown)}")
    out = {}
    if "max_gap_oct" in options and options["max_gap_oct"] is not None:
        v = _fin(options["max_gap_oct"])
        if v is None or v <= 0.0:
            raise C.DIError("bad_value", "options.max_gap_oct must be a positive number")
        out["max_gap_oct"] = v
    if "width_basis" in options and options["width_basis"] is not None:
        if options["width_basis"] not in ("main_lobe", "legacy"):
            raise C.DIError("bad_value", "options.width_basis must be 'main_lobe' or 'legacy'")
        out["width_basis"] = options["width_basis"]
    return out


# --------------------------------------------------------------------------- context

class _Ctx:
    """Everything the rules need, resolved once (arrays, support, conventions, source radius)."""

    def __init__(self, snap, root, obs_ref, goal, options):
        self.snap, self.root, self.obs_ref, self.goal = snap, Path(root), obs_ref, goal
        self.options = options
        key = obs_ref.get("key")
        idx = snap.by_key.get(key)
        if idx is None:
            raise C.DIError("unknown_key", f"no observation {key!r} in generation {snap.generation}")
        self.row = snap.obs[idx]
        self.curve = snap.curve(idx) or {}
        freqs = self.curve.get("freqs_hz") or []
        vals = []
        for f in freqs:
            v = _fin(f)
            vals.append(np.nan if v is None else v)
        self.freqs = np.array(vals, dtype=float) if vals else np.zeros(0, dtype=float)
        self.n_freqs = int(self.freqs.size)

        band = goal.get("band_hz") or [None, None]
        self.band_lo, self.band_hi = _fin(band[0]), _fin(band[1])
        self.band_ok = self.band_lo is not None and self.band_hi is not None
        if self.band_ok and not self.band_lo < self.band_hi:
            raise C.DIError("bad_value", "goal.band_hz must be [lo, hi] with lo < hi")

        # R-SUPPORT: the band support policy on the stored grid (rulebook R-SUPPORT; D-05 default).
        self.max_gap_oct = options.get("max_gap_oct", MAX_GAP_OCT_DEFAULT)
        if self.band_ok:
            self.support = band_support(
                self.curve.get("freqs_hz") or [],
                {"band_lo": self.band_lo, "band_hi": self.band_hi, "max_gap_oct": self.max_gap_oct})
        else:
            # Unresolved goals carry band_hz [None, None] (refs._unresolved): typed, no rule runs.
            self.support = {"status": "invalid", "reason": "no band in the goal"}
        self.support_ok = self.support.get("status") == "ok"
        self.support_public = {k: self.support[k] for k in
                               ("n_bins", "requested_span_oct", "observed_span_oct",
                                "max_internal_gap_oct", "edge_gap_oct", "endpoint_missing")
                               if k in self.support}
        self.support_public["max_gap_policy_oct"] = self.max_gap_oct
        self.support_public["supported"] = self.support_ok

        cov = goal.get("coverage")
        cov = cov if isinstance(cov, dict) else {}
        onsets = cov.get("onset_hz")
        onsets = onsets if isinstance(onsets, dict) else {}
        self.onset = {p: _fin(onsets.get(p)) for p in _PLANES}

        # width basis (D-06): explicit override, else main_lobe when features are ok and the
        # plane's array exists, else legacy (per plane; the default is recorded in inputs).
        feat_ok = obs_ref.get("feature_status") == "ok"
        self.feature_status = obs_ref.get("feature_status")
        explicit = options.get("width_basis")
        if explicit is not None:
            self.basis_default, self.basis_reason = explicit, "explicit_goal_override"
        elif feat_ok:
            self.basis_default, self.basis_reason = "main_lobe", "features ok"
        else:
            self.basis_default = "legacy"
            self.basis_reason = f"features not ok (status={self.feature_status!r})"

        # recorded source radius (D-08): recorded fields only, never a guess.
        self.radius_mm, self.radius_prov = _source_radius_mm(self.root, obs_ref, self.row)
        self.fc_hz = None
        if self.radius_mm is not None:
            a_m = self.radius_mm / 1000.0
            self.fc_hz = FIRST_RADIAL_ZERO * SPEED_OF_SOUND_M_S / (2.0 * math.pi * a_m)
        self.source_limit_lo = (SOURCE_MODE_LIMIT_FACTOR * self.fc_hz) if self.fc_hz else None

        # recorded DI provenance for the DI_CUTS_ESTIMATE caveat: the ledger fidelity block is the
        # only place the pinned snapshot carries ``di_source`` (archive.py keeps it out of scalars).
        led = self.row.get("ledger")
        led = led if isinstance(led, dict) else {}
        fid = led.get("fidelity")
        fid = fid if isinstance(fid, dict) else {}
        self.di_source = fid.get("di_source")

    # -- per-plane width basis (explicit override wins; else features ok + array present)
    def basis_for(self, plane):
        if self.options.get("width_basis") is not None:
            return self.options["width_basis"], "explicit_goal_override"
        if self.feature_status == "ok" and self.curve.get(f"main_lobe_{plane}_deg") is not None:
            return "main_lobe", "features ok"
        reason = "main-lobe array absent" if self.feature_status == "ok" else \
            f"features not ok (status={self.feature_status!r})"
        return "legacy", reason

    def widths(self, plane, basis):
        """(widths array or None, censored array or None) for one plane and basis."""
        if basis == "main_lobe":
            return _arr(self.curve.get(f"main_lobe_{plane}_deg")), \
                _arr(self.curve.get(f"main_lobe_{plane}_censored"))
        return _arr(self.curve.get(f"bw_{plane}_deg")), None

    def in_band_idx(self):
        """Stored-grid indices inside the goal band (finite frequencies), in frequency order."""
        if self.n_freqs == 0 or not self.support_ok:
            return np.zeros(0, dtype=int)
        m = self.support["mask"]
        return np.flatnonzero(m)


def _source_radius_mm(root: Path, obs_ref: dict, row: dict):
    """Recorded source radius in mm, or (None, None). D-08: recorded fields only, never a guess.

    Order: the design directory's recorded ``mesh_meta.json`` ``source_cap.radius_mm`` (the radius
    the build actually used, when the brief recorded an explicit cap), then the run's recorded
    ``config.yaml`` ``source.cap`` (explicit radius; 0.0/"auto" is NOT a radius), then the run's
    recorded ``driver.exit_radius_mm``. Nothing else is ever used. A non-dict
    ``source``/``driver``/``brief`` field (JSON-shaped configs store a string path where a
    mapping is expected) counts as absent, never a crash (2026-12-03 HTTP 500 regression).
    """
    key = obs_ref.get("key")
    if not key:
        return None, None
    ddir = (root / key).resolve()
    if root.resolve() not in ddir.parents:
        raise C.DIError("path_outside_root", f"observation key escapes the checkout root: {key!r}")
    meta = _read_json(ddir / "mesh_meta.json") or {}
    sc = meta.get("source_cap") if isinstance(meta, dict) else None
    r = sc.get("radius_mm") if isinstance(sc, dict) else None
    if _fin(r) is not None and _fin(r) > 0.0:
        return _fin(r), "mesh_meta.source_cap.radius_mm"
    tier = ddir.parent.parent
    cfg_path = next((p for p in (tier / "config.yaml", tier.parent / "config.yaml") if p.is_file()),
                    None)
    if cfg_path is not None:
        try:
            import yaml  # lazy: keep the module import light
            data = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001 - an unreadable config records no radius; never a guess
            data = None
        if isinstance(data, dict):
            # JSON-shaped YAML stores a string path where a mapping is expected (real crash
            # 2026-12-03: config.yaml `source: "reference\\..."` raised AttributeError
            # 'str' object has no attribute 'get'): a non-dict source/driver/brief counts as
            # ABSENT, never a crash (D-08: recorded fields only; none recorded -> no radius,
            # SOURCE_RADIUS_UNKNOWN caveat upstream when the band reaches > 10 kHz).
            src = data.get("source")
            src = src if isinstance(src, dict) else {}
            cap = _fin(src.get("cap"))
            if cap is not None and cap > 0.0:
                return cap, "run_config.source.cap"
            drv = data.get("driver")
            drv = drv if isinstance(drv, dict) else {}
            r = _fin(drv.get("exit_radius_mm"))
            if r is not None and r > 0.0:
                return r, "run_config.driver.exit_radius_mm"
            brief = data.get("brief")
            brief = brief if isinstance(brief, dict) else {}
            bsrc = brief.get("source")
            bsrc = bsrc if isinstance(bsrc, dict) else {}
            bcap = _fin(bsrc.get("cap"))
            if bcap is not None and bcap > 0.0:
                return bcap, "run_config.brief.source.cap"
    return None, None


# --------------------------------------------------------------------------- corridor helpers

def _plane_corridor(goal: dict, plane: str):
    cov = goal.get("coverage")
    cov = cov if isinstance(cov, dict) else {}
    pc = cov.get("plane_" + plane)
    return pc if isinstance(pc, dict) else None


def _plane_corridor_state(pc) -> str:
    """'none' (no coverage target), 'no_tolerance' (target without a numeric tolerance) or
    'corridor'. Historical v1-v8 target-mode anchors carry min/max = None (refs._historical);
    selection corridors without a corridor are 'mode: none' (refs._selection)."""
    if not isinstance(pc, dict) or pc.get("mode") == "none":
        return "none"
    anchors = pc.get("anchors")
    if anchors:
        if all(isinstance(a, (list, tuple)) and len(a) >= 4 and a[2] is not None
               and a[3] is not None for a in anchors):
            return "corridor"
        return "no_tolerance"
    if pc.get("lo") is not None and pc.get("hi") is not None:
        return "corridor"
    return "none"


def _plane_has_corridor(pc) -> bool:
    return _plane_corridor_state(pc) == "corridor"


def _corridor_at(pc, f_hz: float):
    """(lo, hi) in degrees at one frequency, exactly as targets.profile interpolates (held ends)."""
    anchors = pc.get("anchors")
    if anchors:
        from ..targets.profile import profile_value  # pure stdlib; lazy to keep imports minimal
        _pref, lo, hi = profile_value([tuple(a) for a in anchors], float(f_hz))
        return lo, hi
    lo, hi = pc.get("lo"), pc.get("hi")
    if lo is not None and hi is not None:
        return float(lo), float(hi)
    return None, None


def _cov_bins(ctx: _Ctx, plane: str, pc: dict):
    """Per-bin corridor states for one plane (exact ``_corridor_rows`` semantics, typed per bin)."""
    basis, _reason = ctx.basis_for(plane)
    w, cens = ctx.widths(plane, basis)
    if w is None:
        return None, 0, 0
    onset = ctx.onset.get(plane)
    rows, n_below_onset, n_no_corridor = [], 0, 0
    for idx in ctx.in_band_idx():
        f = float(ctx.freqs[idx])
        if onset is not None and f < onset - 1e-9:
            n_below_onset += 1
            continue
        lo, hi = _corridor_at(pc, f)
        if lo is None or hi is None:
            n_no_corridor += 1
            continue
        val = _fin(w[idx])
        c = bool(cens is not None and np.isfinite(cens[idx]) and cens[idx] > 0.5)
        if val is None:
            state = "missing"
        elif c:
            state = "fail_wide" if val > hi else "indeterminate"
        elif val < lo:
            state = "fail_narrow"
        elif val > hi:
            state = "fail_wide"
        else:
            state = "pass"
        rows.append({"i": int(idx), "f_hz": f, "value": val, "lo": float(lo), "hi": float(hi),
                     "state": state, "censored": c})
    return rows, n_below_onset, n_no_corridor


def _episodes(bins: list[dict]):
    """Group consecutive same-direction fail bins (rulebook R-COV step 4).

    One indeterminate bin may sit INSIDE an episode (strictly between two same-direction fails);
    two consecutive indeterminate bins break the run; a missing bin breaks the run. Returns
    (episodes, lone) with episodes = [{"dir", "fails": [bin, ...], "indet": [bin, ...]}] and
    lone = [bin, ...] indeterminate bins that sit at no episode's inside.
    """
    episodes, lone, cur = [], [], None

    def close():
        nonlocal cur
        if cur is None:
            return
        while cur["indet"] and cur["indet"][-1]["i"] > cur["fails"][-1]["i"]:
            lone.append(cur["indet"].pop())     # a trailing indeterminate was never "inside"
        if cur["fails"]:
            episodes.append(cur)
        cur = None

    for b in bins:
        st = b["state"]
        if st == "missing":
            close()
        elif st == "pass":
            close()                                  # a pass bin breaks "consecutive fails"
        elif st == "indeterminate":
            if cur is None:
                lone.append(b)
            elif cur["indet"]:
                close()                          # second consecutive indeterminate breaks it
                lone.append(b)
            else:
                cur["indet"].append(b)           # tentative; demoted unless a same-dir fail follows
        else:                                    # fail_narrow / fail_wide
            d = "narrow" if st == "fail_narrow" else "wide"
            if cur is None or cur["dir"] != d:
                close()
                cur = {"dir": d, "fails": [b], "indet": []}
            else:
                cur["fails"].append(b)
    close()
    return episodes, lone


def _position(ctx: _Ctx, bins: list[dict], evaluable: list[dict]) -> str:
    """band_bottom / band_top / whole_band / interior against the plane's applicable bins."""
    if not evaluable:
        return "interior"
    lo_i, hi_i = evaluable[0]["i"], evaluable[-1]["i"]
    inside = {b["i"] for b in bins}
    hit_lo, hit_hi = lo_i in inside, hi_i in inside
    if hit_lo and hit_hi:
        return "whole_band"
    if hit_lo:
        return "band_bottom"
    if hit_hi:
        return "band_top"
    return "interior"


def _signed_dev(b: dict) -> float:
    """Signed deviation in degrees from the nearer corridor edge (below lo: negative)."""
    if b["state"] == "fail_narrow":
        return b["value"] - b["lo"]
    if b["state"] == "fail_wide":
        return b["value"] - b["hi"]
    return 0.0


def _support_block(ctx: _Ctx) -> dict:
    return dict(ctx.support_public)


def _method_block(basis: str) -> dict:
    return {"width_basis": basis, "metric_method": "acoustic_v2.0", "drop_db": 6.0}


def _make_finding(ctx: _Ctx, *, code, rule, status, band_hz, bins, measure, plane=None,
                  position=None, support=True, missing=None, hypotheses=None, method=None) -> dict:
    if band_hz and band_hz[0] is not None and band_hz[1] is not None:
        band_out = [float(band_hz[0]), float(band_hz[1])]
    else:
        band_out = list(band_hz) if band_hz else []
    payload = {
        "id": "",  # placeholder; contracts.make_finding computes F-<short>
        "code": code, "rule": rule, "status": status,
        "band_hz": band_out,
        "bins": bins or [], "measure": measure,
        "hypotheses": hypotheses if hypotheses is not None else [],
        "missing": list(missing or []),
    }
    if plane is not None:
        payload["plane"] = plane
    if position is not None:
        payload["position"] = position
    if support:
        payload["support"] = _support_block(ctx)
    if method is not None:
        payload["method"] = method
    return C.make_finding(payload)


# --------------------------------------------------------------------------- rules

def _rule_support(ctx: _Ctx, checks: list) -> None:
    entry = {"rule": "R-SUPPORT", "status": "ran",
             "max_gap_policy_oct": ctx.max_gap_oct,
             "support_status": ctx.support.get("status")}
    if not ctx.band_ok:
        entry["status"] = "skipped"
        entry["reason"] = "no_band_in_goal"
    elif not ctx.support_ok:
        entry["reason"] = ctx.support.get("reason")
    checks.append(entry)


def _rule_cov(ctx: _Ctx, checks: list, findings: list) -> None:
    if not ctx.band_ok:
        for plane in _PLANES:
            checks.append({"rule": "R-COV", "plane": plane, "status": "skipped",
                           "reason": "no_band_in_goal"})
        return
    for plane in _PLANES:
        entry = {"rule": "R-COV", "plane": plane}
        pc = _plane_corridor(ctx.goal, plane)
        state = _plane_corridor_state(pc)
        if state == "none":
            # Intentionally non-CD goal for this plane: never impose CD (rulebook R-COV step 8).
            entry["status"] = "ran"
            entry["reason"] = "no coverage target for this plane in the goal"
            findings.append(_make_finding(
                ctx, code=f"COV_{plane.upper()}_NOT_APPLICABLE", rule="R-COV",
                status="not_applicable", band_hz=[ctx.band_lo, ctx.band_hi], bins=[],
                measure={"unit": "deg", "n_bins": 0, "n_indeterminate": 0}, plane=plane,
                missing=["no_coverage_target_in_goal"]))
            checks.append(entry)
            continue
        if state == "no_tolerance":
            entry["status"] = "ran"
            entry["reason"] = "coverage target without a numeric tolerance"
            findings.append(_make_finding(
                ctx, code=f"COV_{plane.upper()}_NO_TOLERANCE", rule="R-COV",
                status="incomplete", band_hz=[ctx.band_lo, ctx.band_hi], bins=[],
                measure={"unit": "deg", "n_bins": 0, "n_indeterminate": 0}, plane=plane,
                missing=["no_coverage_tolerance_in_goal"]))
            checks.append(entry)
            continue
        basis, _reason = ctx.basis_for(plane)
        w, _cens = ctx.widths(plane, basis)
        if w is None:
            entry["status"] = "ran"
            entry["reason"] = f"width array absent (basis {basis})"
            findings.append(_make_finding(
                ctx, code=f"COV_{plane.upper()}_INDETERMINATE", rule="R-COV",
                status="incomplete", band_hz=[ctx.band_lo, ctx.band_hi], bins=[],
                measure={"unit": "deg", "n_bins": 0, "n_indeterminate": 0}, plane=plane,
                missing=["width_array_absent"], method=_method_block(basis)))
            checks.append(entry)
            continue
        if not ctx.support_ok:
            entry["status"] = "ran"
            entry["reason"] = "band_support_failed"
            findings.append(_make_finding(
                ctx, code=f"COV_{plane.upper()}_UNSUPPORTED", rule="R-COV",
                status="unsupported", band_hz=[ctx.band_lo, ctx.band_hi], bins=[],
                measure={"unit": "deg", "n_bins": 0, "n_indeterminate": 0,
                         "edge_gap_oct": ctx.support_public.get("edge_gap_oct"),
                         "max_internal_gap_oct": ctx.support_public.get("max_internal_gap_oct")},
                plane=plane, missing=["band_support_failed"], method=_method_block(basis)))
            checks.append(entry)
            continue
        bins, n_below_onset, n_no_corr = _cov_bins(ctx, plane, pc)
        entry["status"] = "ran"
        entry["n_below_onset"] = n_below_onset
        entry["n_no_corridor_value"] = n_no_corr
        entry["width_basis"] = basis
        evaluable = [b for b in bins if b["state"] != "missing"]
        episodes, lone = _episodes(bins)
        for ep in episodes:
            fails, indet = ep["fails"], ep["indet"]
            episode_bins = sorted(fails + indet, key=lambda b: b["i"])
            if len(fails) >= MIN_EPISODE_FAILS:
                devs = [_signed_dev(b) for b in fails]
                worst = max(devs, key=abs)
                f_span = [min(b["f_hz"] for b in fails), max(b["f_hz"] for b in fails)]
                findings.append(_make_finding(
                    ctx, code=f"COV_{plane.upper()}_{'NARROW' if ep['dir'] == 'narrow' else 'WIDE'}",
                    rule="R-COV", status="observed", band_hz=f_span, bins=episode_bins,
                    measure={"unit": "deg", "worst_deviation": worst,
                             "mean_deviation": sum(devs) / len(devs), "n_bins": len(fails),
                             "n_indeterminate": len(indet),
                             "octave_span": math.log2(f_span[1] / f_span[0]) if f_span[1] > 0 else 0.0},
                    plane=plane, position=_position(ctx, episode_bins, evaluable),
                    missing=[], method=_method_block(basis)))
            else:
                b = fails[0]
                findings.append(_make_finding(
                    ctx, code=f"COV_{plane.upper()}_{'NARROW' if ep['dir'] == 'narrow' else 'WIDE'}",
                    rule="R-COV", status="incomplete", band_hz=[b["f_hz"], b["f_hz"]], bins=[b],
                    measure={"unit": "deg", "worst_deviation": _signed_dev(b),
                             "mean_deviation": _signed_dev(b), "n_bins": 1, "n_indeterminate": 0,
                             "octave_span": 0.0},
                    plane=plane, position=_position(ctx, [b], evaluable),
                    missing=["isolated_bins"], method=_method_block(basis)))
        if lone:
            span = [min(b["f_hz"] for b in lone), max(b["f_hz"] for b in lone)]
            findings.append(_make_finding(
                ctx, code=f"COV_{plane.upper()}_INDETERMINATE", rule="R-COV", status="incomplete",
                band_hz=span, bins=lone,
                measure={"unit": "deg", "n_bins": 0, "n_indeterminate": len(lone),
                         "octave_span": math.log2(span[1] / span[0]) if span[1] > 0 else 0.0},
                plane=plane, missing=["censored_bins_indeterminate"], method=_method_block(basis)))
        if not episodes and not lone:
            if evaluable:
                span = [evaluable[0]["f_hz"], evaluable[-1]["f_hz"]]
                findings.append(_make_finding(
                    ctx, code=f"COV_{plane.upper()}_NO_VIOLATION", rule="R-COV",
                    status="not_observed", band_hz=span, bins=evaluable,
                    measure={"unit": "deg", "worst_deviation": 0.0, "mean_deviation": 0.0,
                             "n_bins": sum(1 for b in evaluable if b["state"] == "pass"),
                             "n_indeterminate": 0,
                             "octave_span": math.log2(span[1] / span[0]) if span[1] > 0 else 0.0},
                    plane=plane, missing=[], method=_method_block(basis)))
            else:
                findings.append(_make_finding(
                    ctx, code=f"COV_{plane.upper()}_NOT_APPLICABLE", rule="R-COV",
                    status="not_applicable", band_hz=[ctx.band_lo, ctx.band_hi], bins=[],
                    measure={"unit": "deg", "n_bins": 0, "n_indeterminate": 0}, plane=plane,
                    missing=["no_applicable_bins"], method=_method_block(basis)))
        checks.append(entry)


def _rule_lobe(ctx: _Ctx, checks: list, findings: list) -> None:
    # Balloon side lobes need ``lobe_out``/``islands`` arrays the pinned snapshot does not carry
    # (DI0 V-23) - skipped with the rulebook's reason, never inferred.
    checks.append({"rule": "R-LOBE", "plane": "balloon", "status": "skipped",
                   "reason": "no_balloon_arrays"})
    if not ctx.band_ok:
        for plane in _PLANES:
            checks.append({"rule": "R-LOBE", "plane": plane, "status": "skipped",
                           "reason": "no_band_in_goal"})
        return
    for plane in _PLANES:
        entry = {"rule": "R-LOBE", "plane": plane}
        arr = _arr(ctx.curve.get(f"outside_peak_{plane}_db"))
        if arr is None:
            entry["status"] = "skipped"
            entry["reason"] = "no_outside_peak_array"
            checks.append(entry)
            continue
        entry["status"] = "ran"
        checks.append(entry)
        if not ctx.support_ok:
            # band_support_failed is typed on the check entry: the rulebook scopes unsupported
            # findings to the coverage rules (R-SUPPORT), not to the lobe rule.
            entry["status"] = "skipped"
            entry["reason"] = "band_support_failed"
            continue
        hits = []
        for idx in ctx.in_band_idx():
            v = _fin(arr[idx])
            if v is not None and v > OUTSIDE_FLOOR_DB:
                hits.append({"f_hz": float(ctx.freqs[idx]), "outside_peak_db": v})
        if hits:
            span = [min(h["f_hz"] for h in hits), max(h["f_hz"] for h in hits)]
            findings.append(_make_finding(
                ctx, code=f"LOBE_DETACHED_{plane.upper()}", rule="R-LOBE", status="observed",
                band_hz=span, bins=[], plane=plane,
                measure={"unit": "dB re axis", "clip_db": OUTSIDE_FLOOR_DB,
                         "worst_peak_db": max(h["outside_peak_db"] for h in hits),
                         "n_bins": len(hits), "detached_bins": hits}))
        else:
            findings.append(_make_finding(
                ctx, code=f"LOBE_DETACHED_{plane.upper()}", rule="R-LOBE", status="not_observed",
                band_hz=[ctx.band_lo, ctx.band_hi], bins=[], plane=plane,
                measure={"unit": "dB re axis", "clip_db": OUTSIDE_FLOOR_DB, "n_bins": 0,
                         "n_checked": int(ctx.support["n_bins"]) if ctx.support_ok else 0}))


def _rule_basis(ctx: _Ctx, checks: list, findings: list) -> None:
    if not ctx.band_ok:
        for plane in _PLANES:
            checks.append({"rule": "R-BASIS", "plane": plane, "status": "skipped",
                           "reason": "no_band_in_goal"})
        return
    for plane in _PLANES:
        entry = {"rule": "R-BASIS", "plane": plane}
        legacy = _arr(ctx.curve.get(f"bw_{plane}_deg"))
        ml = _arr(ctx.curve.get(f"main_lobe_{plane}_deg"))
        if legacy is None or ml is None:
            entry["status"] = "skipped"
            entry["reason"] = "single_width_basis"
            checks.append(entry)
            continue
        entry["status"] = "ran"
        checks.append(entry)
        if not ctx.support_ok:
            # band_support_failed is typed on the check entry: the rulebook scopes unsupported
            # findings to the coverage rules (R-SUPPORT), not to the method-divergence rule.
            entry["status"] = "skipped"
            entry["reason"] = "band_support_failed"
            continue
        div = []
        for idx in ctx.in_band_idx():
            a, b = _fin(legacy[idx]), _fin(ml[idx])
            if a is None or b is None:
                continue
            if abs(a - b) > WIDTH_DIVERGENCE_DEG:
                div.append({"f_hz": float(ctx.freqs[idx]), "legacy_deg": a, "main_lobe_deg": b})
        if div:
            span = [min(d["f_hz"] for d in div), max(d["f_hz"] for d in div)]
            findings.append(_make_finding(
                ctx, code="WIDTH_BASIS_DIVERGENCE", rule="R-BASIS", status="observed",
                band_hz=span, bins=[], plane=plane,
                measure={"unit": "deg", "n_bins": len(div), "divergence_limit_deg": WIDTH_DIVERGENCE_DEG,
                         "max_divergence_deg": max(abs(d["legacy_deg"] - d["main_lobe_deg"])
                                                   for d in div),
                         "divergent_bins": div}))


def _rule_di(ctx: _Ctx, checks: list, findings: list) -> None:
    entry = {"rule": "R-DI"}
    di_goal = ctx.goal.get("di")
    di_goal = di_goal if isinstance(di_goal, dict) else {}
    slope_target = _fin(di_goal.get("slope_target_db_per_dec"))
    slope_tol = _fin(di_goal.get("slope_tolerance"))
    rough_tol = _fin(di_goal.get("roughness_tolerance"))
    if slope_target is None and rough_tol is None:
        # v9+ objectives are DI-level-blind by design (adjudication section 5): not applicable.
        entry["status"] = "skipped"
        entry["reason"] = "no_di_target_in_goal"
        checks.append(entry)
        return
    if not ctx.band_ok:
        entry["status"] = "skipped"
        entry["reason"] = "no_band_in_goal"
        checks.append(entry)
        return
    di = _arr(ctx.curve.get("di_db"))
    if di is None or ctx.n_freqs == 0:
        entry["status"] = "skipped"
        entry["reason"] = "no_di_array"
        checks.append(entry)
        return
    entry["status"] = "ran"
    checks.append(entry)
    mask = np.zeros(ctx.n_freqs, dtype=bool) if not ctx.support_ok else ctx.support["mask"]
    idxs = np.flatnonzero(mask)
    finite = [int(i) for i in idxs if _fin(di[i]) is not None]
    cuts = ctx.di_source == "cuts_estimate"
    label = "archived DI, equal-weight"

    def _downgrade(f: dict) -> dict:
        if cuts:
            f["status"] = "incomplete"
            f["missing"] = list(dict.fromkeys(list(f.get("missing") or []) + ["di_cuts_estimate"]))
        return f

    if slope_target is not None and slope_tol is not None:
        if len(finite) < DI_MIN_BINS:
            findings.append(_downgrade(_make_finding(
                ctx, code="DI_SLOPE_OFF_TARGET", rule="R-DI", status="incomplete",
                band_hz=[ctx.band_lo, ctx.band_hi], bins=[],
                measure={"unit": "dB/dec", "n_bins": len(finite), "label": label,
                         "di_fullsphere": _fullsphere_slope(ctx, finite)},
                missing=["fewer_than_3_stored_di_bins"])))
        else:
            x = np.log10(ctx.freqs[finite])
            y = np.array([di[i] for i in finite], dtype=float)
            coef = np.polyfit(x, y, 1)
            slope = _fin(coef[0])
            fspan = [float(ctx.freqs[finite[0]]), float(ctx.freqs[finite[-1]])]
            off = slope is None or abs(slope - slope_target) > slope_tol
            findings.append(_downgrade(_make_finding(
                ctx, code="DI_SLOPE_OFF_TARGET", rule="R-DI",
                status="observed" if off else "not_observed", band_hz=fspan, bins=[],
                measure={"unit": "dB/dec", "slope_db_per_dec": slope, "target_db_per_dec": slope_target,
                         "tolerance_db_per_dec": slope_tol, "n_bins": len(finite), "label": label,
                         "di_fullsphere": _fullsphere_slope(ctx, finite)},
                missing=[])))
    if rough_tol is not None:
        if len(finite) < DI_MIN_BINS:
            findings.append(_downgrade(_make_finding(
                ctx, code="DI_ROUGHNESS_OVER_TOL", rule="R-DI", status="incomplete",
                band_hz=[ctx.band_lo, ctx.band_hi], bins=[],
                measure={"unit": "dB", "n_bins": len(finite), "label": label},
                missing=["fewer_than_3_stored_di_bins"])))
        else:
            rough = _di_roughness_on(di, ctx.freqs, finite)
            fspan = [float(ctx.freqs[finite[0]]), float(ctx.freqs[finite[-1]])]
            over = rough is None or rough > rough_tol
            findings.append(_downgrade(_make_finding(
                ctx, code="DI_ROUGHNESS_OVER_TOL", rule="R-DI",
                status="observed" if over else "not_observed", band_hz=fspan, bins=[],
                measure={"unit": "dB", "roughness_db": rough, "tolerance_db": rough_tol,
                         "n_bins": len(finite), "label": label,
                         "formula": "population std of DI minus its linear log10(f) fit "
                                    "(objective/scalar_v9.py::_di_roughness, called, not re-expressed)"},
                missing=[])))


def _fullsphere_slope(ctx: _Ctx, finite: list[int]):
    """The area-weighted Explorer DI slope, reported separately, never substituted (rulebook R-DI)."""
    fdi = _arr(ctx.curve.get("di_fullsphere_db"))
    if fdi is None or len(finite) < DI_MIN_BINS:
        return None
    vals = [_fin(fdi[i]) for i in finite]
    pairs = [(float(ctx.freqs[i]), v) for i, v in zip(finite, vals) if v is not None]
    if len(pairs) < DI_MIN_BINS:
        return None
    x = np.log10(np.array([p[0] for p in pairs]))
    y = np.array([p[1] for p in pairs])
    coef = np.polyfit(x, y, 1)
    return {"slope_db_per_dec": _fin(coef[0]), "n_bins": len(pairs),
            "label": "Explorer DI (area-weighted)"}


def _di_roughness_on(di: np.ndarray, freqs: np.ndarray, finite: list[int]):
    """Call the v9 helper (D-03: never a new formula). Returns float or None."""
    from ..objective.scalar_v9 import _di_roughness  # lazy: objective module, pure numpy
    metrics = SimpleNamespace(di_db=di)              # the helper indexes metrics.di_db[score]
    score = np.zeros(freqs.size, dtype=bool)
    score[finite] = True
    try:
        return _fin(_di_roughness(metrics, freqs, score))
    except Exception:  # noqa: BLE001 - a failing helper is typed, not crashed on
        return None


def _load_threshold(goal: dict):
    loading = goal.get("loading")
    loading = loading if isinstance(loading, dict) else {}
    thr = _fin(loading.get("z_min"))
    if thr is None:
        thr = _fin(loading.get("load_threshold"))
    return thr, loading


def _conv_comparable(ctx: _Ctx) -> bool:
    """The goal's declared observation distance against the row's recorded distance.

    The goal may carry no full convention key, so the checkable component of ``conv_key`` is the
    distance; a mismatch refuses the loading comparison (rulebook R-LOAD; ADR 11.1.7 sign
    convention is fleet-wide and recorded in ``conv_key``).
    """
    goal_obs = ctx.goal.get("observation")
    goal_obs = goal_obs if isinstance(goal_obs, dict) else {}
    goal_d = _fin(goal_obs.get("distance_m"))
    conv = ctx.obs_ref.get("conventions")
    conv = conv if isinstance(conv, dict) else {}
    row_d = _fin(conv.get("distance_m"))
    if row_d is None:
        feat = ctx.row.get("features")
        feat = feat if isinstance(feat, dict) else {}
        row_d = _fin(feat.get("distance_m"))
    if goal_d is None or row_d is None:
        return True
    return abs(goal_d - row_d) <= 1e-9


def _rule_load(ctx: _Ctx, checks: list, findings: list) -> None:
    entry = {"rule": "R-LOAD"}
    if not ctx.band_ok:
        entry["status"] = "skipped"
        entry["reason"] = "no_band_in_goal"
        checks.append(entry)
        return
    thr, loading = _load_threshold(ctx.goal)
    if thr is None:
        entry["status"] = "skipped"
        entry["reason"] = "no_load_threshold_in_goal"
        checks.append(entry)
        return
    re_z = _arr(ctx.curve.get("re_z_throat"))
    if re_z is None:
        entry["status"] = "skipped"
        entry["reason"] = "no_re_z"
        checks.append(entry)
        return
    if not _conv_comparable(ctx):
        entry["status"] = "skipped"
        entry["reason"] = "conv_key_mismatch"
        checks.append(entry)
        return
    entry["status"] = "ran"
    entry["z_min"] = thr
    checks.append(entry)
    from ..metrics.loading import duration_below, integrated_deficit, sustained_onset_bounded
    band = loading.get("band_hz") or [ctx.band_lo, ctx.band_hi]
    lo = _fin(band[0]) or ctx.band_lo
    hi = _fin(band[1]) or ctx.band_hi
    res = integrated_deficit(ctx.freqs, re_z, lo, hi, thr)
    below = []
    for i in np.flatnonzero(np.isfinite(re_z)):
        f = float(ctx.freqs[i])
        if lo - 1e-9 <= f <= hi + 1e-9 and float(re_z[i]) < thr:
            below.append({"f_hz": f, "re_z": float(re_z[i])})
    onset_max_gap = _onset_max_gap(ctx)
    mask = np.isfinite(re_z) & (re_z >= thr)
    onset = sustained_onset_bounded(ctx.freqs, mask, hi, 0.0, onset_max_gap)
    onset_block = {"hz": _fin(onset.onset_hz), "status": onset.status,
                   "bracket_hz": list(onset.bracket_hz) if onset.bracket_hz else None,
                   "max_gap_oct": onset_max_gap, "dwell_octaves": 0.0,
                   "method": "metrics.loading.sustained_onset_bounded"}
    if res.get("reason") == "evaluation_band_outside_sampled_support":
        findings.append(_make_finding(
            ctx, code="LOAD_DEFICIT", rule="R-LOAD", status="incomplete",
            band_hz=[lo, hi], bins=[],
            measure={"unit": "", "n_below": len(below), "onset": onset_block,
                     "reason": res["reason"]},
            missing=["evaluation_band_outside_sampled_support"]))
    elif res.get("integrated_deficit") is None:
        findings.append(_make_finding(
            ctx, code="LOAD_DEFICIT", rule="R-LOAD", status="incomplete",
            band_hz=[lo, hi], bins=[],
            measure={"unit": "", "n_below": len(below), "onset": onset_block,
                     "reason": res.get("reason")},
            missing=["no_consecutive_finite_samples_in_band"]))
    elif below:
        worst = min(below, key=lambda b: b["re_z"])
        dur = duration_below(ctx.freqs, re_z, thr, lo, hi)
        findings.append(_make_finding(
            ctx, code="LOAD_DEFICIT", rule="R-LOAD", status="observed", band_hz=[lo, hi], bins=[],
            measure={"unit": "", "integrated_deficit": res["integrated_deficit"],
                     "mean_deficit": res["mean_deficit"], "worst_deficit": res["worst_deficit"],
                     "worst_bin_hz": worst["f_hz"], "worst_re_z": worst["re_z"],
                     "coverage_fraction": res["coverage_fraction"],
                     "share_of_band_below": dur.get("fraction_of_requested"),
                     "n_below": len(below), "z_min": thr, "onset": onset_block}))
    else:
        findings.append(_make_finding(
            ctx, code="LOAD_DEFICIT", rule="R-LOAD", status="not_observed", band_hz=[lo, hi],
            bins=[],
            measure={"unit": "", "integrated_deficit": res["integrated_deficit"],
                     "coverage_fraction": res["coverage_fraction"], "n_below": 0, "z_min": thr,
                     "onset": onset_block}))
    # LOAD_ONSET_LATE exists ONLY for an explicit goal with load_onset_max: no registered
    # objective term prices onset, so historical goals never emit it (rulebook R-LOAD).
    onset_max = _fin(loading.get("load_onset_max"))
    if onset_max is not None:
        if onset.status in ("valid", "censored_low") and _fin(onset.onset_hz) is not None:
            late = _fin(onset.onset_hz) > onset_max
        elif onset.status == "not_reached":
            late = True          # no sustained passing run reaches hi inside the evaluated band
        else:
            late = None          # unresolved_gap / missing: typed, never guessed
        if late is None:
            findings.append(_make_finding(
                ctx, code="LOAD_ONSET_LATE", rule="R-LOAD", status="incomplete",
                band_hz=[lo, hi], bins=[],
                measure={"unit": "Hz", "onset": onset_block, "load_onset_max": onset_max},
                missing=["onset_unresolved"]))
        elif late:
            findings.append(_make_finding(
                ctx, code="LOAD_ONSET_LATE", rule="R-LOAD", status="observed", band_hz=[lo, hi],
                bins=[],
                measure={"unit": "Hz", "onset_hz": _fin(onset.onset_hz), "onset_status": onset.status,
                         "load_onset_max": onset_max, "max_gap_oct": onset_max_gap}))
        else:
            findings.append(_make_finding(
                ctx, code="LOAD_ONSET_LATE", rule="R-LOAD", status="not_observed",
                band_hz=[lo, hi], bins=[],
                measure={"unit": "Hz", "onset_hz": _fin(onset.onset_hz), "onset_status": onset.status,
                         "load_onset_max": onset_max, "max_gap_oct": onset_max_gap}))


def _onset_max_gap(ctx: _Ctx) -> float:
    """1.5 x median delta-log2 f over consecutive stored grid pairs (adjudication N5), recorded."""
    f = ctx.freqs
    if f.size < 2:
        return LOAD_ONSET_GAP_FACTOR
    gaps = np.diff(np.log2(f[np.isfinite(f)]))
    gaps = gaps[np.isfinite(gaps) & (gaps > 0)]
    if gaps.size == 0:
        return LOAD_ONSET_GAP_FACTOR
    return float(LOAD_ONSET_GAP_FACTOR * float(np.median(gaps)))


def _rule_ripple(ctx: _Ctx, checks: list, findings: list) -> None:
    entry = {"rule": "R-RIPPLE"}
    if not ctx.band_ok:
        entry["status"] = "skipped"
        entry["reason"] = "no_band_in_goal"
        checks.append(entry)
        return
    re_z = _arr(ctx.curve.get("re_z_throat"))
    if re_z is None:
        entry["status"] = "skipped"
        entry["reason"] = "no_re_z"
        checks.append(entry)
        return
    if not _conv_comparable(ctx):
        entry["status"] = "skipped"
        entry["reason"] = "conv_key_mismatch"
        checks.append(entry)
        return
    entry["status"] = "ran"
    checks.append(entry)
    from ..metrics.loading import ripple_flags
    res = ripple_flags(ctx.freqs, re_z)
    flags = [{"f_hz": fl["hz"], "residual_db": _fin(fl["residual"]), "kind": fl["kind"],
              "width_octaves": _fin(fl["width_octaves"])} for fl in res.get("flags") or []]
    # "Not observed" is a claim about the samples that could have shown it (01 section 4.3), so it names their span.
    seen = [f for f in res["testable_hz"] if ctx.band_lo <= f <= ctx.band_hi]
    if flags:
        span = [min(fl["f_hz"] for fl in flags), max(fl["f_hz"] for fl in flags)]
        findings.append(_make_finding(
            ctx, code="REZ_RIPPLE", rule="R-RIPPLE", status="observed", band_hz=span, bins=[],
            measure={"unit": "", "n_flags": len(flags), "flags": flags,
                     "max_width_octaves": _fin(res.get("max_width_octaves"))}))
    elif seen:
        findings.append(_make_finding(
            ctx, code="REZ_RIPPLE", rule="R-RIPPLE", status="not_observed",
            band_hz=[min(seen), max(seen)], bins=[],
            measure={"unit": "", "n_flags": 0, "n_checked": len(seen), "status": res.get("status"),
                     "max_width_octaves": _fin(res.get("max_width_octaves"))}))
    else:
        f = ctx.freqs[np.isfinite(re_z) & (ctx.freqs >= ctx.band_lo) & (ctx.freqs <= ctx.band_hi)]
        findings.append(_make_finding(
            ctx, code="REZ_RIPPLE", rule="R-RIPPLE", status="unsupported",
            band_hz=[ctx.band_lo, ctx.band_hi], bins=[],
            measure={"unit": "", "point_gap_oct": _fin(np.diff(np.log2(f)).min()) if f.size > 1 else None,
                     "max_width_octaves": _fin(res.get("max_width_octaves"))},
            missing=["grid_too_coarse_for_ripple" if f.size > 2 else "no_consecutive_finite_samples_in_band"]))


def _rule_size(ctx: _Ctx, checks: list, findings: list) -> None:
    entry = {"rule": "R-SIZE"}
    # The only recorded utilisation is the run's own brief block, scored against the run's own
    # envelope: a historical goal's envelope. Selection/explicit goals have no envelope here.
    if ctx.goal.get("kind") != "historical_brief":
        entry["status"] = "skipped"
        entry["reason"] = "no_size_envelope_in_goal"
        checks.append(entry)
        return
    led = ctx.row.get("ledger")
    led = led if isinstance(led, dict) else {}
    util, over, block = None, None, None
    for name in ("canonical", "brief_a", "brief_b"):
        blk = led.get(name)
        if isinstance(blk, dict) and _fin(blk.get("size_utilization")) is not None:
            util, over, block = _fin(blk["size_utilization"]), blk.get("over_ceiling"), name
            break
    if util is None:
        entry["status"] = "skipped"
        entry["reason"] = "no_recorded_size_utilization"
        checks.append(entry)
        return
    entry["status"] = "ran"
    entry["size_utilization"] = util
    checks.append(entry)
    size_row = ctx.row.get("size")
    size_row = size_row if isinstance(size_row, dict) else {}
    measure = {"unit": "", "size_utilization": util, "over_ceiling": over, "source_block": block,
               "dims_mm": ctx.row.get("dims_mm"),
               "size_basis": size_row.get("basis") or
               "mirrored solve-domain bbox; not a manufacturing envelope or product fit"}
    if util > SIZE_UTILIZATION_OVER or over is True:
        findings.append(_make_finding(
            ctx, code="SIZE_OVER_ENVELOPE", rule="R-SIZE", status="observed",
            band_hz=[], bins=[], measure=measure, support=False))
    else:
        findings.append(_make_finding(
            ctx, code="SIZE_OVER_ENVELOPE", rule="R-SIZE", status="not_observed",
            band_hz=[], bins=[], measure=measure, support=False))


# --------------------------------------------------------------------------- caveats

def _caveats(ctx: _Ctx, findings: list) -> list:
    out = []
    if ctx.obs_ref.get("tier") == "screen":
        out.append({"code": "FIDELITY_SCREEN_ONLY",
                    "text": "coarser screen-fidelity solve; HF findings need a verify-fidelity repeat"})
    n_bins = ctx.support_public.get("n_bins") or 0
    if ctx.support_ok and n_bins < SPARSE_GRID_MIN_BINS:
        out.append({"code": "SPARSE_GRID",
                    "text": f"only {n_bins} stored bins in band; conclusions are coarse"})
    if ctx.basis_default == "legacy":
        out.append({"code": "LEGACY_WIDTH_ONLY",
                    "text": "no main-lobe array: the legacy outermost -6 dB width may include "
                            "detached lobes"})
    conv = ctx.obs_ref.get("conventions")
    conv = conv if isinstance(conv, dict) else {}
    dist = _fin(conv.get("distance_m"))
    if dist is None:
        feat = ctx.row.get("features")
        feat = feat if isinstance(feat, dict) else {}
        dist = _fin(feat.get("distance_m"))
    dist_text = f" at {dist:g} m" if dist is not None else ""
    out.append({"code": "FINITE_RADIUS",
                "text": f"finite-radius pressure{dist_text}; not far-field validated"})
    band_his = [_fin((f.get("band_hz") or [None, None])[1]) for f in findings]
    any_band_hi = max([b for b in band_his if b is not None] + [0.0])
    if ctx.radius_mm is not None:
        if any_band_hi >= ctx.source_limit_lo and any_band_hi > 0.0:
            out.append({"code": "SOURCE_MODE_LIMIT",
                        "text": f"a finding band reaches {ctx.source_limit_lo:.1f} Hz "
                                f"(0.9 x f_c = {FIRST_RADIAL_ZERO:g} c / (2 pi a), c = "
                                f"{SPEED_OF_SOUND_M_S:g} m/s, a = {ctx.radius_mm:g} mm recorded as "
                                f"{ctx.radius_prov}); above the (0,1) radial cut-on of the ideal "
                                "axisymmetric source the excitation, not the horn, may dominate "
                                "(KH-044)"})
    elif ctx.band_hi is not None and ctx.band_hi > HF_SCREEN_RADIUS_KHZ * 1000.0:
        out.append({"code": "SOURCE_RADIUS_UNKNOWN",
                    "text": "the band extends above 10 kHz and no source radius is recorded "
                            "(driver.exit_radius_mm / source.cap absent or auto); above the (0,1) "
                            "radial cut-on of the ideal axisymmetric source the excitation, not "
                            "the horn, may dominate (KH-044)"})
    if ctx.di_source == "cuts_estimate":
        out.append({"code": "DI_CUTS_ESTIMATE",
                    "text": "the stored DI is an estimate from cuts, not a balloon integral"})
    if ctx.obs_ref.get("physical_id_conflict"):
        out.append({"code": "PHYSICAL_ID_CONFLICT",
                    "text": "same physical id with different stored curves: solver versions differ"})
    resolved = ctx.obs_ref.get("resolved_from")
    if resolved:
        out.append({"code": "FOLDED_MIRROR",
                    "text": f"this key resolves to the representative; the requested key was "
                            f"{resolved!r}"})
    if ctx.row.get("has_response") is False:
        out.append({"code": "NO_RESPONSE",
                    "text": "no stored response.npz: only the stored metric curves and scalars"})
    return out


# --------------------------------------------------------------------------- hypotheses

def _is_hf(ctx: _Ctx, finding: dict) -> bool:
    """Top third of the goal band in octaves (rulebook section 6's own HF position)."""
    if not ctx.band_ok:
        return False
    band = finding.get("band_hz") or []
    f_hi = _fin(band[1]) if len(band) > 1 else None
    f_lo = _fin(band[0]) if len(band) else None
    if f_hi is None or f_lo is None:
        return False
    oct_span = math.log2(ctx.band_hi / ctx.band_lo)
    if oct_span <= 0.0:
        return False
    top_lo = ctx.band_lo * (ctx.band_hi / ctx.band_lo) ** TOP_THIRD
    return f_hi >= top_lo and f_lo <= ctx.band_hi


def _hypotheses(ctx: _Ctx, finding: dict) -> list:
    ids = list(mechanisms.mechanisms_for(finding))
    if ctx.obs_ref.get("tier") == "screen" and _is_hf(ctx, finding):
        ids.append("MECH_NUMERICAL_DISCRETIZATION")
    band = finding.get("band_hz") or []
    f_hi = _fin(band[1]) if len(band) > 1 else None
    if ctx.source_limit_lo is not None and f_hi is not None and f_hi >= ctx.source_limit_lo:
        ids.append("MECH_SOURCE_MODAL_LIMIT")
    ids.append("MECH_UNKNOWN")
    ordered, seen = [], set()
    for mid in sorted(set(ids)):                 # no likelihood ranking: applies>unknown>dnf,
        if mid not in seen:                      # inside a group by reviewed supports then id;
            seen.add(mid)                        # with no evidence yet this is plain id order
            ordered.append(mechanisms.hypothesis(mid))
    return ordered


# --------------------------------------------------------------------------- entry point

def diagnose(snap, root, obs_ref: dict, goal: dict, *, options: dict | None = None) -> dict:
    """Diagnose one pinned observation against one resolved goal (``di-diagnosis-v1``).

    ``obs_ref`` and ``goal`` are the parent's built DTOs (``contracts.make_observation_ref`` /
    ``make_goal_ref``). Never raises on missing data: typed statuses instead. ``options`` may
    carry ``max_gap_oct`` and ``width_basis`` overrides from the explicit goal; the values used
    are recorded in the report.
    """
    opts = _check_options(options)
    ctx = _Ctx(snap, root, obs_ref, goal, opts)
    checks: list = []
    findings: list = []
    if goal.get("status") == "unresolved":
        # An unresolvable goal is not an error: typed status, no rules can run (01 section 2).
        report = _report(ctx, checks, findings, caveats=_caveats(ctx, findings),
                         status="insufficient_evidence")
        return C.make_diagnosis(report)
    _rule_support(ctx, checks)
    _rule_cov(ctx, checks, findings)
    _rule_lobe(ctx, checks, findings)
    _rule_basis(ctx, checks, findings)
    _rule_di(ctx, checks, findings)
    _rule_load(ctx, checks, findings)
    _rule_ripple(ctx, checks, findings)
    _rule_size(ctx, checks, findings)
    for f in findings:
        f["hypotheses"] = _hypotheses(ctx, f)
    from . import evidence as E  # lazy: the union reads claim files and the literature index
    E.attach(findings, root=ctx.root, family=str(ctx.obs_ref.get("family") or ""),
             precedents=[])  # negative-experiment evidence arrives via the precedents endpoint
    caveats = _caveats(ctx, findings)
    status = _status(ctx, checks, findings)
    return C.make_diagnosis(_report(ctx, checks, findings, caveats, status))


def _status(ctx: _Ctx, checks: list, findings: list) -> str:
    ran = [c for c in checks if c.get("status") == "ran"]
    if not ran:
        return "insufficient_evidence"
    counted = [f for f in findings
               if f.get("status") in ("observed", "conflict")
               and f.get("code") not in _NOT_COUNTED_CODES]
    return "findings_present" if counted else "no_supported_findings"


def _report(ctx: _Ctx, checks: list, findings: list, caveats: list, status: str) -> dict:
    inputs = {
        "curves": {"grid": ctx.curve.get("grid"), "n_freqs": ctx.n_freqs,
                   "f_min": _fin(ctx.freqs[0]) if ctx.n_freqs else None,
                   "f_max": _fin(ctx.freqs[-1]) if ctx.n_freqs else None},
        "width_basis": ctx.basis_default, "width_basis_reason": ctx.basis_reason,
        "response_npz": {"used": False, "path": None},
        "max_gap_policy_oct": ctx.max_gap_oct,
        "source_radius": {"mm": ctx.radius_mm, "provenance": ctx.radius_prov,
                          "f_c_hz": _fin(ctx.fc_hz)},
    }
    counts = {"observed": 0, "not_observed": 0, "incomplete": 0, "unsupported": 0,
              "conflict": 0, "not_applicable": 0}
    for f in findings:
        counts[f["status"]] = counts.get(f["status"], 0) + 1
    summary = {"checks_possible": len(checks),
               "checks_run": sum(1 for c in checks if c.get("status") == "ran"),
               **counts}
    return {
        "schema": C.SCHEMAS["diagnosis"], "rulebook": C.RULEBOOK_VERSION, "id": "",
        "observation": ctx.obs_ref, "goal": ctx.goal, "inputs": inputs, "status": status,
        "checks": checks, "findings": findings, "caveats": caveats, "summary": summary,
    }
