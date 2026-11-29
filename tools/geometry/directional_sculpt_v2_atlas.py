"""Directional-sculpt v2 atlas plates and group sheets from a built bank (project venv; CPU).

    .venv\\Scripts\\python.exe tools/geometry/directional_sculpt_v2_atlas.py runs/directional_sculpt_v2_2026-11-28 --out docs/evidence/directional_sculpt_v2_2026-11-28/atlas

Per case (plate_<id>.png): the six rendered views; H / 22.5 / 45 / 67.5 / V full meridians (inner wall incl. the
return) over the declared control; wall angle and meridian curvature vs z; axial sections at z/d = 0 ... 3 and core
fractions s = 0.25 ... 1 (physical mm, source circle); the unwrapped signed deviation r - r_ctrl over (z, psi); area
history; normalised Fourier c2 / c4 / c6 vs z. Group sheets (sheet_<group>.png) put front + 3/4 + curvature views of
every case in a group on one common scale. All curves are from the emitted point grid (rows.npz) and all views from
the built mesh; nothing is drawn from a concept image.
"""
import argparse
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np

PSI_SHOW = (0.0, 22.5, 45.0, 67.5, 90.0)
COLS = {0.0: "#1a85ff", 22.5: "#5d3a9b", 45.0: "#40b0a6", 67.5: "#e66100", 90.0: "#d41159"}
Z_OVER_D = (0.0, 0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0)
S_FRACS = (0.25, 0.5, 0.75, 0.9, 1.0)


def load(bank, cid):
    return dict(np.load(bank / cid / "rows.npz"))


def psis_of(d):
    return np.arctan2(d["inner"][:, 0, 1], d["inner"][:, 0, 0])


def row_at(d, psi_deg):
    ps = np.degrees(psis_of(d))
    j = int(np.argmin(np.abs(ps - psi_deg)))
    row = d["inner"][j]
    return np.hypot(row[:, 0], row[:, 1]), row[:, 2]


def wall_curves(rho, z):
    f = int(np.argmax(z))
    rr, zz = rho[: f + 1], z[: f + 1]
    s = np.concatenate(([0], np.cumsum(np.hypot(np.diff(rr), np.diff(zz)))))
    th = np.unwrap(np.arctan2(np.gradient(rr, s), np.gradient(zz, s)))
    kap = np.gradient(th, s)
    return zz, np.degrees(th), kap


def section(d, z):
    ps = psis_of(d)
    R = []
    for row in d["inner"]:
        f = int(np.argmax(row[:, 2]))
        R.append(np.interp(z, row[: f + 1, 2], np.hypot(row[: f + 1, 0], row[: f + 1, 1]), right=np.nan))
    R = np.array(R)
    phi = np.linspace(0, 2 * math.pi, 721)
    fold = np.arctan2(np.abs(np.sin(phi)), np.abs(np.cos(phi)))
    r = np.interp(fold, ps, R)
    return r * np.cos(phi), r * np.sin(phi)


def plate(bank, cid, man, out):
    row = man[cid]
    d = load(bank, cid)
    ctl = row.get("control")
    c = load(bank, ctl) if ctl and (bank / ctl / "rows.npz").exists() else None
    r0 = float(row["descriptors"]["r0_mm"])
    L = float(row["descriptors"]["forward_core_min_z_mm"])
    fig = plt.figure(figsize=(26, 21), dpi=80)
    gs = fig.add_gridspec(4, 6, height_ratios=[1.0, 1.05, 1.0, 1.0])
    for k, v in enumerate(("front", "q34", "rear", "side", "top", "curv")):
        ax = fig.add_subplot(gs[0, k])
        p = bank / cid / "views" / f"{v}.png"
        if p.exists():
            ax.imshow(mpimg.imread(p))
        ax.axis("off")
        ax.set_title({"front": "front (ortho; red = source face)", "q34": "front 3/4", "rear": "rear 3/4 (exposed shell)",
                      "side": "side", "top": "top", "curv": "mean curvature (blue concave / red convex)"}[v], fontsize=10)
    ax = fig.add_subplot(gs[1, 0:2])
    for psi in PSI_SHOW:
        rho, z = row_at(d, psi)
        ax.plot(z, rho, color=COLS[psi], lw=1.8, label=f"{psi:g} deg")
        if c is not None:
            rc, zc = row_at(c, psi)
            ax.plot(zc, rc, color=COLS[psi], lw=0.9, ls=":")
    ax.set_aspect("equal"); ax.grid(alpha=0.3); ax.legend(fontsize=8, loc="upper left")
    ax.set_title(f"inner-wall meridians incl. return (dotted = control {ctl})", fontsize=10)
    ax.set_xlabel("z (mm)"); ax.set_ylabel("rho (mm)")
    ax = fig.add_subplot(gs[1, 2])
    for psi in PSI_SHOW:
        rho, z = row_at(d, psi)
        ax.plot(z, rho / r0, color=COLS[psi], lw=1.6)
        if c is not None:
            rc, zc = row_at(c, psi)
            ax.plot(zc, rc / r0, color=COLS[psi], lw=0.8, ls=":")
    ax.axhline(1.0, color="k", lw=0.6, ls="--"); ax.set_xlim(0, 4 * 2 * r0); ax.set_ylim(0.3, 3.0)
    ax.set_title("throat zoom r / r0 to z = 4 d", fontsize=10); ax.grid(alpha=0.3); ax.set_xlabel("z (mm)")
    for k, (key, ttl) in enumerate((("th", "wall angle (deg) vs z, forward core"), ("kap", "meridian curvature (1/mm)"))):
        ax = fig.add_subplot(gs[1, 3 + k])
        for psi in (0.0, 45.0, 90.0):
            zz, th, kap = wall_curves(*row_at(d, psi))
            ax.plot(zz, th if key == "th" else kap, color=COLS[psi], lw=1.5)
            if c is not None:
                zc, thc, kc = wall_curves(*row_at(c, psi))
                ax.plot(zc, thc if key == "th" else kc, color=COLS[psi], lw=0.8, ls=":")
        ax.grid(alpha=0.3); ax.set_title(ttl, fontsize=10); ax.set_xlabel("z (mm)")
        if key == "kap":
            ax.set_ylim(-0.04, 0.08)
    ax = fig.add_subplot(gs[1, 5])
    ax.axis("off")
    dd = row["descriptors"]
    vc = row.get("vs_control") or {}
    lines = [f"{cid}  [{row.get('group')}]", (row.get("purpose") or "")[:180],
             f"r0 {r0:g} mm; min r/r0 {dd['min_r_over_r0']:.3f} at psi {dd['waist_psi_deg']:.0f}, z {dd['waist_z_mm']:.1f} mm "
             f"({dd['waist_z_over_d']:.2f} d)",
             f"recross {dd['recross_z_mm']} mm; disk occlusion {dd['source_disk_occlusion']:.3f}",
             f"area min {dd['area_min_over_source']:.3f} x source; A/hull min {dd['hull_ratio_min']:.3f}",
             f"outer {dd['outer_W_mm']:.0f} x {dd['outer_H_mm']:.0f} x {dd['outer_D_mm']:.0f} mm",
             f"front aperture (roll-on) {dd['front_aperture_W_mm']:.0f} x {dd['front_aperture_H_mm']:.0f} mm",
             f"entry angle {dd['entry_angle_deg_range'][0]:.2f} .. {dd['entry_angle_deg_range'][1]:.2f} deg",
             f"shell offset {dd['shell_offset_mm_minmax'][0]:.2f} .. {dd['shell_offset_mm_minmax'][1]:.2f} mm",
             f"mesh: {row.get('status')} tri {row.get('n_triangles')} epw {row.get('mesh_epw')} sha {row.get('mesh_sha16')}"]
    if vc:
        lines.append(f"vs {ctl}: max |delta| {vc['max_abs_delta_mm']:.1f} mm; contiguous >= {vc['threshold_mm']:.1f} mm in "
                     f"0.4-0.8 L: {vc['contiguous_in_0.4-0.8L_mm']:.0f} mm ({vc['contiguous_fraction_of_L']:.2f} L); last z/L "
                     f"{vc['last_z_over_L'] if vc['last_z_over_L'] is None else round(vc['last_z_over_L'], 2)}")
    import textwrap
    ax.text(0, 1, "\n".join(textwrap.fill(s, 52) for s in lines), va="top", fontsize=9, family="monospace")
    # sections
    for k, (levels, ttl) in enumerate(((["%g d" % v for v in Z_OVER_D], "axial sections at z / d"),
                                      (["s %g" % v for v in S_FRACS], "axial sections at forward-core fraction s"))):
        ax = fig.add_subplot(gs[2, 2 * k: 2 * k + 2])
        zs = [v * 2 * r0 for v in Z_OVER_D] if k == 0 else [v * L - (0.5 if v == 1.0 else 0.0) for v in S_FRACS]
        cmap = plt.get_cmap("viridis")
        for i, (zz, lab) in enumerate(zip(zs, levels)):
            x, y = section(d, max(zz, 1e-6))
            ax.plot(x, y, color=cmap(i / max(1, len(zs) - 1)), lw=1.3, label=f"{lab} (z {zz:.0f})")
            if c is not None:
                xc, yc = section(c, max(zz, 1e-6))
                ax.plot(xc, yc, color=cmap(i / max(1, len(zs) - 1)), lw=0.6, ls=":")
        t = np.linspace(0, 2 * math.pi, 200)
        ax.fill(r0 * np.cos(t), r0 * np.sin(t), color="#ffd6d6", zorder=0)
        ax.set_aspect("equal"); ax.grid(alpha=0.2); ax.legend(fontsize=7, loc="upper right", ncol=2)
        ax.set_title(ttl + " (mm; pink = source disk; dotted = control)", fontsize=10)
        if k == 0:
            lim = 3.2 * 2 * r0
            ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim)
    ax = fig.add_subplot(gs[2, 4:6])
    if c is not None:
        z = d["z"] if d["z"][-1] <= c["z"][-1] else c["z"]
        Ra = np.stack([np.interp(z, d["z"], r) for r in d["R"]])
        Rc = np.stack([np.interp(z, c["z"], r) for r in c["R"]])
        if Rc.shape[0] != Ra.shape[0]:
            Rc = np.stack([np.interp(d["psis"], c["psis"], Rc[:, j]) for j in range(len(z))], axis=1)
        delta = Ra - Rc
        lim = max(1.0, float(np.nanpercentile(np.abs(delta), 99)))
        im = ax.pcolormesh(z, np.degrees(d["psis"]), delta, cmap="RdBu_r", vmin=-lim, vmax=lim, shading="nearest")
        fig.colorbar(im, ax=ax, label="r - r_ctrl (mm)")
        for f in (0.4, 0.8):
            ax.axvline(f * z[-1], color="k", lw=0.6, ls="--")
        ax.set_title(f"unwrapped signed deviation vs {ctl} (dashed: 0.4 L / 0.8 L)", fontsize=10)
    else:
        ax.text(0.5, 0.5, "no matched control declared", ha="center")
    ax.set_xlabel("z (mm)"); ax.set_ylabel("psi (deg, 0 = H)")
    ax = fig.add_subplot(gs[3, 0:2])
    a0 = math.pi * r0 ** 2
    ax.plot(d["z"], d["area"] / a0, color="k", lw=1.6, label=cid)
    if c is not None:
        ax.plot(c["z"], c["area"] / (math.pi * r0 ** 2), color="#7f7f7f", lw=1.0, ls=":", label=str(ctl))
    ax.set_yscale("log"); ax.grid(alpha=0.3, which="both"); ax.legend(fontsize=8)
    ax.set_title("section area / source area (forward core)", fontsize=10); ax.set_xlabel("z (mm)")
    ax = fig.add_subplot(gs[3, 2:4])
    for n, col in (("c2", "#1a85ff"), ("c4", "#d41159"), ("c6", "#40b0a6")):
        ax.plot(d["z"], d[n], color=col, lw=1.6, label=n)
        if c is not None:
            ax.plot(c["z"], c[n], color=col, lw=0.8, ls=":")
    ax.axhline(0, color="k", lw=0.5); ax.grid(alpha=0.3); ax.legend(fontsize=8)
    ax.set_title("normalised Fourier coefficients of r(psi) vs z (2 <r cos n psi> / <r>)", fontsize=10)
    ax.set_xlabel("z (mm)")
    ax = fig.add_subplot(gs[3, 4:6])
    for psi in PSI_SHOW:
        rho, z = row_at(d, psi)
        f = int(np.argmax(z))
        zz = np.linspace(0, z[f], 400)
        rr = np.interp(zz, z[: f + 1], rho[: f + 1])
        if c is not None:
            rc, zc = row_at(c, psi)
            fc = int(np.argmax(zc))
            ax.plot(zz, rr - np.interp(zz, zc[: fc + 1], rc[: fc + 1]), color=COLS[psi], lw=1.4, label=f"{psi:g}")
    ax.axhline(0, color="k", lw=0.5); ax.grid(alpha=0.3); ax.legend(fontsize=8, title="psi")
    ax.set_title("meridian displacement r - r_ctrl along z (5 meridians)", fontsize=10); ax.set_xlabel("z (mm)")
    fig.suptitle(f"directional-sculpt v2 bank: {cid} - SIMULATED GEOMETRY (emitted point grid + built verify mesh), "
                 "LABELED HYPOTHESIS, not a product replica", fontsize=14)
    fig.tight_layout(rect=(0, 0, 1, 0.975))
    fig.savefig(out / f"plate_{cid}.png")
    plt.close(fig)


def group_sheet(bank, man, group, ids, out, views=("front", "q34", "rear", "curv")):
    ids = [i for i in ids if (bank / i / "views" / "front.png").exists()]
    if not ids:
        return
    fig, axs = plt.subplots(len(ids), len(views), figsize=(4.2 * len(views), 3.3 * len(ids)), dpi=90, squeeze=False)
    for r, cid in enumerate(ids):
        for k, v in enumerate(views):
            axs[r, k].imshow(mpimg.imread(bank / cid / "views" / f"{v}.png"))
            axs[r, k].axis("off")
        dd = man[cid]["descriptors"]
        axs[r, 0].set_title(f"{cid}: waist {dd['min_r_over_r0']:.2f} r0, {dd['outer_W_mm']:.0f}x{dd['outer_H_mm']:.0f}x"
                            f"{dd['outer_D_mm']:.0f}", fontsize=9, loc="left")
    fig.suptitle(f"group {group}: built meshes, one camera scale per group (SIMULATED GEOMETRY)", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.98))
    fig.savefig(out / f"sheet_{group}.png")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bank")
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    bank, out = Path(a.bank), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    man = json.loads((bank / "manifest.json").read_text())
    groups = {}
    for cid, row in man.items():
        if row.get("status") == "refused":
            continue
        groups.setdefault(row.get("group"), []).append(cid)
        if a.only and cid not in a.only:
            continue
        plate(bank, cid, man, out)
        print("plate", cid, flush=True)
    for g, ids in groups.items():
        group_sheet(bank, man, g, ids, out)


if __name__ == "__main__":
    main()
