import sys, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from pathlib import Path
R=Path("scratch/rs20/r")
def trim(img, pad=8):
    a=img[...,:3] if img.ndim==3 else img
    m=np.where((a<0.97).any(axis=-1) if a.ndim==3 else a<0.97)
    if not len(m[0]): return img
    y0,y1,x0,x1=max(m[0].min()-pad,0),m[0].max()+pad,max(m[1].min()-pad,0),m[1].max()+pad
    return img[y0:y1,x0:x1]
def sheet(labels,title,out):
    W=[1,1,1,2.6]; names=["front 3/4","front","side","H cut | V cut | mouth outline (mm, same scale for all)"]
    fig=plt.figure(figsize=(4.4*sum(W),4.2*len(labels)+0.8),facecolor="white")
    gs=fig.add_gridspec(len(labels),4,width_ratios=W,hspace=0.08,wspace=0.02,top=1-0.8/(4.2*len(labels)+0.8),bottom=0.005,left=0.03,right=0.995)
    for i,l in enumerate(labels):
        for j,v in enumerate(["a","c","s","x"]):
            ax=fig.add_subplot(gs[i,j]); ax.imshow(trim(plt.imread(R/f"{l}_{v}.png"))); ax.set_axis_off()
            if i==0: ax.set_title(names[j],fontsize=17,color="#444")
        fig.text(0.012,1-(i+0.5)*(1-0.8/(4.2*len(labels)+0.8))/len(labels)-0.4/(4.2*len(labels)+0.8),l.replace("_"," ",1),rotation=90,va="center",ha="center",fontsize=17,weight="bold")
    fig.suptitle(title,fontsize=21,y=0.999)
    fig.savefig(out,dpi=150,facecolor="white"); plt.close(fig)
labs=sorted({p.name.rsplit("_",1)[0] for p in R.glob("*_x.png")})
A=[l for l in labs if int(l[:2])<10]; B=[l for l in labs if int(l[:2])>=10]
sheet(A,"FAV-001 family: split-plane P1, SplitCore, 9-deg exit, 2-inch, room-targeted 90x50 / 90x60, 400 mm cube at 1 kHz","scratch/rs20/sheet_A_family_hi.png")
sheet(B,"Ridge (ATH-style radial diagonal) + beak (axial lip, + = toward listener) variants on the P1 FAV-001 horn","scratch/rs20/sheet_B_ridge_beak_hi.png")
from PIL import Image
for f in ("scratch/rs20/sheet_A_family_hi.png","scratch/rs20/sheet_B_ridge_beak_hi.png"): print(f, Image.open(f).size)
