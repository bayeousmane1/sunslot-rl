"""Render the published comparison directly from the two result files."""

import csv
import json
from pathlib import Path

from sunslot.data import SCENARIOS

LABELS = {"mixed": "Mixed sun", "overcast": "Overcast", "night-shift": "Night shift"}


def chart(report: dict, fits: list[dict[str, str]]) -> str:
    """Reference deltas with conditional intervals, plus the four other fits."""
    if len(fits) != len(SCENARIOS) * 5:
        raise ValueError("expected five fits per scenario")

    def x(score):
        if not 0 <= score <= 6:
            raise ValueError("adjust the published chart scale before rendering")
        return 183 + score * 96

    elements = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 360" role="img" '
        'aria-labelledby="title description" font-family="DejaVu Sans, sans-serif">',
        '<title id="title">Daily utility gain over the reserve rule</title>',
        '<desc id="description">Gold dots show the reference model. Lines show paired '
        '95% bootstrap intervals. Four further fits per scenario appear below in teal.</desc>',
        '<rect width="920" height="360" rx="18" fill="#12233b"/>',
    ]

    def label(left, top, value, size=16, fill="#ecf1f8", weight=400, anchor="start"):
        elements.append(f'<text x="{left}" y="{top}" font-size="{size}" fill="{fill}" '
                        f'font-weight="{weight}" text-anchor="{anchor}">{value}</text>')

    gold, teal, muted = "#ffb644", "#5de1c5", "#bfd0e4"
    label(32, 43, "Q-learning vs. reserve", 25, weight=700)
    label(888, 42, f'{report["test_days"]} simulated days per scenario', 16, muted, anchor="end")
    label(32, 77, "Mean gain in utility points per day", 17, muted)
    for tick in range(7):
        pos = x(tick)
        elements.append(f'<path d="M{pos} 110v181" stroke="{"#8ca3bc" if not tick else "#324660"}"/>')
        label(pos, 100, str(tick), 14, muted, anchor="middle")
    for row, name in enumerate(SCENARIOS):
        ref = report["scenarios"][name]["q_minus_reserve"]
        runs = [r for r in fits if r["scenario"] == name]
        if len(runs) != 5 or len({r["train_first"] for r in runs}) != 5:
            raise ValueError(f"incomplete refits for {name}")
        if (int(runs[0]["train_first"]) != report["first_train_seed"] or
                float(runs[0]["gain"]) != ref["delta"]):
            raise ValueError(f"mismatched reference for {name}")
        y = 131 + row * 66
        label(32, y + 7, LABELS[name], 18, weight=700)
        label(888, y + 7, f'{ref["delta"]:+.2f}', 22, gold, 700, "end")
        left, right = x(ref["low"]), x(ref["high"])
        elements.append(f'<path stroke="{gold}" stroke-width="3" d="M{left} {y}H{right}'
                        f'M{left} {y-6}v12M{right} {y-6}v12"/>')
        elements.append(f'<circle cx="{x(ref["delta"])}" cy="{y}" r="6" fill="{gold}"/>')
        for idx, run in enumerate(runs[1:]):
            # Different heights keep nearly identical results visible.
            elements.append(f'<circle cx="{x(float(run["gain"]))}" cy="{y + 13 + 4*idx}" '
                            f'r="4" fill="{teal}" stroke="#12233b"/>')
    elements.append(f'<path d="M33 326h34" stroke="{gold}" stroke-width="3"/>')
    elements.append(f'<circle cx="50" cy="326" r="6" fill="{gold}"/>')
    label(81, 332, "Reference fit with 95% paired interval", 16, muted)
    elements.append(f'<circle cx="505" cy="326" r="5" fill="{teal}"/>')
    label(521, 332, "Four additional fits on separate data", 16, muted)
    return "\n".join([*elements, "</svg>"])


def main():
    report = json.loads(Path("results/benchmark.json").read_text(encoding="utf-8"))
    with Path("results/stability.csv").open(newline="", encoding="utf-8") as data:
        print(chart(report, list(csv.DictReader(data))))


if __name__ == "__main__":
    main()
