# OmniPulse: Olist E-commerce Analytics

End-to-end analytics project on **real data**: 99K orders from the Brazilian marketplace Olist (2016-2018). It covers data cleaning and quality checks, SQL analytics, statistical testing, customer segmentation, a predictive model, a MapReduce-style batch job and an interactive dashboard. It runs on plain Windows with Python only: no Linux, Java, Hadoop or Spark.

**Headline finding:** orders delivered late average 2.57 stars vs 4.29 for on-time ones (54% vs 9% give 1-2 stars). Late orders are ~8% of orders but about a third of all bad reviews. See [INSIGHTS.md](INSIGHTS.md).

## What is in it

| Stage | What it does | Skills shown |
|---|---|---|
| 1. Database + data quality | Loads 8 CSVs into SQLite with typed dates and indexes, builds a one-row-per-order table, writes `reports/data_quality.md` | Data cleaning, schema design, data profiling |
| 2. SQL analytics | 10 queries in `sql/`: CTEs, window functions (LAG, RANK, NTILE, ROW_NUMBER), cohort retention, Pareto | Advanced SQL |
| 3. Statistics, RFM, charts | Mann-Whitney, bootstrap CIs, Cliff's delta, chi-square with Cramér's V, Spearman; RFM segments cross-checked with K-Means silhouette; 7 charts | Statistics, segmentation, visualisation |
| 4. Late-delivery model | Logistic regression and gradient boosting, purchase-time features only, time-based split, lift analysis | ML, leakage avoidance |
| 5. MapReduce + Parquet | Mapper / shuffle-sort / reducer run as stdin/stdout processes, reconciled against SQL; CSV vs Parquet storage | Big-data concepts |
| 6. Power BI model | Star schema CSVs, DAX measures and a build guide in `powerbi/` | BI modelling, DAX |
| 7. A/B test design | Win-back experiment plan with sample sizes from the real 2.28% baseline, in `docs/AB_TEST_DESIGN.md` | Experiment design, power analysis |
| Dashboard | Streamlit with filters, 6 tabs, read-only SQL workbench, CSV downloads for Power BI | BI / dashboarding |

Verification built in: SQL revenue is reconciled against pandas, and the MapReduce result is reconciled against the SQL result (both match to R$0.00).

## Quick start (GitHub Codespaces / Linux / macOS)

```
pip install -r requirements.txt
python run_all.py
streamlit run dashboard/app.py     # Codespaces shows a pop-up to open the forwarded port
```

## Quick start (Windows)

1. Install Python 3.10+ from python.org (tick "Add Python to PATH").
2. The Olist CSVs are already included in `data/archive/`. (To use your own copy, download from [Kaggle: olistbr/brazilian-ecommerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) into `dataset/olist/`; that folder takes priority.)
3. Double-click `setup.bat`, then `run_pipeline.bat` (about a minute), then `run_dashboard.bat`.

Or from a terminal:

```
pip install -r requirements.txt
python run_all.py            # use `python run_all.py 3` to resume from stage 3
streamlit run dashboard/app.py
```

Outputs: `data/processed/` (database, Parquet, CSV exports in `powerbi_exports/` for Power BI or Tableau), `reports/figures/` (charts), `reports/*.json` (statistics and model metrics).

Step-by-step life cycle: [docs/WORKFLOW.md](docs/WORKFLOW.md). Power BI: [powerbi/BUILD_GUIDE.md](powerbi/BUILD_GUIDE.md).

## Honest scope

- **MapReduce here is a local simulation of the paradigm** (separate mapper and reducer programs, sorted shuffle). It is not a Hadoop cluster, and there is no Spark, Hive or MongoDB in this project.
- The late-delivery model is modest (ROC-AUC 0.73, 2.6x lift in the top 10%). Results are reported as-is, without tuning to look better.
- Retention is nearly zero in this dataset (97% one-time buyers), so RFM relies on recency and spend.
- Data is observational; findings are associations, not proof of cause.

## Mapping to big-data concepts

| Concept | Where |
|---|---|
| Map / shuffle / reduce | `mapreduce/` |
| Columnar storage | Parquet (Snappy) is 55% smaller than CSV for the order-items table |
| Batch pipeline with checkpoints | `run_all.py` stages, resumable |
| Data warehouse style modelling | `orders_enriched` fact table, `sql/` |

## Data credit

Dataset: *Brazilian E-Commerce Public Dataset by Olist*, licensed **CC BY-NC-SA 4.0** (non-commercial use). The raw CSVs in `data/archive/` are unmodified copies, shared under the same license with attribution to Olist; use them for non-commercial purposes only.

Project structure was originally inspired by a team BDA course project by Swateja Patil ([SwatejaP/bda_project](https://github.com/SwatejaP/bda_project)); this version was rebuilt from scratch on different data.
