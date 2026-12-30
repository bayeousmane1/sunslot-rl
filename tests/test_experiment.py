import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from sunslot.data import SCENARIOS
from sunslot.experiment import (DEMO, FIT, LIMIT, TEST, TRAIN, Bundle,
                                benchmark, interval)


class ExperimentTests(unittest.TestCase):
    def test_seed_partitions(self):
        self.assertLess(max(FIT), TRAIN)
        self.assertLess(TRAIN + LIMIT, TEST)
        self.assertLess(TEST + LIMIT, DEMO)

    def test_paired_bootstrap(self):
        self.assertEqual(interval([1, 1, 1]), {"delta": 1, "low": 1, "high": 1})
        values = [-4, 2, 1, 1]
        stats = interval(values)
        self.assertEqual(stats, interval(values))
        self.assertLess(stats["low"], 0)
        self.assertGreater(stats["high"], 0)
        with self.assertRaises(ValueError):
            interval([1])

    def test_end_to_end_and_invalid_input(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            report = benchmark(out, 12, 8)
            self.assertEqual(json.loads((out / "results.json").read_text()), report)
            self.assertEqual(list(report["scenarios"]), list(SCENARIOS))
            for result in report["scenarios"].values():
                means = result["means"]
                self.assertGreaterEqual(means["oracle"]["score"], means["q"]["score"])
                self.assertEqual(result["q_minus_reserve"]["delta"],
                                 means["q"]["score"] - means["reserve"]["score"])
            path = out / "bundle.json"
            bundle = Bundle.load(path)
            bundle.save(out / "copy.json")
            self.assertEqual(path.read_bytes(), (out / "copy.json").read_bytes())
            cmd = [sys.executable, "-m", "sunslot", "replay", str(path), str(out / "day.csv")]
            rows = subprocess.check_output(cmd, text=True).splitlines()
            self.assertEqual(len(rows), 121)
            self.assertEqual(rows[1], subprocess.check_output(cmd, text=True).splitlines()[1])
            valid = json.loads(path.read_text())
            for key, bad in (("schema", "v2"), ("policy", [0]), ("models", None),
                             ("policy", [2] * 1248), ("policy", [False] * 1248)):
                path.write_text(json.dumps({**valid, key: bad}))
                with self.assertRaises(ValueError):
                    Bundle.load(path)
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("Traceback", result.stderr)
