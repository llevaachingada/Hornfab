"""PROBE. HornFab side: rebuilds the exact horn that was sent (or an edited one) and writes it as Boundary Lab meshes."""
import json, shutil, sys
from pathlib import Path
from hornlab_search.compare import mshio
from hornlab_search.config import load_config
from hornlab_search.mesh.build import build_mesh
from hornlab_search.types import Design, MeshSpec
out = Path(sys.argv[1]); src = json.loads((out/"source.json").read_text())
if not src["family"]: sys.exit("No horn yet. Send one from the HornFab app.")
(out/"config.yaml").write_text(src["config"]); cfg = load_config(out/"config.yaml")
try: m = build_mesh(Design(src["family"], src["params"]), MeshSpec(epw=float(src["epw"]), f_max_hz=float(src["mesh_f_max_hz"]), quadrants="1", max_triangles=40000), cfg, out/"work", mode="screen")
except Exception as exc: sys.exit(f"{type(exc).__name__}: {exc}")
shutil.copyfile(m.path, out/"quarter.msh"); mshio.write_msh(mshio.mirror_to_full(mshio.read_msh(m.path), "1"), out/"full.msh"); print("OK", m.n_triangles)
