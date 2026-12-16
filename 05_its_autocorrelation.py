"""Residual autocorrelation of the 2012-2025 interrupted time series (Durbin-Watson, Ljung-Box) and Newey-West
(HAC, 12 lags) estimates reported in the manuscript.
Usage: python 05_its_autocorrelation.py torcao_sih_2008_2025.csv torcao_sp_atos.csv [results]
"""
import sys, numpy as np, pandas as pd, statsmodels.api as sm, statsmodels.formula.api as smf
from importlib import util
from statsmodels.stats.stattools import durbin_watson
from statsmodels.stats.diagnostic import acorr_ljungbox
spec = util.spec_from_file_location("a", str(__import__("pathlib").Path(__file__).with_name("03_main_analysis.py"))); a = util.module_from_spec(spec); spec.loader.exec_module(a)
d, f = a.load_data(sys.argv[1], sys.argv[2])
out = sys.argv[3] if len(sys.argv) > 3 else "results"; rows = []
print("missing age,region,vol:", d.age_group.isna().sum(), d.region.isna().sum(), d.hosp_vol_cat.isna().sum(), len(d))
mo = d[d.dt >= "2012-01-01"].groupby(d.dt.dt.to_period("M")).orchiectomy.agg(n="size", y="sum")
mo = mo.reindex(pd.period_range("2012-01","2025-12",freq="M"), fill_value=0).reset_index(names="m")
mo["t"]=np.arange(len(mo)); mo["pand"]=((mo.m>=pd.Period("2020-03"))&(mo.m<=pd.Period("2021-12"))).astype(int); mo["post"]=(mo.m>=pd.Period("2022-01")).astype(int)
mo["sin"],mo["cos"]=np.sin(2*np.pi*mo.m.dt.month/12),np.cos(2*np.pi*mo.m.dt.month/12); mo["prop"]=mo.y/mo.n
for nm,fam,yv,w in [("odds",sm.families.Binomial(),"prop",mo.n),("vol",sm.families.Poisson(),"n",None)]:
    m=smf.glm(f"{yv} ~ t + pand + post + sin + cos",data=mo,family=fam,var_weights=w).fit(scale="X2")
    r=m.resid_pearson; print(nm,"scale",round(m.scale,2),"DW",round(durbin_watson(r),2),"LB12 p",round(acorr_ljungbox(r,lags=[12]).lb_pvalue.iloc[0],4))
    h=smf.glm(f"{yv} ~ t + pand + post + sin + cos",data=mo,family=fam,var_weights=w).fit(cov_type="HAC",cov_kwds={"maxlags":12})
    # Newey-West (HAC, 12 lags) standard errors; reported in the manuscript
    for t in ["pand","post"]:
        e=np.exp([h.params[t],*h.conf_int().loc[t]]); print(" HAC",t,np.round(e,3)); rows.append([nm,t,*np.round(e,3),round(durbin_watson(r),2)])
pd.DataFrame(rows,columns=["model","term","ratio","lo","hi","durbin_watson"]).to_csv(f"{out}/its_2012_newey_west.csv",index=False)
