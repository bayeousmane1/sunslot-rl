import json
from dataclasses import asdict, astuple
import shutil
import subprocess
import unittest
from pathlib import Path

from sunslot.data import SCENARIOS, Event, read_day, sample
from sunslot.env import Action, frugal, greedy, reserve, simulate
from sunslot.experiment import DEMO, Bundle
from sunslot.learning import PolicyTable
from sunslot.models import Models
from sunslot.oracle import hindsight


class ReferenceFilesTests(unittest.TestCase):
    def test_downloads_match_interactive_lab(self):
        docs = Path("docs")
        script = (docs / "lab-data.js").read_text()
        data = json.loads(script.split(" = ", 1)[1].strip().rstrip(";"))
        bundle = Bundle.load(docs / "bundle.json")
        self.assertEqual(data["models"], json.loads(json.dumps(asdict(bundle.models))))
        self.assertEqual(data["decisions"], "".join(str(int(a)) for a in bundle.policy.decisions))
        day = read_day(docs / "day.csv")
        self.assertEqual([list(astuple(e)) for e in day], data["traces"]["mixed"][0])
        self.assertEqual(data["report"], json.loads(Path("results/benchmark.json").read_text()))


@unittest.skipUnless(shutil.which("node"), "Node.js unavailable")
class WebParityTests(unittest.TestCase):
    def test_all_demo_states(self):
        script = Path("docs/lab-data.js").read_text()
        data = json.loads(script.split(" = ", 1)[1].strip().rstrip(";"))
        models = Models(**data["models"])
        table = PolicyTable(tuple(Action(int(a)) for a in data["decisions"]))
        result = subprocess.check_output(["node", "tests/check-engine.cjs"])
        reference = iter(json.loads(result))
        for scenario in SCENARIOS:
            for i, rows in enumerate(data["traces"][scenario]):
                day = tuple(Event(*row) for row in rows)
                self.assertEqual(day, sample(DEMO + i, scenario))
                for start in range(13):
                    histories = [simulate(day, models, p, start) for p in (greedy, frugal, reserve, table)]
                    histories.append(hindsight(day, models, start))
                    for run in histories:
                        self.assertEqual(next(reference), [[s.action, s.reward, s.remaining] for s in run])
        self.assertIsNone(next(reference, None))
