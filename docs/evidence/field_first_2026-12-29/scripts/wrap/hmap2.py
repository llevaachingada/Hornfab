"""Sharper wall map from the same solve. The Galerkin answer on a coarse mesh is a local average-fit: its corner values overshoot by about (k h)^2/16.
   1) true corner values = mean of the solver's values and their area average (cancels that error to next order)
   2) slopes averaged around each corner (not across sharp edges, and with the mirror planes respected)
   3) curved (quadratic) field on each triangle from 1 and 2, then multiply and integrate."""
import numpy as np, scipy.sparse as sp
from hfast import L12, W12
def prepare(s, cosmax=.82):
    c, nt = s.c, s.nt; M = c.reduced_mass_matrix.tocsr(); s.avg = sp.diags(1 / np.asarray(M.sum(1)).ravel()) @ M; corner = np.arange(3 * nt).reshape(-1, 3); v2 = sp.csr_matrix((np.ones(3 * nt), (s.dof.ravel(), np.arange(3 * nt))), shape=(s.nd, 3 * nt)); r, cc, w = [], [], []
    for d in range(s.nd):
        k = v2.indices[v2.indptr[d]:v2.indptr[d + 1]]; t = k // 3; same = s.n[t] @ s.n[t].T > cosmax; W = same * s.A[t][None, :]; W = W / W.sum(1, keepdims=True); i, j = np.nonzero(W); r.append(k[i]); cc.append(t[j]); w.append(W[i, j])
    s.rec_ = sp.csr_matrix((np.concatenate(w), (np.concatenate(r), np.concatenate(cc))), shape=(3 * nt, nt)); X = s.V[s.T]; s.on = [np.abs(X[..., 0]).ravel() < 1e-7, np.zeros(3 * nt, bool)]
    e = [(0, 1), (1, 2), (2, 0)]; s.ed = [(i, j, X[:, j] - X[:, i]) for i, j in e]; L = L12; s.N2 = np.stack([L[:, 0] * (2 * L[:, 0] - 1), L[:, 1] * (2 * L[:, 1] - 1), L[:, 2] * (2 * L[:, 2] - 1), 4 * L[:, 0] * L[:, 1], 4 * L[:, 1] * L[:, 2], 4 * L[:, 2] * L[:, 0]], 1)
    dN = np.zeros((12, 6, 3))
    for i in range(3): dN[:, i, i] = 4 * L[:, i] - 1
    for m, (i, j) in enumerate(e): dN[:, 3 + m, i] = 4 * L[:, j]; dN[:, 3 + m, j] = 4 * L[:, i]
    s.dN = dN
def curved(s, u):                                          # u (nd,) -> value (nt,12) and surface slope (nt,12,3)
    u = .5 * (u + s.avg @ u); U = u[s.dof]; g = np.einsum('ti,tic->tc', U, s.G); gc = np.stack([s.rec_ @ g[:, a] for a in range(3)], -1)
    for a in (0, 1): gc[s.on[a], a] = 0.
    gc = gc.reshape(-1, 3, 3); mid = [.5 * (U[:, i] + U[:, j]) + np.einsum('tc,tc->t', d, gc[:, i] - gc[:, j]) / 8 for i, j, d in s.ed]; A = np.c_[U, np.stack(mid, 1)]
    return A @ s.N2.T, np.einsum('ta,qai,tic->tqc', A, s.dN, s.G, optimize=True)
def wallmap2(s, q=None):
    if not hasattr(s, 'avg'): prepare(s)
    q = s.q if q is None else q; P, gP = curved(s, s.p); out = np.empty((s.nt, 3, q.shape[1]), complex); WL = W12[:, None] * L12
    for j in range(q.shape[1]): Q, gQ = curved(s, q[:, j]); out[:, :, j] = -s.A[:, None] * ((s.k ** 2 * P * Q - np.einsum('tqc,tqc->tq', gP, gQ)) @ WL)
    return out
