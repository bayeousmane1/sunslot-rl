"""A reproducible, synthetic day of sensor events, starting at 06:00."""

import csv
from dataclasses import astuple, dataclass, fields
from pathlib import Path
from random import Random

HOURS = 24
SUN = (0, 1, 2, 3, 4, 4, 5, 4, 4, 3, 2, 1) + (0,) * 12
SCENARIOS = ("mixed", "overcast", "night-shift")


@dataclass(frozen=True, slots=True)
class Event:
    """Only slot, harvest, urgent and noisy are visible to the scheduler."""

    slot: int
    harvest: int
    urgent: int
    noisy: int
    amplitude: int
    spectrum: int
    label: int

    def __post_init__(self):
        if any(type(x) is not int for x in (
            self.slot, self.harvest, self.urgent, self.noisy,
            self.amplitude, self.spectrum, self.label,
        )):
            raise ValueError("all fields must be integers")
        if not (0 <= self.slot < HOURS and 0 <= self.harvest <= 255):
            raise ValueError("invalid slot or harvest")
        if any(x not in (0, 1) for x in (self.urgent, self.noisy, self.label)):
            raise ValueError("urgent, noisy and label must be binary")
        if not (-127 <= self.amplitude <= 127 and -127 <= self.spectrum <= 127):
            raise ValueError("signed sensor reading out of range")


Day = tuple[Event, ...]
HEADER = tuple(field.name for field in fields(Event))


def validate(day: Day) -> None:
    if len(day) != HOURS or any(event.slot != i for i, event in enumerate(day)):
        raise ValueError("expected one complete day with slots 0 through 23 in order")


def sample(seed: int, scenario: str = "mixed") -> Day:
    """Use separate random streams to isolate weather and urgency shifts."""
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario: {scenario}")
    weather = Random(f"weather/{seed}")
    signal = Random(f"signal/{seed}")
    priority = Random(f"priority/{seed}")
    cloudy = weather.random() < 0.3
    rows = []
    for slot, peak in enumerate(SUN):
        # Cloud cover persists. A cloudy hour transmits only a third of the peak.
        cloudy = weather.random() < (0.72 if cloudy else 0.17)
        harvest = peak // 3 if cloudy else peak
        if scenario == "overcast":
            harvest //= 2
        urgent = int(priority.random() < (0.65 if scenario == "night-shift" and slot >= 12 else 0.22))
        noisy = int(signal.random() < 0.42)
        label = int(signal.random() < 0.5)
        sign = 2 * label - 1
        # The cheap channel sometimes loses contrast. The second feature
        # represents an additional acquisition and spectral analysis cost.
        def reading(gain: int) -> int:
            return max(-127, min(127, round(signal.gauss(sign * gain, 24))))

        rows.append(Event(slot, harvest, urgent, noisy,
                          reading(4 if noisy else 32), reading(36), label))
    return tuple(rows)


def write_day(path: Path, day: Day) -> None:
    validate(day)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(HEADER)
        writer.writerows(map(astuple, day))


def read_day(path: Path) -> Day:
    """Fail closed on partial, reordered or malformed traces."""
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.reader(stream, strict=True)
        try:
            if tuple(next(reader, [])) != HEADER:
                raise ValueError(f"expected CSV header {','.join(HEADER)}")
            rows = []
            for row in reader:
                if len(row) != len(HEADER) or len(rows) >= HOURS:
                    raise ValueError("unexpected row or column count")
                rows.append(Event(*map(int, row)))
        except (ValueError, csv.Error) as exc:
            raise ValueError(f"{path}:{reader.line_num}: {exc}") from exc
    day = tuple(rows)
    validate(day)
    return day
