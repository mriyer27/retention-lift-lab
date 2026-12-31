# Retention Lift Lab · Customer reactivation

**Does a retail email bring customers back?** In a randomized field experiment with 64,000 customers, sending one of two emails increased the two-week visit rate by **6.09 percentage points**. The purchase increase was much smaller at **0.50 points**.

[Interactive report](index.html) · [Aggregate results](campaign.json) · [Analysis](campaign.py) · [Tests](test_campaign.py)

Download the report and open it locally. The two-week outcomes measure re-engagement and conversion. Long-term retention was outside the observation window.

## Randomized comparison

| Assigned group | Customers | Visited | Purchased |
|---|---:|---:|---:|
| No email | 21,306 | 10.62% | 0.57% |
| Men's merchandise | 21,307 | 18.28% | 1.25% |
| Women's merchandise | 21,387 | 15.14% | 0.88% |

The pooled difference in proportions compares assignment to either email with no email. Independent-arm standard errors give approximate 95% intervals of **5.54 to 6.63 points** for visits and **0.35 to 0.64 points** for purchases. Only 578 customers bought anything. These results concern a single historical experiment.

## Who should receive a limited campaign?

Randomly separate 40,000 training customers from 24,000 evaluation customers. Use pre-campaign recency, historical spending, category purchases, new-customer status, channel and area type. Fit separate ridge regressions for visits with and without email. Clip predictions to the unit interval. Both policies allocate 4,800 emails, or 20% of the evaluation set.

| Allocation policy | Estimated additional visits per 100 eligible customers | Approximate 95% interval |
|---|---:|---:|
| Random, in expectation | 1.25 | 1.08 to 1.43 |
| Highest predicted visit rate with email | 1.77 | 1.30 to 2.25 |
| Highest predicted incremental response | 1.98 | 1.58 to 2.39 |

For a held-out customer let A indicate email assignment, Y the visit, p = 2/3 the design probability and m1 and m0 the fitted visit probabilities. Compute the augmented inverse probability weighted score

```
D = m1 - m0 + A (Y - m1) / p - (1 - A) (Y - m0) / (1 - p)
```

Average the policy indicator times D over all eligible customers. The comparison assumes consistency, no interference and randomization. The paired difference is **+0.21 points** with a 95% interval from **−0.20 to +0.61**. The evidence does not clearly favor incremental targeting over visit propensity. The intervals condition on the fitted policies and observed evaluation features. A prospective comparison with margin and unsubscribe outcomes would better inform a rollout.

## Reproduce the main study

Python 3.12 and NumPy. The program checks the source digest and emits only aggregate results.

```sh
python3 -m pip install -r requirements.txt
curl -fL 'https://github.com/maks-sh/scikit-uplift-data/releases/download/hillstrom-v1/hillstorm_no_indices.csv.gz' -o ../trial.csv.gz
python3 campaign.py ../trial.csv.gz
python3 field_report.py
python3 -m unittest test_campaign
```

**Source.** Kevin Hillstrom, [MineThatData E-Mail Analytics and Data Mining Challenge](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html), 2008. See the [dataset description](https://www.tensorflow.org/datasets/catalog/hillstrom) and [scikit-uplift mirror](https://github.com/maks-sh/scikit-uplift-data/releases/tag/hillstrom-v1). The customer-level records are excluded.

Earlier simulation code remains as a separate methodological exercise. Its simulated churn and treatment effects do not enter the study above. Running the earlier report script in this directory replaces the dashboard. Run `python3 field_report.py` to restore the field experiment.
