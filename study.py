"""Causal retention analysis on simulated observational data and an independent trial."""
from dataclasses import dataclass
from pathlib import Path
import csv
import numpy as np

ROOT = Path(__file__).resolve().parent
FOLDS = 5
CLIP = .02


@dataclass
class Cohort:
    x: np.ndarray
    a: np.ndarray
    y: np.ndarray
    # Only the evaluation harness can use these simulated reference probabilities.
    p0: np.ndarray
    p1: np.ndarray
    propensity: np.ndarray


def sigmoid(z):
    return 1 / (1 + np.exp(-np.clip(z, -35, 35)))


def basis(x, rich):
    usage, tenure, tickets, price = x.T
    cols = [np.ones(len(x)), usage, tenure, tickets, price]
    if rich:
        cols.extend([usage*price, tickets*price, usage**2-1, tickets*tenure])
    return np.column_stack(cols)


def simulate(n, seed, trial=False, overlap=1.0):
    rng = np.random.default_rng(seed)
    # Synthetic standardized usage, tenure, support burden, and price sensitivity.
    x = np.clip(rng.normal(size=(n, 4)), -2.5, 2.5)
    u, t, s, p = x.T
    logit = .85 + .75*u + .32*t - .62*s - .35*p + .5*u*p - .23*(u**2-1)
    effect = .22 + .78*p + .26*u - .35*s + .28*s*t
    p0, p1 = sigmoid(logit), sigmoid(logit + effect)
    selection = -.25 - .75*u - .3*t + .65*s + .38*p - .55*u*p + .4*(u**2-1)
    prop = np.full(n,.5) if trial else sigmoid(overlap*selection)
    a = rng.binomial(1,prop)
    y = rng.binomial(1,np.where(a,p1,p0))
    return Cohort(x,a,y,p0,p1,prop)


def logistic(X,y):
    """Ridge-stabilized Newton solve, no penalty on the intercept."""
    if len(np.unique(y)) < 2:
        raise ValueError("need both outcomes in each training group")
    beta = np.zeros(X.shape[1])
    penalty = np.eye(len(beta))*.01
    penalty[0,0] = 0
    for _ in range(50):
        p = sigmoid(X@beta)
        hessian = X.T@(X*(p*(1-p))[:,None]) + penalty
        step = np.linalg.solve(hessian,X.T@(y-p)-penalty@beta)
        beta += step
        if np.max(np.abs(step)) < 1e-7:
            return beta
    raise ArithmeticError("logistic regression did not converge")


def fit_outcomes(x,a,y,rich=True):
    X = basis(x,rich)
    return np.column_stack([logistic(X[a==arm],y[a==arm]) for arm in (0,1)])


def splits(n, seed=17, folds=FOLDS):
    ids = np.random.default_rng(seed).permutation(n)
    for held in np.array_split(ids,folds):
        yield np.setdiff1d(ids,held),held


def crossfit(x,a,y,rich_prop=True,rich_response=True):
    """Out-of-fold nuisance estimates. Training never sees the simulated truth."""
    e, mu = np.zeros(len(x)),np.zeros((len(x),2))
    for train,test in splits(len(x)):
        coef = logistic(basis(x[train],rich_prop),a[train])
        e[test] = sigmoid(basis(x[test],rich_prop)@coef)
        b = fit_outcomes(x[train],a[train],y[train],rich_response)
        mu[test] = sigmoid(basis(x[test],rich_response)@b)
    return e,mu


def scores(a,y,e,mu,clip=CLIP):
    e = np.clip(e,clip,1-clip)
    m0,m1 = mu.T
    return m1-m0+a*(y-m1)/e-(1-a)*(y-m0)/(1-e)


def estimate(values):
    mean = float(values.mean())
    se = float(values.std(ddof=1)/np.sqrt(len(values)))
    return np.array([mean,mean-1.96*se,mean+1.96*se])


def select_top(score,k):
    if not 0 <= k <= len(score):
        raise ValueError("invalid offer budget")
    selected = np.zeros(len(score))
    selected[np.argsort(-score,kind="stable")[:k]] = 1
    return selected


def evaluate(train,trial):
    """Fit on historical observations, freeze targeting, evaluate on the separate trial."""
    e,mu = crossfit(train.x,train.a,train.y)
    dr = scores(train.a,train.y,e,mu)
    X = basis(train.x,True)
    # Regress out-of-fold pseudo-outcomes on customer features for an uplift ranking.
    beta = np.linalg.solve(X.T@X + np.eye(X.shape[1]),X.T@dr)
    test = basis(trial.x,True)
    outcome = sigmoid(test@fit_outcomes(train.x,train.a,train.y))
    ranks = {"random":np.random.default_rng(88).random(len(test)),
             "risk":1-outcome[:,0], "uplift":test@beta}
    if not np.all(trial.propensity == .5):
        raise ValueError("policy evaluation requires randomized assignment")
    trial_scores = scores(trial.a,trial.y,np.full(len(test),.5),outcome)
    truth = trial.p1-trial.p0
    ranks["oracle"] = truth  # simulator-only benchmark
    out = []
    for pct in (5,10,20,30,40,50):
        k = len(test)*pct//100
        if not k:
            raise ValueError("trial too small")
        masks = {name:select_top(v,k) for name,v in ranks.items()}
        for name,mask in masks.items():
            # All effects are per 100 eligible customers, not per offer recipient.
            value = 100*estimate(mask*trial_scores)
            delta = 100*estimate((mask-masks["risk"])*trial_scores)
            out.append([pct,name,k,*value,*delta,100*np.mean(mask*truth)])
    a,y = train.a,train.y
    naive = y[a==1].mean()-y[a==0].mean()
    return out, [100*naive,*list(100*estimate(dr)),100*np.mean(train.p1-train.p0),
                 100*np.mean((e<CLIP)|(e>1-CLIP))]


def write_csv(path,fields,rows):
    with path.open("w",newline="") as f:
        w=csv.writer(f)
        w.writerow(fields.split())
        w.writerows(rows)


def main(dest=ROOT):
    train = simulate(12000,270)
    trial = simulate(30000,271,trial=True)
    results, diagnostics = evaluate(train,trial)
    write_csv(dest/"policies.csv","budget_pct policy offers lift_pp low high vs_risk_pp diff_low diff_high simulator_pp",results)
    write_csv(dest/"effects.csv","naive_pp aipw_pp low high sample_truth_pp clipped_pct",[diagnostics])
    for row in results:
        if row[0]==20:
            print(row[1], np.round(row[3:],3))
    print("Effect diagnostics",np.round(diagnostics,3))


if __name__ == "__main__":
    main()
