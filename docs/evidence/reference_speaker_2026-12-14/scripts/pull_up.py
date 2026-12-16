"""One 'pull-up' parameter for ANY single-sheet horn: trim the lower mouth edge towards the woofer's circle. CPU geometry, production sampler + record route.

pull  t in 0..1 : at t = 1 the lower edge of the mouth follows a circle of radius R_clear about the woofer centre, spacing S below the horn axis; 0 = original horn.
onset u0        : fraction of wall length where the pull starts (smoothstep to the mouth), so the throat is untouched.
curl_cut c 0..1 : removes that fraction of the returned curl beyond the lowest point of the lower lip (the E1 'reshaped lip' idea), weight (-sin phi)^3.
Only phi < 0 (lower half) changes. Lateral positions are kept; y is scaled along each meridian, so the curl keeps its shape."""
import json, sys, hashlib, numpy as np; from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT)); OUT = Path(__file__).resolve().parents[1]/"geometry_pull"
smooth = lambda x: (lambda q: q*q*q*(q*(6*q-15)+10))(np.clip(x, 0, 1))
def quarter(run, h, n_phi=49, n_s=97):
    """(inner quarter (n_phi, n_s, 3) mm, source radius, source auto angle)."""
    from hornlab_search.config import load_config; from hornlab_search.design.space import Design; from hornlab_search.geometry.record import record_for_design, sample_record, native_points
    import hornlab_search.geometry.record as rec; cfg = load_config(ROOT/"runs"/run/"config.yaml"); g = json.loads((ROOT/"runs"/run/"designs"/h/"design.json").read_text(encoding="utf8")); des = Design(params=g["params"], family=g["family"]) if not hasattr(Design, "from_dict") else Design.from_dict(g)
    r = record_for_design(des, cfg, n_phi=max(n_phi, rec.N_PHI_MIN), n_s=max(n_s, rec.N_S_MIN)); return np.asarray(r.inner, float), r
def half(Q):
    Q = Q.copy(); Q[0, :, 1] = 0.; Q[-1, :, 0] = 0.; L = Q[:0:-1]*[1, -1, 1]; return np.vstack([L, Q])       # rows phi -90..0..+90
def pull(H, S, Rc, t, u0=.25, cut=0., sm=2.0):
    H = H.copy(); n = len(H); mid = n//2; low = range(0, mid); seg = np.linalg.norm(np.diff(H, axis=1), axis=2); u = np.c_[np.zeros(n), np.cumsum(seg, 1)]; u /= u[:, -1:]
    ymin = H[:, :, 1].min(1); xe = np.array([H[i, H[i, :, 1].argmin(), 0] for i in range(n)]); need = np.where(abs(xe) < Rc, -S+np.sqrt(np.maximum(Rc**2-xe**2, 0)), -1e9); D = np.zeros(n)
    for i in low: D[i] = t*max(0., need[i]-ymin[i])
    k = np.exp(-.5*(np.arange(-12, 13)/sm)**2); k /= k.sum(); e = np.r_[D[12:0:-1], D, np.zeros(12)]; D = np.convolve(e, k, "valid")[:n]; w = np.clip((mid-np.arange(n))/6, 0, 1); D *= smooth(w)
    for i in low:
        if D[i] > 0: H[i, :, 1] *= 1-D[i]/max(abs(ymin[i]), 1e-9)*smooth((u[i]-u0)/(1-u0)*1.15)
    if cut:
        for i in low:
            P = H[i]; j = int(P[:, 1].argmin()); phi = (mid-i)/mid*np.pi/2; c = cut*np.sin(phi)**3; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
            if j < len(P)-2 and c > 1e-6: L = s[j]+(s[-1]-s[j])*(1-c); q = s/s[-1]*L; H[i] = np.c_[[np.interp(q, s, P[:, a]) for a in range(3)]].T
    H[0, :, 0] = H[-1, :, 0] = 0.; return H, D
def info(H): y = H[..., 1]; return dict(w=2*H[..., 0].max(), top=y.max(), low_centre=-H[0, :, 1].min(), low_any=-y.min(), depth=np.ptp(H[..., 2]))
PARENTS = {"X08": ("20261216T020641Z-screen-3b8eca", "570524569ede"), "ATH_twinray": ("20261027T092638Z-screen-7f072d", "cb9ec5200802"), "JBL_biradial": ("20261211T162622Z-screen-d7304f", "f4fc38a69dec"), "AH_X": ("20261120T045839Z-screen-5e8a4e", "ebf34838aa82"), "small_a6b3": ("20261212T060645Z-screen-54599b", "23d96f8ffe8b"), "FAV013": ("20261214T164111Z-verify-a058b7", "e914a2d42736"), "X09_a40": ("20261216T055457Z-screen-0678fb", "f3c7e01a9392")}
WOOF = {"10": dict(S=220., R=130.5, cone=117.1), "12": dict(S=250., R=157.6, cone=142.25)}
if __name__ == "__main__":
    for n, (r, h) in PARENTS.items():
        try: Q, rec = quarter(r, h); H = half(Q); np.savez_compressed(OUT/f"parent_{n}.npz", inner=H, run=r, hash=h); print(n, H.shape, rec.route, {k: round(float(v), 1) for k, v in info(H).items()}, "throat r", round(float(np.hypot(*Q[0, 0, :2])), 2))
        except Exception as e: print(n, "FAILED", repr(e)[:300])
