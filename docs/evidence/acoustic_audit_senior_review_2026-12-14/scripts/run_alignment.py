"""CPU: fixed / constrained / free alignment on stored EPW8 cases. Usage: run_alignment.py OUT.json [name filter]"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT))
def one(p):
    from hornlab_search.system.alignment_study import compare_modes
    try: return compare_modes(p)
    except Exception as e: return {"case": Path(p).name, "error": repr(e)[:200]}
if __name__ == "__main__":
    P = [str(p.parent) for r in ("campaign_home_2026-12-11_epw8", "home_next_2026-12-09_epw8") for p in (ROOT / "system_runs" / r / "cases").glob("*/fields.npz") if "pose" not in str(p)]
    if len(sys.argv) > 2: P = [p for p in P if any(k in p for k in sys.argv[2].split(","))]
    with ProcessPoolExecutor(5) as ex: out = list(ex.map(one, P))
    json.dump(out, open(sys.argv[1], "w"), indent=1)
    print(len(out), sum("error" in o for o in out))
