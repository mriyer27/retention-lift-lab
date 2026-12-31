"""Monte Carlo stress test of confounding, overlap and nuisance misspecification."""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from study import ROOT, simulate, crossfit, scores, estimate, write_csv, CLIP


def run_one(args):
    seed, overlap = args
    c = simulate(2500, seed, overlap=overlap)
    truth = (c.p1-c.p0).mean()
    results = []
    for name,prop,response in [("both",True,True),("propensity",True,False),
                               ("response",False,True),("neither",False,False)]:
        e,mu = crossfit(c.x,c.a,c.y,prop,response)
        score = scores(c.a,c.y,e,mu)
        # Center on each simulated individual's known effect for sample-effect coverage.
        diff = score-(c.p1-c.p0)
        err,lo,hi = estimate(diff)
        results.append([seed,overlap,name,truth,err,int(lo<=0<=hi),
                        np.mean((e<CLIP)|(e>1-CLIP))])
    return results


def summarize(rows):
    for key in sorted({(r[1],r[2]) for r in rows}):
        obs = np.array([r[4:] for r in rows if (r[1],r[2])==key])
        errors,covered,clipped = obs.T
        yield [*key,len(obs),100*errors.mean(),100*np.sqrt((errors**2).mean()),
               100*covered.mean(),100*clipped.mean(),100*errors.std(ddof=1)/np.sqrt(len(obs))]


if __name__=="__main__":
    tasks = [(i,k) for i in range(500,600) for k in (1.0,2.0)]
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows=[r for group in pool.map(run_one,tasks) for r in group]
    write_csv(ROOT/"trials.csv","seed selection_strength rich_models sample_truth error covered clipped_fraction",rows)
    write_csv(ROOT/"stress.csv","selection_strength rich_models replications bias_pp rmse_pp coverage_pct clipped_pct mcse_bias_pp",summarize(rows))
