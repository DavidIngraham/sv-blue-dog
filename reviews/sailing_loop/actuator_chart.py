"""Draw the actuator comparison directly from the paired controller report."""

import argparse
from pathlib import Path
import json


def chart(report, block="ordinary"):
    """Return accessible SVG. Each row uses its own elapsed-time denominator."""
    g = report["groups"][block]
    bound = report["settings"]["combinedBusW"]
    rows = [
        ("combined", "All routes"),
        ("beat", "Upwind"),
        ("straight", "Straight"),
        ("rest", "From rest"),
        ("jibe", "Downwind"),
        ("crossing", "Crossing"),
        ("rough", "Rough water"),
    ]
    pilots = [
        ("predictive", "Predictive", "#435f78"),
        ("economy", "Energy-aware", "#007769"),
    ]
    count = g["predictive"]["combined"]["n"]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 425" role="img" aria-labelledby="title desc">',
        '<title id="title">Wing and rudder power by route</title>',
        f'<desc id="desc">Elapsed-time weighted bus watts across {count} matched navigation trials, including incomplete attempts.</desc>',
        '<rect width="820" height="425" fill="#fbfaf6" rx="10"/>',
        '<g font-family="system-ui, sans-serif" font-size="15" fill="#173249">',
        '<text x="24" y="32" font-size="21" font-weight="600">Average wing and rudder power</text>',
        f'<text x="24" y="56" fill="#435f78">{count} paired runs · 1.45 rad/s loaded shaft · no solar</text>',
    ]

    def x(w):
        if not 0 <= w <= 2.75:
            raise ValueError("Widen power axis")
        return 168 + w * 158

    for i, (_, label, color) in enumerate(pilots):
        parts.append(
            f'<text x="{638 + 101 * i}" y="94" text-anchor="middle" font-size="13" font-weight="600" fill="{color}">{label}</text>'
        )
    for n in [0, 0.5, 1, 1.5, 2, 2.5]:
        parts.extend(
            [
                f'<text x="{x(n)}" y="94" text-anchor="middle" font-size="13">{n} W</text>',
                f'<path d="M{x(n)} 102 V400" stroke="{"#b56128" if n == bound else "#ced7dc"}" stroke-dasharray="{"4 3" if n == bound else "none"}"/>',
            ]
        )
    for i, (key, label) in enumerate(rows):
        y = 124 + 42 * i
        parts.append(
            f'<text x="24" y="{y + 5}" font-weight="{600 if i == 0 else 400}">{label}</text>'
        )
        for j, (policy, _, color) in enumerate(pilots):
            value = g[policy][key]["drivesW"]
            parts.extend(
                [
                    f'<rect x="168" y="{y - 11 + 13 * j}" width="{value * 158:.2f}" height="10" fill="{color}" rx="2"/>',
                    f'<text x="{638 + 101 * j}" y="{y + 5}" text-anchor="middle" fill="{color}" font-weight="600">{value:.3f}</text>',
                ]
            )
    parts.append("</g></svg>")
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    args.report.with_suffix(".svg").write_text(
        chart(json.loads(args.report.read_text(encoding="utf-8"))), encoding="utf-8"
    )
