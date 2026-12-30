"""Fit two logistic classifiers, then freeze their integer decision boundaries."""

from dataclasses import dataclass
from math import exp
from typing import Iterable

from .data import Event

SCALE = 32
QUANT = 256


@dataclass(frozen=True)
class Models:
    # bias, amplitude, spectrum, interaction of amplitude and the noisy flag
    tiny: tuple[int, int, int, int]
    full: tuple[int, int, int, int]

    def predict(self, event: Event) -> tuple[int, int]:
        """Simulate both potential outcomes offline. At runtime run only one."""
        b, a, _, _ = self.tiny
        small = b * SCALE + a * event.amplitude
        b, a, s, interaction = self.full
        large = (b * SCALE + (a + interaction * event.noisy) * event.amplitude
                 + s * event.spectrum)
        return int(small >= 0), int(large >= 0)


def fit(events: Iterable[Event], epochs: int = 12) -> Models:
    """SGD on binary cross-entropy, with L2 regularization off the intercept.

    Both classifiers use the same event order and step schedule. Weight
    rounding is done once, after training. Features share a scale so we can
    fold the denominator into the bias at inference.
    """
    rows = list(events)
    if not rows or epochs < 1:
        raise ValueError("need a nonempty training set and positive epochs")
    if len({event.label for event in rows}) != 2:
        raise ValueError("both labels must be represented")

    def train(full: bool) -> tuple[int, int, int, int]:
        bias = amp = spec = cross = 0.0
        for epoch in range(epochs):
            rate = 0.06 / (1 + epoch)
            decay = 1 - rate * 0.002
            for event in rows:
                x = event.amplitude / SCALE
                y = event.spectrum / SCALE if full else 0.0
                z = x * event.noisy if full else 0.0
                logit = bias + amp * x + spec * y + cross * z
                probability = 1 / (1 + exp(-max(-40, min(40, logit))))
                step = rate * (event.label - probability)
                bias += step
                amp = amp * decay + step * x
                spec = spec * decay + step * y
                cross = cross * decay + step * z
        return (round(QUANT * bias), round(QUANT * amp),
                round(QUANT * spec), round(QUANT * cross))

    return Models(train(False), train(True))


def accuracy(models: Models, events: Iterable[Event]) -> dict[str, float]:
    hits = [0, 0]
    count = 0
    for event in events:
        count += 1
        for i, prediction in enumerate(models.predict(event)):
            hits[i] += prediction == event.label
    if not count:
        raise ValueError("no events to score")
    return {"tiny": hits[0] / count, "full": hits[1] / count}
