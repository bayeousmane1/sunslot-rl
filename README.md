# SunSlot RL

How should a solar-powered sensor spend its last units of energy? SunSlot
simulates a day of inference requests with unpredictable clouds, priorities
and signal quality.

## Reproduce a day

From the repository root, use Python 3.10 or later. No runtime dependencies.

```sh
python -m unittest discover -v
python -c "from sunslot.data import sample; print(sample(42)[0])"
```

[Example CSV](examples/day.csv) · One row per hour starting at 06:00.
Slots run from 0 to 23. Harvest is an integer in simulated units, urgent
and noisy are binary flags. Amplitude and spectrum are signed sensor
features in [−127, 127]. Label is a binary ground truth. The synthetic
data generator separates weather, priority and signal randomness so a
change of weather can be replayed on identical events.
