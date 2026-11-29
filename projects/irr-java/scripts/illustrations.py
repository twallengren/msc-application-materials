"""Non-data figures for the report: solver flowchart and existence-bound sketch. Writes to report/generated.
No benchmark data is used; run directly (analyze.py does not call it)."""
import math,os,tempfile
from pathlib import Path
os.environ.setdefault('MPLCONFIGDIR',str(Path(tempfile.gettempdir())/'irr-mpl-cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np

OUT=Path(__file__).resolve().parents[1]/'report/generated'
HUE='#176b87'
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
def save(fig,name):
    meta={'CreationDate':None,'ModDate':None,'Producer':None}
    fig.savefig(OUT/(name+'.pdf'),metadata=meta);fig.savefig(OUT/(name+'.png'),dpi=180);plt.close(fig)

# ---------- flowchart ----------
fig=plt.figure(figsize=(7.4,7.6));ax=fig.add_axes([0,0,1,1]);ax.set_xlim(0,100);ax.set_ylim(0,100);ax.axis('off')
BOX={}
def box(key,cx,cy,w,h,text,kind='step',fs=7.5):
    fc={'step':'#ffffff','term':'#e3eef2','note':'#f3f3f3'}[kind]
    ls='--' if kind=='note' else '-'
    ax.add_patch(FancyBboxPatch((cx-w/2,cy-h/2),w,h,boxstyle='round,pad=0,rounding_size=1.6',fc=fc,ec='#0b3a4a' if kind!='note' else '0.45',lw=1.1 if kind=='term' else .8,ls=ls))
    ax.text(cx,cy,text,ha='center',va='center',fontsize=fs,linespacing=1.25)
    BOX[key]=(cx,cy,w,h)
def edge(key,side):
    cx,cy,w,h=BOX[key]
    return {'t':(cx,cy+h/2),'b':(cx,cy-h/2),'l':(cx-w/2,cy),'r':(cx+w/2,cy)}[side]
def arrow(a,sa,b,sb,label=None,lpos=None,ls='-',dx=1.0,dy=0.0,ha='left'):
    p,q=edge(a,sa),edge(b,sb)
    ax.annotate('',xy=q,xytext=p,arrowprops=dict(arrowstyle='-|>',color='0.15',lw=.9,ls=ls,shrinkA=0,shrinkB=0,mutation_scale=9))
    if label:
        mx,my=(p[0]+q[0])/2+dx,(p[1]+q[1])/2+dy
        ax.text(mx,my,label,fontsize=6.8,style='italic',ha=ha,va='center',bbox=dict(fc='white',ec='none',pad=.8))

ax.text(21,97.5,'Historical (L0)',ha='center',fontsize=10,fontweight='bold')
ax.text(74,97.5,'Optimized (L8) and extended (L11)',ha='center',fontsize=10,fontweight='bold')
ax.plot([48,48],[3,99],color='0.6',lw=.7,ls=':')

# left column
box('h1',21,90,38,8,'Three-pass preparation\nboxed pairs, Dietz guess')
box('h2',21,76,40,13,'Brent in rate space\non [0, 1000] or [$-$0.999, 0]\n`Math.pow` per flow, $\\leq$200 evaluations,\nrounded down to 6 decimals'.replace('`',''))
box('h3',21,57,38,9,'Newton from 10%\nautomatic differentiation, $\\leq$200 evaluations')
box('h4',21,42,22,9,'Last flow and total\nreturn opposite signs?')
box('h5',21,26,38,8,'If first flow and total return have opposite signs:\nBrent on $x=1/(1+r)$ over [0, 1]')
box('h6',21,11,24,6,'No result','term')
box('h7',41,42,9,7,'Return\n$-$100%','term')
arrow('h1','b','h2','t')
arrow('h2','b','h3','t','no sign change,\nor guess outside the bracket',dy=0,dx=1.5)
arrow('h3','b','h4','t','fails',dx=1.5)
arrow('h4','r','h7','l','yes',dx=0,dy=3.6,ha='center')
arrow('h4','b','h5','t','no',dx=1.5)
arrow('h5','b','h6','t','no sign change',dx=1.5)
ax.text(21,3.5,'A step that converges returns its root.',ha='center',fontsize=7,style='italic',color='0.3')

# right column
box('o1',74,90,36,8,'One-pass digest\nprimitive arrays, integer days')
box('o2',74,78,36,7,'Existence analysis\n(analytic bounds)')
Y=64
box('o3',57,Y,14,8,'root\nguaranteed')
box('o4',71,Y,10,6,'zero','term')
box('o5',83,Y,12,8,'no\nsolution','term')
box('o6',94,Y,10,8,'not\nguaranteed')
for k in ('o3','o4','o5','o6'):arrow('o2','b',k,'t')
ax.text(77,56.5,'terminal, no evaluations',ha='center',fontsize=6.8,style='italic',color='0.3')
box('o7',57,50,22,11,'Newton in $\\phi$\n$\\leq$30 iterations\nfrom Padé guess\n(gated up to L9)')
box('o8',57,31,22,9,'Brent on the\nanalytic bracket')
box('o9',94,50,11,11,'Newton\nalone,\n$\\leq$200\niterations')
box('o10',82,33,22,13,'L11: a step beyond the\nbound switches to\nNewton on $\\log(P/N)$','note')
arrow('o3','b','o7','t')
arrow('o7','b','o8','t','fails or\nrejected by gate',dx=1.5)
arrow('o6','b','o9','t')
ax.plot([edge('o10','t')[0],edge('o7','r')[0]],[edge('o10','t')[1],edge('o7','r')[1]],color='0.45',lw=.8,ls=':')
save(fig,'flowchart')

# ---------- existence-bound sketch ----------
# Illustrative example (not measured data): D = 365 days; flows -100 at day 0, +30 at day 30, +40 at day 180, +60 at day 365.
# phi = log(1+r) over the whole period, t_i = day_i/365, F(phi) = sum C_i exp(-t_i phi).
# Opposing (positive) flows total S_f = 130, the nearest at g_f = 30 days, so E(phi) = -100 + 130 exp(-phi g_f/D) >= F(phi) for
# phi >= 0, and E crosses zero at phi_upper = (D/g_f) log(1.3).
D=365.;days=np.array([0,30,180,365.]);C=np.array([-100,30,40,60.]);t=days/D
F=lambda p:np.sum(C*np.exp(-np.multiply.outer(np.atleast_1d(p),t)),axis=-1)
S_f,g_f=130.,30.
E=lambda p:-100+S_f*np.exp(-p*g_f/D)
lo,hi=0.,5.
for _ in range(80):
    mid=(lo+hi)/2
    if F(mid)[0]>0:lo=mid
    else:hi=mid
root=(lo+hi)/2;upper=D/g_f*math.log(1.3)
assert abs(F(root)[0])<1e-9 and abs(E(upper))<1e-9 and np.all(E(np.linspace(0,4.5,500))>=F(np.linspace(0,4.5,500))-1e-12)
fig,ax=plt.subplots(figsize=(4.4,3.0))
p=np.linspace(-.5,4.5,500);pe=p[p>=0]
ax.axvspan(upper,4.5,color='0.9',lw=0)
ax.axhline(0,color='0.4',lw=.7)
ax.plot(p,F(p),color='#0b3a4a',lw=1.6,label=r'$F(\phi)$')
ax.plot(pe,E(pe),color=HUE,lw=1.4,ls='--',label=r'bound envelope $E(\phi)$')
ax.axvline(root,color='0.35',lw=.8,ls=':');ax.axvline(upper,color='0.35',lw=.8,ls=':')
ax.plot([root],[0],'o',color='#0b3a4a',ms=4)
ax.set_ylim(-90,90);ax.set_xlim(-.5,4.5)
ax.text(root+.06,72,rf'root $\phi^*\approx{root:.2f}$',fontsize=8,ha='left')
ax.text(upper-.06,72,rf'$\phi_{{upper}}\approx{upper:.2f}$',fontsize=8,ha='right')
ax.text((upper+4.5)/2,30,'$F<0$\nguaranteed',fontsize=8,ha='center')
ax.set_xlabel(r'$\phi=\log(1+r)$ over the whole period');ax.set_ylabel('Net present value')
ax.legend(frameon=False,fontsize=8,loc='lower left')
fig.tight_layout();save(fig,'existence')
print('Wrote flowchart and existence in',OUT)
