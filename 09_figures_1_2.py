"""Figure 1 (annual volume and orchiectomy proportion) and Figure 2 (map by state of hospitalization).
Needs results/annual.csv, results/uf.csv and a GeoJSON of Brazilian states with a "sigla" property saved as
br_states.geojson (IBGE state boundaries, e.g. exported from the geobr package). Usage: python 09_figures_1_2.py
"""
import json, sys, pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from matplotlib.collections import PatchCollection
R="results"; F="figures"
import os; os.makedirs(F, exist_ok=True)
a=pd.read_csv(f"{R}/annual.csv"); a["pct"]=100*a.y/a.n
fig,ax=plt.subplots(figsize=(7,4),dpi=300); ax2=ax.twinx()
ax2.bar(a.year,a.n,color="#d9d9d9",width=0.7,label="Surgical admissions (n)"); ax2.set_ylabel("Surgical admissions, n")
ax.plot(a.year,a.pct,color="#1f4e79",marker="o",lw=2,label="Orchiectomy (%)"); ax.set_ylabel("Orchiectomy, %"); ax.set_ylim(0,100)
ax.set_zorder(ax2.get_zorder()+1); ax.patch.set_visible(False); ax.axvspan(2020.2,2021.95,color="#f4cccc",alpha=.5,zorder=0)
ax.text(2021.05,93,"COVID-19",ha="center",fontsize=8); ax.set_xlabel("Year of admission"); ax.set_xticks(range(2008,2026,2))
for s in ["top"]: ax.spines[s].set_visible(False); ax2.spines[s].set_visible(False)
h1,l1=ax.get_legend_handles_labels(); h2,l2=ax2.get_legend_handles_labels(); ax.legend(h1+h2,l1+l2,loc="lower right",frameon=False,fontsize=8)
plt.tight_layout(); plt.savefig(f"{F}/figure1_trend.png"); plt.close()
uf=pd.read_csv(f"{R}/uf.csv").set_index("ARQ_UF")
g=json.load(open("br_states.geojson")); cmap=plt.get_cmap("Reds"); norm=matplotlib.colors.Normalize(35,85)
fig,ax=plt.subplots(figsize=(7,6.5),dpi=300)
def centroid(xy):
    x,y=xy[:,0],xy[:,1]; a=x*np.roll(y,-1)-np.roll(x,-1)*y; A=a.sum()/2
    return ((x+np.roll(x,-1))*a).sum()/(6*A), ((y+np.roll(y,-1))*a).sum()/(6*A)
OUT={"RN":(-31.5,-4.5),"PB":(-31.5,-6.6),"PE":(-31.5,-8.7),"AL":(-31.5,-10.8),"SE":(-31.5,-12.9),
     "DF":(-31.5,-15.5),"ES":(-31.5,-19.0),"RJ":(-31.5,-22.5)}
for f in g["features"]:
    s=f["properties"]["sigla"]; v=uf.loc[s,"pct"]; geom=f["geometry"]
    polys=geom["coordinates"] if geom["type"]=="MultiPolygon" else [geom["coordinates"]]
    for p in polys:
        ax.add_patch(Polygon(np.array(p[0]),closed=True,fc=cmap(norm(v)),ec="white",lw=.5))
    cx,cy=centroid(np.array(max(polys,key=lambda p:len(p[0]))[0],dtype=float))
    if s=="AC": cx,cy=-70.3,-9.6
    if s in OUT:
        tx,ty=OUT[s]; ax.annotate(f"{s} {v:.0f}%",(cx,cy),(tx,ty),fontsize=6,ha="left" if tx>cx else "center",va="center",
            arrowprops=dict(arrowstyle="-",lw=.4,color="0.3"))
    else:
        ax.text(cx,cy,f"{s}\n{v:.0f}%",ha="center",va="center",fontsize=6,color="white" if v>65 else "black")
ax.autoscale(); ax.set_xlim(-74.5,-26); ax.set_aspect("equal"); ax.axis("off")
sm=plt.cm.ScalarMappable(cmap=cmap,norm=norm); ax.set_xlim(-74.5,-26); cb=plt.colorbar(sm,ax=ax,orientation="horizontal",shrink=.55,pad=0.02,aspect=30); cb.set_label("Orchiectomy, % of torsion surgeries")
plt.tight_layout(); plt.savefig(f"{F}/figure2_map.png"); plt.close()
print("ok")
