"""Same sharper map as map2.py, arranged so that all listening angles cost one sparse product: returns S (nv, 3, n_angles) and the loading map."""
import numpy as np, scipy.sparse as sp
from hmap2 import prepare; from hfast import L12, W12
def geometry(s):
    prepare(s); nt, nd = s.nt, s.nd; I = sp.identity(nd, format='csr'); smooth = .5 * (I + s.avg); C = sp.csr_matrix((np.ones(3 * nt), (np.arange(3 * nt), s.dof.ravel())), shape=(3 * nt, nd)); t = np.repeat(np.arange(nt), 3); keep = []
    for a in range(3):
        g = sp.csr_matrix((s.G[:, :, a].ravel(), (t, s.dof.ravel())), shape=(nt, nd)); gc = s.rec_ @ g
        if a < 2: gc = sp.diags((~s.on[a]).astype(float)) @ gc
        keep.append(gc.tocsr())
    rows = [None] * 6; ci = [C[np.arange(nt) * 3 + i] for i in range(3)]
    for i in range(3): rows[i] = ci[i]
    for m, (i, j, d) in enumerate(s.ed):
        R = .5 * (ci[i] + ci[j])
        for a in range(3): R = R + sp.diags(d[:, a] / 8) @ (keep[a][np.arange(nt) * 3 + i] - keep[a][np.arange(nt) * 3 + j])
        rows[3 + m] = R
    s.R6 = [(r @ smooth).tocsr() for r in rows]; v = s.T.ravel(); nv = len(s.V); s.E = [sp.csr_matrix((np.repeat(s.n[:, c], 3), (v, np.arange(3 * nt))), shape=(nv, 3 * nt)) for c in range(3)]; s.gN = np.einsum('qai,tic->tqac', s.dN, s.G); s.WL = W12[:, None] * L12
def maps(s, q):
    """q: (nd, n). Returns S[v, c, j] with d p_j = sum_v D[v] . S[v, :, j]"""
    if not hasattr(s, 'R6'): geometry(s)
    p6 = np.stack([r @ s.p for r in s.R6], 1); P = p6 @ s.N2.T; gP = np.einsum('ta,tqac->tqc', p6, s.gN); K = -s.A[:, None, None] * (s.k ** 2 * np.einsum('tq,qm,qa->tma', P, s.WL, s.N2, optimize=True) - np.einsum('tqc,qm,tqac->tma', gP, s.WL, s.gN, optimize=True))
    M = np.zeros((s.nt, 3, q.shape[1]), complex)
    for a in range(6): M += K[:, :, a, None] * (s.R6[a] @ q)[:, None, :]
    M = M.reshape(3 * s.nt, -1); return np.stack([e @ M for e in s.E], 1)
def fieldmap(s, DN, qs):
    """DN (nf, nt, 3): movement along the triangle normal at each corner, per unit of each field. qs: list of (nd, n). Returns [ (n, nf) ... ] = d p_j / d field_i. Same numbers as maps(), far fewer products."""
    if not hasattr(s, 'R6'): geometry(s)
    p6 = np.stack([r @ s.p for r in s.R6], 1); P = p6 @ s.N2.T; gP = np.einsum('ta,tqac->tqc', p6, s.gN); K = -s.A[:, None, None] * (s.k ** 2 * np.einsum('tq,qm,qa->tma', P, s.WL, s.N2, optimize=True) - np.einsum('tqc,qm,tqac->tma', gP, s.WL, s.gN, optimize=True))
    B = 0.
    for a in range(6): w = np.einsum('ftm,tm->ft', DN, K[:, :, a], optimize=True); B = B + (s.R6[a].T @ w.T).T
    return [(B @ q).T for q in qs]
