# Roll-up Power BI build guide

`ROLLUP_Power_BI_Dashboard.pbix` is an EMPTY PLACEHOLDER - build it in Power BI Desktop from `data/ROLLUP_units.csv`, `data/ROLLUP_criteria.csv` and `data/ROLLUP_kpis.csv`.


Same truth: every format of this report is rendered from one feed, sha256 a0c4f744f02b5c6a451e84d178a57b358c4cf7009b678729d2f7ec51854f1475

## Data source - show it on every page
1. **Footer on every page** - add a text box at the bottom of each page with:
   > Data: CFPB Consumer Complaint Database extract and Banking77 (Casanueva et al., 2020) - public data, not any institution's live data.
2. **About the data** - on the Overview page add a text box titled *About the data* with:
   > Every business problem runs on one shared, public dataset: an extract of 1,048,575 rows of the US Consumer Financial Protection Bureau (CFPB) Consumer Complaint Database and the 13,083-message Banking77 intent dataset. Figures in this report are read from the notebooks' saved results; nothing is re-estimated here.
3. **Data page** - load `ROLLUP_data_source.csv` (table visual: item, detail) and `ROLLUP_sector_coverage.csv` (table + bar chart of company-years by sector).
