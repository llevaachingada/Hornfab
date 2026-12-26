"""PROBE. A HornFab identity written into physical_system.metadata: does it reach Boundary Lab's compiled system (and so every result folder)?"""
import json, sys
from pathlib import Path
from blab.physical_compiler import PhysicalSystemCompiler
from blab.physical_model import physical_system_from_dict, physical_system_to_dict
p = Path(sys.argv[1]); d = json.loads(p.read_text())["physical_system"]; d.setdefault("metadata", {})["hornfab"] = {"design_hash": "8443a5763be5", "brief": "osse_75x45"}
for m in d["meshes"]: m["file"] = str((p.parent/m["file"]).resolve())
s = physical_system_from_dict(d); print("kept on save:", physical_system_to_dict(s)["metadata"].get("hornfab")); print("reaches the compiled system:", PhysicalSystemCompiler().compile(s).metadata.get("hornfab"))
