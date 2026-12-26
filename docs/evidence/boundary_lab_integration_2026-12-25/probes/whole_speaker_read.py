"""PROBE. HornFab's EXISTING result reader on a whole-speaker result written by today's Boundary Lab."""
import sys, warnings; warnings.filterwarnings("ignore")
from pathlib import Path
from hornlab_search.system.boundarylab.bl_results import read_bl_headless_result
r = read_bl_headless_result(Path(sys.argv[1])); print("reader accepted:", type(r).__name__); names = [n for n in dir(r) if not n.startswith("_")]; print("fields:", names)
for n in ("solve_kind", "backend_id", "phasor", "phasor_convention", "freqs_hz", "excitation_ids"):
    if hasattr(r, n): print(f"  {n}: {getattr(r, n)}")
