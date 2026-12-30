"""Figures for the dossier. Static PNG, light surface. Data: this folder's own runs plus the repo's r5_effects.csv."""
import os; os.environ.update(OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2')
import sys, json, csv, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from pathlib import Path
from scipy.sparse.linalg import splu
REPO=Path(sys.argv[1]); H=Path(__file__).resolve().parents[1]; OUT=H/'figures'; load=lambda n:[json.loads(l) for l in open(H/'results'/f'{n}.txt',encoding='utf-8') if l.startswith('{')]
INK,INK2,GRID,AX='#191919','#666666','#e7e7e7','#c2c2c2'; B,O='#257de0','#f47230'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'text.color':INK,'axes.labelcolor':INK2,'xtick.color':INK2,'ytick.color':INK2,'axes.edgecolor':AX,'axes.linewidth':1,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.color':GRID,'grid.linewidth':1,'axes.axisbelow':True,'figure.facecolor':'white','savefig.dpi':170})
def fields():
    from lens2d import Lens, C
    cm=LinearSegmentedColormap.from_list('br',['#dc3c3d','#f3b6b6','#efefef','#9dc8f7','#257de0']); fig,ax=plt.subplots(1,2,figsize=(11,5.9),sharey=True); f=16000; k=2*np.pi*f/C
    for a,(mode,N,t) in zip(ax,(('smooth',1,'Plain curved side walls'),('corrugated',12,'Same walls, 12 corrugations inside'))):
        L=Lens(.018,46,.140,N,mode); A=L.K-k*k*L.M+1j*k*L.Bi+(1j*k+L.curv)*L.Bo; p=splu(A.tocsc()).solve(2j*k*L.Li.astype(complex)); X=np.round(L.B.doflocs,9); bw=L.beam(p[L.D],k); q=np.abs(p[L.D]); v=20*np.log10(q.max()/q.min())
        gx,ix=np.unique(X[0],return_inverse=True); gy,iy=np.unique(X[1],return_inverse=True); Q=np.full((len(gx),len(gy)),np.nan); Q[ix,iy]=p.real/np.abs(p).max()
        from scipy.interpolate import RectBivariateSpline as RB
        m=np.exp(L.b*gx)>.06; gx,Q=gx[m],Q[m]; fx,fy=np.linspace(gx[0],gx[-1],700),np.linspace(gy[0],gy[-1],160); U=RB(gx,gy,Q)(fx,fy); w=fx[:,None]+1j*fy[None]; z=(w+np.exp(L.b*w)/L.b)*1e3; x0=z.real.min()
        for s in (1,-1): a.pcolormesh(z.real-x0,s*z.imag,U,cmap=cm,vmin=-.9,vmax=.9,shading='gouraud',rasterized=True); a.plot(z.real[:,-1]-x0,s*z.imag[:,-1],color=INK,lw=2)
        a.set_aspect('equal'); a.grid(False); a.set_title(t,loc='left',fontsize=12,fontweight='bold',pad=24); a.text(0,1.02,f'Level across the front varies {v:.1f} dB, beam {bw:.0f} degrees',transform=a.transAxes,fontsize=10,color=INK2,va='bottom'); a.set_xlabel('mm along the axis'); a.set_ylim(-125,125); a.set_xlim(0,250)
    ax[0].set_ylabel('mm across'); fig.suptitle('The same horn at 16 kHz, seen from above. Blue is a pressure peak, red a trough. Calculated, not measured',x=.012,ha='left',fontsize=10,color=INK2); fig.tight_layout(rect=(0,0,1,.97)); fig.savefig(OUT/'wave_fields_16k.png',bbox_inches='tight',pad_inches=.12); plt.close(fig)
def r5():
    R=[r for r in csv.DictReader(open(REPO/'docs/evidence/reference_speaker_2026-12-14/data/r5/r5_effects.csv')) if abs(float(r['f'])-12699)<5][0]; bem=[float(R[c+'_H']) for c in('S00','S01','S10','S11')]; q=load('r5_and_harman'); fem=[next(d['W'][d['F'].index(12700)] for d in q if d['case']==c and d['sag']==g and d['ref']==1) for c,g in(('w2h',.31),('w2h',2.29),('w14h',.31),('w14h',2.29))]
    lab=['2° wall\nnearly flat front','2° wall\ncurved front','14.5° wall\nnearly flat front','14.5° wall\ncurved front']; fig,ax=plt.subplots(figsize=(7.6,4.3)); x=np.arange(4)
    for d,v,c,n in((-.17,bem,B,'Repo 3D solve (R5)'),(.17,fem,O,'Round-horn check')):
        ax.bar(x+d,v,.30,color=c,label=n,zorder=3)
        for i,q in enumerate(v): ax.text(i+d,q+1.2,f'{q:.0f}',ha='center',fontsize=10)
    ax.set_xticks(x,lab); ax.set_ylim(0,90); ax.set_ylabel('Horizontal beam at 12.7 kHz, degrees'); ax.grid(axis='x',visible=False); ax.legend(frameon=False,loc='upper left',ncol=2,labelcolor=INK2); ax.set_title('Curving the wave at the driver exit narrows this horn',loc='left',fontsize=12,fontweight='bold'); fig.tight_layout(); fig.savefig(OUT/'r5_check.png'); plt.close(fig)
def station():
    q=load('handover_station'); F=np.array(q[0]['F'])/1e3; D={('0 mm, today' if d['z_mm']<1 else f"{d['z_mm']:.0f} mm"):d['W'] for d in q if d['z_mm']<31}; col=['#84b9f3','#519ced','#2370cd','#0e3d7e']; fig,ax=plt.subplots(figsize=(7.6,4.3))
    for (n,v),c in zip(D.items(),col): ax.plot(F,v,color=c,lw=2,marker='o',ms=8,mec='white',mew=2,zorder=3); ax.text(18.25,v[-1],n,va='center',fontsize=10)
    ax.plot([7.7,18],[84.5,84.5],color='none'); ax.text(7.9,85,'The wall allows 80 degrees',color=INK2,fontsize=9); ax.set_xlim(7.7,20.6); ax.set_ylim(0,95); ax.set_xticks([8,10,12.7,16,18],['8','10','12.7','16','18']); ax.set_xlabel('kHz'); ax.set_ylabel('Beam, degrees'); ax.set_title('Carry the curved wave 20 to 30 mm into the horn and it holds',loc='left',fontsize=12,fontweight='bold'); fig.tight_layout(); fig.savefig(OUT/'handover_station.png'); plt.close(fig)
def count():
    q=load('corrugation_count'); N=[d['N'] for d in q if d['N']]; E=[d['worst_dB'] for d in q if d['N']]; z=[d['worst_dB'] for d in q if not d['N']][0]; fig,ax=plt.subplots(figsize=(7.6,3.9)); ax.plot(N,E,color=B,lw=2,marker='o',ms=8,mec='white',mew=2,zorder=3); ax.text(3.3,E[0]+.1,f'3 tall crests, {E[0]:.1f} dB',fontsize=10); ax.text(13.9,E[-1]+.75,f'14 shallow crests, {E[-1]:.1f} dB',ha='right',fontsize=10); ax.axhline(z,color=INK2,lw=1.5,dashes=(6,4)); ax.text(14,z-.75,f'No corrugations: {z:.1f} dB',ha='right',color=INK2,fontsize=10)
    ax.set_ylim(0,13.5); ax.set_xticks(N); ax.set_xlabel('Corrugations along a 261 mm path'); ax.set_ylabel('Worst level difference\nto 20 kHz, dB'); ax.set_title('Many shallow corrugations beat a few tall ones',loc='left',fontsize=12,fontweight='bold'); fig.tight_layout(); fig.savefig(OUT/'corrugation_count.png'); plt.close(fig)
fields(); r5(); station(); count(); print('ok')
