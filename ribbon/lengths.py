"""How long a stick and how long a ribbon? A grid of both, on paper, for five patterns.

    python ribbon/lengths.py                 the whole grid, then recordings of the best, then the page
    python ribbon/lengths.py sphere          only these patterns
    python ribbon/studies.py --show          open the page

Every pattern is drawn with each stick, with the arm on a table and hung, at a
speed the servos should be able to keep up: 90% of the fastest they allow, or
less if that would take any servo's average torque over the maker's rated load.
The speed does not depend on the ribbon, whose pull on the stick is left out.

Nothing here was measured. Sticks are taken as rigid, which is least true of
the longest. Results go to runs/lengths.json.
"""
import wild  # first: it holds each process to one thread

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import arm
import jaw
import studies
from physics import gap_mm, simulate

STICKS = (0.3, 0.45, 0.6, 0.8, 1.0)
RIBBONS = (0.5, 1.0, 1.5, 2.0, 3.0)
HOLDS = 0.15      # metres: ribbon closer than this to the tip's path, on average, is called holding the shape (a guess)


def circle(stick):
    t = np.linspace(0, 2 * np.pi, 721)
    size, q = wild.solve(np.column_stack([np.cos(t), np.sin(t)]) / 2, stick, round(1.2 * stick, 2))
    return np.vstack([q[:-1]] * 4 + [q[-1:]]), f"{size * 100:.0f} cm circle"


def trefoil(stick):
    size, q = wild.solve(wild.kolam(n=1201, laps=1, loop=1.6, dots=3)[0], stick, round(0.7 * stick, 2))
    return np.vstack([q[:-1]] * 3 + [q[-1:]]), f"{size * 100:.0f} cm, three loops"


def eight(stick):
    for size in (150, 120, 90):
        q = jaw.motion("sideways", stick, size, per_loop=720)
        if wild.inside(q):
            return np.vstack([q[:-1]] * 4 + [q[-1:]]), f"{size} cm figure-eight"
    raise ValueError("the joints cannot draw a figure-eight of 90 cm or more")


def sphere(stick):
    size = wild.largest_ball(stick)
    return wild.wound(stick, size, turns=6), f"{size} cm figure-eight, wound round"


def flower(stick):
    size = wild.largest_ball(stick)
    q = wild.petals(stick, size)
    if not wild.inside(q):
        raise ValueError("the petals leave the joints' travel")
    return q, f"{size} cm, six petals a sweep"


SHAPES = {"eight": ("Figure-eight", eight), "sphere": ("Painting a sphere", sphere),
          "circle": ("Circle", circle), "flower": ("Six-petal flower", flower), "trefoil": ("Kolam, three large loops", trefoil)}


def motion(shape, stick, hung):
    """The pattern's run and the speed to draw it at. Returns (run, peak, what was drawn, the figures for speed)."""
    studies.setup(stick, hung)
    q, drew = SHAPES[shape][1](stick)
    run = wild.Run(q, np.ones(len(q)), stick, samples=9000)
    top, joint = run.fastest()
    if top < 0.1:
        raise ValueError(f"the {joint} servo cannot drive it")
    peak = round(run.lasting(wild.MARGIN * top), 2)
    if peak < 0.1:
        raise ValueError("the servos would overheat just holding it")
    load = run.load(peak)
    return run, peak, drew, {"fastest_m_s": round(top, 2), "runs_out": joint, "speed_m_s": peak, "held_back_by_heat": peak < 0.98 * wild.MARGIN * top,
                             "load": round(float(load.max()), 2), "hottest": jaw.NAMES[int(load.argmax())]}


def ribbon(run, peak, length):
    """What the ribbon does at that speed."""
    t, angles, _, _, _, s = run.at(peak, 60)
    tips = np.array([jaw.tip(a, run.stick) for a in angles])
    links = max(60, round(length / 0.025))
    cloth, trail = simulate(tips, 60, length, links=links, down=arm.A.down), studies.memory(tips, length, links)
    on = run.steady(peak, t) & (s > min(length, run.length / 2))
    gap = gap_mm(cloth, trail)[on] / 10
    along = np.linalg.norm(cloth[on] - trail[on], axis=-1).mean(axis=0)     # by distance down the ribbon
    over = np.flatnonzero(along > HOLDS)
    held = length * (over[0] / links if len(over) else 1.0)
    # Depth below the arm's mounting, the way things fall: what it needs under (table) or below (hung) it.
    depth = (cloth[run.steady(peak, t)] @ arm.A.down).max()
    return {"ribbon_m": length, "apart": round(float(gap.mean() / length), 1), "apart_cm": round(float(gap.mean()), 1), "held_m": round(held, 2),
            "reaches_down_m": round(float(depth), 2), "through_arm": round(float(wild.through_arm(cloth, angles)[on].mean() * 100))}


def row(job):
    shape, stick, hung = job
    out = {"shape": shape, "stick_m": stick, "hung": hung}
    try:
        run, peak, out["drew"], speed = motion(shape, stick, hung)
    except ValueError as stop:
        return out | {"failed": str(stop), "ribbons": []}
    return out | speed | {"ribbons": [ribbon(run, peak, r) for r in RIBBONS]}


def clear(r, hung):
    """Whether the ribbon keeps off the arm and, on a table, off the table."""
    return r["through_arm"] <= 5 and (hung or r["reaches_down_m"] <= -0.02)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("names", nargs="*", help=f"which patterns (default: all of {', '.join(SHAPES)})")
    names = ap.parse_args().names or list(SHAPES)
    unknown = [n for n in names if n not in SHAPES]
    if unknown:
        sys.exit(f"no pattern called {', '.join(unknown)}; there are {', '.join(SHAPES)}")
    kept = studies.RUNS / "lengths.json"
    old = [r for r in json.loads(kept.read_text()) if r["shape"] not in names] if kept.exists() else []
    rows = []
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
        for r in pool.map(row, [(n, s, h) for n in names for h in (False, True) for s in STICKS]):
            rows.append(r)
            head = f"{r['shape']:<8}{r['stick_m'] * 100:>4g} cm {'hung ' if r['hung'] else 'table'} "
            if "failed" in r:
                print(head + r["failed"], flush=True)
                continue
            print(head + f"{r['drew']:<34}{r['speed_m_s']:>5.2f} of {r['fastest_m_s']:.2f} m/s, load {r['load'] * 100:.0f}% {r['hottest']}  | "
                  + "  ".join(f"{b['ribbon_m']:g}m {b['apart']:.0f}% held {b['held_m']:.2f} down {b['reaches_down_m']:.2f} arm {b['through_arm']}%" for b in r["ribbons"]), flush=True)
    rows += old
    kept.write_text(json.dumps(rows, indent=1))
    print(f"wrote {kept}")


if __name__ == "__main__":
    main()
