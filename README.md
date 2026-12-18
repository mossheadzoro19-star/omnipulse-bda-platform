# OmniPulse: E-Commerce Big Data Analytics Pipeline (Windows-friendly)

An end-to-end analytics project in the style of a big-data stack (MapReduce, columnar Parquet ETL, SQL analytics, ML, NoSQL/HDFS/Hive experiments, windowed streaming, dashboard) that runs on **plain Windows with only Python**. No Linux, WSL, Java, Hadoop, Spark or MongoDB install is required.

> **Credit:** this project is derived from [`SwatejaP/bda_project`](https://github.com/SwatejaP/bda_project) (Swateja Patil), used and reworked with permission. See [What I changed](#what-i-changed).

---

## Quick start (Windows)

1. Install **Python 3.10+** from python.org (tick *Add python.exe to PATH*).
2. Double-click or run in a terminal:

```bat
setup.bat            :: one-time: creates .venv and installs dependencies
run_pipeline.bat     :: runs all 10 stages (about 30 seconds)
run_dashboard.bat    :: opens the dashboard at http://localhost:8501
```

Prefer plain commands? `pip install -r requirements.txt`, then `python run_all.py`, then `streamlit run dashboard/app.py`. This works the same on macOS and Linux.

Resume from a stage: `run_pipeline.bat 5`. Force a recompute of cached stages: `python run_all.py --force`.

## What the pipeline does

| Stage | Module | What actually runs |
|---|---|---|
| 1 | `data_generator.py` | Builds 125,000 Kaggle-schema click events enriched to 31 columns (seeded, reproducible, no download) |
| 2 | `spark/spark_etl.py` | Cleaning and feature engineering, exports **Parquet (Snappy)** and CSV. Uses PySpark if Java 17+ is present, otherwise pandas/PyArrow |
| 3 | `mapreduce/` | Three **Hadoop-Streaming-style** jobs (mapper, sort, reducer over stdin/stdout): category sales, customer RFM, brand funnel |
| 4 | `spark/spark_sql_analytics.py` | Six analytical SQL queries (profitability, regional, fraud, VIP customers, monthly trend, device channel) executed on **SQLite** |
| 5 | `ml/` | **K-Means** RFM customer segmentation (silhouette-validated) and a **Random Forest** purchase-intent classifier |
| 6 | `eda/run_eda.py` | Eight charts computed from the data, saved to `eda/figures/` |
| 7 | `mongodb/` | MongoDB CRUD, aggregation and benchmark code. Falls back to an in-memory emulator when no MongoDB server is running |
| 8 | `hdfs/` | HDFS replication-factor and block-size experiments. **Simulated** unless a real Hadoop cluster is detected |
| 9 | `hive/` | HiveQL DDL for TextFile/RCFile/ORC/Parquet and storage-format benchmarks. **Simulated** unless Hive is detected |
| 10 | `streaming/` | Tumbling (1 h) vs sliding (1 h / 30 min) window analytics with pandas |

### Honest scope notes

- Stages 8 and 9 print `SIMULATED` and use a performance model. They demonstrate the experiment design and HiveQL, not measurements from a real cluster.
- Stage 4 is SQL on SQLite, and stage 10 is a pandas windowing simulation. Neither is Spark.
- The dataset is **synthetic** (seeded). Purchase probability is deliberately tied to price, hour and brand so the ML stage has real signal to learn. Reported metrics therefore show the pipeline working, not real-world model performance.
- If you place the Kaggle file `2019-Oct.csv` ("eCommerce behavior data from multi category store") in `dataset/`, stage 1 uses its first N rows instead of synthetic data.

## Results from a clean run

Measured on a clean run (125,000 events, 31 columns, ~39 MB CSV):

| Metric | Value |
|---|---|
| End-to-end pipeline (10 stages) | ~26 s on a 2-core machine |
| Parquet vs CSV on disk | ~9.6 MB vs ~46.7 MB cleaned CSV |
| Purchase-intent Random Forest | ROC-AUC 0.754, accuracy 0.671 (synthetic data) |
| Top features | price (0.53), category (0.31), hour of day (0.08) |
| K-Means RFM | K=4 segments (silhouette 0.376), chosen for actionable tiers |

Your numbers can differ slightly by library version.

## Project layout

```
data_generator.py      # stage 1
run_all.py             # 10-stage orchestrator
spark/  mapreduce/  ml/  eda/  mongodb/  hdfs/  hive/  streaming/
dashboard/app.py       # Streamlit dashboard (cockpit, figures, SQL workbench)
setup.bat  run_pipeline.bat  run_dashboard.bat
```

Generated files (`data/raw`, `data/processed`, model `.pkl` files) are git-ignored and rebuilt by the pipeline.

## What I changed

Relative to the original repository:

- Removed the dependency on a ~5 GB Kaggle download; added a seeded synthetic generator with the same schema.
- Fixed the orchestrator calling the generator with wrong arguments.
- Added Windows launchers, split core vs optional dependencies, and fixed text encoding for Windows consoles.
- ML stage now exports feature importances (previously missing, which broke downstream figures).
- Dashboard now measures dataset and Parquet sizes from disk instead of showing hard-coded numbers.
- Removed a script that drew charts from hard-coded values (including a fixed "93.8% accuracy"), and relabelled the streaming stage honestly.
- Replaced the README and removed the original report, slides and screenshots.

## License

The original repository declares no license. This derivative is shared with the original author's permission; please check with them before reusing it commercially.
