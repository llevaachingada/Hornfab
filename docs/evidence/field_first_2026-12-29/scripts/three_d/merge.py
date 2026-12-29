"""merge.py NAME: put NAMEx (the frequencies in between, SUB=2) into NAME"""
import sys; from flex import *
n = sys.argv[1]
for t in ('lo', 'hi'):
    a, b_ = dict(np.load(SW / f'{n}_{t}.npz')), dict(np.load(SW / f'{n}x_{t}.npz')); assert np.array_equal(a['T'], b_['T']) and np.abs(a['V'] - b_['V']).max() < 1e-9, 'different meshes'; f = np.r_[a['f'], b_['f']]; i = np.unique(f, return_index=True)[1]
    np.savez(SW / f'{n}_{t}.npz', **{k: (np.concatenate([a[k], b_[k]])[i] if k in ('f', 'p', 'z', 'rec', 'S', 'Sz') else a[k]) for k in a}); print(n, t, np.round(f[i]).astype(int))
