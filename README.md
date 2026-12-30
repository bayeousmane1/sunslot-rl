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

## Two inference paths

`sunslot.models.fit` learns two logistic regressions. Tiny uses one amplitude
reading. Full also acquires a spectral feature and can discount amplitude in
noise. Both learn from labeled traces with stochastic gradient descent and
use integer weights at inference. The signal generator is deliberately
simple, so classifier accuracy describes this simulator only.

## Rights

Copyright © 2026 Baye Ousmane BEYE. All rights reserved.

## Control problem

Each episode starts with **2 of 12** energy units at 06:00. Harvest arrives
before each decision. Excess energy spills. Sleeping costs 0 and scores 0,
tiny costs 1, full costs 3. Correct and incorrect classifications earn +1
and −1 respectively, multiplied by four on urgent events. Terminal energy
has no value. Units are synthetic. This model omits idle draw and battery aging.

An online policy sees only slot, available charge, priority and the noise
flag. It cannot inspect future harvest, features or labels. Built-in policies
include `greedy` (highest affordable cost), `frugal` (tiny) and `reserve`
(a hand-coded rule protecting three units for urgent requests).

## A ceiling for the score

`sunslot.oracle.hindsight` sees the entire day, including the true labels.
For every slot and battery level it maximizes immediate utility plus the best
achievable future score. Backtracking the choices costs 24 lookups after
the backward pass. This is an upper bound for evaluation only. An online
agent cannot tell whether a model will be right before it runs.

## Reinforcement learning

`sunslot.learning.Learner` replays each labeled day backwards. At every
observed (hour, priority, noise) it updates the action values for all 13
battery levels and all affordable actions. The next state uses the observed
next harvest, capped at 12. The update is

```text
Q(s,a) ← Q(s,a) + visits(s)^(-0.65) × [r + max Q(next,·) − Q(s,a)]
```

The terminal continuation is zero. This uses full feedback because the logs
contain both features and the label even if the simulator would have slept.
The scheduler cannot affect weather or demand. Cloud persistence is only
partially observable. A real device logging only chosen actions would need a
different training strategy. The frozen policy has 1,248 entries. Unvisited
states default to sleep and ties favor lower cost.

## Benchmark and replay

```sh
python -m sunslot benchmark
python -m sunslot replay out/bundle.json examples/day.csv > out/steps.csv
```

This writes a versioned model bundle, a demo day and `results.json` in
`out/`. Use `--train-days 100 --test-days 20` for a quick check.
The classifier uses 128 days (seeds 0–127). The policy sees 2,048 mixed
days from seed 10000. Testing starts at 200000 with 512 days per scenario.
Overcast halves each hourly harvest, rounded down. Night shift raises the
chance of urgent events after 18:00 from 22% to 65%.

The bootstrap resamples whole paired days 2,000 times, with the trained
model fixed. It measures test-day uncertainty only. Metrics other than
accuracy are daily averages. Accuracy runs each model on every event,
including the ones an online controller would skip.

## Embedded inference

```sh
python -m sunslot export-c out/bundle.json > out/sunslot.h
cc -std=c99 -Os -Iout examples/sensor.c -o out/sensor
out/sensor < examples/day.csv
```

The header needs only `stdint.h`. Its packed decision table takes 312 bytes,
excluding code and classifier constants. Read priority and signal quality
before dispatch. Acquire amplitude for either model, and spectrum only for
full. The host example reads both features from a trusted CSV to emulate a
sensor. The parity test compiles C99, checks every state and all 130,050
feature/noise combinations against Python. No hardware power measurements
are implied.

## Interactive replay

Open [docs/index.html](docs/index.html) locally in a browser. Use the
language switch for English. Change the initial charge, switch policy,
explore one of eight independent sample days per scenario or import a
numeric CSV like the example. Decisions can be exported for all five
strategies. The page processes files locally.

Rebuild the embedded data with `python -m sunslot.site`. Node.js 18+ and
a C99 compiler enable the parity tests. For the optional browser checks,
install Playwright for Python with Chromium and run `python checks/browser.py`.
