import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from sunslot.data import read_day, sample, validate, write_day


class TraceTests(unittest.TestCase):
    def test_seed_and_clock(self):
        day = sample(70)
        self.assertEqual(day, sample(70))
        self.assertNotEqual(day, sample(71))
        self.assertEqual(len(day), 24)
        self.assertFalse(any(row.harvest for row in day[12:]))
        with self.assertRaises(ValueError):
            sample(70, "typo")

    def test_paired_stress_tests(self):
        for normal, dark, shift in zip(sample(11), sample(11, "overcast"),
                                       sample(11, "night-shift")):
            self.assertEqual(replace(normal, harvest=normal.harvest // 2), dark)
            self.assertGreaterEqual(shift.urgent, normal.urgent)
            self.assertEqual(replace(normal, urgent=shift.urgent), shift)
            if normal.slot < 12:
                self.assertEqual(normal, shift)

    def test_reject_bad_days(self):
        day = sample(10)
        for malformed in (day[:23], day[::-1], day + day, day[:1] + day[:23]):
            with self.assertRaises(ValueError):
                validate(malformed)
        for bad in (dict(urgent=2), dict(slot=-1), dict(spectrum=128),
                    dict(label=0.0), dict(harvest=-1), dict(noisy=3)):
            with self.assertRaises(ValueError):
                replace(day[0], **bad)

    def test_csv_contract(self):
        day = sample(3)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "trace.csv"
            write_day(path, day)
            self.assertEqual(read_day(path), day)
            valid = path.read_text()
            for bad in ("", valid.replace("slot", "hour"), valid + "2,3\n",
                        valid.replace("\n0,", "\nX,"), valid.replace("\n1,", "\n0,")):
                path.write_text(bad)
                with self.assertRaises(ValueError):
                    read_day(path)
