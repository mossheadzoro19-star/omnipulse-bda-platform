"""Olist e-commerce analytics - master pipeline.

  python run_all.py          run all 7 stages (about 1 minute)
  python run_all.py 3        resume from stage 3

Stages: 1 database + data quality | 2 SQL analytics | 3 statistics, RFM, charts | 4 prediction model | 5 MapReduce + Parquet | 6 Power BI star schema | 7 A/B test design
"""
import os
import sys
import time

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)


def main():
    start = int(next((a for a in sys.argv[1:] if a.isdigit()), 1))
    import config
    need = [f for f in config.RAW_FILES.values() if not os.path.exists(os.path.join(config.RAW_DIR, f))]
    if need:
        print("Missing Olist files in dataset/olist/:", ", ".join(need))
        print("Download from https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce and unzip the CSVs there.")
        sys.exit(1)

    t0 = time.time()
    print("=" * 72 + "\n  OLIST E-COMMERCE ANALYTICS PIPELINE\n" + "=" * 72)
    if start <= 1:
        from pipeline.build_database import run_build_database
        run_build_database()
    if start <= 2:
        from pipeline.sql_analytics import run_sql_analytics
        run_sql_analytics(verbose=False)
    if start <= 3:
        from pipeline.analysis import run_analysis
        run_analysis()
    if start <= 4:
        from pipeline.model import run_model
        run_model()
    if start <= 5:
        from mapreduce.run_mapreduce import run_mapreduce
        run_mapreduce()
    if start <= 6:
        from pipeline.powerbi_model import run_powerbi_model
        run_powerbi_model()
    if start <= 7:
        from pipeline.ab_test_design import run_ab_test_design
        run_ab_test_design()
    print("=" * 72 + f"\n  DONE in {time.time() - t0:.0f}s  ->  streamlit run dashboard/app.py\n" + "=" * 72)


if __name__ == "__main__":
    main()
