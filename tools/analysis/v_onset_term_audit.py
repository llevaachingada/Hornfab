r"""Audit: do v11 terms other than cov_profile indirectly penalize physically appropriate V widening below the V onset?

cov_profile honours the per-plane V onset (max(first V anchor, f0_v_hz)) with cov_below_f0: one_sided. The DI- and
polar-shape terms do not: cd_di_std and cd_nacc use objective.cd.band_hz (700-8000 Hz), dislope / di_roughness use the
H/K-law score band (f >= f0_hz = 700). This tool recomputes, from each STORED response (no solve), three counterfactuals
that remove only the V-widening contribution below the V onset, and reports the J it costs:

* cd_di_std: DI below the onset is corrected to what it would be if the V beamwidth were held at its onset value,
  DI' = DI + 10 log10(bw_v(f) / bw_v(onset)) (Molloy-type DI ~ -10 log10(bw_h bw_v) at fixed H). J change =
  w * (sigma' - sigma) / tol.
* cd_nacc: V pairs that involve a frequency below the onset are excluded (those pairs use the H matrix only).
  J change = w * ((1 - nacc') - (1 - nacc)) / tol.
* dislope: the same corrected DI through the production ``dislope_term``.
Weights/tolerances are read from the brief. Read-only; prints a table and writes JSON.

    .venv\Scripts\python.exe -B -m tools.analysis.v_onset_term_audit --brief BRIEF --replay DIR/replay.jsonl --out FILE [--top N]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--brief", type=Path, required=True)
    ap.add_argument("--replay", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--top", type=int, default=200)
    a = ap.parse_args(argv)
    from hornlab_search.metrics.cd import di_std_log_db, nacc_matrix, log_frequency_weights, _band_mask
    from hornlab_search.objective import terms as T
    from hornlab_search.objective.replay import load_brief_context

    b = yaml.safe_load(a.brief.read_text())
    cd = b["objective"]["cd"]
    band = tuple(cd["band_hz"])
    onset = max(float(b["target"]["coverage_profile"]["v"][0]["hz"]), float(b["target"].get("f0_v_hz") or 0))
    w_di, tol_di = cd["di_std"]["weight"], cd["di_std"]["tolerance_db"]
    w_na, tol_na = cd["nacc"]["weight"], cd["nacc"]["tolerance"]
    w_ds = float(b["weights"]["dislope"]); tol_ds = float(b["objective"]["tolerances"]["dislope"])
    target = load_brief_context(a.brief).target
    rows = [json.loads(l) for l in a.replay.read_text().splitlines() if l.strip()]
    rows = sorted([r for r in rows if r["status"] == "ok"], key=lambda r: r["J_acoustic"])[:a.top]
    out = []
    for r in rows:
        dd = ROOT / r["run"] / "designs" / r["design_hash"]
        m = json.loads((dd / "metrics.json").read_text())
        z = np.load(dd / "response.npz", allow_pickle=True)
        f = np.asarray(m["freqs_hz"], float)
        di = np.array([np.nan if v is None else v for v in m["di_db"]], float)
        bv = np.array([np.nan if v is None else v for v in m["bw_v_deg"]], float)
        bv_on = float(np.interp(onset, f, bv))
        below = f < onset
        di_c = di.copy()
        di_c[below] = di[below] + 10 * np.log10(np.maximum(bv[below], 1e-6) / bv_on)
        s0, s1 = di_std_log_db(f, di, band), di_std_log_db(f, di_c, band)
        mh, mv = nacc_matrix(z["spl_h_db"], z["h_angles_deg"]), nacc_matrix(z["spl_v_db"], z["v_angles_deg"])
        bm = _band_mask(f, band) & (f > 0)
        wv = log_frequency_weights(f, bm)
        ww = np.outer(wv, wv)

        def nacc(phi):
            u = np.isfinite(phi) & (ww > 0)
            return float(np.sum(ww[u] * phi[u]) / ww[u].sum())
        pair_below = below[:, None] | below[None, :]
        n0 = nacc(0.5 * (mh + mv))
        n1 = nacc(np.where(pair_below, mh, 0.5 * (mh + mv)))
        sb = (f >= target.band_lo_hz) & (f <= target.band_hi_hz) & (f >= target.f0_effective_hz())
        d0, _ = T.dislope_term(f[sb], di[sb], target)
        d1, _ = T.dislope_term(f[sb], di_c[sb], target)
        dj = {"cd_di_std": w_di * (s1 - s0) / tol_di, "cd_nacc": w_na * ((1 - n1) - (1 - n0)) / tol_na,
              "dislope": w_ds * (d1 - d0) / tol_ds}
        out.append({"design_hash": r["design_hash"], "config": r["config"], "J_acoustic": r["J_acoustic"],
                    "J_total": r.get("J_total"), "v_bw_700": float(np.interp(700, f, bv)), "v_bw_onset": bv_on,
                    "di_std": s0, "di_std_cf": s1, "nacc": n0, "nacc_cf": n1, "dislope_raw": d0, "dislope_raw_cf": d1,
                    "dJ_counterfactual": dj, "dJ_sum": sum(dj.values())})
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps({"brief": b["name"], "v_onset_hz": onset, "n": len(out), "rows": out}, indent=1))
    arr = np.array([[o["dJ_counterfactual"][k] for k in ("cd_di_std", "cd_nacc", "dislope")] + [o["dJ_sum"]] for o in out])
    print(f"{b['name']}: V onset {onset:.0f} Hz, n {len(out)} best-by-J_acoustic designs")
    print("  J change if V widening below onset were not charged (negative = currently penalized):")
    for i, k in enumerate(("cd_di_std", "cd_nacc", "dislope", "sum")):
        print(f"   {k:10s} median {np.median(arr[:, i]):+.3f}  p10 {np.percentile(arr[:, i], 10):+.3f}  min {arr[:, i].min():+.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
