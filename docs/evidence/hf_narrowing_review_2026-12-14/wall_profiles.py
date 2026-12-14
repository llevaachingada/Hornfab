import glob,meshio,numpy as np,sys
L='.claude/worktrees/hf-research/research_runs/hf_speed_2026-12-11/laneA/A10/ext_priority/'
G={'e914 (collapses)':L+'e914a2d42736/bands/A/mesh.msh',
'v04 hf16 (collapses)':'runs/20261201T0533*/designs/*/mesh.msh',
'roll_v2 (mid)':'runs/20261214T043434Z*/designs/*/mesh.msh',
'crowex 36mm':'runs/20261214T174608Z*/designs/*/mesh.msh','crowex 25.4mm':'runs/20261214T175112Z*/designs/*/mesh.msh',
'FAV-001 ctl':'runs/20261201T223542Z*/designs/*/mesh.msh','FAV001 v5gd2':'runs/20261201T225922Z*/designs/*/mesh.msh',
'TrackC p60':'runs/20261201T234231Z*/designs/*/mesh.msh','TrackC p65':'runs/20261201T222628*/designs/*/mesh.msh','TrackB neutral':'runs/20261201T205748Z*/designs/*/mesh.msh'}
Z=[5,10,20,30,40,55,70,90,120,160,200]
print('half-width mm at z =',Z,'(z from throat)')
for n,g in G.items():
    f=glob.glob(g)
    if not f: print(n,'NONE',g); continue
    m=meshio.read(f[0]); p=m.points*1000; z0=0
    b=p.max(0)
    for c,(a,o) in {'H':(0,1),'V':(1,0)}.items():
        q=p[np.abs(p[:,o])<0.05]
        out=[]
        for z in Z:
            s=q[(np.abs(q[:,2]-z)<3.0)&(q[:,a]>5)]
            if len(s)==0: out.append(np.nan); continue
            i=s[:,a].min(); s=s[s[:,a]<i+2.2+0.6*1]; 
            k=np.argsort(np.abs(s[:,2]-z))[:3]; out.append(s[k,a].mean())
        out=np.array(out); ang=np.degrees(np.arctan(np.diff(out)/np.diff(Z)))
        print(f'{n:22s}{c}',np.round(out).tolist(),'local half-angle',np.round(ang).tolist(),'| size %.0fx%.0fx%.0f'%(2*b[0],2*b[1],b[2]) if c=='H' else '')
