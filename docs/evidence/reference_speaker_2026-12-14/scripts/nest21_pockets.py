"""CPU-only pocket checks. Never invoke recess.py's solver or collision overrides."""
import json
import numpy as np
from nest21 import BASE, OUT
from recess import cabinet, gap_check, ss

box = "10in_28L"
results = {}
for arm in ("saddle", "flush"):
    name = "nest21_P3_"+arm
    z = np.load(OUT/(name+".npz"))
    h,o = z["inner"],z["outer"]
    p,t,g = cabinet(box,h,o,220.,0.,OUT/(name+"_cabinet.msh"))
    gap = gap_check(p,t,h,o,220.,0.,box)
    v = ss.signed_volume(p,t)*1000
    b = ss.BOXES[box]
    pts = p[np.unique(t[g==3])]
    r = np.hypot(pts[:,0],pts[:,1]-b["driver_y_m"])*1000
    results[name] = dict(sample_gap_mm=gap,closed_volume_l=float(v),triangles=len(t),
                         cone_radius_mm=float(r.max()),tags=np.unique(g).tolist())
    print(name,results[name],flush=True)
    (BASE/"data/nest21_pockets.json").write_text(json.dumps(results,indent=2))
