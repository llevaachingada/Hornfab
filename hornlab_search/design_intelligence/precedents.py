"""Agent B: precedent retrieval and grading (01 section 4.5, 02 section 5).

Grades:

* **P1** ``controlled_arm`` -- a reviewed experiment manifest with a matched control. The
  manifest must name an explicit control identity (a key, a run + design hash, or a run whose
  single design is unambiguous); a label such as ``parent_id: E6_replay`` is NOT an identity
  and the manifest is refused, never guessed. Negative controls are kept as control-only
  manifests (``outcome.direction = "not_measured"``), never as a causal pair.
* **P2** ``quasi_controlled_pair`` -- two complete observations from the same run tier, same
  brief sha, grid id and ``conv_key``; the dominant knob moved >= 0.02 unit and every other
  knob <= 0.1 x that step (mined by ``index_build``, never on GET).
* **P3** ``observational_neighbor`` -- same family, ``conv_key`` and grid, nearest by
  z-scored shared-descriptor distance (distance reported; no fixed cut).
* **P4** ``cross_family_analogy`` -- different family, shared descriptors only; distance
  reported; the ``match_descriptors`` residual is optional and stays ``not_computed`` here.

Mirrors, fidelity pairs, response variants, search/warm-start descendants and study members
are never precedents. Negative and inconclusive pairs are always kept.

Outcome direction (02 section 5) is computed from stored curves only, on the finding's plane
and band, with the provisional floors widths 1.0 deg, DI 0.25 dB, loading deficit 0.02:
``toward_target`` if the mean distance to the corridor shrinks by more than the floor and no
bin gets worse by more than the floor; ``away_from_target`` if the reverse; ``mixed`` if both;
``inconclusive`` if the change is below the floor. Censored bins are lower bounds, so a pair
whose used bins are censored is ``inconclusive`` rather than read as a violation.
"""

from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path

from . import contracts as C

SCHEMA = C.SCHEMAS["precedents"]
SCHEMA_MANIFEST = "di-p1-manifest-v1"
FLOORS = {"width_deg": 1.0, "di_db": 0.25, "load": 0.02}
MAX_ITEMS = 60
MAX_NEIGHBOURS = 10
GRADE_ORDER = {"P1": 0, "P2": 1, "P3": 2, "P4": 3}
DIRECTION_ORDER = {"toward_target": 0, "away_from_target": 1, "mixed": 2, "inconclusive": 3,
                   "not_measured": 4}
INDEX_BUILD_COMMAND = ("python -m hornlab_search.design_intelligence build-index --gen {gen} "
                       "[--families A,B] [--workers 4]")


class ManifestRefused(ValueError):
    """A reviewed P1 manifest lacks an explicit control identity or arm roles."""

    def __init__(self, reason: str, detail: str = ""):
        self.reason = reason
        super().__init__(f"{reason}: {detail}" if detail else reason)


# =========================================================================== P1 adapters

def _fin(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _grid_id(freqs) -> str | None:
    try:
        from ..explorer.archive import grid_id
        return grid_id([float(f) for f in freqs])
    except Exception:  # noqa: BLE001 - a missing grid only means the field is unknown
        return None


def _manifest(kind: str, path: str | None, *, control, arms, family=None, tier=None,
              conv_key=None, grid=None, brief_sha=None, mesh_policy=None, solver_sha=None,
              experiment_id=None, negative=False, notes=None, setup=None) -> dict:
    return {"schema": SCHEMA_MANIFEST, "kind": kind, "path": path, "experiment_id":
            experiment_id or (Path(path).stem if path else kind),
            "family": family, "tier": tier, "conv_key": conv_key, "grid": grid,
            "brief_sha": brief_sha, "mesh_policy": mesh_policy, "solver_sha": solver_sha,
            "control": control, "arms": list(arms or []), "negative": bool(negative),
            "notes": list(notes or []), "setup": setup or {}}


def _ref(value) -> dict | None:
    """Normalise one control/arm reference; ``None`` when the manifest gives no identity."""
    if isinstance(value, str) and value:
        return {"key": value} if "/designs/" in value else {"run": value.replace("\\", "/")}
    if not isinstance(value, dict):
        return None
    out = {k: value.get(k) for k in ("key", "run", "design_hash") if value.get(k)}
    if out.get("run"):
        out["run"] = str(out["run"]).replace("\\", "/")
    return out or None


def adapt_hf16k_wp3(data: dict, *, path: str | None = None) -> dict:
    """HF16K WP3 seven-arm night: ``compare.json`` with a ``ctl`` run and arm runs."""
    runs = (data or {}).get("runs") if isinstance(data, dict) else None
    if not isinstance(runs, dict) or "ctl" not in runs:
        raise ManifestRefused("no_explicit_control", "compare.json has no 'ctl' run")
    control = _ref({"run": runs["ctl"].get("run")})
    if control is None:
        raise ManifestRefused("no_explicit_control", "ctl run has no run path")
    arms = []
    freqs = None
    for name, block in runs.items():
        if name == "ctl" or not isinstance(block, dict):
            continue
        run = _ref({"run": block.get("run")})
        if run is None:
            raise ManifestRefused("no_arm_identity", f"arm {name!r} has no run path")
        rows = block.get("rows") or []
        if freqs is None and rows:
            freqs = [r.get("f") for r in rows if isinstance(r, dict)]
        arms.append({"experiment_id": name, "role": "treatment", **run,
                     "setup": {"compare_rows": len(rows)}})
    if not arms:
        raise ManifestRefused("no_arms", "compare.json has no treatment arm")
    return _manifest("hf16k_wp3", path, control=control, arms=arms,
                     grid=_grid_id(freqs) if freqs else None, experiment_id="hf16k_wp3",
                     notes=["seven-arm night; compare.json control = ctl"])


def adapt_directional_ledger(data: dict, *, path: str | None = None) -> dict:
    """Directional campaign ledger: rows plus a reviewed ``control`` block (required)."""
    rows = (data or {}).get("rows") if isinstance(data, dict) else None
    if not isinstance(rows, list) or not rows:
        raise ManifestRefused("no_rows", "ledger has no rows")
    control = _ref((data or {}).get("control"))
    if control is None:
        raise ManifestRefused(
            "no_explicit_control",
            "the ledger records parent_id labels only (e.g. E6_replay), not a run/design identity; "
            "author a reviewed control block before P1")
    arms = []
    for r in rows:
        if not isinstance(r, dict) or not r.get("ok"):
            continue
        ref = _ref({"run": r.get("run"), "design_hash": r.get("design_hash")})
        if ref is None:
            continue
        arms.append({"experiment_id": str(r.get("config") or r.get("design_hash")),
                     "role": "treatment", **ref,
                     "setup": {"source": r.get("source"), "family": r.get("family"),
                               "implementation_sha256": r.get("implementation_sha256"),
                               "parent_id": r.get("parent_id")}})
    if not arms:
        raise ManifestRefused("no_arms", "ledger has no successful row with a run/design identity")
    return _manifest("directional_campaign_ledger", path, control=control, arms=arms,
                     notes=["ledger rows are one campaign; P1 requires the reviewed control block"])


def adapt_termination_overlay(data: dict, *, path: str | None = None) -> dict:
    """Termination-overlay controls (negative): control-only unless a solved arm is recorded."""
    data = data or {}
    control = _ref(data.get("control"))
    if control is None:
        hosts = data.get("hosts") if isinstance(data.get("hosts"), list) else None
        if hosts:
            raise ManifestRefused(
                "no_explicit_control",
                "geometry.json names host designs but no verify run; a reviewed control block is "
                "required (the overlay was held at the geometry gate, so there is no treatment pair)")
        raise ManifestRefused("no_explicit_control", "no control identity")
    arms = []
    for arm in data.get("arms") or []:
        ref = _ref(arm)
        if ref is None:
            continue
        arms.append({"experiment_id": str(arm.get("experiment_id") or "overlay"),
                     "role": str(arm.get("role") or "control_only"),
                     "solved": bool(arm.get("solved", False)), **ref,
                     "setup": arm.get("setup") or {}})
    return _manifest("termination_overlay", path, control=control, arms=arms, negative=True,
                     notes=["negative control: the axial overlay was held at the geometry gate"])


def adapt_cd_backbone(data: dict, *, path: str | None = None) -> dict:
    """CD backbone neutral controls: control design hash from ``neutral_parity.json``."""
    data = data or {}
    control = _ref(data.get("control"))
    if control is None:
        raise ManifestRefused("no_explicit_control",
                              "neutral_parity.json must name the saved control design")
    arms = []
    for arm in data.get("arms") or []:
        ref = _ref(arm)
        if ref is None:
            continue
        arms.append({"experiment_id": str(arm.get("experiment_id") or "bb_arm"),
                     "role": str(arm.get("role") or "treatment"), **ref,
                     "setup": arm.get("setup") or {}})
    return _manifest("cd_backbone", path, control=control, arms=arms,
                     notes=["neutral parity: the saved verify meshes are byte-identical controls"])


def adapt_ath_native_transfer(data: dict, *, path: str | None = None) -> dict:
    """ATH native-transfer negative example: invalid-mounting arm(s) against a valid control."""
    data = data or {}
    control = _ref(data.get("control"))
    if control is None:
        raise ManifestRefused(
            "no_explicit_control",
            "the invalid_mounting runs have no recorded valid-control pairing; author the control "
            "identity from the ATH reference table before P1")
    arms = []
    for arm in data.get("arms") or []:
        ref = _ref(arm)
        if ref is None:
            continue
        arms.append({"experiment_id": str(arm.get("experiment_id") or "ath_invalid"),
                     "role": "negative_example", "solved": False, **ref,
                     "setup": arm.get("setup") or {}})
    return _manifest("ath_native_transfer", path, control=control, arms=arms, negative=True,
                     notes=["negative example: capped infinite-baffle meshes are closed-cavity "
                            "results; never read as horn radiation"])


ADAPTERS = {
    "hf16k_wp3": adapt_hf16k_wp3,
    "directional_campaign_ledger": adapt_directional_ledger,
    "termination_overlay": adapt_termination_overlay,
    "cd_backbone": adapt_cd_backbone,
    "ath_native_transfer": adapt_ath_native_transfer,
}


# --------------------------------------------------------------------------- real-artifact loaders

def load_hf16k_wp3(path: str | Path) -> dict:
    p = Path(path)
    return adapt_hf16k_wp3(json.loads(p.read_text(encoding="utf-8")), path=p.as_posix())


def load_directional_ledger(path: str | Path, control: dict | None = None) -> dict:
    p = Path(path)
    rows = [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
    return adapt_directional_ledger({"rows": rows, "control": control}, path=p.as_posix())


def load_termination_overlay(path: str | Path, control: dict | None = None) -> dict:
    p = Path(path)
    geom = json.loads(p.read_text(encoding="utf-8"))
    hosts = [{"host": k, "design_hash": (v or {}).get("design")}
             for k, v in geom.items() if isinstance(v, dict)]
    return adapt_termination_overlay({"hosts": hosts, "control": control}, path=p.as_posix())


def load_cd_backbone(results_path: str | Path, parity_path: str | Path) -> dict:
    rp, pp = Path(results_path), Path(parity_path)
    parity = json.loads(pp.read_text(encoding="utf-8"))
    first = next((v for v in (parity or {}).values()
                  if isinstance(v, dict) and v.get("design_hash")), None)
    control = {"design_hash": first["design_hash"]} if first else None
    results = json.loads(rp.read_text(encoding="utf-8"))
    arms = []
    for fam, block in (results or {}).items():
        if not isinstance(block, dict):
            continue
        for name, arm in (block.get("runs") or {}).items():
            if name == "control" or not isinstance(arm, dict):
                continue
            arms.append({"experiment_id": f"{fam}:{name}", "role": "treatment",
                         "design_hash": arm.get("design_hash")})
    return adapt_cd_backbone({"control": control, "arms": [a for a in arms if a.get("design_hash")]},
                             path=f"{rp.as_posix()} + {pp.as_posix()}")


def load_ath_native_transfer(invalid_root: str | Path, control: dict | None = None) -> dict:
    base = Path(invalid_root)
    arms = []
    for run_json in sorted(base.glob("*/run.json")):
        run = run_json.parent
        designs = sorted((run / "designs").glob("*")) if (run / "designs").is_dir() else []
        if len(designs) != 1:
            continue
        arms.append({"experiment_id": run.name, "role": "negative_example", "solved": False,
                     "run": run.as_posix(), "design_hash": designs[0].name})
    return adapt_ath_native_transfer({"control": control, "arms": arms},
                                     path=base.as_posix())


def discover_manifests(root: Path) -> list[dict]:
    """Load the five 02-section-5 seed artifacts when present; refusals are kept typed."""
    root = Path(root)
    out = []
    candidates = [
        ("hf16k_wp3", lambda: load_hf16k_wp3(
            root / "docs/evidence/hf16k_wp3_v4_2026-12-01/compare.json")),
        ("directional_campaign_ledger", lambda: load_directional_ledger(
            root / "docs/evidence/directional_campaign_2026-11-30/ledger.jsonl")),
        ("termination_overlay", lambda: load_termination_overlay(
            root / "docs/evidence/termination_overlay_2026-11-20/geometry.json")),
        ("cd_backbone", lambda: load_cd_backbone(
            root / "docs/evidence/cd_backbone_2026-11-25/results.json",
            root / "docs/evidence/cd_backbone_2026-11-25/neutral_parity.json")),
        ("ath_native_transfer", lambda: load_ath_native_transfer(
            root / "reference/ath_benchmark_2026-11-30/replication_2026-12-01/acoustic/invalid_mounting")),
    ]
    for kind, fn in candidates:
        try:
            out.append(fn())
        except FileNotFoundError:
            out.append({"schema": SCHEMA_MANIFEST, "kind": kind, "status": "absent",
                        "reason": "artifact not present in this checkout"})
        except ManifestRefused as exc:
            out.append({"schema": SCHEMA_MANIFEST, "kind": kind, "status": "refused",
                        "reason": exc.reason, "detail": str(exc)})
        except Exception as exc:  # noqa: BLE001 - one artifact must not abort the build
            out.append({"schema": SCHEMA_MANIFEST, "kind": kind, "status": "error",
                        "reason": f"{type(exc).__name__}: {str(exc)[:240]}"})
    return out


# --------------------------------------------------------------------------- P1 resolution

def _resolve_ref(snap, ref: dict | None) -> tuple[str | None, str]:
    """(snapshot key, reason). A run with one design resolves; ambiguity is a reason.

    A folded mirror resolves to its representative (D-04): it is never a separate sample.
    """
    key, why = _resolve_ref_raw(snap, ref)
    if key is None:
        return None, why
    seen = set()
    while key in snap.by_key and key not in seen:
        seen.add(key)
        rep = snap.obs[snap.by_key[key]].get("dup_of")
        if not rep or rep not in snap.by_key:
            break
        key = rep
    return key, ""


def _resolve_ref_raw(snap, ref: dict | None) -> tuple[str | None, str]:
    if not ref:
        return None, "no identity"
    key = ref.get("key")
    if key:
        return (key, "") if key in snap.by_key else (None, f"key {key!r} is not in this generation")
    run = ref.get("run")
    run = str(run).replace("\\", "/") if run else run
    h = ref.get("design_hash")
    if run and h:
        for o in snap.obs:
            if str(o.get("run") or "").replace("\\", "/") == run and o.get("design_hash") == h:
                return o["key"], ""
        return None, f"run {run!r} has no design {h}"
    if run:
        hits = [o["key"] for o in snap.obs if str(o.get("run") or "").replace("\\", "/") == run]
        if len(hits) == 1:
            return hits[0], ""
        return None, (f"run {run!r} has {len(hits)} observations; a design hash is required"
                      if hits else f"run {run!r} is not in this generation")
    if h:
        hits = [o["key"] for o in snap.obs if o.get("design_hash") == h]
        if len(hits) == 1:
            return hits[0], ""
        return None, f"design {h} has {len(hits)} observations"
    return None, "no identity"


def _p1_entries(snap, manifest: dict) -> tuple[list[dict], list[dict]]:
    """(entries, excluded) for one manifest; no pair without a control and an arm role."""
    excluded: list[dict] = []
    if manifest.get("status") in ("absent", "refused", "error"):
        return [], [{"reason": f"P1 manifest {manifest.get('kind')}: {manifest.get('reason')}",
                     "n": 1}]
    control = manifest.get("control")
    control_key, why = _resolve_ref(snap, control)
    if control_key is None:
        return [], [{"reason": f"P1 control unresolved: {why}", "n": 1}]
    entries = []
    for arm in manifest.get("arms") or []:
        if str(arm.get("role")) == "control" or arm.get("solved") is False:
            continue
        arm_key, why = _resolve_ref(snap, arm)
        if arm_key is None:
            excluded.append({"reason": f"P1 arm unresolved: {why}", "n": 1})
            continue
        if arm_key == control_key:
            excluded.append({"reason": "P1 arm resolves to the control (mirror or same design)",
                             "n": 1})
            continue
        # The current adapters resolve identities, but none supplies a verified review and
        # matched source, mounting, mesh policy, grid and brief for each pair. Identity and
        # shared manifest labels do not establish a controlled experiment. Retain the candidate
        # identities in the refusal until a reviewed evidence contract exists.
        excluded.append({"reason": "P1 reviewed matched-control evidence unavailable",
                         "reference": control_key, "changed": arm_key, "n": 1})
    return entries, excluded


# --------------------------------------------------------------------------- outcome

def _metric_of(finding: dict) -> tuple[str | None, str | None, str | None, str | None]:
    """(metric, plane, width_basis, reason) for a finding code (never guessed)."""
    code = str((finding or {}).get("code") or "")
    plane = (finding or {}).get("plane")
    method = (finding or {}).get("method") or {}
    basis = method.get("width_basis")
    if code.startswith("COV_"):
        return "width", plane, basis or "legacy", None
    if code.startswith("DI_"):
        return "di", plane, basis, None
    if code.startswith("LOAD_"):
        return "load", plane, basis, None
    return None, plane, basis, (
        f"finding code {code!r} has no resolution floor in 02 section 5 (detached-lobe level, "
        "method notes, ripple and size are not causal pair targets)")


def _curve_of(snap, key: str) -> dict | None:
    i = snap.by_key.get(key)
    return None if i is None else snap.curve(i)


def _curve_values(curve: dict, metric: str, plane: str | None, basis: str | None):
    if curve is None:
        return None, None
    freq = curve.get("freqs_hz")
    if metric == "width":
        name = (f"main_lobe_{plane}_deg" if basis == "main_lobe" else f"bw_{plane}_deg")
        vals = curve.get(name)
        cens = curve.get(f"main_lobe_{plane}_censored") if basis == "main_lobe" else None
        return (freq, vals), cens
    if metric == "di":
        return (freq, curve.get("di_db")), None
    if metric == "load":
        return (freq, curve.get("re_z_throat")), None
    return None, None


def _nearest_index(freqs, f: float) -> int | None:
    if not freqs:
        return None
    best, bd = None, None
    for i, g in enumerate(freqs):
        if g is None:
            continue
        d = abs(float(g) - float(f))
        if bd is None or d < bd:
            best, bd = i, d
    if best is None:
        return None
    return best if bd is not None and bd <= max(1e-6, 1e-6 * abs(float(f))) else None


def pair_outcome(snap, reference: str, changed: str, finding: dict) -> dict:
    """02 section 5 outcome on the finding's plane and band, from stored curves only."""
    metric, plane, basis, why = _metric_of(finding)
    band = list((finding or {}).get("band_hz") or [None, None])
    out = {"plane": plane, "band_hz": band, "metric": None, "unit": None,
           "delta_by_bin": [], "delta_mean": None, "direction": "not_measured",
           "margin_basis": "noise floor unknown; direction only"}
    if metric is None:
        out["reason"] = why
        return out
    out["metric"] = (f"main_lobe_{plane}_deg" if metric == "width" and basis == "main_lobe"
                     else (f"bw_{plane}_deg" if metric == "width" else
                           ("di_db" if metric == "di" else "re_z_throat")))
    out["unit"] = "deg" if metric == "width" else ("dB" if metric == "di" else None)
    rc, cc = _curve_of(snap, reference), _curve_of(snap, changed)
    if rc is None or cc is None:
        out["reason"] = "an observation is not in this generation"
        return out
    (rf, rv), rcens = _curve_values(rc, metric, plane, basis)
    (cf, cv), ccens = _curve_values(cc, metric, plane, basis)
    if rv is None or cv is None:
        out["reason"] = f"no {out['metric']} array stored"
        return out
    bins = [b for b in ((finding or {}).get("bins") or []) if isinstance(b, dict) and b.get("f_hz") is not None]
    if not bins:
        out["reason"] = "finding has no per-bin frequencies"
        return out
    floor = FLOORS["width_deg" if metric == "width" else ("di_db" if metric == "di" else "load")]
    deltas, dref, dchg, censored = [], [], [], 0
    for b in bins:
        ri, ci = _nearest_index(rf, b["f_hz"]), _nearest_index(cf, b["f_hz"])
        if ri is None or ci is None:
            out["reason"] = "the pair does not share the finding's frequency grid"
            return out
        rval, cval = rv[ri], cv[ci]
        if rval is None or cval is None:
            out["reason"] = "a stored bin is missing"
            return out
        lo, hi = b.get("lo"), b.get("hi")
        if metric == "width":
            if rcens and rcens[ri] == 1 or ccens and ccens[ci] == 1:
                censored += 1
                continue
            if lo is None or hi is None:
                out["reason"] = "the finding bin has no corridor edges"
                return out
            dref.append(max(float(lo) - float(rval), 0.0, float(rval) - float(hi)))
            dchg.append(max(float(lo) - float(cval), 0.0, float(cval) - float(hi)))
        elif metric == "di":
            if lo is None or hi is None:
                out["reason"] = "no DI target tolerance in the finding bin"
                return out
            dref.append(max(float(lo) - float(rval), 0.0, float(rval) - float(hi)))
            dchg.append(max(float(lo) - float(cval), 0.0, float(cval) - float(hi)))
        else:
            if lo is None:
                out["reason"] = "no loading threshold in the finding bin"
                return out
            dref.append(max(float(lo) - float(rval), 0.0))
            dchg.append(max(float(lo) - float(cval), 0.0))
        deltas.append(round(float(cval) - float(rval), 9))
    if not deltas:
        if censored:
            out["direction"] = "inconclusive"
            out["reason"] = "all compared bins are censored (lower bounds)"
        else:
            out["reason"] = "no usable bins"
        return out
    out["delta_by_bin"] = deltas
    out["delta_mean"] = round(sum(deltas) / len(deltas), 9)
    if censored:
        out["direction"] = "inconclusive"
        out["reason"] = f"{censored} censored bin(s) excluded from the comparison"
        return out
    mref, mchg = sum(dref) / len(dref), sum(dchg) / len(dchg)
    worse = any(c - r > floor for r, c in zip(dref, dchg))
    better = any(r - c > floor for r, c in zip(dref, dchg))
    if mchg < mref - floor and not worse:
        out["direction"] = "toward_target"
    elif mchg > mref + floor and not better:
        out["direction"] = "away_from_target"
    elif better and worse:
        out["direction"] = "mixed"
    else:
        out["direction"] = "inconclusive"
    out["mean_distance"] = {"reference": round(mref, 9), "changed": round(mchg, 9)}
    out["floor"] = floor
    return out


# --------------------------------------------------------------------------- retrieval

def _row_brief(snap, key: str) -> dict:
    i = snap.by_key.get(key)
    return {} if i is None else snap.obs[i]


def _compat_problem(compat: dict) -> str | None:
    for field in ("family", "conv_key", "grid", "tier", "brief_sha"):
        if compat.get(field) is False:
            return f"{field} mismatch"
    return None


def _precedent_item(*, relationship, grade, reference, changed, snap, finding, edit=None,
                    similarity=None, source=None, conflicts=None) -> dict:
    def side(key):
        row = _row_brief(snap, key)
        return {"key": key, "design_hash": row.get("design_hash"), "tier": row.get("tier"),
                "run": row.get("run")}
    a, b = _row_brief(snap, reference), _row_brief(snap, changed)
    def equal_or_unknown(left, right):
        return left == right if left not in (None, "") and right not in (None, "") else "unknown"
    compatibility = {
        "family": equal_or_unknown(a.get("family"), b.get("family")),
        "conv_key": equal_or_unknown((a.get("features") or {}).get("conv_key"),
                                     (b.get("features") or {}).get("conv_key")),
        "grid": equal_or_unknown(a.get("grid"), b.get("grid")),
        "tier": equal_or_unknown(a.get("tier"), b.get("tier")),
        "brief_sha": equal_or_unknown(a.get("brief_sha"), b.get("brief_sha")),
        "mesh_policy": "unknown", "solver_sha": "unknown",
    }
    item = {
        "id": "", "relationship": relationship, "grade": grade,
        "parent": side(reference), "child": side(changed),
        "compatibility": compatibility,
        "outcome": pair_outcome(snap, reference, changed, finding),
        "source": source or {"kind": "companion_index", "manifest": None},
        "conflicts": list(conflicts or []),
    }
    if edit is not None:
        item["edit"] = edit
    if similarity is not None:
        item["similarity"] = similarity
    return C.make_precedent_item(item)


def _index_ok(index) -> bool:
    return index is not None and getattr(index, "edges", None) is not None


def precedents_for(snap, root, obs_ref: dict, *, finding: dict, operator_id: str | None,
                   index, _p4_candidates=None) -> dict:
    """The ``di-precedents-v1`` DTO for one finding (and optional operator)."""
    key = str((obs_ref or {}).get("key") or "")
    if key not in snap.by_key:
        raise C.DIError("unknown_key", f"no observation {key!r} in generation {snap.generation}")
    row = snap.obs[snap.by_key[key]]
    if not _index_ok(index):
        return C.make_precedents({
            "schema": SCHEMA,
            "for": {"key": key, "investigation": operator_id},
            "index": {"status": "missing",
                      "build_command": INDEX_BUILD_COMMAND.format(gen=snap.generation)},
            "items": [], "excluded": [{"reason": "companion index missing (P1-P3 need the "
                                                 "scoped index)", "n": 1}],
            "counts": {"positive": 0, "negative": 0, "mixed": 0, "inconclusive": 0},
        })
    excluded = Counter()
    items: list[dict] = []

    # P1 controlled arms
    for _ent in getattr(index, "p1", None) or []:
        # Older indexes may contain candidates admitted before review/matching was checked.
        # Never promote them on the request path, even before the index is rebuilt.
        excluded["P1 reviewed matched-control evidence unavailable"] += 1

    # P2 quasi-controlled pairs
    for ent in getattr(index, "p2", None) or []:
        if operator_id and ent.get("operator") != operator_id:
            excluded["P2 pair isolates a different operator"] += 1
            continue
        prob = _compat_problem(ent.get("compatibility") or {})
        if prob:
            excluded[f"P2 {prob}"] += 1
            continue
        if ent.get("family") and row.get("family") and ent["family"] != row.get("family"):
            excluded["P2 pair is from another family"] += 1
            continue
        row_conv = (row.get("features") or {}).get("conv_key")
        if ent.get("conv_key") and row_conv and ent["conv_key"] != row_conv:
            excluded["P2 pair is from another impedance convention"] += 1
            continue
        items.append(_precedent_item(
            relationship="quasi_controlled_pair", grade="P2",
            reference=ent["reference"], changed=ent["changed"], snap=snap, finding=finding,
            edit={"operator": ent.get("operator"), "delta": ent.get("delta") or {},
                  "dominance": ent.get("dominance"), "realized": {"status": "not_computed"}},
            source={"kind": "optimizer_samples", "manifest": None}))

    # P3 observational neighbours (already same family/conv/grid, computed at build)
    neighbours = (getattr(index, "p3", None) or {}).get(key) or {}
    for nkey, dist in sorted(neighbours.items(), key=lambda kv: (kv[1], kv[0]))[:MAX_NEIGHBOURS]:
        if nkey not in snap.by_key:
            excluded["P3 neighbour not in this generation"] += 1
            continue
        items.append(_precedent_item(
            relationship="observational_neighbor", grade="P3",
            reference=key, changed=nkey, snap=snap, finding=finding,
            similarity={"descriptor_distance": dist, "scale": "shared-descriptor z-units"},
            source={"kind": "companion_index", "manifest": None}))

    # P4 cross-family analogies (computed on demand from the scoped descriptors)
    p4 = _p4_items(snap, index, key, finding, candidates=_p4_candidates)
    items.extend(p4["items"])
    excluded.update(p4["excluded"])

    # deterministic order: grade, direction, reference/changed key
    items.sort(key=lambda it: (GRADE_ORDER.get(it["grade"], 9),
                               DIRECTION_ORDER.get((it.get("outcome") or {}).get("direction"), 9),
                               it["parent"]["key"], it["child"]["key"]))
    if len(items) > MAX_ITEMS * 4:
        # Never drop negative/inconclusive evidence silently: keep the first ordered set and
        # report the truncation explicitly (the GUI can request one investigation at a time).
        dropped = items[MAX_ITEMS * 4:]
        items = items[:MAX_ITEMS * 4]
        excluded[f"display cap ({MAX_ITEMS * 4}); ordered by grade then direction"] += len(dropped)
    counts = Counter((it.get("outcome") or {}).get("direction") for it in items)
    return C.make_precedents({
        "schema": SCHEMA,
        "for": {"key": key, "investigation": operator_id},
        "index": {"status": "ok", "generation": getattr(index, "generation", snap.generation),
                  "manifest_digest": (getattr(index, "manifest", None) or {}).get("manifest_digest")},
        "items": items,
        "excluded": [{"reason": r, "n": n} for r, n in sorted(excluded.items()) if n],
        "counts": {"positive": int(counts.get("toward_target", 0)),
                   "negative": int(counts.get("away_from_target", 0)),
                   "mixed": int(counts.get("mixed", 0)),
                   "inconclusive": int(counts.get("inconclusive", 0)),
                   "not_measured": int(counts.get("not_measured", 0))},
    })


def _rank_p4_candidates(snap, index, key: str):
    """Rank shared descriptors once per observation within a request, independent of finding."""
    desc = (getattr(index, "descriptors", None) or {}).get(key)
    if not desc or desc.get("status") != "ok":
        return (), {"P4: no descriptors for this horn": 1}
    row = snap.obs[snap.by_key[key]]
    family = row.get("family")
    scored = []
    for other_key, other in (getattr(index, "descriptors", None) or {}).items():
        if other_key == key or not other or other.get("status") != "ok":
            continue
        orow = _row_brief(snap, other_key)
        if not family or not orow.get("family") or orow.get("family") == family:
            continue
        dist = _descriptor_distance(desc, other, index)
        if dist is None:
            continue
        scored.append((dist, other_key))
    scored.sort()
    return tuple(scored[:MAX_NEIGHBOURS]), {}


def _p4_items(snap, index, key: str, finding: dict, *, candidates=None) -> dict:
    """Render finding-specific analogies from a request-local ranking (never causal)."""
    ranked, excluded = _rank_p4_candidates(snap, index, key) if candidates is None else candidates
    out = {"items": [], "excluded": Counter(excluded)}
    for dist, other_key in ranked:
        out["items"].append(_precedent_item(
            relationship="cross_family_analogy", grade="P4",
            reference=key, changed=other_key, snap=snap, finding=finding,
            similarity={"descriptor_distance": round(float(dist), 9),
                        "scale": "shared-descriptor z-units (per-family cohort)",
                        "translation_residual": {"status": "not_computed"}},
            source={"kind": "companion_index", "manifest": None}))
    return out


def _descriptor_distance(a: dict, b: dict, index) -> float | None:
    cohorts = getattr(index, "cohorts", None) or {}
    keys = [k for k in ((a.get("shared") or {})) if k in ((b.get("shared") or {}))]
    if not keys:
        return None
    total = 0.0
    n = 0
    for k in keys:
        va, vb = _fin(a["shared"].get(k)), _fin(b["shared"].get(k))
        if va is None or vb is None:
            continue
        sa = (cohorts.get(a.get("family")) or {}).get(k) or {}
        sb = (cohorts.get(b.get("family")) or {}).get(k) or {}
        sa_sd, sb_sd = _fin(sa.get("std")), _fin(sb.get("std"))
        sa_mu, sb_mu = _fin(sa.get("mean")), _fin(sb.get("mean"))
        if None in (sa_sd, sb_sd, sa_mu, sb_mu) or sa_sd <= 0 or sb_sd <= 0:
            continue
        total += ((va - sa_mu) / sa_sd - (vb - sb_mu) / sb_sd) ** 2
        n += 1
    return math.sqrt(total) if n else None


def summary_for(snap, root, obs_ref: dict, *, finding: dict, operator_id: str, index,
                _p4_candidates=None) -> dict:
    """Compact precedent counts used inside one investigation."""
    dto = precedents_for(snap, root, obs_ref, finding=finding, operator_id=operator_id,
                         index=index, _p4_candidates=_p4_candidates)
    by_grade = {g: 0 for g in ("P1", "P2", "P3", "P4")}
    by_dir = {d: 0 for d in ("toward_target", "away_from_target", "mixed", "inconclusive",
                             "not_measured")}
    for item in dto.get("items") or []:
        by_grade[item["grade"]] = by_grade.get(item["grade"], 0) + 1
        direction = (item.get("outcome") or {}).get("direction")
        by_dir[direction] = by_dir.get(direction, 0) + 1
    return {"n": len(dto.get("items") or []), "by_grade": by_grade, "by_direction": by_dir,
            "index": dto.get("index")}


__all__ = ["SCHEMA", "SCHEMA_MANIFEST", "FLOORS", "MAX_ITEMS", "MAX_NEIGHBOURS",
           "ManifestRefused", "ADAPTERS", "adapt_hf16k_wp3", "adapt_directional_ledger",
           "adapt_termination_overlay", "adapt_cd_backbone", "adapt_ath_native_transfer",
           "load_hf16k_wp3", "load_directional_ledger", "load_termination_overlay",
           "load_cd_backbone", "load_ath_native_transfer", "discover_manifests",
           "pair_outcome", "precedents_for", "summary_for"]
