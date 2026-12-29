"""Quarter meshes of a spline-handle horn, built by the project's own mesher (scratch, read-only use of the project)."""
import sys, os; sys.path.insert(0, '/home/user/Hornfab')
import numpy as np, meshio
from pathlib import Path
from hornlab_search.config import load_config
from hornlab_search.design.space import DesignSpace
import hornlab_search.mesh.build as b
ROOT = Path('/home/user/Hornfab/docs/evidence/spline_handles_2026-12-26/configs'); OUT = Path('/tmp/claude-0/s/914143562866/scratchpad/work/mesh3d')
class Horn:
    def __init__(s, cfg='h12_fav13.yaml'):
        s.name = cfg.split('.')[0]; s.cfg = load_config(str(ROOT / cfg)); s.sp = DesignSpace.from_config(s.cfg); s.knobs = list(s.sp.keys())
        s.host = np.array(s.sp.seed.params['grid']['rows']['points']); s.knots = s.sp.seed.params['grid']['rows']['knots']; s.t = float(s.sp.seed.params['grid']['wall_thickness_mm'])
    def path(s, knobs={}, fm=4000., epw=6., tag=None, quadrants="1"):
        d = s.sp.design_from_knobs({**{k: 0. for k in s.knobs}, **knobs}); tag = tag or f"{s.name}_{int(fm)}_{epw}_{quadrants}_" + '_'.join(f"{k}{v:+.3f}" for k, v in knobs.items())
        return str(b.build_mesh(d, b.MeshSpec(epw=epw, f_max_hz=fm, quadrants=quadrants, max_triangles=200000), s.cfg, OUT / tag, mode='screen').path)
    def mesh(s, *a, **k):
        m = meshio.read(s.path(*a, **k)); return m.points, m.get_cells_type('triangle'), np.asarray(m.get_cell_data('gmsh:physical', 'triangle'))
if __name__ == "__main__":
    h = Horn(); print(h.knobs, h.host.shape, h.t); V0, T0, g0 = h.mesh(); print('host', V0.shape, T0.shape, np.unique(g0, return_counts=True))
    for kn in ('g_h1', 'g_d2', 'g_v3', 'g_h4'):
        for a in (.5, 2.):
            V, T, g = h.mesh({kn: a}); same = T.shape == T0.shape and V.shape == V0.shape and bool((T == T0).all())
            print(kn, a, V.shape, T.shape, 'same connectivity', same, 'largest vertex move mm', 1e3 * np.linalg.norm(V - V0, axis=1).max() if V.shape == V0.shape else None, flush=True)
