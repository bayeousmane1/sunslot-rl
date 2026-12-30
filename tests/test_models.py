import unittest
from dataclasses import replace

from sunslot.data import sample
from sunslot.models import Models, accuracy, fit


class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train = [e for i in range(40) for e in sample(i)]
        cls.model = fit(cls.train, epochs=5)

    def test_integer_inference(self):
        self.assertEqual(self.model, fit(iter(self.train), epochs=5))
        self.assertEqual(self.model.tiny[2:], (0, 0))
        self.assertTrue(all(type(w) is int for w in self.model.full))
        tie = Models((0, 0, 0, 0), (0, 0, 0, 0))
        self.assertEqual(tie.predict(self.train[0]), (1, 1))

    def test_feature_visibility(self):
        for event in sample(55):
            pred = self.model.predict(event)
            other = replace(event, label=1-event.label, urgent=1-event.urgent, harvest=0)
            self.assertEqual(pred, self.model.predict(other))
            other = replace(event, spectrum=-event.spectrum, noisy=1-event.noisy)
            self.assertEqual(pred[0], self.model.predict(other)[0])

    def test_unseen_noisy_signals(self):
        rows = (e for i in range(100, 150) for e in sample(i) if e.noisy)
        scores = accuracy(self.model, rows)
        self.assertGreater(scores["full"], 0.85)
        self.assertGreater(scores["full"] - scores["tiny"], 0.2)

    def test_validation(self):
        with self.assertRaises(ValueError):
            fit([])
        with self.assertRaises(ValueError):
            fit(self.train[:1])
        with self.assertRaises(ValueError):
            accuracy(self.model, [])
