"""Additive Home continuation, not a production optimizer or new solver.
Stage/validate before activation; guard each new job. Existing jobs untouched.
"""
import argparse, copy, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
NIGHT = ROOT / "runs/nights/home_extension_2026-12-09"
LIVE = NIGHT.with_suffix(".yaml")
CANDIDATE = HERE / "candidate.yaml"
MANIFEST = HERE / "manifest.json"
NEXT = "examples/typologies/home_next_2026-12-09/"
AUDIO = "examples/typologies/audiohorn_followon_2026-12-09/"
OLD = "docs/evidence/home_next_2026-12-09/"
SELF = str(Path(__file__).relative_to(ROOT)).replace("\\", "/")
PY = ".venv/Scripts/python.exe"
CLI = ".venv/Scripts/hornlab-search.exe"
ENV = {k:"1" for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS","VECLIB_MAXIMUM_THREADS")}
ENV["HORNLAB_GPU_LOCK"] = "refuse"
MIB = 1024**2
GIB = 1024**3

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def rel(p):
    return p.relative_to(ROOT).as_posix()

def fingerprint(paths):
    return {rel(p):digest(p) for p in sorted(paths)}

def read_summary():
    p = NIGHT / "summary.jsonl"
    return {r["id"]:r for r in (json.loads(s) for s in p.read_text(encoding="utf-8-sig").splitlines() if s.strip())}

def plan(audio_ok):
    out = []
    def command(job, argv, cap, reserve=200, requires=()):
        out.append(dict(id="ig_guard_"+job,kind="command",argv=[PY,SELF,"gate",job,str(reserve),*requires],timeout_s=45,env=dict(ENV)))
        out.append(dict(id=job,kind="command",argv=argv,timeout_s=cap,env=dict(ENV)))
    def single(job, path, mode="screen", cap=300, requires=()):
        command(job,[CLI,"run","--config",path,"--mode",mode],cap,200,requires)
    def search(job, arm, budget, cap, requires=()):
        # Reserve 8 MiB per valid candidate + 200 MiB; conservative heuristic,
        # not a guaranteed bound on storage or concurrent writes.
        out.append(dict(id="ig_guard_"+job,kind="command",argv=[PY,SELF,"gate",job,str(budget*8+200),*requires],timeout_s=45,env=dict(ENV)))
        out.append(dict(id=job,kind="search",config=NEXT+arm+".yaml",budget=budget,mode="screen",timeout_s=cap,env=dict(ENV),
                        watchdog=dict(no_gain_valid=0,stall_valid=0,min_attempts=50,refusal_max=.45)))
    single("ig_baseline_a",NEXT+"a.yaml","verify",900)
    single("ig_baseline_b",NEXT+"b.yaml","verify",900)
    for arm in ("a","b"):
        req=("ig_baseline_"+arm,)
        for mech in ("neutral","pinch","long"):
            single("ig_pair_"+arm+"_"+mech,NEXT+arm+"_"+mech+".yaml",cap=300,requires=req)
    for arm in ("A","B"):
        for box in ("10in","12in"):
            command("ig_fixed_"+arm.lower()+"_"+box,[PY,OLD+"installed.py","solve","HOME-"+arm,box],1100,350,("ig_baseline_"+arm.lower(),))
    search("cma_a","a",185,10000,("ig_baseline_a",))
    command("ig_promote_a",[PY,SELF,"promote","a"],1500,250)
    search("cma_b","b",165,9000,("ig_baseline_b",))
    command("ig_promote_b",[PY,SELF,"promote","b"],1500,250)
    if audio_ok:
        for arm in ("control","long","roll24_only","long_roll24","long_roll32"):
            single("ig_audio_"+arm,AUDIO+arm+".yaml",cap=600)
    search("cma_finish","finish",105,6500)
    command("ig_promote_finish",[PY,SELF,"promote","finish"],1500,250)
    command("ig_readout",[PY,SELF,"readout"],120,30)
    return out

def stage(audio_ok):
    if MANIFEST.exists() or CANDIDATE.exists():
        raise SystemExit("stage already exists; inspect, do not overwrite")
    state=json.loads((NIGHT/"queue_state.json").read_text())
    if state["state"]!="running" or state["running"] not in ("cma_apex","cma_beak"):
        raise SystemExit("original campaign no longer in expected tail")
    old_bytes=LIVE.read_bytes()
    old=yaml.safe_load(old_bytes)
    assert old["night"]==NIGHT.name
    new=plan(audio_ok)
    assert not ({j["id"] for j in old["jobs"]} & {j["id"] for j in new})
    suffix=yaml.safe_dump(new,sort_keys=False,width=120).encode("utf-8")
    candidate=old_bytes.rstrip(b"\r\n")+b"\n"+suffix
    parsed=yaml.safe_load(candidate)
    assert parsed["jobs"]==old["jobs"]+new
    # Pin all checked-out Python source plus the exact config inputs, brief,
    # and inherited helper scripts. No edits to these are allowed by this campaign.
    paths=set((ROOT/"hornlab_search").rglob("*.py"))
    paths.update((ROOT/"examples/typologies/home_next_2026-12-09").glob("*.yaml"))
    if audio_ok: paths.update((ROOT/"examples/typologies/audiohorn_followon_2026-12-09").glob("*.yaml"))
    paths.update((ROOT/"examples/briefs/home_two_way_2026-12-08").glob("*.yaml"))
    paths.update([ROOT/"pyproject.toml",ROOT/"tools/run_campaign_night.py",ROOT/"tools/system/two_way_library.py",
                  ROOT/"tools/analysis/optimizer_benchmark.py",ROOT/OLD/"installed.py",ROOT/OLD/"readout.py",
                  ROOT/OLD/"refine.py",ROOT/"docs/evidence/reseed_2026-12-08/follow_on.py",Path(__file__)])
    # Include nested generator allowlists and other data dependencies.
    paths.update((ROOT/"hornlab_search/design/generators").glob("*.json"))
    man=dict(head=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
             original_sha=hashlib.sha256(old_bytes).hexdigest(),fingerprints=fingerprint(paths),
             added_jobs=[j["id"] for j in new],caps_s=sum(j["timeout_s"] for j in new),
             audio_mesh_preflight=audio_ok)
    CANDIDATE.write_bytes(candidate)
    MANIFEST.write_text(json.dumps(man,indent=2),encoding="utf-8")
    print("staged",len(old["jobs"]),"->",len(parsed["jobs"]),"jobs; new caps seconds",man["caps_s"],flush=True)

def activate():
    man=json.loads(MANIFEST.read_text())
    state=json.loads((NIGHT/"queue_state.json").read_text())
    if state["state"]!="running" or state["running"] not in ("cma_apex","cma_beak"):
        raise SystemExit("expected tail no longer live; do not start another runner")
    if (NIGHT/"STOP").exists() or (NIGHT/"PAUSE").exists():
        raise SystemExit("existing STOP/PAUSE; no activation")
    if digest(LIVE)!=man["original_sha"]:
        raise SystemExit("live queue changed concurrently; no activation")
    for name,sha in man["fingerprints"].items():
        if digest(ROOT/name)!=sha: raise SystemExit("pinned input changed: "+name)
    result=subprocess.run([sys.executable,"tools/run_campaign_night.py","--night",str(CANDIDATE),"--dry-run"],cwd=ROOT,env={**os.environ,**ENV},capture_output=True,text=True,encoding="utf-8",errors="replace")
    (HERE/"dry_run.log").write_text(result.stdout+"\n"+result.stderr,encoding="utf-8")
    print("dry-run exit",result.returncode,flush=True)
    if result.returncode: raise SystemExit("dry-run refused")
    if digest(LIVE)!=man["original_sha"]: raise SystemExit("concurrent queue change")
    if shutil.disk_usage(ROOT).free < 5*GIB: raise SystemExit("disk below activation floor")
    # Atomic replace only the live plan (never a config, job or lock).
    tmp=LIVE.with_name(LIVE.name+".integrated.tmp")
    with tmp.open("xb") as f: f.write(CANDIDATE.read_bytes())
    if digest(LIVE)!=man["original_sha"]:
        tmp.unlink(); raise SystemExit("concurrent queue change")
    os.replace(tmp,LIVE)
    print("activated live append",len(man["added_jobs"]),"jobs; original jobs preserved",flush=True)

def gate(job,reserve,requires):
    man=json.loads(MANIFEST.read_text())
    reason=None
    free=shutil.disk_usage(ROOT).free
    if free<4*GIB+reserve*MIB: reason=f"disk guard: free={free/GIB:.2f} GiB; need {4+reserve/1024:.2f}"
    if reason is None:
        for name,sha in man["fingerprints"].items():
            if not (ROOT/name).is_file() or digest(ROOT/name)!=sha:
                reason="execution input drift: "+name; break
    if reason is None:
        rows=read_summary()
        for req in requires:
            if rows.get(req,{}).get("exit_code")!=0:
                reason="prerequisite not successful: "+req; break
    receipt=dict(job=job,free_bytes=free,reserve_mib=reserve,reason=reason,status="held" if reason else "admitted")
    with (HERE/"gate_receipts.jsonl").open("a",encoding="utf-8") as f: f.write(json.dumps(receipt)+"\n")
    print(json.dumps(receipt),flush=True)
    if reason:
        # Own continuation only; original jobs were ahead of every gate.
        # Runner honors STOP before the next job. Never touch GPU lock.
        (NIGHT/"STOP").write_text("Home integrated continuation held: "+reason,encoding="utf-8")
        raise SystemExit(2)

def promote(arm):
    # Reuse existing exact-config, round-trip, score/fidelity and GPU-lock adapter.
    sys.path.insert(0,str(ROOT/OLD))
    import refine
    refine.NIGHT=NIGHT
    refine.OUT=NIGHT/"integrated_refine"
    sys.argv=[str(Path(__file__)),arm]
    refine.main()

def readout():
    sys.path.insert(0,str(ROOT/OLD))
    import readout as r
    rows=read_summary()
    lines=["# Integrated Home continuation readout","Stored-grid screening diagnostics; not W1 or installed product rankings.","",
           "| Arm | Rows | RMS trend | Design | W x H x D | H | V | V900 / H8k | Min Re z | Status |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for k,v in rows.items():
        if k.startswith(("ig_baseline_","ig_pair_","ig_audio_")) or k in ("cma_a","cma_b","cma_finish"):
            p=Path(v.get("run_dir") or "")
            if (p/"search.ndjson").is_file(): lines.append(r.trace(k,p))
            else: lines.append(f"| {k} | no recorded run |")
    lines += ["","## Fixed-pose controls (not WP7a placement)","| Case | Spacing mm | Levels dB | H / V mismatch dB | V slope mismatch | Dip |","|---|---|---|---|---|---|"]
    for p in sorted(r.STUDY.glob("HOME-[AB]__*")):
        lines.append(r.crossover(p))
    (HERE/"READOUT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")

if __name__=="__main__":
    os.chdir(ROOT)
    action=sys.argv[1]
    if action=="stage": stage("--audio-ok" in sys.argv[2:])
    elif action=="activate": activate()
    elif action=="gate": gate(sys.argv[2],int(sys.argv[3]),sys.argv[4:])
    elif action=="promote": promote(sys.argv[2])
    elif action=="readout": readout()
    else: raise SystemExit("unknown action")
