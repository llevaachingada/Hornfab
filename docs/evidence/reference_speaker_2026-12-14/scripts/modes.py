"""Four alignment rules on one field set (solved case, or a screening-estimate ctx). Report-only; no score id changes.
fixed       : frozen v2 in-phase delay at fc, slope chosen by L_spk (historical control)
frozen_L    : constrained search, choose lowest L_spk (seated >= -3 dB, on-axis ripple <= 3 dB)   [the 1/37 rule]
window      : same admissible set, choose the deepest-protected +/-20 deg window, ties by L_spk     [the 12/33 rule]
free        : lowest L_spk with no constraint (diagnostic bound, never a selection)
One shared grid: delay tau(fc) + [-0.65, 0.65] ms in 0.05 steps, horn gain -2/0/+2 dB, LR2/LR4/LR8."""
import sys, dataclasses; from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT))
from hornlab_search.system import alignment_study as A, speaker_score as ss
STEPS = np.arange(-A.DELAY_SPAN_MS, A.DELAY_SPAN_MS+1e-9, A.DELAY_STEP_MS)
def rebind(c):
    """Make ctx['response'] carry the (possibly replaced) p_horn so L_spk sees the same field."""
    r = c["response"]; c = dict(c); c["response"] = dataclasses.replace(r, frequencies_hz=c["inst"]["freqs"], p_by_excitation={"horn": c["inst"]["p_horn"], "woofer": c["inst"]["p_woofer"]}); return c
def full(c, fc, s, d, g):
    r = A.evaluate(c, fc, s, d, g); i = c["inst"]; f = np.asarray(i["freqs"], float); i0 = int(i["i0"])
    lh = ss._level_at_fc(i["p_horn"], f, fc, i0)[0]*10**(g/20); lw = ss._level_at_fc(i["p_woofer"], f, fc, i0)[0]
    h, w = A._branches(c, ss._point(A._choice(fc, s, d)), lh, lw); r["sys18_20_drop"] = r["sys18_20"]["worst_drop_db"]; r["sys18_20_status"] = r["sys18_20"]["status"]
    tot = h+w; v = np.asarray(i["obs"].vertical); ang = np.asarray(i["angles"], float); k = (f >= fc/2)&(f <= fc*2)
    db = 20*np.log10(abs(tot[k][:, v])+1e-30); r["vert_signed"] = {int(a): float((db[:, j]-db[:, list(ang).index(0.0)]).min()) for j, a in enumerate(ang) if a in (-60,-40,-30,-20,-10,10,20,30,40,60)}
    return r
def modes(c, fc):
    c = rebind(c); i = c["inst"]; f = np.asarray(i["freqs"], float); i0 = int(i["i0"])
    tau = ss.phase_delay_tau(f, np.asarray(i["p_horn"])[:, i0], np.asarray(i["p_woofer"])[:, i0], fc)["tau_ms"]
    G = [A._fast(c, fc, s, tau+d, g) for s in ss.CROSSOVER_TYPES for g in A.HORN_GAINS_DB for d in STEPS]
    ok = [r for r in G if r["cancellation_floor_db"]["seated"] >= A.WINDOW_FLOOR_DB and r["on_axis_ripple_db"] <= A.ON_AXIS_RIPPLE_MAX_DB]
    fx = min((A._fast(c, fc, s, tau, 0.) for s in ss.CROSSOVER_TYPES), key=lambda r: r["l_spk"])
    pick = {"fixed": fx, "frozen_L": min(ok, key=lambda r: r["l_spk"]) if ok else None,
            "window": max(ok, key=lambda r: (round(r["cancellation_floor_db"]["sys18_contract"], 2), -r["l_spk"])) if ok else None, "free": min(G, key=lambda r: r["l_spk"])}
    return {k: None if r is None else full(c, fc, r["slope"], r["woofer_delay_ms"], r["horn_gain_db"]) for k, r in pick.items()} | {"n_admissible": len(ok), "n_grid": len(G)}
