"""Vertical sections in cabinet coordinates, matched static rigid translations only."""
import json, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from nest21 import OUT,BASE,ROOT,grid
import recess as rc


def cuts(points, triangles, x):
    v=points[triangles]
    v=v[(v[:,:,0].min(1)<x)&(v[:,:,0].max(1)>=x)]
    w=np.roll(v,1,axis=1)
    hit=(v[:,:,0]<x)!=(w[:,:,0]<x)
    a,b=v[hit],w[hit]
    p=a+(b-a)*((x-a[:,0])/(b[:,0]-a[:,0]))[:,None]
    return p[:,[2,1]].reshape(-1,2,2)


def triangles(a):
    k=np.arange(a.shape[0]*a.shape[1]).reshape(a.shape[:2])
    return np.stack([k[:-1,:-1],k[1:,:-1],k[1:,1:],k[:-1,1:]],2).reshape(-1,4)[:,[[0,1,2],[0,2,3]]].reshape(-1,3)


def cases():
    if "--aligned" in sys.argv:
        import p3_saddle as fam
        from pull_up import smooth
        from nest21 import config
        h=fam.shape(fam.SEED)
        original=h.copy()
        o=grid.grid_outer_points(h,3.,half=True)
        # Shift entire lower rolled arcs axially as units. Finish before first tip.
        # Align their rear end walls over |x| <= 85 mm. Fade away before the sides.
        m=len(h)//2
        gate=smooth((np.arange(h.shape[1])-48)/32)
        target=h[...,2].max()-17
        x=h[:m,-1,0]
        shift=(target-np.minimum(h[:m,-1,2],o[:m,-1,2]))*smooth((125-x)/40)
        h[:m,:,2]+=shift[:,None]*gate
        assert np.array_equal(h[:,:49],original[:,:49]) and np.array_equal(h[m:],original[m:])
        assert np.allclose(np.diff(h[:,80:],axis=1),np.diff(original[:,80:],axis=1))
        assert (np.diff(h[:,:81,2],axis=1)>0).all()
        o=grid.grid_outer_points(h,3.,half=True)
        np.savez_compressed(OUT/"rear_aligned.npz",inner=h,outer=o)
        print("aligned design",config("rear_aligned",h))
        yield "P3 aligned",h,o,"10in_28L",220
        return
    if "--seed" in sys.argv:
        import p3_saddle as fam
        h=fam.shape(fam.SEED)
        yield "P3 CMA seed",h,grid.grid_outer_points(h,3.,half=True),"10in_28L",220
        return
    for arm in ("saddle","flush"):
        z=np.load(OUT/f"nest21_P3_{arm}.npz")
        yield "P3 "+("natural" if arm=="saddle" else "flattened"),z["inner"],z["outer"],"10in_28L",220
    for f in sorted((ROOT/"runs/wall_law_2026-12-16/spec").glob("w_*.done.json")):
        d=json.loads(f.read_text())
        if d["id"].split("_")[1] not in ("L15","T10","L16"): continue
        h=rc.SL.shape(d)[0]
        flat=d["id"].endswith("_1")
        if flat: h=rc.flatten(h)
        yield d["id"].split("_")[1]+(" flattened" if flat else " natural"),h,grid.grid_outer_points(h,3.,half=True),rc.SL.BX[d["woofer"]]["box"],d["x"]["S"]


def main():
    report={}
    for name,h,o,box,S in cases():
        b=rc.ss.BOXES[box]
        yc=b["driver_y_m"]*1000
        y=yc+S
        peak=max(h[:,:,2].max(),o[:,:,2].max())
        rim=np.stack([h[:,-1],o[:,-1]],axis=1)
        # The lower rolled edge, backmost point of its end wall at each x.
        m=len(h)//2
        def back(x):
            a=rim[:m+1]
            return peak-cuts(a.reshape(-1,3),triangles(a),x)[:, :,0].min()
        offsets=[.001,45.,80.]
        depths=[float(back(x)) for x in offsets]
        full=float(np.ceil(max(back(x) for x in np.linspace(.001,80,161))))
        poses=sorted(set([0.,float(np.ceil(depths[0])),full]))
        fig,axes=plt.subplots(len(poses),3,figsize=(12,3.45*len(poses)+1.2),squeeze=False)
        fig.subplots_adjust(left=.065,right=.985,bottom=.08,top=.86,hspace=.34,wspace=.16)
        fig.suptitle(f"{name}    /    {S:g} mm centres    /    vertical sections",x=.055,ha="left",fontsize=18,weight="bold",y=.985)
        fig.text(.055,.927 if len(poses)==2 else .943,"Front is right.   Dashed line = baffle    |    Teal = horn wall    |    Orange = end of return    |    Brown = cabinet",fontsize=11)
        record=dict(spacing=S,back_depths_mm=depths,poses=[])
        for i,p in enumerate(poses):
            f=OUT/"sections"/(name.replace(" ","_")+f"_{p:g}.msh")
            P,T,G=rc.cabinet(box,h,o,S,p,f)
            gap=rc.gap_check(P,T,h,o,S,p,box)
            record["poses"].append(dict(projection=p,sampled_gap_mm=gap))
            for j,x in enumerate(offsets):
                ax=axes[i,j]
                ax.axvline(0,ls="--",color="#8992a0",lw=1.2)
                ax.add_collection(LineCollection(cuts(P*1000,T,x),colors="#91603b",linewidths=2.6))
                for a,col,lw in [(h,"#006577",2.1),(o,"#006577",2.1),(rim,"#ed6a21",4)]:
                    seg=cuts(a.reshape(-1,3),triangles(a),x)+[p-peak,y]
                    ax.add_collection(LineCollection(seg,colors=col,linewidths=lw))
                ax.set_aspect("equal")
                ax.set_xlim(-53,47)
                top=b["height_m"]*500
                ax.set_ylim(top-45,top+35)
                ax.set_title(f"{'Centre' if j==0 else f'x = {x:g} mm'}   /   rear {p-depths[j]:+.1f} mm",fontsize=11)
                if not j: ax.set_ylabel(f"Tip +{p:g} mm",weight="bold",fontsize=12)
                ax.spines[['right','top']].set_visible(False)
                ax.grid(alpha=.14)
        fig.text(.5,.022,"Depth from baffle (mm)   /   negative = recessed     |     Cabinet pocket rebuilt at each pose",ha="center")
        fig.savefig(BASE/"figures"/("section_"+name.replace(" ","_")+".png"),dpi=125)
        plt.close(fig)
        report[name]=record
        print(name,record,flush=True)
        (BASE/("data/rollback_aligned.json" if "--aligned" in sys.argv else "data/rollback_seed.json" if "--seed" in sys.argv else "data/rollback_sections.json")).write_text(json.dumps(report,indent=2))

if __name__=="__main__": main()


