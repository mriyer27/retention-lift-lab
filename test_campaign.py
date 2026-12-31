import unittest
import numpy as np
from campaign import select, interval, analyze


class CampaignTests(unittest.TestCase):
    def test_capacity_with_ties(self):
        self.assertEqual(select(np.ones(24000)).sum(),4800)

    def test_paired_null(self):
        self.assertEqual(interval(np.zeros(200)),[0.,0.,0.])

    def test_no_event(self):
        x = np.ones((64000,2))
        a = np.arange(64000)%3
        y = np.zeros((64000,3))
        report = analyze(x,a,y)
        self.assertEqual(report["paired"],[0.,0.,0.])
        self.assertEqual(report["visits"],[0.,0.,0.])
