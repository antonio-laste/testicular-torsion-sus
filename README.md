# Testicular loss after torsion in Brazil's public health system, 2008–2025

Code for the nationwide study of orchiectomy after testicular torsion using SIH/SUS (DATASUS) microdata.

## Data
All data are public and de-identified (DATASUS, Hospital Information System). No data are distributed here; the scripts download them.

## Pipeline
| Step | Script | Language | Output |
|---|---|---|---|
| 1 | `01_extract_sih_rd.R` | R ≥ 4.1, microdatasus 3.0 | `torcao_sih_2008_2025.csv` (AIHs with principal diagnosis N44 or procedure 04.09.04.022-3, all states, 2008–2026) |
| 2 | `02_extract_sih_sp.R` | R | `torcao_sp_atos.csv` (professional services acts for the target AIHs; professional identifiers dropped) |
| 3 | `03_main_analysis.py` | Python 3, pandas, statsmodels | Flow, Table 1, annual series, joinpoint, GEE, interrupted time series |
| 4 | `04_supplementary_analyses.py` | Python | State rates, ITS from 2012, GEE 2011–2025 |
| 5 | `05_its_autocorrelation.py` | Python | Durbin–Watson, Ljung–Box and Newey–West ITS |
| 6 | `06_sensitivity_no_infants.py` | Python | GEE excluding age < 1 year |
| 7 | `07_sensitivity_exploration_and_joinpoint_input.py` | Python | Scrotal-exploration sensitivity; input file for the NCI Joinpoint program |
| 8–9 | `08_figure_s1_flow.py`, `09_figures_1_2.py` | Python, matplotlib | Figures |

Usage (Python steps): `python 03_main_analysis.py torcao_sih_2008_2025.csv results torcao_sp_atos.csv`; scripts 4–7 take the RD and SP files as arguments (script 4 also takes an output folder). Figure 2 needs a GeoJSON of Brazilian states saved as `br_states.geojson`.

## Classification
Orchiectomy = any act 04.09.04.016-9 in the AIH (SIH-SP). Salvage = 04.09.04.022-3, 04.09.04.012-6 or 04.09.04.013-4 without orchiectomy. Admissions with neither were excluded; scrotal exploration only (04.09.04.009-6) was counted as salvage in a sensitivity analysis.

## License
MIT (see `LICENSE`).

## Results
Aggregated outputs (flow counts, Table 1, annual series, joinpoint, regression and interrupted time-series estimates, state rates, NCI Joinpoint input) are in `results/`. They contain no individual-level data.
