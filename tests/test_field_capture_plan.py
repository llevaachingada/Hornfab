import json
import pytest
from hornlab_search.gui import field_capture_plan as p

H1="111111111111"
H2="222222222222"
H3="333333333333"
H4="444444444444"

def row(h,j,ok=True):
    return {"design_hash":h,"objective":j,"ok":ok}

def make_run(runs,name,rows,mode="screen",status="finished"):
    d=runs/name
    d.mkdir(parents=True)
    (d/"run.json").write_text(json.dumps({"status":status,"finished_utc":"2026-11-29T00:00:00Z","mode":mode}))
    (d/"search.ndjson").write_text("".join(json.dumps(r)+"\n" for r in rows))

def test_rank_unique_and_valid():
    rows=[row(H1,2),row(H1,1),row(H2,3),row(H3,4),row(H4,-1,False),row(H4,float("nan"))]
    assert [r["design_hash"] for r in p.ranked(rows,3)]==[H1,H2,H3]

def test_completed_policy_and_requested_dedup(tmp_path):
    runs=tmp_path/"runs"
    rows=[row(H1,1),row(H2,2),row(H3,3),row(H4,4)]
    make_run(runs,"run-a",rows)
    make_run(runs,"run-b",rows,mode="verify")
    make_run(runs,"run-c",rows,status="running")
    targets=p.candidates(tmp_path,runs,requested=[("run-a",H1)],selected_runs=["run-a","run-b","run-c"],favorites=False)
    assert len(targets)==7
    assert targets[0]["reasons"]==["owner requested","completed run top 3"]
    assert not any(t["run"]=="run-c" for t in targets)
    assert sum(t["run"]=="run-b" for t in targets)==4

def test_archive_must_match_run(monkeypatch,tmp_path):
    monkeypatch.setattr(p,"catalog",lambda *a:{"traces":[{"run_id":"other","availability":"mesh and response present","id":"archive"}]})
    monkeypatch.setattr(p,"preflight",lambda *a: (_ for _ in ()).throw(ValueError("unsupported")))
    result=p.plan(tmp_path,tmp_path,[{"run":"run-a","design":H1,"reasons":[]}])
    assert result[0]["status"]=="blocked" and result[0]["reason"]=="unsupported"

def test_existing_exact_archive(monkeypatch,tmp_path):
    monkeypatch.setattr(p,"catalog",lambda *a:{"traces":[{"run_id":"run-a","availability":"mesh and response present","id":"archive"}]})
    result=p.plan(tmp_path,tmp_path,[{"run":"run-a","design":H1,"reasons":[]}])
    assert result[0]["archives"]==["archive"]
