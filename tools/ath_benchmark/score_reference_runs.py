"""Authoritative production-v11 rescoring of the ATH reference runs (CPU only).

Why this exists (owner direction 2026-12-01, section 3): the 15 ATH reference GUI runs were
registered with the *stored* ``metrics.json`` arrays. Those arrays were produced at solve time by a
path whose DI integration differs from the canonical production metric regeneration in
``objective.replay`` (``regenerate_metrics=True`` -> ``search.evaluate.metrics_from_response``, the
production sin(theta) balloon quadrature). The stored-metric replay therefore under-reports the
DI-derived terms and the CD ``di_std`` term; the production regeneration is the verified score.

This tool never rewrites a historical record. It reads ``response.npz`` + ``metrics.json`` +
``reference_meta.json``, replays under the frozen v11 CD brief with production metric regeneration,
and writes:

* ``<run>/score.json`` -- the authoritative production score record (complete v11 term row, resolved
  weights, per-term weighted contributions, physical identity, mounting identity, historical J);
* ``<bank>/acoustic/v11_production_scorecard.json`` -- all 15 rows, machine readable;
* ``<bank>/acoustic/v11_production_scorecard.md`` -- the same table for review.

Usage::

    .venv\\Scripts\\python.exe -m tools.ath_benchmark.score_reference_runs \
        --runs runs/ath_reference_2026-12-01 \
        --brief examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml \
        --acoustic reference/ath_benchmark_2026-11-30/replication_2026-12-01/acoustic
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from hornlab_search.objective.replay import load_brief_context, replay_run_dir
from hornlab_search.objective.scalar_v11 import (V11_CD_TERM_KEYS, V11Params,
                                                 resolve_v11_weights)

SCHEMA = "ath_reference_production_score/v1"

#: Physical mounting identity per reference label. Derived from ``reference_meta.json`` and the
#: case script: ``Mesh.Enclosure`` -> enclosure; a freestanding script whose mouth cap was replaced
#: by a closed shell -> the unbaffled derived shell; S has no enclosure and no cap.
MOUNTING = {
    "D254_T03_S": ("free_space", "author script: no enclosure, no mouth cap"),
    "D254_T03S_noext": ("free_space", "derived: extension off, no enclosure"),
    "D254_T04_F": ("enclosure", "author Mesh.Enclosure (Depth 280, EdgeRadius 18, EdgeType 2); "
                                "horn+enclosure merged into SD1G0 by Ath"),
    "D254_T04F_noext": ("enclosure", "derived: extension off, author enclosure"),
    "D254_T04F_sameangle": ("enclosure", "derived: a0=10, author extension s1=0.7/s2=0.06, author enclosure"),
    "D254_T04F_strong": ("enclosure", "derived: a0=10, s1=1.44/s2=0.34, author enclosure"),
    "D254_T05_M": ("enclosure", "author Tritonia-M Rev2 enclosure"),
    "D254_T05_M_s1_0.00": ("enclosure", "derived: M Rev2 s1=0.00, author enclosure"),
    "D254_T05_M_s1_0.40": ("enclosure", "derived: M Rev2 s1=0.40, author enclosure"),
    "D254_T05_M_s1_0.80": ("enclosure", "derived: M Rev2 s1=0.80, author enclosure"),
    "D254_T05_M_s1_1.20": ("enclosure", "derived: M Rev2 s1=1.20, author enclosure"),
    "D254_T05_M_s1_1.60": ("enclosure", "derived: M Rev2 s1=1.60, author enclosure"),
    "D36_T01_2021_shell": ("freestanding_shell",
                           "derived, unbaffled: freestanding shell replaces the rejected infinite-baffle cap"),
    "D36_T02_X_shell": ("freestanding_shell",
                        "derived, unbaffled: freestanding shell replaces the rejected infinite-baffle cap"),
    "D36_T02X_slot0_shell": ("freestanding_shell",
                             "derived, unbaffled: slot disabled + freestanding shell"),
}

#: Independently verified corrected scores (owner, 2026-12-01). The tool asserts them.
VERIFIED = {
    "D254_T04F_strong": 5.411,
    "D254_T05_M": 10.570,
    "D254_T05_M_s1_1.60": 8.200,
    "D36_T02_X_shell": 9.086,
    "D36_T02X_slot0_shell": 10.024,
}


def _read_json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _sha256(path: Path) -> str | None:
    try:
        h = hashlib.sha256()
        with path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


def _weights_for(raw_brief: dict) -> tuple[tuple[str, ...], dict[str, float], str]:
    """The v11 weighted key set + resolved weights, straight from the objective resolvers."""
    params = V11Params.from_block(dict(raw_brief.get("objective") or {}))
    resolved = resolve_v11_weights(raw_brief.get("weights") or {}, params)
    keys = tuple(params.weighted_keys()) + tuple(V11_CD_TERM_KEYS)
    return keys, resolved, "scalar_v11.resolve_v11_weights"


def _term_row(terms: dict, keys: tuple[str, ...], weights: dict[str, float]) -> dict:
    contributions: dict[str, float | None] = {}
    for key in keys:
        value = terms.get(key)
        contributions[key] = (float(weights.get(key, 0.0)) * float(value)
                              if isinstance(value, (int, float)) and not isinstance(value, bool)
                              else None)
    total = terms.get("total")
    attributed = math.fsum(v for v in contributions.values() if v is not None)
    gap = (float(total) - attributed) if isinstance(total, (int, float)) else None
    return {
        "keys": list(keys),
        "weights": {k: float(weights.get(k, 0.0)) for k in keys},
        "contributions": contributions,
        "attributed_sum": attributed,
        "total": total,
        "unattributed": (gap if gap is not None and abs(gap) > 1e-6 else 0.0),
    }


def _mounting(case: str, meta: dict) -> dict:
    if case in MOUNTING:
        kind, detail = MOUNTING[case]
    else:  # a new reference: fall back to the meta identity, never a guess
        ident = str(meta.get("identity") or "")
        kind = ("enclosure" if "enclosure" in ident
                else "freestanding_shell" if "shell" in ident
                else "free_space")
        detail = f"unmapped label; from reference_meta identity {ident!r}"
    return {"kind": kind, "detail": detail}


def score_one(run_dir: Path, brief_ctx, brief_path: Path, acoustic: Path) -> dict:
    case = run_dir.name
    res = replay_run_dir(run_dir, brief=brief_ctx, regenerate_metrics=True)
    if res.j is None:
        raise RuntimeError(f"{case}: no score ({res.status}: {res.reasons})")
    terms = dict(res.terms or {})
    keys, weights, weight_source = _weights_for(brief_ctx.raw)
    row = _term_row(terms, keys, weights)

    meta = _read_json(acoustic / case / "reference_meta.json", {}) or {}
    ddirs = sorted((run_dir / "designs").glob("*")) if (run_dir / "designs").is_dir() else []
    design = _read_json(ddirs[0] / "design.json", {}) if ddirs else {}
    params = (design or {}).get("params") or {}

    # Historical stored-metric score, preserved verbatim in the record (never recomputed here).
    stored = None
    nd_path = run_dir / "search.ndjson"
    nd_rows = []
    if nd_path.is_file():
        for line in nd_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                try:
                    nd_rows.append(json.loads(line))
                except ValueError:
                    pass
    if nd_rows:
        stored = {"objective": nd_rows[0].get("objective"), "terms": nd_rows[0].get("terms"),
                  "scored": nd_rows[0].get("scored"), "file": "search.ndjson"}

    mount = _mounting(case, meta)
    throat = 36.0 if case.startswith("D36") else 25.4 if case.startswith("D254") else None
    record = {
        "schema": SCHEMA,
        "created_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "case": case,
        "status": res.status,
        "reasons": list(res.reasons),
        "objective": {
            "version": int(getattr(res, "version", 11) or 11),
            "brief": brief_ctx.name,
            "brief_path": str(brief_path).replace("\\", "/"),
            "brief_sha256": _sha256(brief_path),
            "metric_source": "regenerated",
            "regeneration": "objective.replay.replay_run_dir(regenerate_metrics=True) -> "
                            "search.evaluate.metrics_from_response (sin(theta) balloon quadrature)",
            "weight_source": weight_source,
            "scoring_band_hz": [brief_ctx.target.band_lo_hz, brief_ctx.target.band_hi_hz],
        },
        "J": float(res.j),
        "J_acoustic": float(terms.get("total", res.j)),
        "size_penalty": float(terms.get("size_penalty", 0.0) or 0.0),
        "terms": terms,
        "breakdown": row,
        "n_in_band": terms.get("n_in_band"),
        "n_nan": terms.get("n_nan"),
        "physical": {
            "design_hash": ddirs[0].name if ddirs else None,
            "mesh_sha256": params.get("mesh_sha256"),
            "n_dof": meta.get("mesh", {}).get("est_dof") or params.get("n_dof"),
            "n_triangles": meta.get("mesh", {}).get("n_triangles"),
            "quadrants": meta.get("mesh", {}).get("quadrants"),
            "native_mesh": Path(meta.get("mesh", {}).get("path", "")).name or None,
        },
        "metadata": {
            "identity": meta.get("identity"),
            "provenance": ("ATH_ORIG" if str(meta.get("identity", "")).startswith("ATH_ORIG")
                           else "ATH_DERIVED"),
            "throat_diameter_mm": throat,
            "source_convention": "unit normal acceleration (ABEC store: velocity 1 m/s, exp(+i omega t))",
            "mounting": mount,
            "solver_backend": meta.get("backend"),
            "balloon_points": meta.get("balloon_points"),
            "frequency_grid_hz": meta.get("freqs_hz"),
            "response_npz_sha256": _sha256(acoustic / case / "response.npz"),
        },
        "historical_stored_metric_record": stored,
    }
    return record


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", default="runs/ath_reference_2026-12-01")
    ap.add_argument("--brief",
                    default="examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml")
    ap.add_argument("--acoustic",
                    default="reference/ath_benchmark_2026-11-30/replication_2026-12-01/acoustic")
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args(argv)

    runs = Path(args.runs)
    brief_path = Path(args.brief)
    acoustic = Path(args.acoustic)
    brief_ctx = load_brief_context(brief_path)
    if brief_ctx.objective_version != 11:
        raise SystemExit(f"expected a v11 brief, got version {brief_ctx.objective_version}")

    records = []
    for rd in sorted(p for p in runs.iterdir() if p.is_dir()):
        rec = score_one(rd, brief_ctx, brief_path, acoustic)
        records.append(rec)
        if not args.no_write:
            (rd / "score.json").write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
        hist = (rec["historical_stored_metric_record"] or {}).get("objective")
        print(f"{rec['case']:26s} J={rec['J']:8.3f}  {rec['status']:14s} "
              f"{rec['metadata']['mounting']['kind']:20s} stored={hist}")

    # verified-number gate (owner 2026-12-01). The owner quoted three decimals, so the gate is the
    # three-decimal rounding identity, not a raw float equality.
    bad = []
    by_case = {r["case"]: r for r in records}
    for case, expected in VERIFIED.items():
        got = by_case.get(case, {}).get("J")
        if got is None or abs(got - expected) > 5e-4:
            bad.append((case, expected, got))
    print("\nverified-score gate:", "PASS" if not bad else f"FAIL {bad}")

    if not args.no_write:
        acoustic.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema": "ath_reference_production_scorecard/v1",
            "created_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "brief": brief_ctx.name,
            "brief_path": str(brief_path).replace("\\", "/"),
            "brief_sha256": _sha256(brief_path),
            "objective_version": 11,
            "note": ("Production metric regeneration supersedes the stored-metric replay in "
                     "v11_scorecard.json / v11_replay.json (kept unchanged as the historical "
                     "record). Mounting and identity come from reference_meta.json; the old GUI rows "
                     "carried mounting='free_space' for every case, which was wrong for the "
                     "enclosure and shell references."),
            "verified": VERIFIED,
            "gate": "PASS" if not bad else {"failed": bad},
            "rows": records,
        }
        (acoustic / "v11_production_scorecard.json").write_text(
            json.dumps(payload, indent=2) + "\n", encoding="utf-8")

        lines = [
            "# ATH reference -- production v11 scorecard (2026-12-01)",
            "",
            f"Objective v11, brief `{brief_ctx.name}`, metric source **regenerated** (production",
            "`search.evaluate.metrics_from_response`, sin(theta) balloon quadrature). Historical",
            "stored-metric values are preserved in `v11_scorecard.json` / `v11_replay.json` and in",
            "each run's `search.ndjson`.",
            "",
            "| Case | Provenance | Mounting | J (production) | J (stored) | dJ | load | cov | flat | status |",
            "|---|---|---|---|---|---|---|---|---|---|",
        ]
        for rec in sorted(records, key=lambda r: r["J"]):
            hist = rec["historical_stored_metric_record"] or {}
            sj = hist.get("objective")
            dj = (rec["J"] - sj) if isinstance(sj, (int, float)) else None
            terms = rec["terms"]
            lines.append(
                f"| {rec['case']} | {rec['metadata']['provenance']} | "
                f"{rec['metadata']['mounting']['kind']} | **{rec['J']:.3f}** | "
                f"{'--' if sj is None else f'{sj:.3f}'} | "
                f"{'--' if dj is None else f'{dj:+.3f}'} | "
                f"{terms.get('load', float('nan')):.2f} | "
                f"{terms.get('cov_profile', float('nan')):.3f} | "
                f"{terms.get('flat', float('nan')):.3f} | {rec['status']} |")
        lines += [
            "",
            "Verified corrected values (owner): " + ", ".join(
                f"{k} {v:.3f}" for k, v in VERIFIED.items()) + ".",
            f"Gate: {'PASS' if not bad else 'FAIL ' + repr(bad)}.",
            "",
        ]
        (acoustic / "v11_production_scorecard.md").write_text("\n".join(lines), encoding="utf-8")
        print(f"\nwrote {acoustic / 'v11_production_scorecard.json'}")
        print(f"wrote {acoustic / 'v11_production_scorecard.md'}")
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
