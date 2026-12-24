"""CPU-only launch and score-policy regressions; historical load remains unchanged."""
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from hornlab_search.config import ConfigError
from hornlab_search.search import campaign_size_policy as P
from hornlab_search.search.evaluate import envelope_violation
from hornlab_search.design.size import size_feasibility_record
from hornlab_search.objective.size_penalty import size_penalty_terms

def cfg(**changes):
    envelope = dict(max_mouth_w_mm=600, max_mouth_h_mm=480, max_depth_mm=480,
                    enforce=False, max_utilization=1.3, sanity_max_mm=1200,
                    soft_penalty=dict(P.BASELINE))
    envelope.update(changes)
    if envelope["enforce"]:
        envelope.pop("max_utilization", None)
        envelope.pop("soft_penalty", None)
    return SimpleNamespace(brief={"name": "same-name", "envelope": envelope}, objective_version=11,
                           raw={})

def test_size5_baseline_and_drift():
    baseline = P.require_new_campaign(cfg())
    assert baseline["envelope"]["candidate_limits_mm"] == pytest.approx((780,624,624))
    for alternative in (cfg(max_utilization=1.1), cfg(enforce=True),
                        cfg(soft_penalty=None), cfg(soft_penalty={"weight":2,"tolerance":.05})):
        with pytest.raises(ConfigError, match="new v11"):
            P.require_new_campaign(alternative)
        assert P.require_new_campaign(alternative, exception="owner-approved control")["admission_id"] != baseline["admission_id"]
    assert P.describe(cfg())["admission_id"] == baseline["admission_id"]

def test_nonbaseline_exception_is_not_optimizer_waiver():
    for optimizer in ("metric_composite_v1","pareto"):
        with pytest.raises(ConfigError, match="no validated"):
            P.require_new_campaign(cfg(), optimizer=optimizer, exception="experimental")
    P.require_new_campaign(cfg(), optimizer="scalar")

def test_legacy_and_resume_semantics(monkeypatch,tmp_path):
    old = cfg(enforce=True)
    old.objective_version = 10
    P.require_new_campaign(old)
    monkeypatch.setattr(P,"load_config",lambda path:cfg())
    P.require_resume_policy(cfg(),tmp_path)
    with pytest.raises(ConfigError,match="changed size"):
        P.require_resume_policy(cfg(soft_penalty={"weight":2,"tolerance":.05}),tmp_path)

@pytest.mark.parametrize("u,cost",[(.95,0),(1.0,0),(1.05,1),(1.1,4),(1.2,16),(1.3,36)])
def test_measured_candidate_admission_and_cost(u,cost):
    from hornlab_search.config import envelope_policy
    b=cfg().brief
    m=SimpleNamespace(bbox_m=(0,0,0,0.3*u,.20,.20),symmetry_plane="yz+xz",n_dof=100)
    assert not envelope_violation(m,b)
    rec=size_feasibility_record(m,envelope_policy(b),design_hash="d",mesh_hash="m",mounted=False)
    assert size_penalty_terms(rec,P.BASELINE)["size_penalty"] == pytest.approx(cost)
    assert rec["candidate_fit"] == "inside"

def test_actual_ceiling_refusal():
    m=SimpleNamespace(bbox_m=(0,0,0,.4,.20,.20),symmetry_plane="yz+xz",n_dof=100)
    assert envelope_violation(m,cfg().brief)

def test_night_reads_effective_override_and_refuses_drift(tmp_path,monkeypatch):
    import importlib.util
    import sys
    from hornlab_search import config
    path=Path(__file__).resolve().parents[1]/"tools/run_campaign_night.py"
    spec=importlib.util.spec_from_file_location("size_policy_night_test",path)
    mod=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=mod
    spec.loader.exec_module(mod)
    f=tmp_path/"config.yaml"
    f.write_text("{}",encoding="utf-8")
    override=tmp_path/"brief.yaml"
    override.write_text("{}",encoding="utf-8")
    def load(p,**kw):
        assert p==f and kw["brief"]==override
        return cfg(max_utilization=1.1)
    monkeypatch.setattr(config,"load_config",load)
    job=SimpleNamespace(id="fresh",argv=("hornlab-search.exe","search","--config",str(f),"--brief",str(override)))
    with pytest.raises(ConfigError,match="new v11"):
        mod.check_size_admission(job,tmp_path)
    job.argv += ("--size-policy-exception","owner-approved experiment")
    mod.check_size_admission(job,tmp_path)
