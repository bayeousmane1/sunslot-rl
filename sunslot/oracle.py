"""Noncausal reference. This planner sees future labels and harvest."""

from .data import Day, validate
from .env import CAPACITY, COST, START, Action, Step, actions, rewards, simulate
from .models import Models


def hindsight(day: Day, models: Models, start: int = START) -> list[Step]:
    """Solve the finite-horizon problem exactly by backward induction.

    Rows are indexed by *post-harvest* energy. Each successor adds the
    following slot's harvest, so the first harvest is only applied in replay.
    """
    validate(day)
    choices: list[list[Action]] = [[] for _ in day]
    future = [0] * (CAPACITY + 1)
    for i in reversed(range(len(day))):
        score = rewards(day[i], models)
        incoming = day[i + 1].harvest if i + 1 < len(day) else 0
        values = []
        for energy in range(CAPACITY + 1):
            # Ties go to the cheaper action, then to sleep.
            options = ((score[a] + future[min(CAPACITY, energy - COST[a] + incoming)], a)
                       for a in actions(energy))
            value, action = max(options, key=lambda pair: pair[0])
            choices[i].append(action)
            values.append(value)
        future = values
    return simulate(day, models, lambda s: choices[s.slot][s.battery], start)
