"""To-scale cuts of the old draft, sliced from the solids.   draw_cuts.py OUTDIR vertical,horizontal,zoom"""
import numpy as np, sys, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.path import Path; from matplotlib.patches import PathPatch, Rectangle, FancyArrowPatch, Arc
import pyvista as pv; from shape import P,Shape; from build import *
plt.rcParams.update({'font.family':'Inter','font.size':11,'svg.fonttype':'none','axes.unicode_minus':False}); INK='#1b1e23'; MUT='#5b626c'; BODY='#cfd3d8'; APR='#e88c33'; AED='#8a4208'; DRV='#aab0b9'; AIR='#cfe6ee'; BLUE='#0f6d8c'
OUT=sys.argv[1]; which=sys.argv[2].split(','); sh=Shape(P()); p=sh.p; B=Body(sh); body=poly(*B.solid()); PLT=plates(sh); PL=[poly(*plate_solid(T,b)) for T,b,_,_ in PLT]; zd,zi,R0=sh.zd,p.z_in,p.R0
a=np.linspace(0,2*np.pi,181)[:-1]; prof=[(18,0),(62,0),(62,-12),(76,-14),(76,-70),(70,-78),(.02,-78),(.02,-26),(8,-27.5),(15,-32),(16.5,-32)]
def loops(m,n,o,ex,ey):
    s=m.slice(normal=n,origin=o).strip(join=True); L=[]; c=s.lines; i=0
    while i<len(c): k=c[i]; q=s.points[c[i+1:i+1+k]]-np.array(o); L.append(np.c_[q@np.array(ex,float),q@np.array(ey,float)]); i+=k+1
    return L
def fill(ax,L,**k): 
    V=[];C=[]
    for q in L: V+=[*q,q[0]]; C+=[Path.MOVETO]+[Path.LINETO]*(len(q)-1)+[Path.CLOSEPOLY]
    if V: ax.add_patch(PathPatch(Path(np.array(V),C),**k))
def dim(ax,a,b,t,off=(0,0),ha='center',va='center',c=INK,fs=11,bg='white',ls='-',rot=0,lw=1.): ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='<|-|>',color=c,lw=lw,shrinkA=0,shrinkB=0,mutation_scale=9,linestyle=ls)); m=((a[0]+b[0])/2+off[0],(a[1]+b[1])/2+off[1]); ax.text(*m,t,ha=ha,va=va,color=c,fontsize=fs,rotation=rot,bbox=dict(fc=bg,ec='none',pad=1.6))
def ext(ax,x0,y0,x1,y1): ax.plot([x0,x1],[y0,y1],color=MUT,lw=.7)
def note(ax,t,xy,xt,ha='left',va='center',c=INK,fs=11,w='normal'): ax.annotate(t,xy=xy,xytext=xt,ha=ha,va=va,fontsize=fs,color=c,fontweight=w,arrowprops=dict(arrowstyle='-',color=c,lw=.9,shrinkA=2,shrinkB=0),bbox=dict(fc='white',ec='none',pad=1.2))
def driver(ax):
    r=np.array(prof[1:6]+[(0,-78)]); r=np.r_[[[18,0]],r]; ax.plot([zd-26,zd],[18,18],color='#7a818b',lw=1,ls=(0,(4,3))); ax.plot([zd-26,zd],[-18,-18],color='#7a818b',lw=1,ls=(0,(4,3))); ax.add_patch(PathPatch(Path(np.r_[np.c_[zd+r[:,1],r[:,0]],np.c_[zd+r[::-1,1],-r[::-1,0]]]),fc='#e4e6ea',ec='#7a818b',lw=1.,ls=(0,(4,3))))
def zones(ax,y,x1): 
    for x0,xx,t,c in ((zd,zi,'Entry 30',BLUE),(zi,R0,'Channels 80','#b35c0c'),(R0,x1,'Horn walls and lip',MUT)): ax.annotate('',xy=(xx,y),xytext=(x0,y),arrowprops=dict(arrowstyle='<|-|>',color=c,lw=1.6,shrinkA=0,shrinkB=0,mutation_scale=10)); ax.text((x0+xx)/2,y-7,t,ha='center',va='top',color=c,fontsize=11.5,fontweight='semibold')
def base(ax,xl,yl): ax.set_aspect('equal'); ax.set_xlim(*xl); ax.set_ylim(*yl); ax.axis('off')
def stamp(ax,x,y): ax.text(x,y,'OLD DRAFT, waveshaper missing',ha='right',va='top',fontsize=12.5,fontweight='bold',color='#b3261e',zorder=9)
def scalebar(ax,x,y): 
    for i in range(5): ax.add_patch(Rectangle((x+10*i,y),10,3,fc=INK if i%2==0 else 'white',ec=INK,lw=.7))
    ax.text(x,y-4,'0',ha='center',va='top',fontsize=9.5,color=INK); ax.text(x+50,y-4,'50 mm',ha='center',va='top',fontsize=9.5,color=INK)
if 'vertical' in which:
    fig,ax=plt.subplots(figsize=(12.6,11.4)); xl,yl=(-150,232),(-190,178); base(ax,xl,yl); driver(ax)
    bb=loops(body,(1,0,0),(0,0,0),(0,0,1),(0,1,0)); ez=np.linspace(zd,zi,30); half=np.array([B.ad[60,int(round(i)),1] for i in np.linspace(0,B.ad.shape[1]-1,30)]); ax.fill_between(ez,-half,half,color=AIR,lw=0); fill(ax,bb,fc=BODY,ec=INK,lw=1.1)
    for m in PL: fill(ax,loops(m,(1,0,0),(0,0,0),(0,0,1),(0,1,0)),fc=APR,ec=AED,lw=.7)
    ax.plot([zd-86,205],[0,0],color=MUT,lw=.7,ls=(0,(12,4,2,4)))
    for sg in (1,-1): ax.plot([0,215*np.cos(np.radians(25))],[0,sg*215*np.sin(np.radians(25))],color=BLUE,lw=.9,ls=(0,(5,4)))
    ax.add_patch(Arc((0,0),2*150,2*150,theta1=-25,theta2=25,color=BLUE,lw=1.1)); ax.text(154,8,'50°',color=BLUE,fontsize=14,fontweight='semibold',va='center')
    t=np.radians(np.linspace(-25,25,60)); ax.plot(R0*np.cos(t),R0*np.sin(t),color='#b35c0c',lw=1.6,ls=(0,(2,2)))
    note(ax,'Wave leaves the plates\nalready curved, radius 59',(R0*np.cos(np.radians(-17)),R0*np.sin(np.radians(-17))),(66,-74),ha='left',c='#b35c0c')
    note(ax,'Open entry: no plates.\nRound 36 becomes square 32.5,\nsame area all the way',(zd+15,12),(-140,120),c=BLUE,w='semibold'); note(ax,'Four plates, pointed at both ends,\nmake five channels',(6,3.7),(-40,72),c='#b35c0c',w='semibold'); note(ax,'Mounting flange',(zd+5,-52),(-20,-100)); ax.text(zd-39,-92,'Compression driver\n(outline only)',ha='center',va='top',color=MUT,fontsize=10.5); note(ax,'Straight 50° walls',(120,59),(60,118)); note(ax,'Rolled lip',(186,112),(192,150),ha='left')
    ext(ax,168,150,226,150); ext(ax,168,-150,226,-150); dim(ax,(222,-150),(222,150),'300',rot=90); ext(ax,zd,-62,zd,-172); ext(ax,zi,-27,zi,-160); ext(ax,R0,-32,R0,-160); ext(ax,186.3,-112,186.3,-184); zones(ax,-150,186.3); dim(ax,(zd,-178),(186.3,-178),'237 from driver face to front edge'); scalebar(ax,-146,-176)
    stamp(ax,230,174); ax.text(-150,174,'Cut 1. Up and down, through the middle',fontsize=17,fontweight='bold',color=INK,va='top'); ax.text(-150,160,'To scale, sliced from the 3D draft. Millimetres.',fontsize=11.5,color=MUT,va='top'); fig.subplots_adjust(0,0,1,1); fig.savefig(OUT+'/cut_vertical.png',dpi=170); print('vertical')
if 'horizontal' in which:
    fig,ax=plt.subplots(figsize=(12.6,14.6)); base(ax,(-150,232),(-242,228)); driver(ax); bb=loops(body,(0,1,0),(0,0,0),(0,0,1),(1,0,0)); half=np.array([B.ad[0,int(round(i)),0] for i in np.linspace(0,B.ad.shape[1]-1,30)]); ax.fill_between(np.linspace(zd,zi,30),-half,half,color=AIR,lw=0)
    T,bt,M,A=PLT[1]; e=[M[0],M[:,-1],M[::-1][0][::-1],M[::-1,0]]; q=np.concatenate(e); ax.fill(q[:,2],q[:,0],color='#f7d3ac',lw=0); w=sh.wave(sh.t)
    for j in np.flatnonzero((np.sign(np.diff(w[1:]))!=np.sign(np.diff(w[:-1])))&(abs(w[1:-1])>.5))+1: ax.plot(M[:,j,2],M[:,j,0],color=AED if w[j]>0 else '#d98a3f',lw=1.5 if w[j]>0 else 1.)
    ax.plot(q[:,2],q[:,0],color=AED,lw=1.); fill(ax,bb,fc=BODY,ec=INK,lw=1.1); ax.plot([zd-86,205],[0,0],color=MUT,lw=.7,ls=(0,(12,4,2,4)))
    for sg in (1,-1): ax.plot([0,265*np.cos(np.radians(40))],[0,sg*265*np.sin(np.radians(40))],color=BLUE,lw=.9,ls=(0,(5,4)))
    ax.add_patch(Arc((0,0),2*135,2*135,theta1=-40,theta2=40,color=BLUE,lw=1.1)); ax.text(139,9,'80°',color=BLUE,fontsize=14,fontweight='semibold',va='center'); t=np.radians(np.linspace(-40,40,60)); ax.plot(R0*np.cos(t),R0*np.sin(t),color='#b35c0c',lw=1.8,ls=(0,(2,2)))
    note(ax,'Plate below the cut.\nLines are its ripples: they follow the wave\nfront, tallest at the walls, almost zero in the middle',(12,17),(-146,132),c='#b35c0c',w='semibold'); note(ax,'Open entry: no plates',(zd+15,-11),(-146,-128),c=BLUE,w='semibold'); note(ax,'Straight 80° walls',(100,86),(30,186)); note(ax,'Rolled lip',(151,168),(166,205),ha='left')
    ext(ax,150,200,226,200); ext(ax,150,-200,226,-200); dim(ax,(222,-200),(222,200),'400',rot=90); ext(ax,zd,-62,zd,-212); ext(ax,zi,-27,zi,-212); ext(ax,R0,-45,R0,-212); ext(ax,151,-150,151,-212); zones(ax,-205,151); scalebar(ax,-146,-228); dim(ax,(zd,-230),(151,-230),'202 to the side edge')
    stamp(ax,150,224); ax.text(-150,224,'Cut 2. Side to side, through the middle channel',fontsize=17,fontweight='bold',color=INK,va='top'); ax.text(-150,211,'Same scale. Looking down on the plate below.',fontsize=11.5,color=MUT,va='top'); fig.subplots_adjust(0,0,1,1); fig.savefig(OUT+'/cut_horizontal.png',dpi=170); print('horizontal')
if 'zoom' in which:
    fig,axs=plt.subplots(2,1,figsize=(12.6,13.4)); ax=axs[0]; base(ax,(-66,80),(-44,56)); clip=Rectangle((-66,-44),146,86,transform=ax.transData)
    fill(ax,loops(body,(1,0,0),(0,0,0),(0,0,1),(0,1,0)),fc=BODY,ec=INK,lw=1.2,clip_path=clip); h=np.array([B.ad[60,int(round(i)),1] for i in np.linspace(0,B.ad.shape[1]-1,30)]); ax.fill_between(np.linspace(zd,zi,30),-h,h,color=AIR,lw=0)
    ax.add_patch(Rectangle((-66,18),zd+66,24,fc='#e4e6ea',ec='#7a818b',lw=1.,ls=(0,(4,3)))); ax.add_patch(Rectangle((-66,-44),zd+66,26,fc='#e4e6ea',ec='#7a818b',lw=1.,ls=(0,(4,3))))
    for m in PL: fill(ax,loops(m,(1,0,0),(0,0,0),(0,0,1),(0,1,0)),fc=APR,ec=AED,lw=.9)
    t=np.radians(np.linspace(-26,26,60)); ax.plot(R0*np.cos(t),R0*np.sin(t),color='#b35c0c',lw=1.6,ls=(0,(2,2))); ext(ax,zi,-17,zi,-40); ext(ax,R0,-25,R0,-40); dim(ax,(zd,-37),(zi,-37),'30 open entry',c=BLUE); dim(ax,(zi,-37),(R0,-37),'80 channels',c='#b35c0c'); ax.text(-58.5,0,'driver\nexit\n36',ha='center',va='center',fontsize=11,color=MUT)
    note(ax,'pointed nose, 0.4',(zi+1,10),(-34,38),c='#b35c0c'); note(ax,'gap 6',(4,7.2),(0,36)); note(ax,'gap 10',(57,11.5),(47,38)); note(ax,'plate 1.2',(24,-12.4),(14,-31)); note(ax,'front leaves here,\nall in step',(58.8,-5),(64,-10),c='#b35c0c',fs=11)
    ax.add_patch(Rectangle((-70,42.2),160,20,fc='white',ec='none',zorder=7)); stamp(ax,79,55); ax.text(-66,55,'Cut 3a. Entry and channels, on the centre line',fontsize=16,fontweight='bold',color=INK,va='top',zorder=8); ax.text(-66,49.6,'The middle needs little extra path, so the two middle plates are almost flat here',fontsize=11.5,color=MUT,va='top',zorder=8)
    ax=axs[1]; base(ax,(-66,80),(-44,50)); ar=np.array([.9]); G=sh.even(sh.base(ar,np.array([0.])))[0][0]; q=np.linspace(0,1,len(G)); g=np.linspace(0,1,6000); G=np.stack([np.interp(g,q,G[:,k]) for k in range(3)],-1); lx=np.r_[0,np.cumsum(np.hypot(np.diff(G[:,0]),np.diff(G[:,2])))]+zi
    def flat(M): d=(M[:,None,0]-G[None,:,0])**2+(M[:,None,2]-G[None,:,2])**2; return np.c_[lx[d.argmin(1)],M[:,1]]
    bw=(1-.9**p.n_out)**(1/p.n_out)
    for sg in (1,-1):
        M=sh.sheet(sg*bw,aw=ar)[0][0]; Q=sh.even(sh.base(ar,np.array([sg*bw])))[0][0]; I=flat(M); O=flat(Q); O[:,1]+=sg*8; ax.fill(np.r_[I[:,0],O[::-1,0]],np.r_[I[:,1],O[::-1,1]],fc=BODY,ec=INK,lw=1.2); y=I[0,1]; ax.fill([zd,zi,zi,zd],[y+sg*.6,y,O[0,1],O[0,1]],fc=BODY,ec=INK,lw=1.2)
        ax.fill_between([zd,zi],[0,0],[y+sg*.6,y],color=AIR,lw=0)
    for i in range(1,p.N):
        M=sh.sheet(sh.bn[i],aw=ar)[0][0]; F=flat(M); T=np.gradient(F,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); N=np.c_[-T[:,1],T[:,0]]; h=sh.thick(sh.L0)[:,None]/2; q=np.r_[F+N*h,(F-N*h)[::-1]]; ax.fill(q[:,0],q[:,1],fc=APR,ec=AED,lw=.9)
        if i==3: K=F
    w=sh.wave(sh.t); e=np.flatnonzero((np.sign(np.diff(w[1:]))!=np.sign(np.diff(w[:-1])))&(abs(w[1:-1])>.5))+1; u=[j for j in e if w[j]>0]
    dim(ax,(K[u[2],0],K[u[2],1]+18.5),(K[u[3],0],K[u[2],1]+18.5),'',c='#b35c0c'); ext(ax,K[u[2],0],K[u[2],1]+1,K[u[2],0],K[u[2],1]+20); ext(ax,K[u[3],0],K[u[3],1]+1,K[u[3],0],K[u[2],1]+20); ax.text((K[u[2],0]+K[u[3],0])/2,K[u[2],1]+20,'crest to crest 12',ha='center',va='bottom',color='#b35c0c',fontsize=11,bbox=dict(fc='white',ec='none',pad=1))
    note(ax,'3 from valley to crest',(K[u[4],0],K[u[4],1]-1.5),(38,-36),c='#b35c0c'); note(ax,'smooth ends',(lx[-1]-3,K[-1,1]),(62,28),c='#b35c0c'); note(ax,'the top and bottom walls ripple too',(6,-15.2),(-50,-36)); ax.text((zd+zi)/2,0,'entry',ha='center',va='center',color=BLUE,fontsize=12,fontweight='semibold')
    ax.text(-66,49,'Cut 3b. The same place, close to a side wall',fontsize=16,fontweight='bold',color=INK,va='top'); ax.text(-66,43.6,'This cut follows the curved wall. The straight way is 8 mm shorter out here, so the ripples add 8 mm',fontsize=11.5,color=MUT,va='top')
    fig.subplots_adjust(.005,.005,.995,.995,hspace=.0); fig.savefig(OUT+'/cut_channels.png',dpi=170); print('zoom', 'path smooth at a=.9:',round(float(sh.amp(ar,np.array([0.]))[3][0]),1))
