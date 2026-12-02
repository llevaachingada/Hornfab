"""Create a versioned V3 rounded-crest optimizer config from a successful V2 row.

No solver invocation. Preserves the source task's parent, objective, brief and
fixed terms. The V3 bounds/geometry constitute a NEW BO identity.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

import yaml

from hornlab_search.config import load_config
from hornlab_search.design.generators import directional_throat_v3_family as F


def make(base, row, *, seed, radius=3.0, width=15.0, budget=40,
         sigma0=0.08, epw=8.0, smooth_only=False):
    c=copy.deepcopy(base)
    if c["generator"]["rows"]["type"]!="directional_throat_v2" or not row.get("ok"):
        raise ValueError("need a V2 config and a successful V2 evaluation")
    source=row["params"]["grid"]
    for key in ("type","parent_spec","terms","parent_id"):
        if source["rows"].get(key)!=c["generator"]["rows"].get(key):
            raise ValueError(f"source/config mismatch: {key}")
    c["name"]=f"dt_A3_{'smooth_control' if smooth_only else 'crest'}_s{seed}"
    c["description"]="V3 mirrored-lobe smoothing and optional transverse Bezier crest, geometry hypothesis; HF and local mesh convergence required."
    c["generator"]["rows"]["type"]=F.KIND
    c["generator"]["rows"]["terms"]["crest"]=None if smooth_only else {"radius_mm":3.,"width_deg":15.}
    c["bounds"]={k.replace("g_dt2_","g_dt3_"):v for k,v in c["bounds"].items()}
    c["bounds"]["g_dt3_h_radius_mm"]={"lo":8.,"hi":15.,"search":True}
    c["bounds"]["g_dt3_diag_amp_mm"]={"lo":-5.,"hi":4.,"search":True}
    c["seed_params"]={k.replace("g_dt2_","g_dt3_"):v for k,v in source["knobs"].items()}
    if not smooth_only:
        c["bounds"]["g_dt3_crest_radius_mm"]={"lo":1.,"hi":6.,"search":True}
        c["bounds"]["g_dt3_crest_width_deg"]={"lo":10.,"hi":22.,"search":True}
        c["seed_params"].update(g_dt3_crest_radius_mm=float(radius),g_dt3_crest_width_deg=float(width))
    c["mesh"]["epw"]=float(epw)
    c["search"].update(seed=int(seed),budget=int(budget),max_attempts=4*int(budget),sigma0=float(sigma0))
    if set(c["seed_params"])!=set(c["bounds"]):
        raise ValueError("source row does not contain the complete campaign knob set")
    for k,v in c["seed_params"].items():
        b=c["bounds"][k]
        if not b["lo"]<=v<=b["hi"]:
            raise ValueError(f"{k}: seed is outside its search box")
    return c


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,required=True,help="A2_v2 config with compatible parent and terms")
    p.add_argument("--run",type=Path,required=True)
    p.add_argument("--design",help="successful design hash; defaults to run best.json")
    p.add_argument("--seed",type=int,required=True)
    p.add_argument("--radius",type=float,default=3.)
    p.add_argument("--width",type=float,default=15.)
    p.add_argument("--budget",type=int,default=40)
    p.add_argument("--sigma0",type=float,default=.08)
    p.add_argument("--epw",type=float,default=8.)
    p.add_argument("--smooth-only",action="store_true")
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    design=a.design or json.loads((a.run/"best.json").read_text())["design_hash"]
    row=next(r for r in map(json.loads,(a.run/"search.ndjson").read_text().splitlines()) if r.get("design_hash")==design and r.get("ok"))
    c=make(yaml.safe_load(a.base.read_text(encoding="utf-8")),row,seed=a.seed,
           radius=a.radius,width=a.width,budget=a.budget,sigma0=a.sigma0,epw=a.epw,smooth_only=a.smooth_only)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f:
        yaml.safe_dump(c,f,sort_keys=False,width=140)
    load_config(a.out)
    print("validated config",a.out)
    return 0


if __name__=="__main__":
    raise SystemExit(main())
