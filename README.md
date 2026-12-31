# Retention Lift Lab

**If only one customer in five can receive an offer, should the team contact people most likely to leave or people most likely to respond?**

This reproducible simulation separates risk prediction from causal targeting. A five-fold doubly robust learner trains on 12,000 observational records. An independent randomized experiment with 30,000 synthetic customers evaluates the resulting policies. A second experiment deliberately misspecifies the models and weakens overlap to expose failure modes.

[Interactive report](index.html) · [Policy estimates](policies.csv) · [Simulation diagnostics](stress.csv) · [Replication data](trials.csv)

Download the repository and open `index.html` in a browser. The dashboard runs offline.

## Decision at a 20% budget

With 6,000 offers per policy, targeting estimated treatment effects instead of baseline churn risk increased estimated retention by **3.10 percentage points** across all eligible customers. The paired 95% interval was **2.64 to 3.55 points**. This is a simulated comparison, not a measured business outcome.

| Targeting rule | Incremental retention vs. no offers | 95% interval | Known simulated effect |
|---|---:|---:|---:|
| Random | −0.20 pp | −0.62 to 0.21 | 0.11 pp |
| Highest untreated churn risk | 0.33 pp | −0.12 to 0.77 | 0.61 pp |
| Highest predicted uplift | 3.42 pp | 3.03 to 3.81 | 3.40 pp |
| Oracle upper bound on expected lift | 4.06 pp | 3.63 to 4.50 | 3.86 pp |

Risk and responsiveness diverge by design. The offer can even reduce retention for some customers. Selecting customers solely by churn risk ignores this possibility. A real campaign would need a prospectively randomized pilot, offer costs, contact preferences and a margin-based objective.

## Identification and estimation

**Data-generating process.** Four standardized covariates represent usage, tenure, support burden and price sensitivity. Assignment in the observational sample depends on these variables and nonlinear interactions. Potential retention probabilities use separate logistic response curves. Only the observed outcome is used for fitting. The full equations and seeds are in [study.py](study.py).

**Estimand.** Let A be the offer, Y be binary retention, e the propensity and m₀, m₁ the conditional response probabilities. Under consistency, conditional exchangeability, positivity and no interference, the mean of the augmented inverse probability weighted score estimates the average retention effect.

```text
score = m₁ − m₀ + A(Y − m₁)/e − (1 − A)(Y − m₀)/(1 − e)
```

The observational analysis fits logistic nuisance models outside each held fold and clips estimated propensities to [0.02, 0.98]. A ridge regression of held-out scores on nonlinear customer features supplies an uplift ranking. The risk benchmark uses the predicted probability of leaving without treatment. As a diagnostic, the naive retention difference was −18.56 points. The adjusted estimate was +2.31 points, with a 95% interval of +0.67 to +3.94. The known conditional effect averaged +0.85 points in that sample.

**Policy evaluation.** A separate simulation assigns offers at random with probability 0.5. Rankings use customer features and models frozen before observing trial responses. Each policy flags exactly the allowed fraction of customers. Its value relative to no offers is the mean of its selection indicator times the randomized-trial score. For the paired contrast, multiply the same score by the difference in selection indicators. This retains covariance between policies. Only the oracle benchmark uses unobserved truth.

**Uncertainty.** Normal intervals use empirical standard errors of the individual contributions. Policy intervals are approximate and condition on the fitted rankings. They omit model retraining uncertainty and are pointwise across budgets. The dashboard shows six possible capacities, not six independent experiments. The 20% example illustrates a decision rather than a statistically selected optimum.

## Stress test

The study uses 100 seeds at each of two selection strengths, with 2,500 customers per draw. Each cohort is evaluated four times. Rich models include the nonlinear terms used to generate the data. Restricted models omit interactions and curvature. All specifications use identical folds within a draw.

| Correct nonlinear terms in | Standard selection RMSE | Strong selection RMSE |
|---|---:|---:|
| Both models | 1.96 pp | 2.81 pp |
| Propensity only | 2.07 pp | 3.16 pp |
| Response only | 1.84 pp | 2.78 pp |
| Neither | 7.26 pp | 16.89 pp |

With stronger assignment selection and both models rich, the fraction of propensities clipped increased from 1.31% to 12.19%. Weaker overlap made the same estimator less precise. Correctly modeling one component helped in this simulation, but clipping can introduce bias even if the propensity model is correct.

Each replication measures error against the conditional effects averaged over that draw's covariates. Coverage in [stress.py](stress.py) uses the dispersion of score minus known individual conditional effect as a simulation diagnostic. It is not an interval available on real records. The CSV reports the Monte Carlo standard error of mean bias. With 100 runs, estimated coverage near 95% has roughly 2.2 percentage points of Monte Carlo standard error.

## Reproduction

Tested with Python 3.12 and NumPy 2.5.5. No credentials or external datasets are required.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python study.py
python stress.py
python report.py
```

- [study.py](study.py) simulates cohorts, fits ridge-stabilized logistic models with Newton updates, builds scores and evaluates policies.
- [stress.py](stress.py) produces 800 model-by-cohort comparisons using three parallel workers.
- [report.py](report.py) renders the dashboard from the CSVs.
- [test_study.py](test_study.py) verifies fold separation, budget constraints, the randomized evaluation guard, score arithmetic and isolation of simulator truth.

## Scope

The simulator deliberately makes all confounders observable. Unmeasured confounding, changing treatment effects, customer interference and changing offer costs could overturn the conclusions. The model does not validate a targeting decision on any real population. This project contains synthetic data only.
