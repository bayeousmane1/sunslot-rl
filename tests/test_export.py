import shutil
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from sunslot.data import sample
from sunslot.env import Action, simulate
from sunslot.experiment import Bundle, learn
from sunslot.learning import states

PROBE = """
#include <stdio.h>
#include "sunslot.h"
#include "sunslot.h"
int main(void) {
    if (sizeof sunslot_table != 312 || sunslot_choose(24, 5, 0, 0) != SUN_SLEEP ||
        sunslot_choose(0, 13, 1, 0) != SUN_SLEEP || sunslot_choose(2, 4, 2, 0) != SUN_SLEEP ||
        sunslot_predict(SUN_SLEEP, 0, 0, 0) != -1 ||
        sunslot_predict(SUN_FULL, -128, 0, 0) != -1) return 1;
    for (unsigned s = 0; s < 24; ++s)
        for (unsigned b = 0; b < 13; ++b)
            for (unsigned u = 0; u < 2; ++u)
                for (unsigned n = 0; n < 2; ++n)
                    putchar(sunslot_choose(s,b,u,n));
    for (int x = -127; x <= 127; ++x)
        for (int y = -127; y <= 127; ++y)
            for (unsigned n = 0; n < 2; ++n) {
                putchar(sunslot_predict(SUN_TINY, x, y, n));
                putchar(sunslot_predict(SUN_FULL, x, y, n));
            }
    return 0;
}
"""


@unittest.skipUnless(shutil.which("cc"), "C compiler unavailable")
class ExportTests(unittest.TestCase):
    def test_compiled_parity(self):
        self.check_bundle(learn(64))

    def test_published_header_parity(self):
        self.check_bundle(Bundle.load(Path("docs/bundle.json")), Path("docs/sunslot.h"))

    def check_bundle(self, bundle, published=None):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            model = root / "bundle.json"
            bundle.save(model)
            command = [sys.executable, "-m", "sunslot", "export-c", str(model)]
            generated = subprocess.check_output(command)
            if published is not None:
                self.assertEqual(published.read_bytes(), generated)
            (root / "sunslot.h").write_bytes(generated)
            (root / "probe.c").write_text(PROBE)
            flags = ["cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic", "-I", folder]
            binary = str(root / "test")
            subprocess.run([*flags, str(root / "probe.c"), "-o", binary], check=True)
            data = subprocess.check_output([binary])
            expected = bytearray(bundle.policy(s) for s in states())
            event = sample(0)[0]
            for x in range(-127, 128):
                for y in range(-127, 128):
                    for noise in (0, 1):
                        e = replace(event, amplitude=x, spectrum=y, noisy=noise)
                        expected.extend(bundle.models.predict(e))
            self.assertEqual(len(expected), len(data))
            for i, (actual, target) in enumerate(zip(data, expected)):
                if actual != target:
                    self.fail(f"byte {i}: got {actual}, expected {target}")

            subprocess.run([*flags, "examples/sensor.c", "-o", binary], check=True)
            trace = Path("examples/day.csv").read_bytes()
            lines = subprocess.check_output([binary], input=trace).decode().splitlines()
            day = sample(42)
            steps = simulate(day, bundle.models, bundle.policy)
            self.assertEqual(len(lines), 25)
            for e, step, line in zip(day, steps, lines[1:]):
                pred = -1 if step.action == Action.SLEEP else bundle.models.predict(e)[step.action-1]
                self.assertEqual(line, f"{e.slot},{int(step.action)},{pred},{step.remaining}")
