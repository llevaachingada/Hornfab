import yaml, sys, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from pathlib import Path
from hornlab_search.design.generators import grid
from hornlab_search.config import load_brief
cfgdir={"cd11v__crowe_x_osse_cd":"examples/typologies/cd_v11_verify_2026-11-20","favP1s__fav_kv3_sv":"examples/typologies/favP1_2026-11-20",
 "favSCs__fav_core":"examples/typologies/favSC_2026-11-20","favA9s__fav_core":"examples/typologies/favA9_2026-11-20",
 "favL1__2in_single":"examples/typologies/favL_2026-11-20"}
out=Path("scratch/rs20/r")
for tok in open("scratch/rs20/targets.txt").read().split():
    label,mesh=tok.split("="); name=Path(mesh).parent.name
    d=cfgdir.get(name) or ("examples/typologies/room_2026-11-20" if name.startswith("room") else
                           "examples/typologies/favRB_2026-11-20" if name.startswith("favRB") else "scratch/rs20/cfg")
    cp=Path(d)/f"{name}.yaml"; c=yaml.safe_load(open(cp))
    br=yaml.safe_load(open((cp.parent/c["brief_file"]).resolve()))
    drv={"driver":{"exit_radius_mm":br["driver"]["exit_radius_mm"],"exit_angle_deg":br["driver"]["exit_angle_deg"]}}
    spec={k:v for k,v in c["generator"].items() if k!="seed_policy"}
    pts,meta=grid.rows_grid_points(spec,c["seed_params"],drv)
    fig,axs=plt.subplots(1,3,figsize=(15,5),dpi=110,gridspec_kw={"width_ratios":[1,1,1]})
    for ax,(row,ci,title) in zip(axs[:2],((0,0,"horizontal cut (H plane)"),(-1,1,"vertical cut (V plane)"))):
        r=pts[row][:,ci]; z=pts[row][:,2]
        for s in (1,-1): ax.plot(s*r,z,color="#c0602a",lw=3)
        ax.axvline(0,color="0.7",lw=0.6,ls="--"); ax.set_xlim(-330,330); ax.set_ylim(-10,340)
        ax.set_aspect("equal"); ax.set_title(title,fontsize=13); ax.set_xlabel("mm"); ax.grid(alpha=0.25)
    # mouth outline: per row, the station of max radius (the rim), mirrored to 4 quadrants
    ax=axs[2]; rim=[]
    for row in pts:
        i=int(np.argmax(np.hypot(row[:,0],row[:,1]))); rim.append(row[i,:2])
    rim=np.array(rim)
    for sx,sy in ((1,1),(-1,1),(-1,-1),(1,-1)): ax.plot(sx*rim[:,0],sy*rim[:,1],color="#2a6fc0",lw=3)
    thr=br["driver"]["exit_radius_mm"]; t=np.linspace(0,2*np.pi,90); ax.plot(thr*np.cos(t),thr*np.sin(t),color="0.4",lw=1.5)
    ax.set_xlim(-330,330); ax.set_ylim(-270,270); ax.set_aspect("equal"); ax.grid(alpha=0.25)
    ax.set_title(f"mouth outline {meta['mouth_w_mm']:.0f} x {meta['mouth_h_mm']:.0f} mm, depth {meta['x_span_mm']:.0f}",fontsize=12)
    fig.tight_layout(); fig.savefig(out/f"{label}_x.png"); plt.close(fig)
    print(label, round(meta["mouth_w_mm"]), round(meta["mouth_h_mm"]))
