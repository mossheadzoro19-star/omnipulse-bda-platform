# Findings and recommendations

All figures come from delivered Olist orders (Sep 2016 - Aug 2018, 96,478 orders, R$13.22M item revenue). Every number is produced by the pipeline; none is typed in by hand.

## 1. Late delivery is the clearest lever on customer satisfaction
- Late orders average **2.57** stars vs **4.29** for on-time orders (difference -1.73, bootstrap 95% CI [-1.77, -1.69], Cliff's delta -0.55, a large effect).
- **54.1%** of late orders get a 1-2 star review vs **9.2%** of on-time ones (+44.8 points, CI [43.7, 46.0]).
- Orders only 1-3 days late already fall to 3.77 stars. 7+ days late falls to 1.73 stars.
- Late orders are about 8% of orders but **33.8%** of all 1-2 star reviews.
- **Recommendation:** treat promise accuracy as a product metric. Sellers and states with high late rates (AL 23.9%, MA 19.7%, PI 16.0%) are the first targets. Padding the promised date for risky lanes costs little: orders arrive on average 12.6 days after purchase against about 23.4 days promised, so most orders are early.

## 2. Growth is acquisition-driven, retention is almost absent
- **97.0%** of customers order once; they bring 94.5% of revenue. Month-over-month retention for later months averages about 0.3%.
- Revenue grew from R$112K (Jan 2017) to a R$988K peak in Nov 2017 (+52% MoM, Black Friday), then plateaued at roughly R$0.83-0.98M per month through 2018.
- **Recommendation:** a post-purchase win-back flow aimed at the "At-risk high-value" segment (14.7% of customers, 28.8% of revenue, about 395 days since last order) is the largest addressable group. Test it as an A/B experiment: see `docs/AB_TEST_DESIGN.md` (baseline 90-day reorder rate 2.28%; a lift of about +0.5 pp or more is detectable with this customer base).

## 3. Revenue is concentrated
- The top spend decile of customers is **41.1%** of revenue.
- 18 of 74 product categories make up 80% of revenue.
- São Paulo state alone is 38.3% of revenue.
- Credit card is 77% of payments, boleto 19.9%.

## 4. Predicting late deliveries: useful but modest
- Using only information known at purchase time, with a time-based split (train to Mar 2018, test Apr-Aug 2018): logistic regression ROC-AUC **0.73**, PR-AUC 0.137 vs 0.06 for random.
- Flagging the riskiest 10% of orders catches 25.7% of late orders at 15.5% precision (**2.6x lift**).
- A gradient-boosting model did not beat the linear one (ROC-AUC 0.71), so the simpler model was kept.
- Honest read: purchase-time signals (promised window, origin/destination state, price) give a useful triage list, not a reliable per-order predictor. Seller stock and carrier data would be needed to do better.

## Caveats
- Observational data: the late-vs-review link is strong but not proof of causation.
- 2016 and late 2018 months are partial and excluded from trend claims.
- 551 duplicate review rows and 610 products without a category were found (see `reports/data_quality.md`) and handled explicitly.
