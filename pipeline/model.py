"""Stage 4 - Predict late delivery at purchase time.

Design choices that matter:
  * only information available WHEN THE ORDER IS PLACED is used (no leakage from the delivery outcome)
  * time-based split: train on earlier months, test on the most recent months (like real deployment)
  * compared with a simple baseline so the lift is honest
"""
import json
import os
import sqlite3

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_score, recall_score, roc_auc_score, roc_curve, precision_recall_curve
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer

import config
from pipeline import style

style.apply()
import matplotlib.pyplot as plt  # noqa: E402

FEATURE_SQL = """
WITH item_info AS (
    SELECT oi.order_id,
           MIN(s.seller_state)                                  AS seller_state,
           SUM(COALESCE(p.product_weight_g, 0))                 AS weight_g,
           SUM(COALESCE(p.product_length_cm * p.product_height_cm * p.product_width_cm, 0)) AS volume_cm3,
           MAX(oi.price)                                        AS max_item_price
    FROM order_items oi
    JOIN sellers  s ON s.seller_id  = oi.seller_id
    JOIN products p ON p.product_id = oi.product_id
    GROUP BY oi.order_id)
SELECT e.order_id, e.order_purchase_timestamp, e.is_late,
       e.customer_state, ii.seller_state, (e.customer_state = ii.seller_state) AS same_state,
       e.n_items, e.n_sellers, e.items_value, e.freight_value, e.freight_value / NULLIF(e.items_value, 0) AS freight_ratio,
       ii.weight_g, ii.volume_cm3, ii.max_item_price, e.installments, e.payment_type,
       CAST(strftime('%m', e.order_purchase_timestamp) AS INT) AS purchase_month,
       CAST(strftime('%w', e.order_purchase_timestamp) AS INT) AS purchase_dow,
       CAST(strftime('%H', e.order_purchase_timestamp) AS INT) AS purchase_hour,
       julianday(e.order_estimated_delivery_date) - julianday(e.order_purchase_timestamp) AS promised_days
FROM orders_enriched e
JOIN item_info ii ON ii.order_id = e.order_id
WHERE e.order_status = 'delivered' AND e.is_late IS NOT NULL
"""
NUM = ["n_items", "n_sellers", "items_value", "freight_value", "freight_ratio", "weight_g", "volume_cm3",
       "max_item_price", "installments", "promised_days", "same_state", "purchase_month", "purchase_dow", "purchase_hour"]
CAT = ["customer_state", "seller_state", "payment_type"]


def run_model():
    print("[*] Stage 4: late-delivery prediction (time-based split)")
    con = sqlite3.connect(config.DB_PATH)
    df = pd.read_sql_query(FEATURE_SQL, con, parse_dates=["order_purchase_timestamp"])
    con.close()
    df["is_late"] = df.is_late.astype(int)
    cutoff = pd.Timestamp("2018-04-01")
    train, test = df[df.order_purchase_timestamp < cutoff], df[df.order_purchase_timestamp >= cutoff]
    print(f"    train: {len(train):,} orders (to Mar-2018, late rate {train.is_late.mean():.1%}) | "
          f"test: {len(test):,} orders (Apr-Aug 2018, late rate {test.is_late.mean():.1%})")

    pre_lr = ColumnTransformer([("n", make_pipeline(__import__("sklearn.impute", fromlist=["SimpleImputer"]).SimpleImputer(strategy="median"),
                                                    StandardScaler()), NUM),
                                ("c", OneHotEncoder(handle_unknown="ignore", min_frequency=20), CAT)])
    baseline = make_pipeline(pre_lr, LogisticRegression(max_iter=500, class_weight="balanced"))
    baseline.fit(train[NUM + CAT], train.is_late)

    X_tr, X_te = train[NUM + CAT].copy(), test[NUM + CAT].copy()
    for c in CAT:
        X_tr[c] = X_tr[c].astype("category")
        X_te[c] = pd.Categorical(X_te[c], categories=X_tr[c].cat.categories)
    gbm = HistGradientBoostingClassifier(max_depth=5, learning_rate=0.06, max_iter=250, l2_regularization=1.0,
                                         categorical_features="from_dtype", random_state=3)
    gbm.fit(X_tr, train.is_late)

    p_lr = baseline.predict_proba(test[NUM + CAT])[:, 1]
    p_gb = gbm.predict_proba(X_te)[:, 1]
    y = test.is_late.to_numpy()
    top = np.argsort(-p_lr)[: int(0.10 * len(y))]            # primary model = logistic regression (simpler, as good or better)
    res = {
        "train_orders": int(len(train)), "test_orders": int(len(test)), "test_late_rate_pct": round(100 * float(y.mean()), 1),
        "logistic_regression": {"roc_auc": round(roc_auc_score(y, p_lr), 3), "pr_auc": round(average_precision_score(y, p_lr), 3)},
        "gradient_boosting": {"roc_auc": round(roc_auc_score(y, p_gb), 3), "pr_auc": round(average_precision_score(y, p_gb), 3)},
        "random_baseline_pr_auc": round(float(y.mean()), 3),
        "primary_model": "logistic_regression",
        "top_10pct_flagged": {"precision_pct": round(100 * float(y[top].mean()), 1),
                              "recall_pct": round(100 * float(y[top].sum() / y.sum()), 1),
                              "lift_vs_random": round(float(y[top].mean() / y.mean()), 1)},
    }
    imp = permutation_importance(baseline, test[NUM + CAT].iloc[:12000], y[:12000], scoring="roc_auc", n_repeats=4, random_state=3)
    fi = pd.DataFrame({"feature": NUM + CAT, "importance": imp.importances_mean}).sort_values("importance", ascending=False)
    fi.to_csv(os.path.join(config.PROC_DIR, "late_model_feature_importance.csv"), index=False)
    res["top_features"] = fi.head(5).feature.tolist()
    with open(os.path.join(config.REPORT_DIR, "model_results.json"), "w") as f:
        json.dump(res, f, indent=2)
    print("    " + json.dumps(res))

    # chart: PR curve vs baseline + permutation importance
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    for p, name, col in ((p_gb, "Gradient boosting", style.GREY), (p_lr, "Logistic regression", style.BLUE)):
        pr, rc, _ = precision_recall_curve(y, p)
        axes[0].plot(rc, pr, color=col, lw=2.2)
    axes[0].axhline(y.mean(), color=style.MUTED, ls="--", lw=1)
    axes[0].text(0.98, y.mean() - 0.05, f"random guess ({y.mean():.0%})", ha="right", fontsize=9, color=style.MUTED)
    axes[0].text(0.30, 0.42, f"Logistic regression (primary)\nPR-AUC {res['logistic_regression']['pr_auc']}, ROC-AUC {res['logistic_regression']['roc_auc']}", color=style.BLUE, fontsize=10, fontweight="bold")
    axes[0].text(0.30, 0.30, f"Gradient boosting\nPR-AUC {res['gradient_boosting']['pr_auc']}, ROC-AUC {res['gradient_boosting']['roc_auc']}", color=style.MUTED, fontsize=10)
    axes[0].set_xlabel("Recall")
    axes[0].set_ylabel("Precision")
    axes[0].set_title("Late-delivery model on unseen months (Apr-Aug 2018)", fontsize=12)
    t = fi.head(8).iloc[::-1]
    axes[1].barh(t.feature.str.replace("_", " "), t.importance, color=style.BLUE, height=0.62)
    axes[1].set_xlabel("Drop in ROC-AUC when the feature is shuffled")
    axes[1].set_title("What drives lateness risk", fontsize=12)
    axes[1].grid(axis="y", visible=False)
    path = os.path.join(config.FIG_DIR, "08_late_delivery_model.png")
    fig.savefig(path)
    plt.close(fig)
    print("    saved reports/figures/08_late_delivery_model.png")
    return res


if __name__ == "__main__":
    run_model()
