import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.patches import Rectangle, FancyBboxPatch
plt.rcParams.update({'font.family':'Inter'}); INK='#1b1e23'; MUT='#5b626c'; TEAL='#2f8fae'; TL='#9ed0e0'; PLT='#5468d4'; OR='#c4660d'; AIR='#f3b27a'; import sys; S=sys.argv[1]
t=np.linspace(0,2*np.pi,400)
def sup(a,b,n): c,s=np.cos(t),np.sin(t); return a*np.sign(c)*abs(c)**(2/n),b*np.sign(s)*abs(s)**(2/n)
fig=plt.figure(figsize=(14,9.2)); ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,440); ax.set_ylim(-150,139); ax.set_aspect('equal'); ax.axis('off')
ax.text(8,134,'How the sound passage changes on its way through the teal part',fontsize=24,fontweight='bold',color=INK,va='top'); ax.text(8,120,'Seen from the front. Orange is air, teal is the solid core. My sketch from the photos and patent Figures 5 to 7, not a Celestion drawing.',fontsize=13.5,color=MUT,va='top')
for cx,o,i,T,sub in ((55,(20,20,2),(13,13,2),'1  Driver exit','a ring'),(160,(31,40,2.2),(24,33,2.2),'2  Just after','the ring gets stretched tall'),(275,(27,72,3.2),(19,71.4,3.),'3  Halfway','two thin sheets,\none each side of the core'),(385,(10,82,14),None,'4  Slot','core has ended: one tall,\nnarrow, even wave')):
    x,y=sup(*o); ax.fill(cx+x,y+18,fc=AIR,ec=OR,lw=2.2)
    if i: x,y=sup(*i); ax.fill(cx+x,y+18,fc=TL,ec=TEAL,lw=1.8)
    ax.text(cx,-82,T,fontsize=18,fontweight='bold',color=INK,ha='center',va='top'); ax.text(cx,-96,sub,fontsize=14.5,color=MUT,ha='center',va='top',linespacing=1.3)
for a,b in ((84,120),(200,240),(311,364)): ax.annotate('',xy=(b,18),xytext=(a,18),arrowprops=dict(arrowstyle='-|>',color=INK,lw=2.2,mutation_scale=20))
fig.savefig(S+'/2_passage.png',dpi=120); plt.close(fig)
def side(ax,curved,title,sub):
    ax.set_xlim(-128,318); ax.set_ylim(-122,152); ax.set_aspect('equal'); ax.axis('off'); ax.text(-126,150,title,fontsize=24,fontweight='bold',color=INK,va='top'); ax.text(-126,134,sub,fontsize=15,color=MUT,va='top')
    ax.add_patch(FancyBboxPatch((-112,-52),52,104,boxstyle='round,pad=0,rounding_size=22',fc='#3b3f45',ec=INK)); ax.add_patch(Rectangle((-62,-50),12,100,fc='#d9dce0',ec=INK)); ax.text(-86,0,'driver',color='white',ha='center',va='center',fontsize=14)
    if not curved:
        o=np.array([[-50,20],[-38,24],[-24,52],[-8,72],[8,80],[30,82]]); ax.fill(np.r_[o[:,0],o[::-1,0]],np.r_[o[:,1],-o[::-1,1]],fc=TL,ec=TEAL,lw=2.6); ax.text(-8,0,'waveshaper',ha='center',va='center',fontsize=16,fontweight='semibold',color='#14566b'); ax.plot([30,30],[-82,82],color=OR,lw=4.5)
        for y in np.linspace(-70.3,70.3,13): ax.plot([44,140],[y,y],color=PLT,lw=3.4,solid_capstyle='round')
        for y in (82,-82): ax.plot([30,152],[y,y],color=PLT,lw=5.5)
        for x in (164,178,192): ax.plot([x,x],[-80,80],color=OR,lw=2.2,ls=(0,(4,3)))
        ax.text(30,-90,'flat front',fontsize=15,color=OR,ha='center',va='top',fontweight='semibold'); ax.text(206,0,'Stays flat up and down.\nFrom one box that is a\nnarrow beam at the top end.',fontsize=16,color=OR,va='center',fontweight='semibold',linespacing=1.35)
    else:
        R,x0=110,-80; a=np.radians(25); f=lambda r,th:(x0+r*np.cos(th),r*np.sin(th)); th=np.linspace(-a,a,60); xs,ys=f(R,th); up=np.array([[-50,18],[-38,21],[-20,30],[0,40]]); ax.fill(np.r_[up[:,0],xs[::-1],up[::-1,0]],np.r_[up[:,1],ys[::-1],-up[::-1,1]],fc=TL,ec=TEAL,lw=2.6); ax.text(-11,0,'waveshaper',ha='center',va='center',fontsize=16,fontweight='semibold',color='#14566b'); ax.plot(xs,ys,color=OR,lw=4.5)
        for q in np.radians(np.linspace(-25,25,11)[1:-1]): (u0,v0),(u1,v1)=f(R+12,q),f(R+76,q); ax.plot([u0,u1],[v0,v1],color=PLT,lw=3.4,solid_capstyle='round')
        for sg in (1,-1):
            (u0,v0),(u1,v1)=f(R,a),f(R+92,a); g=np.linspace(0,np.radians(120),40); r=22; ax.plot(np.r_[u0,u1+r*(np.sin(a+g)-np.sin(a))],sg*np.r_[v0,v1+r*(np.cos(a)-np.cos(a+g))],color='#8d949d',lw=6.5,solid_capstyle='round')
        for r in (196,209,222): xs,ys=f(r,th*.97); ax.plot(xs,ys,color=OR,lw=2.2,ls=(0,(4,3)))
        ax.text(12,-62,'curved front',fontsize=15,color=OR,ha='center',va='top',fontweight='semibold'); ax.text(172,0,'Already curved: spreads\n50° up and down.\nPlates then add the 80°\nside to side.',fontsize=16,color=OR,va='center',fontweight='semibold',linespacing=1.35)
fig=plt.figure(figsize=(14,17.2)); side(fig.add_axes([0,.5,1,.5]),False,"Celestion's version, from the side",'Flat wave out of the slot, plates stacked level. Made for line arrays.'); side(fig.add_axes([0,0,1,.5]),True,'What I think ours needs, from the side','The same kind of teal part, but its slot is curved to 50°, and the plates fan out on that curve. Not to scale.')
fig.savefig(S+'/3_theirs_and_ours.png',dpi=110); print('ok')
