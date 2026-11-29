"""Same-scale geometry check of BUILT meshes: control vs candidate (CPU only; outside every digest).

For each pair of gmsh meshes (quarter models, metres, z = axis, throat at z = 0) this script slices the
emitted triangles, never the analytic curves, and writes one overlay figure plus numbers:

* H / V / 45 deg meridian sections (planes y = 0.25 mm, x = 0.25 mm, x = y), control vs candidate;
* axial cross-sections at fixed z: throat (z 0.5 mm), 20 / 40 / 60 % of the control's H pre-roll arc, and
  1 mm before the control's H roll-on (forward, max-z) station;
* wall angle along the H and V inner pre-roll arcs vs arc fraction;
* wall (shell) thickness along the H and V inner pre-roll arcs (distance to the rest of the section);
* topology of the whole surface: non-manifold edges, open edges off the two symmetry planes, orientation;
* self-crossings of every section polyline (7 meridians, 40 axial levels): a fold or self-intersection shows
  up as a crossing;
* identity: driver (tag 2) node set, throat circle, and the post-roll part of each meridian (return, lip,
  rim) control vs candidate, as a symmetric polyline distance.

    .venv\\Scripts\\python.exe docs/evidence/cd_backbone_geometry_check_2026-11-28/geometry_check.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import gmsh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
M = REPO / "scratch" / "geomcheck"
C_CTRL, C_CAND = "#4d4d4d", "#e66100"

BB = "examples/typologies/cd_backbone_2026-11-25/"
VAR = "examples/typologies/cd_variants_2026-11-25/"
PAIRS = [  # tag, control mesh, candidate mesh, mesh folder, candidate config (analytic rows; None = mesh only)
    ("1_rolled", "rolled_bb_control", "rolled_bb_h065_th025", "m", BB + "rolled_bb_h065_th025.yaml"),
    ("2_rolled2", "rolled2_bb_control", "rolled2_bb_h065_th025", "m", BB + "rolled2_bb_h065_th025.yaml"),
    ("3_lame", "lame_bb_control_m040", "lame_bb_h100_m040_t25_r20", "m", BB + "lame_bb_h100_m040_t25_r20.yaml"),
    ("4a_lcl_parent_vs_control", "lcl_parent", "lcl_control", "m", None),
    ("4b_lcl", "lcl_control", "lcl_bb_h100_v000_t25_r30", "m", VAR + "lcl_bb_h100_v000_t25_r30.yaml"),
    ("5_sculpt", "B0s_station", "S_h10", "sculpt/meshes", None),
]


def analytic(cfg_rel):
    """Analytic inner/outer rows of the candidate and of its neutral twin (g_bb_h = g_bb_v = 0) + backbone meta."""
    sys.path.insert(0, str(REPO))
    from hornlab_search.config import brief_for_envelope_adapter, load_config
    from hornlab_search.design.generators import cd_backbone_family, cd_backbone_rows_family
    cfg = load_config(REPO / cfg_rel)
    gen = {k: v for k, v in cfg.generator.items() if k != "seed_policy"}
    brief = brief_for_envelope_adapter(cfg.brief)
    out = {}
    for neutral in (True, False):
        knobs = dict(cfg.seed_params)
        if neutral:
            knobs.update(g_bb_h=0.0, g_bb_v=0.0)
        for fam in (cd_backbone_family, cd_backbone_rows_family):
            if fam.is_family_spec(gen):
                r = fam.resolve_grid(fam.design_params(gen, knobs, brief)["grid"], brief)
                out["ctrl" if neutral else "cand"] = r
    return out


def row_curve(inner, j, plane):
    row = inner[j]
    f = int(np.argmax(row[:, 2]))
    r = row[:f + 1, 0] if plane == "H" else row[:f + 1, 1]
    P = np.column_stack([r, row[:f + 1, 2]])
    return P


def load(path: Path):
    gmsh.initialize()
    gmsh.option.setNumber("General.Verbosity", 0)
    gmsh.open(str(path))
    tags, xyz, _ = gmsh.model.mesh.getNodes()
    idx = {int(t): i for i, t in enumerate(tags)}
    xyz = np.asarray(xyz).reshape(-1, 3) * 1000.0
    tri = {}
    for dim, pt in gmsh.model.getPhysicalGroups():
        if dim != 2:
            continue
        rows = []
        for ent in gmsh.model.getEntitiesForPhysicalGroup(dim, pt):
            types, _, nodes = gmsh.model.mesh.getElements(2, ent)
            for t, n in zip(types, nodes):
                if t == 2:
                    rows.append(np.asarray(n, dtype=np.int64).reshape(-1, 3))
        tri[int(pt)] = np.vectorize(idx.get)(np.vstack(rows))
    gmsh.finalize()
    return xyz, tri


def topology(xyz, tris):
    t = np.vstack(list(tris.values()))
    e = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    key = np.sort(e, axis=1)
    uniq, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    nonmanifold = int((cnt > 2).sum())
    open_e = uniq[cnt == 1]
    p = xyz[open_e]
    on_sym = (np.abs(p[..., 0]).max(axis=1) < 1e-6) | (np.abs(p[..., 1]).max(axis=1) < 1e-6)
    # orientation: every interior edge is used once in each direction
    directed = {}
    for a, b in e:
        directed[(a, b)] = directed.get((a, b), 0) + 1
    bad = sum(1 for (a, b), n in directed.items() if n > 1)
    return {"triangles": int(len(t)), "nonmanifold_edges": nonmanifold,
            "open_edges_off_symmetry_planes": int((~on_sym).sum()), "orientation_conflicts": int(bad)}


def slice_plane(xyz, tri, n, d):
    """Segments where the triangle soup crosses the plane n.x = d (n unit)."""
    s = xyz @ n - d
    st = s[tri]
    segs = []
    for k in range(3):
        a, b = tri[:, k], tri[:, (k + 1) % 3]
    pts = []
    for (i, j) in ((0, 1), (1, 2), (2, 0)):
        si, sj = st[:, i], st[:, j]
        cross = (si * sj) < 0
        tt = np.where(cross, si / np.where(cross, si - sj, 1.0), np.nan)
        pi, pj = xyz[tri[:, i]], xyz[tri[:, j]]
        pts.append(pi + tt[:, None] * (pj - pi))
    pts = np.stack(pts, axis=1)  # (T, 3 edges, 3)
    ok = ~np.isnan(pts[..., 0])
    two = ok.sum(axis=1) == 2
    for p, m in zip(pts[two], ok[two]):
        q = p[m]
        segs.append((q[0], q[1]))
    return segs


def chain(segs, tol=1e-6):
    """Join segments into polylines (exact shared points come from shared mesh edges)."""
    from collections import defaultdict
    keyf = lambda p: tuple(np.round(p / tol).astype(np.int64))
    adj = defaultdict(list)
    for i, (a, b) in enumerate(segs):
        adj[keyf(a)].append((i, 0)); adj[keyf(b)].append((i, 1))
    used = np.zeros(len(segs), bool)
    out = []
    for s0 in range(len(segs)):
        if used[s0]:
            continue
        used[s0] = True
        line = [segs[s0][0], segs[s0][1]]
        for direction in (1, -1):
            while True:
                end = line[-1] if direction == 1 else line[0]
                nxt = None
                for i, w in adj[keyf(end)]:
                    if not used[i]:
                        nxt = (i, w); break
                if nxt is None:
                    break
                i, w = nxt
                used[i] = True
                p = segs[i][1 - w]
                if direction == 1:
                    line.append(p)
                else:
                    line.insert(0, p)
        out.append(np.array(line))
    return out


def crossings(poly2d):
    """Count proper crossings between non-adjacent segments of a 2D polyline."""
    p = poly2d
    a, b = p[:-1], p[1:]
    n = len(a)
    if n < 4:
        return 0
    def orient(p, q, r):
        return np.sign((q[..., 0] - p[..., 0]) * (r[..., 1] - p[..., 1]) - (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0]))
    A1, B1 = a[:, None, :], b[:, None, :]
    A2, B2 = a[None, :, :], b[None, :, :]
    o1, o2 = orient(A1, B1, A2), orient(A1, B1, B2)
    o3, o4 = orient(A2, B2, A1), orient(A2, B2, B1)
    hit = (o1 * o2 < 0) & (o3 * o4 < 0)
    ii, jj = np.triu_indices(n, k=2)
    closed = np.allclose(p[0], p[-1])
    keep = ~((ii == 0) & (jj == n - 1)) if closed else np.ones_like(ii, bool)
    return int(hit[ii[keep], jj[keep]].sum())


def meridian(xyz, tri, psi_deg):
    """Section with the meridian plane at azimuth psi; returns list of (s, z) polylines, s = radial coord."""
    psi = math.radians(psi_deg)
    if psi_deg == 0:
        n, d = np.array([0.0, 1.0, 0.0]), 0.25
    elif psi_deg == 90:
        n, d = np.array([1.0, 0.0, 0.0]), 0.25
    else:
        n, d = np.array([-math.sin(psi), math.cos(psi), 0.0]), 0.05
    u = np.array([math.cos(psi), math.sin(psi), 0.0]) if psi_deg not in (0, 90) else (
        np.array([1.0, 0.0, 0.0]) if psi_deg == 0 else np.array([0.0, 1.0, 0.0]))
    lines = chain(slice_plane(xyz, tri, n, d))
    return [np.column_stack([L @ u, L[:, 2]]) for L in lines]


def inner_preroll(lines, r0):
    """From the section's longest polyline: start at the inner throat point, walk forward to the first z max."""
    L = max(lines, key=len)
    i0 = int(np.argmin(np.hypot(L[:, 0] - r0, L[:, 1] - 0.0)))
    # orient so z increases from the throat point
    fwd = L[i0:] if (i0 + 1 < len(L) and L[min(i0 + 3, len(L) - 1), 1] > L[i0, 1]) else L[:i0 + 1][::-1]
    rest = L[:i0 + 1][::-1] if fwd is L[i0:] else L[i0:]
    zmax, f = -1e9, 0
    for k, (s, z) in enumerate(fwd):
        if z > zmax:
            zmax, f = z, k
        elif z < zmax - 0.5:
            break
    return fwd[:f + 1], fwd[f:], L


def arclen(P):
    return np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])


def seg_dist(points, P):
    """Min distance from each point to polyline P (segments)."""
    a, b = P[:-1], P[1:]
    ab = b - a
    L2 = np.maximum((ab ** 2).sum(1), 1e-18)
    out = np.empty(len(points))
    for k, q in enumerate(points):
        t = np.clip(((q - a) * ab).sum(1) / L2, 0, 1)
        out[k] = np.sqrt((((a + t[:, None] * ab) - q) ** 2).sum(1)).min()
    return out


def thickness(pre, full):
    """For each inner pre-roll point, distance to the part of the section > 8 mm away along the curve."""
    s_full = arclen(full)
    res = []
    for q in pre:
        k = int(np.argmin(np.hypot(*(full - q).T)))
        far = np.abs(s_full - s_full[k]) > 8.0
        idx = np.where(far)[0]
        # split into contiguous runs and take the min distance over runs
        best = np.inf
        if idx.size:
            runs = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)
            for r in runs:
                if len(r) >= 2:
                    best = min(best, seg_dist(q[None, :], full[r])[0])
        res.append(best)
    return np.array(res)


def wall_angle(pre):
    d = np.diff(pre, axis=0)
    th = np.degrees(np.arctan2(d[:, 0], d[:, 1]))
    s = arclen(pre)
    mid = 0.5 * (s[1:] + s[:-1]) / s[-1]
    return mid, th


def axial(xyz, tri, z):
    lines = chain(slice_plane(xyz, tri, np.array([0.0, 0.0, 1.0]), z))
    return [L[:, :2] for L in lines]


def sym_dist(P, Q):
    if len(P) < 2 or len(Q) < 2:
        return float("nan")
    return float(max(seg_dist(P, Q).max(), seg_dist(Q, P).max()))


def far_dev(FA, FB, pres, keep_out=4.0):
    """Max distance between the two full sections over points > keep_out mm from both inner pre-roll arcs
    (i.e. the return, lip, rim and the outer shell of the return), both directions."""
    worst = 0.0
    for P, Q in ((FA, FB), (FB, FA)):
        near = np.min([seg_dist(P, R) for R in pres], axis=0)
        sel = P[near > keep_out]
        if len(sel):
            worst = max(worst, float(seg_dist(sel, Q).max()))
    return worst


def analyse(tag, a_name, b_name, sub, cfg_rel):
    pa, pb = M / sub / a_name / "mesh.msh", M / sub / b_name / "mesh.msh"
    xa, ta = load(pa)
    xb, tb = load(pb)
    wa, wb = ta[1], tb[1]
    r0 = 18.0
    out = {"pair": tag, "control": a_name, "candidate": b_name,
           "topology": {a_name: topology(xa, ta), b_name: topology(xb, tb)}}
    # driver face identity
    sa, sb = xa[np.unique(ta[2])], xb[np.unique(tb[2])]
    out["driver_nodes"] = {"n": [len(sa), len(sb)],
                           "max_nn_mm": float(max(seg_dist(sa, np.repeat(sb, 2, 0)).max(), 0)) if len(sa) == len(sb) else None,
                           "radius_mm": [float(np.hypot(sa[:, 0], sa[:, 1]).max()), float(np.hypot(sb[:, 0], sb[:, 1]).max())],
                           "z_mm": [float(sa[:, 2].max()), float(sb[:, 2].max())]}
    out["driver_nodes"].pop("max_nn_mm")
    for nm, S in ((a_name, sa), (b_name, sb)):
        rim = S[np.hypot(S[:, 0], S[:, 1]) > 17.5]
        out["driver_nodes"][nm + "_rim_radius_minmax_mm"] = [float(np.hypot(*rim[:, :2].T).min()), float(np.hypot(*rim[:, :2].T).max())]
        out["driver_nodes"][nm + "_rim_z_minmax_mm"] = [float(rim[:, 2].min()), float(rim[:, 2].max())]
    secs = {}
    for psi in (0, 15, 30, 45, 60, 75, 90):
        secs[psi] = (meridian(xa, wa, psi), meridian(xb, wb, psi))
    # fold / self-crossing scan
    cr = {"meridian": {}, "axial_total": [0, 0]}
    for psi, (A, B) in secs.items():
        cr["meridian"][psi] = [sum(crossings(L) for L in A), sum(crossings(L) for L in B)]
    zmax_body = None
    pre = {}
    for psi in (0, 45, 90):
        A, B = secs[psi]
        preA, postA, fullA = inner_preroll(A, r0 if psi != 90 else r0)
        preB, postB, fullB = inner_preroll(B, r0)
        pre[psi] = (preA, postA, fullA, preB, postB, fullB)
    zf = pre[0][0][-1, 1]
    for z in np.linspace(0.5, max(xa[:, 2].max(), xb[:, 2].max()) - 0.5, 40):
        cr["axial_total"][0] += sum(crossings(L) for L in axial(xa, wa, z))
        cr["axial_total"][1] += sum(crossings(L) for L in axial(xb, wb, z))
    out["self_crossings"] = cr
    # identity of return/lip/rim (post-roll part) and throat
    ident = {}
    for psi in (0, 45, 90):
        preA, postA, fullA, preB, postB, fullB = pre[psi]
        ident[psi] = {"forward_station_mm": [preA[-1].round(3).tolist(), preB[-1].round(3).tolist()],
                      "return_lip_rim_max_dev_mm": far_dev(fullA, fullB, [preA, preB]),
                      "preroll_max_dev_mm": float(seg_dist(preB, preA).max()),
                      "entrance_deg": [float(wall_angle(preA[:4])[1][0]), float(wall_angle(preB[:4])[1][0])]}
    out["identity"] = ident
    # wall angle / thickness along the arcs
    wt = {}
    for psi in (0, 90):
        preA, postA, fullA, preB, postB, fullB = pre[psi]
        uA, thA = wall_angle(preA)
        uB, thB = wall_angle(preB)
        tA, tB = thickness(preA, fullA), thickness(preB, fullB)
        sel = lambda u, x: x[(u > 0.2) & (u < 0.6)]
        wt[psi] = {"arc_mm": [float(arclen(preA)[-1]), float(arclen(preB)[-1])],
                   "angle_20_60_mean_deg": [float(sel(uA, thA).mean()), float(sel(uB, thB).mean())],
                   "angle_20_60_range_deg": [float(np.ptp(sel(uA, thA))), float(np.ptp(sel(uB, thB)))],
                   "max_turn_deg_per_seg": [float(np.abs(np.diff(thA)).max()), float(np.abs(np.diff(thB)).max())],
                   "thickness_mm_min_max": [[float(tA[1:-1].min()), float(tA[1:-1].max())],
                                            [float(tB[1:-1].min()), float(tB[1:-1].max())]],
                   "_curves": (uA, thA, uB, thB, arclen(preA) / arclen(preA)[-1], tA, arclen(preB) / arclen(preB)[-1], tB)}
    # axial levels from the control's H pre-roll arc
    preA = pre[0][0]
    sA = arclen(preA) / arclen(preA)[-1]
    levels = [("throat z 0.5", 0.5)] + [(f"{int(f*100)} % arc", float(np.interp(f, sA, preA[:, 1]))) for f in (0.2, 0.4, 0.6)]
    levels.append(("roll-on - 1 mm", float(preA[-1, 1] - 1.0)))
    ax_sec = [(lab, z, axial(xa, wa, z), axial(xb, wb, z)) for lab, z in levels]
    # throat circle at z 0.5
    th0 = ax_sec[0]
    rA = np.concatenate([np.hypot(*L.T) for L in th0[2]]); rB = np.concatenate([np.hypot(*L.T) for L in th0[3]])
    out["throat_z0.5_inner_radius_mm"] = [[float(rA[rA < 30].min()), float(rA[rA < 30].max())],
                                          [float(rB[rB < 30].min()), float(rB[rB < 30].max())]]
    out["axial_levels_z_mm"] = {lab: round(z, 2) for lab, z, *_ in ax_sec}
    an = None
    if cfg_rel:
        res = analytic(cfg_rel)
        ci, ni = res["ctrl"]["inner_points"], res["cand"]["inner_points"]
        co, no = np.asarray(res["ctrl"].get("outer_points", np.zeros(0))), np.asarray(res["cand"].get("outer_points", np.zeros(0)))
        d = np.linalg.norm(ni - ci, axis=2)
        fwd = [int(np.argmax(ni[j, :, 2])) for j in range(ni.shape[0])]
        an = {"backbone_rows": res["cand"]["meta"].get("backbone_rows"),
              "inner_max_move_mm": float(d.max()),
              "throat_station_max_move_mm": float(d[:, 0].max()),
              "forward_and_after_max_move_mm": float(max(d[j, fwd[j]:].max() for j in range(len(fwd)))),
              "rim_max_move_mm": float(d[:, -1].max()),
              "forward_station_index_same": bool(all(int(np.argmax(ci[j, :, 2])) == fwd[j] for j in range(len(fwd)))),
              "outer_after_forward_max_move_mm": float(max(np.linalg.norm(no[j, fwd[j]:] - co[j, fwd[j]:], axis=1).max() for j in range(len(fwd)))) if co.shape == ci.shape else None,
              "shell_offset_mm_minmax": [float(np.linalg.norm(no - ni, axis=2).min()), float(np.linalg.norm(no - ni, axis=2).max())] if no.shape == ni.shape else None,
              "rows_moved_gt_0.05mm": int((d.max(axis=1) > 0.05).sum()), "rows": int(d.shape[0])}
        curves = {}
        for plane, j in (("H", 0), ("V", -1)):
            cur = []
            for inner in (ci, ni):
                P = row_curve(inner, j, plane)
                u, th = wall_angle(P)
                cur.append((u, th))
            curves[plane] = cur
            sel = lambda u, x: x[(u > 0.2) & (u < 0.6)]
            an[f"{plane}_angle_20_60_mean_deg"] = [float(sel(*cur[0]).mean()), float(sel(*cur[1]).mean())]
            an[f"{plane}_max_turn_deg_per_station"] = [float(np.abs(np.diff(cur[0][1])).max()), float(np.abs(np.diff(cur[1][1])).max())]
        wt["_analytic"] = curves
    out["analytic"] = an
    plot(tag, a_name, b_name, secs, pre, wt, ax_sec)
    wt.pop("_analytic", None)
    for psi in wt:
        wt[psi].pop("_curves")
    out["arc"] = wt
    return out


def plot(tag, a, b, secs, pre, wt, ax_sec):
    fig = plt.figure(figsize=(18, 11.5), dpi=110)
    gs = fig.add_gridspec(3, 5, height_ratios=[1.25, 1, 1])
    for k, (psi, title) in enumerate(((0, "H meridian (y = 0.25 mm)"), (90, "V meridian (x = 0.25 mm)"))):
        ax = fig.add_subplot(gs[0, 2 * k:2 * k + 2]) if k == 0 else fig.add_subplot(gs[0, 2:4])
        A, B = secs[psi]
        for L in A:
            ax.plot(L[:, 1], L[:, 0], color=C_CTRL, lw=1.6)
        for L in B:
            ax.plot(L[:, 1], L[:, 0], color=C_CAND, lw=1.0, ls="--")
        ax.set_aspect("equal"); ax.set_title(title); ax.set_xlabel("z (mm)"); ax.set_ylabel("x (mm)" if psi == 0 else "y (mm)")
        ax.grid(alpha=0.3)
    ax = fig.add_subplot(gs[0, 4])
    A, B = secs[0]
    for L in A:
        ax.plot(L[:, 1], L[:, 0], color=C_CTRL, lw=1.6)
    for L in B:
        ax.plot(L[:, 1], L[:, 0], color=C_CAND, lw=1.0, ls="--")
    ax.set_xlim(-5, 60); ax.set_ylim(10, 60); ax.set_aspect("equal"); ax.set_title("H throat zoom (driver tangent)")
    ax.grid(alpha=0.3)
    # wall angles
    for k, psi in enumerate((0, 90)):
        ax = fig.add_subplot(gs[1, k])
        uA, thA, uB, thB, *_ = wt[psi]["_curves"]
        ax.plot(uA, thA, color=C_CTRL, lw=1.4, label=a); ax.plot(uB, thB, color=C_CAND, lw=1.2, ls="--", label=b)
        ax.axvspan(0.2, 0.4, color="#1a85ff", alpha=0.08)
        if "_analytic" in wt:
            (ua, ta_), (ub, tb_) = wt["_analytic"]["H" if psi == 0 else "V"]
            ax.plot(ua, ta_, color="#1a85ff", lw=0.8, label="analytic row, control")
            ax.plot(ub, tb_, color="#994f00", lw=0.8, label="analytic row, candidate")
        ax.set_title(f"{'H' if psi == 0 else 'V'} wall angle vs pre-roll arc fraction")
        ax.set_xlabel("arc fraction"); ax.set_ylabel("deg"); ax.grid(alpha=0.3)
        if k == 0:
            ax.legend(fontsize=8)
    for k, psi in enumerate((0, 90)):
        ax = fig.add_subplot(gs[1, 2 + k])
        *_, sA, tA, sB, tB = wt[psi]["_curves"]
        ax.plot(sA[1:-1], tA[1:-1], color=C_CTRL, lw=1.4); ax.plot(sB[1:-1], tB[1:-1], color=C_CAND, lw=1.2, ls="--")
        ax.axhline(3.0, color="k", lw=0.6, ls=":")
        ax.set_ylim(0, 6); ax.set_title(f"{'H' if psi == 0 else 'V'} shell thickness along pre-roll")
        ax.set_xlabel("arc fraction"); ax.set_ylabel("mm"); ax.grid(alpha=0.3)
    ax = fig.add_subplot(gs[1, 4])
    A, B = secs[45]
    for L in A:
        ax.plot(L[:, 1], L[:, 0], color=C_CTRL, lw=1.6)
    for L in B:
        ax.plot(L[:, 1], L[:, 0], color=C_CAND, lw=1.0, ls="--")
    ax.set_aspect("equal"); ax.set_title("45 deg meridian"); ax.grid(alpha=0.3); ax.set_xlabel("z (mm)")
    for k, (lab, z, A, B) in enumerate(ax_sec):
        ax = fig.add_subplot(gs[2, k])
        for L in A:
            ax.plot(L[:, 0], L[:, 1], color=C_CTRL, lw=1.6)
        for L in B:
            ax.plot(L[:, 0], L[:, 1], color=C_CAND, lw=1.0, ls="--")
        ax.set_aspect("equal"); ax.set_title(f"axial section: {lab} (z {z:.1f} mm)", fontsize=9); ax.grid(alpha=0.3)
        ax.set_xlim(left=0); ax.set_ylim(bottom=0)
    fig.suptitle(f"{tag}: {a} (grey, solid) vs {b} (orange, dashed) - sections of the BUILT verify meshes, same scale", fontsize=13)
    fig.tight_layout()
    fig.savefig(HERE / f"overlay_{tag}.png")
    plt.close(fig)


def main():
    only = set(sys.argv[1:])
    res = []
    for p in PAIRS:
        if only and p[0] not in only:
            continue
        r = analyse(*p)
        res.append(r)
        h = r["arc"][0]
        print(f"{p[0]:28s} topo {r['topology']} cross {r['self_crossings']} driver {r['driver_nodes']}")
        print(f"   H angle20-60 {h['angle_20_60_mean_deg']} turn {h['max_turn_deg_per_seg']} thick {h['thickness_mm_min_max']}")
        print(f"   ident {json.dumps(r['identity'])}")
        print(f"   analytic {json.dumps(r['analytic'])}")
    (HERE / "geometry_check.json").write_text(json.dumps(res, indent=1, default=float) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
