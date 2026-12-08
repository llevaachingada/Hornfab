"""DN recorded-recipe navigation; no geometry equivalence assumed."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from hornlab_search.design_intelligence import neighborhoods as N
from hornlab_search.design_intelligence import contracts as C
from hornlab_search.explorer import query as Q


def fixture(root):
    rows=[]
    for i in range(6):
        h="a"*12 if i<5 else "b"*12
        key=f"runs/r{i}/designs/{h}"
        row={"key":key,"run":f"runs/r{i}","design_hash":h,"family":"OSSE",
             "tier":"verify" if i==1 else "screen","method":"search_cma",
             "physical_id":f"physical{i}","response_digest":f"response{i}",
             "metrics_sha256":f"metrics{i}","dims_mm":[300,200,150],
             "physical_id_conflict":i==3,"exclusion":None,"grid":"grid",
             "features":{"conv_key":"conv","distance_m":2.0,"source_motion":"normal"}}
        p=root/key
        p.mkdir(parents=True)
        if i!=4:
            (p/"design.json").write_text(json.dumps({"design_hash":h,"family":"OSSE",
                   "params":{"a":2 if i==2 else 1}}),encoding="utf-8")
        rows.append(row)
    return SimpleNamespace(generation="gen",meta={"content_identity":"snap"},obs=rows)


@pytest.fixture
def fake_rank(tmp_path,monkeypatch):
    snap=fixture(tmp_path)
    def run_query(s,params,*,_rank_consumer=None):
        order=list(range(len(s.obs)))
        if params.get("sort")=="other":
            order.reverse()
        if params.get("w_max")=="200":
            order=[]
        q={"sort":params.get("sort","native_j"),"w_max":params.get("w_max"),
           "page":0,"page_size":1}
        _rank_consumer(q,order,[float(x) for x in range(len(s.obs))])
        return {"counts":{"ranked":len(order),"unranked_missing_sort_value":2},
                "content_identity":"snap","query_hash":"q","ranking":{"label":"test"}}
    monkeypatch.setattr(Q,"run_query",run_query)
    return snap


def test_exact_record_only_and_contexts(tmp_path,fake_rank):
    d=N.neighborhoods(tmp_path,fake_rank,{"gen":"gen"})
    assert d["counts"]=={"ranked":6,"cards":5,"multi_recipe_cards":1,
                        "additional_member_rows":1,"singleton_cards":4,"unranked":2}
    assert d["record_checks"]=={"verified records":3,"conflicting or unmeasured observation":1,
                               "missing or invalid archived record":1}
    group=d["rows"][0]
    assert group["representative"]["rank"]==0
    assert group["count"]==2 and group["n_recorded_contexts"]==2
    assert group["tiers"]=={"screen":1,"verify":1}
    m=N.neighborhoods(tmp_path,fake_rank,{"gen":"gen","group":group["group_id"],
                                         "grouping_hash":d["grouping_hash"]},members=True)
    assert [r["rank"] for r in m["rows"]]==[0,1]
    assert m["rows"][0]["context"]["physical_id"]!=m["rows"][1]["context"]["physical_id"]
    assert sum(c["count"] for c in d["rows"])==6


def test_filter_view_and_rerank_do_not_lose_rows(tmp_path,fake_rank):
    base={"gen":"gen"}
    a=N.neighborhoods(tmp_path,fake_rank,base)
    b=N.neighborhoods(tmp_path,fake_rank,{**base,"group_filter":"repeated"})
    assert b["grouping_hash"]==a["grouping_hash"] and len(b["rows"])==1
    c=N.neighborhoods(tmp_path,fake_rank,{**base,"sort":"other","group_filter":"repeated"})
    assert c["rows"][0]["representative"]["key"]==fake_rank.obs[1]["key"]
    assert c["grouping_hash"]!=a["grouping_hash"]
    assert N.neighborhoods(tmp_path,fake_rank,{**base,"w_max":"200"})["counts"]["cards"]==0
    with pytest.raises(C.DIError):
        N.neighborhoods(tmp_path,fake_rank,{**base,"sort":"other","group":a["rows"][0]["group_id"],
                                           "grouping_hash":a["grouping_hash"]},members=True)


def test_record_changed_stale_and_bounded_read(tmp_path,fake_rank,monkeypatch):
    base={"gen":"gen"}
    d=N.neighborhoods(tmp_path,fake_rank,base)
    group=d["rows"][0]
    p=tmp_path/fake_rank.obs[1]["key"]/"design.json"
    p.write_text(p.read_text()+"\n",encoding="utf-8")
    with pytest.raises(C.DIError):
        N.neighborhoods(tmp_path,fake_rank,{**base,"group":group["group_id"],
                                           "grouping_hash":d["grouping_hash"]},members=True)
    monkeypatch.setattr(N,"MAX_ARTIFACTS",4)
    b=N.neighborhoods(tmp_path,fake_rank,base)
    assert b["counts"]["cards"]==6 and b["record_checks"]=={"candidate rows beyond read cap":5}


def test_refusals_and_source_bytes_preserved(tmp_path,fake_rank):
    before={str(p):p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    for p in ({"gen":"wrong"},{"grouping":"balanced"},{"show":"unknown"},{"group_page":"-1"},
              {"group_filter":"random"},{"gen":["gen","gen"]}):
        with pytest.raises(C.DIError):
            N.neighborhoods(tmp_path,fake_rank,{"gen":"gen",**p})
    N.neighborhoods(tmp_path,fake_rank,{"gen":"gen"})
    assert before=={str(p):p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


def test_record_refuses_redirected_occurrence(tmp_path, fake_rank, monkeypatch):
    selected=fake_rank.obs[0]
    other=fake_rank.obs[1]
    # Same recorded design hash and bytes, but a different occurrence.
    source=(tmp_path/selected["key"]/"design.json").resolve()
    target=(tmp_path/other["key"]/"design.json").resolve()
    assert source.read_bytes()==target.read_bytes()
    original=Path.resolve
    def redirected(self,*args,**kwargs):
        if self==source:
            return target
        return original(self,*args,**kwargs)
    monkeypatch.setattr(Path,"resolve",redirected)
    assert N._record(tmp_path,selected)==(None,"invalid archived record path")
    assert N._record(tmp_path,other)[0] is not None
    cards=N.neighborhoods(tmp_path,fake_rank,{"gen":"gen"})
    assert cards["counts"]["multi_recipe_cards"]==0
    assert cards["counts"]["cards"]==6


def test_record_requires_matching_run_and_key(tmp_path,fake_rank):
    row=fake_rank.obs[0]
    assert N._record(tmp_path,row)[0] is not None
    wrong={**row,"run":fake_rank.obs[1]["run"]}
    assert N._record(tmp_path,wrong)==(None,"invalid archived record path")
