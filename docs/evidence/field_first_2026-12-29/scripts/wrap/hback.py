"""Returned fields for many listening points at once (compiled, threaded). Same numbers as Quarter.back."""
import numpy as np, numba as nb, scipy.linalg as sl
L3 = np.array([[2/3, 1/6, 1/6], [1/6, 2/3, 1/6], [1/6, 1/6, 2/3]])
@nb.njit(parallel=True, fastmath=True, cache=False)
def rhs(X, A, dof, nd, P, signs, k):
    n = P.shape[0]; R = np.zeros((n, nd)); I = np.zeros((n, nd)); nt = X.shape[0]
    for j in nb.prange(n):
        a, b = R[j], I[j]
        for t in range(nt):
            for q in range(3):
                re = 0.; im = 0.
                for m in range(signs.shape[0]): d0 = X[t, q, 0] - P[j, 0] * signs[m, 0]; d1 = X[t, q, 1] - P[j, 1] * signs[m, 1]; d2 = X[t, q, 2] - P[j, 2] * signs[m, 2]; r = np.sqrt(d0 * d0 + d1 * d1 + d2 * d2); g = 1 / (4 * np.pi * r); re += g * np.cos(k * r); im += g * np.sin(k * r)
                w = A[t] / 3
                for i in range(3): f = w * (2 / 3. if i == q else 1 / 6.); a[dof[t, i]] += f * re; b[dof[t, i]] += f * im
    return R, I
def back(s, P):
    if not hasattr(s, 'Xq3'): s.Xq3 = np.einsum('qi,tic->tqc', L3, s.V[s.T])
    R, I = rhs(s.Xq3, s.A, s.dof.astype(np.int64), s.c.active_dof_count, np.asarray(P, float), np.array([list(x) for x in s.c.image_signs], float), s.k); s.q = sl.lu_solve(s.lu, -(R + 1j * I).T, overwrite_b=True, check_finite=False); return s.q
