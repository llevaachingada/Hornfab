"""New HF results (15 Dec 00:00-00:30 ET): R7 (hf_portfolio), HF16K calibration, aperture band B, Stage A S1 band A, plus references.
Per observation: status per band from RESULT.jsonl, native freqs, n_dof, cache key; -6 dB widths (first connected, both sides averaged), edge levels H40/V25
re on-axis, axial dip (max over +-30 deg minus on-axis), all at native points only."""
import json, sys, glob, numpy as np, pandas as pd; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from hf16k_metrics import width
ROOT = Path(__file__).resolve().parents[4]; A = ROOT/"runs/analysis"
ROOTS = {"R7": A/"reference_speaker_2026-12-14/hf_portfolio", "calib": A/"reference_speaker_2026-12-14/hf16k_calibration",
         "aperture": A/"reference_speaker_2026-12-14/hf16k_aperture_bandB", "stageA_S1": A/"crowex_1in_system_2026-12-14/s1",
         "ref_F1": ROOT/"runs/analysis/senior_review_2026-12-14/hf/f1"}
rows, stat = [], []
for tag, root in ROOTS.items():
    for rj in [root/"RESULT.jsonl"] if (root/"RESULT.jsonl").exists() else []:
        for l in open(rj):
            x = json.loads(l)
            for b in x.get("bands", []): stat.append(dict(set=tag, hash=x.get("design_hash") or x.get("label"), band=b["band"], status=b.get("status"), error=str(b.get("error"))[:90], guard=str(b.get("guard"))[:60], n_dof=b.get("n_dof"), cache_key=b.get("cache_key")))
    for p in glob.glob(str(root/"*/bands/*/response.npz")):
        z = np.load(p); f = z["freqs_hz"]; h = Path(p).parts[-4]; band = Path(p).parts[-2]
        for k, fi in enumerate(f):
            i0 = int(np.argmin(abs(z["h_angles_deg"]))); ha, va = z["h_angles_deg"], z["v_angles_deg"]; H, V = z["spl_h_db"], z["spl_v_db"]
            rows.append(dict(set=tag, hash=h, band=band, f=float(fi), H=width(H, ha, k), V=width(V, va, k), eH40=float(H[k, np.argmin(abs(ha-40))]-H[k, i0]), eV25=float(V[k, np.argmin(abs(va-25))]-V[k, i0]),
                             axdip=float(max(H[k, np.abs(ha) <= 30].max(), V[k, np.abs(va) <= 30].max()) - H[k, i0]), n_dof=int(z["n_dof"])))
D = pd.DataFrame(rows).drop_duplicates(["set", "hash", "f"]); S = pd.DataFrame(stat)
out = Path(__file__).resolve().parents[1]/"data/hf_results"; D.to_csv(out/"hf_new_widths.csv", index=False); S.to_csv(out/"hf_new_status.csv", index=False)
print(S[S.set != "ref_F1"].to_string(index=False))
P = D[D.f.round(-1).isin([8000, 10080, 11310, 12700, 14250, 16000, 17960])].copy(); P["fk"] = (P.f/1000).round(1)
print(P.pivot_table(index=["set", "hash"], columns="fk", values=["H", "V"]).round(1).to_string())
