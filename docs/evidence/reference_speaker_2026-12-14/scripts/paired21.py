"""Run the paired 80 x 50 studies. Same physical screen and 10-inch handoff as P3, V50 target."""
import sys
import runpy
from dataclasses import replace
import yaml
import numpy as np
import p3_cma21 as p
from p3_cma21 import hc, ROOT, OUT, HZ
import pair_family as fam

fam.register()
ID="home_nest_pair_12699_w10_v50_v1"
policy=hc.HF.POLICIES[p.ID]
hc.HF.POLICIES[ID]=replace(policy,v=replace(policy.v,angle_lo_deg=45.,angle_hi_deg=55.))
hc.IDS+=(ID,)
hc.R3+=(ID,)


def score(resp,size_penalty=0.,*,fitness_id=hc.HF.FITNESS_ID):
    if fitness_id!=ID:
        return p.score(resp,size_penalty,fitness_id=fitness_id)
    if not np.array_equal(resp.freqs_hz,HZ):
        raise ValueError("paired study requires exact screen frequencies")
    v,t=p.original(resp,size_penalty,fitness_id=ID)
    if v<hc.HF.UNMEASURED_FITNESS:
        delta=(t["handoff_rms10_db"]-t["handoff_rms_db"])/2
        t.update(fit_handoff=t["fit_handoff"]+delta,fit_raw=t["fit_raw"]+delta)
        v=min(t["fit_raw"],hc.HF.FITNESS_CAP)
    return v,t


hc.HF.home_w1_fitness=score


def prepare():
    for i,(arm,(box,start)) in enumerate(fam.STARTS.items()):
        y=yaml.safe_load(p.CONFIG.read_text())
        y.update(name="pair21_"+arm,brief_file="brief.yaml",description="True size signed "+arm+" for 220 mm / 10 inch",
                 seed_params=dict(zip(box,start)),bounds={k:dict(lo=l,hi=h,search=True) for k,(l,h) in box.items()})
        y["generator"]["rows"]=dict(type=fam.KIND,row_span="half",schema=arm)
        y["search"].update(fitness=ID,budget=50,max_attempts=75,popsize=7,sigma0=.125,seed=121621+i)
        (OUT/(y["name"]+".yaml")).write_text(yaml.safe_dump(y,sort_keys=False))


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
