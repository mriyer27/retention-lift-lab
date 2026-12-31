from dataclasses import replace
import unittest
import numpy as np
from study import (simulate, select_top, splits, scores, crossfit, evaluate, sigmoid,
                   FOLDS)
from stress import run_one


class CausalChecks(unittest.TestCase):
    def test_folds_disjoint_and_exhaustive(self):
        hits=np.zeros(501,dtype=int)
        for train,test in splits(501):
            self.assertEqual(len(set(train)&set(test)),0)
            self.assertEqual(len(train)+len(test),501)
            hits[test]+=1
        self.assertTrue((hits==1).all())

    def test_no_held_outcome_leakage(self):
        c=simulate(1000,1)
        _,test=next(splits(1000))
        e,mu=crossfit(c.x,c.a,c.y)
        new=c.y.copy()
        new[test]=1-new[test]
        alt_e,alt_mu=crossfit(c.x,c.a,new)
        np.testing.assert_allclose(e[test],alt_e[test])
        np.testing.assert_allclose(mu[test],alt_mu[test])

    def test_exact_capacity_and_ties(self):
        np.testing.assert_equal(select_top(np.ones(5),2),[1,1,0,0,0])
        self.assertEqual(select_top(np.ones(12),0).sum(),0)
        with self.assertRaises(ValueError):
            select_top(np.ones(1),2)

    def test_overlap_guard(self):
        c=simulate(500,2)
        with self.assertRaises(ValueError):
            evaluate(c,c)

    def test_constant_outcome_score(self):
        a=np.array([0,1])
        y=np.ones(2)
        np.testing.assert_equal(scores(a,y,np.array([0.,1.]),np.ones((2,2))),[0,0])
        self.assertTrue(np.isfinite(sigmoid(np.array([-1e6,1e6]))).all())

    def test_correct_randomization_cancels_wrong_predictions(self):
        a=np.array([0,1])
        y=np.array([0.,1.])
        mu=np.array([[.6,.1],[.6,.1]])
        self.assertAlmostEqual(scores(a,y,np.array([.5,.5]),mu).mean(),1.)

    def test_learning_does_not_depend_on_oracle(self):
        train,trial=simulate(1500,3),simulate(2000,4,trial=True)
        true_rows,_=evaluate(train,trial)
        changed=replace(trial,p0=trial.p1,p1=trial.p0)
        altered,_=evaluate(train,changed)
        for a,b in zip(true_rows,altered):
            if a[1]!="oracle":
                np.testing.assert_allclose(a[2:-1],b[2:-1])

    def test_reference_experiment(self):
        rows,_=evaluate(simulate(12000,270),simulate(30000,271,trial=True))
        self.assertEqual(len(rows),24)
        for row in rows:
            self.assertEqual(row[2],300*row[0])
            if row[1]=="risk":
                self.assertEqual(row[6],0)
            if row[:2]==[20,"uplift"]:
                self.assertAlmostEqual(row[6],3.095,places=3)
                self.assertTrue(row[7]<row[6]<row[8])

    def test_stress_configurations(self):
        result=run_one((500,1.0))
        self.assertEqual({r[2] for r in result},{"both","response","propensity","neither"})
        self.assertEqual(len({r[3] for r in result}),1)


if __name__=="__main__":
    unittest.main()
