"""PROBE. The same whole speaker solved with BL's default CPU assembly and with direct_system: timing and difference."""
import json, sys
from pathlib import Path
import numpy as np
A, B = Path(sys.argv[1]), Path(sys.argv[2]); ma, mb = (json.loads((p / "manifest.json").read_text()) for p in (A, B))
for n, m in (("default", ma), ("direct_system", mb)): print(f"{n:14s} solve kind {m['solve_kind']} | ports {m['excitation_port_ids']} | assembly {m['solver_options'].get('burton_miller_assembly', '(not set, BL picks)')}")
for ra, rb in zip(ma["results"], mb["results"]):
    a, b = np.load(A / ra["arrays_file"]), np.load(B / rb["arrays_file"]); da, db = (json.loads((p / r["metadata_file"]).read_text()).get("diagnostics", {}) for p, r in ((A, ra), (B, rb)))
    worst = 0.0
    for k in a.files:
        x, y = a[k], b[k]
        if np.iscomplexobj(x) and x.size: worst = max(worst, float(np.abs(x - y).max() / max(np.abs(x).max(), 1e-30)))
    t = lambda d: {k: (round(v, 2) if isinstance(v, float) else v) for k, v in d.items() if any(s in k for s in ("assembly", "solve_s", "total", "seconds", "dof", "unknown")) and not isinstance(v, (dict, list))}
    print(f"{ra['freq_hz']:7.0f} Hz | worst relative difference {worst:.1e} | default {t(da)} | direct {t(db)}")
