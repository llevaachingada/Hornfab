"""CPU-only replay of the additive V12-A research diagnostics.

Reads a JSON manifest of run directories (no score-based selection), discovers every
``designs/*/response.npz`` under them, groups occurrences by design hash + balloon grid,
and writes ``readout.json`` + ``readout.md``.  Nothing is written to ``runs/`` and no
network, solver, queue or existing module is touched.

The readout is explicitly research-only: ``winner`` and ``ranking`` are null and the
composite weights are provisional.  It reports per-term support, values, correlations
with recorded V11 J / F / W1 (and clearly-labelled derived fallbacks), top-10 overlap,
rank reversals, leave-one-term-out behaviour, and (with ``--grid-sensitivity``) the
45x91 -> every-other-sample decimation deltas for A2/A4/DI (near, not exact, 23x45).

Usage:
    PY tools\\analysis\\v12_diagnostic_replay.py --manifest runs.json --out out/v12
    PY tools\\analysis\\v12_diagnostic_replay.py --manifest runs.json --out out/v12 \
        --grid-sensitivity --top 10

Manifest forms:
    ["runs/2026...", "..."]
    {"runs": ["runs/2026...", {"path": "runs/2026...", "label": "neck"}]}
Relative paths are resolved against the manifest's directory first, then the repo root.
``--out`` is a path prefix: a directory gets ``readout.json``/``readout.md`` inside it;
a prefix with a suffix gets ``<prefix>.readout.json``/``<prefix>.readout.md``.
"""
from __future__ import annotations

import argparse
import json
import hashlib
import math
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from hornlab_search.metrics import home_measurement as hm  # noqa: E402
from hornlab_search.metrics import v12_diagnostics as v12  # noqa: E402
from hornlab_search.solve.cache import load_response  # noqa: E402

TOOL = "v12_diagnostic_replay"
SCHEMA = "v12_diagnostic_replay.v1"
TERMS = v12.TERM_ORDER
METRICS = ("V12", "V11", "F", "W1")
LABELS = {
    "research_only": True,
    "winner": None,
    "ranking": None,
    "weights": "provisional",
    "grid_sensitivity": "resolution_sensitivity_not_a_ranking",
    "cohort_unit": "design_hash + response_content_sha256",
    "a3_dossier_exact": False,
}


class ManifestRefusal(ValueError):
    """The manifest is missing, added to, changed, or count-inconsistent."""


# --------------------------------------------------------------------------- io


def _read_json(path: Path):
    """Read JSON, tolerating a UTF-8 BOM (utf-8-sig)."""
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise ManifestRefusal(f"cannot read JSON {path}: {exc}") from exc


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha256_ok(value: str) -> bool:
    s = str(value).strip().lower()
    return len(s) == 64 and all(c in "0123456789abcdef" for c in s)


def _resolve_run_entries(manifest_path: Path, data) -> list[dict]:
    if isinstance(data, dict) and "runs" in data:
        entries = data["runs"]
    elif isinstance(data, list):
        entries = data
    else:
        raise ManifestRefusal(
            "manifest must be a run-dir list, {'runs': [...]}, or a frozen "
            "{'responses': [...], 'expected_count': N}")
    out = []
    for entry in entries:
        if isinstance(entry, str):
            raw, label = entry, None
        elif isinstance(entry, dict) and "path" in entry:
            raw, label = str(entry["path"]), entry.get("label")
        else:
            raise ManifestRefusal(f"unsupported run-dir manifest entry {entry!r}")
        p = Path(raw)
        if not p.is_absolute():
            candidate = manifest_path.parent / p
            if not candidate.exists():
                candidate = REPO / p
            p = candidate
        if not p.is_dir():
            raise ManifestRefusal(f"run directory does not exist: {p}")
        out.append({"path": str(p.resolve()), "label": str(label) if label else p.name})
    return out


def verify_frozen_manifest(manifest_path: Path) -> dict:
    """Verify a frozen response manifest: count, exact paths, SHA-256 and additions.

    Required shape::

        {"responses": [{"path": "...", "sha256": "..."}], "expected_count": N}

    If ``source_runs`` is present (written by :func:`freeze_run_manifest`), the run
    directories are re-scanned and any added response is refused as well.
    """
    data = _read_json(manifest_path)
    if not isinstance(data, dict) or "responses" not in data:
        raise ManifestRefusal("not a frozen response manifest (missing 'responses')")
    if "runs" in data:
        raise ManifestRefusal("manifest mixes 'responses' and 'runs'")
    responses = data["responses"]
    if not isinstance(responses, list):
        raise ManifestRefusal("'responses' must be a list")
    expected = data.get("expected_count")
    if not isinstance(expected, int) or isinstance(expected, bool) or expected < 0:
        raise ManifestRefusal("manifest needs a non-negative integer 'expected_count'")
    if len(responses) != expected:
        raise ManifestRefusal(
            f"expected_count={expected} but manifest lists {len(responses)} responses")
    seen: set[str] = set()
    out = []
    for i, entry in enumerate(responses):
        if not isinstance(entry, dict) or "path" not in entry or "sha256" not in entry:
            raise ManifestRefusal(f"responses[{i}] needs path and sha256")
        path = Path(str(entry["path"]))
        if not path.is_absolute():
            path = (manifest_path.parent / path).resolve()
        path = path.resolve()
        key = str(path)
        if key in seen:
            raise ManifestRefusal(f"duplicate response path in manifest: {path}")
        seen.add(key)
        sha = str(entry["sha256"]).strip().lower()
        if not _sha256_ok(sha):
            raise ManifestRefusal(f"responses[{i}] has an invalid sha256")
        if not path.is_file():
            raise ManifestRefusal(f"missing response: {path}")
        actual = _file_sha256(path)
        if actual != sha:
            raise ManifestRefusal(
                f"changed response: {path} (manifest {sha[:12]}..., file {actual[:12]}...)")
        out.append({"path": key, "sha256": sha,
                    "run_label": entry.get("run_label"),
                    "run_dir": entry.get("run_dir"),
                    "design_hash": entry.get("design_hash")})
    source_runs = data.get("source_runs") or []
    if source_runs:
        discovered: set[str] = set()
        for run in source_runs:
            run_path = Path(str(run))
            if not run_path.is_absolute():
                run_path = (manifest_path.parent / run_path).resolve()
            if not run_path.is_dir():
                raise ManifestRefusal(f"frozen source run is missing: {run_path}")
            discovered |= {str(p.resolve())
                           for p in sorted(run_path.glob("designs/*/response.npz"))}
        added = discovered - seen
        missing = seen - discovered
        if added:
            raise ManifestRefusal(
                f"added response(s) not in frozen manifest: {sorted(added)[:3]}")
        if missing:
            raise ManifestRefusal(
                f"listed response(s) no longer under the source runs: {sorted(missing)[:3]}")
    return {
        "kind": "responses",
        "frozen": True,
        "verified": True,
        "expected_count": expected,
        "responses": out,
        "source_runs": [str(x) for x in source_runs],
        "schema": data.get("schema"),
        "frozen_utc": data.get("frozen_utc"),
    }


def freeze_run_manifest(manifest_path: Path) -> dict:
    """Freeze a run-dir manifest into exact response paths + file SHA-256 + count."""
    data = _read_json(manifest_path)
    if isinstance(data, dict) and "responses" in data:
        verified = verify_frozen_manifest(manifest_path)
        return {
            "schema": "v12_frozen_manifest.v1",
            "source_manifest": str(manifest_path.resolve()),
            "frozen_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source_runs": verified["source_runs"],
            "expected_count": verified["expected_count"],
            "responses": verified["responses"],
        }
    runs = _resolve_run_entries(manifest_path, data)
    responses = []
    for run in runs:
        run_path = Path(run["path"])
        found = sorted(run_path.glob("designs/*/response.npz"))
        if not found:
            raise ManifestRefusal(f"no designs/*/response.npz under {run_path}")
        for path in found:
            responses.append({
                "path": str(path.resolve()),
                "sha256": _file_sha256(path),
                "run_label": run["label"],
                "run_dir": run["path"],
                "design_hash": path.parent.name,
            })
    return {
        "schema": "v12_frozen_manifest.v1",
        "source_manifest": str(manifest_path.resolve()),
        "frozen_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_runs": [r["path"] for r in runs],
        "expected_count": len(responses),
        "responses": responses,
    }


def _resolve_manifest(manifest_path: Path) -> dict:
    data = _read_json(manifest_path)
    if isinstance(data, dict) and "responses" in data:
        verified = verify_frozen_manifest(manifest_path)
        return {
            "path": str(manifest_path.resolve()),
            "kind": "responses",
            "frozen": True,
            "verified": True,
            "expected_count": verified["expected_count"],
            "responses": verified["responses"],
            "runs": [],
            "warnings": [],
            "schema": verified.get("schema"),
            "frozen_utc": verified.get("frozen_utc"),
        }
    runs = _resolve_run_entries(manifest_path, data)
    return {
        "path": str(manifest_path.resolve()),
        "kind": "run_dirs",
        "frozen": False,
        "verified": False,
        "expected_count": None,
        "responses": [],
        "runs": runs,
        "warnings": ["NOT FROZEN: run-dir manifest is for exploration only"],
        "schema": None,
        "frozen_utc": None,
    }


def _out_paths(out_arg: str, json_name: str, md_name: str | None = None) -> tuple[Path, Path | None]:
    out = Path(out_arg)
    if out.exists() and out.is_dir():
        out_dir = out
        json_path = out_dir / json_name
        md_path = out_dir / md_name if md_name else None
    elif out.suffix:
        out_dir = out.parent
        json_path = out_dir / f"{out.name}.{json_name}"
        md_path = out_dir / f"{out.name}.{md_name}" if md_name else None
    else:
        out_dir = out
        json_path = out_dir / json_name
        md_path = out_dir / md_name if md_name else None
    out_dir.mkdir(parents=True, exist_ok=True)
    return json_path, md_path


def _write_frozen_manifest(out_arg: str, frozen: dict) -> Path:
    path, _ = _out_paths(out_arg, "frozen_manifest.json")
    path.write_text(json.dumps(frozen, indent=2, sort_keys=False) + "\n",
                    encoding="utf-8")
    return path


def _write_outputs(out_arg: str, payload: dict, markdown: str) -> tuple[Path, Path]:
    out = Path(out_arg)
    if out.exists() and out.is_dir():
        out_dir = out
        json_path = out_dir / "readout.json"
        md_path = out_dir / "readout.md"
    elif out.suffix:
        out_dir = out.parent
        json_path = out_dir / f"{out.name}.readout.json"
        md_path = out_dir / f"{out.name}.readout.md"
    else:
        out_dir = out
        json_path = out_dir / "readout.json"
        md_path = out_dir / "readout.md"
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n",
                         encoding="utf-8")
    md_path.write_text(markdown, encoding="utf-8")
    return json_path, md_path


# --------------------------------------------------------------------------- recorded values


def _finite(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _first_finite(*values):
    for value in values:
        v = _finite(value)
        if v is not None:
            return v
    return None


def _recorded_values(resp, response_path: Path) -> dict:
    """Recorded J/F/W1 from the design's status.json, with labelled derived fallbacks."""
    status_path = response_path.parent / "status.json"
    status = {}
    if status_path.is_file():
        try:
            status = json.loads(status_path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            status = {}
    terms = status.get("terms") or {}
    if not isinstance(terms, dict):
        terms = {}

    j = _first_finite(status.get("objective"), terms.get("total"),
                      terms.get("J_acoustic"))
    j_source = (
        "status.json:objective" if _finite(status.get("objective")) is not None else
        "status.json:terms.total" if _finite(terms.get("total")) is not None else
        "status.json:terms.J_acoustic" if _finite(terms.get("J_acoustic")) is not None else
        "unavailable"
    )
    f = _finite(terms.get("fit_raw"))
    f_source = "status.json:terms.fit_raw" if f is not None else "unavailable"
    w1 = _finite(terms.get("w1_worst_rms_deg"))
    w1_source = "status.json:terms.w1_worst_rms_deg" if w1 is not None else "unavailable"

    derived: dict = {}
    if f is None:
        try:
            from hornlab_search.search.home_fitness import home_w1_fitness
            size_penalty = _finite(terms.get("size_penalty")) or 0.0
            _fit, fit_terms = home_w1_fitness(resp, size_penalty=size_penalty)
            f = _finite(fit_terms.get("fit_raw"))
            if f is not None:
                f_source = "derived_home_w1_v1"
                derived["home_w1_fit"] = fit_terms
                derived["home_w1_size_penalty"] = size_penalty
        except Exception as exc:  # noqa: BLE001 - a typed gap, never a silent number
            derived["home_w1_error"] = str(exc)
    if w1 is None:
        try:
            m = hm.measure_home(
                h_freqs_hz=resp.freqs_hz, h_angles_deg=resp.h_angles_deg,
                h_spl_db=resp.spl_h_db, v_freqs_hz=resp.freqs_hz,
                v_angles_deg=resp.v_angles_deg, v_spl_db=resp.spl_v_db,
                policy=hm.HOME_POLICY_V1,
            )
            key = hm.measurement_order_key(m)
            w1 = _finite(key.worst_plane_rms_deg)
            if w1 is not None:
                w1_source = "derived_measure_home_worst_plane_rms"
                derived["home_measurement"] = {
                    "status": m.status,
                    "h_rms_deg": _finite(m.h.rms.value),
                    "v_rms_deg": _finite(m.v.rms.value),
                    "w1_sym_rms_deg": _finite(key.symmetric_rms_deg),
                }
        except Exception as exc:  # noqa: BLE001
            derived["home_measurement_error"] = str(exc)

    return {
        "J": j,
        "F": f,
        "W1": w1,
        "mode": status.get("mode"),
        "sources": {"J": j_source, "F": f_source, "W1": w1_source},
        "recorded_terms": {
            "J_acoustic": _finite(terms.get("J_acoustic")),
            "fit_raw": _finite(terms.get("fit_raw")),
            "fit_A1": _finite(terms.get("fit_A1")),
            "fit_load": _finite(terms.get("fit_load")),
            "fit_angle_miss": _finite(terms.get("fit_angle_miss")),
            "w1_worst_rms_deg": _finite(terms.get("w1_worst_rms_deg")),
            "w1_sym_rms_deg": _finite(terms.get("w1_sym_rms_deg")),
            "size_penalty": _finite(terms.get("size_penalty")),
        },
        "derived": derived,
    }


# --------------------------------------------------------------------------- cohort identity


def collapse_and_select(rows: list[dict]) -> tuple[list[dict], list[dict],
                                                   list[dict], list[dict]]:
    """Collapse identical response identities and select one row per design.

    Unit of analysis = ``design_hash + response_content_sha256``.  Identical copies merge
    into one row with all labels.  If one design has multiple response identities, a
    verify row is representative for statistics; every other identity is returned as a
    ``same_design_different_response`` alternate and excluded from correlations/top-K/LOO.
    """
    collapsed: dict[tuple, dict] = {}
    for row in rows:
        key = (row["design_hash"], row["response_content_sha256"])
        if key not in collapsed:
            copy = dict(row)
            copy["labels"] = [str(row.get("run_label"))]
            copy["run_labels"] = [str(row.get("run_label"))]
            copy["response_paths"] = [str(row.get("response_path"))]
            copy["response_sha256s"] = [str(row.get("response_sha256"))]
            copy["modes"] = [str(row.get("mode"))] if row.get("mode") else []
            copy["n_copies"] = 1
            copy["is_verify"] = bool(row.get("is_verify"))
            copy["representative"] = False
            copy["same_design_different_response"] = False
            collapsed[key] = copy
        else:
            copy = collapsed[key]
            for field, value in (
                ("labels", row.get("run_label")),
                ("run_labels", row.get("run_label")),
                ("response_paths", row.get("response_path")),
                ("response_sha256s", row.get("response_sha256")),
            ):
                if value is not None and str(value) not in copy[field]:
                    copy[field].append(str(value))
            if row.get("mode") and str(row["mode"]) not in copy["modes"]:
                copy["modes"].append(str(row["mode"]))
            copy["n_copies"] += 1
            prefer_verify = bool(row.get("is_verify")) and not bool(copy["is_verify"])
            copy["is_verify"] = bool(copy["is_verify"] or row.get("is_verify"))
            if prefer_verify:
                # The response content is identical; prefer the verify label's recorded
                # score context as the row's primary recorded values.
                for field in ("v12", "recorded", "comparables", "mode",
                              "response_sha256", "response_path", "run_dir"):
                    if field in row:
                        copy[field] = row.get(field)
            if int(row.get("n_freq") or 0) > int(copy.get("n_freq") or 0):
                copy["n_freq"] = int(row["n_freq"])

    identities = list(collapsed.values())
    for row in identities:
        row["row_id"] = f"{row['design_hash']}:{row['response_content_sha256'][:12]}"
        row["run_label"] = ", ".join(row["run_labels"])
        row["response_path"] = row["response_paths"][0]
        row["response_sha256"] = row["response_sha256s"][0]

    by_design: dict[str, list[dict]] = {}
    for row in identities:
        by_design.setdefault(row["design_hash"], []).append(row)

    representatives: list[dict] = []
    alternates: list[dict] = []
    for design in sorted(by_design):
        group = by_design[design]
        ordered = sorted(
            group,
            key=lambda r: (not bool(r["is_verify"]), -int(r.get("n_freq") or 0),
                           r["row_id"]),
        )
        rep = ordered[0]
        rep["representative"] = True
        rep["same_design_different_response"] = False
        rep["representative_row_id"] = rep["row_id"]
        if len(group) == 1:
            rep["representative_reason"] = "unique_response_identity"
        elif rep["is_verify"]:
            rep["representative_reason"] = "verify_response_identity"
        else:
            rep["representative_reason"] = "no_verify_row; highest_n_freq"
        representatives.append(rep)
        for other in ordered[1:]:
            other["representative"] = False
            other["same_design_different_response"] = True
            other["representative_row_id"] = rep["row_id"]
            other["representative_reason"] = (
                "same design_hash with a different response content digest")
            alternates.append(other)

    identities.sort(key=lambda r: (r["design_hash"], not r["representative"],
                                   r["row_id"]))
    copy_groups = [r for r in identities if int(r["n_copies"]) > 1]
    return representatives, alternates, identities, copy_groups


# --------------------------------------------------------------------------- statistics


def _pearson(x, y):
    if len(x) < 2:
        return None
    x = _np(x)
    y = _np(y)
    xm = x - x.mean()
    ym = y - y.mean()
    den = math.sqrt(float((xm * xm).sum()) * float((ym * ym).sum()))
    if den <= 0.0 or not math.isfinite(den):
        return None
    return float((xm * ym).sum() / den)


def _rankdata(x):
    x = list(x)
    n = len(x)
    order = sorted(range(n), key=lambda i: x[i])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and x[order[j + 1]] == x[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def _spearman(x, y):
    if len(x) < 2:
        return None
    return _pearson(_rankdata(list(x)), _rankdata(list(y)))


def _pair_stats(x, y):
    """Pair counts/reversals and a no-tie Kendall tau (lower is better on both axes)."""
    n_pairs = n_rev = n_ties = 0
    for i in range(len(x)):
        for j in range(i + 1, len(x)):
            da = x[i] - x[j]
            db = y[i] - y[j]
            if da == 0.0 or db == 0.0:
                n_ties += 1
                continue
            n_pairs += 1
            if da * db < 0.0:
                n_rev += 1
    tau = None if n_pairs == 0 else (n_pairs - 2 * n_rev) / n_pairs
    return {
        "n_pairs": int(n_pairs),
        "n_reversals": int(n_rev),
        "n_ties": int(n_ties),
        "reversal_fraction": None if n_pairs == 0 else n_rev / n_pairs,
        "kendall_tau_no_ties": tau,
    }


def _series(rows: list[dict], metric: str) -> list[tuple[str, float]]:
    out = []
    for row in rows:
        v = _finite(row["comparables"].get(metric))
        if v is not None:
            out.append((row["row_id"], v))
    return out


def _correlation(rows: list[dict], a: str, b: str) -> dict:
    sa = dict(_series(rows, a))
    sb = dict(_series(rows, b))
    ids = [rid for rid in sa if rid in sb]
    x = [sa[rid] for rid in ids]
    y = [sb[rid] for rid in ids]
    return {
        "metric_a": a,
        "metric_b": b,
        "n": len(ids),
        "pearson": _pearson(_np(x), _np(y)) if ids else None,
        "spearman": _spearman(x, y) if ids else None,
        "kendall_tau_no_ties": _pair_stats(x, y)["kendall_tau_no_ties"] if ids else None,
    }


def _np(values):
    import numpy as np
    return np.asarray(values, dtype=float)


def _top_set(rows: list[dict], metric: str, k: int) -> dict:
    series = _series(rows, metric)
    if not series:
        return {"metric": metric, "k": 0, "n_valid": 0, "rows": []}
    kk = min(int(k), len(series))
    ordered = sorted(series, key=lambda t: (t[1], t[0]))[:kk]
    return {"metric": metric, "k": kk, "n_valid": len(series),
            "rows": [rid for rid, _v in ordered]}


def _top_overlap(rows: list[dict], metric: str, k: int) -> dict:
    base = _top_set(rows, "V12", k)
    other = _top_set(rows, metric, k)
    overlap = len(set(base["rows"]) & set(other["rows"]))
    union = len(set(base["rows"]) | set(other["rows"]))
    return {
        "metric": metric,
        "k": min(base["k"], other["k"]),
        "n_valid_v12": base["n_valid"],
        "n_valid_other": other["n_valid"],
        "overlap": int(overlap),
        "union": int(union),
        "v12_top": base["rows"],
        "other_top": other["rows"],
    }


# --------------------------------------------------------------------------- readout blocks


def _support_waterfall(rows: list[dict]) -> dict:
    out = {}
    for term in TERMS:
        statuses = Counter()
        grid_support = Counter()
        decision_usable = Counter()
        reasons = Counter()
        n_freq = []
        n_dirs = []
        max_gap = []
        values = []
        for row in rows:
            t = row["v12"]["terms"][term]
            statuses[t["status"]] += 1
            support = t.get("support") or {}
            grid_support[str(support.get("grid_support") or "n/a")] += 1
            decision_usable[str(support.get("decision_usable"))] += 1
            if t.get("reason"):
                reasons[str(t["reason"])] += 1
            v = _finite(support.get("n_freq"))
            if v is not None:
                n_freq.append(v)
            nd = support.get("n_dirs")
            if isinstance(nd, (int, float)):
                n_dirs.append(float(nd))
            g = _finite(support.get("max_gap_oct"))
            if g is not None:
                max_gap.append(g)
            if t["status"] == v12.STATUS_VALID and _finite(t.get("value")) is not None:
                values.append(float(t["value"]))
        out[term] = {
            "statuses": dict(statuses),
            "grid_support": dict(grid_support),
            "decision_usable": dict(decision_usable),
            "top_reasons": [{"reason": r, "count": c} for r, c in reasons.most_common(5)],
            "n_freq_median": _median(n_freq),
            "n_dirs_median": _median(n_dirs),
            "max_gap_oct_max": max(max_gap) if max_gap else None,
            "value_stats": _value_stats(values),
        }
    comp = Counter(row["v12"]["composite"]["status"] for row in rows)
    coarse_terms = Counter()
    for row in rows:
        for term in row["v12"].get("coarse_grid_terms") or []:
            coarse_terms[term] += 1
    out["_composite"] = {"statuses": dict(comp),
                         "coarse_grid_term_counts": dict(coarse_terms)}
    return out


def _median(values):
    if not values:
        return None
    s = sorted(values)
    n = len(s)
    if n % 2:
        return float(s[n // 2])
    return 0.5 * (s[n // 2 - 1] + s[n // 2])


def _value_stats(values):
    if not values:
        return {"n": 0, "mean": None, "median": None, "min": None, "max": None}
    return {
        "n": len(values),
        "mean": float(sum(values) / len(values)),
        "median": _median(values),
        "min": float(min(values)),
        "max": float(max(values)),
    }


def _leave_one_out(rows: list[dict], k: int) -> dict:
    full = [r for r in rows if _finite(r["v12"]["composite"].get("value")) is not None]
    if not full:
        return {"n_rows": 0, "terms": {}, "note": "no row has a valid full composite"}
    base_top = set(_top_set(full, "V12", k)["rows"])
    out = {}
    for drop in TERMS:
        remain = sum(v12.COMPOSITE_WEIGHTS[x] for x in TERMS if x != drop)
        vals = []
        for row in full:
            terms = row["v12"]["terms"]
            if remain <= 0.0:
                continue
            loo = sum(v12.COMPOSITE_WEIGHTS[x] * float(terms[x]["value"]) / remain
                      for x in TERMS if x != drop)
            vals.append((row["row_id"], loo))
        vmap = dict(vals)
        full_map = {r["row_id"]: float(r["v12"]["composite"]["value"]) for r in full}
        ids = list(vmap)
        full_vals = [full_map[i] for i in ids]
        loo_vals = [vmap[i] for i in ids]
        top = sorted(vals, key=lambda t: (t[1], t[0]))[:min(int(k), len(vals))]
        top_set = set(rid for rid, _v in top)
        w1_map = dict(_series(full, "W1"))
        w1_ids = [i for i in ids if i in w1_map]
        out[drop] = {
            "n": len(ids),
            "pearson_vs_full_v12": _pearson(_np(full_vals), _np(loo_vals)),
            "spearman_vs_full_v12": _spearman(full_vals, loo_vals),
            "top_k": min(int(k), len(vals)),
            "top_overlap_with_full_v12": len(top_set & base_top),
            "top_membership_changed": len(top_set.symmetric_difference(base_top)),
            "n_with_w1": len(w1_ids),
            "pearson_vs_w1": _pearson(_np([vmap[i] for i in w1_ids]),
                                      _np([w1_map[i] for i in w1_ids]))
            if w1_ids else None,
            "spearman_vs_w1": _spearman([vmap[i] for i in w1_ids],
                                        [w1_map[i] for i in w1_ids]) if w1_ids else None,
        }
    return {
        "n_rows": len(full),
        "terms": out,
        "note": "remaining weights renormalised to 1; provisional research view",
    }


def _grid_sensitivity_block(rows: list[dict]) -> dict:
    applicable = []
    skipped = 0
    step_actual = step_nominal = seam_actual = None
    for row in rows:
        gs = (row["v12"].get("grid_sensitivity") or {})
        if gs.get("applicable"):
            if step_actual is None:
                step_actual = gs.get("coarse_phi_step_deg_actual")
                step_nominal = gs.get("coarse_phi_step_deg_nominal")
                seam_actual = gs.get("coarse_phi_seam_deg")
            applicable.append({
                "design_hash": row["design_hash"],
                "run_label": row["run_label"],
                "grid": row["grid"],
                "A2_full": gs["terms"]["A2"]["full"],
                "A2_coarse": gs["terms"]["A2"]["coarse"],
                "A2_delta": gs["terms"]["A2"]["delta"],
                "A4_full": gs["terms"]["A4"]["full"],
                "A4_coarse": gs["terms"]["A4"]["coarse"],
                "A4_delta": gs["terms"]["A4"]["delta"],
                "A7_full": gs["terms"]["A7"]["full"],
                "A7_coarse": gs["terms"]["A7"]["coarse"],
                "A7_delta": gs["terms"]["A7"]["delta"],
                "A4_subcomponents": gs.get("a4_subcomponents", {}),
                "coarse_support": gs.get("coarse_support"),
                "coarse_phi_step_deg_actual": gs.get("coarse_phi_step_deg_actual"),
                "coarse_phi_step_deg_nominal": gs.get("coarse_phi_step_deg_nominal"),
                "coarse_phi_seam_deg": gs.get("coarse_phi_seam_deg"),
            })
        else:
            skipped += 1
    return {
        "label": "resolution_sensitivity_not_a_ranking",
        "n_applicable": len(applicable),
        "n_skipped": skipped,
        "coarse_phi_step_deg_actual": step_actual,
        "coarse_phi_step_deg_nominal": step_nominal,
        "coarse_phi_seam_deg": seam_actual,
        "table": applicable,
        "note": (
            "Every-other-sample decimation theta[::2], phi[::2][:45], near but NOT an "
            f"exact 23x45 replica: actual selected phi step {_fmt(step_actual, 8)} deg, "
            f"seam {_fmt(seam_actual, 8)} deg, nominal 8 deg. It simulates what a coarser "
            "sampling saw on the same design; it is not a standalone measurement, a "
            "defect verdict or a ranking."),
    }


# --------------------------------------------------------------------------- markdown


def _fmt(value, nd: int = 4):
    if value is None:
        return "-"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int,)):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            return "-"
        return f"{value:.{nd}g}"
    if isinstance(value, dict):
        return ", ".join(f"{k}={_fmt(v, nd)}" for k, v in value.items()) or "-"
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(_fmt(v, nd) for v in value) + "]"
    return str(value)


def _md_table(headers, rows):
    lines = ["| " + " | ".join(str(h) for h in headers) + " |",
             "|" + "|".join("---" for _ in headers) + "|"]
    for row in rows:
        cells = [str(c).replace("|", "\\|").replace("\n", " ") for c in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _markdown(payload: dict) -> str:
    p = payload
    manifest = p["manifest"]
    frozen = bool(manifest.get("frozen"))
    lines = [
        "# V12-A diagnostic replay (research only)",
        "",
        f"- schema: `{p['schema']}`",
        "- **research_only: true**",
        "- **winner: null**",
        "- **ranking: null**",
        "- **weights: provisional**",
        f"- **manifest_frozen: {str(frozen).lower()}**"
        + ("" if frozen else " - **NOT FROZEN: exploration only; not the preregistered cohort**"),
        f"- cohort unit: **{p['labels'].get('cohort_unit')}**",
        "- A3 is **research-only / not dossier-exact**; `a3_raw` is the literal RMS_f(D) sensitivity",
        "- grid sensitivity is an **every-other-sample resolution sensitivity**, not a ranking",
        "",
        "## Scope",
        "",
        f"- manifest: `{manifest.get('path')}`",
        f"- manifest kind: `{manifest.get('kind')}`; frozen: {str(frozen).lower()}; "
        f"verified: {str(bool(manifest.get('verified'))).lower()}"
        + (f"; expected_count: {manifest.get('expected_count')}" if frozen else ""),
        f"- run dirs: {len(p['runs'])}",
        f"- responses loaded: {p['n_responses_loaded']}",
        f"- unique design+digest identities: {p['n_identities']}",
        f"- designs / statistical representatives: {p['n_designs']} / {p['n_representatives']}",
        f"- same-design different-response alternates (excluded): "
        f"{p['n_same_design_other_response']}",
        f"- identical copies collapsed: {p['n_identical_copies_collapsed']} "
        f"({p['n_identical_copy_groups']} identity group(s))",
        f"- errors: {len(p['errors'])}",
        "",
    ]
    if p["manifest_warnings"]:
        lines += ["Manifest warnings:", ""]
        lines += [f"- {w}" for w in p["manifest_warnings"]]
        lines += [""]
    lines += ["### Provenance", "",
              f"- source_motion: {_fmt(p['provenance_summary'].get('source_motion'))}",
              f"- distance_m: {_fmt(p['provenance_summary'].get('distance_m'))}",
              f"- mesh_scale: {_fmt(p['provenance_summary'].get('mesh_scale'))}",
              f"- quadrants: {_fmt(p['provenance_summary'].get('quadrants'))}",
              f"- symmetry_plane: {_fmt(p['provenance_summary'].get('symmetry_plane'))}",
              f"- backend: {_fmt(p['provenance_summary'].get('backend'))}",
              "",
              "All rows are finite-radius pressure at the meta distance "
              "(10 m in the current cohort) with an ideal normal source. Far-field "
              "convergence is not validated; this is not a driver-informed, "
              "excursion-limited or thermal measurement.",
              ""]

    if p["same_design_different_response"]:
        lines += ["### Same design_hash, different response identity (excluded from statistics)", "",
                  _md_table(
                      ["design", "representative", "alternate run", "alternate content digest",
                       "representative V12", "alternate V12"],
                      [[a["design_hash"], a["representative_row_id"], a["run_label"],
                        a["response_content_sha256"][:12],
                        _fmt(next((r["comparables"]["V12"] for r in p["rows"]
                                   if r["row_id"] == a["representative_row_id"]), None)),
                        _fmt(a["comparables"]["V12"])]
                       for a in p["same_design_different_response"]]),
                  "",
                  "`same_design_different_response=true`; these rows are measurement "
                  "evidence but are not used in correlations, top-K overlap or LOO.",
                  ""]

    lines += ["## Per-term support waterfall", "",
              _md_table(
                  ["term", "statuses", "grid_support", "decision_usable",
                   "n_freq median", "n_dirs median", "max gap oct",
                   "value mean", "value median", "n valid"],
                  [[t, _fmt(v["statuses"]), _fmt(v["grid_support"]),
                    _fmt(v["decision_usable"]), _fmt(v["n_freq_median"]),
                    _fmt(v["n_dirs_median"]), _fmt(v["max_gap_oct_max"]),
                    _fmt(v["value_stats"]["mean"]), _fmt(v["value_stats"]["median"]),
                    v["value_stats"]["n"]]
                   for t, v in p["term_support"].items() if not t.startswith("_")]),
              "",
              f"Composite statuses: {_fmt(p['term_support']['_composite']['statuses'])}; "
              f"COARSE_GRID terms: "
              f"{_fmt(p['term_support']['_composite'].get('coarse_grid_term_counts'))}",
              ""]

    lines += ["### Support reasons (top 5 per term)", ""]
    for term in TERMS:
        reasons = p["term_support"][term]["top_reasons"]
        if reasons:
            lines.append(f"- **{term}**: " + "; ".join(
                f"{r['count']}x {r['reason'][:160]}" for r in reasons))
    lines += [""]

    lines += ["## Values", "",
              _md_table(
                  ["term", "n", "mean", "median", "min", "max"],
                  [[t, v["value_stats"]["n"], _fmt(v["value_stats"]["mean"]),
                    _fmt(v["value_stats"]["median"]), _fmt(v["value_stats"]["min"]),
                    _fmt(v["value_stats"]["max"])]
                   for t, v in p["term_support"].items() if not t.startswith("_")]),
              ""]

    corr = p["correlations"]
    lines += ["## Correlations", "",
              f"Metric sources: {_fmt(p['metric_sources'])}", "",
              _md_table(
                  ["pair", "n", "Pearson", "Spearman", "Kendall tau (no ties)"],
                  [[f"{c['metric_a']} vs {c['metric_b']}", c["n"], _fmt(c["pearson"]),
                    _fmt(c["spearman"]), _fmt(c["kendall_tau_no_ties"])]
                   for c in corr["pairs"]]),
              ""]

    lines += ["## Top-10 overlap with V12 (ascending; lower is better)", "",
              _md_table(
                  ["metric", "k", "n valid (V12)", "n valid (metric)", "overlap", "union"],
                  [[t["metric"], t["k"], t["n_valid_v12"], t["n_valid_other"],
                    t["overlap"], t["union"]] for t in p["top_overlap"]]),
              ""]

    lines += ["## Rank reversals vs V12", "",
              _md_table(
                  ["metric", "pairs", "reversals", "ties", "reversal fraction",
                   "Kendall tau (no ties)"],
                  [[t["metric"], t["n_pairs"], t["n_reversals"], t["n_ties"],
                    _fmt(t["reversal_fraction"]), _fmt(t["kendall_tau_no_ties"])]
                   for t in p["rank_reversals"]]),
              ""]

    loo = p["leave_one_term_out"]
    lines += ["## Leave-one-term-out (remaining weights renormalised)", "",
              f"Rows with a valid full composite: {loo['n_rows']}", ""]
    if loo.get("terms"):
        lines += [_md_table(
            ["dropped", "n", "Pearson vs full V12", "Spearman vs full V12",
             "top-k overlap", "top-k membership changed", "n with W1",
             "Pearson vs W1", "Spearman vs W1"],
            [[t, v["n"], _fmt(v["pearson_vs_full_v12"]),
              _fmt(v["spearman_vs_full_v12"]), v["top_overlap_with_full_v12"],
              v["top_membership_changed"], v["n_with_w1"], _fmt(v["pearson_vs_w1"]),
              _fmt(v["spearman_vs_w1"])] for t, v in loo["terms"].items()]),
            ""]

    if p.get("grid_sensitivity") is not None:
        gs = p["grid_sensitivity"]
        lines += ["## Grid sensitivity (dense 45x91 vs every-other-sample decimation)", "",
                  f"**{gs['label']}** - applicable: {gs['n_applicable']}, "
                  f"skipped: {gs['n_skipped']}", "",
                  f"- actual selected phi step: {_fmt(gs.get('coarse_phi_step_deg_actual'), 8)} deg",
                  f"- nominal phi step: {_fmt(gs.get('coarse_phi_step_deg_nominal'), 8)} deg",
                  f"- actual seam (360 - phi_last): {_fmt(gs.get('coarse_phi_seam_deg'), 8)} deg",
                  "",
                  gs["note"], ""]
        if gs["table"]:
            lines += [_md_table(
                ["design", "run", "A2 full", "A2 decimated", "A2 delta",
                 "A4 full", "A4 decimated", "A4 delta",
                 "A7 full", "A7 decimated", "A7 delta"],
                [[r["design_hash"], r["run_label"], _fmt(r["A2_full"]),
                  _fmt(r["A2_coarse"]), _fmt(r["A2_delta"]),
                  _fmt(r["A4_full"]), _fmt(r["A4_coarse"]), _fmt(r["A4_delta"]),
                  _fmt(r["A7_full"]), _fmt(r["A7_coarse"]), _fmt(r["A7_delta"])]
                 for r in gs["table"]]),
                "",
                "A4 subcomponent deltas (decimated - full):", "",
                _md_table(
                    ["design", "run", "off-axis excess dB", "detached fraction",
                     "interior deficit dB"],
                    [[r["design_hash"], r["run_label"],
                      _fmt(r["A4_subcomponents"].get("offaxis_excess_rms_db", {}).get("delta")),
                      _fmt(r["A4_subcomponents"].get("detached_fraction_rms", {}).get("delta")),
                      _fmt(r["A4_subcomponents"].get("interior_deficit_rms_db", {}).get("delta"))]
                     for r in gs["table"]]),
                ""]

    if p["identical_copies"]:
        lines += ["### Identical response copies collapsed (one row, all labels)", "",
                  _md_table(
                      ["design", "content digest", "n copies", "labels", "representative"],
                      [[r["design_hash"], r["response_content_sha256"][:12], r["n_copies"],
                        ", ".join(r["labels"]), str(bool(r["representative"])).lower()]
                       for r in p["identical_copies"]]),
                  ""]

    lines += ["## Per-design representative rows (statistics cohort)", "",
              "One row per design: the verify identity when one exists, otherwise the "
              "highest-frequency identity. Same-design alternates are excluded above.", "",
              _md_table(
                  ["design", "run", "grid", "V12", "A1", "A2", "A3", "A3 raw", "A4",
                   "A5", "A6", "A7", "V11 J", "F", "W1"],
                  [[r["design_hash"], r["run_label"], _fmt(r["grid"]),
                    _fmt(r["comparables"]["V12"])]
                   + [_fmt(r["v12"]["terms"][t]["value"]) for t in ("A1", "A2", "A3")]
                   + [_fmt(r["v12"]["terms"]["A3"]["detail"].get("a3_raw"))]
                   + [_fmt(r["v12"]["terms"][t]["value"]) for t in ("A4", "A5", "A6", "A7")]
                   + [_fmt(r["comparables"]["V11"]), _fmt(r["comparables"]["F"]),
                      _fmt(r["comparables"]["W1"])]
                   for r in p["rows"]]),
              "",
              "### Representative provenance", "",
              _md_table(
                  ["design", "source_motion", "distance_m", "mesh_scale", "quadrants",
                   "symmetry_plane", "backend", "n_dof", "response_sha256"],
                  [[r["design_hash"], _fmt(r["provenance"].get("source_motion")),
                    _fmt(r["provenance"].get("distance_m")),
                    _fmt(r["provenance"].get("mesh_scale")),
                    _fmt(r["provenance"].get("quadrants")),
                    _fmt(r["provenance"].get("symmetry_plane")),
                    _fmt(r["provenance"].get("backend")),
                    _fmt(r["provenance"].get("n_dof")),
                    str(r["response_sha256"])[:16]]
                   for r in p["rows"]]),
              ""]

    if p["errors"]:
        lines += ["## Errors", ""]
        lines += [f"- `{e['response_path']}`: {e['error']}" for e in p["errors"]]
        lines += [""]

    lines += ["## Caveats", ""]
    lines += [f"- {c}" for c in p["caveats"]]
    lines += [""]
    return "\n".join(lines)


# --------------------------------------------------------------------------- main


def _provenance(resp, file_sha256: str, content_sha256: str, mode) -> dict:
    meta = getattr(resp, "meta", None)
    if not isinstance(meta, dict):
        meta = {}
    return {
        "source_motion": meta.get("source_motion"),
        "distance_m": meta.get("distance_m"),
        "mesh_scale": meta.get("mesh_scale"),
        "quadrants": meta.get("quadrants"),
        "symmetry_plane": meta.get("symmetry_plane"),
        "backend": getattr(resp, "backend", None),
        "n_dof": getattr(resp, "n_dof", None),
        "response_sha256": file_sha256,
        "response_content_sha256": content_sha256,
        "mode": mode,
        "n_freq": int(np.asarray(resp.freqs_hz).size),
    }


def build_readout(manifest_path: Path, *, grid_sensitivity: bool, top_k: int) -> dict:
    manifest = _resolve_manifest(manifest_path)
    rows: list[dict] = []
    errors: list[dict] = []
    runs_out: list[dict] = []

    def process(response_path: Path, run_label: str, run_dir: str,
                file_sha256: str) -> None:
        design_hash = response_path.parent.name
        try:
            resp = load_response(response_path)
        except Exception as exc:  # noqa: BLE001 - recorded, never silently dropped
            errors.append({"response_path": str(response_path),
                           "error": f"{type(exc).__name__}: {exc}"})
            return
        content_sha256 = v12.response_content_digest(resp)
        try:
            out = v12.evaluate_response(resp, include_grid_sensitivity=grid_sensitivity)
        except Exception as exc:  # noqa: BLE001
            errors.append({"response_path": str(response_path),
                           "error": f"{type(exc).__name__}: {exc}"})
            return
        recorded = _recorded_values(resp, response_path)
        mode = recorded.get("mode")
        grid = list(out["balloon_grid"]["grid"]) if out.get("balloon_grid") else None
        provenance = _provenance(resp, file_sha256, content_sha256, mode)
        row = {
            "row_id": f"{run_label}:{design_hash}:{len(rows)}",
            "run_label": run_label,
            "run_dir": run_dir,
            "response_path": str(response_path),
            "response_sha256": file_sha256,
            "response_content_sha256": content_sha256,
            "design_hash": design_hash,
            "grid": grid,
            "n_freq": int(np.asarray(resp.freqs_hz).size),
            "mode": mode,
            "is_verify": str(mode).lower() == "verify" if mode is not None else False,
            "source_motion": provenance["source_motion"],
            "distance_m": provenance["distance_m"],
            "mesh_scale": provenance["mesh_scale"],
            "quadrants": provenance["quadrants"],
            "symmetry_plane": provenance["symmetry_plane"],
            "backend": provenance["backend"],
            "n_dof": provenance["n_dof"],
            "provenance": provenance,
            "v12": out,
            "recorded": recorded,
            "comparables": {
                "V12": out["composite"].get("value"),
                "V11": recorded["J"],
                "F": recorded["F"],
                "W1": recorded["W1"],
            },
        }
        rows.append(row)

    if manifest["kind"] == "responses":
        seen_runs = set()
        for entry in manifest["responses"]:
            response_path = Path(entry["path"])
            run_dir = entry.get("run_dir") or str(response_path.parents[2])
            run_label = entry.get("run_label") or Path(run_dir).name
            if str(run_dir) not in seen_runs:
                seen_runs.add(str(run_dir))
                runs_out.append({"label": str(run_label), "path": str(run_dir)})
            process(response_path, str(run_label), str(run_dir), str(entry["sha256"]))
    else:
        runs_out = manifest["runs"]
        for run in manifest["runs"]:
            run_path = Path(run["path"])
            responses = sorted(run_path.glob("designs/*/response.npz"))
            if not responses:
                errors.append({"response_path": str(run_path / "designs"),
                               "error": "no designs/*/response.npz found"})
                continue
            for response_path in responses:
                process(response_path, run["label"], run["path"],
                        _file_sha256(response_path))

    representatives, alternates, identities, copy_groups = collapse_and_select(rows)
    reps = representatives

    correlations = []
    for a, b in (("V12", "V11"), ("V12", "F"), ("V12", "W1"),
                 ("V11", "F"), ("V11", "W1"), ("F", "W1")):
        correlations.append(_correlation(reps, a, b))
    top_overlap = [_top_overlap(reps, m, top_k) for m in ("V11", "F", "W1")]
    reversals = []
    for metric in ("V11", "F", "W1"):
        sa = dict(_series(reps, "V12"))
        sb = dict(_series(reps, metric))
        ids = [rid for rid in sa if rid in sb]
        stats = _pair_stats([sa[i] for i in ids], [sb[i] for i in ids])
        stats["metric"] = metric
        stats["n"] = len(ids)
        reversals.append(stats)

    sources = {"V12": "v12_diagnostics.v1 (derived from the stored response)"}
    for metric in ("V11", "F", "W1"):
        counts = Counter()
        src_key = "J" if metric == "V11" else metric
        for row in reps:
            src = row["recorded"]["sources"][src_key]
            counts["recorded" if src.startswith("status.json") else
                   ("derived" if src.startswith("derived") else "unavailable")] += 1
        sources[metric] = dict(counts)

    provenance_summary = {}
    for field in ("source_motion", "distance_m", "mesh_scale", "quadrants",
                  "symmetry_plane", "backend"):
        counts = Counter(str(row["provenance"].get(field)) for row in reps)
        provenance_summary[field] = dict(counts)

    group_list = [{
        "design_hash": r["design_hash"],
        "response_content_sha256": r["response_content_sha256"],
        "grid": r["grid"],
        "n_copies": int(r["n_copies"]),
        "labels": r["labels"],
        "response_paths": r["response_paths"],
        "representative": bool(r["representative"]),
        "is_verify": bool(r["is_verify"]),
    } for r in identities]

    payload = {
        "schema": SCHEMA,
        "tool": TOOL,
        "labels": {**LABELS, "manifest_frozen": bool(manifest["frozen"])},
        "manifest": manifest,
        "manifest_warnings": manifest["warnings"],
        "runs": runs_out,
        "n_responses_loaded": len(rows),
        "n_identities": len(identities),
        "n_designs": len(reps),
        "n_representatives": len(reps),
        "n_same_design_other_response": len(alternates),
        "n_identical_copies_collapsed": sum(
            int(r["n_copies"]) - 1 for r in identities),
        "n_identical_copy_groups": len(copy_groups),
        "groups": group_list,
        "metric_sources": sources,
        "provenance_summary": provenance_summary,
        "rows": reps,
        "same_design_different_response": alternates,
        "identical_copies": copy_groups,
        "errors": errors,
        "term_support": _support_waterfall(reps),
        "correlations": {"pairs": correlations},
        "top_overlap": top_overlap,
        "rank_reversals": reversals,
        "leave_one_term_out": _leave_one_out(reps, top_k),
        "grid_sensitivity": (_grid_sensitivity_block(reps) if grid_sensitivity else None),
        "caveats": list(v12.CAVEATS),
    }
    return payload


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=("Research-only V12-A diagnostic replay. Reads a frozen response "
                     "manifest (or an exploratory run-dir manifest), evaluates stored "
                     "responses on CPU, and writes readout.json/readout.md. No solver, "
                     "GPU, queue or run-dir write."),
    )
    parser.add_argument("--manifest", required=True,
                        help="frozen {\"responses\":[{\"path\":...,\"sha256\":...}], "
                             "\"expected_count\":N}, or a run-dir list / {\"runs\":[...]} "
                             "for exploration (labelled NOT FROZEN)")
    parser.add_argument("--out", required=True,
                        help="output directory or path prefix; readout/frozen manifest "
                             "files are written there and nowhere else")
    parser.add_argument("--grid-sensitivity", action="store_true",
                        help="also compute A2/A4/A7 on a dense 45x91 balloon and its "
                             "every-other-sample theta[::2], phi[::2][:45] decimation "
                             "(near, not exact, 23x45)")
    parser.add_argument("--freeze", action="store_true",
                        help="write a frozen response manifest (paths + SHA-256 + "
                             "expected_count) from a run-dir manifest; do not replay")
    parser.add_argument("--top", type=int, default=10,
                        help="top-K for overlap/reversal/leave-one-out views (default 10)")
    args = parser.parse_args(argv)
    if args.top < 1:
        parser.error("--top must be >= 1")

    try:
        if args.freeze:
            frozen = freeze_run_manifest(Path(args.manifest))
            path = _write_frozen_manifest(args.out, frozen)
            print(f"frozen manifest: {path}")
            print(f"expected_count: {frozen['expected_count']}  "
                  f"source_runs: {len(frozen.get('source_runs', []))}")
            return 0
        payload = build_readout(Path(args.manifest),
                                grid_sensitivity=args.grid_sensitivity,
                                top_k=args.top)
    except ManifestRefusal as exc:
        print(f"manifest refused: {exc}", file=sys.stderr)
        return 2
    markdown = _markdown(v12.jsonable(payload))
    payload = v12.jsonable(payload)
    json_path, md_path = _write_outputs(args.out, payload, markdown)
    manifest = payload["manifest"]
    print(f"manifest: {manifest['path']}  kind={manifest['kind']}  "
          f"frozen={manifest['frozen']}  verified={manifest['verified']}")
    print(f"runs: {len(payload['runs'])}  responses_loaded: "
          f"{payload['n_responses_loaded']}  identities: {payload['n_identities']}  "
          f"designs/reps: {payload['n_designs']}/{payload['n_representatives']}  "
          f"same_design_other: {payload['n_same_design_other_response']}  "
          f"identical_copies_collapsed: "
          f"{payload['n_identical_copies_collapsed']}  errors: {len(payload['errors'])}")
    if payload.get("grid_sensitivity") is not None:
        gs = payload["grid_sensitivity"]
        print(f"grid sensitivity: applicable={gs['n_applicable']} "
              f"skipped={gs['n_skipped']}  actual_phi_step_deg="
              f"{gs.get('coarse_phi_step_deg_actual')}  seam_deg="
              f"{gs.get('coarse_phi_seam_deg')}")
    print(f"wrote {json_path}")
    print(f"wrote {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
