import unittest
from dataclasses import replace
from itertools import product

from sunslot.data import sample
from sunslot.env import Action, COST, greedy, frugal, reserve, simulate
from sunslot.models import fit
from sunslot.oracle import hindsight


class OracleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = fit(e for i in range(10) for e in sample(i))

    def test_exact_vs_enumeration(self):
        # No energy until the last four slots. Exhaust all 3**4 suffixes
        # independently of the planner and replay each feasible candidate.
        for seed in range(8):
            day = tuple(replace(e, harvest=0 if e.slot < 20 else (e.slot + seed) % 4)
                        for e in sample(seed + 500))
            best = 0
            for plan in product(Action, repeat=4):
                energy = score = 0
                for event, a in zip(day[-4:], plan):
                    energy += event.harvest - COST[a]
                    if energy < 0:
                        break
                    if a != Action.SLEEP:
                        correct = self.models.predict(event)[int(a) - 1] == event.label
                        score += (1 if correct else -1) * (4 if event.urgent else 1)
                else:
                    best = max(best, score)
            self.assertEqual(sum(s.reward for s in hindsight(day, self.models, 0)), best)

    def test_dominates_causal_policies(self):
        for seed in range(20, 40):
            day = sample(seed)
            plan = hindsight(day, self.models)
            self.assertTrue(all(step.reward >= 0 for step in plan))
            for policy in (greedy, frugal, reserve):
                online = simulate(day, self.models, policy)
                self.assertGreaterEqual(sum(s.reward for s in plan),
                                        sum(s.reward for s in online))

    def test_zero_harvest(self):
        day = tuple(replace(e, harvest=0) for e in sample(13))
        self.assertEqual(sum(s.reward for s in hindsight(day, self.models, 0)), 0)
