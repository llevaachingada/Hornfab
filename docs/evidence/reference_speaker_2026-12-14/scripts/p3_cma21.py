"""Bind the existing handoff score to an explicit 12699 Hz endpoint and 10-inch reference."""
import runpy
import sys
from dataclasses import replace
import numpy as np
import yaml
import handoff_cma as hc
import p3_saddle as fam
from nest21 import OUT, HZ, ROOT

fam.register()
ID="home_p3_saddle_12699_w10_v1"
base=hc.R3[1]
policy=hc.HF.POLICIES[base]
hc.HF.POLICIES[ID]=replace(policy,h=replace(policy.h,band_hi_hz=12699.),v=replace(policy.v,band_hi_hz=12699.))
hc.IDS+= (ID,)
hc.R3+= (ID,)
original=hc.fitness

def score(resp,size_penalty=0.,*,fitness_id=hc.HF.FITNESS_ID):
    if fitness_id==ID and not np.array_equal(resp.freqs_hz,HZ):
        raise ValueError("P3 study requires exact screen frequencies")
    v,t=original(resp,size_penalty,fitness_id=fitness_id)
    if fitness_id==ID and v<hc.HF.UNMEASURED_FITNESS:
        delta=(t["handoff_rms10_db"]-t["handoff_rms_db"])/2
        t.update(fit_handoff=t["fit_handoff"]+delta,fit_raw=t["fit_raw"]+delta)
        v=min(t["fit_raw"],hc.HF.FITNESS_CAP)
    return v,t
hc.HF.home_w1_fitness=score
CONFIG=OUT/"p3_cma21.yaml"

def prepare():
    y=yaml.safe_load((OUT/"nest21_P3_saddle.yaml").read_text())
    b=yaml.safe_load((OUT/"brief.yaml").read_text())
    b["name"]="p3_80x60_12699_10in"
    target=b["target"]
    target["coverage_v_deg"]=60.
    for r in target["coverage_profile"]["v"]:
        r.update(min_deg=55.,preferred_deg=60.,max_deg=65.)
    (OUT/"p3_brief.yaml").write_text(yaml.safe_dump(b,sort_keys=False))
    y.update(name="p3_cma21",brief_file="p3_brief.yaml",description="P3 saddle, natural rollback. 10-inch handoff. 220 mm spacing proxy. Standalone.",
             generator=dict(name="grid",seed_policy="explicit",span="half",wall_thickness_mm=3.,rows=dict(type=fam.KIND,row_span="half")),
             seed_params=fam.SEED,bounds={k:dict(lo=l,hi=h,search=True) for k,(l,h) in fam.BOX.items()})
    y["search"].update(fitness=ID,budget=100,max_attempts=140,popsize=9,sigma0=.12,seed=121616,infeasible_penalty="resample_strict")
    CONFIG.write_text(yaml.safe_dump(y,sort_keys=False))

if __name__=="__main__":
    op=sys.argv[1]
    if op=="prepare": prepare()
    elif op in ("shape_check","search_preflight","run_campaign_night"):
        sys.argv=[str(ROOT/"tools"/(op+".py"))]+sys.argv[2:]
        runpy.run_path(sys.argv[0],run_name="__main__")
    elif op=="policy":
        sys.argv=sys.argv[1:]
        runpy.run_module("hornlab_search.search.campaign_size_policy",run_name="__main__")
    else:
        from hornlab_search.cli import main
        sys.exit(main(sys.argv[1:]))
