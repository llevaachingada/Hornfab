"""Backfill a single archived single-source CUDA solve without remeshing or rescoring.

Default CLI is preflight only. --execute requires an exclusive GPU lock.
Existing dataset records and original response files are never rewritten.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import numpy as np

from hornlab_search.config import load_config, mesh_spec, solve_spec
from hornlab_search.gui.data import _resolve_run, read_ndjson
from hornlab_search.types import MeshResult
from hornlab_search.search.evaluate import collect_lib_shas
from hornlab_search.solve.traces import package_traces


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def preflight(root, runs, run_id, design):
    if not re.fullmatch(r"[0-9a-f]{12}",design):
        raise ValueError("Invalid design hash")
    run=_resolve_run(Path(runs).resolve(),run_id)
    d=(run/"designs"/design).resolve()
    if d.parent != (run/"designs").resolve():
        raise ValueError("Design path escapes run")
    status=json.loads((d/"status.json").read_text(encoding="utf-8"))
    if not status.get("ok"):
        raise ValueError("Original design was not successfully solved")
    key=status["key"]
    rows=[r for r in read_ndjson(run/"search.ndjson") if r.get("ok")
          and r.get("design_hash")==design and r.get("key")==key]
    if not rows:
        raise ValueError("Original evaluation identity not found")
    row=rows[-1]
    cfg=load_config(run/"config.yaml")
    mode=status["mode"]
    spec=solve_spec(mode,cfg)
    if spec.backend!="beat_cuda" or spec.extra.get("mesh_policy") or spec.extra.get("source_tags"):
        raise ValueError("Backfill currently supports single-mesh, single-source CUDA solves only")
    from hornlab_search.search.evaluate import meh_block_of, mounting_of
    if meh_block_of(cfg) is not None or mounting_of(cfg):
        raise ValueError("MEH or mounted design requires a dedicated replay contract")
    if key!=f"{design}-{mesh_spec(mode,cfg).hash()}-{spec.hash()}":
        raise ValueError("Saved mesh/solve spec identity differs; refusing replay")
    source=json.loads((run/"run.json").read_text(encoding="utf-8")).get("lib_shas") or {}
    current=collect_lib_shas()
    for k in ("hornlab_beat_bem","hornlab_mesher"):
        if not source.get(k) or source[k]=="unknown" or source[k]!=current.get(k):
            raise ValueError("Original pinned library differs: "+k)
    meshpath=d/"mesh.msh"
    response=d/"response.npz"
    with np.load(response,allow_pickle=False) as z:
        meta=json.loads(str(z["meta"]))
        if not np.array_equal(z["freqs_hz"],spec.freqs_hz) or meta.get("mesh_policy"):
            raise ValueError("Original frequency or mesh policy mismatch")
        if meta.get("source_motion","normal")!="normal" or meta.get("mesh_scale")!=1.0:
            raise ValueError("Unsupported original source or mesh scale")
        if meta.get("symmetry_plane")!=row.get("symmetry_plane") or str(meta.get("quadrants"))!=str(row.get("quadrants")):
            raise ValueError("Symmetry metadata mismatch")
        original={k:z[k].copy() for k in ("p_h","p_v","freqs_hz","h_angles_deg","v_angles_deg")}
    for k in ("p_h","p_v"):
        if not np.iscomplexobj(original[k]) or not np.isfinite(original[k]).all():
            raise ValueError("Missing original complex observations")
    mesh=MeshResult(path=str(meshpath),n_triangles=int(row["n_triangles"]),n_dof=int(row["n_dof"]),
        quadrants=str(row["quadrants"]),symmetry_plane=row["symmetry_plane"],
        res_mm=row["res_mm"],bbox_m=tuple(row["bbox_m"]),seconds=0.)
    identity=dict(run_id=run_id,design=design,key=key,mesh_sha256=sha(meshpath),
                  response_sha256=sha(response),config_sha256=sha(run/"config.yaml"),
                  original_lib_shas=source,replay_lib_shas=current)
    return run,cfg,spec,mesh,original,identity


def compare_response(original, response):
    for k in ("freqs_hz","h_angles_deg","v_angles_deg"):
        if not np.array_equal(original[k],getattr(response,k)):
            raise ValueError("Observation grid mismatch: "+k)
    errors={}
    for k in ("p_h","p_v"):
        a=original[k];b=np.asarray(getattr(response,k))
        if a.shape!=b.shape or not np.isfinite(b).all():
            raise ValueError("Invalid replay observations")
        peak=np.max(np.abs(a),axis=1,keepdims=True)
        if np.any(peak<=0):
            raise ValueError("Original pressure is zero")
        err=float(np.max(np.abs(a-b)/peak))
        valid=np.abs(a)>peak*1e-3
        with np.errstate(divide="ignore",invalid="ignore"):
            db=float(np.max(np.abs(20*np.log10(np.abs(b[valid])/np.abs(a[valid])))))
        if not np.isfinite(db) or err>.01 or db>.1:
            raise ValueError(f"Replay parity failed: {k} complex={err:g}, dB={db:g}")
        errors[k]={"max_relative_complex_error":err,"max_db_error_above_minus60dB":db}
    return errors


def publish(root, mesh, spec, raw, identity, errors):
    # Reuse the dataset's NPZ contract without reopening/recovering the active dataset index.
    from hornlab_search.dataset.store import _write_npz_atomic, _check_arrays
    t=package_traces(mesh,spec,raw)
    for k in ("pressure","neumann"):
        if not np.isfinite(t[k]).all():
            raise ValueError("Nonfinite traces")
    if sha(mesh.path)!=identity["mesh_sha256"] or sha(Path(mesh.path).with_name("response.npz"))!=identity["response_sha256"]:
        raise ValueError("Original files changed during replay")
    if t["symmetry_plane"] is None:
        t["symmetry_plane"]="None"
    t["backfill_provenance"]=json.dumps(dict(identity,observation_parity=errors),sort_keys=True)
    t=_check_arrays(t,None,"field_backfill")
    directory=Path(root)/"dataset"/"traces"
    directory.mkdir(parents=True,exist_ok=True)
    h=identity["design"]
    i=0
    while (directory/(h+("-"+str(i) if i else "")+".npz")).exists():
        i+=1
    path=directory/(h+("-"+str(i) if i else "")+".npz")
    _write_npz_atomic(path,t)
    return path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[2])
    p.add_argument("--runs",type=Path)
    p.add_argument("--run",required=True)
    p.add_argument("--design",required=True)
    p.add_argument("--execute",action="store_true")
    a=p.parse_args()
    root=a.root.resolve();runs=(a.runs or root/"runs").resolve()
    run,cfg,spec,mesh,original,identity=preflight(root,runs,a.run,a.design)
    print(json.dumps(dict(identity,frequencies=len(spec.freqs_hz),backend=spec.backend),indent=2),flush=True)
    if not a.execute:
        print("PREFLIGHT PASS; no solve or writes",flush=True)
        return 0
    from hornlab_search.search.gpulock import gpu_lock, GpuBusyError
    from hornlab_search.cli import _backend
    from hornlab_search.solve import worker
    try:
        # Never inherit campaign reentrancy into an independent interactive job.
        os.environ.pop("HORNLAB_GPU_LOCK_OWNER",None)
        with gpu_lock("field backfill "+a.run+" "+a.design,runs_root=runs,policy="refuse"):
            run,cfg,spec,mesh,original,identity=preflight(root,runs,a.run,a.design)
            from hornlab_search.gui.field_bridge import catalog
            existing=[r for r in catalog(root,runs,a.design)["traces"] if r.get("run_id")==a.run and r.get("availability")=="mesh and response present"]
            if existing:
                raise ValueError("An archive already exists for this run/design; open it rather than duplicate it")
            worker.install_handlers()
            backend=_backend(cfg)
            outcome,raw=backend.solve_traced(mesh,spec)
            if not outcome.ok or raw is None or outcome.response is None:
                raise ValueError("Traced replay failed: "+str(outcome.message))
            errors=compare_response(original,outcome.response)
            path=publish(root,mesh,spec,raw,identity,errors)
            print("TRACE ARCHIVE",path, "PARITY",errors,flush=True)
    except GpuBusyError as e:
        print(str(e),file=sys.stderr)
        return 3
    return 0


if __name__=="__main__":
    sys.exit(main())
