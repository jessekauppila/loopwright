"""Small, quick shakes that leave folds in the ribbon, after clips of people doing it.

    python ribbon/shake.py                 work out every move and set-up, and add them to the local page
    python ribbon/shake.py zigzag          only these
    python ribbon/studies.py --show        open the page

Four moves, from docs/ribbon-movement-sources.md:
- zigzag: the tip goes side to side and the ribbon hangs below it in folds.
- heavy: the same, with a ribbon as heavy as canvas, since a fly line is far
  heavier for the air it meets than a ribbon is.
- corkscrew: the tip goes round a small circle, so the folds wind round.
- snake: the tip goes up and down while the base sweeps it along, so the
  folds trail behind.

Each is tried at a grid of widths and rates. A fold is counted where the
ribbon turns back on itself by a quarter of the shake's width, and by 2 cm at
least; for the snake, measured from the straight line between the ribbon's ends. The widest shake that holds three folds is shown.

Results go to runs/shake.json, which studies.py reads when it writes the page,
and stills to runs/shake-<move>.png. Nothing here was measured: the ribbon is
physics.py's guess, and the servos are taken to follow any motion they have
the speed and torque for. Real ones lag and have play in their gears, which
matters more for a small quick shake than for a large swing.
"""
import os

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_k, "1")   # each set-up gets a process of its own

import argparse
import itertools
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import arm
import collide
import colours as colour
import jaw
import studies
import wild
from physics import simulate

FPS, FINE = 60, 240                       # samples a second: for the ribbon and recording, and for the joints
WANTED = 3                                # folds to hold
WAIT, RAMP, LASTS, HOLD = 0.3, 1.0, 5.0, 0.7   # seconds: still, growing to full width, shaking, still
WIDTHS = (0.05, 0.10, 0.15, 0.20, 0.30)   # metres, side to side
RATES = (2, 3, 4, 5)                      # times a second
SPEEDS = (1.0, 1.5, 2.0)                  # how fast the snake is swept along, metres a second
SWEEP = np.radians(100)                   # the base turns this far each way for the snake
JUDGE = 0.25                              # seconds of steady shaking needed before a run is judged
LIGHT, HEAVY = 80.0, 300.0                # g a square metre: the model's usual ribbon, and one about as heavy as canvas
# Poses with the stick's tip well out from the arm, so the ribbon falls clear of it, and the arm bent enough to shake
# in any direction: lift, elbow, wrist (degrees), and which of jaw.rolls() to use. Found by trying a 20 degree grid for
# the one that works the servos least on a 10 cm shake, 3 times a second, in the worst of three directions.
# The elbow here is as jaw.pose takes it, 90 degrees more than the joint's own angle.
POSES = {(0.3, False): (-20, 20, 60, 0), (0.6, False): (-40, 20, 80, 0),
         (0.3, True): (-60, 80, 80, 0), (0.6, True): (-60, 80, 80, 0)}
FREE = [0, 1, 2, 3, 5]                    # the joints that may move: all but the wrist's roll


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def folds(across, least):
    """How many times a line turns back on itself by `least` or more, going along it."""
    n, way, hi, lo = 0, 0, across[0], across[0]
    for v in across[1:]:
        hi, lo = max(hi, v), min(lo, v)
        if way >= 0 and hi - v >= least:
            n, way, lo = n + (way > 0), -1, v
        elif way <= 0 and v - lo >= least:
            n, way, hi = n + (way < 0), 1, v
    return n


def off_slope(height):
    """Each ribbon's height measured from the straight line between its two ends, so waves on a drooping ribbon count."""
    along = np.linspace(0, 1, height.shape[-1])
    return height - height[..., :1] * (1 - along) - height[..., -1:] * along


def stance(stick, hung):
    lift, elbow, wrist, roll = POSES[(stick, hung)]
    return jaw.pose(*np.radians([lift, elbow, wrist]), roll=jaw.rolls()[roll])


def axis():
    """The point on the level the base turns about."""
    return arm.A.link_frames(np.zeros(5))[0][:3, 3] * [1, 1, 0]


def path(move, width, rate, start, speed=None, fps=FINE):
    """(times, where the tip should be, which times count as steady, the part of a ribbon that shows its folds).
    The last is a function from ribbon points to one number each: how far across the folds they are."""
    up = -arm.A.down
    if move == "snake":
        out = (start - axis())[:2]
        reach = np.linalg.norm(out)
        lasts = 2 * SWEEP * reach / speed + 0.4          # 0.4: what the easing at both ends costs
        t = np.arange(int(np.ceil((WAIT + lasts + HOLD) * fps)) + 1) / fps
        m = np.clip(t - WAIT, 0, lasts)
        pace = np.minimum(ease(m / 0.4), ease((lasts - m) / 0.4))
        gone = np.concatenate([[0], np.cumsum((pace[1:] + pace[:-1]) / 2)])
        turn = -SWEEP + 2 * SWEEP * gone / gone[-1] + np.arctan2(out[1], out[0])
        y = width / 2 * pace * np.sin(2 * np.pi * rate * m)
        pts = axis() + np.column_stack([reach * np.cos(turn), reach * np.sin(turn), np.full(len(t), start[2])]) + y[:, None] * up
        return t, pts, (m > 0) & (pace > 0.999), lambda cloth: off_slope(cloth @ up)
    t = np.arange(int(np.ceil((WAIT + LASTS + HOLD) * fps)) + 1) / fps
    m = np.clip(t - WAIT, 0, LASTS)
    grow = np.minimum(ease(m / RAMP), ease((LASTS - m) / 0.5))
    a = 2 * np.pi * rate * m
    pts = start + (width / 2 * grow * np.sin(a))[:, None] * np.array([0, 1.0, 0])
    if move == "corkscrew":
        pts = pts + (width / 2 * grow * (1 - np.cos(a)))[:, None] * np.array([-1.0, 0, 0])
    return t, pts, (t > WAIT + RAMP + 1.0) & (t < WAIT + LASTS - 0.5), lambda cloth: cloth[..., 1]


def follow(pts, q0, stick):
    """Joint angles that put the tip on each point, each starting from the last. None if they cannot."""
    q, out, lim = q0.copy(), [], jaw.limits()
    for x in pts:
        for _ in range(25):
            err = x - jaw.tip(q, stick)
            if np.linalg.norm(err) < 1e-6:
                break
            q[FREE] += np.clip(np.linalg.pinv(jaw.jacobian(q, stick)[:, FREE]) @ err, -0.2, 0.2)
        else:
            return None
        out.append(q.copy())
    out = np.array(out)
    return out if ((out >= lim[:, 0]) & (out <= lim[:, 1])).all() else None


def strain(q, fps, stick):
    """The largest share of what it can give that any servo is asked for, and which servo. Over 1 is too much."""
    dq = np.gradient(q, 1 / fps, axis=0)
    speed, torque = jaw.speeds()
    torque = np.array(torque, float) * [1, 1, 1, 1, 1, 0.5]      # LeRobot runs the gripper servo at half torque
    have = torque * np.clip(1 - np.abs(dq) / np.asarray(speed, float), 1e-6, None)
    used = np.abs(jaw.torques(q, dq, np.gradient(dq, 1 / fps, axis=0), stick)) / have
    return float(used.max()), jaw.NAMES[int(used.max(axis=0).argmax())]


def held(move, width, rate, speed, start, length, weight=LIGHT):
    """(average folds, share of the steady time with enough of them, tip points, ribbon, folds at each time, steady times),
    at FPS."""
    _, pts, steady, across = path(move, width, rate, start, speed)
    pts, steady = pts[::FINE // FPS], steady[::FINE // FPS]
    cloth = simulate(pts, FPS, length, weight=weight, down=arm.A.down)
    if move == "snake":                  # let the start be forgotten: a ribbon's length of travel
        steady = steady & (np.cumsum(np.linalg.norm(np.diff(pts[:, :2], axis=0, prepend=pts[:1, :2]), axis=1)) > length)
    n = np.array([folds(line, max(0.02, width / 4)) for line in across(cloth)])
    if steady.sum() < FPS * JUDGE:
        return 0.0, 0.0, pts, cloth, n, steady
    return float(n[steady].mean()), float((n[steady] >= WANTED).mean()), pts, cloth, n, steady


def sharpness(cloth, across, mean):
    """How wide the folds are against how far apart: about 2 in the fly caster's clip (read by eye), near 0 for a ripple."""
    wide = np.ptp(across(cloth), axis=1).mean()
    ends = np.linalg.norm(cloth[:, 0] - cloth[:, -1], axis=1).mean()
    return float(wide / (ends / max(mean, 0.5)))


def weight_of(move):
    return MOVES[move].get("weight", LIGHT)


def grid(move, stick, hung):
    """Every width, rate and sweep speed the arm can drive, with the folds each holds."""
    q0, length = stance(stick, hung), studies.short_ribbon()
    start, rows, stopped = jaw.tip(q0, stick), [], {}
    for width, rate, speed in itertools.product(WIDTHS, RATES, SPEEDS if move == "snake" else (None,)):
        q = follow(path(move, width, rate, start, speed)[1], q0 if move != "snake" else turned(q0), stick)
        used, joint = (np.inf, "joint travel") if q is None else strain(q, FINE, stick)
        if used > wild.MARGIN:
            stopped[joint] = stopped.get(joint, 0) + 1
            continue
        mean, share, *_, steady = held(move, width, rate, speed, start, length, weight_of(move))
        if steady.sum() < FPS * JUDGE:
            stopped["too short a sweep"] = stopped.get("too short a sweep", 0) + 1
            continue
        rows.append({"width": width, "rate": rate, "speed": speed, "folds": mean, "share": share, "used": used, "joint": joint})
    return rows, stopped


def turned(q0):
    """The pose swung round to where the snake starts. This arm's base joint counts the other way from the angle of the tip."""
    q = q0.copy()
    q[0] += SWEEP
    return q


def pick(rows):
    """The widest shake that holds enough folds nine tenths of the time; failing that, the one that holds them longest."""
    good = [r for r in rows if r["share"] >= 0.9]
    if good:
        return max(good, key=lambda r: (r["width"], r["folds"])), True
    return max(rows, key=lambda r: (r["share"], r["folds"])), False


def play(name):
    stick, hung = studies.STICK, studies.HUNG
    q0, length = stance(stick, hung), studies.short_ribbon()
    start = jaw.tip(q0, stick)
    rows, stopped = grid(name, stick, hung)
    if not rows:
        raise ValueError("no shake in the grid can be both driven and judged: " + ", ".join(f"{n} stopped by {j.replace('_', ' ')}" for j, n in stopped.items()))
    best, good = pick(rows)
    w, f, v = best["width"], best["rate"], best["speed"]
    weight, other = (weight_of(name), HEAVY if weight_of(name) == LIGHT else LIGHT)
    mean, share, pts, cloth, n, steady = held(name, w, f, v, start, length, weight)
    q = follow(path(name, w, f, start, v)[1], turned(q0) if name == "snake" else q0, stick)[::FINE // FPS]
    swapped = held(name, w, f, v, start, length, other)
    sharp = sharpness(cloth[steady], path(name, w, f, start, v)[3], mean)
    hit = wild.through_arm(cloth, q)[steady].mean() * 100
    near = collide.check(q[::3], stick)
    touching = [f"{a} and {b}" for (a, b), (gap, _) in near.items() if gap < 0]
    low = cloth[steady][:, :, 2].min() * 100
    swing = np.degrees(np.ptp(q[steady], axis=0))
    most = int(swing.argmax() if name != "snake" else 1 + swing[1:].argmax())
    tried = len(rows) + sum(stopped.values())
    say = f"{w * 100:g} cm wide, {f:g} times a second" + (f", swept along at {v:g} m/s" if v else "")
    result = {"shake shown": say,
              "folds in the ribbon": f"{mean:.1f} on average; {WANTED} or more {share * 100:.0f}% of the time",
              "width of the folds against their spacing": f"{sharp:.1f} (about 2 in the fly caster's clip, read by eye)",
              f"the same shake with a ribbon of {other:g} g a square metre": f"{swapped[0]:.1f} folds; {WANTED} or more {swapped[1] * 100:.0f}% of the time",
              "shakes tried": f"{tried}; {len(rows)} could be driven and judged, and {sum(r['share'] >= 0.9 for r in rows)} of those hold {WANTED} folds nine tenths of the time",
              "hardest-worked servo": f"{best['joint'].replace('_', ' ')}, at {best['used'] * 100:.0f}% of what it can give (estimate)",
              "largest joint swing in the shake": f"{swing[most]:.1f} degrees, at the {jaw.NAMES[most].replace('_', ' ')}. Play in the gears eats into this",
              "ribbon passes through the arm": f"in {hit:.0f}% of the frames",
              "parts of the arm that touch": ", ".join(touching) or "none",
              f"ribbon's nearest to the {studies.surface()}": f"{low:.0f} cm" if low > 0 else "it goes through it"}
    reading = (f"On paper, a shake {say} {'holds' if good else 'does not reliably hold'} {WANTED} folds in {length:g} m of ribbon: "
               f"{mean:.1f} on average, {WANTED} or more {share * 100:.0f}% of the time. ")
    reading += f"The folds are {sharp:.1f} times as wide as they are far apart, against about 2 in the fly caster's clip. "
    if abs(swapped[1] - share) > 0.1:
        reading += f"A {'heavier' if other > weight else 'lighter'} ribbon ({other:g} g a square metre) holds them {'better' if swapped[1] > share else 'worse'}. "
    if hit > 5:
        reading += f"The ribbon passes through the arm in {hit:.0f}% of the frames, so on a real arm it would catch. "
    if touching:
        reading += "The arm runs into itself in this pose, so it needs another. "
    if low <= 2:
        reading += f"The ribbon reaches the {studies.surface()}. "
    reading += "The ribbon model has not been compared with a real ribbon, and the servos' lag and play are not counted."
    m = MOVES[name]
    about = (f"**{m['title']}**\n\n**From:** {m['who']}. {m['found']}\n\n**Our test:** {m['test']}\n\n**Reading:** {reading}\n\n"
             f"Stick {stick * 100:g} cm, ribbon {length:g} m at {weight:g} g a square metre, arm {'hung upside down' if hung else 'on a table'}.")
    out, _ = jaw._record(f"shake-{name}-{studies.key(stick, hung)}", about, result, np.arange(len(q)) / FPS, q, stick, length,
                         [(pts, colour.PATH_FREE)], scores={"folds in the ribbon": n.astype(float)}, weight=weight)
    at = np.flatnonzero(steady)
    still = {"label": studies.label(stick, hung), "note": f"{w * 100:g} cm, {f:g}/s: {mean:.1f} folds", "down": arm.A.down.tolist(), "move": name,
             "frames": [{"ribbon": cloth[i].tolist(), "stick": np.array(jaw.stick_ends(q[i], stick)).tolist()} for i in at[np.linspace(0, len(at) - 1, 5).astype(int)]]}
    return out, result, reading, f"{mean:.1f} folds from {say}; {WANTED} or more {share * 100:.0f}% of the time", still, rows


MOVES = {
    "zigzag": {
        "title": "Shaking the stick so the ribbon hangs in zigzags", "short": "Zigzag",
        "who": "spey_ambassador, a fly caster, in a clip Jesse remembered", "links": [["Clip", "https://www.instagram.com/p/DaNI_YBsa9j/"]],
        "found": "The rod is shaken from side to side and the line hangs below its tip in about five stacked folds.",
        "test": "The tip goes side to side, at five widths and four rates. Which hold three folds or more? The arm faces the viewer."},
    "heavy": {
        "title": "The zigzag with a ribbon as heavy as canvas", "short": "Zigzag, heavy ribbon", "weight": HEAVY,
        "who": "spey_ambassador, a fly caster, in a clip Jesse remembered", "links": [["Clip", "https://www.instagram.com/p/DaNI_YBsa9j/"]],
        "found": "A fly line is thin and heavy, so the air hardly slows it. A ribbon is broad and light.",
        "test": "The zigzag again with a ribbon of 300 g a square metre in place of 80. Are the folds sharper?"},
    "corkscrew": {
        "title": "A small circle that winds the ribbon into a corkscrew", "short": "Corkscrew",
        "who": "Gymnasts' spirals, from a coaching guide", "links": [["Guide", "https://media.specialolympics.org/soi/files/sports/Gymnastics_Rhythmic/eyxkoe5y/Teaching.pdf"]],
        "found": "A gymnast's ribbon should show three to six spirals, depending on its length.",
        "test": "The same shake, gone round in a level circle instead of side to side, with the ribbon hanging below. "
                "A gymnast's spirals usually trail behind a moving hand; these hang."},
    "snake": {
        "title": "A snake drawn through the air", "short": "Travelling snake",
        "who": "Gymnasts' snakes, from a coaching guide", "links": [["Guide", "https://media.specialolympics.org/soi/files/sports/Gymnastics_Rhythmic/eyxkoe5y/Teaching.pdf"]],
        "found": "Snakes are made from the wrist with the arm held out, three to six at a time.",
        "test": "The tip goes up and down while the base sweeps it 200 degrees round, at three speeds. Does the ribbon trail behind in folds?"},
}


# --- stills -------------------------------------------------------------------------------------------

def draw(stills, file, box=300, gap=10):
    """Five moments of each set-up, a row each, every picture at the same scale. Seen from in front; the snake from outside its sweep."""
    import cv2

    rows = []
    for s in stills:
        down, cells = np.array(s["down"]), []
        for frame in s["frames"]:
            ribbon, stick = np.array(frame["ribbon"]), np.array(frame["stick"])
            side = np.array([0, 1.0, 0])
            if s["move"] == "snake":      # across the line from the base to the middle of the ribbon
                out = ribbon.mean(axis=0) * [1, 1, 0]
                side = np.cross(np.array([0, 0, 1.0]), out / np.linalg.norm(out))
            flat = lambda p: np.column_stack([p @ side, p @ down])
            r, k = flat(ribbon), flat(stick)
            middle = (r.max(axis=0) + r.min(axis=0)) / 2
            px = lambda p: np.round(((p - middle) / 1.15 + 0.5) * box * 8).astype(np.int32)
            cell = np.full((box, box, 3), 24, np.uint8)
            cv2.polylines(cell, [px(k)], False, (150, 150, 150), 1, cv2.LINE_AA, 3)
            cv2.polylines(cell, [px(r)], False, (70, 220, 255), 2, cv2.LINE_AA, 3)
            cells += [cell, np.full((box, gap, 3), 60, np.uint8)]
        row = np.hstack(cells[:-1])
        title = np.full((30, row.shape[1], 3), 60, np.uint8)
        cv2.putText(title, f"{s['move']}, {s['label']}: {s['note']}", (8, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
        rows += [title, row]
    cv2.imwrite(str(file), np.vstack(rows))


# --- running and adding to the page ---------------------------------------------------------------------

def one(job):
    name, stick, hung = job
    studies.setup(stick, hung)
    run = {"key": studies.key(stick, hung), "label": studies.label(stick, hung), "stick_cm": stick * 100, "hung": hung,
           "recording": None, "result": {}, "reading": "", "headline": "", "failed": ""}
    still, rows = None, []
    try:
        path_, run["result"], run["reading"], run["headline"], still, rows = play(name)
        run["recording"] = path_.name
    except ValueError as stop:
        run["failed"] = str(stop)
    return name, run, still, rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("names", nargs="*", help=f"which moves (default: all of {', '.join(MOVES)})")
    names = ap.parse_args().names or list(MOVES)
    unknown = [n for n in names if n not in MOVES]
    if unknown:
        sys.exit(f"no move called {', '.join(unknown)}; there are {', '.join(MOVES)}")
    studies.RUNS.mkdir(exist_ok=True)
    kept = studies.RUNS / "shake.json"
    done = {s["name"]: s for s in json.loads(kept.read_text())} if kept.exists() else {}
    stills, grids = {n: [] for n in names}, {n: {} for n in names}
    setups = {n: [] for n in names}
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        for name, run, still, rows in pool.map(one, [(n, *s) for n in names for s in wild.SETUPS]):
            setups[name].append(run)
            grids[name][run["key"]] = rows
            if still:
                stills[name].append(still)
            print(f"{name}, {run['label']}: {run['failed'] or run['headline']}", flush=True)
    for n in names:
        done[n] = {"name": n, "kind": "pattern", **MOVES[n], "setups": setups[n], "grid": grids[n]}
        if stills[n]:
            draw(stills[n], studies.RUNS / f"shake-{n}.png")
    kept.write_text(json.dumps([done[n] for n in MOVES if n in done], indent=2))
    record = studies.RUNS / "studies.json"
    studies.write_html(json.loads(record.read_text()) if record.exists() else {})
    print(f"wrote {kept} and {studies.RUNS / 'research.html'}")


if __name__ == "__main__":
    main()
