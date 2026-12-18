# Project workflow: big-data analytics life cycle, step by step

| # | Phase | What was done | Where |
|---|---|---|---|
| 1 | Business understanding | Question: what drives customer satisfaction and revenue for an online marketplace, and where is value lost? | INSIGHTS.md |
| 2 | Data acquisition | Olist public dataset (8 related tables, 99K orders, 2016-2018) from Kaggle; license checked (CC BY-NC-SA) | `data/archive/` |
| 3 | Data storage | Raw CSVs kept untouched; loaded into SQLite with typed dates and indexes; Parquet (Snappy) for the large item table | `pipeline/build_database.py` |
| 4 | Data quality and cleaning | Profiling and a written report: 551 duplicate reviews, 8 delivered orders without a delivery date, 610 products without a category; each handled explicitly | `reports/data_quality.md` |
| 5 | Transformation and modelling | One-row-per-order table (`orders_enriched`) with delivery days, delay vs promise, late flag, latest review | `pipeline/build_database.py` |
| 6 | Batch processing | MapReduce pattern (mapper, sort/shuffle, reducer as separate processes) for revenue by category and shipping lane; reconciled with SQL to R$0.00 | `mapreduce/` |
| 7 | Descriptive analytics | 10 SQL queries: CTEs, window functions, cohorts, Pareto, deciles | `sql/` |
| 8 | Statistical analysis | Mann-Whitney U, bootstrap confidence intervals, Cliff's delta, two-proportion z-test, chi-square with Cramér's V, Spearman | `pipeline/analysis.py` |
| 9 | Segmentation | RFM segments, cross-checked with K-Means silhouette scores | `pipeline/analysis.py` |
| 10 | Predictive analytics | Late-delivery model using only purchase-time features, time-based train/test split, lift analysis; logistic regression vs gradient boosting | `pipeline/model.py` |
| 11 | Visualisation and BI | 8 static charts, Streamlit dashboard, Power BI star schema + DAX measures + report | `dashboard/`, `powerbi/` |
| 11b | Experiment design | A/B test for a win-back message; power analysis using the measured 2.28% baseline | `docs/AB_TEST_DESIGN.md` |
| 12 | Insights and recommendations | Findings with effect sizes and concrete actions (promise accuracy, win-back test) | `INSIGHTS.md` |
| 13 | Automation and reproducibility | One command reruns everything; resumable stages; fresh-clone test | `run_all.py` |
| 14 | Limits stated honestly | Simulated MapReduce, no cluster; modest model; observational data | README |

## Data flow
```
Kaggle CSVs -> SQLite (typed, indexed) -> orders_enriched -> SQL queries ----> CSV exports ---> Power BI
                     |                           |                                 |
                     |                           +-> statistics, RFM, model -----> charts, JSON reports
                     +-> order_items_flat -> MapReduce + Parquet -> reconcile with SQL
                                                                        all -> Streamlit dashboard
```

## Why each step matters (interview talking points)
- **Quality first:** the duplicate-review fix changes review averages, so it was done before any analysis.
- **Leakage control in the model:** only information known at purchase time was used, and the test set is later in time than the training set.
- **Effect size, not only p-values:** with 96K rows almost everything is significant, so Cliff's delta and Cramér's V show what actually matters.
- **Reconciliation:** two independent methods (SQL and MapReduce) agree, which is how you trust a number.
