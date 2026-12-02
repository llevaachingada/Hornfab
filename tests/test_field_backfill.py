"""Offline trace backfill publication and response parity tests."""
from types import SimpleNamespace
import numpy as np
import pytest
from hornlab_search.gui.field_backfill import compare_response, preflight


def fixture():
    f=np.array([1000.,2000.])
    a=np.array([-90.,0.,90.])
    p=np.array([[.1+1j,2+1j,.3j],[1j,2j,3j]])
    d=dict(freqs_hz=f,h_angles_deg=a,v_angles_deg=a,p_h=p,p_v=p)
    return d,SimpleNamespace(**d)


def test_exact_replay_passes():
    d,r=fixture()
    assert compare_response(d,r)["p_h"]["max_relative_complex_error"]==0


def test_phase_mismatch_refused_even_when_spl_equal():
    d,r=fixture()
    r.p_h=-r.p_h
    with pytest.raises(ValueError,match="parity failed"):
        compare_response(d,r)


def test_frequency_mismatch_refused():
    d,r=fixture()
    r.freqs_hz=r.freqs_hz+1
    with pytest.raises(ValueError,match="grid mismatch"):
        compare_response(d,r)


def test_invalid_design_path_refused(tmp_path):
    with pytest.raises(ValueError,match="Invalid design hash"):
        preflight(tmp_path,tmp_path,"run","../escape")


def test_job_kind_preview_and_gpu_refusal(tmp_path,monkeypatch):
    from hornlab_search.gui.jobs import JobManager,JobError
    import hornlab_search.gui.field_backfill as b
    monkeypatch.setattr(b,"preflight",lambda *a:None)
    j=JobManager(tmp_path,tmp_path/"runs")
    a={"run":"run-a","design":"0123456789ab"}
    p=j.preview("field-backfill",a)
    assert p["gpu"] and p["entry"].endswith("field_backfill.py")
    assert "--execute" in p["argv"]
    monkeypatch.setattr(j,"gpu_busy",lambda:"GPU occupied")
    with pytest.raises(JobError,match="GPU occupied"):
        j.launch("field-backfill",a)
