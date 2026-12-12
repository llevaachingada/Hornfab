"""Smoke preflight (CPU, no solve): build the SMOKE config's seed through the in-loop path.

The smoke run exercises `speaker_fitness.speaker_terms_for` for the first time on a real GPU.  This
script runs everything in that path EXCEPT the solve: it loads the smoke config, builds the seed's
installed HALF model into a scratch directory, and checks the mesh identity, the audit and the
unknown count.  A failure here would waste A's pause, so it runs on CPU beforehand.

    .venv\\Scripts\\python.exe docs\\evidence\\campaign_rev6_2026-12-12\\speaker\\smoke_preflight.py
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))

from hornlab_search.config import load_config  # noqa: E402
from hornlab_search.design.space import DesignSpace  # noqa: E402
from hornlab_search.search import speaker_fitness as sf  # noqa: E402
from hornlab_search.system import speaker_solve as ss  # noqa: E402

SMOKE = HERE / "spk_smoke_10.yaml"


def main() -> int:
    cfg = load_config(SMOKE)
    space = DesignSpace.from_config(cfg)
    design = space.seed
    print(f"fitness {cfg.search.fitness!r}  budget {cfg.search.budget}  algorithm {cfg.search.algorithm}")
    print(f"seed design hash {design.hash()}  family {design.family}")
    print(f"grid id {ss.installed_grid_id()}  n {ss.installed_frequencies().size}")
    print(f"box {sf.box_for_run(cfg)}  half model {sf.use_half_model()}")
    windows = sf._windows(cfg)
    print(f"coverage windows {windows}")
    with tempfile.TemporaryDirectory(prefix="smoke_preflight_") as tmp:
        built = ss.build_installed(design, cfg, sf.box_for_run(cfg), Path(tmp), half=True,
                                   label=f"smoke preflight {design.hash()}")
        audit = built.info["cabinet_audit"]
        print(f"half mesh {built.info['points']} points / {built.info['triangles']} triangles  "
              f"quadrants {built.quadrants} ({built.symmetry_plane})")
        print(f"cabinet audit min_quality {audit['min_quality']:.4f} area_error "
              f"{audit['area_error_pct']:.6f} % free edges {audit['free_edges']} all on x=0 "
              f"({audit['free_edge_max_abs_x']}) non-manifold {audit['non_manifold_edges']}")
        assert built.quadrants == ss.HALF_QUADRANTS and built.half
        assert audit["free_edge_max_abs_x"] == 0.0 and audit["non_manifold_edges"] == 0
        assert 5000 < built.info["points"] < 20000
        assert not (Path(tmp) / "fields.npz").exists(), "preflight must not solve"
    print("SMOKE PREFLIGHT OK: the in-loop build path works on the smoke seed; no solve attempted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
