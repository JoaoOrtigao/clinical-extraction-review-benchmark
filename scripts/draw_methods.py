from pathlib import Path
from matplotlib import pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(__file__).resolve().parents[1] / "figures"
OUT.mkdir(exist_ok=True)
plt.rcParams.update({"font.family":"DejaVu Sans", "svg.fonttype":"none"})
fig, ax = plt.subplots(figsize=(10,7), dpi=180)
fig.patch.set_facecolor("#f4f7fb")
ax.set(xlim=(0,100),ylim=(0,70))
ax.set_position([0,0,1,1]); ax.axis("off")
ink="#162842"; muted="#485c73"; line="#7891aa"
def label(x,y,text,sz=10,color=ink,weight="normal",ha="center"):
    ax.text(x,y,text,fontsize=sz,color=color,fontweight=weight,ha=ha,va="center")
def box(x,y,w,h,title,sub,fc="#ffffff", ec="#b8c9db"):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.32,rounding_size=1.4",facecolor=fc,edgecolor=ec,linewidth=1.2,zorder=3))
    label(x+w/2,y+h*.66,title,12,weight="bold")
    label(x+w/2,y+h*.30,sub,9.1,color=muted)
def path(x1,y1,x2,y2,arrow=False):
    if arrow:
        ax.add_patch(FancyArrowPatch((x1,y1),(x2,y2),arrowstyle="-|>",mutation_scale=13,color=line,linewidth=1.45,zorder=2))
    else:
        ax.plot((x1,x2),(y1,y2),color=line,lw=1.45,zorder=2)
label(5,66.5,"METHODS  /  STUDY DESIGN",10,"#485c73","bold","left")
label(5,62.5,"From clinical extraction to self-review",22,ink,"bold","left")
box(21,51,58,7.3,"112 synthetic FHIR records × 4 models","Extract age, hypertension history, and type 2 diabetes history.")
path(50,51,50,49.3); path(26,49.3,74,49.3); path(26,49.3,26,47.5,True); path(74,49.3,74,47.5,True)
label(4.7,46.8,"01",12,"#485c73","bold","left")
label(4.7,44.5,"EXTRACT",7.6,"#485c73","bold","left")
box(13,39.5,26,7.6,"Minimal prompt","448 original answers","#eef1f4","#586575")
box(61,39.5,26,7.6,"Detailed prompt","448 original answers","#edf3fd","#4368a5")
path(26,39.3,26,37.2); path(74,39.3,74,37.2); path(26,37.2,74,37.2); path(50,37.2,50,35.9,True)
box(19,29.1,62,6.5,"Save 896 original answers","For each answer, keep its source record and send both to each review.")
path(50,28.8,50,27.3); path(26,27.3,74,27.3); path(26,27.3,26,25.9,True); path(74,27.3,74,25.9,True)
label(4.7,24.8,"02",12,"#485c73","bold","left")
label(4.7,22.5,"REVIEW",7.6,"#485c73","bold","left")
box(13,18.4,26,7.2,"Generic review","896 independent calls","#fff2e5","#a64b00")
box(61,18.4,26,7.2,"Detailed review","896 independent calls","#edf3fd","#4368a5")
label(50,22.2,"Neither review sees\nthe other’s output.",8.8,muted)
path(26,18.1,26,15.9); path(74,18.1,74,15.9); path(26,15.9,74,15.9); path(50,15.9,50,14.4,True)
box(15,6.7,70,7.4,"Score each review against its own original answer","Same reference standard before and after: compare values/status and citations.")
label(50,3.25,"1,792 review calls  •  16 review groups (4 models × 2 extraction prompts × 2 review prompts)",9.2,muted)
for ext in ("png","svg"):
    fig.savefig(OUT / ("study-workflow."+ext), facecolor=fig.get_facecolor())
