"""Scores a plan for the two-arm take. Whoever writes the plan, a person, a search or a model, is judged the same way.

    python string/plan.py                       scores our own plan
    python string/plan.py plans.json            scores every plan in a file: one plan, or {"plans": [...]}
    python string/plan.py --example             prints our plan as JSON, to copy from

A plan is JSON:
    {"keys": [["above", y, z, pitch, half_gap], ["into", ...], ["pinch", ...], ["out", ...], ["down", ...], ["under", ...],
              ["up", ...], ["open", ...]],
     "snug": 1.0, "speed": 0.05, "place": [0.42, -0.08, 0.10]}

keys: where the point 18 mm behind the near arm's peg tips goes, in metres from the middle of the cradle (y away from the
near arm, z up), the pegs' pitch in degrees (up is positive) and half the gap between them. The far arm mirrors it.
snug: newtons to pull before the person lets go. speed: m/s to back away after. place: the near arm's base, as in roll.py.
"""
import json
import sys
from multiprocessing import Pool

import numpy as np

import roll
from cradle import ease

SECONDS = {"above": 0.0, "into": 0.8, "pinch": 0.5, "out": 1.2, "down": 1.0, "under": 1.0, "up": 1.2, "open": 1.0}
OURS = {"keys": [[k[0], *k[2:]] for k in roll.MOVE], "snug": 1.0, "speed": 0.05, "place": list(roll.PLACE)}
AIM = 0.002                         # the aim error left over in each direction: what a camera is hoped to manage
ROOM = np.radians(2)                # stay this far from every joint's limit


def conditions(n, seed, aim=AIM):
    """n tries: friction from 0.2 to 0.5, and the cradle off by up to aim in x, y and z."""
    r = np.random.default_rng(seed)
    return [dict(mu=round(float(m), 3), off=tuple(float(v) for v in o)) for m, o in zip(r.uniform(0.2, 0.5, n), r.uniform(-aim, aim, (n, 3)))]


def move(plan):
    if [k[0] for k in plan["keys"]] != list(SECONDS) or any(len(k) != 5 for k in plan["keys"]):
        raise ValueError(f"keys must be {', '.join(SECONDS)}, in that order, each with four numbers")
    return [(k[0], SECONDS[k[0]], *map(float, k[1:])) for k in plan["keys"]]


def reachable(plan):
    """None if an arm can play the plan with room to spare, or what is wrong with it."""
    try:
        path = [np.array(k[2:]) for k in move(plan)]
        if min(p[3] for p in path) < 0.0052 or max(p[3] for p in path) > 0.0425:
            return "half the gap must be 0.0052 to 0.0425"
        arm, last = roll.Reach(tuple(plan["place"])), None
        for a, b in zip(path[:1] + path, path):
            for u in np.linspace(0, 1, 6)[1:]:
                p = a + (b - a) * ease(u)
                q = arm.solve(*p[:3])
                if min((q - arm.lo).min(), (arm.hi - q).min()) < ROOM:
                    return f"a joint is at its limit near y {p[0]:.3f}, z {p[1]:.3f}, pitch {p[2]:.0f}"
                if last is not None and np.abs(q - last).max() > 0.9:
                    return f"the arm would have to jump near y {p[0]:.3f}, z {p[1]:.3f}"
                last = q
    except (ValueError, KeyError) as e:
        return str(e)


def attempt(a):
    plan, how = a
    try:
        return roll.play(move=move(plan), place=tuple(plan["place"]), snug=plan["snug"], speed=plan["speed"], **how)[0]
    except ValueError as e:
        return {**how, "figure": "not played", "ok": False, "strands": {}, "error": str(e)}


def score(pool, plan, n=24, seed=1000):
    """A plan counts as working only if it makes the figure and no arm touches a hand or the other arm."""
    wrong = reachable(plan)
    if wrong:
        return {"worked": 0, "of": n, "problem": wrong}
    rows = pool.map(attempt, [(plan, t) for t in conditions(n, seed)], chunksize=1)
    ends = [r["figure"] for r in rows]
    return {"worked": sum(r["ok"] and r["closest_mm"] > 0 for r in rows), "of": n, "ends": {e: ends.count(e) for e in sorted(set(ends))},
            "strands caught at the pinch": [r["strands"].get("out") for r in rows], "nearest_mm": min(r.get("closest_mm", -99) for r in rows),
            "peak_load": max(r.get("peak_load", 0) for r in rows)}


if __name__ == "__main__":
    if "--example" in sys.argv:
        print(json.dumps(OURS, indent=1))
        sys.exit()
    data = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else OURS
    with Pool(11) as pool:
        for i, p in enumerate(data["plans"] if "plans" in data else [data]):
            print(json.dumps({"plan": i, **score(pool, p)}))
