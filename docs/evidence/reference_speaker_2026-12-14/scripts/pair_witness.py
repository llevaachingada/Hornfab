"""Paired geometry witnesses. Raw surfaces, sensitivity and first legal sampled proud pose."""
import json
import numpy as np
from pull_fit import fit
from nest21 import OUT,BASE,working
import pair_family as fam
from rollback_sections import cuts,triangles

report={}
for arm,(box,values) in fam.STARTS.items():
    k=dict(zip(box,values))
    h=fam.surface(arm,tuple(sorted(k.items())))
    if arm.startswith("x08"):
        native="E1_D80" if arm=="x08_e1" else "D60_F3"
        saved=np.load(fam.ROOT/f"runs/analysis/woofer_live48_20261215/asym_x08_native/5705_{native}.npz")["inner"]
        test=fam.xbody(dict(g_r_throat=0.),arm)
        np.testing.assert_array_equal(test,saved)
    o=fam.grid.grid_outer_points(h,3.,half=True)
    f=OUT/f"pair21_{arm}.npz"
    np.savez_compressed(f,inner=h,outer=o)
    proj,gap,ahead=fit(f,"10")
    shell=np.vstack([h,o])
    r=np.stack([h[:49,-1],o[:49,-1]],axis=1)
    peak=shell[:,:,2].max()
    back=[float(peak-cuts(r.reshape(-1,3),triangles(r),x)[:,:,0].min()) for x in (.001,45.,80.)]
    delta={}
    for key,(lo,hi) in box.items():
        q=dict(k)
        q[key]+=(hi-lo)*(.1 if k[key]<(lo+hi)/2 else -.1)
        new=fam.surface(arm,tuple(sorted(q.items())))
        delta[key]=float(np.max(np.linalg.norm(new-h,axis=2)))
        assert delta[key]>1e-5
    e=dict(dimensions_mm=[2*shell[...,0].max(),np.ptp(shell[...,1]),np.ptp(shell[...,2])],
           lip_z_side_diag_top_lower_mm=h[[48,72,96,0],:,2].max(axis=1).tolist(),
           working_60_mm=[2*working(h[48]),working(h[0])+working(h[-1])],
           frame_radial_mm=np.hypot(shell[...,0],shell[...,1]+220).min()-130.5,
           rollback_rear_depth_mm=back,first_sampled_proud_mm=proj,box_gap_mm=gap,
           ahead_mm=None if ahead==999 else ahead,peak_displacement_tenth_range_mm=delta)
    report[arm]=e
    print(arm,e,flush=True)
    (BASE/"data/pair21_witness.json").write_text(json.dumps(report,indent=2,default=float))
