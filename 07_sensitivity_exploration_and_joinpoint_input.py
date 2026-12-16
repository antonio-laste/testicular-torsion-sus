import sys, numpy as np, pandas as pd, statsmodels.api as sm, statsmodels.formula.api as smf, warnings
warnings.filterwarnings("ignore")
from importlib import util
spec = util.spec_from_file_location("a", str(__import__("pathlib").Path(__file__).with_name("03_main_analysis.py"))); a = util.module_from_spec(spec); spec.loader.exec_module(a)
rd, spp, out = sys.argv[1], sys.argv[2], "results"
# 1) joinpoint input
d, f = a.carregar(rd, spp)
rows=[]
for reg, g in [("Brazil", d)] + list(d.groupby("region")):
    t = g.groupby("year").orchiectomy.agg(surgeries="size", orchiectomies="sum").reset_index()
    t.insert(0,"region",reg); rows.append(t)
j = pd.concat(rows); j["percent"]=(100*j.orchiectomies/j.surgeries).round(3)
j["se_percent"]=(100*np.sqrt((j.orchiectomies/j.surgeries)*(1-j.orchiectomies/j.surgeries)/j.surgeries)).round(4)
j.to_csv(f"{out}/joinpoint_input_NCI.csv", index=False); print(j.head(3))
# 2) raw flow + exploration sensitivity
r = pd.read_csv(rd, dtype=str); r["PROC_REA"]=r.PROC_REA.str.strip(); r["DIAG_PRINC"]=r.DIAG_PRINC.str.strip().str.upper()
print("rd total", len(r), "unique AIH", r.N_AIH.nunique())
n = r[r.DIAG_PRINC.str.startswith("N44", na=False)].drop_duplicates("N_AIH").copy(); print("N44", len(n))
sp = pd.read_csv(spp, dtype=str, usecols=["SP_NAIH","SP_ATOPROF"]); atos = sp.groupby("SP_NAIH").SP_ATOPROF.agg(set)
n["sp"]=n.N_AIH.isin(atos.index); print("SP found", n.sp.sum())
A = n.N_AIH.map(lambda x: atos.get(x,set()))
def has(c): return A.map(lambda s: bool(s & set(c))) | n.PROC_REA.isin(c)
n["o"]=has([a.PERDA]); n["s"]=has(a.SALV)&~n.o; n["e"]=has([a.EXPL])&~n.o&~n.s
n["dt"]=pd.to_datetime(n.DT_INTER, format="%Y%m%d", errors="coerce"); n["yr"]=n.dt.dt.year
n["cat"]=np.select([n.o,n.s,n.e],["orch","salv","expl_only"],"other")
print(n.groupby("cat").size())
w = n[n.yr.between(2008,2025)]
print("in range by cat", w.groupby("cat").size().to_dict())
# other proc codes among 'other'
print(w[w.cat=="other"].PROC_REA.value_counts().head(8))
o,s,e = (w.cat=="orch").sum(),(w.cat=="salv").sum(),(w.cat=="expl_only").sum()
print("main", round(100*o/(o+s),1), "with expl as salvage", round(100*o/(o+s+e),1), "n", o+s+e)
x = w[w.cat!="other"].copy(); x["orch"]=(x.cat=="orch").astype(int)
by = x[x.yr>=2011].groupby("yr").orch.mean().round(3); print(by.to_dict())
