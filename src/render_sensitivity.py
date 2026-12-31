"""Render an offline scenario explorer and publication figure from aggregate results."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
INK, TEAL, WARM, MUTE, PAPER = "#1c2946", "#007971", "#a5452f", "#4e6276", "#fffefa"


def pct(x):
    return f"{x:+d}%" if x else "0%"


def svg_chart(rows):
    ticks = (.88, .94, 1, 1.06, 1.12)
    def x(value):
        return 56 + 376 * (value-.87)/.26
    parts = ['<g font-family="system-ui,sans-serif">']
    for tick in ticks:
        px=x(tick)
        parts.append(f'<line x1="{px}" x2="{px}" y1="14" y2="357" stroke="#cbd5d2"/><text x="{px}" y="380" text-anchor="middle" font-size="13" fill="{MUTE}">{tick:.2f}</text>')
    for i,r in enumerate(rows):
        y=25+i*27
        select=r["shift_pct"]==0
        parts.append(f'<g data-row="{r["shift_pct"]}"><rect x="1" y="{y-12}" width="443" height="24" rx="6" fill="#dbefe4" opacity="{int(select)}"/>'
                     f'<text x="48" y="{y+4}" text-anchor="end" font-size="14" fill="{INK}">{pct(r["shift_pct"])}</text>'
                     f'<path d="M{x(r["lower"]):.2f} {y} H{x(r["upper"]):.2f}" stroke="{TEAL}" stroke-width="2"/>'
                     f'<circle cx="{x(r["hr"]):.2f}" cy="{y}" r="{5.2 if select else 3.5}" fill="{INK}"/></g>')
    parts.append(f'<path d="M{x(1):.2f} 10 V357" stroke="{WARM}" stroke-dasharray="4 4" stroke-width="1.25" opacity=".9"/></g>')
    return ''.join(parts)


def finding(rows):
    above=[r for r in rows if r["hr"]>1]
    brackets=[(a,b) for a,b in zip(rows,rows[1:]) if (a["hr"]-1)*(b["hr"]-1)<0]
    if len(brackets)!=1 or len(above)!=1 or not all(r["ci_includes_one"] for r in rows):
        raise ValueError("Observed finding changed. Review the interpretation rather than reusing the narrative.")
    a,b=brackets[0]
    return (f"The point estimate sits just above 1 at {pct(a['shift_pct'])} ({a['hr']:.4f}) and just below it at {pct(b['shift_pct'])} ({b['hr']:.4f}). "
            f"All {len(rows)} intervals include 1. These scenarios change the direction of the point estimate, but none establishes a direction of association.")


def render(root=ROOT):
    root=Path(root)
    data=json.loads((root/"outputs/sensitivity.json").read_text())
    rows=data["scenarios"];base,=[r for r in rows if r["shift_pct"]==0]
    desc=finding(rows)
    def tr(r):
        return (f'<tr data-pct="{r["shift_pct"]}"><th scope="row">{pct(r["shift_pct"])}</th><td>{r["hr"]:.4f}</td>'
                f'<td>{r["lower"]:.3f} to {r["upper"]:.3f}</td><td>{r["lower_cap_count"]+r["upper_cap_count"]}</td></tr>')
    vals={"CSS":(root/"templates/style.css").read_text(),"DATA":json.dumps(rows,separators=(",",":")),
          "SVG":svg_chart(rows),"ROWS":"".join(map(tr,rows)),"FINDING":desc,
          "LOW":f'{data["limit_low"]:,.1f}',"HIGH":f'{data["limit_high"]:,.0f}',
          "HR":f'{base["hr"]:.3f}',"CI":f'95% CI: {base["lower"]:.3f} to {base["upper"]:.3f} (includes 1).',
          "CAPS":f'Limits capped 0 of {base["draw_values"]:,} imputed values (0.00%).'}
    html=(root/"templates/sensitivity.html").read_text()
    for key,value in vals.items():html=html.replace(f"@@{key}@@",value)
    if "@@" in html:raise ValueError("Unfilled template token")
    (root/"docs/sensitivity.html").write_text(html)
    with plt.rc_context({"font.family":"DejaVu Sans","axes.spines.top":False,"axes.spines.right":False}):
        fig,ax=plt.subplots(figsize=(9.2,5.8))
        fig.patch.set_facecolor(PAPER);ax.set_facecolor(PAPER)
        fig.subplots_adjust(left=.13,right=.95,top=.74,bottom=.24)
        fig.text(.07,.93,"FOLLOW-UP LENS    /    MISSINGNESS SENSITIVITY",fontsize=11,color=TEAL,weight="bold")
        fig.text(.07,.833,"The point estimate can switch sides.",fontsize=26,fontfamily="DejaVu Serif",color=INK)
        fig.text(.07,.748,"None of the 13 intervals excludes a hazard ratio of 1.",fontsize=13,color=MUTE)
        xs=[r["shift_pct"] for r in rows];ys=[r["hr"] for r in rows]
        ax.errorbar(xs,ys,yerr=[[r["hr"]-r["lower"] for r in rows],[r["upper"]-r["hr"] for r in rows]],
                    fmt='o',color=TEAL,lw=1.8,capsize=3,ms=5)
        ax.scatter([0],[base["hr"]],marker='D',color=INK,s=40,zorder=4)
        ax.axhline(1,color=WARM,ls="--",lw=1.2)
        ax.set_xticks(xs,[pct(p) for p in xs]);ax.tick_params(axis='x',labelsize=9)
        ax.set_yticks([.88,.94,1,1.06,1.12]);ax.set_ylim(.868,1.134)
        ax.grid(axis='y',color="#dde5df",linewidth=.7);ax.set_axisbelow(True)
        ax.set_ylabel("Adjusted hazard ratio per 250 kcal",color=INK)
        ax.set_xlabel("Shift applied only to originally missing meal calories",color=INK,labelpad=9)
        fig.text(.07,.092,"Vertical bars: pointwise 95% confidence intervals. Diamond: conditional MAR reference. Dashed line: no association.",fontsize=9,color=MUTE)
        fig.text(.07,.049,"Historical NCCTG adult cohort. Each scenario: 227 adults, 164 deaths and 40 imputations. Not a treatment comparison.",fontsize=9,color=MUTE)
        fig.savefig(root/"docs/sensitivity.png",dpi=150);plt.close(fig)


if __name__=="__main__":
    render()
