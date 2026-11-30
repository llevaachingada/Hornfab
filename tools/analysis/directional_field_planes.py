"""Field planes from saved boundary traces (exact representation formula; CPU, no solve).

For each case, reconstructs complex pressure on the H (y=0) and V (x=0) longitudinal half-planes through the horn
and mouth at chosen frequencies, using hornlab_search.solve.traces.field_from_traces (unit normal acceleration,
exp(-i omega t), metres). Points closer than --mask-mm to any mesh vertex/face centroid (full mirrored mesh) are
masked: that removes the 3 mm solid wall and the near-wall band where near-singular quadrature is unreliable (see
docs/evidence/directional_sculpt_v2_2026-11-28/field_validation.json: solid/air ratio 0.17 at 0.4 mm, 0.003 at 1.2 mm).

Panels per case and frequency: level in dB re the plane maximum (common -50..0 scale) and phase fronts
field Re(p)/max|p| (wavefronts). Output: <out>/field_planes.png and field_planes.npz.

    .venv\\Scripts\\python.exe -B -m tools.analysis.directional_field_planes --out DIR --freqs 6217.63 7556 8000 8482 8987 9522 CASE_DIR ...
"""
import argparse
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from hornlab_search.solve import traces as T


def load(d):
    tr = dict(np.load(Path(d) / "traces.npz", allow_pickle=True))
    return {k: (v.item() if v.ndim == 0 else v) for k, v in tr.items()}


def mirrored(tr):
    p = np.vstack([tr["points"], tr["face_centroids"]])
    return np.vstack([p * np.array(s) for s in ((1, 1, 1), (-1, 1, 1), (1, -1, 1), (-1, -1, 1))])


def snap(have, f):
    return float(have[int(np.argmin(np.abs(have - f)))])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--freqs", type=float, nargs="+", required=True)
    ap.add_argument("--step-mm", type=float, default=3.0)
    ap.add_argument("--mask-mm", type=float, default=2.5)
    ap.add_argument("--zmin-m", type=float, default=-0.06)
    ap.add_argument("--zmax-m", type=float, default=0.42)
    ap.add_argument("--rmax-m", type=float, default=0.26)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    s = a.step_mm / 1000
    u = np.arange(0.0005, a.rmax_m, s)
    z = np.arange(a.zmin_m, a.zmax_m, s)
    U, Z = np.meshgrid(u, z)
    res = {}
    for cd in a.cases:
        name = Path(cd).name
        tr = load(cd)
        freqs = np.array([snap(np.asarray(tr["freqs_hz"]), f) for f in a.freqs])
        tree = cKDTree(mirrored(tr))
        for plane, cols in (("H", (U, 0 * U)), ("V", (0 * U, U))):
            pts = np.column_stack([cols[0].ravel(), cols[1].ravel(), Z.ravel()])
            dist, _ = tree.query(pts)
            ok = dist > a.mask_mm / 1000
            p = np.full((len(freqs), pts.shape[0]), np.nan + 0j)
            p[:, ok] = T.field_from_traces(tr, pts[ok], freqs)
            res[(name, plane)] = p.reshape(len(freqs), *U.shape)
            print(name, plane, "done", flush=True)
        res[(name, "freqs")] = freqs
    names = [Path(c).name for c in a.cases]
    np.savez_compressed(out / "field_planes.npz", u_m=u, z_m=z, names=np.array(names),
                        **{f"{n}__{pl}": res[(n, pl)] for n in names for pl in ("H", "V")},
                        freqs_hz=res[(names[0], "freqs")])
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    nf = len(a.freqs)
    rows = [(n, pl, kind) for n in names for pl in ("H", "V") for kind in ("dB", "phase")]
    fig, ax = plt.subplots(len(rows), nf, figsize=(2.6 * nf, 2.9 * len(rows)), squeeze=False)
    ext = [-u[-1] * 1000, u[-1] * 1000, z[0] * 1000, z[-1] * 1000]
    for r, (n, pl, kind) in enumerate(rows):
        P = res[(n, pl)]
        for j in range(nf):
            pj = P[j]
            full = np.hstack([pj[:, ::-1], pj])            # mirror for display (quarter-symmetric field)
            m = np.nanmax(np.abs(full))
            if kind == "dB":
                img = 20 * np.log10(np.abs(full) / m + 1e-12)
                ax[r, j].imshow(img, origin="lower", extent=ext, vmin=-50, vmax=0, cmap="magma", aspect="equal")
            else:
                ax[r, j].imshow(np.cos(np.angle(full)), origin="lower", extent=ext, vmin=-1, vmax=1, cmap="RdBu_r",
                                aspect="equal")
            ax[r, j].set_title(f"{n[:22]} {pl} {kind} {res[(n, 'freqs')][j]:.0f} Hz", fontsize=7)
            ax[r, j].tick_params(labelsize=6)
    fig.suptitle("Trace-reconstructed field, H (y=0) and V (x=0) planes; x/y horizontal mm, z axial mm (throat z=0). "
                 f"dB re plane max (-50..0); phase fronts cos(arg p). Grey = masked solid/near-wall (<{a.mask_mm} mm).", fontsize=9)
    fig.tight_layout()
    fig.savefig(out / "field_planes.png", dpi=80)
    print(out / "field_planes.png")


if __name__ == "__main__":
    main()
