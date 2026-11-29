r"""Mesh-parity replay of saved rows_bb_v1 designs -> evidence for the rows_bb_v1 replay allow-list (CPU).

Owner decision 2026-11-29 ("registry + replay allow-list"): an older rows_bb_v1 implementation digest may be
accepted by cd_backbone_rows_family ONLY if every saved design carrying it rebuilds, at the current checkout, a mesh
that is BYTE-IDENTICAL to the mesh.msh saved beside it. This tool proves (or refutes) that, per digest.

For every runs/*/designs/*/design.json whose grid rows.type is rows_bb_v1:
  * load the run's own config.yaml (embedded brief) and mode (screen/verify from the run name / mesh_meta);
  * rebuild the mesh through mesh.build._build_grid_mesh (NO cache) with that digest temporarily accepted;
  * compare sha256(new mesh.msh) with sha256(saved mesh.msh).
Writes docs/evidence/rows_bb_replay_2026-11-29/parity.json (per design) + summary per digest, and, with --write-allowlist,
adds each digest whose designs are ALL identical (and >= 1) to
hornlab_search/design/generators/rows_bb_v1_replay_allowlist.json (never removes entries; never adds a failing digest).

    .venv\Scripts\python.exe -B -m tools.geometry.rows_bb_replay_parity [--limit N] [--write-allowlist]
"""
import argparse
import glob
import hashlib
import json
import shutil
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/evidence/rows_bb_replay_2026-11-29"
ALLOW = ROOT / "hornlab_search/design/generators/rows_bb_v1_replay_allowlist.json"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def saved_designs():
    out = []
    for dj in sorted(glob.glob(str(ROOT / "runs/*/designs/*/design.json"))):
        try:
            d = json.loads(Path(dj).read_text(encoding="utf-8"))
            g = d["params"]["grid"]
        except Exception:
            continue
        if isinstance(g, dict) and (g.get("rows") or {}).get("type") == "rows_bb_v1":
            out.append((Path(dj), d))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--write-allowlist", action="store_true")
    a = ap.parse_args(argv)
    from hornlab_search.config import load_config, mesh_spec
    from hornlab_search.design.generators import cd_backbone_rows_family as R
    from hornlab_search.mesh import build as B
    from hornlab_search.types import Design

    current = R.implementation_digest()
    designs = saved_designs()
    if a.limit:
        designs = designs[:a.limit]
    rows, cfg_cache = [], {}
    real_accepted = R.accepted_digests
    t0 = time.time()
    for i, (dj, d) in enumerate(designs):
        ddir = dj.parent
        run = ddir.parents[1]
        dig = d["params"]["grid"]["rows"]["implementation_sha256"]
        rec = {"design": str(ddir.relative_to(ROOT)).replace("\\", "/"), "digest": dig}
        saved = ddir / "mesh.msh"
        if not saved.exists():
            rec.update(verdict="no_saved_mesh")
            rows.append(rec)
            continue
        mode = "verify" if "-verify-" in run.name else ("finalist" if "-finalist-" in run.name else "screen")
        try:
            if run not in cfg_cache:
                cfg_cache[run] = load_config(run / "config.yaml")
            cfg = cfg_cache[run]
            R.accepted_digests = lambda dig=dig: {R.implementation_digest(), dig}
            with tempfile.TemporaryDirectory() as td:
                res = B._build_grid_mesh(Design(d["family"], d["params"]), mesh_spec(mode, cfg), cfg, Path(td),
                                         mode=mode, mounting=B.mounting_of(cfg))
                new = sha(Path(res.path))
            old = sha(saved)
            rec.update(mode=mode, saved_mesh_sha256=old, rebuilt_mesh_sha256=new,
                       verdict="identical" if new == old else "DIFFERENT")
        except Exception as exc:                      # noqa: BLE001  record and continue
            rec.update(verdict="REBUILD_FAILED", error=f"{type(exc).__name__}: {str(exc)[:200]}")
        finally:
            R.accepted_digests = real_accepted
        rows.append(rec)
        print(f"[{i + 1}/{len(designs)}] {rec['design']} {dig[:8]} {rec['verdict']} ({time.time() - t0:.0f}s)", flush=True)
    summary = {}
    for r in rows:
        s = summary.setdefault(r["digest"], {"n": 0, "identical": 0, "different": 0, "failed": 0, "no_mesh": 0})
        s["n"] += 1
        key = {"identical": "identical", "DIFFERENT": "different", "REBUILD_FAILED": "failed",
               "no_saved_mesh": "no_mesh"}[r["verdict"]]
        s[key] += 1
    OUT.mkdir(parents=True, exist_ok=True)
    doc = {"current_digest": current, "partial": bool(a.limit), "summary": summary, "designs": rows,
           "rule": "a digest is allow-listed only if n >= 1 and every design with a saved mesh rebuilds byte-identically "
                   "(no different, no failed)"}
    (OUT / ("parity_partial.json" if a.limit else "parity.json")).write_text(json.dumps(doc, indent=1) + "\n",
                                                                               encoding="utf-8")
    print(json.dumps(summary, indent=1))
    if a.write_allowlist:
        if a.limit:
            raise SystemExit("--write-allowlist needs a full run (no --limit)")
        allow = json.loads(ALLOW.read_text()) if ALLOW.exists() else {"accepted": {}}
        for dig, s in summary.items():
            if dig == current:
                continue
            if s["identical"] >= 1 and s["different"] == 0 and s["failed"] == 0:
                allow["accepted"][dig] = {"parity": "all_meshes_identical", "n_identical": s["identical"],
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
