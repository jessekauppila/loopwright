"""One test for each piece of research the ribbon project leans on, each with a Rerun recording.

    python ribbon/studies.py                 run every test, write the recordings and docs/research.md
    python ribbon/studies.py whip denso      only these (names are listed by --list)
    python ribbon/studies.py --list
    python ribbon/studies.py --show          open the page that shows each recording beside its research

Each test takes one finding from a paper or project and asks the same thing of
our own arm, stick and ribbon. All of it is on paper: the public SO-101 model,
the maker's servo figures, the second stick holder as drawn, and the ribbon as
physics.py guesses it. No test here has touched a real arm or a real ribbon,
so each result says what to expect and what to check on the rig, not what is
true. The research is summarised in docs/ribbon-test-plan.md and
docs/ribbon-speed-notes.md, which say how each figure was come by.

Recordings go to runs/study-<name>.rrd (not kept in git), the numbers to
runs/studies.json, and the write-up to docs/research.md.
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
import colours as colour
import jaw
from physics import gap_mm, simulate

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUNS, PAGE = ROOT / "runs", ROOT / "docs" / "research.md"
STICK = 0.3     # the wand Jesse measured on Dec 14: 300 mm long, 4 mm across
RIBBON = 1.0    # not chosen yet; the test plan says 0.5 to 1.5 m
FPS = 60
FOLD = np.radians(40)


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
    if (np.abs(jaw.torques(angles, dq, ddq, STICK)) > torque).any():
        return False, "servo torque"
    return True, ""


# --- 1. Tokyo: a fast ribbon follows the tip's path -----------------------------------------------

def tokyo():
    q = jaw.motion("sideways", STICK, 150)
    r = jaw.report(q, STICK)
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
    path, _ = jaw._record("study-tokyo", about("tokyo", reading), result, np.arange(len(angles)) / FPS, angles, STICK, RIBBON,
                          [(r["loop"], colour.PATH_FREE)], lines={"path_memory": (trail, colour.MEMORY)},
                          scores={"gap between the two ribbons, % of length": gap})
    return path, result, reading


# --- 2 and 3. Columbia: a three-number action aimed at a target. Carnegie Mellon: score the instant ---

TARGET_OUT, TARGET_UP = 0.70, 0.25  # the target: this far out from the base in the swing's plane, and this high, metres
WHIP_RIBBON = 0.5                   # shorter than elsewhere, so that it hangs clear of the table before the swing
WAIT, HOLD = 0.3, 0.9               # seconds still before the swing, and after it


def whip_motion(swing_deg, seconds, flick):
    """A single forward swing: the elbow goes from -swing to +swing in `seconds`, the wrist `flick` times as far."""
    along, _ = jaw.rolls()
    x = np.clip((np.arange(int(round((WAIT + seconds + HOLD) * FPS)) + 1) / FPS - WAIT) / seconds, 0, 1)
    a = np.radians(swing_deg) * (2 * (10 * x**3 - 15 * x**4 + 6 * x**5) - 1)
    return np.array([jaw.pose(-FOLD, 2 * FOLD + b, -FOLD + flick * b, roll=along) for b in a])


def whip_target():
    out = tips_of(whip_motion(30, 0.5, 1.0))
    ahead = out[-1] - out[0]
    ahead[2] = 0
    ahead /= np.linalg.norm(ahead)
    return TARGET_OUT * ahead + np.array([0, 0, TARGET_UP])


@functools.lru_cache
def whip_grid():
    """Every action in the grid: (action, the ribbon end's distance to the target at each time), for those the servos
    allow and that keep the ribbon off the table."""
    target, tried, out = whip_target(), 0, []
    for swing in (15, 20, 25, 30):
        for seconds in (0.35, 0.5, 0.7, 0.9):
            for flick in (0.0, 0.75, 1.5):
                tried += 1
                angles = whip_motion(swing, seconds, flick)
                if not allowed(angles)[0]:
                    continue
                cloth = simulate(tips_of(angles), FPS, WHIP_RIBBON, down=arm.A.down)
                if cloth[:, :, 2].min() < 0.02:   # the ribbon would touch the table
                    continue
                end = cloth[:, -1]
                out.append(((swing, seconds, flick), np.linalg.norm(end - target, axis=1)))
    return target, tried, out


def say(action):
    return f"swing {action[0]:g} degrees each way in {action[1]:g} s, wrist {action[2]:g} times the elbow"


def whip_record(name, action, result, reading):
    target, _, grid = whip_grid()
    angles = whip_motion(*action)
    far = dict(grid)[action]
    path, _ = jaw._record(f"study-{name}", about(name, reading), result, np.arange(len(angles)) / FPS, angles, STICK, WHIP_RIBBON,
                          [(tips_of(angles), colour.PATH_FREE)], marks={"target": (target, [255, 120, 0])},
                          scores={"ribbon end to target, cm": far * 100})
    return path


def whip():
    target, tried, grid = whip_grid()
    action, far = min(grid, key=lambda g: g[1].min())
    # Columbia's other finding: the same action gives different results from a slightly different start.
    angles, spread = whip_motion(*action), []
    tips = tips_of(angles)
    ahead = (target - tips[0]) * [1, 1, 0]
    ahead /= np.linalg.norm(ahead)
    for lean in (-6, -3, 3, 6):
        along = np.cos(np.radians(lean)) * arm.A.down + np.sin(np.radians(lean)) * ahead
        start = tips[0] + np.linspace(0, WHIP_RIBBON, 61)[:, None] * along
        end = simulate(tips, FPS, WHIP_RIBBON, down=arm.A.down, start=start)[:, -1]
        spread.append(float(np.linalg.norm(end - target, axis=1).min()) * 100)
    misses = sorted(g[1].min() * 100 for g in grid)
    result = {"actions tried": f"{tried}, of which {len(grid)} are within the servos' travel, speed and torque and keep the ribbon off the table (on paper)",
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
    return whip_record("whip", action, result, reading), result, reading


def knot():
    _, _, grid = whip_grid()
    by_instant = min(grid, key=lambda g: g[1].min())
    by_average = min(grid, key=lambda g: g[1].mean())
    order_i = [g[0] for g in sorted(grid, key=lambda g: g[1].min())]
    order_a = [g[0] for g in sorted(grid, key=lambda g: g[1].mean())]
    shared = len(set(order_i[:5]) & set(order_a[:5]))
    result = {"best by its closest instant": f"{say(by_instant[0])}: closest {by_instant[1].min() * 100:.1f} cm, average {by_instant[1].mean() * 100:.0f} cm",
              "best by its average": f"{say(by_average[0])}: closest {by_average[1].min() * 100:.1f} cm, average {by_average[1].mean() * 100:.0f} cm",
              "the two scores' five best actions": f"{shared} in common"}
    same = by_instant[0] == by_average[0]
    reading = (f"On a move this simple both scores pick the same best action, and their five best share {shared}. So on paper the choice of score "
               "changes the ranking below the winner, not the winner. Carnegie Mellon's finding came from a harder move, a thrown knot. " if same else
               f"The two scores pick different actions. The one with the best average comes no closer than {by_average[1].min() * 100:.1f} cm, "
               f"where the best instant is {by_instant[1].min() * 100:.1f} cm; their five best share {shared}. ") + \
              ("An average rewards a ribbon that loiters near the target; the instant rewards one that gets there. Keep both in every run's record, "
               "so that the rig can show which one agrees with Jesse's own judgment of a shape.")
    return whip_record("knot", by_average[0], result, reading), result, reading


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
    path, _ = jaw._record("study-casting", about("casting", reading), result, np.arange(len(angles)) / FPS, angles, STICK, RIBBON,
                          [(r["loop"], colour.PATH_FREE)], weight=best[0],
                          lines={"made_up_footage": (seen, colour.READ), "first_guess": (first, colour.CHAIN)},
                          scores={"first guess to footage, mm": tries[0][1], "best try to footage, mm": best[1]})
    return path, result, reading


# --- 5. Denso: named moves chained into one performance ------------------------------------------

def denso():
    notes = about("denso", "the table below has the result; the summary is in docs/research.md.")
    path, shown = jaw.sequence(STICK, ribbon=RIBBON, run_id="study-denso", notes=notes + "\n\n")
    result = {k: str(v) for k, v in shown.items() if k.startswith("part_") or k in ("seconds", "within_joint_limits", "jaw_range_deg", "collision_check")}
    reading = (f"Three named moves chain into one {shown['seconds']:g} s run inside the joints' travel "
               f"(jaw {shown['jaw_range_deg']} degrees of the 42 each way the holder allows); collision check: {shown['collision_check']}. "
               "The circle and spiral exist only because the gripper servo swings the stick. The moves between figures are plain joint moves: "
               "what the ribbon does in them is not planned, and Denso's piece suggests that is where the work is.")
    return path, result, reading


# --- 6. Fly rods: what a bendy stick adds --------------------------------------------------------

def rod():
    q = jaw.motion("sideways", STICK, 150)
    r = jaw.report(q, STICK)
    loop_m = float(np.linalg.norm(np.diff(r["loop"], axis=0), axis=1).sum())
    swings = 2 * r["torque_ok_to_m_s"] / loop_m          # the stick is swung one way and back twice in a figure-eight
    d, tip_mass = 0.004, 0.003                           # the wand's thickness (measured); swivel and ribbon pull at the tip (a guess)
    area, inertia = np.pi * d**2 / 4, np.pi * d**4 / 64
    result = {"how often the figure-eight swings the stick": f"{swings:.1f} times a second at {r['torque_ok_to_m_s']:.1f} m/s"}
    rates = []
    for name, stiffness, density in (("wood", 10e9, 700), ("fibreglass", 40e9, 1900), ("carbon fibre", 120e9, 1600)):
        beam = density * area * STICK
        rate = np.sqrt(3 * stiffness * inertia / (STICK**3 * (tip_mass + 0.24 * beam))) / (2 * np.pi)
        rates.append(rate)
        result[f"if the wand is {name}"] = f"it wobbles at about {rate:.0f} times a second, {rate / swings:.0f} times faster than it is swung"
    reading = (f"Whatever the 30 cm wand is made of, its own wobble ({min(rates):.0f} to {max(rates):.0f} times a second) is far above the "
               f"{swings:.1f} swings a second of the figure-eight, so it acts as a stiff lever: it adds almost no speed and stays predictable. "
               "A fly rod gains its fifth only because the cast is timed to the rod. A sharp stop is quicker than a swing; that was not worked out here. "
               "The wand's material is not known and the tip load is a guess. No recording: there is nothing to watch.")
    return None, result, reading


STUDIES = {
    "tokyo": {"title": "A fast ribbon follows the tip's path", "run": tokyo,
              "who": "University of Tokyo, ribbon (2016) and rope (2013)",
              "links": [("Ribbon paper", "https://www.jstage.jst.go.jp/article/mej/3/6/3_15-00510/_pdf/-char/en"),
                        ("Rope paper", "https://www.jstage.jst.go.jp/article/jrsj/31/6/31_31_628/_pdf"),
                        ("Project page", "http://www.k2.t.u-tokyo.ac.jp/fusion/RibbonManipulation/index-e.html"),
                        ("Review chapter", "https://www.intechopen.com/chapters/66343")],
              "found": "A ribbon moved fast at a steady speed follows the line the tip drew, and a trailing chain predicts it. Shapes held for about 0.4 s "
                       "before gravity took over. Their shapes were drawn at about 1.5 to 3.7 m/s (derived here from ribbon length and stated times).",
              "test": "Our arm draws its 150 cm figure-eight at three speeds. The ribbon as physics.py guesses it (gravity and air, yellow) is compared with "
                      "the pure memory of the tip's path (blue). The score is how far apart they are, as a share of the ribbon's length."},
    "whip": {"title": "Three numbers aim a whip; the same action does not repeat", "run": whip,
             "who": "Columbia, Iterative Residual Policy (2022)",
             "links": [("Paper", "https://ar5iv.labs.arxiv.org/html/2203.00663"), ("Project page", "https://irp.cs.columbia.edu/")],
             "found": "An action of three numbers, one camera watching a flat plane, and an arm with a 50 cm stick were enough to hit targets with a rope's tip. "
                      "A move tuned in simulation missed by 21.6 cm where correcting from results reached 1.3 cm. Small changes at the start changed the result.",
             "test": "A single forward swing set by three numbers (how far, how fast, how much wrist). A grid of 48 is tried against a target, keeping those the "
                     "servos allow and that keep the ribbon off the table. The ribbon here is 0.5 m, so that it hangs clear before the swing. The best is then repeated with the ribbon leaning a few degrees at the start."},
    "knot": {"title": "Score the instant that matters, not the average", "run": knot,
             "who": "Carnegie Mellon, flying knot (2026)",
             "links": [("Paper", "https://arxiv.org/pdf/2602.21302")],
             "found": "A dynamic rope move was learned on hardware within 10 tries from one human demonstration. Weighting every moment equally failed; "
                      "scoring only the key instant worked.",
             "test": "The same grid of swings as the whip test, scored two ways: the closest the ribbon's end comes to the target at any instant, and its "
                     "average distance over the whole run. Do the two scores choose the same action?"},
    "casting": {"title": "A cheap model and a few tries identify the ribbon", "run": casting,
                "who": "Casting an unknown string (2024)",
                "links": [("Paper", "https://arxiv.org/pdf/2401.17082")],
                "found": "Comparing camera footage with a simple string model estimated the string, and targets were reached in one to five tries.",
                "test": "A made-up ribbon, lighter and slipperier than the model's default, stands in for footage (green). The model's one weight number is "
                        "adjusted over six tries to match it. The score is the gap between model and footage."},
    "denso": {"title": "Named moves chained into one performance", "run": denso,
              "who": "FIG. Rhythmic Gymnastics, Denso arm (2015)",
              "links": [("Project write-up", "https://www.creativeapplications.net/project/rhythmic-gymnastics-denso-robotic-arm-and-the-sensibility-of-human-movement/"),
                        ("Denso VS-050-S2", "https://www.densorobotics.com/?p=7634")],
              "found": "Gymnastics ribbon moves were sorted into named routines and five were chained into one performance on an industrial arm, "
                       "with a 600 mm stick and a 4 m ribbon. The speeds used were not found.",
              "test": "A circle over the top, a spiral and the figure-eight in one run, with an eased move between each, checked against joint travel and collisions."},
    "rod": {"title": "What a bendy stick adds", "run": rod,
            "who": "Fly casting: Løvoll and Borger; Anderson (CMU); DLR sprung joint",
            "links": [("The Rod & The Cast", "https://www.sexyloops.com/articles/rodcast.shtml"),
                      ("Casting gyro measurements", "https://publications.ri.cmu.edu/storage/publications/pub_files/pub4/anderson_dean_2006_1/anderson_dean_2006_1.pdf"),
                      ("DLR sprung joint", "https://elib.dlr.de/55371/1/WolfHirzinger-ICRA-StiffnessDesign1131.pdf")],
            "found": "A fly rod's spring gives about a fifth of the tip's speed and its leverage the rest, and only when the stroke is timed to the rod "
                     "(wobble 2 to 6 times a second, stroke about 0.45 s).",
            "test": "A beam estimate of how fast the measured wand (4 mm across, 300 mm long) wobbles on its own, for three materials it might be, "
                    "against how often the figure-eight swings it."},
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


def about(name, reading):
    s = STUDIES[name]
    ribbon = WHIP_RIBBON if name in ("whip", "knot") else RIBBON
    return (f"**{s['title']}**\n\n**Research:** {s['who']}. {s['found']}\n\n**Our test:** {s['test']}\n\n**Reading:** {reading}\n\n"
            f"Stick {STICK * 100:g} cm, ribbon {ribbon:g} m (length not chosen yet), arm on a table.")


def write_page(done):
    out = ["# Ribbon: the research, and a test for each piece", "",
           "Written by `ribbon/studies.py`; run it again to refresh the numbers. To watch the recordings: `python ribbon/studies.py --show`.", "",
           "**Everything here is on paper.** The arm is the public SO-101 model with the maker's servo figures, the stick holder is the second one as drawn "
           "(not printed), and the ribbon is a physics guess that has not been compared with a real ribbon. Each test takes one finding from the research and "
           f"asks the same thing of our set-up: a {STICK * 100:g} cm stick (measured) and a {RIBBON:g} m ribbon (length not chosen yet). "
           "A result says what to expect and what to check on the rig.", "",
           "How each research figure was come by (measured by them, stated, or derived here) is in [ribbon-test-plan.md](ribbon-test-plan.md) and "
           "[ribbon-speed-notes.md](ribbon-speed-notes.md).", ""]
    for name, s in STUDIES.items():
        d = done.get(name)
        out += [f"## {s['title']}", "", f"**Research:** {s['who']}. {s['found']} " + ", ".join(f"[{t}]({u})" for t, u in s["links"]) + ".", "",
                f"**Our test:** {s['test']}", ""]
        if not d:
            out += ["Not run yet.", ""]
            continue
        out += [f"**Reading:** {d['reading']}", "", "| | |", "| --- | --- |"] + [f"| {k} | {v} |" for k, v in d["result"].items()]
        out += ["", f"Recording: `runs/{d['recording']}` (made by `python ribbon/studies.py {name}`)." if d["recording"] else "No recording.", ""]
    out += ["## Also referred to, with no test here", ""]
    out += [f"- **{f'[{t}]({u})' if u else t}.** {note}" for t, u, note in ALSO]
    PAGE.write_text("\n".join(out) + "\n")


# --- showing the recordings beside the research ---------------------------------------------------

VIEWER, FILES = 9092, 8766   # ports, on this computer only


class Files(http.server.SimpleHTTPRequestHandler):
    """Serves runs/ to the Rerun viewer in the browser, which will only load a recording it is allowed to read."""

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", f"http://127.0.0.1:{VIEWER}")
        super().end_headers()

    def log_message(self, *args):
        pass


def show():
    done = json.loads((RUNS / "studies.json").read_text()) if (RUNS / "studies.json").exists() else {}
    if not any(d["recording"] for d in done.values()):
        sys.exit("no recordings yet: run  python ribbon/studies.py  first")
    cards = []
    for name, s in STUDIES.items():
        d = done.get(name)
        if not d:
            continue
        rows = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in d["result"].items())
        links = " · ".join(f'<a href="{u}" target="_blank" rel="noopener">{t}</a>' for t, u in s["links"])
        button = f'<button data-rrd="{d["recording"]}">Show the recording</button>' if d["recording"] else "<em>No recording: a table only.</em>"
        cards.append(f'<article id="{name}"><h2>{s["title"]}</h2><p class="who">{s["who"]} · {links}</p><p><b>Research.</b> {s["found"]}</p>'
                     f'<p><b>Our test.</b> {s["test"]}</p><p><b>Reading.</b> {d["reading"]}</p><table>{rows}</table>{button}</article>')
    also = "".join(f"<li><b>{f'<a href={chr(34)}{u}{chr(34)} target={chr(34)}_blank{chr(34)} rel={chr(34)}noopener{chr(34)}>{t}</a>' if u else t}.</b> {note}</li>"
                   for t, u, note in ALSO)
    page = (ROOT / "ribbon" / "studies_page.html").read_text()
    page = page.replace("<!--CARDS-->", "\n".join(cards)).replace("<!--ALSO-->", also)
    page = page.replace("VIEWER_PORT", str(VIEWER)).replace("FILES_PORT", str(FILES))
    (RUNS / "research.html").write_text(page)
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
    ap.add_argument("--list", action="store_true", help="list the tests")
    ap.add_argument("--show", action="store_true", help="open the page that shows each recording beside its research")
    args = ap.parse_args()
    if args.list:
        for name, s in STUDIES.items():
            print(f"{name:<9}{s['title']}  ({s['who']})")
        return
    if args.show:
        return show()
    unknown = [n for n in args.names if n not in STUDIES]
    if unknown:
        sys.exit(f"no test called {', '.join(unknown)}; see --list")
    arm.use("so101")
    jaw.use_holder("v2")
    RUNS.mkdir(exist_ok=True)
    record = RUNS / "studies.json"
    done = json.loads(record.read_text()) if record.exists() else {}
    for name in args.names or list(STUDIES):
        print(f"\n== {name}: {STUDIES[name]['title']}")
        path, result, reading = STUDIES[name]["run"]()
        done[name] = {"recording": path.name if path else None, "result": result, "reading": reading}
        for k, v in result.items():
            print(f"  {k}: {v}")
        print(f"  Reading: {reading}")
        record.write_text(json.dumps(done, indent=2))
    write_page(done)
    print(f"\nwrote {PAGE}")


if __name__ == "__main__":
    main()
