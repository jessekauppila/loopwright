"""Every tool through every move, while friction, the string's stretch and the arm's aim are varied.

    python string/compare.py            450 runs on ten cores; writes runs/<run id>.json and prints the table
"""
import datetime
import itertools
import json
import pathlib
from multiprocessing import Pool

from moves import MOVES, play

RUNS = pathlib.Path(__file__).resolve().parent.parent / "runs"
VARIANTS = {"jaws": ("jaws", 0.0), "jaws, lipped": ("jaws", 0.002), "fork": ("fork", 0.0), "fork, lipped": ("fork", 0.002), "retracting fork": ("retract", 0.0), "pusher fork": ("pusher", 0.0),
            "spreading pegs": ("spread", 0.0), "spreading pegs with collars": ("sleeves", 0.0)}
FRICTION = (0.15, 0.3, 0.5)
STRETCH = ("stiff", "stretchy")
AIM = ((0.0, 0.0), (0.005, -0.005), (-0.005, 0.005))        # metres the wall is off from where the arm thinks it is


def job(a):
    name, move, mu, stretch, shift = a
    tool, lip = VARIANTS[name]
    try:
        out = play(tool, move, mu=mu, stretch=stretch, wall_shift=shift, lip=lip)[0]
    except ValueError as e:
        out = {"tool": tool, "move": move, "mu": mu, "stretch": stretch, "wall_shift": shift, "lip": lip, "ok": False, "error": str(e)}
    return {"variant": name, **out}


def table(rows):
    """Successes out of all conditions, then out of each friction, and the numbers worth comparing."""
    lines = ["| Tool | Move | Worked | by friction " + " / ".join(map(str, FRICTION)) + " | Least clearance | Hardest joint while holding | Yank on letting go |", "| --- " * 7 + "|"]
    for name, move in itertools.product(VARIANTS, MOVES):
        r = [x for x in rows if x["variant"] == name and x["move"] == move]
        if not r:
            continue
        per = " / ".join(str(sum(x["ok"] for x in r if x["mu"] == mu)) for mu in FRICTION)
        clear = min((x["clearance_mm"] for x in r if "clearance_mm" in x), default=None)
        load = max((max(x["load"].values()) for x in r if "load" in x), default=None)
        yank = [x["yank"] for x in r if "yank" in x]
        lines.append(f"| {name} | {move} | {sum(x['ok'] for x in r)} of {len(r)} | {per} | {clear} mm | "
                     f"{f'{load:.0%} of stall' if load else ''} | {f'{min(yank):.1f} to {max(yank):.1f} N' if yank else ''} |")
    return "\n".join(lines)


if __name__ == "__main__":
    jobs = [j for j in itertools.product(VARIANTS, MOVES, FRICTION, STRETCH, AIM) if j[1] != "dropone" or VARIANTS[j[0]][0] == "sleeves"]
    with Pool(10) as pool:
        rows = pool.map(job, jobs, chunksize=2)
    run = f"string-compare-{datetime.datetime.now():%Y%m%d-%H%M%S}"
    RUNS.mkdir(exist_ok=True)
    (RUNS / f"{run}.json").write_text(json.dumps({"run": run, "rows": rows}, indent=1))
    print(table(rows))
    errors = {x["error"] for x in rows if "error" in x}
    print(f"\n{len(rows)} runs, {len([x for x in rows if 'error' in x])} could not be played", *sorted(errors)[:6], sep="\n  ")
    print(RUNS / f"{run}.json")
