import numpy as np, glob, re
for key in sorted({re.match(r'ref_(\d+_\d+)_', f).group(1) for f in glob.glob('ref_*.npy')}):
    R = {f: np.load(f) for f in sorted(glob.glob(f'ref_{key}_*.npy'))}; F = {f: np.load(f) for f in sorted(glob.glob(f'fast_{key}_*.npy'))}; best = sorted(R, key=lambda s: tuple(map(int, s[:-4].split('_')[3:])))[-1]; ref = R[best]
    nz = np.abs(ref) > .03 * np.abs(ref).max()
    for n, v in list(R.items()) + [(n + ' direct', v[:, 0]) for n, v in F.items()] + [(n + ' reciprocal', v[:, 1]) for n, v in F.items()]: e = np.abs(20 * np.log10(np.abs(v / ref))); print(f'{n:36s} vs {best}: worst {e.max():.3f} dB, worst within 30 dB of axis {e[nz].max():.3f} dB')
