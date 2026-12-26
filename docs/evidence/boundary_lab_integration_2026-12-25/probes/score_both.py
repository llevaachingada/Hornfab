"""THE MISSING ADAPTER, as a scratch probe: Boundary Lab headless result -> HornFab Response -> HornFab score."""
import sys; from pathlib import Path; import numpy as np
from hornlab_search.types import Response
from hornlab_search.compare import hornfab_side as hs, bl_import as bi
from hornlab_search.search.evaluate import metrics_from_response
from hornlab_search.objective.replay import load_brief_context, _dispatch
from hornlab_search.solve.cache import load_response
def bl_to_response(d):
    f = d.freqs_hz; shift = 20*np.log10(2*np.pi*f)[:, None]
    ph, pv = hs.canonical_to_accel(d.p_h, f), hs.canonical_to_accel(d.p_v, f)
    db = lambda p: 20*np.log10(np.abs(p)/20e-6)
    return Response(freqs_hz=f, h_angles_deg=d.angles_deg, v_angles_deg=d.angles_deg.copy(), spl_h_db=db(ph), spl_v_db=db(pv),
        balloon_dirs=d.balloon_dirs, spl_balloon_db=d.balloon_spl_db - shift, z_throat=np.conj(d.z_norm), p_h=ph, p_v=pv,
        backend="boundary_lab_headless", meta={"distance_m": d.distance_m()})
if __name__ == "__main__":
    ws = Path(sys.argv[1]); briefs = sys.argv[2:]
    mine = load_response(ws/"hornfab_reference"/"response.npz")
    bl = bl_to_response(bi.import_headless_run(ws/"results_from_friend"/"headless_run"))
    for bp in briefs:
        br = load_brief_context(bp); out = []
        for r in (mine, bl):
            m = metrics_from_response(r, br.target)
            J, terms = _dispatch(br.objective_version, m, r, br.target, br.weights, br.objective_params); out.append((J, terms, m))
        (Ja, ta, ma), (Jb, tb, mb) = out
        print(f"\nBRIEF {br.name}  (objective v{br.objective_version})\n  J  our engine {Ja:.4f} | Boundary Lab engine {Jb:.4f} | difference {Jb-Ja:+.4f}")
        big = sorted(((abs(float(tb[k])-float(ta[k])), k) for k in ta if k in tb and isinstance(ta[k],(int,float)) and np.isfinite(float(ta[k])) and np.isfinite(float(tb[k]))), reverse=True)[:5]
        print("  largest term differences:", ", ".join(f"{k} {float(ta[k]):.4f}->{float(tb[k]):.4f}" for _, k in big))
        print("  beamwidth H same:", np.nanmax(abs(ma.bw_h_deg-mb.bw_h_deg)), "deg max;  DI max diff:", round(float(np.nanmax(abs(ma.di_db-mb.di_db))),3), "dB; di_source", ma.di_source, mb.di_source)
