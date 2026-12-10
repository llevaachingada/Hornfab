r"""Mesh-parity replay of saved ``rows_bb_v1`` designs -> evidence for the replay allow-list (CPU).

Owner decision 2026-11-29 ("registry + replay allow-list"): an older ``rows_bb_v1`` implementation
digest may be accepted by ``cd_backbone_rows_family`` ONLY if every saved design carrying it
rebuilds, at the current checkout, a mesh that is BYTE-IDENTICAL to the ``mesh.msh`` saved beside
it. This tool proves (or refutes) that, per digest.

2026-12-10 extension (P0 nested parity): the scan also covers wrapper designs whose **nested
parent** rows block is ``rows_bb_v1`` (currently ``beak_v1``). The allow-list is keyed by the
``rows_bb_v1`` digest, including a nested parent; a wrapper's own digest is never allow-listed
here. A design with more than one ``rows_bb_v1`` digest is reported ``ambiguous`` and is not
rebuilt.

For every ``<runs-root>/**/designs/*/design.json`` that carries a ``rows_bb_v1`` block:
  * load the run's own config.yaml (embedded brief) and mode (screen/verify from the run name);
  * rebuild the mesh through ``mesh.build._build_grid_mesh`` (NO cache) with every saved
    ``rows_bb_v1`` digest in that design temporarily accepted;
  * compare sha256(new mesh.msh) with sha256(saved mesh.msh).

``--inventory`` is read-only and never imports the mesher: it prints counts by design kind and by
``rows_bb_v1`` digest. It is the safe pre-flight while a campaign owns the runtime.

``--write-allowlist`` adds each non-current digest whose designs are ALL identical (and >= 1) to
``rows_bb_v1_replay_allowlist.json``. It never removes entries and never adds a failing or
ambiguous digest. Run it only on an idle queue with native execution authorized.

    .venv\Scripts\python.exe -B -m tools.geometry.rows_bb_replay_parity [--runs-root PATH] `
        [--inventory] [--limit N] [--write-allowlist]
"""
import argparse
import hashlib
import json
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/evidence/rows_bb_replay_2026-11-29"
ALLOW = ROOT / "hornlab_search/design/generators/rows_bb_v1_replay_allowlist.json"
ROWS_KIND = "rows_bb_v1"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _rows_blocks(rows):
    """Yield every rows block reachable through ``parent_rows`` (cycle-safe)."""
    stack = [rows]
    seen = set()
    while stack:
        block = stack.pop()
        if not isinstance(block, dict) or id(block) in seen:
            continue
        seen.add(id(block))
        yield block
        parent = block.get("parent_rows")
        if isinstance(parent, dict):
            stack.append(parent)


def _rows_bb_digests(design) -> list[str]:
    """Every implementation digest of a ``rows_bb_v1`` block in this design (top or nested)."""
    grid = (design.get("params") or {}).get("grid") or {}
    rows = grid.get("rows") or {}
    out = set()
    for block in _rows_blocks(rows):
        if block.get("type") == ROWS_KIND:
            digest = block.get("implementation_sha256")
            if isinstance(digest, str) and digest:
                out.add(digest)
    return sorted(out)


def _top_kind(design) -> str:
    grid = (design.get("params") or {}).get("grid") or {}
    return str((grid.get("rows") or {}).get("type") or "unknown")


def saved_designs(runs_root):
    """(design_json, payload, top_kind, rows_bb_digests) for every design carrying rows_bb_v1."""
    out = []
    for dj in sorted(Path(runs_root).glob("**/designs/*/design.json")):
        try:
            d = json.loads(dj.read_text(encoding="utf-8"))
        except Exception:
            continue
        digests = _rows_bb_digests(d)
        if digests:
            out.append((dj, d, _top_kind(d), digests))
    return out


def _run_dir(design_dir: Path) -> Path | None:
    """Nearest ancestor holding the run's config.yaml (supports nested night result dirs)."""
    path = design_dir.parent
    while True:
        if (path / "config.yaml").is_file():
            return path
        if path.parent == path:
            return None
        path = path.parent


def _inventory(designs) -> dict:
    from collections import Counter

    by_kind = Counter()
    by_digest = Counter()
    multi = 0
    for _dj, _d, kind, digests in designs:
        by_kind[kind] += 1
        if len(digests) != 1:
            multi += 1
        for digest in digests:
            by_digest[digest] += 1
    return {"designs": len(designs), "by_kind": dict(by_kind),
            "by_rows_bb_digest": dict(by_digest), "multi_digest_designs": multi}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs-root", default=str(ROOT / "runs"),
                    help="archive root to scan (read-only); default <checkout>/runs")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--inventory", action="store_true",
                    help="read-only counts by kind/digest; never imports the mesher")
    ap.add_argument("--write-allowlist", action="store_true")
    a = ap.parse_args(argv)
    runs_root = Path(a.runs_root)
    designs = saved_designs(runs_root)
    if a.inventory:
        print(json.dumps(_inventory(designs), indent=1, sort_keys=True))
        return 0

    from hornlab_search.config import load_config, mesh_spec
    from hornlab_search.design.generators import cd_backbone_rows_family as R
    from hornlab_search.design.generators import rim_beak_family as RB
    from hornlab_search.mesh import build as B
    from hornlab_search.types import Design

    current = R.implementation_digest()
    if a.limit:
        designs = designs[:a.limit]
    rows, cfg_cache = [], {}
    real_accepted = R.accepted_digests
    t0 = time.time()
    for i, (dj, d, kind, digests) in enumerate(designs):
        ddir = dj.parent
        run = _run_dir(ddir)
        rec = {"design": str(ddir.relative_to(runs_root)).replace("\\", "/"),
               "kind": kind, "rows_bb_digests": digests}
        if len(digests) != 1:
            rec.update(verdict="ambiguous_rows_bb_digest")
            rows.append(rec)
            print(f"[{i + 1}/{len(designs)}] {rec['design']} ambiguous", flush=True)
            continue
        dig = digests[0]
        rec["digest"] = dig
        top = (d.get("params", {}).get("grid", {}).get("rows") or {})
        if kind == "beak_v1":
            rec["wrapper_digest_current"] = (
                top.get("implementation_sha256") == RB.implementation_digest())
        saved = ddir / "mesh.msh"
        if not saved.exists():
            rec.update(verdict="no_saved_mesh")
            rows.append(rec)
            continue
        if run is None:
            rec.update(verdict="REBUILD_FAILED", error="no run config.yaml above the design dir")
            rows.append(rec)
            continue
        mode = "verify" if "-verify-" in run.name else ("finalist" if "-finalist-" in run.name else "screen")
        try:
            if run not in cfg_cache:
                cfg_cache[run] = load_config(run / "config.yaml")
            cfg = cfg_cache[run]
            R.accepted_digests = lambda *args, **kwargs: {R.implementation_digest(), *digests}
            with tempfile.TemporaryDirectory() as td:
                res = B._build_grid_mesh(Design(d["family"], d["params"]), mesh_spec(mode, cfg), cfg,
                                         Path(td), mode=mode, mounting=B.mounting_of(cfg))
                new = sha(Path(res.path))
            old = sha(saved)
            rec.update(mode=mode, saved_mesh_sha256=old, rebuilt_mesh_sha256=new,
                       verdict="identical" if new == old else "DIFFERENT")
        except Exception as exc:  # noqa: BLE001 - record and continue
            rec.update(verdict="REBUILD_FAILED", error=f"{type(exc).__name__}: {str(exc)[:200]}")
        finally:
            R.accepted_digests = real_accepted
        rows.append(rec)
        print(f"[{i + 1}/{len(designs)}] {rec['design']} {kind} {dig[:8]} {rec['verdict']} "
              f"({time.time() - t0:.0f}s)", flush=True)

    summary = {}
    for r in rows:
        key = r.get("digest")
        if key is None:
            continue
        s = summary.setdefault(key, {"n": 0, "identical": 0, "different": 0,
                                     "failed": 0, "no_mesh": 0, "ambiguous": 0})
        s["n"] += 1
        verdict = {"identical": "identical", "DIFFERENT": "different",
                   "REBUILD_FAILED": "failed", "no_saved_mesh": "no_mesh"}.get(r["verdict"])
        if verdict is None:
            s["ambiguous"] += 1
        else:
            s[verdict] += 1
    OUT.mkdir(parents=True, exist_ok=True)
    doc = {"current_digest": current, "runs_root": str(runs_root), "partial": bool(a.limit),
           "summary": summary, "designs": rows,
           "rule": "a rows_bb_v1 digest (top-level or nested parent) is allow-listed only if n >= 1 "
                   "and every design with a saved mesh rebuilds byte-identically "
                   "(no different, no failed, no ambiguous)"}
    (OUT / ("parity_partial.json" if a.limit else "parity.json")).write_text(
        json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=1))
    if a.write_allowlist:
        if a.limit:
            raise SystemExit("--write-allowlist needs a full run (no --limit)")
        allow = json.loads(ALLOW.read_text()) if ALLOW.exists() else {"accepted": {}}
        for dig, s in summary.items():
            if dig == current:
                continue
            if s["identical"] >= 1 and s["different"] == 0 and s["failed"] == 0 and s["ambiguous"] == 0:
                allow["accepted"][dig] = {
                    "parity": "all_meshes_identical", "n_identical": s["identical"],
                    "n_without_saved_mesh": s["no_mesh"],
                    "evidence": "docs/evidence/rows_bb_replay_2026-11-29/parity.json",
                    "checked_against_digest": current, "date": time.strftime("%Y-%m-%d")}
                print(f"allow-listed {dig[:16]}")
            else:
                print(f"NOT allow-listed {dig[:16]}: {s}")
        ALLOW.write_text(json.dumps(allow, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
