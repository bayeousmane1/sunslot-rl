"""One-day finite-horizon control with hard energy constraints."""

from dataclasses import dataclass
from enum import IntEnum
from typing import Callable, NamedTuple

from .data import Day, Event, validate
from .models import Models


class Action(IntEnum):
    SLEEP = 0
    TINY = 1
    FULL = 2


COST = (0, 1, 3)
CAPACITY = 12
START = 2


class State(NamedTuple):
    slot: int
    battery: int  # after harvest, before inference
    urgent: int
    noisy: int

    @property
    def index(self) -> int:
        return ((self.slot * (CAPACITY + 1) + self.battery) * 2 + self.urgent) * 2 + self.noisy


Policy = Callable[[State], Action]


@dataclass(frozen=True, slots=True)
class Step:
    state: State
    action: Action
    reward: int
    spill: int

    @property
    def remaining(self) -> int:
        return self.state.battery - COST[self.action]


def actions(battery: int) -> tuple[Action, ...]:
    if battery >= COST[Action.FULL]:
        return (Action.SLEEP, Action.TINY, Action.FULL)
    if battery >= COST[Action.TINY]:
        return (Action.SLEEP, Action.TINY)
    return (Action.SLEEP,)


def rewards(event: Event, models: Models) -> tuple[int, int, int]:
    """Counterfactual utility from logged signals, unavailable to the policy."""
    tiny, full = models.predict(event)
    weight = 4 if event.urgent else 1
    return (0, weight if tiny == event.label else -weight,
            weight if full == event.label else -weight)


def simulate(day: Day, models: Models, policy: Policy, start: int = START) -> list[Step]:
    """Run a causal policy from 06:00 to 05:59, with no energy borrowing."""
    validate(day)
    if type(start) is not int or not 0 <= start <= CAPACITY:
        raise ValueError("invalid initial battery")
    battery = start
    history = []
    for event in day:
        supply = battery + event.harvest
        battery = min(CAPACITY, supply)
        state = State(event.slot, battery, event.urgent, event.noisy)
        action = policy(state)
        if not isinstance(action, Action) or action not in actions(battery):
            raise ValueError(f"invalid decision {action!r} in {state}")
        step = Step(state, action, rewards(event, models)[action], supply - battery)
        history.append(step)
        battery = step.remaining
    return history


def greedy(state: State) -> Action:
    """Always use the most expensive affordable model."""
    return actions(state.battery)[-1]


def frugal(state: State) -> Action:
    """Keep processing until the battery runs out."""
    return Action.TINY if state.battery else Action.SLEEP


def reserve(state: State) -> Action:
    """Spend on difficult urgent events and protect a reserve for the night."""
    if state.urgent:
        return greedy(state) if state.noisy else frugal(state)
    if state.battery <= 3:
        return Action.SLEEP
    if state.noisy:
        return Action.FULL if state.battery >= 9 else Action.SLEEP
    return Action.TINY
