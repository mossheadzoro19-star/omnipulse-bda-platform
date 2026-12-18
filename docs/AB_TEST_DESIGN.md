# A/B test design: win-back message for one-time buyers

**Why:** 97% of customers order once. If a post-purchase message can bring even a few more back, the revenue effect is large. This is a design to run, not a result: no campaign was run and no effect is claimed.

## Hypothesis
- **H0:** the share of customers who place a second order within 90 days is the same with and without the message.
- **H1:** it is higher with the message.

## Design
- **Unit:** customer (`customer_unique_id`), randomised 50/50 at the time of their first delivered order.
- **Eligible:** customers with exactly one delivered order and a valid contact channel.
- **Treatment:** one win-back message about 30 days after delivery (relevant category, no discount). **Control:** nothing.
- **Primary metric:** second order within 90 days of the first. **Guardrails:** review score of the next order, unsubscribe or complaint rate, margin per order (if a discount is ever tested).
- **Test:** two-sided two-proportion z-test, alpha 0.05, power 80%, with a confidence interval for the lift. Decide the sample size up front and do not stop early when the result looks good.
- **Checks before reading results:** sample-ratio check (50/50 split), balance on state and first-order value.

## Baseline and sample size (computed from the data)
Measured baseline: **2.28%** of customers reorder within 90 days (75,320 customers had a full 90-day window). Required customers for 80% power:

| Absolute lift | Target rate | Per arm | Total | Share of eligible base |
|---|---|---|---|---|
| +0.25 pp | 2.53% | 58,847 | 117,694 | 156% (not feasible) |
| +0.5 pp | 2.78% | 15,457 | 30,914 | 41% |
| +1.0 pp | 3.28% | 4,235 | 8,470 | 11% |
| +2.0 pp | 4.28% | 1,243 | 2,486 | 3% |

**Reading it:** with the customer base of this dataset, a test can reliably detect a lift of about +0.5 pp or more. Smaller effects would need more customers than exist here. Reproduce the table with `python run_all.py 7` (also saved in `reports/ab_test_plan.json`).

## Risks and limits
- Customers contacted could be influenced by other campaigns; run the test in a quiet period.
- Seasonality (for example Black Friday) shifts the baseline; run control and treatment at the same time.
- A statistically significant lift still needs a check that the extra orders are profitable.
