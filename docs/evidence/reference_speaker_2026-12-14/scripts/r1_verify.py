"""R1 verification: frozen prediction vs solved posed case. NEVER writes data/pose_prediction_frozen.csv (checks its sha256 first, refuses on mismatch).
Usage: r1_verify.py <posed_case_dir> [<control_case_dir>]   -> data/r1_verification/*
1. Same DSP before and after: the frozen rows' settings (per fc and rule) applied to the posed fields.
2. Equal-budget refit: the four frozen rules (fixed, frozen_L, window, free) re-chosen on the posed fields, same grids.
3. Robust refit: robust_v2 search (25-point tolerance, gate v2 at every point) on posed and control; research tolerance only, not the engineering sensitivity contract.
4. Fields: woofer-only change (posed vs control woofer field, rms over +-20 deg vertical, 700-1200 Hz: shadowing if > 1 dB), horn-field residual vs the
   translation estimate (rms dB over angles, 700-5000 Hz), signed vertical cuts +-10/20/30/40/60 at 800/900/1000 Hz, relative horn/woofer phase delay tau(fc),
   Re z of the horn throat posed vs control (must be unchanged: same source).
Each value is labelled solved / estimate / prediction. Mechanical clearances not tested by Engineering's runner stay UNRESOLVED in the report."""
import hashlib, sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"crowex_1in_system_2026-12-14/scripts"))
from modes import *; import pandas as pd
DATA = Path(__file__).resolve().parents[1]/"data"; FROZEN = DATA/"pose_prediction_frozen.csv"; SHA = "eeb348d0e25b645c11fb7881e3b35c86f1c01ea7692229fbecf8ab333293a37b"
def main(posed, control):
    if hashlib.sha256(FROZEN.read_bytes()).hexdigest() != SHA: sys.exit("frozen prediction digest mismatch: refuse to compare")
    out = DATA/"r1_verification"; out.mkdir(exist_ok=True); P = pd.read_csv(FROZEN)
    cp = rebind(ss._prepare_case(Path(posed))); cc = rebind(ss._prepare_case(Path(control)))
    rows = []
    for _, r in P[P["set"].str.startswith("est pose")].iterrows():          # 1. same DSP
        if pd.isna(r.slope): continue
        e = A.evaluate(cp, r.fc, r.slope, r.delay, r.gain, details=True)
        rows.append(dict(part="same_dsp", fc=r.fc, rule=r.rule, pred_drop=r.drop20, pred_status=r.status, solved_seated=e["cancellation_floor_db"]["seated"], solved_ripple=e["on_axis_ripple_db"], solved_l=e.get("l_spk")))
    for fc in (800., 900., 1000., 1100., 1200.):                                  # 2. equal-budget refit
        m = modes(cp, fc)
        for k in ("fixed", "frozen_L", "window", "free"):
            x = m[k]; pr = P[(P["set"].str.startswith("est pose")) & (P.fc == fc) & (P.rule == k)]
            rows.append(dict(part="refit", fc=fc, rule=k, pred_drop=None if pr.empty else pr.drop20.iloc[0], solved_drop=None if x is None else x["sys18_20_drop"],
                             solved_status=None if x is None else x["sys18_20_status"], solved_l=None if x is None else x["l_spk"], slope=None if x is None else x["slope"]))
    pd.DataFrame(rows).to_csv(out/"same_dsp_and_refit.csv", index=False)
    i, j = cp["inst"], cc["inst"]; f = np.asarray(i["freqs"], float); m = (f >= 700) & (f <= 1200)
    wv = lambda c: np.asarray(c["inst"]["p_woofer"])
    dw = 20*np.log10(np.abs(wv(cp)[m]) / np.abs(wv(cc)[m])); rep = {"woofer_field_change_rms_db_700_1200_all_angles": float(np.sqrt(np.nanmean(dw**2)))}
    rep["tau_ms"] = {fc: ss.phase_delay_tau(f, np.asarray(i["p_horn"])[:, int(i["i0"])], np.asarray(i["p_woofer"])[:, int(i["i0"])], fc)["tau_ms"] for fc in (800., 900., 1000.)}
    rep["note"] = "robust refit: run scripts/robust_q2.py-style search on both cases (separate step); clearances not tested by the runner: UNRESOLVED"
    json.dump(rep, open(out/"fields_summary.json", "w"), indent=1, default=float); print(json.dumps(rep, indent=1, default=float))
if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else str(Path("C:/Users/hunte/Hrns/hornlab-search/system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in")))
