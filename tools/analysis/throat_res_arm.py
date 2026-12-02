"""Study-only mesh arm: refine ONLY the throat end of the mesher's axial size ramp, then run the CLI.

The pinned mesher sizes the acoustic wall with a linear ramp from ``throat_res_mm`` (ring_t = 0)
to ``mouth_res_mm`` (ring_t = 1). A directional-throat crest sits in the first ~25 % of the core,
so scaling ``throat_res_mm`` alone is the closest available *regional* refinement without a
mesher fork change. This wrapper scales ``res['throat']`` by ``--throat-scale`` inside this
process only and then calls ``hornlab-search <args>``.

IDENTITY WARNING: ``MeshSpec.hash`` does not know about this scale, so the mesh/solve cache key
would collide with the unscaled arm. The wrapper therefore REFUSES to run unless both
``--cache-dir`` and ``--dataset-dir`` are given explicitly, live under a ``calib`` directory and
name the scale (``ts0.5``): a cache shared with the unscaled arm silently returns the unscaled solve. The achieved sizes are written
by the grid route into ``mesh_meta.json`` (``result.res_mm``), which is the arm's provenance.

    .venv\\Scripts\\python.exe -B -m tools.analysis.throat_res_arm --throat-scale 0.5 -- \\
        run --config <cfg> --cache-dir runs/<calib>/cache --dataset-dir runs/<calib>/dataset ...
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _flag(argv: list[str], name: str) -> str | None:
    for i, a in enumerate(argv):
        if a == name and i + 1 < len(argv):
            return argv[i + 1]
        if a.startswith(name + "="):
            return a.split("=", 1)[1]
    return None


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" not in argv:
        raise SystemExit("usage: throat_res_arm --throat-scale S -- <hornlab-search args>")
    cut = argv.index("--")
    ap = argparse.ArgumentParser()
    ap.add_argument("--throat-scale", type=float, required=True)
    a = ap.parse_args(argv[:cut])
    rest = argv[cut + 1:]
    if not 0.2 <= a.throat_scale <= 1.0:
        raise SystemExit(f"--throat-scale {a.throat_scale} outside [0.2, 1.0]")
    # The cache must be PRIVATE to this scale: a shared calibration cache already holding the
    # unscaled arm returns that arm's response for the scaled mesh (observed 2026-11-30).
    tag = f"ts{a.throat_scale:g}"
    for flag in ("--cache-dir", "--dataset-dir"):
        val = _flag(rest, flag)
        posix = Path(val).as_posix().lower() if val else ""
        if not val or "calib" not in posix or tag not in posix:
            raise SystemExit(f"{flag} must be given, inside a *calib* directory, and name the scale "
                             f"{tag!r} so the cache is private to this arm (got {val!r})")

    from hornlab_search.mesh import build as mesh_build
    from hornlab_search.mesh import grid_build

    original = mesh_build.res_mm_for_spec

    def scaled(mesh, cfg):
        res = dict(original(mesh, cfg))
        res["throat"] = float(res["throat"]) * a.throat_scale
        return res

    mesh_build.res_mm_for_spec = scaled
    grid_build.res_mm_for_spec = scaled
    print(f"[throat_res_arm] throat_res scaled x{a.throat_scale:g} (study-only arm)", flush=True)

    from hornlab_search.cli import main as cli_main
    return int(cli_main(rest) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
