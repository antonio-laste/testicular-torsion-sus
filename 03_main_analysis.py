"""Testicular torsion in the SUS, 2008-2025: main analysis.
Usage: python 03_main_analysis.py torcao_sih_2008_2025.csv OUTPUT_FOLDER torcao_sp_atos.csv
"""
import sys, os, itertools, warnings
import numpy as np, pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
warnings.filterwarnings("ignore")

SALVAGE = ["0409040223", "0409040126", "0409040134"]  # detorsion + fixation; orchidopexies (with ICD N44)
ORCHIECTOMY, EXPLORATION = "0409040169", "0409040096"
REG = {"1": "North", "2": "Northeast", "3": "Southeast", "4": "South", "5": "Central-West"}

def load_data(path, sp_path=None):
    d = pd.read_csv(path, dtype=str)
    d["PROC_REA"] = d["PROC_REA"].str.strip()
    d["DIAG_PRINC"] = d["DIAG_PRINC"].str.strip().str.upper()
    n0 = len(d)
    d = d[d["DIAG_PRINC"].str.startswith("N44", na=False)].copy()
    if sp_path:   # classify by acts listed in SIH-SP (opens multiple-surgery AIHs)
        sp = pd.read_csv(sp_path, dtype=str, usecols=["SP_NAIH", "SP_ATOPROF"])
        atos = sp.groupby("SP_NAIH")["SP_ATOPROF"].agg(set)
        has = lambda codes: d["N_AIH"].map(lambda a: bool(atos.get(a, set()) & set(codes)))
        d["sp_found"] = d["N_AIH"].isin(atos.index)
        d["has_orch"], d["has_salv"] = has([ORCHIECTOMY]), has(SALVAGE)
        # AIH not found in SP: fall back to the main billed procedure
        d.loc[~d.sp_found, "has_orch"] = d["PROC_REA"] == ORCHIECTOMY
        d.loc[~d.sp_found, "has_salv"] = d["PROC_REA"].isin(SALVAGE)
        d = d[d.has_orch | d.has_salv].copy()
        d["orchiectomy"] = d["has_orch"].astype(int)
    else:
        d = d[d["PROC_REA"].isin(SALVAGE + [ORCHIECTOMY])].copy()
        d["orchiectomy"] = (d["PROC_REA"] == ORCHIECTOMY).astype(int)
    n1 = len(d)
    d = d.drop_duplicates("N_AIH")              # same AIH billed in more than one month
    n2 = len(d)
    d["dt"] = pd.to_datetime(d["DT_INTER"], format="%Y%m%d", errors="coerce")
    d["year"] = d["dt"].dt.year
    d = d[d["year"].between(2008, 2025)]
    cod, idade = d["COD_IDADE"].astype(str), pd.to_numeric(d["IDADE"], errors="coerce")
    d["age"] = np.where(cod == "4", idade, np.where(cod.isin(["2", "3"]), 0, np.where(cod == "5", 100 + idade, np.nan)))
    d["age_group"] = pd.cut(d["age"], [-1, 0.99, 11, 17, 29, 200], labels=["<1", "1-11", "12-17", "18-29", ">=30"])
    d["region"] = d["MUNIC_RES"].astype(str).str[0].map(REG)
    d["outside_municipality"] = (d["MUNIC_RES"] != d["MUNIC_MOV"]).astype(int)
    vol = d.groupby(["CNES", "year"]).size().rename("hosp_vol").reset_index()
    d = d.merge(vol, on=["CNES", "year"], how="left")
    d["hosp_vol_cat"] = pd.cut(d["hosp_vol"], [0, 4, 11, 10_000], labels=["1-4/yr", "5-11/yr", ">=12/yr"])
    d["period"] = np.select([d["dt"] < "2020-03-01", d["dt"] < "2022-01-01"], ["pre", "pandemic"], "post")
    d["los"] = pd.to_numeric(d["DIAS_PERM"], errors="coerce")
    d["death"] = pd.to_numeric(d["MORTE"], errors="coerce")
    flow = {"records_read": n0, "N44_with_salvage_or_orchiectomy": n1, "after_AIH_deduplication": n2, "final_analysis_2008_2025": len(d)}
    return d, flow

def joinpoint(y, n, x, max_jp=2, min_seg=3):
    """Segmented log-linear regression of a proportion (WLS, inverse delta-method variance of log p), BIC selection.
    Cross-checked against the NCI Joinpoint Regression Program 6.1.0 (same joinpoints and APCs; NCI CIs are empirical-quantile)."""
    p = y / n; ok = p > 0; x, p, n, y = x[ok], p[ok], n[ok], y[ok]
    ly = np.log(p); w = 1 / ((1 - p) / (n * p))
    best = None
    for k in range(max_jp + 1):
        for jps in itertools.combinations(x[min_seg:-min_seg] if k else [None], k):
            if k and np.any(np.diff([x.min(), *jps, x.max()]) < min_seg): continue
            X = np.column_stack([np.ones_like(x), x] + [np.clip(x - j, 0, None) for j in jps]).astype(float)
            m = sm.WLS(ly, X, weights=w).fit()
            bic = len(x) * np.log(m.ssr / len(x)) + (2 + 2 * k) * np.log(len(x))
            if best is None or bic < best[0]: best = (bic, jps, m, X)
    bic, jps, m, X = best
    cuts = [x.min(), *jps, x.max()]; segs = []
    for i in range(len(cuts) - 1):
        c = np.zeros(X.shape[1]); c[1] = 1; c[2:2 + i] = 1
        est, se = c @ m.params, np.sqrt(c @ m.cov_params() @ c)
        segs.append((int(cuts[i]), int(cuts[i + 1]), *(100 * (np.exp([est, est - 1.96 * se, est + 1.96 * se]) - 1))))
    cA = np.zeros(X.shape[1]); cA[1] = 1
    for i, j in enumerate(jps): cA[2 + i] = (x.max() - j) / (x.max() - x.min())
    est, se = cA @ m.params, np.sqrt(cA @ m.cov_params() @ cA)
    aapc = 100 * (np.exp([est, est - 1.96 * se, est + 1.96 * se]) - 1)
    return segs, aapc

def main(path, out, sp_path=None):
    os.makedirs(out, exist_ok=True)
    d, flow = load_data(path, sp_path)
    with open(f"{out}/flow.txt", "w") as f: f.write("\n".join(f"{k}: {v}" for k, v in flow.items()))
    # Table 1
    rows = []
    for var in ["age_group", "region", "outside_municipality", "hosp_vol_cat", "period"]:
        t = d.groupby(var, observed=True)["orchiectomy"].agg(["size", "sum"])
        for lvl, r in t.iterrows():
            rows.append([var, lvl, r["size"], r["sum"], 100 * r["sum"] / r["size"]])
    pd.DataFrame(rows, columns=["variable", "level", "n", "orchiectomies", "orchiectomy_%"]).to_csv(f"{out}/table1.csv", index=False)
    # Annual trend and joinpoint
    yr = d.groupby("year")["orchiectomy"].agg(n="size", y="sum").reset_index()
    yr.to_csv(f"{out}/annual.csv", index=False)
    jp = []
    for reg, g in [("Brazil", d)] + list(d.groupby("region")):
        a = g.groupby("year")["orchiectomy"].agg(n="size", y="sum").reset_index()
        segs, aapc = joinpoint(a["y"].values.astype(float), a["n"].values.astype(float), a["year"].values.astype(float))
        for s in segs: jp.append([reg, "APC", *s])
        jp.append([reg, "AAPC", a.year.min(), a.year.max(), *aapc])
    pd.DataFrame(jp, columns=["region", "type", "start", "end", "pct", "lo", "hi"]).round(2).to_csv(f"{out}/joinpoint.csv", index=False)
    # Logistic GEE, exchangeable correlation, clustered by hospital (CNES); robust SEs
    m_df = d.dropna(subset=["age_group", "region", "hosp_vol_cat"])
    gee = smf.gee("orchiectomy ~ C(age_group, Treatment('12-17')) + C(region, Treatment('Southeast')) + outside_municipality"
                  " + C(hosp_vol_cat, Treatment('>=12/yr')) + I(year-2008)", groups="CNES", data=m_df,
                  family=sm.families.Binomial(), cov_struct=sm.cov_struct.Exchangeable()).fit()
    ors = pd.DataFrame({"OR": np.exp(gee.params), "lo": np.exp(gee.conf_int()[0]), "hi": np.exp(gee.conf_int()[1]), "p": gee.pvalues}).round(3)
    ors.to_csv(f"{out}/model_or.csv")
    # Interrupted time series, monthly, 2008-2025 (superseded in the manuscript by the 2012-2025 analysis in scripts 04-05)
    mo = d.groupby(d["dt"].dt.to_period("M"))["orchiectomy"].agg(n="size", y="sum")
    mo = mo.reindex(pd.period_range("2008-01", "2025-12", freq="M"), fill_value=0).reset_index(names="m")
    mo["t"] = np.arange(len(mo)); mo["mon"] = mo["m"].dt.month
    mo["pand"] = ((mo["m"] >= pd.Period("2020-03")) & (mo["m"] <= pd.Period("2021-12"))).astype(int)
    mo["post"] = (mo["m"] >= pd.Period("2022-01")).astype(int)
    mo["sin"], mo["cos"] = np.sin(2 * np.pi * mo.mon / 12), np.cos(2 * np.pi * mo.mon / 12)
    mm = mo[mo.n > 0]
    mm = mm.assign(prop=mm.y / mm.n)
    its = smf.glm("prop ~ t + pand + post + sin + cos", data=mm, family=sm.families.Binomial(), var_weights=mm.n).fit(scale="X2")
    vol = smf.glm("n ~ t + pand + post + sin + cos", data=mo, family=sm.families.Poisson()).fit(scale="X2")
    its_res = pd.DataFrame({"model": ["orchiectomy_odds"] * 2 + ["surgical_volume_rate"] * 2, "term": ["pand", "post"] * 2,
        "ratio": list(np.exp(its.params[["pand", "post"]])) + list(np.exp(vol.params[["pand", "post"]])),
        "lo": list(np.exp(its.conf_int().loc[["pand", "post"], 0])) + list(np.exp(vol.conf_int().loc[["pand", "post"], 0])),
        "hi": list(np.exp(its.conf_int().loc[["pand", "post"], 1])) + list(np.exp(vol.conf_int().loc[["pand", "post"], 1]))}).round(3)
    its_res.to_csv(f"{out}/its.csv", index=False)
    print(open(f"{out}/flow.txt").read()); print(pd.read_csv(f"{out}/table1.csv")); print(pd.read_csv(f"{out}/joinpoint.csv")); print(ors); print(its_res)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
