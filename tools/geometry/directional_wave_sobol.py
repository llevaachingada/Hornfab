r"""Space-filling throat wave by scrambled-Sobol sampling over the lane coordinates (optimizer-lite; no GPU; no judgment).

Same wave YAML as ``directional_wave_next`` (schema ``directional-sculpt-throat-bank-v1``, a ``parent`` block and
``variants``) and the same coordinate table (``directional_wave_next.COORDS``), but instead of +/- one step in ONE
coordinate around the incumbent it draws a scrambled-Sobol design (``scipy.stats.qmc``) inside each coordinate's
bounds: the plan's "3-level space-filling set (T7, <= 12)" for campaign A breadth. A variant therefore changes several
coordinates at once, which is what a ±1 wave cannot do.

Starting point (one of):
  * a parent incumbent: ``--bank`` (repeatable) ranks every solved variant exactly as ``directional_wave_next`` does
    (``--parent`` selects the group, default: the best row overall) and takes that incumbent's terms;
  * an explicit terms template: ``--terms-template FILE`` with either a plain ``{term: mapping|null}`` mapping or a
    wave/spec YAML (uses ``variants[0]``'s terms and, when present, its ``parent`` block).

Coordinates: the six ``COORDS`` names (``h_waist.radius_mm``, or the bare ``radius_mm`` when unique), or the
production knob names ``g_dst_*`` (``directional_throat_family.KNOBS``) and ``g_dt2_*`` (the v2 kernel's
``directional_throat_v2_family.KNOBS`` when that module is present). Bounds come from ``COORDS``; ``--bounds``
adds or overrides one (``name=lo:hi``).

Dedup: every resolved term set already present in ANY given bank (``variant_sha256``, or recomputed from a record's
``terms``) is skipped, so a wave never re-screens a built variant. The tool over-draws until ``--n`` variants survive,
prints how many draws were discarded, and prints the Sobol discrepancy of the raw block against the accepted set plus
coverage metrics (per-coordinate span/levels, minimum pairwise distance) so a degraded design is visible, not silent.

Deterministic for a fixed ``--seed``: the same seed and dimension always yield the same points. Exit code 3 means
fewer than ``--n`` variants survived the dedup (the wave is still written, with a WARNING line).

    .venv\Scripts\python.exe -B -m tools.geometry.directional_wave_sobol --bank runs/<bank> --wave 3 --n 12 \
        --seed 7 --out examples/typologies/directional_sculpt_throat_bank_2026-11-29/wave3_sobol.yaml
    .venv\Scripts\python.exe -B -m tools.geometry.directional_wave_sobol --terms-template spec.yaml --n 6 \
        --seed 1 --out scratch/sobol6.yaml --coords h_waist.radius_mm,h_waist.waist_z_mm,v_channel.lift_mm
"""
import argparse
import copy
import json
import math
from pathlib import Path

import numpy as np
import yaml
from scipy.stats import qmc

from tools.geometry import directional_sculpt_throat_bank as tb
from tools.geometry.directional_wave_next import COORDS, get, parent_block, parent_of, put, rank

ROOT = Path(__file__).resolve().parents[2]
MAX_N = 12


# ----------------------------------------------------------------------------- coordinates
def coord_table() -> dict[str, dict]:
    """Every resolvable coordinate name -> {term, key, lo, hi}. ``COORDS`` is the single source of bounds."""
    by_pair = {f"{term}.{key}": dict(term=term, key=key, lo=lo, hi=hi)
               for term, key, _step, _min_step, lo, hi in COORDS}
    key_count: dict[str, int] = {}
    for term, key, *_rest in COORDS:
        key_count[key] = key_count.get(key, 0) + 1
    table = dict(by_pair)
    for name, item in by_pair.items():
        bare = item["key"]
        if key_count[bare] == 1:                     # ``amp_mm`` names two terms: never alias it
            table.setdefault(bare, item)
    return table


def _knob_tables() -> dict[str, dict]:
    """Production knob name -> {term, key} for every kernel family module present in this tree."""
    out: dict[str, dict] = {}
    from hornlab_search.design.generators import directional_throat_family as v1
    out.update({name: {"term": term, "key": key} for name, (term, key) in v1.KNOBS.items()})
    try:                                              # WP4's v2 kernel is optional in this tree
        from hornlab_search.design.generators import directional_throat_v2_family as v2
    except ImportError:
        v2 = None
    if v2 is not None and getattr(v2, "KNOBS", None):
        out.update({name: {"term": term, "key": key} for name, (term, key) in v2.KNOBS.items()})
    return out


def resolve_coords(names, bounds_over: dict[str, tuple[float, float]], defaults: bool = False) -> list[dict]:
    """Named coordinates (COORDS names or production knobs) -> ordered [{name, term, key, lo, hi}].

    A name that is not in ``COORDS``/the knob tables may still be used when ``--bounds`` defines it, and must then be
    a ``term.key`` pair (the only form the overlay kernel accepts); that is how a coordinate WP4 adds later
    (``g_dt2_*``) can be sampled before ``COORDS`` carries it.
    """
    table, knobs = coord_table(), _knob_tables()
    if defaults:
        names = [name for name in table if "." in name]
    out = []
    for name in names:
        if name in table:
            item = dict(table[name])
        elif name in knobs:
            term, key = knobs[name]["term"], knobs[name]["key"]
            if name not in bounds_over and f"{term}.{key}" not in table:
                raise SystemExit(f"coordinate {name!r}: kernel term {term}.{key} has no COORDS bounds; "
                                 f"pass --bounds {name}=lo:hi")
            item = dict(table.get(f"{term}.{key}") or {"term": term, "key": key})
        elif name in bounds_over and "." in name:
            term, _, key = name.partition(".")
            item = {"term": term, "key": key}
        else:
            raise SystemExit(f"coordinate {name!r}: unknown name; known: {sorted(set(table) | set(knobs))} "
                             f"(or pass --bounds {name}=lo:hi with a term.key name)")
        item["name"] = name
        if name in bounds_over:
            item["lo"], item["hi"] = bounds_over[name]
        if not item["hi"] > item["lo"]:
            raise SystemExit(f"coordinate {name!r}: empty bounds [{item['lo']}, {item['hi']}]")
        out.append(item)
    return out


def parse_bounds(items) -> dict[str, tuple[float, float]]:
    out = {}
    for item in items or []:
        name, _, span = item.partition("=")
        lo, _, hi = span.partition(":")
        try:
            out[name.strip()] = (float(lo), float(hi))
        except ValueError:
            raise SystemExit(f"--bounds {item!r}: expected name=lo:hi") from None
    return out


# ----------------------------------------------------------------------------- sampling
def sobol_unit(n_draw: int, dim: int, seed: int, block: int | None = None) -> np.ndarray:
    """``n_draw`` scrambled-Sobol points in [0, 1)^dim; identical for a fixed (seed, dim, n_draw)."""
    sampler = qmc.Sobol(d=dim, scramble=True, seed=seed)
    block = block or 1 << max(2, math.ceil(math.log2(max(n_draw, 4))))
    rows = []
    while sum(len(r) for r in rows) < n_draw:
        rows.append(sampler.random(block))
    return np.vstack(rows)[:n_draw]


def snap(unit: np.ndarray, levels: int) -> np.ndarray:
    """Snap unit values to ``levels`` evenly spaced levels (0 = continuous)."""
    if levels <= 1:
        return unit
    return np.round(unit * (levels - 1)) / (levels - 1)


def physical(unit_row, coords) -> list[float]:
    return [c["lo"] + float(u) * (c["hi"] - c["lo"]) for u, c in zip(unit_row, coords)]


def coverage(unit: np.ndarray, coords, names) -> dict:
    """Discrepancy + coverage of a unit-hypercube design (n, d)."""
    out: dict = {"n": int(len(unit)), "dim": int(unit.shape[1]) if len(unit) else 0}
    if len(unit) >= 2:
        out["cd_discrepancy"] = float(qmc.discrepancy(unit, method="CD"))
        out["l2star_discrepancy"] = float(qmc.discrepancy(unit, method="L2-star"))
        d2 = ((unit[:, None, :] - unit[None, :, :]) ** 2).sum(-1)
        iu = np.triu_indices(len(unit), 1)
        out["min_pairwise_unit_l2"] = float(math.sqrt(float(d2[iu].min())))
    else:
        out["cd_discrepancy"] = out["l2star_discrepancy"] = out["min_pairwise_unit_l2"] = None
    out["per_coord"] = {}
    for j, name in enumerate(names):
        col = unit[:, j] if len(unit) else np.array([])
        item = {"min_unit": float(col.min()) if len(col) else None,
                "max_unit": float(col.max()) if len(col) else None,
                "span_unit": float(col.max() - col.min()) if len(col) else None,
                "distinct_levels": int(len(np.unique(np.round(col, 9))))}
        item["lo"], item["hi"] = coords[j]["lo"], coords[j]["hi"]
        out["per_coord"][name] = item
    return out


# ----------------------------------------------------------------------------- inputs
def load_terms_template(path: Path) -> tuple[dict, dict | None, str]:
    """``(terms, parent_block_or_None, note)`` from a plain terms mapping or a wave/spec YAML."""
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(doc, dict):
        raise SystemExit(f"{path}: expected a mapping of terms or a wave spec")
    if "variants" in doc:
        var = doc["variants"][0]
        terms = {k: copy.deepcopy(var.get(k)) for k in tb.KINDS}
        return terms, doc.get("parent"), str(var.get("id") or "template")
    if set(doc) - set(tb.KINDS):
        raise SystemExit(f"{path}: unknown term keys {sorted(set(doc) - set(tb.KINDS))} (allowed {tb.KINDS})")
    return {k: copy.deepcopy(doc.get(k)) for k in tb.KINDS}, None, "template"


def built_shas(banks) -> dict[str, str]:
    """variant sha256 -> where it was built, over every record of every bank manifest."""
    built: dict[str, str] = {}
    for b in banks:
        man_path = b / "manifest.json"
        if not man_path.exists():
            continue
        for cid, rec in json.loads(man_path.read_text(encoding="utf-8")).items():
            sha = rec.get("variant_sha256")
            if not sha and rec.get("terms"):
                sha = tb.variant_sha({k: rec["terms"].get(k) for k in tb.KINDS})
            if sha:
                built.setdefault(sha, f"{b.name}/{cid}")
    return built


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bank", action="append", type=Path, default=[], help="banks to rank and dedup against")
    ap.add_argument("--parent", help="step this parent's incumbent only (default: the best row overall)")
    ap.add_argument("--terms-template", type=Path, help="start from this terms/wave YAML instead of a bank incumbent")
    ap.add_argument("--coords", help="comma list of coordinates (default: every live COORDS coordinate)")
    ap.add_argument("--bounds", action="append", metavar="NAME=LO:HI", help="add or override one coordinate's bounds")
    ap.add_argument("--levels", type=int, default=0, help="snap each coordinate to N levels (0 = continuous Sobol)")
    ap.add_argument("--n", type=int, required=True, help=f"variants to keep (<= {MAX_N})")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--wave", type=int, default=0, help="wave number for the variant ids")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--max-draws", type=int, help="Sobol draws before giving up (default: 4 x n, at least 16)")
    a = ap.parse_args(argv)
    if not 1 <= a.n <= MAX_N:
        raise SystemExit(f"--n must be 1..{MAX_N} (the wave budget is <= 12 screens)")
    banks = [b if b.is_absolute() else ROOT / b for b in a.bank]

    if a.terms_template:
        terms, tpl_parent, inc_id = load_terms_template(a.terms_template)
        chosen = a.parent or "template"
        parent = tpl_parent or (parent_block(banks, a.parent) if (a.parent and banks) else None)
        if parent is None:
            parent = dict(tb.DEFAULT_PARENT)      # a bare terms file still needs a declared parent block
            print(f"template carries no `parent:` block: declaring the lane default parent "
                  f"{parent['case']} ({parent['bank']})")
    else:
        if not banks:
            raise SystemExit("give --bank (repeatable) or --terms-template")
        ranked = rank(banks)
        if not ranked:
            raise SystemExit("no ranked variants: run the screen gate first (directional_wave_gate screen)")
        groups: dict[str, list] = {}
        for row in ranked:
            groups.setdefault(parent_of(row[3]), []).append(row)
        print("ranking (best first, grouped by parent):")
        for name, rows in groups.items():
            for score, cid, b, _rec, fails in rows[:8]:
                print(f"  {name:12s} {cid:30s} {b.name}  sweep-fails={fails}  dJ={score[2]:+.3f}")
        chosen = a.parent or next(iter(groups))
        if chosen not in groups:
            raise SystemExit(f"parent {chosen!r} has no ranked variant (parents: {sorted(groups)})")
        _, inc_id, inc_bank, inc_rec, _ = groups[chosen][0]
        terms = {k: copy.deepcopy(inc_rec["terms"].get(k)) for k in tb.KINDS}
        parent = parent_block(banks, chosen)
        print(f"incumbent: {inc_id} in {inc_bank.name} (parent {chosen})")

    names = [c.strip() for c in a.coords.split(",")] if a.coords else None
    all_coords = resolve_coords(names or [], parse_bounds(a.bounds), defaults=names is None)
    live = [c for c in all_coords if get(terms, c["term"], c["key"]) is not None]
    live_names = {c["name"] for c in live}
    for c in all_coords:
        if c["name"] not in live_names:
            print(f"skip {c['name']}: term {c['term']} is disabled in the starting terms")
    if not live:
        raise SystemExit("no live coordinate: every named term is disabled in the starting terms")

    levels = a.levels if a.levels and a.levels > 1 else 0
    built = built_shas(banks)
    max_draws = a.max_draws or max(4 * a.n, 16)
    unit_all = snap(sobol_unit(max_draws, len(live), a.seed), levels)
    accepted, unit_acc, seen = [], [], set(built)
    n_built, n_dup = 0, 0
    for u in unit_all:
        if len(accepted) >= a.n:
            break
        values = physical(u, live)
        t = copy.deepcopy(terms)
        for value, c in zip(values, live):
            t = put(t, c["term"], c["key"], round(value, 6))
        sha = tb.variant_sha(t)
        if sha in built:
            n_built += 1
            continue
        if sha in seen:
            n_dup += 1
            continue
        seen.add(sha)
        vid = f"s{a.wave}_p{len(accepted):02d}"
        note = ", ".join(f"{c['name']} {get(terms, c['term'], c['key']):g} -> {value:g}"
                         for value, c in zip(values, live))
        accepted.append({"id": vid, **{k: t[k] for k in tb.KINDS},
                         "note": f"sobol of {inc_id} ({chosen}); seed {a.seed}; {note}"})
        unit_acc.append(u)
    if len(accepted) < a.n:
        print(f"WARNING: only {len(accepted)}/{a.n} variants survived {len(unit_all)} draws "
              f"({n_built} already built, {n_dup} duplicate); raise --max-draws or drop a coordinate")

    raw_head = unit_all[:max(len(accepted), 1)]
    cov_raw = coverage(raw_head, live, [c["name"] for c in live])
    cov_acc = coverage(np.array(unit_acc) if unit_acc else np.empty((0, len(live))), live,
                       [c["name"] for c in live])

    def _f(x):
        return "n/a" if x is None else f"{x:.4f}"

    print(f"draws: {len(unit_all)} Sobol points -> {len(accepted)} kept, {n_built} already built in the given banks, "
          f"{n_dup} duplicate; levels={levels or 'continuous'}, seed={a.seed}")
    print(f"discrepancy (same n): raw first-{len(raw_head)} CD {_f(cov_raw['cd_discrepancy'])}"
          f" / L2* {_f(cov_raw['l2star_discrepancy'])}"
          f" -> kept CD {_f(cov_acc['cd_discrepancy'])} / L2* {_f(cov_acc['l2star_discrepancy'])}")
    print(f"coverage: min pairwise unit distance "
          f"{'n/a' if cov_acc['min_pairwise_unit_l2'] is None else round(cov_acc['min_pairwise_unit_l2'], 4)}")
    for name, item in cov_acc["per_coord"].items():
        print(f"  {name:28s} [{item['lo']:g}, {item['hi']:g}] span {item['span_unit']} "
              f"levels {item['distinct_levels']}")

    spec = {"schema": tb.SCHEMA, "parent": parent, "variants": accepted}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    head = (f"# Wave {a.wave} (space-filling): generated by tools/geometry/directional_wave_sobol.py "
            f"(seed={a.seed}, levels={levels or 'continuous'}, n={len(accepted)}).\n"
            f"# Parent: {chosen}. Starting terms: {inc_id}. Every variant is one scrambled-Sobol point inside the "
            f"bounds of: {', '.join(c['name'] for c in live)}.\n")
    a.out.write_text(head + yaml.safe_dump(spec, sort_keys=False, width=160), encoding="utf-8")
    print(f"wrote {a.out} with {len(accepted)} variants (parent {chosen})")
    return 0 if len(accepted) == a.n else 3


if __name__ == "__main__":
    raise SystemExit(main())
