import sys, time; from mesh3 import Horn; from solve3 import *; from hornlab_bempp_bem.mesh import load_mesh
from bempp_cl.api.utils.parameters import DefaultParameters
fm, f, order, sing = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); h = Horn(); L = load_mesh(h.path(fm=fm, tag=f'ref_{int(fm)}_{order}_{sing}_{int(f)}'), native_symmetry_plane='yz+xz'); g = L.grid
q = Quarter(np.asarray(g.vertices).T, np.asarray(g.elements).T, L.physical_tags); pr = DefaultParameters(); pr.quadrature.regular = order; pr.quadrature.singular = sing; q.kw['parameters'] = pr; P = far_points(np.arange(0, 91, 15.)); q.factor(f); a = q.at(P); np.save(f'ref_{int(fm)}_{int(f)}_{order}_{sing}.npy', a); print('bempp order', order, sing, f'{q.sec:.0f} s', flush=True)
