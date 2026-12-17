"""Build, reuse or solve one installed case: a saved design on a library cabinet.

The missing CLI step between "a horn exists" and "an installed case exists": the production
``installed_session`` selection and session, driven by (run directory, design hash), the cabinet
name and the named frequency grid.  No pose experiment here (use
``tools/analysis/oneinch_installed_pair.py`` for a verified pose); the placement is nominal.

Modes: ``build`` (CPU only, writes and verifies the solver input), ``reuse`` (never builds or
solves; a miss is refused) and ``auto`` (reuse a verified field, otherwise one authorized solve).
``--score`` re-scores an existing solved case with the stored speaker scoring (CPU, no solver).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", required=True, help="run directory holding the design")
    ap.add_argument("--design", required=True, help="design hash inside that run")
    ap.add_argument("--box", required=True, help="library cabinet name (e.g. 12in, 10in_28L)")
    ap.add_argument("--case", required=True, help="installed case directory to build into")
    ap.add_argument("--grid", default="full", choices=("search", "full"))
    ap.add_argument("--mode", default="auto", choices=("auto", "build", "reuse"))
    ap.add_argument("--score", action="store_true", help="also score the solved case (CPU)")
    ap.add_argument("--authorized-by", default="")
    args = ap.parse_args(argv)

    from hornlab_search.system import installed_session as S

    source = (Path(args.run), args.design)
    sel = S.select_assembly(source, box=args.box, model="full")
    res = S.run_installed_session(sel, out_dir=Path(args.case), source=source,
                                  mode=args.mode, grid=args.grid,
                                  authorized_by=(args.authorized_by or None))
    out = {k: res.get(k) for k in ("status", "reused", "grid_id", "n_frequencies", "dofs",
                                   "seconds", "physical_identity", "pose_offset_mm", "case_dir",
                                   "fields_sha256", "pose_clearance_status")}
    if args.score and res.get("status") in ("solved", "reused"):
        from hornlab_search.search import speaker_fitness as sf
        scored = sf._score_stored(Path(res["case_dir"]), Path(args.run) / "designs" / args.design)
        out["score"] = scored if isinstance(scored, (int, float, str, dict, list)) else str(scored)
    print(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
