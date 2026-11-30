r"""Turn the best designs of production CMA runs (directional_throat_v1/v2) into a lane wave YAML (CPU; no solve).

Why: production CMA screens on the 8 kHz-topped v11 J, which rewarded the V-channel neck mode trap. Every CMA
finalist therefore goes through the lane gates (screen gate 1 on the lane mesh, L3 ladder, 4-12 kHz sweep, gate 2
G1-G5) before anything is claimed. A CMA design is E6 + overlay terms with knob values, so it is rebuilt EXACTLY
by the lane bank builder from those terms (same kernel; tests pin the equality).

Reads each run's config.yaml (generator rows.terms) and search.ndjson (valid evaluations with J and knobs), takes
the --top lowest-J distinct designs per run (and optionally --global-top across all runs), and writes a wave YAML
with one variant per design: id ``cma_<run tag>_e<eval>``, note with run/eval/J, full explicit terms.

    .venv\Scripts\python.exe -B -m tools.geometry.directional_cma_to_wave runs/<run1> [runs/<run2> ...] --top 4 --wave cmaA1 --out examples/typologies/directional_sculpt_throat_bank_2026-11-29/cmaA1.yaml
Then follow the runbook wave loop from step B with that YAML.
"""
import argparse
import json
from pathlib import Path

import yaml

from hornlab_search.design.generators import _directional_throat_v1 as K
from hornlab_search.design.generators import _directional_throat_v2 as K2
from hornlab_search.design.generators import directional_throat_family as F
from hornlab_search.design.generators import directional_throat_v2_family as F2

ROOT = Path(__file__).resolve().parents[2]
FAMILIES = {F.KIND: (F, K), F2.KIND: (F2, K2)}


def valid_rows(run: Path, knobs_filter: dict):
    out = []
    for line in (run / "search.ndjson").read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        # search.ndjson row schema (2026-11-29): objective, ok, error, generator.knobs, n, design_hash
        j = r.get("objective")
        knobs = (r.get("generator") or {}).get("knobs")
        if r.get("ok") is not True or not isinstance(j, (int, float)) or j != j or not isinstance(knobs, dict):
            continue
        out.append({"J": float(j), "knobs": {k: float(v) for k, v in knobs.items() if k in knobs_filter},
                    "eval": r.get("n", len(out)), "design_hash": r.get("design_hash")})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+", type=Path)
    ap.add_argument("--top", type=int, default=4)
    ap.add_argument("--wave", required=True)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args(argv)
    if a.out.exists():
        raise SystemExit(f"{a.out} exists; pick a new wave name")
    variants, seen = [], set()
    for run in a.runs:
        run = run if run.is_absolute() else ROOT / run
        cfg = yaml.safe_load((run / "config.yaml").read_text(encoding="utf-8"))
        spec = cfg["generator"]
        kind = (spec.get("rows") or {}).get("type")
        if kind not in FAMILIES:
            raise SystemExit(f"{run.name}: not a directional_throat_v1/v2 run (rows.type {kind!r})")
        fam, kern = FAMILIES[kind]
        rows = sorted(valid_rows(run, fam.KNOBS), key=lambda r: r["J"])
        if not rows:
            print(f"{run.name}: no valid evaluations")
            continue
        tag = run.name.split("-")[-1]
        n = 0
        for r in rows:
            terms = fam.terms_for(spec, r["knobs"])
            key = kern.variant_sha(terms)
            if key in seen:
                continue
            seen.add(key)
            variants.append({"id": f"cma_{tag}_e{r['eval']}", **{k: terms[k] for k in kern.KINDS},
                             "note": f"CMA {run.name} eval {r['eval']} J {r['J']:.4f} knobs {r['knobs']}"})
            n += 1
            if n >= a.top:
                break
        print(f"{run.name}: {len(rows)} valid, exported {n} (best J {rows[0]['J']:.4f})")
    if not variants:
        raise SystemExit("nothing to export")
    spec = {"schema": "directional-sculpt-throat-bank-v1",
            "parent": {"bank": "examples/typologies/directional_sculpt_v3_2026-11-28/bank.yaml", "case": "E6_replay",
                       "reference": "runs/directional_sculpt_v3_2026-11-28_r2/E6_replay"},
            "variants": variants}
    if any(v.get("fourfold") is not None or v.get("v_waist") is not None or v.get("area_match") is not None
           or v.get("extent") is not None for v in variants):
        # v2-only kinds present: the bank builder must route through the v2 kernel (WP4).
        spec["kernel"] = "v2"
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(f"# Wave {a.wave}: CMA finalists exported by tools/geometry/directional_cma_to_wave.py\n"
                     + yaml.safe_dump(spec, sort_keys=False, width=160), encoding="utf-8")
    print(f"wrote {a.out} with {len(variants)} variants")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
