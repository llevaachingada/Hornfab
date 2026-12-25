"""PROBE. HornFab's EXISTING Boundary Lab bridge (written against BL 15f9a89, Nov 2026), unchanged, pointed at today's Boundary Lab."""
import sys, time, logging; logging.disable(logging.WARNING)
from pathlib import Path
from hornlab_search.system.boundarylab.probe import probe_boundarylab
from hornlab_search.system.boundarylab.generate import generate_vented
root, store = Path(sys.argv[1]), Path(sys.argv[2])

r = probe_boundarylab(extra_roots=[str(root)], use_default_roots=False)
print("found:", r.found, "| version", [x.version for x in r.roots], "| commit", [str(x.git_head)[:7] for x in r.roots], "| missing:", r.capability_missing)
if r.found:
    t = time.time(); g = generate_vented(r.roots[0], {}, store_root=store); print(f"cabinet from Boundary Lab's generator: ok={g.ok} in {time.time()-t:.1f} s | meshes", [(m['id'], m['purpose']) for m in g.meshes])
    if not g.ok: print("\n".join(g.captured_log_tail[-12:]))
