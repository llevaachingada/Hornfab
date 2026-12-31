"""Beam width against frequency for a perfect front, partly corrected fronts and no plates at all.   chart_beam.py OUTDIR"""
import csv,os,sys,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R=list(csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../data/beam_runs.csv')))); INK,MUT='#1b1e23','#5b626c'
plt.rcParams.update({'font.family':['Inter','DejaVu Sans'],'font.size':12,'axes.edgecolor':'#aab0b9','axes.linewidth':.8}); fig,axs=plt.subplots(1,2,figsize=(13.5,6.2),sharex=True); fig.subplots_adjust(left=.055,right=.90,top=.80,bottom=.11,wspace=.30)
S=(('draft_400x300_perfect_front','perfect','#7a2e00',2.8,'-','perfect'),('draft_400x300_perfect_front','75 % corrected','#c4660d',2.2,'-','75 %'),('draft_400x300_perfect_front','50 % corrected','#e39a52',2.,'-','50 %'),('draft_400x300_perfect_front','0 % corrected','#f0c79b',2.,'-','0 %'),('draft_400x300_no_plates','flat','#6b737d',2.,(0,(4,3)),'no plates'))
for ax,k,t,lo,hi,top in ((axs[0],'H_deg','Side to side',75,85,185),(axs[1],'V_deg','Up and down',45,55,185)):
    ax.axhspan(lo,hi,color='#dfeee9',lw=0); ends=[]
    for c,f,col,lw,ls,lab in S: d=sorted((float(r['hz']),float(r[k])) for r in R if r['case']==c and r['front']==f); x,y=zip(*d); ax.plot(x,y,color=col,lw=lw,ls=ls); ends.append([y[-1],lab,col])
    ends.sort(); 
    for i in range(1,len(ends)): ends[i][0]=max(ends[i][0],ends[i-1][0]+8)
    for y,lab,col in ends: ax.text(18900,y,lab,color=INK,va='center',fontsize=11.5); ax.plot([18200,18700],[y,y],color=col,lw=3,clip_on=False)
    ax.set_xscale('log'); ax.set_xlim(500,18000); ax.set_ylim(0,top); ax.set_xticks([500,1000,2000,4000,8000,16000],['500','1k','2k','4k','8k','16k']); ax.minorticks_off(); ax.grid(axis='y',color='#e6e8eb',lw=.8); ax.spines[['top','right']].set_visible(False); ax.set_title(t,loc='left',fontsize=14,fontweight='bold',color=INK); ax.set_xlabel('Hz',color=MUT); ax.tick_params(colors=MUT)
axs[0].set_ylabel('Beam width, degrees',color=MUT); fig.text(.055,.945,'Correcting three quarters of the path difference is not enough',fontsize=19,fontweight='bold',color=INK); fig.text(.055,.895,'400 x 300 mm outline of the old draft, straight 80 x 50 walls. CPU model, ideal source. Green band: target. Percent: how much of the path difference is corrected.',fontsize=11.5,color=MUT)
fig.savefig(os.path.join(sys.argv[1],'beam_vs_correction.png'),dpi=140); print('ok')
