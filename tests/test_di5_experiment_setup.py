"""DI5 publication tests. No jobs, no mesh, no real examples modified."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import threading
import pytest

from hornlab_search.explorer import experiment_setup as E
from hornlab_search.design_intelligence import contracts as C


def draft(prefix="test__exp_0123456789ab"):
    arms = []
    for i, role in enumerate(("same_route_control","treatment"),1):
        arms.append({"index":i,"role":role,"name":f"{prefix}__{role}{i}",
                     "design_hash":f"hash{i}","params_change":{} if i==1 else {"knob":2},
                     "yaml":f"name: {role}\n", "brief_yaml":"name: brief\n"})
    plan_digest="0"*64
    return {"prefix":prefix,"parent":{"key":"runs/test/designs/hash1","design_hash":"hash1","generation":"gen"},
            "plan_digest":plan_digest,"operator":{"id":"knob:test","version":"op-v1"},
            "arms":arms,"approval_digest":E._approval(plan_digest,arms),"ready_to_save":True}


def side(root,d):
    return json.loads((root/"examples/explorer"/(d["arms"][0]["name"]+".explorer.json")).read_text())


def test_approval_binds_order_and_both_byte_streams():
    d=draft(); a=d["arms"]
    assert E._approval(d["plan_digest"],a[::-1])!=d["approval_digest"]
    for key in ("yaml","brief_yaml"):
        changed=[{**a[0],key:a[0][key]+" "},a[1]]
        assert E._approval(d["plan_digest"],changed)!=d["approval_digest"]


def test_same_plan_simultaneous_publication(tmp_path):
    d=draft(); gate=threading.Barrier(2)
    def worker():
        gate.wait()
        try: return E._publish(tmp_path,d)
        except FileExistsError: return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(worker) for _ in range(2)]
        result=[x.result() for x in futures]
    assert sum(x is not None for x in result)==1
    assert E.inspect_set(tmp_path,side(tmp_path,d))=="complete"
    assert len(list((tmp_path/"examples/explorer").iterdir()))==7


def test_adjacent_plans_can_publish(tmp_path):
    ds=[draft("alpha__exp_0123456789ab"),draft("beta__exp_0123456789ab")]
    with ThreadPoolExecutor(max_workers=2) as pool:
        result=list(pool.map(lambda d:E._publish(tmp_path,d),ds))
    assert len(result)==2
    assert all(E.inspect_set(tmp_path,side(tmp_path,d))=="complete" for d in ds)


def test_write_failure_rolls_back_only_own_files(tmp_path,monkeypatch):
    out=tmp_path/"examples/explorer";out.mkdir(parents=True)
    foreign=out/"foreign.yaml";foreign.write_bytes(b"keep")
    orig=os.link; n=0
    def fail(src,dst):
        nonlocal n
        n+=1
        if n==3: raise OSError("injected publication failure")
        return orig(src,dst)
    monkeypatch.setattr(E.os,"link",fail)
    with pytest.raises(OSError,match="injected"):
        E._publish(tmp_path,draft())
    assert list(out.iterdir())==[foreign] and foreign.read_bytes()==b"keep"


def test_incomplete_set_and_tampering_are_reported(tmp_path):
    d=draft(); out=tmp_path/"examples/explorer";out.mkdir(parents=True)
    files,manifest,body=E._bundle(d)
    # Reproduce durable on-disk state after process death between sidecar and manifest.
    first=next(iter(files));(out/first).write_bytes(files[first])
    assert E.inspect_set(tmp_path,side(tmp_path,d))=="incomplete"
    with pytest.raises(FileExistsError):
        E._publish(tmp_path,d)
    assert (out/first).read_bytes()==files[first]
    other=draft("other__exp_0123456789ab"); E._publish(tmp_path,other)
    meta=side(tmp_path,other)
    (tmp_path/meta["config"]).write_bytes(b"modified")
    assert E.inspect_set(tmp_path,meta)=="incomplete"


def test_path_traversal_refused(tmp_path):
    d=draft();d["arms"][0]["name"]="../escape"
    with pytest.raises(C.DIError,match="path_outside_root"):
        E._publish(tmp_path,d)
    assert not (tmp_path/"examples/escape.yaml").exists()


def test_save_revalidates_approval_and_route(tmp_path,monkeypatch):
    d=draft()
    monkeypatch.setattr(E,"build_experiment",lambda *args:d)
    with pytest.raises(C.DIError,match="stale_plan"):
        E.save_experiment(tmp_path,None,"key",{},"wrong")
    d["ready_to_save"]=False
    with pytest.raises(C.DIError,match="unsupported_route"):
        E.save_experiment(tmp_path,None,"key",{},d["approval_digest"])
    assert not (tmp_path/"examples").exists()

def test_process_death_before_manifest_is_discoverable(tmp_path):
    import subprocess
    import sys
    from pathlib import Path
    payload=tmp_path/"payload.json"
    d=draft()
    payload.write_text(json.dumps(d),encoding="utf-8")
    code="""
import json, os, sys
from pathlib import Path
from hornlab_search.explorer import experiment_setup as E
payload=Path(sys.argv[1])
d=json.loads(payload.read_text())
original=os.link
def exit_after_first(src,dst):
    original(src,dst)
    os._exit(73)
E.os.link=exit_after_first
E._publish(payload.parent,d)
"""
    result=subprocess.run([sys.executable,"-c",code,str(payload)],capture_output=True,timeout=30)
    assert result.returncode==73, result.stderr.decode(errors="replace")
    inv=E.recovery_inventory(tmp_path)
    assert len(inv["sets"])==1 and inv["sets"][0]["status"]=="incomplete"
    assert len(inv["staging"])==1
    with pytest.raises(FileExistsError):
        E._publish(tmp_path,d)
    assert E.recovery_inventory(tmp_path)==inv


def test_recovery_inventory_complete_and_missing_sidecar(tmp_path):
    d=draft(); E._publish(tmp_path,d)
    inventory=E.recovery_inventory(tmp_path)
    assert inventory["sets"][0]["status"]=="complete"
    assert inventory["staging"]==[]
    path=tmp_path/"examples/explorer"/(d["arms"][1]["name"]+".explorer.json")
    path.unlink()
    assert E.recovery_inventory(tmp_path)["sets"][0]["status"]=="incomplete"

def _bound_fixture(tmp_path):
    from types import SimpleNamespace
    import yaml
    from hornlab_search.search.rundir import config_sha
    source=Path(__file__).parent/"data/di/contract_examples/plan.json"
    plan=json.loads(source.read_text(encoding="utf-8"))
    plan["arms"]=[a for a in plan["arms"] if a["role"]!="remesh_noise"]
    plan=C.make_plan(plan)
    parent=plan["parent"]
    arms=[]
    raws={}
    prefix="bound__exp_"+plan["plan_digest"][:12]
    for i,a in enumerate(plan["arms"]):
        if a["role"]=="baseline_stored":
            continue
        name=f'{prefix}__{a["role"]}{i}'
        raw={"name":name,"family":"OSSE","seed_params":{"a":i}}
        raws[i]=raw
        arms.append({"index":i,"role":a["role"],"name":name,
                     "design_hash":parent["design_hash"] if i==1 else f"child{i}",
                     "params_change":a.get("params_change",{}),"yaml":yaml.safe_dump(raw),
                     "brief_yaml":"name: test\n","resolved_config_digest":E._sha(C.canon(raw))})
    draft={"prefix":prefix,"parent":parent,"plan":plan,"plan_digest":plan["plan_digest"],
           "operator":plan["operator"],"arms":arms,"approval_digest":E._approval(plan["plan_digest"],arms),
           "ready_to_save":True}
    E._publish(tmp_path,draft)
    a=arms[1]
    cfg=tmp_path/"examples/explorer"/(a["name"]+".yaml")
    side=json.loads(cfg.with_suffix(".explorer.json").read_text())
    run="runs/child_trial"
    row={"key":run+"/designs/"+a["design_hash"],"run":run,"design_hash":a["design_hash"],
         "family":"OSSE","tier":"screen","physical_id":"childphysical","metrics_sha256":"childmetrics"}
    run_record={"config_path":side["config"],"config":raws[a["index"]],
                "config_sha":config_sha(raws[a["index"]]),"status":"finished","mode":"screen",
                "seed":{"design_hash":row["design_hash"]}}
    (tmp_path/run).mkdir(parents=True)
    (tmp_path/run/"run.json").write_text(json.dumps(run_record),encoding="utf-8")
    obs=[parent,row]
    snap=SimpleNamespace(generation="next-generation",obs=obs,by_key={o["key"]:i for i,o in enumerate(obs)})
    return snap,row,cfg,side,run_record,draft


def test_v2_exact_run_binding_is_provenance_only(tmp_path):
    from hornlab_search.design_intelligence import lineage as L
    from hornlab_search.explorer import launchpad
    from types import SimpleNamespace
    snap,row,cfg,meta,rj,d=_bound_fixture(tmp_path)
    bound=E.bind_observed_arm(tmp_path,snap,row,cfg,meta,rj)
    assert bound["status"]=="bound_unreviewed"
    edges=[e for e in L.edges(snap,tmp_path) if e["relationship"]=="controlled_arm"]
    assert len(edges)==1
    e=edges[0]
    assert e["src"]==row["key"] and e["dst"]==meta["parent_key"]
    assert e["provenance_only"] is True and e["review"]=="unreviewed"
    assert e["link_basis"]=="planned_parent_not_matched_control" and all(x=="unknown" for x in e["compat"].values())
    lp=launchpad.lineage(tmp_path,snap,row["key"])
    assert lp["observed_arm"]["status"]=="bound_unreviewed"
    history=L.history(snap,tmp_path,{"key":row["key"]},SimpleNamespace(edges=edges,manifest={"generation":snap.generation}))
    assert history["experiments"][0]["provenance_only"] is True


def test_v2_path_only_or_changed_run_is_not_bound(tmp_path):
    from hornlab_search.search.rundir import config_sha
    from hornlab_search.design_intelligence import lineage as L
    from copy import deepcopy
    snap,row,cfg,meta,rj,d=_bound_fixture(tmp_path)
    bad=deepcopy(rj);bad["config"]["seed_params"]["a"]=123
    bad["config_sha"]=config_sha(bad["config"])
    assert E.bind_observed_arm(tmp_path,snap,row,cfg,meta,bad)["status"]=="unbound"
    (tmp_path/row["run"]/"run.json").write_text(json.dumps(bad),encoding="utf-8")
    assert not [e for e in L.edges(snap,tmp_path) if e["relationship"]=="controlled_arm"]
    assert E.bind_observed_arm(tmp_path,snap,{**row,"design_hash":"other"},cfg,meta,rj)["status"]=="unbound"
    assert E.bind_observed_arm(tmp_path,snap,row,cfg,meta,{**rj,"status":"running"})["status"]=="unbound"
    snap.obs[0]["metrics_sha256"]="changed"
    assert E.bind_observed_arm(tmp_path,snap,row,cfg,meta,rj)["status"]=="unbound"


def test_v2_frozen_plan_and_approval_must_match(tmp_path):
    snap,row,cfg,meta,rj,d=_bound_fixture(tmp_path)
    path=tmp_path/"examples/explorer"/meta["manifest"]
    m=json.loads(path.read_text())
    m["approval_digest"]="bad"
    path.write_text(json.dumps(m),encoding="utf-8")
    assert E.inspect_set(tmp_path,meta)=="incomplete"
    assert E.bind_observed_arm(tmp_path,snap,row,cfg,meta,rj)["status"]=="incomplete"


def test_recovery_handles_nonobject_json_and_bad_manifest_files(tmp_path):
    d=draft()
    E._publish(tmp_path,d)
    out=tmp_path/"examples/explorer"
    first=out/(d["arms"][0]["name"]+".explorer.json")
    meta=side(tmp_path,d)
    manifest=out/meta["manifest"]
    for value in ([], None, {"schema":"horn_explorer_experiment_v1",
                            "plan_digest":d["plan_digest"],"files":["not-a-mapping"]}):
        manifest.write_text(json.dumps(value),encoding="utf-8")
        assert E.inspect_set(tmp_path,meta)=="incomplete"
        assert all(x["status"]=="incomplete" for x in E.recovery_inventory(tmp_path)["sets"])
    first.write_text("[]",encoding="utf-8")
    inventory=E.recovery_inventory(tmp_path)
    assert all(x["status"]=="incomplete" for x in inventory["sets"])
    assert any(first.name in x["sidecars"] for x in inventory["sets"])


def test_v2_manifest_rejects_extra_file_and_changed_operator(tmp_path):
    snap,row,cfg,meta,rj,d=_bound_fixture(tmp_path)
    out=tmp_path/"examples/explorer"
    manifest=out/meta["manifest"]
    original=json.loads(manifest.read_text(encoding="utf-8"))
    extra=out/"extra.yaml"
    extra.write_bytes(b"extra")
    changed={**original,"files":{**original["files"],extra.name:E._sha(extra.read_bytes())}}
    manifest.write_text(json.dumps(changed),encoding="utf-8")
    assert E.inspect_set(tmp_path,meta)=="incomplete"
    sidefile=cfg.with_suffix(".explorer.json")
    altered={**meta,"operator":{**meta["operator"],"id":"knob:wrong"}}
    sidefile.write_bytes(E._json(altered))
    changed={**original,"files":{**original["files"],sidefile.name:E._sha(sidefile.read_bytes())}}
    manifest.write_text(json.dumps(changed),encoding="utf-8")
    assert E.inspect_set(tmp_path,altered)=="incomplete"
    assert E.bind_observed_arm(tmp_path,snap,row,cfg,altered,rj)["status"]=="incomplete"


def test_checked_preview_binds_declared_arm_and_unique_identity():
    control={"role":"same_route_control","expected_design_hash":"parent"}
    treatment={"role":"treatment","params_change":{"L_mm":25.0},"design_hash":"unknown_until_DI4"}
    preview=lambda h, change: {"child":{"design_hash":h,"params_change":change}}
    seen=set()
    E._check_preview_identity(control,preview("parent",{"L_mm":24.0}),"parent",seen)
    E._check_preview_identity(treatment,preview("child",{"L_mm":25.0}),"parent",seen)
    assert seen=={"parent","child"}
    with pytest.raises(C.DIError,match="same design identity"):
        E._check_preview_identity(treatment,preview("child",{"L_mm":25.0}),"parent",seen)
    with pytest.raises(C.DIError,match="declared treatment"):
        E._check_preview_identity(treatment,preview("another",{"L_mm":26.0}),"parent",seen)
    with pytest.raises(C.DIError,match="declared identity"):
        E._check_preview_identity({**treatment,"design_hash":"claimed"},preview("another",{"L_mm":25.0}),"parent",seen)
    with pytest.raises(C.DIError,match="declared parent"):
        E._check_preview_identity({**control,"expected_design_hash":"wrong"},preview("parent",{}),"parent",set())
    with pytest.raises(C.DIError,match="not a changed child"):
        E._check_preview_identity(treatment,preview("parent",{"L_mm":25.0}),"parent",set())


def test_publication_canonicalizes_root_without_relaxing_containment(tmp_path):
    (tmp_path / "existing").mkdir()
    alias = tmp_path / "existing" / ".."
    d = draft()
    result = E._publish(alias, d)
    assert result["manifest"].startswith("examples/explorer/")
    assert E.inspect_set(tmp_path, side(tmp_path, d)) == "complete"
    with pytest.raises(C.DIError, match="path_outside_root"):
        E._within(alias, Path("..") / "outside")
    with pytest.raises(C.DIError, match="path_outside_root"):
        E._within(alias, Path("."))


def test_containment_accepts_equivalent_windows_path_spelling(tmp_path, monkeypatch):
    root = tmp_path.resolve(strict=True)
    subdir = Path("examples/explorer")
    destination = root / subdir
    outside = root.parent / "outside"
    resolve = Path.resolve

    def windows_spelling(path):
        plain = str(path)
        if os.name != "nt":
            return path
        if plain.startswith("\\\\"):
            return Path("\\\\?\\UNC\\" + plain[2:])
        return Path("\\\\?\\" + plain)

    resolved_destination = windows_spelling(destination)

    def resolve_during_creation(path, *, strict=False):
        if path == destination:
            return resolved_destination
        return resolve(path, strict=strict)

    monkeypatch.setattr(Path, "resolve", resolve_during_creation)
    assert E._within(root, subdir) == destination
    resolved_destination = windows_spelling(outside)
    with pytest.raises(C.DIError, match="path_outside_root"):
        E._within(root, subdir)
