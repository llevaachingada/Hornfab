"""CLI: ``python -m hornlab_search.explorer {build,status,query,detail}`` (read-only on sources).

Query fields are the same flat ``key=value`` pairs the GUI sends, e.g.::

    python -m hornlab_search.explorer query w_max=500 h_max=300 sort=canonical_j page_size=5
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .build import DEFAULT_LEDGER, DEFAULT_OUT, build
from .query import QueryError, load_snapshot, meta, observation_detail, proposals, run_query


def _params(pairs: list[str]) -> dict:
    out: dict[str, list[str]] = {}
    for p in pairs:
        if "=" not in p:
            raise SystemExit(f"expected key=value, got {p!r}")
        k, v = p.split("=", 1)
        out.setdefault(k, []).append(v)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="hornlab_search.explorer")
    ap.add_argument("--root", default=".", help="repo root (default: cwd)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="build + atomically publish a snapshot from the V11 ledger")
    b.add_argument("--ledger", default=str(DEFAULT_LEDGER))
    b.add_argument("--out", default=str(DEFAULT_OUT))
    b.add_argument("--limit", type=int, default=None)
    b.add_argument("--no-ledger", action="store_true", help="archive only, no V11 score overlay")
    b.add_argument("--no-mesh-backfill", action="store_true", help="skip mesh.msh size recovery")
    sub.add_parser("status")
    lv = sub.add_parser("live", help="incremental live index (WP2): sweep, serve, status or seal")
    lv.add_argument("--once", action="store_true", help="one folder sweep (default)")
    lv.add_argument("--serve", action="store_true", help="sweep until stopped: active/10 s, folders/60 s, full/day")
    lv.add_argument("--status", action="store_true", help="print the state table from the database")
    lv.add_argument("--seal", action="store_true", help="publish an immutable generation from the sources")
    lv.add_argument("--backfill-features", action="store_true",
                    help="derive response features for indexed rows that have a stored response and no blob")
    lv.add_argument("--workers", type=int, default=4,
                    help="feature derivation processes (backfill only; a pool starts above 500 rows)")
    lv.add_argument("--sweeps", type=int, default=None, help="stop after N sweeps (serve only)")
    lv.add_argument("--db", default=None, help="database path (default: <root>/runs/explorer/live.db)")
    lv.add_argument("--since", type=int, default=None, help="count rows added after this revision")
    lv.add_argument("--root", default=argparse.SUPPRESS, help="repo root (default: cwd)")
    pp = sub.add_parser("proposals", help="recorded study proposals (never observations)")
    pp.add_argument("pairs", nargs="*")
    qp = sub.add_parser("query")
    qp.add_argument("pairs", nargs="*")
    qp.add_argument("--full", action="store_true", help="print the whole JSON response")
    dp = sub.add_parser("detail")
    dp.add_argument("key")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    if a.cmd == "live":
        from . import live as LV
        db = Path(a.db) if a.db else None
        if a.status:
            idx = LV.LiveIndex(root, db_path=db).open(writable=False)
            try:
                print(json.dumps(idx.status(since_revision=a.since), indent=1, default=str))
            finally:
                idx.close()
            return 0
        if a.backfill_features:
            idx = LV.LiveIndex(root, db_path=db).open()
            try:
                print(json.dumps(idx.backfill_features(workers=a.workers), indent=1, default=str))
            finally:
                idx.close()
            return 0
        if a.serve:
            reports = LV.run_forever(root, db_path=db, stop_after=a.sweeps)
            print(json.dumps(reports, indent=1, default=str))
            return 0
        idx = LV.LiveIndex(root, db_path=db).open()
        try:
            if a.seal:
                print(json.dumps(idx.seal(), indent=1, default=str))
            else:
                print(json.dumps(idx.sweep(level="folders"), indent=1, default=str))
                print(json.dumps(idx.accounting(), indent=1, default=str))
        finally:
            idx.close()
        return 0
    if a.cmd == "build":
        man = build(root, None if a.no_ledger else Path(a.ledger), Path(a.out), limit=a.limit,
                    mesh_backfill=not a.no_mesh_backfill,
                    progress=lambda s: print("  scanned", s, file=sys.stderr, flush=True))
        print(json.dumps(man, indent=1))
        return 0
    snap = load_snapshot(root)
    if a.cmd == "status":
        m = meta(snap)
        m.pop("sort_keys")
        print(json.dumps(m, indent=1))
        return 0
    if a.cmd == "proposals":
        print(json.dumps(proposals(snap, _params(a.pairs)), indent=1, default=str))
        return 0
    if a.cmd == "detail":
        print(json.dumps(observation_detail(snap, a.key), indent=1, default=str))
        return 0
    try:
        r = run_query(snap, _params(a.pairs))
    except QueryError as exc:
        print(f"invalid query: {exc}", file=sys.stderr)
        return 2
    if a.full:
        print(json.dumps(r, indent=1, default=str))
        return 0
    print(f"generation {r['generation']}  query {r['query_hash']}  {r['latency_ms']} ms")
    for s in r["funnel"]:
        print(f"  {s['remaining']:>6}  {s['stage']}")
    print("counts", json.dumps(r["counts"]))
    if r["unknown_reasons"]:
        print("unknown", json.dumps(r["unknown_reasons"]))
    rk = r["ranking"]
    print(f"rank by {rk['label']} ({rk['better']} is better)")
    for row in r["rows"]:
        d = row["dims_mm"] or [None] * 3
        c = row.get("corridor") or {}
        print(f"  #{row['rank']:<4} {row['sort_value'] if row['sort_value'] is None else round(row['sort_value'], 4)!s:>9}"
              f"  {row['family'] or '?':<22} {row['method'] or '?':<22} {row['tier']:<6}"
              f"  {'x'.join('?' if v is None else f'{v:.0f}' for v in d):>13} mm"
              f"  {'frac=%.2f band=%.2f worst=%.1f' % (c['frac'], c['wfrac_band'], c['worst_dev']) if 'frac' in c else ''}"
              f"  {row['key']}")
    if r["scatter"]:
        s = r["scatter"]
        print(f"pareto {s['x']} vs {s['y']}: {s['n_pareto']} of {s['n_plotted']} non-dominated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
