"""One matrix, many answers: driver field p and "wanted beam sent back" fields q on a rigid quarter model.
Uses the pinned Bempp check solver's own operators (assembly, mirror images). Convention e^{-i w t}; normal points into the air.
   (K - I/2) p = V g         driver field (g = dp/dn = -rho on the driver, unit acceleration)
   (K - I/2) q = -p_inc      field of a unit point source at the listening point, horn walls rigid, summed over the four mirror images
   p(x0) = - sum over the quarter driver of q g A          (reciprocity, used as a check)
   dp(x0) = - int  d_n (k^2 p q - grad p . grad q) dS      (d_n = wall movement into the air)  <- the wall map
"""
import numpy as np, time, scipy.linalg as sl
from hornlab_bempp_bem.mesh import load_mesh
from hornlab_bempp_bem.symmetry import build_symmetry_context, dense_matrix, reduce_trial_matrix, reduce_test_vector
import bempp_cl.api as api
C, RHO = 343.0, 1.21; PLANE = 'yz'
def far_points(deg, r=10.):
    a = np.radians(deg); z = np.zeros_like(a); return np.r_[np.c_[r * np.sin(a), z, r * np.cos(a)], np.c_[z, r * np.sin(a), r * np.cos(a)]]
class Quarter:
    def __init__(s, V, T, tags, precision='double', backend='numba'):
        s.V, s.T, s.tags = np.asarray(V, float), np.asarray(T), np.asarray(tags); s.kw = dict(assembler='dense', device_interface=backend)
        if precision == 'single': s.kw['precision'] = 'single'
        s.grid = api.Grid(s.V.T, s.T.T.astype(np.uint32), s.tags.astype(np.int32)); s.c = build_symmetry_context(s.grid, s.tags, PLANE); c = s.c
        X = s.V[s.T]; n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]); s.A = np.linalg.norm(n, axis=1) / 2; s.n = n / (2 * s.A[:, None]); s.drv = np.flatnonzero(s.tags == 2)
        # P1 dof -> mesh vertex, both for the reduced space
        l2g = np.asarray(c.reduced_p1.local2global); act = np.full(c.reduced_p1.global_dof_count, -1); act[c.active_reduced_dofs] = np.arange(c.active_dof_count); s.dof = act[l2g]; assert (s.dof >= 0).all()
        G = np.zeros((len(s.T), 3, 3))                     # surface gradient of each corner function
        for i in range(3): e = X[:, (i + 2) % 3] - X[:, (i + 1) % 3]; G[:, i] = np.cross(s.n, e) / (2 * s.A[:, None])
        s.G = G
    def factor(s, f):
        s.k = k = 2 * np.pi * f / C; c = s.c; t = time.time(); H = api.operators.boundary.helmholtz
        s.lu = sl.lu_factor(reduce_trial_matrix(dense_matrix(H.double_layer(c.full_p1, c.test_p1, c.test_p1, k, **s.kw)), c) - .5 * c.reduced_mass_matrix.toarray())
        full = np.concatenate([s.drv + j * len(s.T) for j in range(c.image_count)]); s.src = api.function_space(c.expanded_grid, "DP", 0, support_elements=full.astype(np.uint32))
        s.gsrc = np.full(len(full), -RHO, complex); s.p = sl.lu_solve(s.lu, reduce_test_vector(dense_matrix(H.single_layer(s.src, c.test_p1, c.test_p1, k, **s.kw)) @ s.gsrc, c)); s.sec = time.time() - t; return s.p
    def at(s, P):                                          # pressure at listening points
        c = s.c; H = api.operators.potential.helmholtz; P = np.ascontiguousarray(np.asarray(P, float).T); kw = {k: v for k, v in s.kw.items()}
        return (H.double_layer(c.full_p1, P, s.k, **kw) * c.wrap_expanded_pressure(s.p) - H.single_layer(s.src, P, s.k, **kw) * api.GridFunction(s.src, coefficients=s.gsrc)).ravel()
    def back(s, P):                                        # one returned field per listening point (columns)
        L = np.array([[2/3, 1/6, 1/6], [1/6, 2/3, 1/6], [1/6, 1/6, 2/3]]); X = np.einsum('qi,tic->tqc', L, s.V[s.T]); B = np.zeros((s.c.active_dof_count, len(P)), complex)
        for j, x0 in enumerate(np.asarray(P, float)):
            inc = 0.
            for sg in s.c.image_signs: r = np.linalg.norm(X - x0 * np.array(sg), axis=-1); inc = inc + np.exp(1j * s.k * r) / (4 * np.pi * r)
            np.add.at(B[:, j], s.dof, np.einsum('tq,qi,t->ti', inc, L, s.A / 3))
        s.q = sl.lu_solve(s.lu, -B); return s.q
    def recip(s): return RHO * np.einsum('t,tij->j', s.A[s.drv], s.q[s.dof[s.drv]] / 3)   # p(x0) from q alone
    def wallmap(s, q=None):                                # per triangle and corner: weight of corner movement d_n
        q = s.q if q is None else q; P, Q = s.p[s.dof], q[s.dof]; M = np.full((3, 3, 3), 1.)
        for i in range(3):
            for j in range(3):
                for l in range(3): M[i, j, l] = {1: 6, 2: 2, 3: 1}[len({i, j, l})]
        M /= 60.; gp = np.einsum('ti,tic->tc', P, s.G); gq = np.einsum('tij,tic->tcj', Q, s.G)
        return -(s.k ** 2 * np.einsum('t,ti,tlj,ilm->tmj', s.A, P, Q, M) - np.einsum('t,tc,tcj->tj', s.A / 3, gp, gq)[:, None, :])
    def predict(s, D):                                     # D: vertex movement (nv,3) in metres -> change of p at the listening points
        dn = np.einsum('tic,tc->ti', D[s.T], s.n); return np.einsum('ti,tij->j', dn, s.wallmap())
