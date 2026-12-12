"""S1 acceptance summary from the parity JSONs (protocol §3 S.1/S.2).

Reads `speaker/parity/*.json`, checks the pinned limits, prints the measured half-model error
(`dL_spk`, `d_fc`, slope) and the seconds per candidate.  No solve.

    .venv\\Scripts\\python.exe docs\\evidence\\campaign_rev6_2026-12-12\\speaker\\parity_summary.py
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARITY = HERE / "parity"
LIMITS = {"on_axis_max_abs_db": 0.30, "rms60_max_db": 0.50, "beamwidth_max_deg": 1.50}


def main() -> int:
    files = sorted(PARITY.glob("*.json"))
    if not files:
        print(f"no parity summaries in {PARITY}")
        return 1
    overall = True
    for path in files:
        s = json.loads(path.read_text(encoding="utf-8"))
        comp = s.get("comparison") or {}
        score = s.get("score") or {}
        schema = s.get("schema", "")
        print(f"== {s.get('case')}  schema {schema}")
        if comp.get("sample_to_sample") is not True:
            print("   REFUSED: this summary is not a sample-to-sample comparison (old tool?)")
            overall = False
            continue
        print(f"   grid {comp.get('half_grid_points')} / {comp.get('reference_grid_points')} "
              f"samples, interpolated_reference={comp.get('interpolated_reference')}; "
              f"band {list(comp.get('channels', {}).values())[0]['h']['band_hz'] if comp.get('channels') else 'n/a'}")
        print(f"   half mesh {s['half']['points']} pts / {s['half']['triangles']} tris; "
              f"half solve {s['solve']['seconds']:.1f} s at {s['solve']['n_frequencies']} freqs; "
              f"full/half time ratio {s['solve']['time_ratio_full_over_half']}")
        worst = {}
        for tag, planes in comp["channels"].items():
            for plane, e in planes.items():
                for key, limit in LIMITS.items():
                    value = float(e[key])
                    worst[key] = max(worst.get(key, 0.0), value)
                    if value > limit:
                        overall = False
                        print(f"   FAIL tag {tag} {plane} {key} {value:.3f} > {limit}")
        print("   worst over all channels/planes: "
              + ", ".join(f"{k} {v:.3f} (limit {LIMITS[k]})" for k, v in worst.items()))
        print(f"   all_pass {comp.get('all_pass')}")
        if "l_spk_full" in score:
            print(f"   score {score.get('score_id')}: full {score['l_spk_full']:.4f} "
                  f"vs half {score['l_spk_half']:.4f} -> dL_spk {score['dL_spk_half_minus_full']:+.4f}; "
                  f"fc full {score['full_choice']['xo_hz']:.0f} half {score['half_choice']['xo_hz']:.0f} "
                  f"(d {score['d_fc_hz']:+.0f} Hz); same slope {score['same_slope']}")
            print(f"   installed-only: full {score['l_spk_installed_only_full']:.4f} "
                  f"vs half {score['l_spk_installed_only_half']:.4f}")
        else:
            print(f"   score: NOT COMPUTED ({score.get('error', 'absent')})")
            overall = False
        sec = s["solve"]["seconds_per_candidate_at_this_grid"]
        print(f"   seconds per candidate at {s['solve']['n_frequencies']} freqs: {sec:.1f} s")
    print("\nS1 ACCEPTANCE:", "PASS" if overall else "FAIL (see lines above)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
