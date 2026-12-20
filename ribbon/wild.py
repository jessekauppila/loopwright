"""Wild patterns on the arm, on paper: a drifting figure-eight, a calligraphy stroke, a kolam loop, a storm, a ball.

    python ribbon/wild.py                  work out every pattern and set-up, and add them to the local page
    python ribbon/wild.py kolam storm      only these
    python ribbon/studies.py --show        open the page

Each pattern is a line for the stick tip and a speed along it. The line is laid
over the dome the tip sweeps, the joints are solved to follow it, and the peak
speed is raised until a servo runs out. The physics ribbon is then compared
with the memory of the tip's path, the same score the Tokyo test uses.

The gripper servo is given half its torque, because LeRobot runs it that way.
studies.py gives it all of it, so speeds here are a little more careful.

Results go to runs/wild.json, which studies.py reads when it writes the page.
Nothing here was measured. See docs/ribbon-limits.md for what each is for.
"""
import os

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_k, "1")   # each set-up gets a process of its own

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import arm
import colours as colour
import jaw
import studies
from physics import gap_mm, simulate

RAMP, WAIT, HOLD = 0.6, 0.3, 1.0   # seconds: easing in and out, still before, still after
MARGIN = 0.9                       # shown at this share of the fastest the servos allow
SETUPS = [(0.3, False), (0.6, False), (0.3, True), (0.6, True)]
ARM_RADIUS = 0.04                  # the arm taken as a tube this thick, for the ribbon running into it
RATED = 10 * 9.81 / 100            # N m: the maker's rated load for the ST3215 at 12 V, taken as what it can give for long
WIND = 90                          # degrees the base turns each way while the ball is wound: half a turn in all covers it
LOOPS = 6                          # times round the drifting figure-eight: it lifts from the 2nd to the 4th, and the 5th is judged


# --- the lines: (points in the flat, widest 1 across; speed along it, 1 at the fastest) -----------

def _widest_one(p):
    p = p - (p.max(axis=0) + p.min(axis=0)) / 2
    return p / np.ptp(p, axis=0).max()


def calligraphy(n=1500, curl=1.25 * np.pi, slowest=0.25):
    """One brush stroke: a slow curl, a fast straight sweep, a slow curl the other way."""
    u = np.linspace(-1, 1, n)
    heading = curl * u**2
    step = np.stack([np.cos(heading), np.sin(heading)], axis=1)
    p = np.vstack([[0, 0], np.cumsum((step[1:] + step[:-1]) / 2, axis=0)])
    a = np.arctan2(*(p[-1] - p[0])[::-1])     # lay it along x, the way the arm swings furthest
    p = p @ np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    return _widest_one(p), slowest + (1 - slowest) * np.cos(np.pi * u / 2) ** 2


def kolam(n=1500, laps=2, loop=0.7, dots=4):
    """One line with a loop round each of `dots` dots, crossing itself between them. Even speed.
    A larger `loop` makes larger loops and gentler turns."""
    t = np.linspace(0, 2 * np.pi * laps, n * laps)
    z = np.exp(1j * t) + loop * np.exp(-1j * (dots - 1) * t)
    return _widest_one(np.stack([z.real, z.imag], axis=1)), np.ones(len(t))


def storm(n=2500, turns=4, eye=0.2, travel=0.6):
    """A storm crossing the dome: it winds in to its eye as it goes, faster the closer in."""
    u = np.linspace(0, 1, n)
    r = eye**u                                 # an even tightening each turn
    a = 2 * np.pi * turns * u
    p = np.stack([r * np.cos(a) + travel * (u - 0.5) * 2, r * np.sin(a)], axis=1)
    return _widest_one(p), np.sqrt(eye / r)


# --- from a line to joint angles ------------------------------------------------------------------

def on_dome(flat, stick):
    """Lay a flat line (metres) over the dome, its middle straight above the base. Returns (points, start pose)."""
    q0 = jaw.top_pose(stick, 40, jaw.rolls()[1])
    top, shoulder = jaw.tip(q0, stick), arm.A.link_frames(q0[:5])[1][:3, 3]
    centre = np.array([top[0], top[1], shoulder[2]])
    radius = top[2] - shoulder[2]
    far = np.linalg.norm(flat, axis=1)
    ang = far / radius
    unit = flat / np.maximum(far, 1e-12)[:, None]
    return centre + radius * np.column_stack([np.sin(ang)[:, None] * unit, np.cos(ang)]), q0


def inside(q):
    lim = jaw.limits()
    return bool(((q >= lim[:, 0] - 1e-6) & (q <= lim[:, 1] + 1e-6)).all())


def solve(line, stick, widest):
    """The largest size up to `widest` (metres) the joints can follow, and the angles along it."""
    size, free = widest, [1, 2, 3, 5]
    rough = line[np.linspace(0, len(line) - 1, 200).astype(int)]
    while size > 0.1:
        # A quick look at 200 points first: most sizes that cannot be followed fail within a few of them.
        pts, q0 = on_dome(rough * size, stick)
        q, reached = q0.copy(), True
        for x in pts:
            for _ in range(20):
                err = x - jaw.tip(q, stick)
                if np.linalg.norm(err) < 1e-6:
                    break
                q[free] += np.clip(np.linalg.pinv(jaw.jacobian(q, stick)[:, free]) @ err, -0.2, 0.2)
            else:
                reached = False
                break
        if not reached:
            size = round(size - 0.05, 3)
            continue
        pts, q0 = on_dome(line * size, stick)
        # There and back, so that jaw.follow (which closes its lines) can be used for a line with two ends.
        q, miss = jaw.follow(np.vstack([pts, pts[-2::-1]]), q0, stick)
        q = q[:len(pts)]
        if miss < 1e-4 and inside(q):
            return size, q
        size = round(size - 0.05, 3)
    raise ValueError("the joints cannot follow this pattern at any size over 10 cm")


# --- timing ---------------------------------------------------------------------------------------

class Run:
    """A line of joint angles with a speed along it, which can be played at any peak speed."""

    def __init__(self, q, pace, stick, samples=3000):
        tips = np.array([jaw.tip(a, stick) for a in q])
        arc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(tips, axis=0), axis=1))])
        self.stick, self.length = stick, float(arc[-1])
        self.s = np.linspace(0, arc[-1], samples)
        self.q = np.column_stack([np.interp(self.s, arc, c) for c in q.T])
        for _ in range(6):   # light smoothing, so the sampling is not read as acceleration
            self.q[1:-1] = (self.q[:-2] + 2 * self.q[1:-1] + self.q[2:]) / 4
        self.pace = np.interp(self.s, arc, pace)
        self.dq, self.ddq = np.gradient(self.q, self.s, axis=0), None
        self.ddq = np.gradient(self.dq, self.s, axis=0)
        self.dpace = np.gradient(self.pace, self.s)

    def at(self, peak, fps):
        """(times, angles, joint speeds, joint accelerations, tip speed, distance gone), easing in and out of rest."""
        slow = 1 / (peak * self.pace)
        clock = np.concatenate([[0.0], np.cumsum((slow[1:] + slow[:-1]) / 2 * np.diff(self.s))])
        ramp = min(RAMP, 0.9 * clock[-1])
        moving = clock[-1] + ramp            # each ramp covers half of what it would at full pace
        t = np.arange(int(np.ceil((WAIT + moving + HOLD) * fps)) + 1) / fps
        m = np.clip(t - WAIT, 0, moving)
        # How far the pattern's own clock has run: a smooth start, steady, a smooth stop.
        rise = lambda x: x**3 - x**4 / 2
        x, y = np.clip(m / ramp, 0, 1), np.clip((moving - m) / ramp, 0, 1)
        gone = np.where(m < ramp, ramp * rise(x), np.where(m > moving - ramp, clock[-1] - ramp * rise(y), m - ramp / 2))
        ease = np.minimum(x * x * (3 - 2 * x), y * y * (3 - 2 * y))
        dease = np.where(m < ramp, 6 * x * (1 - x), np.where(m > moving - ramp, -6 * y * (1 - y), 0.0)) / ramp
        s = np.interp(gone, clock, self.s)
        pick = lambda a: np.column_stack([np.interp(s, self.s, c) for c in a.T])
        pace, dpace = np.interp(s, self.s, self.pace), np.interp(s, self.s, self.dpace)
        v = peak * pace * ease
        a = peak * (dpace * v * ease + pace * dease)
        q1 = pick(self.dq)
        return t, pick(self.q), q1 * v[:, None], pick(self.ddq) * (v**2)[:, None] + q1 * a[:, None], v, s

    def steady(self, peak, t):
        """Which of these times are at full pace: not easing in, easing out or still."""
        slow = 1 / (peak * self.pace)
        lasts = float(((slow[1:] + slow[:-1]) / 2 * np.diff(self.s)).sum())
        ramp = min(RAMP, 0.9 * lasts)
        return (t >= WAIT + ramp) & (t <= WAIT + lasts)

    def strain(self, peak, strength=1.0, fps=120):
        """The largest share of what it can give that any servo is asked for, and which servo. Over 1 is too much."""
        _, q, dq, ddq, _, _ = self.at(peak, fps)
        speed, torque = jaw.speeds()
        speed, torque = np.asarray(speed, float) * strength, np.array(torque, float) * strength
        torque[5] *= 0.5                     # LeRobot runs the gripper servo at half torque
        have = torque * np.clip(1 - np.abs(dq) / speed, 1e-6, None)
        used = np.abs(jaw.torques(q, dq, ddq, self.stick)) / have
        return float(used.max()), jaw.NAMES[int(used.max(axis=0).argmax())]

    def fastest(self, strength=1.0):
        """The highest peak speed the servos allow at a share of the maker's figures, and the servo that runs out."""
        lo, hi, joint = 0.0, 12.0, "-"
        if self.strain(0.05, strength)[0] > 1:
            return 0.0, self.strain(0.05, strength)[1]
        for _ in range(14):
            mid = (lo + hi) / 2
            used, j = self.strain(mid, strength)
            if used > 1:
                hi, joint = mid, j
            else:
                lo = mid
        return lo, joint

    def load(self, peak):
        """Each servo's average (root mean square) torque at full pace, as a share of its rated load. Heat goes with this."""
        t, q, dq, ddq, _, _ = self.at(peak, 60)
        on = self.steady(peak, t)
        return np.sqrt((jaw.torques(q[on], dq[on], ddq[on], self.stick) ** 2).mean(axis=0)) / RATED

    def lasting(self, top):
        """The highest peak speed up to `top` that keeps every servo's average torque within its rated load."""
        lo, hi = 0.0, top
        if self.load(top).max() <= 1:
            return top
        for _ in range(10):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if self.load(mid).max() <= 1 else (lo, mid)
        return lo


# --- what the ribbon does -------------------------------------------------------------------------

def through_arm(cloth, angles):
    """Which frames have the ribbon inside the arm, taken as a tube through its joints (the stick is left out)."""
    hit = np.zeros(len(angles), bool)
    for i, q in enumerate(angles):
        pts = np.array([np.zeros(3)] + [f[:3, 3] for f in arm.A.link_frames(q[:5])] + [jaw.jaw_frame(q)[:3, 3]])
        a, ab = pts[:-1], np.diff(pts, axis=0)
        rel = cloth[i][:, None] - a
        t = np.clip((rel * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12), 0, 1)
        hit[i] = (np.linalg.norm(rel - t[..., None] * ab, axis=-1) < ARM_RADIUS).any()
    return hit


def path_colours(run):
    mix = run.pace[:-1, None] / run.pace.max()
    return ((1 - mix) * np.array(colour.PATH_SLOW) + mix * np.array(colour.PATH_FREE)).astype(int)


def play(name, run, size_text, extra=None, ribbon=None):
    """Find the speed, work out the ribbon, write the recording. Returns the entry for the page."""
    stick, hung = studies.STICK, studies.HUNG
    top, joint = run.fastest()
    half, _ = run.fastest(0.5)
    if top < 0.1:
        raise ValueError(f"the {joint} servo cannot drive this pattern")
    peak = round(MARGIN * top, 2)
    t, angles, _, _, v, s = run.at(peak, 60)
    tips = np.array([jaw.tip(a, stick) for a in angles])
    length = ribbon or studies.short_ribbon()
    cloth, trail = simulate(tips, 60, length, down=arm.A.down), studies.memory(tips, length)
    load = run.load(peak)
    gap = gap_mm(cloth, trail) / (length * 1000) * 100
    full = run.steady(peak, t)
    moving = full & (s > min(length, run.length / 2))   # at full pace, with the start forgotten
    hit = through_arm(cloth, angles)[moving].mean() * 100
    low, low_after = cloth[full][:, :, 2].min() * 100, cloth[t > t[full][-1]][:, :, 2].min() * 100
    mean, worst = float(gap[moving].mean()), float(gap[moving].max())
    result = {"size": size_text,
              "fastest the servos allow": f"{top:.1f} m/s at the peak, the {joint.replace('_', ' ')} servo running out first (estimate)",
              "if the servos give half the maker's figures": f"{half:.1f} m/s" if half >= 0.05 else "cannot be driven",
              "shown at": f"{peak:.1f} m/s at the fastest point, {v[full].min():.1f} at the slowest",
              "average torque": f"{load.max() * 100:.0f}% of the rated load, in the {jaw.NAMES[int(load.argmax())].replace('_', ' ')} servo" + (": too hot to keep up for long (estimate)" if load.max() > 1 else " (estimate)"),
              "ribbon from the tip's path": f"{mean:.0f}% of its length on average, {worst:.0f}% at worst (the test sheet's mark is 20%)",
              "ribbon's length against the line": f"{length:g} m of ribbon on {run.length:.1f} m of line",
              "ribbon passes through the arm": f"in {hit:.0f}% of the frames",
              f"ribbon's nearest to the {studies.surface()}": (f"{low:.0f} cm" if low > 0 else "it goes through it") + " while drawing, " + (f"{low_after:.0f} cm" if low_after > 0 else "but it falls through it") + " as the arm stops"}
    reading = (f"The ribbon {'keeps' if mean <= 20 else 'does not keep'} to the line on paper: {mean:.0f}% of its length away on average, "
               f"against a mark of 20%. ")
    if hit > 5:
        reading += f"It passes through the arm in {hit:.0f}% of the frames, so on a real arm it would catch. "
    if low <= 2:
        reading += f"It also reaches the {studies.surface()}. "
    elif low_after <= 2:
        reading += f"It falls onto the {studies.surface()} when the arm stops. "
    if extra:
        more, text = extra(run, peak, cloth, trail, s, length)
        result |= more
        reading += text
    reading += "This is a model that has not been compared with a real ribbon."
    s_ = PATTERNS[name]
    about = (f"**{s_['title']}**\n\n**From:** {s_['who']}. {s_['found']}\n\n**Our test:** {s_['test']}\n\n**Reading:** {reading}\n\n"
             f"Stick {stick * 100:g} cm, ribbon {length:g} m, arm {'hung upside down' if hung else 'on a table'}. "
             "The path runs from purple where it is slow to cyan where it is fast.")
    line = np.array([jaw.tip(a, stick) for a in run.q])
    path, _ = jaw._record(f"wild-{name}-{studies.key(stick, hung)}", about, result, t, angles, stick, length, [(line, path_colours(run))],
                          lines={"path_memory": (trail, colour.MEMORY)},
                          scores={"ribbon from the tip's path, % of length": gap, "tip speed, m/s": v})
    verdict = "keeps to the line" if mean <= 20 else "strays from the line"
    catch = "; catches on the arm" if hit > 5 else ""
    return path, result, reading, f"{verdict} ({mean:.0f}% apart) at {peak:.1f} m/s{catch}"


def drawn(name, line, pace, widest):
    stick = studies.STICK
    size, q = solve(line, stick, widest)
    note = "" if np.isclose(size, widest) else f" (a {widest * 100:.0f} cm one is past a joint's travel)"
    return play(name, Run(q, pace, stick), f"{size * 100:.0f} cm at its widest{note}")


# --- the drifting figure-eight --------------------------------------------------------------------

def eights(stick, folds, size, loops=LOOPS, per_loop=720):
    """The figure-eight gone round `loops` times while the arm's fold goes from folds[0] to folds[1] degrees.
    Unfolding carries the whole figure away from the base without changing its shape much."""
    steps = np.linspace(*folds, 5) if folds[0] != folds[1] else np.array([folds[0]])
    each = np.array([jaw.motion("sideways", stick, size, fold=f, per_loop=per_loop) for f in steps])
    n = loops * per_loop + 1
    x = np.linspace(0, 1, n)
    rise = np.clip((x * loops - 1) / (loops - 3), 0, 1)   # from the end of the first loop, done with two to go
    rise = rise * rise * (3 - 2 * rise) * (len(steps) - 1)
    lo = np.minimum(rise.astype(int), max(len(steps) - 2, 0))
    hi = np.minimum(lo + 1, len(steps) - 1)
    part, where = (rise - lo)[:, None], np.arange(n) % per_loop
    return each[lo, where] * (1 - part) + each[hi, where] * part


def loop_ends(run, q, loops=LOOPS):
    """How far along the line each loop starts, and where the last ends."""
    tips = np.array([jaw.tip(a, run.stick) for a in q])
    arc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(tips, axis=0), axis=1))])
    return arc[np.linspace(0, len(q) - 1, loops + 1).astype(int)]


def drift():
    stick, hung = studies.STICK, studies.HUNG
    folds = (25, 55) if hung else (55, 25)        # both lift the figure: a hung arm folds up, one on a table unfolds
    for size in (150, 120, 90):
        try:
            moved, still = eights(stick, folds, size), eights(stick, (folds[0],) * 2, size)
        except ValueError:
            continue
        if inside(moved) and inside(still):
            break
    else:
        raise ValueError("no figure-eight from 90 to 150 cm stays inside the joints' travel through the whole lift")
    up = -arm.A.down

    def compare(run, peak, cloth, trail, s, length):
        """Where the ribbon is against the place the figure started from, with the lift and without it."""
        plain = Run(still, np.ones(len(still)), stick)
        _, a0, _, _, _, s0 = plain.at(peak, 60)
        tips0 = np.array([jaw.tip(a, stick) for a in a0])
        cloth0, trail0 = simulate(tips0, 60, length, down=arm.A.down), studies.memory(tips0, length)
        # Loops counted by the path's own angle, so that a lifted loop is compared with the same part of a plain one.
        turn = lambda d, r, k: (d >= r.loop_at[k]) & (d < r.loop_at[k + 1])
        for r in (run, plain):
            r.loop_at = loop_ends(r, moved if r is run else still)
        last, second = lambda d, r: turn(d, r, LOOPS - 2), turn(s0, plain, 1)
        meant = (trail0[last(s0, plain)] @ up).mean()
        sag0 = (meant - (cloth0[last(s0, plain)] @ up).mean()) * 100
        early = ((trail0[second] - cloth0[second]) @ up).mean() * 100
        sag1 = (meant - (cloth[last(s, run)] @ up).mean()) * 100
        lift = ((trail[last(s, run)] @ up).mean() - meant) * 100
        more = {"ribbon's average height without the lift": f"{sag0:.0f} cm below where the figure is drawn ({early:.0f} cm in the second loop)",
                "lift": f"{lift:.0f} cm",
                "ribbon's average height with the lift": f"{abs(sag1):.0f} cm {'below' if sag1 > 0 else 'above'} where the figure was first drawn"}
        steady = abs(sag0 - early) < 2
        text = (f"Without the lift the ribbon rides {sag0:.0f} cm below the figure; with it, {abs(sag1):.0f} cm {'below' if sag1 > 0 else 'above'}. " +
                ("In the model the sag settles and does not grow from loop to loop, so one lift may be enough and the figure need not keep climbing. "
                 if steady else "In the model the sag changes from loop to loop. "))
        return more, text

    return play("drift", Run(moved, np.ones(len(moved)), stick), f"{size} cm long, {LOOPS} times round", compare)


# --- the ball -------------------------------------------------------------------------------------

def wound(stick, size, turns=12, wind=WIND, per_loop=720):
    """A figure-eight through the top of the ball, gone round `turns` times while the base slowly turns from
    -wind to +wind degrees, so that its loops fan out over the whole ball like thread."""
    one = jaw.motion("sideways", stick, size, per_loop=per_loop)
    q = np.vstack([one[:-1]] * turns + [one[:1]])
    q[:, 0] += np.radians(wind) * np.linspace(-1, 1, len(q))
    return q


def petals(stick, size, each=3, sweeps=4, per_loop=720):
    """Large petals through the top of the ball: the figure-eight gone round `each` times (two petals a time) while the
    base sweeps slowly across, then the same on the way back. Four petals square to each other need the base to swing
    90 degrees between them, which holds the arm to about 1.4 m/s; one slow sweep does not."""
    one = jaw.motion("sideways", stick, size, per_loop=per_loop)
    q = np.vstack([one[:-1]] * (each * sweeps) + [one[:1]])
    u = np.arange(len(q)) / (per_loop * each)
    # There and back at an even pace, with the corners rounded where the base turns round.
    sweep = np.arcsin(0.97 * np.sin(np.pi * (u - 0.5))) / np.arcsin(0.97)
    q[:, 0] += np.radians(WIND) * (1 - 1 / (2 * each)) * sweep
    return q


def flower():
    stick = studies.STICK
    size = largest_ball(stick)
    q = petals(stick, size)
    if not inside(q):
        raise ValueError("the petals leave the joints' travel")
    return play("flower", Run(q, np.ones(len(q)), stick, samples=12000), f"six petals to a sweep, {size} cm from tip to tip, four sweeps")


def largest_ball(stick, sizes=(250, 225, 200, 175, 150, 125, 100), **how):
    """The largest figure-eight that can be wound right round inside the joints' travel, the stick tip 15 cm clear."""
    for size in sizes:
        try:
            q = wound(stick, size, turns=2, **how)
        except ValueError:
            continue
        if inside(q) and min(jaw.tip(a, stick)[2] for a in q[::10]) > 0.15:
            return size
    raise ValueError("no figure-eight over a metre long can be wound right round")


def covered(points, stick, near=0.1, n=1500):
    """The share of the upper half of the tip's ball that has any of these points within `near` metres."""
    q0 = jaw.top_pose(stick, 40, jaw.rolls()[1])
    top, shoulder = jaw.tip(q0, stick), arm.A.link_frames(q0[:5])[1][:3, 3]
    k = np.arange(n) + 0.5
    z, turn = k / n, np.pi * (1 + 5**0.5) * k
    ball = np.column_stack([np.sqrt(1 - z * z) * np.cos(turn), np.sqrt(1 - z * z) * np.sin(turn), z])
    ball = np.array([top[0], top[1], shoulder[2]]) + (top[2] - shoulder[2]) * ball
    return float(np.mean([(np.linalg.norm(points - b, axis=1) < near).any() for b in ball]))


def sphere():
    stick = studies.STICK
    size = largest_ball(stick)
    q = wound(stick, size)

    def how_full(run, peak, cloth, trail, s, length):
        line = np.array([jaw.tip(a, stick) for a in run.q[::4]])
        drew, ribbon = covered(line, stick), covered(cloth[:, ::6].reshape(-1, 3), stick)
        return ({"upper half of the ball covered": f"{drew * 100:.0f}% by the tip, {ribbon * 100:.0f}% by the ribbon (within 10 cm)"},
                f"In one winding the tip passes within 10 cm of {drew * 100:.0f}% of the upper half of the ball, and the ribbon {ribbon * 100:.0f}%. ")

    run = Run(q, np.ones(len(q)), stick, samples=9000)
    return play("sphere", run, f"a {size} cm figure-eight, 12 times round while the base turns {2 * WIND} degrees", how_full)


PATTERNS = {
    "drift": {
        "title": "A figure-eight that climbs to make up for its sag", "short": "Drifting figure-eight", "run": drift,
        "who": "Jesse, Dec 2", "links": [],
        "found": "If the whole figure moves slightly as it is drawn, the ribbon may look aloft even though it is sinking.",
        "test": f"The figure-eight is drawn {LOOPS} times while the arm slowly lifts it, by unfolding on a table or folding up when hung. "
                "The ribbon's average height in the fifth loop is compared with the same loop drawn without the lift."},
    "calligraphy": {
        "title": "A brush stroke: slow, fast, slow", "short": "Calligraphy stroke",
        "run": lambda: drawn("calligraphy", *calligraphy(), 1.5 * studies.STICK),
        "who": "Calligraphy, from the pattern library", "links": [],
        "found": "A brush stroke changes speed as it goes, which a figure drawn at one speed lacks.",
        "test": "One S-shaped stroke with a curl at each end, four times faster through the middle than in the curls. "
                "Does the ribbon droop in the slow curls?"},
    "kolam": {
        "title": "One line looped round four dots", "short": "Kolam loop",
        "run": lambda: drawn("kolam", *kolam(), 1.0 * studies.STICK),
        "who": "Kolam, South Indian threshold drawings, from the pattern library", "links": [],
        "found": "A kolam is often a single unbroken line looping round a grid of dots.",
        "test": "A simple four-loop line in the manner of a kolam, not a copy of a traditional one, drawn twice at an even speed. "
                "How small can the turns be before the ribbon stops following them?"},
    "trefoil": {
        "title": "A kolam with three large loops", "short": "Kolam, three large loops",
        "run": lambda: drawn("trefoil", *kolam(loop=1.6, dots=3), round(0.7 * studies.STICK, 2)),
        "who": "Jesse, Dec 19, after the four-dot kolam proved too slow", "links": [],
        "found": "The four-dot kolam has turns a few centimetres across, and the arm slows to about 1 m/s for them.",
        "test": "The same kind of line with three loops, each much larger, drawn twice. It is kept to 0.7 of the stick's length: any larger and it runs "
                "close to the end of a joint's travel, which slows the arm again."},
    "flower": {
        "title": "Six large petals through the top of the ball", "short": "Six-petal flower", "run": flower,
        "who": "Jesse, Dec 19: fewer, larger loops", "links": [],
        "found": "Circles and kolams are slow because the base cannot help with them. Swings through the top of the ball are fast.",
        "test": "The looped line redrawn as swings: each petal starts and ends at the top of the ball, and the base sweeps slowly "
                "across while six are drawn, then back."},
    "sphere": {
        "title": "Winding a ball in the air", "short": "Painting a sphere", "run": sphere,
        "who": "Jesse: swing the arm around so that we are painting out a sphere", "links": [],
        "found": "With the arm pointing straight up, the stick's tip already moves on a ball around the shoulder.",
        "test": "The largest figure-eight the joints allow, crossing at the top of the ball, while the base slowly turns half a turn. "
                "Each loop lands beside the last, like thread on a ball."},
    "storm": {
        "title": "A storm crossing the dome", "short": "Weather spiral",
        "run": lambda: drawn("storm", *storm(), 1.2 * studies.STICK),
        "who": "Weather patterns on the globe, from the pattern library", "links": [],
        "found": "Storms are flows on a sphere, and the stick tip already moves on one.",
        "test": "A spiral that winds in to its eye in four turns while it travels across the dome, speeding up as it tightens. "
                "It is an invented storm, not one taken from weather data."},
}


# --- running and adding to the page ---------------------------------------------------------------

def one(job):
    name, stick, hung = job
    studies.setup(stick, hung)
    run = {"key": studies.key(stick, hung), "label": studies.label(stick, hung), "stick_cm": stick * 100, "hung": hung,
           "recording": None, "result": {}, "reading": "", "headline": "", "failed": ""}
    try:
        path, run["result"], run["reading"], run["headline"] = PATTERNS[name]["run"]()
        run["recording"] = path.name
    except ValueError as stop:
        run["failed"] = str(stop)
    return name, run


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("names", nargs="*", help=f"which patterns (default: all of {', '.join(PATTERNS)})")
    names = ap.parse_args().names or list(PATTERNS)
    unknown = [n for n in names if n not in PATTERNS]
    if unknown:
        sys.exit(f"no pattern called {', '.join(unknown)}; there are {', '.join(PATTERNS)}")
    studies.RUNS.mkdir(exist_ok=True)
    kept = studies.RUNS / "wild.json"
    done = {s["name"]: s["setups"] for s in json.loads(kept.read_text())} if kept.exists() else {}
    for n in names:
        done[n] = []
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        for name, run in pool.map(one, [(n, *s) for n in names for s in SETUPS]):
            done[name].append(run)
            print(f"{name}, {run['label']}: {run['failed'] or run['headline']}", flush=True)
    out = [{"name": n, "kind": "pattern", **{k: p[k] for k in ("title", "short", "who", "links", "found", "test")}, "setups": done[n]}
           for n, p in PATTERNS.items() if n in done]
    kept.write_text(json.dumps(out, indent=2))
    record = studies.RUNS / "studies.json"
    studies.write_html(json.loads(record.read_text()) if record.exists() else {})
    print(f"wrote {kept} and {studies.RUNS / 'research.html'}")


if __name__ == "__main__":
    main()
