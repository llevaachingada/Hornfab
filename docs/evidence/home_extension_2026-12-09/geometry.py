"""Audit actual sheets from both registered true-waist builders."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from hornlab_search.design.generators import directional_throat_v5_family as v5
from hornlab_search.design.generators import directional_throat_v5gd_family as gd
from hornlab_search.config import load_config

fig, axes = plt.subplots(2, 3, figsize=(13, 7), layout="constrained")
for panels, name, builder in zip(axes, ["dimple", "xwaist"], [v5, gd]):
    path = ROOT / "examples/typologies/home_extension_2026-12-09" / (name+".yaml")
    c = yaml.safe_load(path.read_text())
    brief = load_config(path).raw["brief"]
    def sheet(knobs):
        return builder.build(dict(c["generator"], knobs=knobs), brief)
    seed = c["seed_params"]
    inner, outer, meta = sheet(seed)
    w = meta["true_waist"]
    h = inner[0]
    print(name, w, flush=True)
    assert np.isclose(h[0,0],18) and min(h[:,0]) < 18
    assert h[np.argmax(h[:,2]),0] > 18
    for key, b in c["bounds"].items():
        changed = dict(seed)
        changed[key] += (.06 if seed[key] < (b["lo"]+b["hi"])/2 else -.06)*(b["hi"]-b["lo"])
        alt = sheet(changed)[0]
        delta = np.max(np.abs(alt-inner))
        print(key, "max displacement mm", round(delta,6), flush=True)
        assert delta > 1e-7 and np.allclose(alt[:,0],inner[:,0]) and np.allclose(alt[:,-1],inner[:,-1])
    front, axial, slices = panels
    for signs in [(1,1),(-1,1),(1,-1),(-1,-1)]:
        for line in inner[::max(1,len(inner)//14)]:
            front.plot(line[:,0]*signs[0],line[:,1]*signs[1],color="#27757b",lw=.55)
        for ring in inner.transpose(1,0,2)[::max(1,len(h)//24)]:
            front.plot(ring[:,0]*signs[0],ring[:,1]*signs[1],color="#27757b",lw=.45)
    front.set_aspect("equal")
    front.set_title(name+" · front / mm")
    for line,label in [(inner[0],"H side"),(inner[-1],"V top")]:
        line=line[:np.argmax(line[:,2])+1]
        axial.plot(line[:,2],np.hypot(*line[:,:2].T),label=label)
    axial.axhline(18,color="grey",ls=":")
    axial.set(xlim=(0,125),ylim=(0,95),title="Radius vs axial distance / mm")
    axial.legend()
    for z in [0,w["waist_center_z_mm"],w["hold_end_z_mm"]+12,65]:
        points=[]
        for line in inner:
            line=line[:np.argmax(line[:,2])+1]
            points.append([np.interp(z,line[:,2],a) for a in line[:,:2].T])
        x,y=np.array(points).T
        slices.plot(np.r_[x,-x[::-1],-x,x[::-1]],np.r_[y,y[::-1],-y,-y[::-1]],label=f"{z:.1f}")
    slices.set_aspect("equal")
    slices.set_title("Cross sections at fixed z / mm")
    slices.legend(fontsize=8)
    for ax in panels:
        ax.grid(alpha=.2)
fig.savefig(HERE/"geometry.png",dpi=120)
