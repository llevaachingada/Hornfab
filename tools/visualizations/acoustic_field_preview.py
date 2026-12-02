"""Standalone archived-BEM field preview; no solve, GUI or dataset mutations."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from collections import Counter
import time

import numpy as np
from hornlab_search.solve.traces import read_msh_geometry, field_from_traces, cut_points

ROOT = Path(__file__).resolve().parents[2]


def load_trace(path, mesh_override=None):
    with np.load(path, allow_pickle=False) as z:
        t = {k: z[k] for k in z.files}
    mesh = Path(mesh_override or str(t["mesh_path"]))
    if not mesh.is_file():
        raise ValueError("Original mesh missing; supply --mesh and verify provenance")
    symmetry = str(t["symmetry_plane"])
    t["symmetry_plane"] = None if symmetry in ("None", "null", "") else symmetry
    if t["symmetry_plane"] not in (None, "yz", "xz", "yz+xz"):
        raise ValueError(f"Unsupported symmetry: {symmetry}")
    t["mesh_path"] = str(mesh)
    v, f = read_msh_geometry(mesh)
    xyz = v[f]
    cross = np.cross(xyz[:, 1]-xyz[:, 0], xyz[:, 2]-xyz[:, 0])
    norms = np.linalg.norm(cross, axis=1)
    if np.any(norms == 0):
        raise ValueError("Degenerate triangle")
    for a, b in ((v, t["points"]), (xyz.mean(1), t["face_centroids"]),
                 (cross/norms[:, None], t["face_normals"])):
        if a.shape != b.shape or not np.allclose(a, b, rtol=0, atol=1e-9):
            raise ValueError("Trace/mesh ordering or geometry mismatch")
    freq = t["freqs_hz"]
    if (freq.ndim != 1 or not np.all(np.isfinite(freq)) or np.any(freq <= 0)
            or np.any(np.diff(freq) <= 0)):
        raise ValueError("Invalid trace frequencies")
    for key, n in (("pressure", len(v)), ("neumann", len(f))):
        a = t[key]
        if a.shape != (len(freq), n) or not np.iscomplexobj(a) or not np.isfinite(a).all():
            raise ValueError(f"Invalid {key} trace")
    return t, v, f


def expand(v, f, p, symmetry):
    """Even pressure symmetry only; retain original nodal values and face winding."""
    xs = (1, -1) if symmetry in ("yz", "yz+xz") else (1,)
    ys = (1, -1) if symmetry in ("xz", "yz+xz") else (1,)
    vs, fs, ps = [], [], []
    for x in xs:
        for y in ys:
            vs.append(v * [x, y, 1])
            fs.append(f[:, ::-1] + len(v)*(len(vs)-1) if x*y < 0
                      else f + len(v)*(len(vs)-1))
            ps.append(p)
    return np.concatenate(vs), np.concatenate(fs), np.concatenate(ps)


def section(v, f, axis, offset):
    """Triangle intersection with a non-coplanar H/V section; coordinates (z, lateral)."""
    other = 1-axis
    tri = v[f]
    d = tri[:, :, other]-offset
    hit = (d.min(1) < 0) & (d.max(1) > 0)
    seg = []
    for q, dist in zip(tri[hit], d[hit]):
        if np.any(np.abs(dist) < 1e-12):
            raise ValueError("Section hits a vertex; choose another offset")
        endpoints = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if dist[a]*dist[b] < 0:
                x = q[a]+(q[b]-q[a])*(-dist[a]/(dist[b]-dist[a]))
                endpoints.append(x[[2, axis]])
        if len(endpoints) != 2:
            raise ValueError("Invalid section intersection")
        seg.append(endpoints)
    s = np.asarray(seg)
    if not len(s):
        raise ValueError("Section misses geometry")
    # Closed loops are required before parity can be used as a solid mask.
    endpoints = np.rint(s.reshape(-1, 2)/1e-8).astype(np.int64)
    if any(n != 2 for n in Counter(map(tuple, endpoints)).values()):
        raise ValueError("Section is not a collection of closed loops; refusing mask")
    return s


def plane_mask(points, segments, clearance):
    """Even/odd solid classification plus conservative in-plane boundary exclusion."""
    x, y = points.T
    inside = np.zeros(len(points), bool)
    dist2 = np.full(len(points), np.inf)
    for a, b in segments:
        if a[1] != b[1]:
            inside ^= ((a[1] > y) != (b[1] > y)) & (
                x < a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]))
        ab = b-a
        denom = ab@ab
        if denom == 0:
            continue
        t = np.clip((points-a)@ab/denom, 0, 1)
        dist2 = np.minimum(dist2, np.sum((points-a-t[:, None]*ab)**2, axis=1))
    return ~inside & (dist2 >= clearance**2)


def spl(p):
    with np.errstate(divide="ignore", invalid="ignore"):
        return 20*np.log10(np.abs(p)/20e-6)


def instantaneous(p, phase):
    return np.real(p*np.exp(-1j*phase))


def original_check(t, freq):
    path = Path(t["mesh_path"]).parent/"response.npz"
    if not path.is_file():
        raise ValueError("Original response missing; cannot validate this preview")
    with np.load(path, allow_pickle=False) as z:
        j = np.where(np.isclose(z["freqs_hz"], freq, rtol=1e-7, atol=0))[0]
        if len(j) != 1:
            raise ValueError("Original response frequency absent or ambiguous")
        meta = json.loads(str(z["meta"]))
        if "distance_m" not in meta:
            raise ValueError("Original observation distance unavailable")
        pts, ref = [], []
        for plane, letter in (("horizontal", "h"), ("vertical", "v")):
            pts.append(cut_points(z[f"{letter}_angles_deg"], meta["distance_m"], plane))
            ref.append(z[f"p_{letter}"][j[0]])
    ref = np.concatenate(ref)
    recovered = field_from_traces(t, np.concatenate(pts), np.array([freq]))[0]
    err = float(np.max(np.abs(recovered-ref))/np.max(np.abs(ref)))
    good = np.abs(ref) > np.max(np.abs(ref))*1e-3
    db = float(np.max(np.abs(spl(recovered[good])-spl(ref[good]))))
    if err > 0.01 or db > 0.1:
        raise ValueError(f"Original observation parity failed: {err=:.4g}, {db=:.4g}")
    return {"max_relative_complex_error": err, "max_db_error_above_minus60dB": db}


def evaluate_plane(t, v, f, axis, freq, n, offset, clearance, zlim, side):
    s = section(v, f, axis, offset)
    z, lateral = np.linspace(*zlim, n), np.linspace(-side, side, n)
    zz, ll = np.meshgrid(z, lateral)
    uv = np.column_stack([zz.ravel(), ll.ravel()])
    valid = plane_mask(uv, s, clearance)
    pts = np.empty((len(uv), 3))
    pts[:, 2], pts[:, axis], pts[:, 1-axis] = uv[:, 0], uv[:, 1], offset
    pressure = np.full(len(uv), np.nan+1j*np.nan)
    if not np.any(valid):
        raise ValueError("No valid observation points")
    pressure[valid] = field_from_traces(t, pts[valid], np.array([freq]))[0]
    if not np.isfinite(pressure[valid]).all():
        raise ValueError("Nonfinite evaluated field")
    return z, lateral, pressure.reshape(zz.shape), valid.reshape(zz.shape), s


def render(out, planes, v, f, p, freq, clearance):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    from matplotlib.animation import FuncAnimation, PillowWriter
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    from matplotlib.colors import Normalize

    finite = np.concatenate([np.abs(q[2][q[3]]) for q in planes])
    # One common scale across H/V. Surface has separate explicit range.
    high = float(spl(finite.max()))
    amp = float(finite.max())
    fig, axs = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
    ims = []
    for i, (z, lateral, q, valid, seg) in enumerate(planes):
        for j, (value, cmap, lo, hi) in enumerate((
            (spl(q), "viridis", high-50, high),
            (instantaneous(q, 0), "RdBu_r", -amp, amp),
        )):
            ax = axs[i, j]
            im = ax.pcolormesh(z*1000, lateral*1000, value, cmap=cmap,
                               vmin=lo, vmax=hi, shading="nearest")
            ax.add_collection(LineCollection(seg*1000, colors="#222222", linewidths=.8))
            ax.set(aspect="equal", xlabel="Axial z (mm)", ylabel=("X" if i==0 else "Y")+" (mm)",
                   title=("Horizontal" if i==0 else "Vertical")+" | "+("SPL" if j==0 else "Instantaneous, 0 deg"))
            fig.colorbar(im, ax=ax, label="Model dB re 20 uPa" if j==0 else "Model pressure (Pa)")
            if j == 1:
                ims.append(im)
    fig.suptitle(f"Archived BEM pressure | {freq:g} Hz | unit acceleration basis\n"
                 f"Gray/blank: solid or section exclusion ({clearance*1000:g} mm); near-wall accuracy unvalidated")
    fig.savefig(out/"field_sections.png", dpi=150)
    def frame(k):
        for im, q in zip(ims, planes):
            im.set_array(instantaneous(q[2], 2*np.pi*k/24).ravel())
        return ims
    FuncAnimation(fig, frame, frames=24, interval=85, blit=False).save(
        out/"pressure_cycle.gif", writer=PillowWriter(fps=12), dpi=85)
    plt.close(fig)
    # P1 pressure at each face centroid: mean COMPLEX nodal pressure, then magnitude.
    val = spl(p[f].mean(axis=1))
    vmax = float(np.max(val[np.isfinite(val)]))
    norm = Normalize(vmax-50, vmax, clip=True)
    cmap = plt.get_cmap("viridis")
    fig = plt.figure(figsize=(10, 6), layout="constrained")
    for i, az in enumerate((40, 150)):
        ax = fig.add_subplot(1, 2, i+1, projection="3d")
        coll = Poly3DCollection(v[f]*1000, facecolors=cmap(norm(val)),
                                edgecolors="none", linewidths=0)
        ax.add_collection3d(coll)
        ax.auto_scale_xyz(*(v.T*1000))
        ax.set_box_aspect(np.maximum(np.ptp(v, axis=0), 1e-6))
        ax.view_init(elev=22, azim=az)
        ax.set(xlabel="X (mm)", ylabel="Y (mm)", zlabel="Z (mm)")
    fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), ax=fig.axes,
                 label="Model dB re 20 uPa", shrink=.7)
    fig.suptitle(f"Surface pressure | {freq:g} Hz | original P1 trace, face-centroid display")
    fig.savefig(out/"surface_pressure.png", dpi=160)
    plt.close(fig)


def write_viewer(out):
    """Build a self-contained H/V pressure viewer from completed numerical output."""
    import matplotlib
    from matplotlib import colormaps
    out = Path(out)
    manifest = json.loads((out/"manifest.json").read_text(encoding="utf-8"))
    data = {"frequency": manifest["frequency_hz"], "samples": manifest["samples"],
            "offset": manifest["offset_mm"], "clearance": manifest["clearance_mm"]}
    for key, name in (("seq", "viridis"), ("div", "RdBu_r")):
        data[key] = np.round(colormaps[name](np.linspace(0, 1, 256))[:, :3]*255).astype(int).tolist()
    maxima = []
    with np.load(out/"fields.npz", allow_pickle=False) as z:
        for key in ("h", "v"):
            valid = z[f"{key}_valid"]
            q = z[f"{key}_pressure"]
            maxima.append(float(np.abs(q[valid]).max()))
            data[key] = dict(z=z[f"{key}_z_m"].tolist(),
                             lateral=z[f"{key}_lateral_m"].tolist(),
                             valid=valid.ravel().tolist(),
                             re=np.where(valid, q.real, 0).ravel().tolist(),
                             im=np.where(valid, q.imag, 0).ravel().tolist(),
                             section=z[f"{key}_section_m"].tolist())
    data["amp"] = max(maxima)
    data["high"] = float(spl(data["amp"]))
    if data["amp"] <= 0 or not np.isfinite(data["high"]):
        raise ValueError("No finite nonzero pressure")
    template = Path(__file__).with_name("acoustic_field_viewer.html").read_text(encoding="utf-8")
    (out/"index.html").write_text(template.replace("__FIELD_DATA__", json.dumps(data, allow_nan=False)),
                                 encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("trace", type=Path)
    ap.add_argument("--mesh", type=Path)
    ap.add_argument("--frequency", type=float, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--samples", type=int, default=81)
    ap.add_argument("--offset-mm", type=float, default=.123)
    ap.add_argument("--clearance-mm", type=float, default=5)
    a = ap.parse_args()
    if not 21 <= a.samples <= 201 or a.clearance_mm <= 0 or a.offset_mm == 0:
        ap.error("Use 21..201 samples, positive clearance and nonzero offset")
    t0 = time.perf_counter()
    t, v, f = load_trace(a.trace, a.mesh)
    j = np.where(np.isclose(t["freqs_hz"], a.frequency, rtol=1e-7, atol=0))[0]
    if len(j) != 1:
        ap.error(f"Select an actual stored frequency: {t['freqs_hz'].tolist()}")
    freq = float(t["freqs_hz"][j[0]])
    p = t["pressure"][j[0]]
    check = original_check(t, freq)
    print("Original observation parity:", check, flush=True)
    v, f, p = expand(v, f, p, t["symmetry_plane"])
    span = max(float(np.ptp(v[:, 2])), float(np.max(np.ptp(v[:, :2], axis=0))))
    zlim = (float(v[:, 2].min()-.25*span), float(v[:, 2].max()+1.5*span))
    side = .9*span
    planes = []
    for axis in (0, 1):
        q = evaluate_plane(t, v, f, axis, freq, a.samples, a.offset_mm/1000,
                           a.clearance_mm/1000, zlim, side)
        planes.append(q)
        print(f"Plane {axis}: {q[3].sum()} valid samples; elapsed {time.perf_counter()-t0:.1f}s", flush=True)
    a.out.mkdir(parents=True, exist_ok=False)
    arrays = {"surface_vertices_m": v, "surface_faces": f, "surface_pressure": p, "frequency_hz": freq}
    for label, (z, lateral, q, valid, seg) in zip(("h", "v"), planes):
        arrays.update({f"{label}_z_m": z, f"{label}_lateral_m": lateral,
                       f"{label}_pressure": q, f"{label}_valid": valid, f"{label}_section_m": seg})
    np.savez_compressed(a.out/"fields.npz", **arrays)
    render(a.out, planes, v, f, p, freq, a.clearance_mm/1000)
    manifest = dict(trace=str(a.trace.resolve()), mesh=t["mesh_path"], frequency_hz=freq,
                    trace_sha256=hashlib.sha256(a.trace.read_bytes()).hexdigest(),
                    mesh_sha256=hashlib.sha256(Path(t["mesh_path"]).read_bytes()).hexdigest(),
                    symmetry=t["symmetry_plane"], basis="unit normal acceleration; exp(-i omega t)",
                    offset_mm=a.offset_mm, clearance_mm=a.clearance_mm, samples=a.samples,
                    observation_check=check, elapsed_s=time.perf_counter()-t0,
                    limitations=["section mask only; near-wall quadrature not validated",
                                 "surface display is complex P1 face centroid, not vertex color",
                                 "model SPL uses existing repo normalization, not real-driver SPL"])
    (a.out/"manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    write_viewer(a.out)
    print(json.dumps(manifest, indent=2), flush=True)


if __name__ == "__main__":
    main()
