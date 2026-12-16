"""Supplementary analyses: orchiectomy by state of hospitalization (results/uf.csv), interrupted time series 2012-2025
(results/its_2012.csv), GEE restricted to 2011-2025 (results/model_or_2011.csv), composition of multiple-surgery AIHs.
Usage: python 04_supplementary_analyses.py torcao_sih_2008_2025.csv torcao_sp_atos.csv results
"""
import sys, numpy as np, pandas as pd, statsmodels.api as sm, statsmodels.formula.api as smf

from importlib import util
spec = util.spec_from_file_location("a", str(__import__("pathlib").Path(__file__).with_name("03_main_analysis.py"))); a = util.module_from_spec(spec); spec.loader.exec_module(a)
d, f = a.load_data(sys.argv[1], sys.argv[2]); out = sys.argv[3]
# composition by main billed procedure
d["grp"] = np.where(d.PROC_REA.isin(["0415010012","0415020034"]), "multiple", np.where(d.PROC_REA.isin(a.SALVAGE + [a.ORCHIECTOMY]), "single", "other"))
print(d.groupby("grp").orchiectomy.agg(["size","mean"]).round(3))
# UF
uf = d.groupby("ARQ_UF").orchiectomy.agg(n="size", pct="mean"); uf["pct"] = (100*uf.pct).round(1); uf.sort_values("pct").to_csv(f"{out}/uf.csv"); print(uf.sort_values("pct").to_string())
# Interrupted time series, 2012-2025 (after the coding transition)
mo = d[d.dt >= "2012-01-01"].groupby(d.dt.dt.to_period("M")).orchiectomy.agg(n="size", y="sum")
mo = mo.reindex(pd.period_range("2012-01","2025-12",freq="M"), fill_value=0).reset_index(names="m")
mo["t"]=np.arange(len(mo)); mo["pand"]=((mo.m>=pd.Period("2020-03"))&(mo.m<=pd.Period("2021-12"))).astype(int); mo["post"]=(mo.m>=pd.Period("2022-01")).astype(int)
mo["sin"],mo["cos"]=np.sin(2*np.pi*mo.m.dt.month/12),np.cos(2*np.pi*mo.m.dt.month/12); mo["prop"]=mo.y/mo.n
its=smf.glm("prop ~ t + pand + post + sin + cos",data=mo,family=sm.families.Binomial(),var_weights=mo.n).fit(scale="X2")
vol=smf.glm("n ~ t + pand + post + sin + cos",data=mo,family=sm.families.Poisson()).fit(scale="X2")
r=[]
for nm,m in [("orchiectomy_odds",its),("volume_rate",vol)]:
    for t in ["pand","post"]: r.append([nm,t,*np.exp([m.params[t],*m.conf_int().loc[t]])])
r=pd.DataFrame(r,columns=["model","term","ratio","lo","hi"]).round(3); r.to_csv(f"{out}/its_2012.csv",index=False); print(r)
# GEE restricted to 2011-2025
m_df=d[(d.year>=2011)].dropna(subset=["age_group","region","hosp_vol_cat"])
g=smf.gee("orchiectomy ~ C(age_group, Treatment('12-17')) + C(region, Treatment('Southeast')) + outside_municipality + C(hosp_vol_cat, Treatment('>=12/yr')) + I(year-2011)",groups="CNES",data=m_df,family=sm.families.Binomial(),cov_struct=sm.cov_struct.Exchangeable()).fit()
o=pd.DataFrame({"OR":np.exp(g.params),"lo":np.exp(g.conf_int()[0]),"hi":np.exp(g.conf_int()[1])}).round(3); o.to_csv(f"{out}/model_or_2011.csv"); print(o)
print("LOS median by outcome", d.groupby("orchiectomy").los.median().to_dict(), "deaths", int(d.death.sum()))
print("overall", len(d), d.orchiectomy.mean().round(4), "2011+", d[d.year>=2011].orchiectomy.mean().round(4))
