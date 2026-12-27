"""Shape 0, the reference: the same base horn as a separate part (3 mm shell) hung in front of the library 12-inch box, woofer flush, position by the December rules (11.5 mm to the box, 31.5 mm to the cone). Mesh by the repository's own installed builder.
separate.py OUTDIR/0_separate [spacing_mm]     writes low/, mid/, high/ meshes in the frame of speaker.py (horn axis at y = 0)"""
import sys, json; from pathlib import Path; HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[3]; [sys.path.insert(0, str(p)) for p in (ROOT, HERE)]; import numpy as np; from scipy.spatial import cKDTree
from hornlab_search.system import speaker_solve as ss; import one_body as ob, speaker as sp
def shell(size, top_hz, out):
    """closed half horn body (m), throat tag 2, from the mesher the repository uses"""
    from hornlab_search.config import load_config; from hornlab_search.design.space import DesignSpace; cfg = load_config(ob.HOST); d = DesignSpace.from_config(cfg).seed; out.mkdir(parents=True, exist_ok=True); P, T, G = ss.read_whole_horn(Path(ss._horn_full_from_design(d, cfg, out, 343e3/size/top_hz, top_hz))); return P, T, G, d.hash()
def refined(P, T, G, size, z0=-.08):
    """library box with its front refined, as full_band.py does"""
    s = (ROOT/"docs/evidence/reference_speaker_2026-12-14/scripts/full_band.py").read_text(encoding="utf8"); ns = dict(np=np); exec(s[s.index("def refine("):s.index("def run(")], ns); return ns["refine"](P, T, G, z0, size)
if __name__ == "__main__":
    out = Path(sys.argv[1]); S = float(sys.argv[2]) if len(sys.argv) > 2 else 300.; b = ss.BOXES["12in"]; yw = b["driver_y_m"]*1e3; w, h, dp, r = 420., 620., 420., 157.6; I, name = ob.horn_grid(); off = None
    for band, q in sp.BANDS.items():
        if band == "top": continue
        top = max(q["f"]); P, T, G, hsh = shell(q["size"], top, out/band/"horn"); H = P*1e3
        if off is None:                                      # the closest legal position, 5 mm steps, as speaker_loop.position
            Q = H+[0, yw+S, -H[:, 2].max()]; rr = np.hypot(Q[:, 0], Q[:, 1]-yw)
            for p in range(0, 141, 5):
                z = Q[:, 2]+p; d = np.maximum(np.c_[abs(Q[:, 0])-w/2, abs(Q[:, 1])-h/2, np.maximum(z, -dp-z)], 0)
                if np.sqrt((d**2).sum(1)).min() >= 11.5 and (not (rr <= r).any() or z[rr <= r].min() >= 31.5): off = p; break
            else: raise SystemExit("no legal position within 140 mm")
        t = np.array([0, 0, off-H[:, 2].max()])/1e3; hp, ht, hg = ss.halve(P, T, G); cp, ct, cg = ss.read_mesh(Path(ss.cabinet_mesh("12in")))
        if band == "high": cp, ct, cg = refined(cp, ct, cg, .010)
        cp, ct, cg = ss.halve(cp, ct, cg); cp = cp-[0, (yw+S)/1e3, 0]; info = ss.merge_half(hp, ht, hg, cp, ct, cg, t, out/band/"mesh.msh"); g = np.r_[np.where(hg == 2, "throat", "horn"), np.select([cg == 3, cg == 4], ["cone", "port"], "shell")]; np.savez_compressed(out/band/"faces.npz", X=np.vstack([hp+t, cp]), T=np.vstack([ht, ct+len(hp)]), g=g); (out/band/"body.json").write_text(json.dumps(dict(shape="0_separate", horn=hsh, size_mm=q["size"], spacing_mm=S, horn_ahead_of_box_mm=off, box_mm=[w, h, dp], throat_radius_mm=float(np.hypot(*I[:, 0, :2].T).mean()), p=dict(S=S, d=0.), facts=dict(spacing_mm=S, guide_wall_deg=None), mesh={k: info[k] for k in ("points", "triangles", "edge_mm", "bbox_m")}), indent=1)); print(band, "points", info["points"], "horn ahead of the box", off, "mm", info["edge_mm"], info["bbox_m"], flush=True)
