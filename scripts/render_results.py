from pathlib import Path
from collections import Counter
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

root = Path(__file__).resolve().parents[1]
data = list(csv.DictReader((root/"results/review_summary.csv").open()))
all_rows = [r for r in data if r["field"]=="all"]
index = {(r["model"],r["baseline"],r["review"]):r for r in all_rows}
assert len(data)==64 and len(index)==16
assert sum(int(r["requests"]) for r in all_rows)==1792
assert sum(int(r["valid_json"]) for r in all_rows)==1791
assert all(int(r["fields"])==336 for r in all_rows)
def score(m,b,v,key): return int(index[m,b,v]["strict_"+key])
def delta(m,b,v): return score(m,b,v,"after")-score(m,b,v,"before")
assert all(delta(m,b,v)==score(m,b,v,"fixed")-score(m,b,v,"broke") for m,b,v in index)
baselines = ("minimal","detailed")
reviews = ("generic","detailed")
assert all(score(m,b,"generic","before")==score(m,b,"detailed","before") for m in "ABCD" for b in baselines)
ds=[delta(m,b,"detailed") for m in "ABCD" for b in baselines]
assert Counter((x>0)-(x<0) for x in ds)=={-1:3,0:3,1:2}
assert sum(score(m,b,"detailed","after")>score(m,b,"generic","after") for m in "ABCD" for b in baselines)==6
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10.5,"svg.fonttype":"none",
 "axes.spines.top":False,"axes.spines.right":False,"text.color":"#162842"})
names=["Llama 3.1 8B","Qwen2.5 7B","MedGemma 2 26B","GPT-OSS 20B"]
PROMPT_COLORS = {"minimal": "#586575", "generic": "#a64b00", "detailed": "#4368a5"}
METRIC_COLORS = {"value": "#007d83", "strict": "#79509a"}
def save(f,n):
 for ext in ("png","svg"):
  f.savefig(root/"figures"/f"{n}.{ext}",dpi=175,bbox_inches="tight",facecolor="white")
 plt.close(f)
def grid(ax,axis):
 ax.set_axisbelow(True); ax.grid(axis=axis,color="#e0e7ef")
f,ax=plt.subplots(figsize=(9,4.1),layout="constrained")
for i,b in enumerate(baselines):
 vals=[score(m,b,"generic","before")/3.36 for m in "ABCD"]
 bars=ax.bar(np.arange(4)+(i-.5)*.34,vals,.31,color=PROMPT_COLORS[b],label=f"{b.capitalize()} prompt")
 ax.bar_label(bars,labels=[f"{v:.1f}%" for v in vals],padding=3)
ax.set(xticks=range(4),xticklabels=names,ylim=(0,114),ylabel="Fully correct fields (%)")
ax.set_yticks(range(0,101,25));grid(ax,"y");ax.legend(frameon=False,ncol=2,loc="upper left")
ax.set_title("Detailed instructions improved initial extraction in all four models",loc="left",fontweight="bold")
save(f,"initial-extraction")
f,axes=plt.subplots(1,2,figsize=(11.5,5),sharey=True,layout="constrained")
for ax,b in zip(axes,baselines):
 for i,v in enumerate(reviews):
  vals=[delta(m,b,v)/3.36 for m in "ABCD"]
  yy=np.arange(4)+(i-.5)*.32
  ax.barh(yy,vals,.27,color=PROMPT_COLORS[v],label=f"{v.capitalize()} review")
  for y,x in zip(yy,vals):
   ax.text(x+(.55 if x>=0 else -.55),y,f"{x:+.1f}" if x else "0.0",va="center",ha="left" if x>=0 else "right",fontsize=9)
 ax.set(xlim=(-34,11),yticks=range(4),yticklabels=names,xlabel="Change vs. original (percentage points)")
 ax.set_title(f"{b.capitalize()} initial prompt",loc="left",fontweight="bold")
 ax.axvline(0,color="#687889",lw=1);grid(ax,"x")
axes[0].invert_yaxis();axes[0].legend(frameon=False,loc="lower left",ncol=2)
f.suptitle("Self-review could improve or degrade the same extraction task",x=.01,ha="left",fontweight="bold",fontsize=15)
save(f,"self-review-effects")
f,axs=plt.subplots(1,2,figsize=(10,4.25),sharey=True,layout="constrained")
for ax,(b,v) in zip(axs,(("detailed","generic"),("minimal","detailed"))):
 r=next(r for r in data if (r["model"],r["baseline"],r["review"],r["field"])==("C",b,v,"age_years"))
 for i,(field,name) in enumerate((("value","Correct age"),("strict","Correct age and citations"))):
  vals=[100*int(r[f"{field}_{when}"])/112 for when in ("before","after")]
  bars=ax.bar(np.arange(2)+(i-.5)*.32,vals,.29,color=METRIC_COLORS[field],label=name)
  ax.bar_label(bars,labels=[f"{x:.1f}%" for x in vals],padding=3)
 ax.set(xticks=range(2),xticklabels=["Original","After review"],ylim=(0,114))
 ax.set_title(f"{b.capitalize()} extraction + {v} review",fontsize=11,loc="left",fontweight="bold");grid(ax,"y")
axs[0].set_ylabel("Age fields correct (%)")
axs[0].set_yticks(range(0,101,25));axs[0].legend(frameon=False,loc="upper right",fontsize=9)
f.suptitle("MedGemma: separating correct ages from correct citations",x=.01,ha="left",fontweight="bold",fontsize=15)
save(f,"medgemma-age")
print("Verified 64 aggregate rows, 16 review groups, 1,792 calls, and score identities. Rendered three results figures.")
