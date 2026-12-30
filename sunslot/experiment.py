"""Fixed train/test partitions, paired comparisons and replay artifacts."""

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from random import Random
from statistics import mean

from .data import SCENARIOS, Day, sample, write_day
from .env import COST, Action, Step, frugal, greedy, reserve, simulate
from .learning import Learner, PolicyTable
from .models import Models, accuracy, fit
from .oracle import hindsight

# Distinct absolute seed ranges. Never train on a benchmark or demo day.
FIT = range(128)
TRAIN = 10_000
TEST = 200_000
DEMO = 400_000
LIMIT = 10_000
SCHEMA = "sunslot-v1"


@dataclass(frozen=True)
class Bundle:
    models: Models
    policy: PolicyTable

    def save(self, path: Path) -> None:
        payload = {"schema": SCHEMA, "models": asdict(self.models),
                   "policy": [int(a) for a in self.policy.decisions]}
        path.write_text(json.dumps(payload) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "Bundle":
        payload = json.loads(path.read_text(encoding="utf-8"))
        try:
            if payload["schema"] != SCHEMA:
                raise ValueError("unsupported schema")
            models = Models(**{k: tuple(v) for k, v in payload["models"].items()})
            for weights in (models.tiny, models.full):
                if len(weights) != 4 or any(type(w) is not int or abs(w) > 32767 for w in weights):
                    raise ValueError("invalid coefficient vector")
            if models.tiny[2:] != (0, 0):
                raise ValueError("tiny should only use amplitude")
            codes = payload["policy"]
            if not isinstance(codes, list) or not all(type(a) is int for a in codes):
                raise ValueError("expected integer actions")
            return cls(models, PolicyTable(tuple(map(Action, codes))))
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError("malformed model bundle") from exc


def learn(count: int) -> Bundle:
    if not 1 <= count <= LIMIT:
        raise ValueError(f"training day count must be in [1, {LIMIT}]")
    models = fit(e for i in FIT for e in sample(i))
    learner = Learner(models)
    for i in range(TRAIN, TRAIN + count):
        learner.replay(sample(i))
    return Bundle(models, learner.freeze())


def compare(day: Day, bundle: Bundle) -> dict[str, list[Step]]:
    policies = {"greedy": greedy, "frugal": frugal, "reserve": reserve, "q": bundle.policy}
    histories = {name: simulate(day, bundle.models, fn) for name, fn in policies.items()}
    histories["oracle"] = hindsight(day, bundle.models)
    return histories


def metrics(history: list[Step]) -> dict[str, int]:
    return {
        "score": sum(step.reward for step in history),
        "energy": sum(COST[s.action] for s in history),
        "served": sum(s.action != Action.SLEEP for s in history),
        "errors": sum(s.reward < 0 for s in history),
        "urgent_correct": sum(s.state.urgent and s.reward > 0 for s in history),
    }


def interval(differences: list[int], draws: int = 2000) -> dict[str, float]:
    """Percentile bootstrap of paired daily differences, conditional on one fit."""
    if len(differences) < 2 or draws < 100:
        raise ValueError("need two or more days and at least 100 bootstrap draws")
    rng = Random(851)
    n = len(differences)
    estimates = sorted(sum(rng.choices(differences, k=n)) / n for _ in range(draws))
    return {"delta": mean(differences), "low": estimates[int(0.025 * draws)],
            "high": estimates[int(0.975 * draws) - 1]}


def evaluate(bundle: Bundle, scenario: str, count: int) -> dict:
    if not 2 <= count <= LIMIT:
        raise ValueError(f"test day count must be in [2, {LIMIT}]")
    days = [sample(i, scenario) for i in range(TEST, TEST + count)]
    results = [{name: metrics(steps) for name, steps in compare(day, bundle).items()}
               for day in days]
    means = {
        name: {key: mean(row[name][key] for row in results) for key in values}
        for name, values in results[0].items()
    }
    paired = interval([row["q"]["score"] - row["reserve"]["score"] for row in results])
    return {"means": means, "q_minus_reserve": paired}


def benchmark(out: Path, train_days: int, test_days: int) -> dict:
    if not 2 <= test_days <= LIMIT:
        raise ValueError(f"test day count must be in [2, {LIMIT}]")
    bundle = learn(train_days)
    events = (e for i in range(TEST, TEST + test_days) for e in sample(i))
    report = {
        "schema": SCHEMA,
        "train_days": train_days,
        "test_days": test_days,
        "first_train_seed": TRAIN,
        "first_test_seed": TEST,
        "accuracy": accuracy(bundle.models, events),
        "scenarios": {k: evaluate(bundle, k, test_days) for k in SCENARIOS},
    }
    out.mkdir(exist_ok=True, parents=True)
    bundle.save(out / "bundle.json")
    write_day(out / "day.csv", sample(DEMO))
    (out / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
