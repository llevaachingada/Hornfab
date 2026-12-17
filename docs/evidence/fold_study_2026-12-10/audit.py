"""Read-only acoustic replay of the completed 100-arm fold study. No solver/mesher/queue imports.
Run from repo root: .venv/Scripts/python.exe docs/evidence/fold_study_2026-12-10/audit.py
Writes only derived audit.json beside this script; fails closed on missing/invalid inputs.
"""
import os
for var in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
    os.environ[var]="1"
import sys, pathlib, hashlib, json, collections, math
import numpy as np
ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from hornlab_search.metrics import home_measurement as hm
from hornlab_search.metrics.loading import plane_wave_mismatch
D=ROOT/"runs/fold_study_2026-12-10"
HERE=pathlib.Path(__file__).resolve().parent
SUMMARY=ROOT/"runs/nights/home_extension_2026-12-09/summary.jsonl"
def load(p): return json.loads(p.read_text(encoding="utf-8"))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    manifest=load(D/"manifest.json"); old=load(D/"readout.json")
    rows={x["id"]:x for x in map(json.loads,SUMMARY.read_text(encoding="utf-8").splitlines()) if x["id"].startswith("fold_")}
    assert len(manifest["arms"])==len(old["results"])==100 and len(old["pairs"])==45 and not old["missing"]
    out={"status":"provisional_screen_evidence","profile":hm.measurement_profile_id(hm.HOME_POLICY_V1),
         "artifacts":{k:sha(D/k) for k in ("manifest.json","readout.json","study.py","readout.py")},
         "parents":manifest["parents"],"arms":{},"pairs":[]}
    for job,a in manifest["arms"].items():
        receipt=rows[job]; assert receipt["exit_code"]==0 and receipt["valid_rows_window"]==1
        p=pathlib.Path(receipt["run_dir"]); assert p.is_dir()
        b=load(p/"best.json"); run=load(p/"run.json")
        path=p/"designs"/b["design_hash"]/"response.npz"
        cfg=ROOT/a["path"]; assert sha(cfg)==a["sha256"],job
        with np.load(path) as z:
            f=z["freqs_hz"]; dirs=z["balloon_dirs"]; spl=z["spl_balloon_db"]; meta=json.loads(str(z["meta"])); nt,nph=meta["balloon_grid"]
            assert (nt,nph)==(45,91) and len(f)==24 and f[-1]==8000 and np.isfinite(spl).all()
            theta=np.arccos(np.clip(dirs[:,2],-1,1)); phi=np.arctan2(dirs[:,1],dirs[:,0]); w=np.sin(theta)
            target=np.arctan(1/np.sqrt((np.cos(phi)/np.tan(np.deg2rad(40)))**2+(np.sin(phi)/np.tan(np.deg2rad(25)))**2))
            rel=spl-spl[:,:nph].mean(axis=1,keepdims=True)
            v=rel[f>=1600].std(axis=0)
            def rms(mask): return float(np.sqrt(np.sum(w[mask]*v[mask]**2)/np.sum(w[mask])))
            inside=(theta<=target)&(theta>0); edge=(theta>target)&(theta<=target+np.deg2rad(15)); forward=(theta<=np.pi/2)&(theta>0)
            m=hm.measure_home(h_freqs_hz=f,h_angles_deg=z["h_angles_deg"],h_spl_db=z["spl_h_db"],v_freqs_hz=f,v_angles_deg=z["v_angles_deg"],v_spl_db=z["spl_v_db"],policy=hm.HOME_POLICY_V1)
            key=hm.measurement_order_key(m,artifact_id=b["design_hash"])
            band=(f>=800)&(f<=1100); zz=z["z_throat"][band]
            assert np.isfinite(zz).all()
            # Normalized plane-wave input reflectance proxy, not measured driver efficiency.
            reflection=plane_wave_mismatch(zz)**2
            out["arms"][job]={"parent":a["parent"],"arm":a["arm"],"staged_config_sha256":a["sha256"],"design_hash":b["design_hash"],"response":path.relative_to(ROOT).as_posix(),"response_sha256":sha(path),"config_sha256":sha(p/"config.yaml"),
                "lib_shas":run.get("lib_shas"),"provenance_sidecar":(p/"provenance.json").exists(),"dof":int(z["n_dof"]),"J_v11":float(b["objective"]),
                "H_mean":m.h.mean.value,"H_rms":m.h.rms.value,"V_mean":m.v.mean.value,"V_rms":m.v.rms.value,"W1_worst_rms":key.worst_plane_rms_deg,"W1_status":m.status,
                "mean_in_owner_windows":75<=m.h.mean.value<=85 and 45<=m.v.mean.value<=55 if m.status==hm.STATUS_VALID else False,
                "inside_rms_db":rms(inside),"edge_rms_db":rms(edge),"forward_rms_db":rms(forward),"min_ReZ_800_1100":float(zz.real.min()),"max_abs_ImZ_800_1100":float(abs(zz.imag).max()),"mean_plane_reflectance_proxy":float(reflection.mean()),"max_plane_reflectance_proxy":float(reflection.max()),
                "original_diagnostic":old["results"][job]}
    keys=("J_v11","W1_worst_rms","inside_rms_db","edge_rms_db","forward_rms_db","min_ReZ_800_1100","mean_plane_reflectance_proxy")
    for pair in old["pairs"]:
        i,o,n=(out["arms"][pair[k]] for k in ("inward","outward","neutral"))
        out["pairs"].append({k:pair[k] for k in ("inward","outward","neutral")}|{"out_minus_in":{k:o[k]-i[k] for k in keys},"in_minus_neutral":{k:i[k]-n[k] for k in keys},"out_minus_neutral":{k:o[k]-n[k] for k in keys}})
    out["parity"]={p:load(D/f"parity_{p}.json") for p in manifest["parents"]}
    out["counts"]={"arms":len(out["arms"]),"pairs":len(out["pairs"]),"parity_pass":sum(x["ok"] for x in out["parity"].values()),"w1_valid":sum(x["W1_status"]==hm.STATUS_VALID for x in out["arms"].values())}
    (HERE/"audit.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(out["counts"],"profile",out["profile"])
    print("run SHAs",collections.Counter(str(x["lib_shas"]) for x in out["arms"].values()))
    print("outward lower reflection proxy",sum(p["out_minus_in"]["mean_plane_reflectance_proxy"]<0 for p in out["pairs"]),"of 45")
    for p in manifest["parents"]:
        n=out["arms"][f"fold_{p}_neutral"]; a=[x for x in out["arms"].values() if x["parent"]==p and x["arm"] not in ("neutral","native")]
        best=min(a,key=lambda x:x["W1_worst_rms"])
        print(p,"W1",round(n["W1_worst_rms"],4),"->",best["arm"],round(best["W1_worst_rms"],4),"in-window",best["mean_in_owner_windows"])
if __name__=="__main__":main()
