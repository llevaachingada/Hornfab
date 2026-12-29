"""Fast scratch assembly of the same boundary equation on 4 CPU cores (NOT project code; always checked against the pinned Bempp solver).
Far pairs: 3x3 points, float32, hand-vectorised. Near pairs (thin shell!): 12 x 48 points. Touching pairs: Bempp's own singular rule."""
import numpy as np, time, scipy.linalg as sl, scipy.sparse as sp, numba as nb
from scipy.spatial import cKDTree
from hsolve import Quarter, far_points, C, RHO, api, reduce_test_vector, dense_matrix
fold = lambda X: X * [1., 1., 1.] if False else np.concatenate([np.abs(X[..., :1]), X[..., 1:]], -1)      # one mirror plane: only x is folded
L3 = np.array([[2/3, 1/6, 1/6], [1/6, 2/3, 1/6], [1/6, 1/6, 2/3]]); W3 = np.full(3, 1/3)
def rule12():
    a, b, c = .249286745170910, .063089014491502, (.053145049844817, .310352451033784, .636502499121399); P, W = [], []
    for x, w in ((a, .116786275726379), (b, .050844906370207)): P += [[1 - 2 * x, x, x], [x, 1 - 2 * x, x], [x, x, 1 - 2 * x]]; W += [w] * 3
    from itertools import permutations
    for q in permutations(c): P.append(list(q)); W.append(.082851075618374)
    return np.array(P), np.array(W)
def split4(L, W):
    M = [np.array([[1, 0, 0], [.5, .5, 0], [.5, 0, .5]]), np.array([[.5, .5, 0], [0, 1, 0], [0, .5, .5]]), np.array([[.5, 0, .5], [0, .5, .5], [0, 0, 1]]), np.array([[.5, .5, 0], [0, .5, .5], [.5, 0, .5]])]
    return np.concatenate([L @ m for m in M]), np.concatenate([W / 4] * 4)
L12, W12 = rule12(); L48, W48 = split4(L12, W12)
@nb.njit(fastmath=True, parallel=True, cache=False)
def far_rows(X, Yx, Yy, Yz, nx, ny, nz, wt, dofy, skip_ptr, skip, k, ndof):
    """X: (m,3) test points, trial points grouped 3 per triangle in arrays (3,nt). Returns rows (m, ndof) re, im."""
    m, nt = X.shape[0], nx.shape[0]; R = np.zeros((m, ndof), np.float32); I = np.zeros((m, ndof), np.float32); kt = np.float32(k / (2 * np.pi)); f4 = np.float32(1 / (4 * np.pi)); k = np.float32(k); one = np.float32(1.)
    s1, s2, s3, s4, s5 = [np.float32(v) for v in (6.28318516, -41.3416550, 81.6010040, -76.5492400, 39.5367160)]; s6 = np.float32(-11.0)
    for i in nb.prange(m):
        cr = np.zeros((3, nt), np.float32); ci = np.zeros((3, nt), np.float32); x0, x1, x2 = X[i, 0], X[i, 1], X[i, 2]
        for q in range(3):
            yx, yy, yz = Yx[q], Yy[q], Yz[q]; a, b = cr[q], ci[q]
            for t in range(nt):
                dx = yx[t] - x0; dy = yy[t] - x1; dz = yz[t] - x2; r2 = dx * dx + dy * dy + dz * dz + np.float32(1e-20); r = np.sqrt(r2); u = kt * r; u = u - np.floor(u + np.float32(.5)); kr = k * r
                # sin, cos of 2 pi u, |u| <= 1/2, through the quarter angle (short, accurate polynomials)
                v = np.float32(6.283185307179586 / 4) * u; v2 = v * v
                s = v * (one + v2 * (np.float32(-1 / 6.) + v2 * (np.float32(1 / 120.) + v2 * np.float32(-1 / 5040.)))); c = one + v2 * (np.float32(-.5) + v2 * (np.float32(1 / 24.) + v2 * (np.float32(-1 / 720.) + v2 * np.float32(1 / 40320.))))
                s, c = np.float32(2.) * s * c, c * c - s * s; s, c = np.float32(2.) * s * c, c * c - s * s
                g = f4 * wt[t] * (dx * nx[t] + dy * ny[t] + dz * nz[t]) / (r2 * r); a[t] = g * (-c - kr * s); b[t] = g * (kr * c - s)
        for j in range(skip_ptr[i // 3], skip_ptr[i // 3 + 1]):
            t = skip[j]
            for q in range(3): cr[q, t] = 0; ci[q, t] = 0
        A, B = R[i], I[i]; h, w = np.float32(1 / 6.), np.float32(.5)
        for t in range(nt):
            a = h * (cr[0, t] + cr[1, t] + cr[2, t]); b = h * (ci[0, t] + ci[1, t] + ci[2, t])
            for q in range(3): d = dofy[t, q]; A[d] += a + w * cr[q, t]; B[d] += b + w * ci[q, t]
    return R, I
@nb.njit(fastmath=True, parallel=True, cache=False)
def near_blocks(Tx, Ty, Vx, Vy, Ny, Ax, Ay, k, LX, WX, LY, WY):
    n = len(Tx); out = np.zeros((n, 3, 3), np.complex128)
    for p in nb.prange(n):
        a, b = Tx[p], Ty[p]; loc = np.zeros((3, 3), np.complex128)
        for i in range(LX.shape[0]):
            x = LX[i, 0] * Vx[a, 0] + LX[i, 1] * Vx[a, 1] + LX[i, 2] * Vx[a, 2]; c0 = 0j; c1 = 0j; c2 = 0j
            for j in range(LY.shape[0]):
                d0 = LY[j, 0] * Vy[b, 0, 0] + LY[j, 1] * Vy[b, 1, 0] + LY[j, 2] * Vy[b, 2, 0] - x[0]; d1 = LY[j, 0] * Vy[b, 0, 1] + LY[j, 1] * Vy[b, 1, 1] + LY[j, 2] * Vy[b, 2, 1] - x[1]; d2 = LY[j, 0] * Vy[b, 0, 2] + LY[j, 1] * Vy[b, 1, 2] + LY[j, 2] * Vy[b, 2, 2] - x[2]
                r2 = d0 * d0 + d1 * d1 + d2 * d2; r = np.sqrt(r2); kr = k * r; g = WY[j] * (d0 * Ny[b, 0] + d1 * Ny[b, 1] + d2 * Ny[b, 2]) / (4 * np.pi * r2 * r); s = np.sin(kr); c = np.cos(kr); z = g * complex(-c - kr * s, kr * c - s)
                c0 += LY[j, 0] * z; c1 += LY[j, 1] * z; c2 += LY[j, 2] * z
            for m in range(3): f = WX[i] * LX[i, m]; loc[m, 0] += f * c0; loc[m, 1] += f * c1; loc[m, 2] += f * c2
        out[p] = loc * Ax[a] * Ay[b]
    return out
class Fast(Quarter):
    def __init__(s, V, T, tags, near=2.2, **kw):
        super().__init__(V, T, tags, **kw); c = s.c; E = np.asarray(c.expanded_grid.elements).T.astype(int); VE = np.asarray(c.expanded_grid.vertices).T; s.nt = nt = len(s.T); X = VE[E]; n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]); s.AE = np.linalg.norm(n, axis=1) / 2; s.NE = n / (2 * s.AE[:, None])
        # expanded triangle corner -> unknown (mirror images share it); mirrored triangles may list corners in another order, so match by position
        tree = cKDTree(fold(s.V)); d, idx = tree.query(fold(X).reshape(-1, 3)); assert d.max() < 1e-7; v2d = np.full(len(s.V), -1); v2d[s.T.ravel()] = s.dof.ravel(); s.dofE = v2d[idx].reshape(-1, 3).astype(np.int64); assert (s.dofE >= 0).all(); s.XE = X
        h = np.linalg.norm(X - np.roll(X, 1, axis=1), axis=2).max(1); ce = X.mean(1); t2 = cKDTree(ce); cand = t2.query_ball_point(ce[:nt], near * h.max() * 1.0001); share = sp.coo_matrix((np.ones(3 * len(E)), (np.repeat(np.arange(len(E)), 3), E.ravel())), shape=(len(E), len(VE))).tocsr(); adj = (share[:nt] @ share.T).tocsr()
        skip, ptr, a, b, close = [], [0], [], [], []
        for t in range(nt):
            cd = np.array(cand[t]); dist = np.linalg.norm(ce[cd] - ce[t], axis=1); cd = cd[dist < near * .5 * (h[cd] + h[t])]; ad = adj.indices[adj.indptr[t]:adj.indptr[t + 1]]; nr = np.setdiff1d(cd, ad); skip.append(np.union1d(cd, ad)); ptr.append(ptr[-1] + len(skip[-1])); a.append(np.full(len(nr), t)); b.append(nr)
        s.skip, s.ptr, s.na, s.nb_ = np.concatenate(skip).astype(np.int64), np.array(ptr, np.int64), np.concatenate(a).astype(np.int64), np.concatenate(b).astype(np.int64)
        Y = np.einsum('qi,tic->qtc', L3, X).astype(np.float32); s.Y = [np.ascontiguousarray(Y[:, :, i]) for i in range(3)]; s.NF = [np.ascontiguousarray(s.NE[:, i].astype(np.float32)) for i in range(3)]; s.wf = (s.AE / 3).astype(np.float32); s.Xq = np.einsum('qi,tic->tqc', L3, s.V[s.T]).reshape(-1, 3).astype(np.float32)
        nd = c.active_dof_count; s.Phi = sp.csr_matrix((np.einsum('t,qi->tqi', s.A / 3, L3).ravel(), (np.repeat(s.dof, 3, axis=0).ravel(), np.repeat(np.arange(3 * nt), 3))), shape=(nd, 3 * nt)).astype(np.float32); s.nd = nd
    def lhs(s, k):
        c, nd = s.c, s.nd; A = np.zeros((nd, nd), np.complex128); m = 3 * 512; tm = [time.time()]
        for i in range(0, 3 * s.nt, m):
            j = min(i + m, 3 * s.nt); t0 = i // 3; p = s.ptr[t0:j // 3 + 1]; R, I = far_rows(s.Xq[i:j], *s.Y, *s.NF, s.wf, s.dofE, p, s.skip, k, nd); F = s.Phi[:, i:j]; rows = np.unique(F.nonzero()[0]); Fr = F[rows]; A[rows] += (Fr @ R) + 1j * (Fr @ I)
        tm.append(time.time()); B = near_blocks(s.na, s.nb_, s.V[s.T], s.XE, s.NE, s.A, s.AE, k, L12, W12, L48, W48); np.add.at(A, (np.repeat(s.dof[s.na], 3, axis=1).ravel(), np.tile(s.dofE[s.nb_], (1, 3)).ravel()), B.ravel()); tm.append(time.time())
        kw = {**s.kw, 'assembler': 'only_singular_part'}; S = api.operators.boundary.helmholtz.double_layer(c.full_p1, c.test_p1, c.test_p1, k, **kw).weak_form(); S = S.to_sparse() if hasattr(S, 'to_sparse') else api.as_matrix(S); S = sp.csr_matrix(S); A += (S[c.active_test_rows] @ c.pressure_expansion).toarray(); tm.append(time.time())
        A -= .5 * c.reduced_mass_matrix.toarray(); s.tm = np.diff(tm); return A
    def factor(s, f):
        s.k = k = 2 * np.pi * f / C; c = s.c; t = time.time(); s.lu = sl.lu_factor(s.lhs(k), overwrite_a=True, check_finite=False); s.t_lu = time.time() - t - s.tm.sum()
        if not hasattr(s, 'src'): full = np.concatenate([s.drv + j * s.nt for j in range(c.image_count)]); s.src = api.function_space(c.expanded_grid, "DP", 0, support_elements=full.astype(np.uint32)); s.gsrc = np.full(len(full), -RHO, complex)
        s.p = sl.lu_solve(s.lu, reduce_test_vector(dense_matrix(api.operators.boundary.helmholtz.single_layer(s.src, c.test_p1, c.test_p1, k, **s.kw)) @ s.gsrc, c)); s.sec = time.time() - t; return s.p
