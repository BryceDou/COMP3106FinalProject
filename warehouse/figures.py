"""Produce two portable SVG figures directly from the saved CSV files."""

import csv
import math
from collections import Counter
from html import escape


WIDTH = 800
HEIGHT = 465
LEFT, RIGHT, TOP, BOTTOM = 85, 744, 110, 350
COLORS = ("#38465c", "#b25316", "#157366")
LEVELS = ("zero", "tight", "loose")


def txt(x, y, value, anchor="start", size=16, weight=400, color="#253549"):
    return (f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}">{escape(str(value))}</text>')


def segment(x1, y1, x2, y2, color="#ced7dd", thickness=1):
    return (f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{color}" stroke-width="{thickness}"/>')


def start(title, subtitle):
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
           f'viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{escape(title)}">',
           f"<title>{escape(title)}</title><desc>{escape(subtitle)}</desc>",
           '<rect width="100%" height="100%" fill="white"/>', '<g font-family="Arial, sans-serif">',
           txt(25, 40, title, size=26, weight=700), txt(25, 72, subtitle, size=16)]
    for p in (0, 25, 50, 75, 100):
        y = BOTTOM - (BOTTOM-TOP)*p/100
        svg.extend([segment(LEFT, y, RIGHT, y), txt(LEFT-12, y+5, f"{p}%", "end")])
    return svg


def finish(svg, path):
    path.write_text("\n".join([*svg, "</g></svg>"]) + "\n", encoding="utf-8")


def load(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def compliance(out):
    rows = load(out / "caps.csv")
    svg = start("Which planners return a route within the cap?",
                "Each bar includes every held-out map at that cap. Counts above the bars show compliant routes.")
    names = ("shortest", "soft", "hard")
    for i, level in enumerate(LEVELS):
        center = LEFT + (i+.5)*(RIGHT-LEFT)/3
        for j, method in enumerate(names):
            r = next(r for r in rows if r["cap_level"] == level and r["method"] == method)
            h = float(r["compliant_yield"]) * (BOTTOM-TOP)
            x = center + (j-1)*49
            svg.extend([f'<rect x="{x-19:.1f}" y="{BOTTOM-h:.1f}" width="38" height="{h:.1f}" '
                        f'fill="{COLORS[j]}"/>',
                        txt(x, BOTTOM-h-7, r["compliant"], "middle", size=15)])
        svg.append(txt(center, BOTTOM+27, level.capitalize(), "middle", weight=700))
    for j, label in enumerate(("Distance", "Soft penalty", "Hard cap")):
        x = 140 + j*185
        svg.extend([segment(x, 416, x+22, 416, COLORS[j], 6), txt(x+30, 421, label)])
    finish(svg, out / "compliance.svg")


def detour(out):
    pairs = load(out / "pairs.csv")
    svg = start("How many additional steps buy compliance?",
                "Curves show the share of feasible cases whose hard-cap detour is at most the horizontal value.")
    by_level = {level: [int(r["hard_extra_steps_vs_shortest"]) for r in pairs
                       if r["cap_level"] == level and r["status"] == "feasible"] for level in LEVELS}
    largest = max((max(v) for v in by_level.values() if v), default=0)
    tick = max(2, 2*math.ceil(largest/12))
    xmax = max(tick, tick * math.ceil(largest/tick))
    for x in range(0, xmax+1, tick):
        sx = LEFT + x*(RIGHT-LEFT)/xmax
        svg.extend([segment(sx, BOTTOM, sx, BOTTOM+5, "#7d8996"),
                    txt(sx, BOTTOM+25, x, "middle")])
    styles = ("", 'stroke-dasharray="8 5"', 'stroke-dasharray="2 4"')
    for j, level in enumerate(LEVELS):
        v = by_level[level]
        coords = [f"{LEFT},{BOTTOM}"]
        prev, total = BOTTOM, 0
        for steps, count in sorted(Counter(v).items()):
            total += count
            x = LEFT + steps*(RIGHT-LEFT)/xmax
            y = BOTTOM - (BOTTOM-TOP)*total/len(v)
            coords.extend([f"{x:.2f},{prev:.2f}", f"{x:.2f},{y:.2f}"])
            prev = y
        if v:
            coords.append(f"{RIGHT},{prev:.2f}")
            svg.append(f'<polyline points="{" ".join(coords)}" fill="none" stroke="{COLORS[j]}" '
                       f'stroke-width="3" {styles[j]}/>')
        x = 100+j*221
        svg.extend([segment(x, 431, x+24, 431, COLORS[j], 4),
                    txt(x+32, 436, f"{level.capitalize()} (n = {len(v)})")])
    svg.append(txt((LEFT+RIGHT)/2, 402, "Additional steps over a shortest-distance route", "middle"))
    finish(svg, out / "detour.svg")


def render(out):
    compliance(out)
    detour(out)
    print(f"Wrote {out / 'compliance.svg'} and {out / 'detour.svg'}")
