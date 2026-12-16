# Testicular loss after torsion in Brazil's public health system, 2008–2025

Code for the nationwide study of orchiectomy after testicular torsion using SIH/SUS (DATASUS) microdata.

## Data
All data are public and de-identified (DATASUS, Hospital Information System). No individual-level data are distributed here; scripts 01–02 download them. Files were downloaded on 14–15 December 2026 (processing months January 2008 to the latest month available in 2026). DATASUS files can be revised after publication, so later downloads may differ slightly.

## Software
- R 4.6.2, microdatasus 3.0, data.table (scripts 01–02)
- Python 3 with the versions in `requirements.txt` (scripts 03–09)
- Joinpoint Regression Program 6.1.0 (National Cancer Institute), run on `results/joinpoint_input_NCI.csv` (log-linear model, proportion with standard error, Bayesian information criterion, up to 2 joinpoints, at least 3 observations per segment, empirical quantile confidence intervals)

## How to reproduce
```
# R (several hours; run each script with TEST_MODE <- TRUE first)
Rscript 01_extract_sih_rd.R     # -> ~/torcao_sih/torcao_sih_2008_2025.csv
Rscript 02_extract_sih_sp.R     # -> ~/torcao_sih/torcao_sp_atos.csv

# Python (minutes)
RD=torcao_sih_2008_2025.csv; SP=torcao_sp_atos.csv
python 03_main_analysis.py $RD results $SP
python 04_supplementary_analyses.py $RD $SP results
python 05_its_autocorrelation.py $RD $SP results
python 06_sensitivity_no_infants.py $RD $SP
python 07_sensitivity_exploration_and_joinpoint_input.py $RD $SP results
python 08_figure_s1_flow.py
python 09_figures_1_2.py        # needs br_states.geojson (see script header)
```

## Classification
Admissions with principal diagnosis ICD-10 N44 were linked by AIH number to the professional services files (SIH-SP), which list every surgical act, including the components of AIHs billed as multiple or sequential surgeries (04.15.01.001-2, 04.15.02.003-4). Orchiectomy = any act 04.09.04.016-9 in the AIH. Salvage = 04.09.04.022-3, 04.09.04.012-6 or 04.09.04.013-4 without orchiectomy. Admissions with neither were excluded; scrotal exploration only (04.09.04.009-6) was counted as salvage in a sensitivity analysis. All N44 admissions were found in SIH-SP (100% linkage).

## Where each manuscript result comes from
| Manuscript item | Script | File in `results/` |
|---|---|---|
| Flow (Figure S1) | 03, 07, 08 | `flow.txt` |
| Table 1 (n, %) | 03 | `table1.csv` |
| Table 1 (aOR) | 03 | `model_or.csv` |
| Figure 1, annual series | 03, 09 | `annual.csv` |
| Table 2 (joinpoint) | NCI Joinpoint 6.1.0; Python cross-check in 03 | `joinpoint_input_NCI.csv`; `joinpoint.csv` (Python, normal-theory CIs) |
| Figure 2, state rates | 04, 09 | `uf.csv` |
| Model restricted to 2011–2025 | 04 | `model_or_2011.csv` |
| COVID-19 interrupted time series (reported) | 05 | `its_2012_newey_west.csv` |
| Sensitivity: excluding infants; scrotal exploration as salvage | 06, 07 | printed output |

`its.csv` (series starting in 2008) and `its_2012.csv` (model-based standard errors) are intermediate outputs kept for transparency. The reported analysis starts in 2012, after the 2008–2011 coding transition identified by joinpoint regression, and uses Newey–West standard errors because the volume series showed residual autocorrelation (Durbin–Watson 1.20).

## Known data issues
- 64 analysed admissions (0.09%) are recorded as female, almost certainly sex miscoding; 1 is recorded as aged ≥100 years. They were kept; excluding the female-coded records leaves all adjusted odds ratios unchanged to two decimals.
- Hospital volume is the number of surgically treated torsions per hospital (CNES) and calendar year in the analytic sample.

## License
MIT (see `LICENSE`).
