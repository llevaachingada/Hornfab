"""One complete speaker solved as one model from 200 Hz to 8 kHz (owner 2026-12-16 23:47), 22 points, half of them 700-1600 Hz. Horn, woofer, port and box together.
The library box is meshed for 4 kHz; here its front 80 mm is refined to 8 mm elements, the rear stays coarse. full_band.py ID  (an id from wrap_speakers.py)"""
import sys, json, time; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import speaker_loop as SL, numpy as np
GRID = np.array([200., 280., 400., 520., 640., 714., 780., 849., 899., 952., 1009., 1069., 1133., 1200., 1347., 1600., 2000., 2600., 3400., 4500., 6000., 8000.]); TOP = 8000.
def refine(P, T, G, z0, size):
    """conforming: split marked edges, 1/2/3 marked edges per triangle"""
    for _ in range(3):
        E = {}; P = list(map(tuple, P)); A = np.array(P); out = []; og = []
        mark = lambda a, b: np.linalg.norm(A[a]-A[b]) > size*1.35 and min(A[a][2], A[b][2]) > z0
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in E: E[k] = len(P); P.append(tuple((A[a]+A[b])/2))
            return E[k]
        for t, g in zip(T, G):
            t = [int(v) for v in t]; m = [mark(t[i], t[(i+1) % 3]) for i in range(3)]; n = sum(m)
            if n == 0: new = [t]
            elif n == 3: a, b, c = (mid(t[i], t[(i+1) % 3]) for i in range(3)); new = [[t[0], a, c], [a, t[1], b], [c, b, t[2]], [a, b, c]]
            elif n == 1: i = m.index(True); p, q, r = t[i], t[(i+1) % 3], t[(i+2) % 3]; a = mid(p, q); new = [[p, a, r], [a, q, r]]
            else: i = m.index(False); p, q, r = t[i], t[(i+1) % 3], t[(i+2) % 3]; b, c = mid(q, r), mid(r, p); new = [[r, c, b], [p, q, b], [p, b, c]]
            out += new; og += [g]*len(new)
        P, T, G = np.array(P), np.array(out), np.array(og)
        if not E: break
    return P, T, G
def run(i):
    from hornlab_search.system import speaker_solve as ss, installed_session as SS; from hornlab_search.config import load_config; from tools.analysis import oneinch_installed_pair as pair; from tools.shape_check import DesignSpace
    e = json.loads((SL.ROOT/"runs/wrap_speakers_2026-12-17/spec"/(i+".done.json")).read_text()); d = SL.ROOT/"runs"/("sloop_"+i); b = SL.BX[e["woofer"]]; old = ss.installed_grid_frequencies; cab = ss.cabinet_mesh
    lib = SL.ROOT/"system_runs/two_way_library_8k"; f = lib/"cabinets"/b["box"]/"exterior.msh"                       # its own library, so the case record names the box that was really solved
    if not f.exists(): f.parent.mkdir(parents=True, exist_ok=True); P, T, G = ss.read_mesh(Path(cab(b["box"]))); ss.write_mesh(f, *refine(P, T, G, -.08, .008))
    ss.LIBRARY = lib
    ss.installed_grid_frequencies = lambda name="search": GRID.copy() if name == "wide" else old(name); ss.INSTALLED_GRID_NAMES = ss.INSTALLED_GRID_NAMES+("wide",)
    cfg = load_config(d/"config.yaml"); des = DesignSpace.from_config(cfg).seed; h = des.hash(); t = d/"wide"; t.mkdir(exist_ok=True); mesh = ss._horn_full_from_design(des, cfg, t, 5.5, TOP); ax = pair._mesh_axis(mesh)
    sel = SS.select_assembly((d, h), box=b["box"], model="half", pose_request=dict(dx_mm=0., dy_mm=b["y"]+e["x"]["S"], dz_mm=e["projection"]-ax["local_max_z_mm"], layout="freestanding"), horn_mesh=mesh); out = SL.CASES/f"sloop_{i}_full8k"; build = len(sys.argv) > 2 and sys.argv[2] == "build"
    r = SS.run_installed_session(sel, out_dir=out if not build else t/"check", source=(d, h), mode="build" if build else "auto", grid="wide", horn_epw=5.5, f_max_hz=TOP, authorized_by="owner-chat-2026-12-16T2347"); c = json.loads((Path(r["case_dir"])/"case.json").read_text()); print(i, r.get("status"), r["case_dir"], "points", c["mesh"]["points"], "triangles", c["mesh"]["triangles"], c["mesh"]["edge_mm"], "seconds", r.get("seconds"))
if __name__ == "__main__": run(sys.argv[1])
