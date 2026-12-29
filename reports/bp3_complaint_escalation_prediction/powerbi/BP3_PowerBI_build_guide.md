# BP3 Power BI build guide

`BP3_Power_BI_Dashboard.pbix` is an EMPTY PLACEHOLDER - open Power BI Desktop, load the CSV files in `data/` (star schema: the KPI table plus one table per report table), build the visuals and save over the placeholder. Nothing in the placeholder is a finished dashboard.

Tables: `BP3_di.csv`, `BP3_fair.csv`, `BP3_threshold.csv`, `BP3_cv.csv`, `BP3_criteria.csv` and `BP3_kpis.csv`.


Same truth: every format of this report is rendered from one feed, sha256 8d40145e0412967b9708abbe66e963bb7f53b95cf2531bd32f23b175292f3b84

## Data source - show it on every page
1. **Footer on every page** - add a text box at the bottom of each page with:
   > Data: CFPB Consumer Complaint Database extract and Banking77 (Casanueva et al., 2020) - public data, not any institution's live data.
2. **About the data** - on the Overview page add a text box titled *About the data* with:
   > Every business problem runs on one shared, public dataset: an extract of 1,048,575 rows of the US Consumer Financial Protection Bureau (CFPB) Consumer Complaint Database and the 13,083-message Banking77 intent dataset. Figures in this report are read from the notebooks' saved results; nothing is re-estimated here.
3. **Data page** - load `BP3_data_source.csv` (table visual: item, detail) and `BP3_sector_coverage.csv` (table + bar chart of company-years by sector).
