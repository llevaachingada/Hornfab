"""Space-filling (scrambled Sobol) single-evaluation configs for a generated-family search box.

Each output config is a byte-identical copy of the base config except ``name``, ``description``,
``seed_params`` (the Sobol point, mapped through the REAL ``DesignSpace.knobs_from_unit`` so the
knob rounding/links/bounds are exactly the search's) and ``search.seed``. Evaluate each with the
canonical route (``hornlab-search run --config <cfg>``), so every row has the same task, brief,
mesh, solve and objective identity as the base config's CMA rows; only the knob vector differs.

Points whose pre-mesh generator check refuses (``_generator_error``) are NOT written as configs;
they are recorded with the exact reason in ``manifest.json`` (``refused``), and the Sobol stream
continues until ``--n`` valid points exist or ``--max-draws`` is reached. The full unit vector,
knob dict and design hash are kept for every point (valid or refused).

    .venv\\Scripts\\python.exe -B -m tools.geometry.sobol_seed_configs BASE.yaml --n 32 \\
        --seed 31930 --prefix dt_A4_e6_sobol --out examples/typologies/<dir>
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np
import yaml


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("base", type=Path)
    ap.add_argument("--n", type=int, default=32)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--prefix", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--max-draws", type=int, default=128)
    a = ap.parse_args(argv)

    from scipy.stats import qmc

    from hornlab_search.config import load_config
    from hornlab_search.design.space import DesignSpace

    raw = yaml.safe_load(a.base.read_text(encoding="utf-8"))
    cfg = load_config(a.base)
    space = DesignSpace.from_config(cfg)
    keys = space.keys()
    sob = qmc.Sobol(d=len(keys), scramble=True, seed=a.seed)
    # Draw a power of two so the balance properties hold; take points in stream order.
    m = int(np.ceil(np.log2(max(a.max_draws, 2))))
    xs = sob.random_base2(m)[: a.max_draws]
    a.out.mkdir(parents=True, exist_ok=True)
    valid, refused = [], []
    for i, x in enumerate(xs):
        if len(valid) >= a.n:
            break
        knobs = space.knobs_from_unit(x)
        design = space.design_from_knobs(knobs)
        params = design.params if isinstance(design.params, dict) else {}
        rec = {"index": i, "unit": [float(v) for v in x], "knobs": {k: knobs[k] for k in keys},
               "design_hash": design.hash()}
        err = params.get("_generator_error")
        if err:
            rec["reason"] = str(err)
            refused.append(rec)
            continue
        name = f"{a.prefix}_k{len(valid):02d}"
        c = copy.deepcopy(raw)
        c["name"] = name
        c["description"] = (f"Space-filling point {len(valid)} (scrambled Sobol seed {a.seed}, stream index {i}) "
                            f"of the {raw.get('name')} box; single canonical evaluation, same task identity")
        c["seed_params"] = {k: float(knobs[k]) for k in sorted(raw["seed_params"])}
        c.setdefault("search", {})["seed"] = int(a.seed * 1000 + i)
        p = a.out / f"{name}.yaml"
        p.write_text(yaml.safe_dump(c, sort_keys=False), encoding="utf-8")
        rec.update(name=name, config=p.as_posix())
        valid.append(rec)
    base_sha = hashlib.sha256(a.base.read_bytes()).hexdigest()
    man = {"tool": "sobol_seed_configs", "base": a.base.as_posix(), "base_sha256": base_sha,
           "sobol_seed": a.seed, "scramble": True, "keys": keys, "n_requested": a.n,
           "n_valid": len(valid), "n_refused": len(refused), "valid": valid, "refused": refused}
    (a.out / f"{a.prefix}_manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(f"{len(valid)} valid configs, {len(refused)} refused, in {a.out}")
    for r in refused:
        print(f"  refused stream {r['index']}: {r['reason'][:160]}")
    return 0 if len(valid) >= a.n else 3


if __name__ == "__main__":
    raise SystemExit(main())
