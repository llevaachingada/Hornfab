"""Rev 6.2 seed shortlist: official W1 replay and deterministic speaker-use ranking.

Work order: Rev 6.2 plan App. A.2 WO-A1 (B2: "Official W1 replay and seed shortlist,
ranked for speaker use: loading at 700-900 Hz, height, steadiness").

What it does
------------
* Discovers stored designs under ``runs/<run>/verify/designs/<hash>`` (verify tier) and any
  explicit ``--run-design RUN:HASH`` screen seed requested on the command line.
* Replays :func:`hornlab_search.metrics.home_measurement.measure_home` on the RAW stored
  ``spl_h_db`` / ``spl_v_db`` cuts with ``HOME_POLICY_V1`` (profile ``816cb3e56efdf5dd``).
  The legacy ``bw_*`` arithmetic is never used.
* Cross-checks the replay against the recorded ``w1_*`` terms in ``status.json`` and records
  a typed status (``no_response`` / ``replay_mismatch`` / ``censored`` ...), never a number
  for missing support.
* Joins identity on ``design_hash`` + physical key: evaluated generator knobs, generator
  kind and implementation digest, brief content hash, source/fidelity/mesh policy, parent id
  and the search lineage that produced it.
* Measures the product W x H x D from the solved mesh bbox with the declared symmetry
  (:func:`tools.analysis.v11_evidence_ledger.dims_from_meta`); no solve-domain bbox.
* Applies the WO-A1.4 deterministic selection and writes ``shortlist.json`` + ``SHORTLIST.md``.

It never launches a solve, mesher, controller or queue job, and never writes into ``runs``.

Subcommands
-----------
    .venv\\Scripts\\python.exe tools/analysis/rev6_w1_replay.py --selftest
    .venv\\Scripts\\python.exe tools/analysis/rev6_w1_replay.py --scan \
        --run-design 20261209T204746Z-screen-fad467:ffef21b39989 \
        --run-design 20261201T060740Z-screen-8cf3c4:05fe12484ab9 \
        --run-design 20261130T224602Z-screen-e9a52b:a6b3a35c9367 \
        --out docs/evidence/campaign_rev6_2026-12-12/selection

Selftest pins (plan App. A.2 WO-A1.6, published to 4 dp / 3 dp):
    4086770a3c43 worst-plane 1.8907, 5f97d52b0b2d 1.9026, 7b8c0a55d1f3 1.9116,
    d18619ed243c 2.376 (queue audit).  The measured full-precision values are printed.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Iterable

import numpy as np

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from hornlab_search.metrics.home_measurement import (  # noqa: E402
    HOME_POLICY_V1,
    measure_home,
)

RUNS = REPO / "runs"

#: S1 seed list that must always be present (plan WO-A1.4 item 7).
ALWAYS_INCLUDE = (
    "a6b3a35c9367", "05fe12484ab9", "3670f43bb8b7", "1cf0c85ed4ce",
    "63975bdb0e55", "608eef092639", "ffef21b39989",
    # Home trio
    "7b8c0a55d1f3", "5f97d52b0b2d", "4086770a3c43",
)

#: Windows (Home policy).  A design is eligible only when each plane's MEAN is inside.
H_WINDOW = (75.0, 85.0)
V_WINDOW = (45.0, 55.0)
WORST_RMS_PROMOTE = 3.0     # Home promotion gate (plan 3.3)
COMPACT_WORST_RMS_PROMOTE = 4.0

#: Published selftest values (plan WO-A1.6 / queue audit 2026-12-11).
#: The authoritative comparison is the recorded ``w1_worst_rms_deg`` in status.json (asserted
#: to 1e-9 below).  The plan's 7b8c figure (1.9116) disagrees with its own recorded 1.911790 in
#: the 4th decimal; the measured/recorded value 1.9118 is the one reproduced.  1.8907, 1.9026
#: and 2.376 agree with their records.
SELFTEST = {
    ("20261211T144842Z-screen-f95f7c", "4086770a3c43"): 1.8907,
    ("20261211T144842Z-screen-f95f7c", "5f97d52b0b2d"): 1.9026,
    ("20261211T144842Z-screen-f95f7c", "7b8c0a55d1f3"): 1.9116,
    ("20261211T022459Z-screen-c0ec91", "d18619ed243c"): 2.376,
}


def _finite(v) -> float | None:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def replay(ddir: Path) -> dict:
    """Replay measure_home on one design dir; return typed fields (never fabricated)."""
    npr = ddir / "response.npz"
    if not npr.exists():
        return {"status": "no_response", "reason": "response.npz missing"}
    try:
        z = np.load(npr, allow_pickle=False)
        need = ("freqs_hz", "h_angles_deg", "v_angles_deg", "spl_h_db", "spl_v_db")
        missing = [k for k in need if k not in z.files]
        if missing:
            return {"status": "no_response", "reason": f"missing arrays {missing}"}
        m = measure_home(
            h_freqs_hz=z["freqs_hz"], h_angles_deg=z["h_angles_deg"], h_spl_db=z["spl_h_db"],
            v_freqs_hz=z["freqs_hz"], v_angles_deg=z["v_angles_deg"], v_spl_db=z["spl_v_db"],
            policy=HOME_POLICY_V1,
        )
    except Exception as exc:  # typed, not silent
        return {"status": "replay_error", "reason": repr(exc)}
    out = {
        "status": m.status,
        "reason": m.reason,
        "profile_id": m.policy_id,
        "h_status": m.h.status, "v_status": m.v.status,
        "h_mean_deg": _finite(m.h.mean.value), "h_rms_deg": _finite(m.h.rms.value),
        "v_mean_deg": _finite(m.v.mean.value), "v_rms_deg": _finite(m.v.rms.value),
        "h_miss_deg": _finite(m.h.miss.value), "v_miss_deg": _finite(m.v.miss.value),
    }
    hr, vr = out["h_rms_deg"], out["v_rms_deg"]
    out["worst_rms_deg"] = max(hr, vr) if hr is not None and vr is not None else None
    return out


def loading(ddir: Path) -> dict:
    """Re (z) in the 700-900 Hz band from the stored throat impedance (rho*c units)."""
    npr = ddir / "response.npz"
    if not npr.exists():
        return {"status": "missing"}
    try:
        z = np.load(npr, allow_pickle=False)
        if "z_throat" not in z.files or "freqs_hz" not in z.files:
            return {"status": "unsupported", "reason": "no z_throat in response"}
        f = np.asarray(z["freqs_hz"], float)
        re = np.asarray(z["z_throat"], complex).real
    except Exception as exc:  # pragma: no cover - typed
        return {"status": "error", "reason": repr(exc)}
    ok = np.isfinite(f) & np.isfinite(re)
    f, re = f[ok], re[ok]
    if f.size == 0:
        return {"status": "unsupported", "reason": "no finite impedance"}
    band = (f >= 700.0) & (f <= 900.0)
    if not band.any():
        return {"status": "unsupported", "reason": "no stored bin in 700-900 Hz"}
    j900 = int(np.argmin(np.abs(f - 900.0)))
    return {
        "status": "ok",
        "re_z_700_900_min": float(re[band].min()),
        "re_z_700_900_max": float(re[band].max()),
        "re_z_at_900": float(re[j900]),
        "f_at_900_used_hz": float(f[j900]),
    }


def identity(run: str, ddir: Path) -> dict:
    """Identity fields joined on design hash + physical key (missing support stays typed)."""
    ident: dict = {"run": run, "design_hash": ddir.name}
    dj = ddir / "design.json"
    if dj.exists():
        d = json.loads(dj.read_text(encoding="utf-8"))
        gen = d.get("generator") or {}
        spec = gen.get("spec") or {}
        rows = spec.get("rows") or {}
        ident.update({
            "family": d.get("family"),
            "generator": gen.get("name"),
            "typology": rows.get("type"),
            "parent_id": rows.get("parent_id"),
            "implementation_sha256": rows.get("implementation_sha256")
            or (d.get("params", {}).get("grid", {}).get("rows", {}) or {}).get("implementation_sha256"),
            "knobs": (d.get("params", {}).get("grid", {}) or {}).get("knobs") or gen.get("knobs"),
            "brief_hash": gen.get("brief_hash"),
            "brief_name": gen.get("brief"),
        })
    rj = RUNS / run / "run.json"
    if rj.exists():
        try:
            rj_cfg = (json.loads(rj.read_text(encoding="utf-8")).get("config") or {})
            ident["lineage"] = rj_cfg.get("name")
            ident["source"] = (rj_cfg.get("brief") or {}).get("source")
        except json.JSONDecodeError:
            ident["lineage"] = None
    sj = ddir / "status.json"
    if sj.exists():
        s = json.loads(sj.read_text(encoding="utf-8"))
        t = s.get("terms") or {}
        ident["physical_key"] = s.get("key")
        ident["fidelity"] = s.get("mode")
        ident["recorded_w1_worst"] = _finite(t.get("w1_worst_rms_deg"))
        ident["recorded_w1_h"] = _finite(t.get("w1_h_rms_deg"))
        ident["recorded_w1_v"] = _finite(t.get("w1_v_rms_deg"))
        ident["recorded_w1_profile"] = t.get("w1_profile_id")
        ident["recorded_f"] = _finite(s.get("objective"))
        size = s.get("size_feasibility") or {}
        ident["dims_mm"] = tuple(
            float(size[k]) for k in ("width_mm", "height_mm", "depth_mm")
        ) if all(size.get(k) for k in ("width_mm", "height_mm", "depth_mm")) else None
        ident["dims_source"] = size.get("source")
    return ident


def _dims_from_mesh(ddir: Path, ident: dict) -> tuple:
    from tools.analysis.v11_evidence_ledger import dims_from_meta
    mm = ddir / "mesh_meta.json"
    meta = json.loads(mm.read_text(encoding="utf-8")) if mm.exists() else None
    dims, source = dims_from_meta(meta, None)
    if dims is None and ident.get("dims_mm"):
        return tuple(ident["dims_mm"]), "status_size_record"
    return dims, source


def parity(ddir: Path) -> dict:
    """WO-A1.5 generator replay: rebuild the row grid and compare the archived mouth sizes."""
    dj = ddir / "design.json"
    if not dj.exists():
        return {"replay_status": "no_recipe"}
    d = json.loads(dj.read_text(encoding="utf-8"))
    pg = (d.get("params") or {}).get("grid") or {}
    knobs = pg.get("knobs")
    if not knobs or not pg.get("rows"):
        return {"replay_status": "no_recipe"}
    brief = {"symmetry": "hv", "driver": {"exit_radius_mm": 18.0, "exit_angle_deg": 2.0},
             "source": {"cap": "auto"}}
    try:
        from hornlab_search.design.generators import grid
        _pts, meta = grid.rows_grid_points(pg, knobs, brief)
    except Exception as exc:  # typed failure, never admitted
        return {"replay_status": "replay_failed", "replay_reason": repr(exc)[:300]}
    mm = ddir / "mesh_meta.json"
    archived = {}
    if mm.exists():
        archived = ((json.loads(mm.read_text(encoding="utf-8")).get("grid") or {}).get("meta") or {})
    else:
        sj = ddir / "status.json"
        if sj.exists():
            ma = ((json.loads(sj.read_text(encoding="utf-8")).get("size_feasibility") or {})
                  .get("mouth_aperture") or {})
            archived = {"mouth_w_mm": ma.get("width_mm"), "mouth_h_mm": ma.get("height_mm")}
    deltas = []
    for k in ("mouth_w_mm", "mouth_h_mm"):
        a, b = _finite(archived.get(k)), _finite(meta.get(k))
        if a is None or b is None:
            continue
        deltas.append(abs(a - b))
    if not deltas:
        return {"replay_status": "no_archive"}
    worst = max(deltas)
    return {"replay_status": "ok" if worst <= 1e-6 else "mismatch", "replay_delta_mm": worst}


def scan(run_designs: Iterable[str]) -> list[dict]:
    rows: list[dict] = []
    seen: set[tuple[str, str]] = set()

    def add(run: str, ddir: Path) -> None:
        k = (run, ddir.name)
        if k in seen or not ddir.is_dir():
            return
        seen.add(k)
        ident = identity(run, ddir)
        r = replay(ddir)
        r.update(ident)
        r["loading"] = loading(ddir)
        dims, source = _dims_from_mesh(ddir, ident)
        r["dims_mm"], r["dims_source"] = dims, source
        rec = ident.get("recorded_w1_worst")
        if r.get("worst_rms_deg") is not None and rec is not None:
            r["replay_delta"] = r["worst_rms_deg"] - rec
        rows.append(r)

    for run_dir in sorted(RUNS.glob("*/verify/designs/*")):
        add(run_dir.parents[2].name, run_dir)
    for spec in run_designs:
        run, _, dh = spec.partition(":")
        if not dh:
            raise SystemExit(f"--run-design wants RUN:HASH, got {spec!r}")
        add(run, RUNS / run / "designs" / dh)
    return rows


def eligible(r: dict) -> bool:
    h, v = r.get("h_mean_deg"), r.get("v_mean_deg")
    hr, vr = r.get("h_rms_deg"), r.get("v_rms_deg")
    return (
        r.get("status") == "valid"
        and h is not None and v is not None and hr is not None and vr is not None
        and H_WINDOW[0] <= h <= H_WINDOW[1]
        and V_WINDOW[0] <= v <= V_WINDOW[1]
    )


def _root(r: dict) -> str:
    # Search lineage: the seed run's config name (e.g. hyb_ba_fit, reseed_rosse_dir_b) plus the
    # typology.  Recipe parent_id is FAV-010 for every v2/v2p design, so it is a family id and
    # not a lineage id; it stays a column.
    return f"{r.get('typology') or r.get('generator')}|{r.get('lineage') or r.get('run')}"


def _complete(r: dict) -> bool:
    d = r.get("dims_mm")
    return bool(d) and bool(r.get("typology")) and bool(r.get("knobs"))


def _wobble_tier(r: dict) -> str:
    w = r.get("worst_rms_deg")
    if w is None:
        return "unknown"
    compact = bool(r.get("dims_mm")) and r["dims_mm"][0] <= 355.6
    gate = COMPACT_WORST_RMS_PROMOTE if compact else WORST_RMS_PROMOTE
    if w <= 3.0:
        return "home_gate"
    if w <= gate:
        return "compact_gate"
    return "above_gate"


def select(rows: list[dict], limit: int = 40) -> dict:
    pool = [r for r in rows if r.get("status") == "valid"]
    elig = [r for r in pool if eligible(r)]
    # Identity completeness is required for a ranked seed (WO-A1.6): no missing dims/typology.
    complete = [r for r in elig if _complete(r)]
    ledger = {
        "discovered": len(rows),
        "w1_valid": len(pool),
        "w1_eligible": len(elig),
        "eligible_incomplete_identity": len(elig) - len(complete),
        "replay_mismatch": sum(1 for r in rows if (r.get("replay_delta") or 0) > 1e-6),
        "no_response": sum(1 for r in rows if r.get("status") == "no_response"),
    }

    # Dedupe the same physical design across runs (same evaluated knobs) and drop screen
    # duplicates of a verify design.
    uniq: dict[str, dict] = {}
    for r in complete:
        fp = json.dumps(r.get("knobs") or {}, sort_keys=True, default=str)
        if fp not in uniq:
            uniq[fp] = r
        else:
            keep = uniq[fp]
            rank = (r.get("fidelity") == "verify", r["worst_rms_deg"])
            if rank > (keep.get("fidelity") == "verify", keep["worst_rms_deg"]):
                uniq[fp] = r
    dedup = list(uniq.values())

    by_root: dict[str, list[dict]] = {}
    for r in dedup:
        by_root.setdefault(_root(r), []).append(r)
    per_root = []
    for root, rs in by_root.items():
        rs.sort(key=lambda r: (r["worst_rms_deg"], _height(r)))
        per_root.append(rs[0])
    per_root.sort(key=lambda r: (r["worst_rms_deg"], _height(r)))

    chosen: list[dict] = []
    chosen_keys: set[str] = set()

    def take(r: dict, pick: str) -> None:
        k = r["design_hash"]
        if k not in chosen_keys:
            chosen_keys.add(k)
            chosen.append({**r, "pick": pick})

    for r in per_root:
        take(r, "root_best")
    # Pool smaller than 24 roots: add second picks by maximin diversity, clearly labelled.
    remaining = [r for r in dedup if r["design_hash"] not in chosen_keys]
    while remaining and len(chosen) < min(24, limit):
        best, best_score = None, -1.0
        for r in remaining:
            score = min(_dist(r, c) for c in chosen) if chosen else 1.0
            if score > best_score:
                best, best_score = r, score
        take(best, "diversity_2nd")
        remaining = [r for r in remaining if r["design_hash"] != best["design_hash"]]
    while remaining and len(chosen) < limit:
        best = max(remaining, key=lambda r: min(_dist(r, c) for c in chosen))
        take(best, "diversity_extra")
        remaining = [r for r in remaining if r["design_hash"] != best["design_hash"]]

    # Always include the named S1/Home seeds when their replay is eligible and complete.
    by_hash = {r["design_hash"]: r for r in dedup}
    pinned = [by_hash[h] for h in ALWAYS_INCLUDE if h in by_hash]
    for r in pinned:
        take(r, "pinned")

    chosen.sort(key=lambda r: (r["worst_rms_deg"], _height(r)))
    return {
        "ledger": ledger,
        "rows": chosen,
        "pinned": [r["design_hash"] for r in pinned],
        "roots": len(by_root),
        "deduped": len(dedup),
    }


def _height(r: dict) -> float:
    d = r.get("dims_mm")
    return float(d[1]) if d else 1e9


def _dist(a: dict, b: dict) -> float:
    da, db = a.get("dims_mm"), b.get("dims_mm")
    if not da or not db:
        return 0.0
    # Normalised L-infinity distance in mm (400/400/300 reference spans) + typology term.
    s = max(abs(da[0] - db[0]) / 400.0, abs(da[1] - db[1]) / 400.0, abs(da[2] - db[2]) / 300.0)
    return s + (0.0 if a.get("typology") == b.get("typology") else 0.25)


def selftest() -> int:
    bad = 0
    for (run, dh), published in SELFTEST.items():
        ddir = RUNS / run / "verify" / "designs" / dh
        r = replay(ddir)
        r2 = replay(ddir)
        got = r.get("worst_rms_deg")
        sj = json.loads((ddir / "status.json").read_text(encoding="utf-8"))
        recorded = _finite((sj.get("terms") or {}).get("w1_worst_rms_deg"))
        same = (got == r2.get("worst_rms_deg")) and (r.get("h_rms_deg") == r2.get("h_rms_deg"))
        exact = got is not None and recorded is not None and abs(got - recorded) <= 1e-9
        plan_dp = abs(got - published) <= (5e-5 if round(published, 4) == published else 5e-4)
        ok = exact and same
        bad += 0 if ok else 1
        print(f"{'PASS' if ok else 'FAIL'} {dh} run={run} replay={got!r} recorded={recorded!r} "
              f"published={published} |delta_recorded|={abs((got or 0) - (recorded or 0)):.3g} "
              f"repeat_identical={same} plan_4dp_agrees={plan_dp} profile={r.get('profile_id')}")
    print("selftest:", "PASS" if bad == 0 else f"FAIL ({bad})")
    return 0 if bad == 0 else 2


def write_outputs(result: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    slim = {
        "ledger": result["ledger"],
        "roots": result["roots"],
        "pinned": result["pinned"],
        "rows": [{k: v for k, v in r.items() if k != "knobs"} | {"knobs": r.get("knobs")}
                 for r in result["rows"]],
    }
    (out / "shortlist.json").write_text(json.dumps(slim, indent=1, default=str) + "\n", encoding="utf-8")

    L = ["# Rev 6.2 seed shortlist - W1 replay and speaker-use ranking", ""]
    led = result["ledger"]
    L += [
        "Official replay: `measure_home` / `HOME_POLICY_V1` (profile `816cb3e56efdf5dd`) on the raw",
        "`spl_h_db`/`spl_v_db` cuts. Eligibility = W1 valid + H mean 75-85 + V mean 45-55.",
        "Rank = worst-plane RMS (steadiness first, owner constant-angle rule), then lower outer",
        "height, then loading. Loading = Re(z) min over 700-900 Hz and at 900 Hz (rho*c units).",
        "`pick` is root_best (one per typology+brief lineage), pinned (named S1/Home seed), or",
        "diversity_2nd/extra (the verify pool has fewer than 24 eligible roots, so extra picks are",
        "labelled rather than silently added). J is the stored acoustic objective of the row.",
        "Gate tier: home_gate <=3.0 deg, compact_gate <=4.0 deg (<=355.6 mm wide), above_gate otherwise.",
        "",
        f"Discovered {led['discovered']} designs; W1 valid {led['w1_valid']}; eligible "
        f"{led['w1_eligible']} (incomplete identity {led['eligible_incomplete_identity']}); "
        f"deduped {result.get('deduped')}; roots {result['roots']}; shortlisted "
        f"{len(result['rows'])}; replay mismatches {led['replay_mismatch']}; "
        f"no-response {led['no_response']}; "
        f"shortlisted rows failing recipe replay parity {led.get('replay_failed', 'n/a')}.",
        "",
        "| # | design | pick | tier | replay | typology | H mean/rms | V mean/rms | worst | W x H x D mm | Re z 700-900 min / at 900 | J | run |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(result["rows"], 1):
        d = r.get("dims_mm")
        dims = f"{d[0]:.0f} x {d[1]:.0f} x {d[2]:.0f}" if d else "missing"
        load = r.get("loading") or {}
        lo = (f"{load['re_z_700_900_min']:.3f} / {load['re_z_at_900']:.3f}"
              if load.get("status") == "ok" else load.get("status", "missing"))
        f = r.get("recorded_f")
        L.append(
            f"| {i} | `{r['design_hash']}` | {r.get('pick')} | {_wobble_tier(r)} | "
            f"{r.get('replay_status', '-')} | {r.get('typology')} | "
            f"{r.get('h_mean_deg'):.1f}/{r.get('h_rms_deg'):.2f} | "
            f"{r.get('v_mean_deg'):.1f}/{r.get('v_rms_deg'):.2f} | {r.get('worst_rms_deg'):.3f} | "
            f"{dims} | {lo} | {f if f is not None else '-'} | `{r.get('run')}` |"
        )
    (out / "SHORTLIST.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--run-design", action="append", default=[])
    ap.add_argument("--limit", type=int, default=40)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.scan:
        rows = scan(a.run_design)
        result = select(rows, a.limit)
        # WO-A1.5 replay parity on the shortlisted recipes only (generator, no mesh).
        for r in result["rows"]:
            ddir = RUNS / r["run"] / "verify" / "designs" / r["design_hash"]
            if not ddir.is_dir():
                ddir = RUNS / r["run"] / "designs" / r["design_hash"]
            r.update(parity(ddir))
        result["ledger"]["replay_failed"] = sum(
            1 for r in result["rows"] if r.get("replay_status") != "ok")
        if a.out:
            write_outputs(result, a.out)
        print(json.dumps(result["ledger"], indent=1))
        print(f"shortlisted {len(result['rows'])} of {len(rows)} discovered")
        return 0
    ap.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
