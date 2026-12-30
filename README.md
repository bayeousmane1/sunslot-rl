# SunSlot RL

[![CI](https://github.com/bayeousmane1/sunslot-rl/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/bayeousmane1/sunslot-rl/actions/workflows/ci.yml)
[**Démo en français**](https://bayeousmane1.github.io/sunslot-rl/) ·
[**Interactive lab in English**](https://bayeousmane1.github.io/sunslot-rl/?lang=en) ·
[Example CSV](examples/day.csv) · [Q&A](https://github.com/bayeousmane1/sunslot-rl/discussions/categories/q-a)

**Should a solar sensor spend its last three units of energy on a noisy
reading, or save them for an urgent event after sunset?** SunSlot trains two
classifiers and a Q-learning scheduler, then packs the scheduler into a
312-byte lookup table for C99.

Dans la démo, choisis une journée, règle la charge initiale et compare les
décisions heure par heure. Tu peux aussi importer tes données au format CSV.
Le calcul se fait dans ton navigateur.

## What changes when the sun goes down?

[![Mean daily score gains of 2.40 points in mixed sun, 0.45 in overcast conditions and 5.07 on the night shift.](results/gains.svg)](https://bayeousmane1.github.io/sunslot-rl/?lang=en)

A correct prediction earns one point and a mistake costs one. Urgent
events count four times. Each column below is a mean daily score over the
same 512 simulated days within a scenario. The oracle can see the future.

| Scenario | Greedy | Frugal | Reserve | Q-learning | Oracle | Gain over reserve, 95% interval |
|---|---:|---:|---:|---:|---:|---:|
| Mixed sun | 14.87 | 18.06 | 21.61 | **24.01** | 32.52 | +2.40 [2.09, 2.73] |
| Overcast | 8.20 | 9.54 | 14.41 | **14.86** | 22.64 | +0.45 [0.09, 0.82] |
| Night shift | 15.39 | 24.02 | 25.57 | **30.65** | 45.27 | +5.07 [4.60, 5.55] |

The largest gain occurs when more urgent readings arrive after sunset.
In mixed sun the agent uses **22.23** energy units per day versus **19.90**
for reserve. Under overcast skies it serves more requests (8.90 vs 7.59)
but correctly classifies fewer urgent ones (3.13 vs 3.48). A higher score
can hide that trade-off. This experiment uses synthetic data throughout.

[Full metrics](results/benchmark.json) · [Five training runs](results/stability.csv) ·
[Reproduce the comparison](#reproducibility)

## Quick start

Run from the repository root with Python 3.10 or later. The Python benchmark
uses only the standard library.

```sh
python -m unittest discover -v
python -m sunslot benchmark
python -m sunslot replay out/bundle.json examples/day.csv > out/steps.csv
```

Open `out/steps.csv` to see the action, remaining charge and reward for every
hour and policy. For a shorter run use `python -m sunslot benchmark --train-days 100 --test-days 20`.

### Replay the published model without training

The [JSON bundle](docs/bundle.json), [C99 header](docs/sunslot.h) and
[first mixed-sun trace](docs/day.csv) all come from the same reference fit
and demo run. The browser lab offers these files under **Reference files**.
Its replay controls and local CSV imports leave the downloads unchanged.

```sh
python -m sunslot replay docs/bundle.json docs/day.csv
mkdir -p out
cc -std=c99 -Os -Idocs examples/sensor.c -o out/sensor
out/sensor < docs/day.csv
```

With the default battery, the Q-learning policy scores 26 on this one
day. The C example emits the action, prediction and remaining charge.
The action codes are 0 for sleep, 1 for tiny and 2 for full. A prediction
of −1 means the device abstained.

## Data format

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

## Reproducibility

The default benchmark writes a versioned model bundle, a demo day and
`results.json` in `out/`. The classifier uses 128 days (seeds 0–127). The policy sees 2,048 mixed
days from seed 10000. Testing starts at 200000 with 512 days per scenario.
Overcast halves each hourly harvest, rounded down. Night shift raises the
chance of urgent events after 18:00 from 22% to 65%.

The bootstrap resamples whole paired days 2,000 times, with the trained
model fixed. It measures test-day uncertainty only. Metrics other than
accuracy are daily averages. Accuracy runs each model on every event,
including the ones an online controller would skip. On these events the
tiny model reaches 77.43% accuracy and the full model reaches 95.89%.

The four teal dots in each row show additional fits on disjoint training
sets. Each run retrains both classifiers and the scheduler, then reuses
the same test days. The spread across these five fits is a sensitivity
check. The intervals in the table apply only to the reference fit.

To verify every published number and regenerate the plot, run the default
benchmark first, then use these commands from the repository root.

```sh
cmp out/results.json results/benchmark.json
python -m checks.stability > out/stability.csv
cmp out/stability.csv results/stability.csv
python -m checks.report > out/gains.svg
cmp out/gains.svg results/gains.svg
```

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

Try the [live lab](https://bayeousmane1.github.io/sunslot-rl/) or open
`docs/index.html` locally in a browser. Use the
language switch for English. Change the initial charge, switch policy,
explore one of eight independent sample days per scenario or import a
numeric CSV like the example. Decisions can be exported for all five
strategies. The page processes files locally.

Run `python -m sunslot.site` after changing the data, scripts, stylesheet
or icon. This rebuilds the reference files and adds a content version to
local asset URLs so a new page loads matching scripts. Node.js 18+ and
a C99 compiler enable the parity tests. For the optional browser checks,
install Playwright for Python with Chromium and run `python checks/browser.py`.

## Rights

Copyright © 2026 Baye Ousmane BEYE. All rights reserved.
