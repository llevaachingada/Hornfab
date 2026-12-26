"""PROBE. HornFab side: runs in HornFab's interpreter. family + knobs -> meshes in metres, tag 1 wall, tag 2 throat."""
import json, os, shutil, sys
from pathlib import Path
from hornlab_search.compare import mshio
from hornlab_search.config import load_config
from hornlab_search.mesh.build import build_mesh
from hornlab_search.types import Design, MeshSpec
out = Path(sys.argv[1]); src = json.loads((out/"source.json").read_text())
cfg = load_config(Path(os.environ["HORNFAB_ROOT"])/"examples"/"osse_baseline.yaml")
try:
    m = build_mesh(Design(src["family"], src["params"]), MeshSpec(epw=float(src["epw"]), f_max_hz=float(src["mesh_f_max_hz"]), quadrants="1", max_triangles=20000), cfg, out/"work", mode="final")
except Exception as exc:
    sys.exit(f"{type(exc).__name__}: {exc}")
shutil.copyfile(m.path, out/"quarter.msh")
mshio.write_msh(mshio.mirror_to_full(mshio.read_msh(m.path), "1"), out/"full.msh")
print("OK", m.n_triangles)
