r"""Propose the next throat wave by deterministic coordinate pattern search (optimizer-lite; no GPU; no judgment).

Ranks every solved variant of the given banks, picks the incumbent, and writes a new wave YAML with +/- one step
in each search coordinate around it (skipping anything outside bounds, refused by the builder's guards, or whose
resolved terms were already built in ANY given bank). Rules (2026-11-29, predeclared):

Ranking (best first):
  1. sweep verdict CANDIDATE (from <bank>_hf_sweep/gate.json via tools.analysis.directional_wave_gate sweep)
  2. fewer failing sweep gates (G1 neck counts double: it is the measured failure mechanism)
  3. screen dJ (more negative is better)
A variant without a sweep gate ranks below every swept one with <= 2 failing gates.

Step halving: if the incumbent did not change since the previous wave (--prev-incumbent equals it), every step is
halved (--halvings N counts how many times). Stop when all steps are below their minimum: print STOP and exit 2.

    .venv\Scripts\python.exe -B -m tools.geometry.directional_wave_next --bank runs/<bank_w1> [--bank runs/<bank_w2> ...] --wave 2 --out examples/typologies/directional_sculpt_throat_bank_2026-11-29/wave2.yaml [--halvings 0]
"""
import argparse
import copy
import json
from pathlib import Path

import yaml

from tools.geometry import directional_sculpt_throat_bank as tb

ROOT = Path(__file__).resolve().parents[2]
# coordinate: (term, key, step, min_step, lo, hi)
COORDS = [
    ("h_waist", "radius_mm", 0.3, 0.075, 9.6, 11.7),
    ("h_waist", "waist_z_mm", 4.0, 1.0, 18.0, 48.0),
    ("h_waist", "curvature_per_mm", 0.003, 0.00075, 0.003, 0.02),
    ("v_channel", "lift_mm", 0.4, 0.1, 0.4, 2.4),
    ("diagonal", "amp_mm", 0.5, 0.125, -2.0, 2.0),
    ("h_extension", "amp_mm", 0.5, 0.125, 0.0, 3.0),
]
DIAG_TEMPLATE = {"amp_mm": 0.0, "width_deg": 20.0, "on_mm": 10.0, "peak_mm": 40.0, "end_mm": 90.0}
EXT_TEMPLATE = {"amp_mm": 0.0, "on_mm": 70.0, "peak_mm": 100.0, "end_mm": 160.0}


def get(terms, term, key):
    t = terms.get(term)
    if term == "h_waist" and key == "waist_z_mm":
        return None if t is None else t["knots_mm"][1]
    if t is None:
        return 0.0 if term in ("diagonal", "h_extension") else None
    return t[key]


def put(terms, term, key, value):
    t = copy.deepcopy(terms)
    if term == "h_waist" and key == "waist_z_mm":
        k = t["h_waist"]["knots_mm"]
        span = k[2] - k[1]
        t["h_waist"]["knots_mm"] = [k[0], value, value + span]
        return t
    if t.get(term) is None:
        t[term] = dict(DIAG_TEMPLATE if term == "diagonal" else EXT_TEMPLATE)
    t[term][key] = value
    if term in ("diagonal", "h_extension") and abs(value) < 1e-12:
        t[term] = None
    return t


def rank(banks):
    rows = []
    for b in banks:
        man = json.loads((b / "manifest.json").read_text())
        sg = b.parent / f"{b.name}_screen" / "gate.json"
        screen = json.loads(sg.read_text())["cases"] if sg.exists() else {}
        sweeps = {}
        for g in b.parent.glob(f"{b.name}*_hf_sweep/gate.json"):
            for cid, v in json.loads(g.read_text())["cases"].items():
                sweeps[cid.split("__epw")[0]] = v
        for cid, rec in man.items():
            if rec.get("status") != "meshed" or cid not in screen or "dJ" not in screen[cid]:
                continue
            if cid.startswith("STUDY_"):          # owner D-1: study-only arms are never an incumbent
                continue
            sw = sweeps.get(cid)
            fails = None if sw is None else [k for k, ok in sw["gates"].items() if not ok]
            score = (0 if sw and not fails else 1,
                     99 if fails is None else len(fails) + (1 if "G1" in fails else 0),
                     screen[cid]["dJ"])
            if fails is None:
                score = (1, 3, screen[cid]["dJ"])
            rows.append((score, cid, b, rec, fails))
    rows.sort(key=lambda r: r[0])
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bank", action="append", required=True, type=Path)
    ap.add_argument("--wave", required=True, type=int)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--halvings", type=int, default=0)
    a = ap.parse_args(argv)
    banks = [b if b.is_absolute() else ROOT / b for b in a.bank]
    ranked = rank(banks)
    if not ranked:
        raise SystemExit("no ranked variants: run the screen gate first (directional_wave_gate screen)")
    print("ranking (best first):")
    for score, cid, b, rec, fails in ranked[:8]:
        print(f"  {cid:30s} {b.name}  sweep-fails={fails}  dJ={score[2]:+.3f}")
    _, inc_id, inc_bank, inc_rec, _ = ranked[0]
    inc = {k: inc_rec["terms"].get(k) for k in tb.KINDS}
    built = set()
    for b in banks:
        for rec in json.loads((b / "manifest.json").read_text()).values():
            if rec.get("terms"):
                built.add(tb.variant_sha({k: rec["terms"].get(k) for k in tb.KINDS}))
    scale = 0.5 ** a.halvings
    variants, live = [], 0
    for term, key, step, min_step, lo, hi in COORDS:
        s = step * scale
        if s < min_step:
            continue
        cur = get(inc, term, key)
        if cur is None:
            continue
        live += 1
        for sign, tag in ((+1, "p"), (-1, "m")):
            val = round(cur + sign * s, 6)
            if not lo <= val <= hi:
                continue
            t = put(inc, term, key, val)
            if tb.variant_sha(t) in built:
                continue
            vid = f"w{a.wave}_{key.replace('_mm', '').replace('_per', '')}{tag}{str(abs(val)).replace('.', 'p')}"
            variants.append({"id": vid, **{k: t[k] for k in tb.KINDS},
                             "note": f"incumbent {inc_id} ({inc_bank.name}); {term}.{key} {cur} -> {val}"})
            built.add(tb.variant_sha(t))
    if live == 0:
        print("STOP: every step is below its minimum; the incumbent is converged for this coordinate set.")
        return 2
    spec = {"schema": tb.SCHEMA,
            "parent": {"bank": "examples/typologies/directional_sculpt_v3_2026-11-28/bank.yaml", "case": "E6_replay",
                       "reference": "runs/directional_sculpt_v3_2026-11-28_r2/E6_replay"},
            "variants": variants}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    head = (f"# Wave {a.wave}: generated by tools/geometry/directional_wave_next.py (halvings={a.halvings}).\n"
            f"# Incumbent: {inc_id} in {inc_bank.name}. Every variant changes ONE coordinate by one step.\n")
    a.out.write_text(head + yaml.safe_dump(spec, sort_keys=False, width=160), encoding="utf-8")
    print(f"wrote {a.out} with {len(variants)} variants around {inc_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
