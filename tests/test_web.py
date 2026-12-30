import json
import shutil
import subprocess
import unittest
from pathlib import Path

from sunslot.data import SCENARIOS, Event, sample
from sunslot.env import Action, frugal, greedy, reserve, simulate
from sunslot.experiment import DEMO
from sunslot.learning import PolicyTable
from sunslot.models import Models
from sunslot.oracle import hindsight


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
