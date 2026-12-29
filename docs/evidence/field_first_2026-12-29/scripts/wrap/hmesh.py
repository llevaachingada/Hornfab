"""Half-span horn wall -> half mesh, through the project's own mesher."""
from wgeo import *; import hornlab_search.mesh.build as b; from hornlab_bempp_bem.mesh import load_mesh
OUT = W / 'mesh'; OUT.mkdir(exist_ok=True)
def mesh(H, tag, fm, epw=6., t=3., rear=3.):
    p = config(H, tag, t, epw); y = yaml.safe_load(p.read_text()); y['mesh']['rear_res_factor'] = rear; p.write_text(yaml.safe_dump(y, sort_keys=False)); cfg = load_config(p); d = DesignSpace.from_config(cfg).seed
    r = b.build_mesh(d, b.MeshSpec(epw=epw, f_max_hz=fm, quadrants='14', max_triangles=300000), cfg, OUT / f'{tag}_{int(fm)}_{epw:g}_{rear:g}', mode='screen'); L = load_mesh(str(r.path), native_symmetry_plane='yz'); return np.asarray(L.grid.vertices).T.copy(), np.asarray(L.grid.elements).T.copy(), np.asarray(L.physical_tags)
if __name__ == "__main__":
    import time
    H = np.load(W / 'parent_wall.npy')
    for fm, rear in ((3400, 3.), (6300, 3.), (9000, 3.), (12700, 3.), (12700, 1.5)):
        t = time.time(); V, T, g = mesh(H, 'parent', fm, rear=rear); print(fm, rear, 'vertices', len(V), 'triangles', len(T), dict(zip(*np.unique(g, return_counts=True))), 'x', V[:, 0].min().round(4), V[:, 0].max().round(4), 'y', V[:, 1].min().round(4), V[:, 1].max().round(4), 'z', V[:, 2].min().round(4), V[:, 2].max().round(4), f'{time.time() - t:.0f} s', flush=True)
