import unittest
from dataclasses import replace

from sunslot.data import sample
from sunslot.env import Action, State, simulate
from sunslot.learning import SIZE, Learner, PolicyTable, states, train
from sunslot.models import Models
from sunslot.oracle import hindsight

MODELS = Models((1, 0, 0, 0), (-1, 0, 0, 0))


class LearningTests(unittest.TestCase):
    def test_state_layout_and_feasibility(self):
        self.assertEqual(list(range(SIZE)), [s.index for s in states()])
        self.assertEqual(SIZE, 1248)
        with self.assertRaises(ValueError):
            PolicyTable((Action.FULL,) * SIZE)
        with self.assertRaises(ValueError):
            PolicyTable(())
        with self.assertRaises(ValueError):
            train([], MODELS)
        self.assertEqual(set(Learner(MODELS).freeze().decisions), {Action.SLEEP})

    def test_known_credit_assignment(self):
        day = tuple(replace(e, urgent=int(e.slot == 23), label=1, harvest=0, noisy=0)
                    for e in sample(50))
        learner = Learner(MODELS)
        learner.replay(day)
        table = learner.freeze()
        # With one unit left, preserve it for the urgent final event.
        self.assertEqual(table(State(22, 1, 0, 0)), Action.SLEEP)
        self.assertEqual(table(State(23, 1, 1, 0)), Action.TINY)
        self.assertEqual(learner.q[State(22, 1, 0, 0).index][:2], [4, 1])
        self.assertEqual(learner.q[State(23, 3, 1, 0).index], [0, 4, -4])
        self.assertEqual(table(State(22, 2, 0, 0)), Action.TINY)

    def test_one_deterministic_day_matches_planner(self):
        day = sample(42)
        learned = simulate(day, MODELS, train([day], MODELS))
        self.assertEqual(learned, hindsight(day, MODELS))

    def test_snapshot_and_determinism(self):
        days = [sample(i) for i in range(12)]
        learner = Learner(MODELS)
        for day in days:
            learner.replay(day)
        frozen = learner.freeze()
        learner.replay(sample(45))
        self.assertEqual(frozen, train(iter(days), MODELS))
