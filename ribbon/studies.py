"""One test for each piece of research the ribbon project leans on, each with a Rerun recording.

    python ribbon/studies.py                 run every test, write the recordings, docs/research.md and the page
    python ribbon/studies.py whip flycast    only these (names are listed by --list)
    python ribbon/studies.py --list
    python ribbon/studies.py --show          open the page that shows each recording beside its research
    python ribbon/studies.py --export site --recordings https://...   write the page for a website, with its
                                             recordings read from that address (ratings are left out)

Each test takes one finding from a paper or project and asks the same thing of
our own arm, stick and ribbon. Most are run in several set-ups: the stick Jesse
measured and a longer one, with the arm on a table and hung upside down.

All of it is on paper: the public SO-101 model, the maker's servo figures, the
second stick holder as drawn, a stick that does not bend, and the ribbon as
physics.py guesses it. No test here has touched a real arm or a real ribbon,
so each result says what to expect and what to check on the rig, not what is
true. The research is summarised in docs/ribbon-test-plan.md and
docs/ribbon-speed-notes.md, which say how each figure was come by.

Recordings go to runs/study-<name>-<set-up>.rrd (not kept in git), the numbers
to runs/studies.json, the write-up to docs/research.md and the page to
runs/research.html.
"""
import argparse
import functools
import http.server
import json
import pathlib
import subprocess
import sys
import webbrowser

import numpy as np

import arm
import clips
import colours as colour
import jaw
from physics import gap_mm, simulate

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUNS, PAGE = ROOT / "runs", ROOT / "docs" / "research.md"
WAND = 0.3      # the wand Jesse measured on Dec 14: 300 mm long, 4 mm across
RIBBON = 1.0    # not chosen yet; the test plan says 0.5 to 1.5 m
FPS = 60
FOLD = np.radians(40)

STICK, HUNG = WAND, False   # the set-up the tests below work in; see setup()


def setup(stick, hung):
    """Choose the stick's length and whether the arm is on a table or hung upside down."""
    global STICK, HUNG
    STICK, HUNG = stick, hung
    arm.use("so101", hung=hung)
    jaw.use_holder("v2")


def key(stick, hung):
    return f"stick{stick * 100:g}cm-{'hung' if hung else 'table'}"


def label(stick, hung):
    return f"{stick * 100:g} cm stick, {'hung upside down' if hung else 'on a table'}"


def short_ribbon():
    """The ribbon for single swings and casts. On a table a metre of ribbon lies on the table before
    the swing, so it is half a metre there. A hung arm has nothing below it and keeps the full metre."""
    return 1.0 if HUNG else 0.5


def surface():
    return "ceiling" if HUNG else "table"


@functools.lru_cache
def rolls():
    return jaw.rolls()


def memory(tips, length, links=60):
    """The ribbon as a pure memory of the tip's path, in space: the last ribbon-length of the line the
    tip drew, and before that the ribbon hanging at the start. (T, links + 1, 3), tip first."""
    hang = tips[0] + np.linspace(0, length, links + 1)[:, None] * arm.A.down
    line = np.vstack([hang[::-1], tips[1:]])
    arc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    want = arc[links:][:, None] - np.linspace(0.0, length, links + 1)[None, :]
    return np.stack([np.interp(want, arc, line[:, k]) for k in range(3)], axis=-1)


def tips_of(angles):
    return np.array([jaw.tip(a, STICK) for a in angles])


def allowed(angles):
    """Whether a motion keeps inside the joints' travel, speed and torque. Returns (ok, what stops it)."""
    lim = jaw.limits()
    if not ((angles >= lim[:, 0] - 1e-6) & (angles <= lim[:, 1] + 1e-6)).all():
        return False, "joint travel"
    speed, torque = jaw.speeds()
    dq = np.gradient(angles, 1 / FPS, axis=0)
    if (np.abs(dq) > speed).any():
        return False, "joint speed"
    ddq = np.gradient(dq, 1 / FPS, axis=0)
    # A servo has less torque the faster it turns: none left at its top speed (the same rule as jaw.torque_ok).
    if (np.abs(jaw.torques(angles, dq, ddq, STICK)) > torque * (1 - np.abs(dq) / speed)).any():
        return False, "servo torque"
    return True, ""


def record(name, reading, result, angles, ribbon, paths, **more):
    path, _ = jaw._record(f"study-{name}-{key(STICK, HUNG)}", about(name, reading, ribbon), result, np.arange(len(angles)) / FPS,
                          angles, STICK, ribbon, paths, **more)
    return path


# --- 1. Tokyo: a fast ribbon follows the tip's path -----------------------------------------------

def tokyo():
    q = jaw.motion("sideways", STICK, 150)
    r = jaw.report(q, STICK)
    if not r["ok"]:
        raise ValueError("the arm cannot draw the 150 cm figure-eight in this set-up")
    top = round(0.95 * r["torque_ok_to_m_s"], 2)
    rows, kept = [], None
    for speed in (0.75, 1.5, top):
        angles = jaw.paced(q, STICK, speed, loops=3)
        tips = tips_of(angles)
        cloth, trail = simulate(tips, FPS, RIBBON, down=arm.A.down), memory(tips, RIBBON)
        gap = gap_mm(cloth, trail) / (RIBBON * 1000) * 100          # per frame, as a share of the ribbon's length
        middle = slice(len(gap) // 3, 2 * len(gap) // 3)             # the second time round: up to speed, start forgotten
        rows.append((speed, float(gap[middle].mean()), float(gap[middle].max())))
        kept = (angles, trail, gap)
    angles, trail, gap = kept
    result = {f"at {v:g} m/s": f"the two ribbons differ by {mean:.0f}% of the ribbon's length on average, {worst:.0f}% at worst"
              for v, mean, worst in rows}
    result["fastest our arm draws this figure"] = f"{r['torque_ok_to_m_s']:.1f} m/s (estimate); Tokyo drew theirs at about 1.5"
    slow, fast = rows[0][1], rows[-1][1]
    reading = (f"Going faster brings the physics ribbon {'closer to' if fast < slow else 'no closer to'} the tip's path "
               f"({slow:.0f}% of its length apart at {rows[0][0]:g} m/s, {fast:.0f}% at {rows[-1][0]:g}). "
               "Tokyo's own largest errors were 11 to 19% of their ribbon's length. "
               "Both ribbons here are models, so this says what speed to try first on the rig, not that the real ribbon will follow.")
    path = record("tokyo", reading, result, angles, RIBBON, [(r["loop"], colour.PATH_FREE)], lines={"path_memory": (trail, colour.MEMORY)},
                  scores={"gap between the two ribbons, % of length": gap})
    return path, result, reading, f"{fast:.0f}% apart at {rows[-1][0]:g} m/s, the fastest"


# --- 2 and 3. Columbia: a three-number action aimed at a target. Carnegie Mellon: score the instant ---

TARGET_OUT = 0.70                       # the target is this far out from the base in the swing's plane, metres
TARGET_FROM = {False: 0.25, True: 1.2}   # and this far above the table, or below the ceiling of a hung arm (in the ribbon's reach)
WAIT, HOLD = 0.3, 0.9                   # seconds still before the swing, and after it


def ease(x):
    x = np.clip(x, 0, 1)
    return 10 * x**3 - 15 * x**4 + 6 * x**5


def whip_motion(swing_deg, seconds, flick):
    """A single forward swing: the elbow goes from -swing to +swing in `seconds`, the wrist `flick` times as far."""
    along, _ = rolls()
    t = np.arange(int(round((WAIT + seconds + HOLD) * FPS)) + 1) / FPS
    a = np.radians(swing_deg) * (2 * ease((t - WAIT) / seconds) - 1)
    return np.array([jaw.pose(-FOLD, 2 * FOLD + b, -FOLD + flick * b, roll=along) for b in a])


def whip_target():
    out = tips_of(whip_motion(30, 0.5, 1.0))
    ahead = out[-1] - out[0]
    ahead[2] = 0
    ahead /= np.linalg.norm(ahead)
    return TARGET_OUT * ahead + np.array([0, 0, TARGET_FROM[HUNG]])


@functools.lru_cache
def whip_grid(stick, hung):
    """Every action in the grid: (action, the ribbon end's distance to the target at each time), for those the servos
    allow and that keep the ribbon off the table (or ceiling)."""
    target, tried, out = whip_target(), 0, []
    for swing in (15, 20, 25, 30):
        for seconds in (0.35, 0.5, 0.7, 0.9):
            for flick in (0.0, 0.75, 1.5):
                tried += 1
                angles = whip_motion(swing, seconds, flick)
                if not allowed(angles)[0]:
                    continue
                cloth = simulate(tips_of(angles), FPS, short_ribbon(), down=arm.A.down)
                if cloth[:, :, 2].min() < 0.02:   # the ribbon would touch what the arm is bolted to
                    continue
                end = cloth[:, -1]
                out.append(((swing, seconds, flick), np.linalg.norm(end - target, axis=1)))
    if not out:
        raise ValueError(f"none of the {tried} actions is within the servos' limits and keeps the ribbon off the {surface()}")
    return target, tried, out


def say(action):
    return f"swing {action[0]:g} degrees each way in {action[1]:g} s, wrist {action[2]:g} times the elbow"


def whip_record(name, action, result, reading):
    target, _, grid = whip_grid(STICK, HUNG)
    angles = whip_motion(*action)
    far = dict(grid)[action]
    return record(name, reading, result, angles, short_ribbon(), [(tips_of(angles), colour.PATH_FREE)],
                  marks={"target": (target, [255, 120, 0])}, scores={"ribbon end to target, cm": far * 100})


def whip():
    target, tried, grid = whip_grid(STICK, HUNG)
    action, far = min(grid, key=lambda g: g[1].min())
    # Columbia's other finding: the same action gives different results from a slightly different start.
    angles, spread = whip_motion(*action), []
    tips = tips_of(angles)
    ahead = (target - tips[0]) * [1, 1, 0]
    ahead /= np.linalg.norm(ahead)
    for lean in (-6, -3, 3, 6):
        along = np.cos(np.radians(lean)) * arm.A.down + np.sin(np.radians(lean)) * ahead
        start = tips[0] + np.linspace(0, short_ribbon(), 61)[:, None] * along
        end = simulate(tips, FPS, short_ribbon(), down=arm.A.down, start=start)[:, -1]
        spread.append(float(np.linalg.norm(end - target, axis=1).min()) * 100)
    misses = sorted(g[1].min() * 100 for g in grid)
    result = {"target": f"{TARGET_OUT * 100:g} cm out from the base, {TARGET_FROM[HUNG] * 100:g} cm {'below the ceiling' if HUNG else 'above the table'}",
              "actions tried": f"{tried}, of which {len(grid)} are within the servos' travel, speed and torque and keep the ribbon off the {surface()} (on paper)",
              "best action": say(action),
              "its closest approach": f"{far.min() * 100:.1f} cm from the target",
              "the middle action of the grid": f"{misses[len(misses) // 2]:.0f} cm",
              "same action, ribbon leaning 3 or 6 degrees at the start": f"{min(spread):.1f} to {max(spread):.1f} cm"}
    shift = max(abs(m - far.min() * 100) for m in spread)
    reading = (f"Three numbers are enough to aim the ribbon's end: the best of {len(grid)} actions passes {far.min() * 100:.1f} cm from the target, "
               f"the middle one {misses[len(misses) // 2]:.0f} cm. ") + \
              (f"A ribbon leaning a few degrees at the start moves the result by up to {shift:.1f} cm, so the start matters even on paper. " if shift >= 1 else
               f"A ribbon leaning a few degrees at the start moves the result by only {shift:.1f} cm, so the model does not show the sensitivity Columbia "
               "measured on a real rope. That is a limit of the model (no air currents, no twist), not a reason to skip repeats. ") + \
              "Columbia's lesson is that an action tuned on paper will miss on the real ribbon and has to be corrected from camera results."
    return whip_record("whip", action, result, reading), result, reading, f"best of {len(grid)} actions passes {far.min() * 100:.1f} cm from the target"


def knot():
    _, _, grid = whip_grid(STICK, HUNG)
    by_instant = min(grid, key=lambda g: g[1].min())
    by_average = min(grid, key=lambda g: g[1].mean())
    order_i = [g[0] for g in sorted(grid, key=lambda g: g[1].min())]
    order_a = [g[0] for g in sorted(grid, key=lambda g: g[1].mean())]
    shared = len(set(order_i[:5]) & set(order_a[:5]))
    result = {"best by its closest instant": f"{say(by_instant[0])}: closest {by_instant[1].min() * 100:.1f} cm, average {by_instant[1].mean() * 100:.0f} cm",
              "best by its average": f"{say(by_average[0])}: closest {by_average[1].min() * 100:.1f} cm, average {by_average[1].mean() * 100:.0f} cm",
              "the two scores' five best actions": f"{shared} in common"}
    same = by_instant[0] == by_average[0]
    reading = (f"Here both scores pick the same best action, and their five best share {shared}. So on paper the choice of score "
               "changes the ranking below the winner, not the winner. Carnegie Mellon's finding came from a harder move, a thrown knot. " if same else
               f"The two scores pick different actions. The one with the best average comes no closer than {by_average[1].min() * 100:.1f} cm, "
               f"where the best instant is {by_instant[1].min() * 100:.1f} cm; their five best share {shared}. ") + \
              ("An average rewards a ribbon that loiters near the target; the instant rewards one that gets there. Keep both in every run's record, "
               "so that the rig can show which one agrees with Jesse's own judgment of a shape.")
    headline = "both scores pick the same action" if same else f"the scores disagree: best average misses by {by_average[1].min() * 100:.0f} cm"
    return whip_record("knot", by_average[0], result, reading), result, reading, headline


# --- 4. Casting: find out what the ribbon is from a few tries ------------------------------------

HIDDEN = {"weight": 45.0, "face_drag": 1.1}   # the made-up ribbon standing in for footage


def casting():
    q = jaw.motion("sideways", STICK, 150)
    r = jaw.report(q, STICK)
    angles = jaw.paced(q, STICK, round(0.8 * r["torque_ok_to_m_s"], 2), loops=2)
    tips = tips_of(angles)
    seen = simulate(tips, FPS, RIBBON, down=arm.A.down, **HIDDEN)

    def miss(weight):
        return gap_mm(seen, simulate(tips, FPS, RIBBON, down=arm.A.down, weight=weight))

    tries = [(80.0, miss(80.0))]                    # the model's own default weight first
    lo, hi, g = 20.0, 200.0, (np.sqrt(5) - 1) / 2   # then narrow in: each try keeps the better side
    a, b = hi - g * (hi - lo), lo + g * (hi - lo)
    fa, fb = miss(a), miss(b)
    tries += [(a, fa), (b, fb)]
    for _ in range(3):
        if fa.mean() < fb.mean():
            hi, b, fb = b, a, fa
            a = hi - g * (hi - lo)
            fa = miss(a)
            tries.append((a, fa))
        else:
            lo, a, fa = a, b, fb
            b = lo + g * (hi - lo)
            fb = miss(b)
            tries.append((b, fb))
    best = min(tries, key=lambda t: t[1].mean())
    result = {f"try {i + 1}": f"weight {w:.0f} g a square metre: {m.mean():.0f} mm apart on average" for i, (w, m) in enumerate(tries)}
    result["the made-up ribbon"] = f"{HIDDEN['weight']:g} g a square metre, and less air drag than the model assumes ({HIDDEN['face_drag']} against 1.5)"
    reading = (f"Starting from the model's default the two ribbons are {tries[0][1].mean():.0f} mm apart; after {len(tries)} tries "
               f"they are {best[1].mean():.0f} mm apart at {best[0]:.0f} g a square metre. The answer is not the true weight ({HIDDEN['weight']:g}) because "
               "the drag is wrong too and weight makes up for it, which is what fitting one number to real footage will also do. "
               "This is a rehearsal of the method on a made-up ribbon. The real test is compare.py on a filmed clip.")
    first = simulate(tips, FPS, RIBBON, down=arm.A.down, weight=80.0)
    path = record("casting", reading, result, angles, RIBBON, [(r["loop"], colour.PATH_FREE)], weight=best[0],
                  lines={"made_up_footage": (seen, colour.READ), "first_guess": (first, colour.CHAIN)},
                  scores={"first guess to footage, mm": tries[0][1], "best try to footage, mm": best[1]})
    return path, result, reading, f"gap falls from {tries[0][1].mean():.0f} to {best[1].mean():.0f} mm in {len(tries)} tries"


# --- 5. Denso: named moves chained into one performance ------------------------------------------

def denso():
    notes = about("denso", "the table below has the result; the summary is in docs/research.md.", RIBBON)
    try:
        path, shown = jaw.sequence(STICK, ribbon=RIBBON, run_id=f"study-denso-{key(STICK, HUNG)}", notes=notes + "\n\n")
    except SystemExit as stop:
        raise ValueError(str(stop)) from None
    result = {k: str(v) for k, v in shown.items() if k.startswith("part_") or k in ("seconds", "within_joint_limits", "jaw_range_deg", "collision_check")}
    reading = (f"Three named moves chain into one {shown['seconds']:g} s run"
               f"{' inside' if shown['within_joint_limits'] else ', but not inside'} the joints' travel "
               f"(jaw {shown['jaw_range_deg']} degrees of the 42 each way the holder allows); collision check: {shown['collision_check']}. "
               "The circle and spiral exist only because the gripper servo swings the stick. The moves between figures are plain joint moves: "
               "what the ribbon does in them is not planned, and Denso's piece suggests that is where the work is.")
    headline = f"{shown['seconds']:g} s, {'inside' if shown['within_joint_limits'] else 'outside'} joint travel; {shown['collision_check']}"
    return path, result, reading, headline


# --- 6. Fly casting: a back cast, a pause, a forward cast ----------------------------------------

CAST_WAIT, CAST_HOLD = 0.3, 1.5
PAUSES = tuple(round(0.1 * i, 1) for i in range(11))


def cast_motion(swing_deg, seconds, pause):
    """A back cast and a forward cast: the stick starts leaning forward, swings back in `seconds`, stops for
    `pause`, and swings forward again. Elbow and wrist turn together. Returns (angles, when the forward stroke starts)."""
    along, _ = rolls()
    t = np.arange(int(round((CAST_WAIT + 2 * seconds + pause + CAST_HOLD) * FPS)) + 1) / FPS
    forward_at = CAST_WAIT + seconds + pause
    a = np.radians(swing_deg) * (1 - 2 * ease((t - CAST_WAIT) / seconds) + 2 * ease((t - forward_at) / seconds))
    return np.array([jaw.pose(-FOLD, 2 * FOLD + b, -FOLD + b, roll=along) for b in a]), forward_at


def fastest_stroke(swing_deg):
    """The shortest stroke the servos allow for this swing, by travel, speed and torque (on paper)."""
    for seconds in (0.25, 0.3, 0.35, 0.4, 0.5, 0.6, 0.8, 1.0, 1.3, 1.6, 2.0):
        if allowed(cast_motion(swing_deg, seconds, 0.3)[0])[0]:
            return seconds
    return None


def cast(swing_deg, seconds, pause):
    """One cast: (angles, ribbon, how far ahead of the stick's tip the ribbon's end is at each time as a share of the
    ribbon's length, the frame the forward stroke starts at, the frame it stops at)."""
    angles, forward_at = cast_motion(swing_deg, seconds, pause)
    tips = tips_of(angles)
    cloth = simulate(tips, FPS, short_ribbon(), down=arm.A.down)
    ahead = (tips[-1] - tips[int(round(forward_at * FPS))]) * [1, 1, 0]
    ahead /= np.linalg.norm(ahead)
    start = int(round(forward_at * FPS))
    return angles, cloth, (cloth[:, -1] - tips) @ ahead / short_ribbon(), start, start + int(round(seconds * FPS))


def flycast():
    strokes = [(swing, fastest_stroke(swing)) for swing in (30, 20)]
    strokes = [s for s in strokes if s[1]]
    if not strokes:
        raise ValueError("the servos allow no casting stroke with this stick, even over 2 s")
    best, rows, too_wide = None, {}, []
    for swing, seconds in strokes:
        for pause in PAUSES:
            angles, cloth, reach, start, stop = cast(swing, seconds, pause)
            if cloth[:, :, 2].min() < 0.02:
                continue
            rows[(swing, pause)] = float(reach[stop:].max())   # scored once the forward stroke has stopped
            if best is None or rows[(swing, pause)] > best[0]:
                best = (rows[(swing, pause)], swing, seconds, pause, angles, cloth, reach, start)
        if best:
            break   # the wider swing if any of its casts keeps the ribbon clear
        too_wide.append(swing)
    if best is None:
        raise ValueError(f"every cast puts the ribbon on the {surface()}")
    top, swing, seconds, pause, angles, cloth, reach, start = best
    tips = tips_of(angles)
    tip_speed = np.linalg.norm(np.gradient(tips, 1 / FPS, axis=0), axis=1)
    end_speed = np.linalg.norm(np.gradient(cloth[:, -1], 1 / FPS, axis=0), axis=1)
    kept = sorted(p for s, p in rows if s == swing)
    worst = min(kept, key=lambda p: rows[(swing, p)])
    result = {"stroke": f"{swing:g} degrees each way in {seconds:g} s, the shortest the servos allow (on paper); the stick's tip reaches {tip_speed.max():.1f} m/s",
              "best pause": f"{pause:g} s: the ribbon's end gets {top * 100:.0f}% of the ribbon's length ahead of the stick's tip",
              "worst pause": f"{worst:g} s: {rows[(swing, worst)] * 100:.0f}% ahead",
              "every pause tried": ", ".join(f"{p:g} s {rows[(swing, p)] * 100:.0f}%" for p in kept),
              "where the ribbon's end is as the best forward stroke starts": f"{abs(reach[start]) * 100:.0f}% of its length {'behind' if reach[start] < 0 else 'ahead of'} the tip",
              "ribbon end's top speed": f"{end_speed.max():.1f} m/s, {end_speed.max() / tip_speed.max():.1f} times the stick tip's"}
    if too_wide:
        result["wider swings"] = f"{' and '.join(f'{w:g}' for w in too_wide)} degrees each way puts the ribbon on the {surface()} at every pause"
    if len(kept) < len(PAUSES):
        result["pauses that put the ribbon on the " + surface()] = ", ".join(f"{p:g} s" for p in PAUSES if p not in kept) or "none"
    gain = top - rows[(swing, worst)]
    jump = max((abs(rows[(swing, p)] - rows[(swing, q)]) for p, q in zip(kept, kept[1:])), default=0.0)
    reading = (f"The pause matters: the best ({pause:g} s) lays the ribbon {top * 100:.0f}% of its length ahead of the tip, "
               f"the worst ({worst:g} s) {rows[(swing, worst)] * 100:.0f}%. " if gain > 0.1 else
               f"The pause hardly matters here: {top * 100:.0f}% of the ribbon's length ahead at best ({pause:g} s), "
               f"{rows[(swing, worst)] * 100:.0f}% at worst ({worst:g} s). ") + \
              (f"A full cast would be near 100%: this one is far from laying the ribbon out. " if top < 0.6 else "") + \
              (f"The ribbon's end moves {end_speed.max() / tip_speed.max():.1f} times as fast as the stick's tip, the speeding-up Spolek describes, with air drag counted. "
               if end_speed.max() > 1.2 * tip_speed.max() else
               f"The ribbon's end is no faster than the stick's tip ({end_speed.max():.1f} against {tip_speed.max():.1f} m/s): no whip-like speeding-up at this tip speed. ") + \
              (f"Pauses a tenth of a second apart differ by up to {jump * 100:.0f} points, so the best pause is a place to start on the rig, not a tuned value. "
               if jump > 0.2 else "") + \
              "A ribbon is far lighter for its area than a fly line, so air stops it sooner; and the stick here does not bend, so it stores nothing. " \
              "The ribbon is not kept from passing through the arm."
    path = record("flycast", reading, result, angles, short_ribbon(), [(tips, colour.PATH_FREE)],
                  scores={"ribbon end ahead of the tip, % of its length": reach * 100, "ribbon end speed, m/s": end_speed, "stick tip speed, m/s": tip_speed})
    return path, result, reading, f"pause {pause:g} s: {top * 100:.0f}% laid out ahead; end {end_speed.max() / tip_speed.max():.1f}x tip speed"


# --- 7. Fly rods: what a bendy stick adds, and how long a stick the arm can carry ------------------

def rod():
    global STICK
    q = jaw.motion("sideways", STICK, 150)
    r = jaw.report(q, STICK)
    loop_m = float(np.linalg.norm(np.diff(r["loop"], axis=0), axis=1).sum())
    swings = 2 * r["torque_ok_to_m_s"] / loop_m          # the stick is swung one way and back twice in a figure-eight
    d, tip_mass = 0.004, 0.003                           # the wand's thickness (measured); swivel and ribbon pull at the tip (a guess)
    area, inertia = np.pi * d**2 / 4, np.pi * d**4 / 64

    def wobble(length, stiffness, density):
        return np.sqrt(3 * stiffness * inertia / (length**3 * (tip_mass + 0.24 * density * area * length))) / (2 * np.pi)

    result = {"how often the figure-eight swings the 30 cm wand": f"{swings:.1f} times a second at {r['torque_ok_to_m_s']:.1f} m/s"}
    rates = []
    for name, stiffness, density in (("wood", 10e9, 700), ("fibreglass", 40e9, 1900), ("carbon fibre", 120e9, 1600)):
        rates.append(wobble(STICK, stiffness, density))
        result[f"if the 30 cm wand is {name}"] = f"it wobbles at about {rates[-1]:.0f} times a second, {rates[-1] / swings:.0f} times faster than it is swung"
    # Longer sticks: a 4 mm fibreglass rod of each length, and a whole fly rod.
    before, _, torque = STICK, *jaw.speeds()
    level = jaw.pose(0, np.pi / 2, 0)[None]
    timed = []
    for length in (0.3, 0.6, 1.0, 1.5, 2.7):
        STICK = length
        hold = np.abs(jaw.torques(level, 0 * level, 0 * level, length))[0] / torque
        stroke = fastest_stroke(30)
        rate = wobble(length, 40e9, 1900)
        what = f"a {length * 100:g} cm stick ({jaw.stick_mass(length) * 1000:.0f} g)" if length < 2 else "a whole 9 ft fly rod (2.7 m, taken as 90 g)"
        cast = f"the fastest casting stroke the servos allow is {stroke:g} s" if stroke else "the servos allow no casting stroke"
        bend = ("a real one wobbles 2 to 6 times a second (stated)" if length > 2 else
                f"as 4 mm fibreglass it wobbles {rate:.1f} times a second" + (f", {rate * 2 * stroke:.1f} times that stroke's rate" if stroke else ""))
        result[what] = f"holding it level takes {hold.max() * 100:.0f}% of the {jaw.NAMES[int(hold.argmax())].replace('_', ' ')} servo's torque; {cast}; {bend}"
        if stroke and length < 2 and 1.8 <= rate * 2 * stroke <= 5.4:
            timed.append(f"{length * 100:g} cm ({rate * 2 * stroke:.1f} times)")
    STICK = before
    reading = (f"The 30 cm wand wobbles {min(rates):.0f} to {max(rates):.0f} times a second, far above the {swings:.1f} swings a second of the figure-eight, "
               "so it is a stiff lever: it adds almost no speed and stays predictable. A fly rod is timed: its wobble is about 2 to 5 times its stroke's rate "
               "(2 to 6 a second against a 0.45 s stroke, a rate of 1.1 a second). ") + \
              (f"As 4 mm fibreglass, sticks of {' and '.join(timed)} fall in that range, so from about {timed[0].split(' (')[0]} bend would start to "
               "matter and the model's stiff stick stops being a fair picture. " if timed else
               "No stick tried here falls in that range. ") + \
              "The arm can hold a whole fly rod level but not cast it: see its row. The stick weights and the tip load are guesses; the wand's material is not known. " \
              "No recording: there is nothing to watch."
    return None, result, reading, (f"bend starts to matter at about {timed[0].split(' (')[0]}; a whole fly rod is too much to cast" if timed else "the stick stays a stiff lever at every length tried")


SHORT, LONG = [(WAND, False), (0.6, False), (WAND, True), (0.6, True)], [(WAND, False), (0.5, False), (WAND, True), (0.5, True)]
STUDIES = {
    "tokyo": {"title": "A fast ribbon follows the tip's path", "short": "Path memory", "run": tokyo, "setups": SHORT,
              "who": "University of Tokyo, ribbon (2016) and rope (2013)",
              "links": [("Ribbon paper", "https://www.jstage.jst.go.jp/article/mej/3/6/3_15-00510/_pdf/-char/en"),
                        ("Rope paper", "https://www.jstage.jst.go.jp/article/jrsj/31/6/31_31_628/_pdf"),
                        ("Project page", "http://www.k2.t.u-tokyo.ac.jp/fusion/RibbonManipulation/index-e.html"),
                        ("Review chapter", "https://www.intechopen.com/chapters/66343")],
              "found": "A ribbon moved fast at a steady speed follows the line the tip drew, and a trailing chain predicts it. Shapes held for about 0.4 s "
                       "before gravity took over. Their shapes were drawn at about 1.5 to 3.7 m/s (derived here from ribbon length and stated times).",
              "test": "Our arm draws its 150 cm figure-eight at three speeds. The ribbon as physics.py guesses it (gravity and air, yellow) is compared with "
                      "the pure memory of the tip's path (blue). The score is how far apart they are, as a share of the ribbon's length. "
                      "The longer stick is 60 cm, the length of a gymnast's and of Denso's."},
    "whip": {"title": "Three numbers aim a whip; the same action does not repeat", "short": "Whip at a target", "run": whip, "setups": LONG,
             "who": "Columbia, Iterative Residual Policy (2022)",
             "links": [("Paper", "https://ar5iv.labs.arxiv.org/html/2203.00663"), ("Project page", "https://irp.cs.columbia.edu/")],
             "found": "An action of three numbers, one camera watching a flat plane, and an arm with a 50 cm stick were enough to hit targets with a rope's tip. "
                      "A move tuned in simulation missed by 21.6 cm where correcting from results reached 1.3 cm. Small changes at the start changed the result.",
             "test": "A single forward swing set by three numbers (how far, how fast, how much wrist). A grid of 48 is tried against a target, keeping those the "
                     "servos allow and that keep the ribbon off the table. On a table the ribbon is 0.5 m, so that it hangs clear before the swing; hung upside "
                     "down it is the full metre. The best is then repeated with the ribbon leaning a few degrees at the start. The longer stick is 50 cm, Columbia's."},
    "knot": {"title": "Score the instant that matters, not the average", "short": "Instant or average", "run": knot, "setups": LONG,
             "who": "Carnegie Mellon, flying knot (2026)",
             "links": [("Paper", "https://arxiv.org/pdf/2602.21302")],
             "found": "A dynamic rope move was learned on hardware within 10 tries from one human demonstration. Weighting every moment equally failed; "
                      "scoring only the key instant worked.",
             "test": "The same grid of swings as the whip test, scored two ways: the closest the ribbon's end comes to the target at any instant, and its "
                     "average distance over the whole run. Do the two scores choose the same action?"},
    "casting": {"title": "A cheap model and a few tries identify the ribbon", "short": "Identify the ribbon", "run": casting, "setups": [(WAND, False)],
                "who": "Casting an unknown string (2024)",
                "links": [("Paper", "https://arxiv.org/pdf/2401.17082")],
                "found": "Comparing camera footage with a simple string model estimated the string, and targets were reached in one to five tries.",
                "test": "A made-up ribbon, lighter and slipperier than the model's default, stands in for footage (green). The model's one weight number is "
                        "adjusted over six tries to match it. The score is the gap between model and footage. One set-up only: the method does not depend on the stick."},
    "denso": {"title": "Named moves chained into one performance", "short": "Chained moves", "run": denso, "setups": SHORT,
              "who": "FIG. Rhythmic Gymnastics, Denso arm (2015)",
              "links": [("Project write-up", "https://www.creativeapplications.net/project/rhythmic-gymnastics-denso-robotic-arm-and-the-sensibility-of-human-movement/"),
                        ("Denso VS-050-S2", "https://www.densorobotics.com/?p=7634")],
              "found": "Gymnastics ribbon moves were sorted into named routines and five were chained into one performance on an industrial arm, "
                       "with a 600 mm stick and a 4 m ribbon. The speeds used were not found.",
              "test": "A circle over the top, a spiral and the figure-eight in one run, with an eased move between each, checked against joint travel and collisions. "
                      "The longer stick is Denso's 60 cm."},
    "flycast": {"title": "A fly cast: back, pause, forward", "short": "Fly cast", "run": flycast,
                "setups": [(WAND, False), (0.6, False), (1.0, False), (WAND, True), (0.6, True), (1.0, True)],
                "who": "Fly casting: Spolek (1986); Anderson, Carnegie Mellon (2006); Løvoll and Borger",
                "links": [("Spolek, the flyline", "https://pdxscholar.library.pdx.edu/mengin_fac/44"),
                          ("Casting gyro measurements and a casting robot", "https://publications.ri.cmu.edu/storage/publications/pub_files/pub4/anderson_dean_2006_1/anderson_dean_2006_1.pdf"),
                          ("The Rod & The Cast", "https://www.sexyloops.com/articles/rodcast.shtml")],
                "found": "A cast is a back stroke, a pause while the line straightens behind, and a forward stroke of about 0.45 s ending in a stop. "
                         "As the loop rolls out the moving part of the line gets shorter and its end speeds up: about ten times with no air, much less with it "
                         "(Spolek's model, from its summary). Expert casters turn the rod at 230 to 410 degrees a second (measured with a gyro).",
                "test": "The stick swings back, stops for a pause, and swings forward, with the shortest stroke the servos allow. The pause is tried from 0 to 1 s. "
                        "The score is how far ahead of the stick's tip the ribbon's end gets once the forward stroke has stopped, as a share of the ribbon's length: 0% is hanging, 100% is laid out "
                        "straight ahead. The ribbon is 0.5 m on a table and a metre hung. Sticks of 30 cm, 60 cm and 1 m, none of which bends in the model."},
    "rod": {"title": "What a bendy stick adds, and how long a stick the arm can carry", "short": "Stick length and bend", "run": rod, "setups": [(WAND, False)],
            "who": "Fly casting: Løvoll and Borger; Anderson (CMU); DLR sprung joint",
            "links": [("The Rod & The Cast", "https://www.sexyloops.com/articles/rodcast.shtml"),
                      ("Casting gyro measurements", "https://publications.ri.cmu.edu/storage/publications/pub_files/pub4/anderson_dean_2006_1/anderson_dean_2006_1.pdf"),
                      ("DLR sprung joint", "https://elib.dlr.de/55371/1/WolfHirzinger-ICRA-StiffnessDesign1131.pdf")],
            "found": "A fly rod's spring gives about a fifth of the tip's speed and its leverage the rest, and only when the stroke is timed to the rod "
                     "(wobble 2 to 6 times a second, stroke about 0.45 s).",
            "test": "A beam estimate of how fast the measured wand (4 mm across, 300 mm long) wobbles on its own, for three materials it might be, "
                    "against how often the figure-eight swings it. Then the same for longer sticks up to a whole fly rod: what it takes to hold each level, "
                    "the fastest casting stroke the servos allow, and how the stick's wobble compares with that stroke."},
}

# Referred to in the docs, with no test of its own here.
ALSO = [
    ("Lightpainting with a robotic arm, Czech Technical University", "https://cyber.felk.cvut.cz/teaching/dpext/detail.phtml?id=1880&l=",
     "A proposal for an arm swinging lit poi for long exposures. Not tested: an idea for how to photograph the result."),
    ("Rhythmic gymnastics ribbon rules", "https://en.wikipedia.org/wiki/Ribbon_(rhythmic_gymnastics)",
     "Ribbon 6 m, stick 50 to 60 cm, a swivel at the tip. No speed measurements were found."),
    ("ST3215 servo figures, Waveshare", "https://www.waveshare.com/st3215-servo.htm",
     "45 turns a minute with no load and 30 kg cm at 12 V. Every speed and torque limit in these tests comes from these two numbers; neither has been measured here."),
    ("SO-101 arm model and print files, TheRobotStudio", "https://github.com/TheRobotStudio/SO-ARM100",
     "Joint places, travel and part shapes. The printed parts were checked against these shapes on a computer; the arm is not yet assembled."),
    ("LeRobot SO-101 guide, Hugging Face", "https://huggingface.co/docs/lerobot/so101",
     "Assembly, motor numbering and calibration. Calibration writes each joint's travel into its servo, which is what will hold the jaw to 42 degrees each way."),
    ("Madeline Gannon's work with industrial arms", None,
     "The source of the idea that a person's position could pick among shapes the search has found. Comes after the search; see docs/decisions.md."),
]


def about(name, reading, ribbon):
    s = STUDIES[name]
    return (f"**{s['title']}**\n\n**Research:** {s['who']}. {s['found']}\n\n**Our test:** {s['test']}\n\n**Reading:** {reading}\n\n"
            f"Stick {STICK * 100:g} cm, ribbon {ribbon:g} m (length not chosen yet), arm {'hung upside down' if HUNG else 'on a table'}.")


def write_page(done):
    out = ["# Ribbon: the research, and a test for each piece", "",
           "Written by `ribbon/studies.py`; run it again to refresh the numbers. To watch the recordings: `python ribbon/studies.py --show`.", "",
           "**Everything here is on paper.** The arm is the public SO-101 model with the maker's servo figures, the stick holder is the second one as drawn "
           "(not printed), the stick does not bend, and the ribbon is a physics guess that has not been compared with a real ribbon. Each test takes one finding "
           f"from the research and asks the same thing of our set-up. The {WAND * 100:g} cm stick is the wand Jesse measured; longer sticks are not bought, and "
           "the holder as drawn takes a 4 mm wand. The ribbon's length is not chosen. A hung arm is the same arm bolted upside down to a frame overhead, "
           "which has not been built. A result says what to expect and what to check on the rig.", "",
           "How each research figure was come by (measured by them, stated, or derived here) is in [ribbon-test-plan.md](ribbon-test-plan.md) and "
           "[ribbon-speed-notes.md](ribbon-speed-notes.md).", "", "## Every test and set-up at a glance", "", "| Test | Set-up | Result |", "| --- | --- | --- |"]
    for name, s in STUDIES.items():
        for run in done.get(name, {}).get("setups", {}).values():
            out.append(f"| [{s['short']}](#{name}) | {run['label']} | {run['headline'] if run['headline'] else 'Cannot be done: ' + run['failed']} |")
    out.append("")
    for name, s in STUDIES.items():
        runs = list(done.get(name, {}).get("setups", {}).values())
        out += [f'<a id="{name}"></a>', "", f"## {s['title']}", "", f"**Research:** {s['who']}. {s['found']} " + ", ".join(f"[{t}]({u})" for t, u in s["links"]) + ".", "",
                f"**Our test:** {s['test']}", ""]
        if not runs:
            out += ["Not run yet.", ""]
        for run in runs:
            out += [f"### {s['short']}: {run['label']}", ""]
            if run["failed"]:
                out += [f"Cannot be done on paper: {run['failed']}.", ""]
                continue
            out += [f"**Reading:** {run['reading']}", "", "| | |", "| --- | --- |"] + [f"| {k} | {v} |" for k, v in run["result"].items()]
            out += ["", f"Recording: `runs/{run['recording']}`." if run["recording"] else "No recording.", ""]
    out += ["## Also referred to, with no test here", ""]
    out += [f"- **{f'[{t}]({u})' if u else t}.** {note}" for t, u, note in ALSO]
    PAGE.write_text("\n".join(out) + "\n")


# --- showing the recordings beside the research ---------------------------------------------------

VIEWER, FILES = 9092, 8766   # ports, on this computer only


def write_html(done, out=None, recordings=None):
    """The page that --show serves: every test, its set-ups and results, to be read beside the recordings.
    out, recordings: to write it somewhere else, for a website, with the recordings at that address."""
    data = {"clips": clips.load(), "saves": recordings is None, "studies": [{"name": name, **{k: s[k] for k in ("title", "short", "who", "links", "found", "test")},
                         "setups": list(done.get(name, {}).get("setups", {}).values())} for name, s in STUDIES.items()],
            "also": ALSO}
    if (RUNS / "wild.json").exists():   # the wild patterns, worked out by wild.py
        data["studies"] += json.loads((RUNS / "wild.json").read_text())
    if (RUNS / "shake.json").exists():   # the shakes, worked out by shake.py
        data["studies"] += [{k: v for k, v in m.items() if k != "grid"} for m in json.loads((RUNS / "shake.json").read_text())]
    if (RUNS / "long.json").exists():   # the long runs, worked out by longrun.py
        data["studies"].append({"name": "long", "kind": "pattern", "title": "One long run that never stops", "short": "Long run", "links": [],
                                "who": "Jesse, Dec 19: long runs, to see what happens",
                                "found": "With checks on heat there is little on the rig for a ribbon to break, so it can be left running.",
                                "test": "The figure-eight goes round for minutes without a break while the base winds it round the ball and back and its size "
                                        "swells and shrinks. It ends where it began, so it can be repeated for as long as wanted.",
                                "setups": json.loads((RUNS / "long.json").read_text())})
    data["grid"] = json.loads((RUNS / "lengths.json").read_text()) if (RUNS / "lengths.json").exists() else []   # from lengths.py
    page = (ROOT / "ribbon" / "studies_page.html").read_text()
    page = page.replace("/*DATA*/null", json.dumps(data).replace("</", "<\\/"))
    viewer, files = f"http://127.0.0.1:{VIEWER}/?url=", f"http://127.0.0.1:{FILES}/"
    if recordings:
        import rerun
        # Rerun's own free viewer, at the version that wrote the recordings: the format changes between versions.
        viewer, files = f"https://app.rerun.io/version/{rerun.__version__}/?url=", recordings.rstrip("/") + "/"
    page = page.replace("VIEWER_URL", viewer).replace("FILES_URL", files)
    (out or RUNS / "research.html").write_text(page)
    return data


class Files(http.server.SimpleHTTPRequestHandler):
    """Serves runs/ to the Rerun viewer in the browser, which will only load a recording it is allowed to read."""

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", f"http://127.0.0.1:{VIEWER}")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def answer(self, code, body=b"{}"):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/ratings":
            return self.answer(200, json.dumps(clips.ratings()).encode())
        super().do_GET()

    def do_POST(self):
        # Another website cannot send this content type here without permission, which is never given.
        here = (self.headers.get("Host") or "").split(":")[0] in ("127.0.0.1", "localhost")
        if self.path != "/ratings" or not here or self.headers.get("Content-Type") != "application/json":
            return self.answer(404)
        try:
            body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 20_000)))
            clips.save(body["clip"], body["answer"])
        except (ValueError, KeyError, TypeError):
            return self.answer(400)
        self.answer(200)

    def log_message(self, *args):
        pass


def export(folder, recordings):
    """Write the page for a website, and say which recordings it needs. Uploads nothing."""
    folder = pathlib.Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    done = json.loads((RUNS / "studies.json").read_text()) if (RUNS / "studies.json").exists() else {}
    data = write_html(done, folder / "index.html", recordings)
    need = sorted({r["recording"] for s in data["studies"] for r in s["setups"] if r["recording"]})
    (folder / "recordings.txt").write_text("\n".join(need) + "\n")
    size = sum((RUNS / n).stat().st_size for n in need if (RUNS / n).exists())
    missing = [n for n in need if not (RUNS / n).exists()]
    print(f"wrote {folder / 'index.html'}. It needs {len(need)} recordings at {recordings} ({size / 1e6:.0f} MB, listed in recordings.txt).")
    if missing:
        print("not in runs/: " + ", ".join(missing))


def show():
    done = json.loads((RUNS / "studies.json").read_text()) if (RUNS / "studies.json").exists() else {}
    if not any("setups" in d for d in done.values()):
        sys.exit("no recordings yet: run  python ribbon/studies.py  first")
    write_html(done)
    rerun = pathlib.Path(sys.executable).parent / "rerun"
    viewer = subprocess.Popen([str(rerun), "--serve-web", "--bind", "127.0.0.1", "--port", str(VIEWER + 1), "--web-viewer-port", str(VIEWER)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", FILES), functools.partial(Files, directory=str(RUNS)))
    print(f"Page: http://127.0.0.1:{FILES}/research.html   (Ctrl-C to stop; served on this computer only)")
    webbrowser.open(f"http://127.0.0.1:{FILES}/research.html")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        viewer.terminate()
        subprocess.run(["pkill", "-f", f"Rerun --serve-web --bind 127.0.0.1 --port {VIEWER + 1}"], check=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("names", nargs="*", help="which tests to run (default: all)")
    ap.add_argument("--list", action="store_true", help="list the tests and their set-ups")
    ap.add_argument("--show", action="store_true", help="open the page that shows each recording beside its research")
    ap.add_argument("--export", metavar="FOLDER", help="write the page for a website into this folder; uploads nothing")
    ap.add_argument("--recordings", metavar="URL", help="with --export: where the recordings will be")
    args = ap.parse_args()
    if args.export:
        if not args.recordings:
            ap.error("--export needs --recordings, the address the recordings will be at")
        return export(args.export, args.recordings)
    if args.list:
        for name, s in STUDIES.items():
            print(f"{name:<9}{s['title']}  ({s['who']})\n{'':<9}set-ups: {'; '.join(label(*x) for x in s['setups'])}")
        return
    if args.show:
        return show()
    unknown = [n for n in args.names if n not in STUDIES]
    if unknown:
        sys.exit(f"no test called {', '.join(unknown)}; see --list")
    RUNS.mkdir(exist_ok=True)
    record_file = RUNS / "studies.json"
    done = json.loads(record_file.read_text()) if record_file.exists() else {}
    done = {name: d for name, d in done.items() if name in STUDIES and "setups" in d}
    for name in args.names or list(STUDIES):
        print(f"\n== {name}: {STUDIES[name]['title']}")
        done[name] = {"setups": {}}
        for stick, hung in STUDIES[name]["setups"]:
            setup(stick, hung)
            run = {"key": key(stick, hung), "label": label(stick, hung), "stick_cm": stick * 100, "hung": hung,
                   "recording": None, "result": {}, "reading": "", "headline": "", "failed": ""}
            print(f"\n  -- {run['label']}")
            try:
                path, run["result"], run["reading"], run["headline"] = STUDIES[name]["run"]()
                run["recording"] = path.name if path else None
                for k, v in run["result"].items():
                    print(f"  {k}: {v}")
                print(f"  Reading: {run['reading']}")
            except ValueError as stop:
                run["failed"] = str(stop)
                print(f"  cannot be done: {stop}")
            done[name]["setups"][run["key"]] = run
            record_file.write_text(json.dumps(done, indent=2))
    write_page(done)
    write_html(done)
    print(f"\nwrote {PAGE} and {RUNS / 'research.html'}")


if __name__ == "__main__":
    main()
