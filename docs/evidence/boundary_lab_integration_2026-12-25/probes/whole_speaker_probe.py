"""PROBE. A complete speaker through HornFab's EXISTING Boundary Lab bridge, unchanged, on today's Boundary Lab:
HornFab horn (full closed body) above Boundary Lab's ported box with a real motor and the air inside. CPU, coarse, plumbing and timing only."""
import json, sys, time, warnings, logging; warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
from pathlib import Path
import meshio, numpy as np
from hornlab_search.config import load_config
from hornlab_search.design.space import DesignSpace
from hornlab_search.mesh.build import build_mesh
from hornlab_search.system.boundarylab.generate import generate_vented
from hornlab_search.system.boundarylab.probe import probe_boundarylab
from hornlab_search.system.boundarylab.stage import stage_horn_project
from hornlab_search.types import MeshSpec
def main():
    root, out = probe_boundarylab(extra_roots=[sys.argv[1]], use_default_roots=False).roots[0], Path(sys.argv[2]); t = time.time()
    cfg = load_config(Path("examples/osse_baseline.yaml")); seed = DesignSpace.from_config(cfg).seed
    horn = build_mesh(seed, MeshSpec(epw=6.0, f_max_hz=1200.0, quadrants="1234", max_triangles=20000), cfg, out / "horn", mode="final")
    hp = meshio.read(horn.path).points; print(f"HornFab horn: {horn.n_triangles} triangles, closed full body, {1000*np.ptp(hp[:,0]):.0f} x {1000*np.ptp(hp[:,1]):.0f} x {1000*np.ptp(hp[:,2]):.0f} mm, {time.time()-t:.1f} s")
    box = generate_vented(root, {}, store_root=out / "box"); bp = meshio.read([m["path"] for m in box.meshes if m["id"] == "exterior"][0]).points
    move = (0.0, 1000 * float(bp[:, 1].max() + 0.012 - hp[:, 1].min()), 1000 * float(bp[:, 2].max() - hp[:, 2].max()))
    t = time.time(); s = stage_horn_project(root, horn.path, source_group="SD1D1001", translation_mm=move, store_root=out / "store"); print(f"staged by our bridge: ok={s.ok} valid={s.valid if hasattr(s,'valid') else '?'} in {time.time()-t:.1f} s")
    if not s.ok: print("\n".join(s.captured_log_tail[-6:])[:1500] if hasattr(s, "captured_log_tail") else s); return
    project = next(Path(s.case_dir).glob("*.blab.json")); print("project:", project)
if __name__ == "__main__": main()
