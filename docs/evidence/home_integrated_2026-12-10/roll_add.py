"""Add one distinct FAV008 verify job, preserving all previous queue rows."""
import json, subprocess, os, sys, hashlib
from pathlib import Path
import yaml
import campaign as c
os.chdir(c.ROOT)
if json.loads((c.NIGHT/"queue_state.json").read_text())["running"] not in ("cma_apex","cma_beak"):
    raise SystemExit("Original tail changed: hold FAV008 addition")
p=c.ROOT/"examples/typologies/home_integrated_2026-12-10/roll_verify.yaml"
if p.exists(): raise SystemExit("Config already exists")
src=c.ROOT/"examples/typologies/home_extension_2026-12-09/roll.yaml"
q=yaml.safe_load(src.read_bytes())
arch=json.loads((c.ROOT/"runs/20261210T041749Z-screen-89b33a/designs/a6ea1d432463/design.json").read_text())
q.update(name="integrated_roll_verify",description="Verify FAV008 v2 screen diagnostic leader a6ea1d432463; same legal family, source and EPW.")
q["seed_params"]=arch["params"]["grid"]["knobs"]
p.write_text(yaml.safe_dump(q,sort_keys=False),encoding="utf-8")
sys.path.insert(0,str(c.ROOT))
from hornlab_search.config import load_config
from hornlab_search.design.space import DesignSpace
seed=DesignSpace.from_config(load_config(p)).seed.hash()
print("reconstructed seed",seed,flush=True)
assert seed==arch["design_hash"],"Exact recipe identity failed"
v=subprocess.run([sys.executable,"tools/shape_check.py","--mode","verify",c.rel(p)],capture_output=True,text=True,encoding="utf-8",errors="replace",env={**os.environ,**c.ENV})
(c.HERE/"mesh_roll_verify.log").write_text(v.stdout+"\n"+v.stderr,encoding="utf-8")
print(v.stdout,flush=True)
if v.returncode: raise SystemExit("FAV008 verify mesh refused")
old=c.LIVE.read_bytes()
assert old==c.CANDIDATE.read_bytes()
new=[
 dict(id="ig_guard_ig_roll_verify",kind="command",argv=[c.PY,c.SELF,"gate","ig_roll_verify","250"],timeout_s=45,env=dict(c.ENV)),
 dict(id="ig_roll_verify",kind="command",argv=[c.CLI,"run","--config",c.rel(p),"--mode","verify"],timeout_s=900,env=dict(c.ENV))
]
anchor=b"- id: ig_guard_ig_pair_a_neutral"
assert old.count(anchor)==1
candidate=old.replace(anchor,yaml.safe_dump(new,sort_keys=False).encode()+anchor)
before=yaml.safe_load(old)["jobs"]; after=yaml.safe_load(candidate)["jobs"]
assert [j for j in after if j["id"] not in {i["id"] for i in new}]==before
temp=c.HERE/"candidate_roll.yaml"
temp.write_bytes(candidate)
r=subprocess.run([sys.executable,"tools/run_campaign_night.py","--night",str(temp),"--dry-run"],capture_output=True,text=True,encoding="utf-8",errors="replace",env={**os.environ,**c.ENV})
(c.HERE/"dry_run_roll.log").write_text(r.stdout+"\n"+r.stderr,encoding="utf-8")
print("dry-run",r.returncode,flush=True)
if r.returncode: raise SystemExit("dry run refused")
state=json.loads((c.NIGHT/"queue_state.json").read_text())
assert state["running"] in ("cma_apex","cma_beak")
assert c.LIVE.read_bytes()==old
m=json.loads(c.MANIFEST.read_text())
for f,sha in m["fingerprints"].items(): assert c.digest(c.ROOT/f)==sha,f
m["fingerprints"][c.rel(p)]=c.digest(p)
m["added_jobs"]=[j["id"] for j in after[5:]]
m["caps_s"]+=945
mp=c.MANIFEST.with_suffix(".tmp")
mp.write_text(json.dumps(m,indent=2),encoding="utf-8")
lp=c.LIVE.with_suffix(".integrated.tmp")
with lp.open("xb") as f: f.write(candidate)
assert c.LIVE.read_bytes()==old
os.replace(mp,c.MANIFEST)
os.replace(lp,c.LIVE)
c.CANDIDATE.write_bytes(candidate)
print("FAV008 appended; jobs",len(after),"caps",m["caps_s"],flush=True)
