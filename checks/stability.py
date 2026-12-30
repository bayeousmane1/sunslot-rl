"""Refit the whole pipeline five times and evaluate on identical held-out days."""

from csv import writer
from statistics import mean
import sys

from sunslot.data import SCENARIOS, sample
from sunslot.env import reserve, simulate
from sunslot.experiment import FIT, TEST, TRAIN
from sunslot.learning import train
from sunslot.models import fit


def main():
    output = writer(sys.stdout, lineterminator="\n")
    output.writerow(["fit_first", "train_first", "scenario", "q_mean", "reserve_mean", "gain"])
    for run in range(5):
        fit_start = run * len(FIT)
        start = TRAIN + run * 2048
        models = fit(e for i in range(fit_start, fit_start + len(FIT)) for e in sample(i))
        policy = train((sample(i) for i in range(start, start + 2048)), models)
        for scenario in SCENARIOS:
            q, base = [], []
            for i in range(TEST, TEST + 512):
                day = sample(i, scenario)
                q.append(sum(s.reward for s in simulate(day, models, policy)))
                base.append(sum(s.reward for s in simulate(day, models, reserve)))
            output.writerow([fit_start, start, scenario, mean(q), mean(base), mean(q) - mean(base)])


if __name__ == "__main__":
    main()
