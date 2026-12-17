"""Per-crossover alignment on every stored EPW8 installed case: what does moving fc 800->1200 Hz cost vertically? CPU, stored fields."""
import json, sys; from concurrent.futures import ProcessPoolExecutor; from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT)); FC = (800., 900., 1000., 1100., 1200.)
def one(p):
    from hornlab_search.system.alignment_study import compare_modes
    out = {"case": Path(p).name, "dir": str(Path(p).relative_to(ROOT))}
    for fc in FC:
        try: out[str(int(fc))] = {k: v for k, v in compare_modes(p, fcs=[fc]).items() if k in ("fixed","constrained","n_admissible")}
        except Exception as e: out[str(int(fc))] = {"error": repr(e)[:160]}
    return out
if __name__ == "__main__":
    P = [str(p.parent) for r in ("campaign_home_2026-12-11_epw8","home_next_2026-12-09_epw8") for p in (ROOT/"system_runs"/r/"cases").glob("*/fields.npz") if "pose" not in str(p)]
    with ProcessPoolExecutor(5) as ex: json.dump(list(ex.map(one, P)), open(sys.argv[1], "w"), indent=1)
