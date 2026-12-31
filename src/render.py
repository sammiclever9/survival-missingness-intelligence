"""Render report graphics and self-contained interactive studio from validated aggregate results."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
def main():
    r=json.loads((ROOT/"outputs/results.json").read_text())
    out=ROOT/"docs";out.mkdir(exist_ok=True);templates=ROOT/"templates"
    for name,source in [("index.html","hub.html"),("studio.html","studio.html")]:
        html=(templates/source).read_text().replace("@@CSS@@",(templates/"style.css").read_text()).replace(
            "@@JSON@@",json.dumps(r,separators=(",",":"),allow_nan=False))
        (out/name).write_text(html)
    plt.rcParams.update({"font.family":"DejaVu Sans","axes.spines.top":False,"axes.spines.right":False,
                         "axes.edgecolor":"#9faeac","text.color":"#1c2946","xtick.color":"#4a6270","ytick.color":"#4a6270"})
    fig,axes=plt.subplots(1,2,figsize=(12,5.4),gridspec_kw={"width_ratios":[1,1]})
    fig.patch.set_facecolor("#fffefa")
    fig.subplots_adjust(left=.07,right=.97,bottom=.23,top=.72,wspace=.52)
    fig.text(.07,.918,"FOLLOW-UP LENS  /  HISTORICAL ONCOLOGY COHORT",fontsize=10,color="#007971",weight="bold")
    fig.text(.07,.815,"More records. A similar estimate.",fontfamily="DejaVu Serif",fontsize=26)
    ax,bx=axes
    for a in axes:a.set_facecolor("#fffefa");a.grid(axis="x",color="#e3e9e3",linewidth=.7);a.set_axisbelow(True)
    g=r["groups"]["Full cohort"];grid=np.array(g["grid"]);x,s,lo,hi=grid.T
    ax.fill_between(x,lo,hi,color="#cae7db");ax.plot(x,s,color="#007971",lw=2.5)
    ax.set(xlim=(0,540),ylim=(0,1.03),xticks=[0,90,180,270,365,450,540],xlabel="Follow-up (days)")
    ax.yaxis.set_major_formatter(PercentFormatter(1,decimals=0));ax.set_title("A   Survival probability",loc="left",fontsize=13,fontweight="bold",pad=12)
    v=g["landmarks"][4];ax.scatter([v["day"]],[v["survival"]],s=42,c="#a5452f",zorder=3)
    ax.annotate("40.9% at one year",xy=(365,v["survival"]),xytext=(160,.19),fontsize=10,
                arrowprops=dict(arrowstyle="-",color="#a5452f"),color="#783c29")
    rr=[m for m in r["models"] if m["term"]==r["terms"][3]]
    for i,m in enumerate(rr):
        j=3-i;bx.errorbar(m["hr"],j,xerr=[[m["hr"]-m["lower"]],[m["upper"]-m["hr"]]],fmt="o",
                          color="#007971" if i==1 else "#3e526a",ms=6,capsize=3,lw=1.8)
    bx.set(ylim=(-.6,3.6),xlim=(.84,1.14),yticks=[3,2,1,0],yticklabels=["Complete cases","Imputed: MAR","Missing × 0.8","Missing × 1.2"],
           xlabel="Adjusted hazard ratio per 250 kcal")
    bx.axvline(1,ls="--",c="#a5452f",lw=1)
    bx.set_title("B   Missing-data sensitivity",loc="left",fontsize=13,fontweight="bold",pad=12)
    fig.text(.07,.065,"A: 15-day estimates; band = pointwise 95% CI.   B: intervals = 95% CIs; only imputed values vary in the two sensitivity scenarios.",fontsize=9,color="#475971")
    fig.text(.07,.026,"Source: North Central Cancer Treatment Group, R survival::lung. Independent descriptive and associational analysis; not clinical advice.",fontsize=9,color="#475971")
    fig.savefig(out/"findings.png",dpi=160);plt.close(fig)

if __name__=="__main__":main()
