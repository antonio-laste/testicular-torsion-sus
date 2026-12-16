"""Sensitivity analysis: GEE model excluding infants (<1 year).
Usage: python 06_sensitivity_no_infants.py torcao_sih_2008_2025.csv torcao_sp_atos.csv
"""
import sys, numpy as np, pandas as pd, statsmodels.api as sm, statsmodels.formula.api as smf
from importlib import util
spec = util.spec_from_file_location("a", str(__import__("pathlib").Path(__file__).with_name("03_main_analysis.py"))); a = util.module_from_spec(spec); spec.loader.exec_module(a)
d, f = a.load_data(sys.argv[1], sys.argv[2])
x=d[d.age_group!="<1"].copy(); x["age_group"]=x.age_group.cat.remove_unused_categories()
g=smf.gee("orchiectomy ~ C(age_group, Treatment('12-17')) + C(region, Treatment('Southeast')) + outside_municipality + C(hosp_vol_cat, Treatment('>=12/yr')) + I(year-2008)",groups="CNES",data=x,family=sm.families.Binomial(),cov_struct=sm.cov_struct.Exchangeable()).fit()
print(len(x)); print(pd.DataFrame({"OR":np.exp(g.params),"lo":np.exp(g.conf_int()[0]),"hi":np.exp(g.conf_int()[1])}).round(2))
