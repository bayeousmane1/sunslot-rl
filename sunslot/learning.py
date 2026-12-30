"""Tabular Q-learning with counterfactual replay of labeled days."""

from dataclasses import dataclass
from typing import Iterable, Iterator

from .data import HOURS, Day, validate
from .env import CAPACITY, COST, Action, State, actions, rewards
from .models import Models

SIZE = HOURS * (CAPACITY + 1) * 4


def states() -> Iterator[State]:
    for hour in range(HOURS):
        for battery in range(CAPACITY + 1):
            for urgent in (0, 1):
                for noisy in (0, 1):
                    yield State(hour, battery, urgent, noisy)


@dataclass(frozen=True)
class PolicyTable:
    decisions: tuple[Action, ...]

    def __post_init__(self):
        if len(self.decisions) != SIZE:
            raise ValueError(f"expected {SIZE} decisions")
        for state, action in zip(states(), self.decisions):
            if not isinstance(action, Action) or action not in actions(state.battery):
                raise ValueError(f"infeasible decision for {state}")

    def __call__(self, state: State) -> Action:
        return self.decisions[state.index]


class Learner:
    """Full-information replay. No action affects the stream of future events.

    Each labeled event reveals all three immediate rewards. Consequently we
    can update every affordable action at every counterfactual battery level
    without importance weights or an exploration policy. Each TD target still
    uses just one sampled next observation. This does not apply to bandit logs.
    """

    def __init__(self, models: Models):
        self.models = models
        self.q = [[0.0] * len(Action) for _ in range(SIZE)]
        self.visits = [0] * SIZE

    def replay(self, day: Day) -> None:
        validate(day)
        future = [0.0] * (CAPACITY + 1)
        for event in reversed(day):
            values = []
            payoff = rewards(event, self.models)
            for battery in range(CAPACITY + 1):
                index = State(event.slot, battery, event.urgent, event.noisy).index
                self.visits[index] += 1
                alpha = self.visits[index] ** -0.65
                row = self.q[index]
                allowed = actions(battery)
                for action in allowed:
                    # future[b] already includes the next harvest. Gamma = 1.
                    target = payoff[action] + future[battery - COST[action]]
                    row[action] += alpha * (target - row[action])
                values.append(max(row[a] for a in allowed))
            future = [values[min(CAPACITY, b + event.harvest)] for b in range(CAPACITY + 1)]

    def freeze(self) -> PolicyTable:
        # max preserves the first action on ties. Unseen rows default to sleep.
        return PolicyTable(tuple(max(actions(s.battery), key=self.q[s.index].__getitem__)
                                 for s in states()))


def train(days: Iterable[Day], models: Models) -> PolicyTable:
    learner = Learner(models)
    for day in days:
        learner.replay(day)
    if not any(learner.visits):
        raise ValueError("need at least one training day")
    return learner.freeze()
