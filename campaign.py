"""Randomized two-week campaign experiment. No customer records written."""
import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

URL = "https://github.com/maks-sh/scikit-uplift-data/releases/download/hillstrom-v1/hillstorm_no_indices.csv.gz"
SHA = "bab6578f60db5d792f1c2372c502f029152a5249cf5ea84390f3b7f885d7234f"
ARMS = ["No E-Mail", "Mens E-Mail", "Womens E-Mail"]


def load(path):
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == SHA
    with gzip.open(path, "rt") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 64000
    x = np.array([[1, float(r["recency"])/12, np.log1p(float(r["history"]))/6,
                   float(r["mens"]), float(r["womens"]), float(r["newbie"]),
                   r["channel"]=="Web", r["channel"]=="Phone",
                   r["zip_code"]=="Urban", r["zip_code"]=="Rural"] for r in rows])
    a = np.array([ARMS.index(r["segment"]) for r in rows])
    y = np.array([[float(r[k]) for k in ("visit","conversion","spend")] for r in rows])
    return x, a, y


def interval(score):
    mean = np.mean(score)*100
    margin = 1.96*np.std(score,ddof=1)*100/np.sqrt(len(score))
    return [mean, mean-margin, mean+margin]


def select(scores, fraction=0.2):
    order = np.argsort(-scores, kind="stable")
    mask = np.zeros(len(scores), bool)
    mask[order[:int(len(scores)*fraction)]] = True
    return mask


def analyze(x, a, y):
    # Pool the two creatives for an equal-mixture campaign.
    t = a != 0
    results = {"counts":np.bincount(a).tolist(), "arm_rates":[y[a==k].mean(0).tolist() for k in range(3)]}
    for j,key in enumerate(["visits","purchases"]):
        treated, control = y[t,j], y[~t,j]
        lift = 100*(treated.mean()-control.mean())
        radius = 196*np.sqrt(treated.var(ddof=1)/len(treated)+control.var(ddof=1)/len(control))
        results[key] = [lift,lift-radius,lift+radius]
    train, test = np.split(np.random.default_rng(81).permutation(len(x)),[40000])
    # Arm-specific ridge regressions using pre-treatment features only.
    def predict(arm):
        ids = train[t[train]==arm]
        z = x[ids]
        penalty = 10*np.eye(z.shape[1])
        penalty[0,0] = 0
        coef = np.linalg.solve(z.T@z+penalty,z.T@y[ids,0])
        return np.clip(x[test]@coef,0,1)
    m0, m1 = predict(False), predict(True)
    action, visit = t[test], y[test,0]
    # Doubly robust visit score with the design probabilities.
    score = m1-m0 + action*(visit-m1)/(2/3) - (~action)*(visit-m0)/(1/3)
    uplift, propensity = select(m1-m0), select(m1)
    assert uplift.sum() == propensity.sum() == 4800
    results["policies"] = {k:interval(mask*score) for k,mask in
                           [("Random in expectation",0.2), ("Visit propensity",propensity),
                            ("Incremental visits",uplift)]}
    results["paired"] = interval((uplift.astype(float)-propensity)*score)
    return results


if __name__ == "__main__":
    report = analyze(*load(sys.argv[1]))
    Path("campaign.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))
