import unittest
from dataclasses import replace

from sunslot.data import SCENARIOS, sample
from sunslot.env import (CAPACITY, COST, START, Action, State, frugal,
                         greedy, reserve, rewards, simulate)
from sunslot.models import Models

FIXED = Models((1, 0, 0, 0), (-1, 0, 0, 0))


class EnvironmentTests(unittest.TestCase):
    def test_energy_conservation(self):
        for scenario in SCENARIOS:
            for policy in (greedy, frugal, reserve):
                for seed in range(10):
                    day = sample(seed, scenario)
                    history = simulate(day, FIXED, policy)
                    self.assertEqual(len(history), 24)
                    self.assertTrue(all(0 <= s.remaining <= CAPACITY for s in history))
                    self.assertEqual(START + sum(e.harvest for e in day),
                                     sum(COST[s.action] + s.spill for s in history)
                                     + history[-1].remaining)

    def test_reward_table(self):
        e = replace(sample(1)[0], urgent=1, label=1)
        self.assertEqual(rewards(e, FIXED), (0, 4, -4))
        self.assertEqual(rewards(replace(e, urgent=0, label=0), FIXED), (0, -1, 1))

    def test_zero_and_overflow(self):
        dark = tuple(replace(e, harvest=0) for e in sample(2))
        self.assertTrue(all(s.action == Action.SLEEP for s in simulate(dark, FIXED, greedy, 0)))
        sun = tuple(replace(e, harvest=20) for e in dark)
        first = simulate(sun, FIXED, reserve, 0)[0]
        self.assertEqual(first.spill, 20 - CAPACITY)
        self.assertEqual(first.state.battery, CAPACITY)

    def test_reject_borrowing_and_negative_indices(self):
        for invalid in (Action.FULL, -1, 1.0, None):
            with self.assertRaises(ValueError):
                simulate(sample(1), FIXED, lambda _: invalid, 0)
        with self.assertRaises(ValueError):
            simulate(sample(2), FIXED, greedy, CAPACITY + 1)

    def test_causal_interface(self):
        self.assertEqual(State._fields, ("slot", "battery", "urgent", "noisy"))
        day = sample(18)
        altered = tuple(replace(e, amplitude=0, spectrum=0, label=1-e.label) for e in day)
        self.assertEqual([s.action for s in simulate(day, FIXED, reserve)],
                         [s.action for s in simulate(altered, FIXED, reserve)])
