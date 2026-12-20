"""A cat's cradle on six posts that stand in for a person's two hands, and two pairs of pegs that take it.

One closed loop, in MuJoCo, with string catching on string. Metres. x runs from hand to hand, the two takers work from
-y and +y, z is up. Each hand is two posts (the string goes round its back one and a half times) and a middle finger;
each middle finger holds the strand that crossed the other palm. That makes two crossings, one on each taker's side.
The hands slide along x and pull apart with a steady force, so they give when the takers need string, as a person's would.
A weak spring keeps the pair of them centred, as a person holds a figure in front of themselves.

    python string/cradle.py             the take at several angles, 21 runs each, with friction and aim varied
"""
import collections
import datetime
import itertools
import json
import pathlib
from multiprocessing import Pool

import mujoco
import numpy as np

H = 0.0005
R, POST = 0.001, 0.004              # string and post radius
W, DEEP, FINGER = 0.090, 0.050, 0.075   # posts at x = +-W, y = +-DEEP; middle fingers at x = -+FINGER
LOW, MID, TOP = 0.0, 0.030, 0.036   # heights: the side strings, and the two middle-finger loops
SEG = 0.008
PALM = 0.010                        # a ball at the root of each middle finger, where the palm is: without it the loop can be dragged off below
PEG = 0.056                         # peg showing in front of its carriage
PAST = 0.018                        # how far the peg's tip reaches past the point that is steered
KG_M = 0.02
CENTRED = '<tendon><fixed name="centred" stiffness="300" damping="5" springlength="0"><joint joint="handL" coef="1"/><joint joint="handR" coef="-1"/></fixed></tendon>'
PEGS = ("near0", "near1", "far0", "far1")
STRANDS = {"near": ((.18, .32), (.55, .72)), "far": ((.04, .18), (.68, .82))}     # where the crossings are, as shares of the loop


def path():
    """The loop's centre line, as waypoints."""
    o = POST + R + 0.0007
    c = 0.7071 * o

    def back(s, y, z0, z1, out):    # round the back of hand s from y to -y
        y_ = np.sign(y)
        return [(s * W, y + y_ * o, z0), (s * (W + c), y + y_ * c, z0), (s * (W + o), y, z0), (s * (W + o + out), 0, (z0 + z1) / 2),
                (s * (W + o), -y, z1), (s * (W + c), -y - y_ * c, z1), (s * W, -y - y_ * o, z1)]

    def finger(s, y, z):            # round the middle finger of hand s
        return [(s * FINGER, y * o, z), (s * (FINGER + c), y * c, z), (s * (FINGER + o), 0, z), (s * (FINGER + c), -y * c, z), (s * FINGER, -y * o, z)]
    return np.array([*back(1, -DEEP, LOW, MID, 0), *finger(-1, 1, MID), *back(1, -DEEP, MID, LOW, 0.0035),
                     *back(-1, DEEP, LOW, TOP, 0), *finger(1, -1, TOP), *back(-1, DEEP, TOP, LOW, 0.0035)])


def resample(p):
    p = np.vstack([p, p[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    n = round(s[-1] / SEG)
    u = np.linspace(0, s[-1], n, endpoint=False)
    return np.c_[[np.interp(u, s, p[:, k]) for k in range(3)]].T, s[-1]


def capsule(name, a, b, r, rgba, soft, mass=0.005, touch='contype="2" conaffinity="1"'):
    return (f'<geom name="{name}" type="capsule" size="{r}" fromto="{" ".join(f"{v:.5f}" for v in (*a, *b))}" rgba="{rgba}" mass="{mass}" {touch} {soft}/>')


def soft(mu):
    return f'friction="{mu}" solref="{2 * H} 1" solimp=".99 .99 .001"'


def string_xml(mu, catch=True, lift=0.0):
    pts, length = resample(path() + [0, 0, lift])
    n = len(pts)
    return (f'<flexcomp name="string" type="direct" dim="1" radius="{R}" mass="{KG_M * length}" rgba="1 1 .3 1" '
            f'point="{" ".join(f"{v:.6f}" for v in pts.ravel())}" element="{" ".join(f"{i} {(i + 1) % n}" for i in range(n))}">'
            f'<contact selfcollide="{"auto" if catch else "none"}" contype="1" conaffinity="3" condim="3" {soft(mu)}/>'
            f'<edge equality="true" solref="{2 * H} 1" solimp=".99 .99 .001"/></flexcomp>')


def hands_xml(mu, pull, lift=0.0):
    out, act = "", ""
    for n, s in (("L", -1), ("R", 1)):
        posts = "".join(capsule(f"post{n}{i}", (x, y, lift - .03), (x, y, lift + .07), POST, ".3 .6 .9 1", soft(mu))
                        for i, (x, y) in enumerate(((s * W, -DEEP), (s * W, DEEP), (s * FINGER, 0))))
        if PALM:
            posts += f'<geom name="post{n}2_palm" type="sphere" size="{PALM}" pos="{s * FINGER} 0 {lift + LOW - .006}" rgba=".3 .6 .9 1" mass=".005" contype="2" conaffinity="1" {soft(mu)}/>'
        out += f'<body name="hand{n}" gravcomp="1"><joint name="hand{n}" type="slide" axis="{s} 0 0" range="-.08 .05" limited="true" damping="20" armature=".3"/>{posts}</body>'
        act += f'<motor name="pull{n}" joint="hand{n}" ctrlrange="0 20"/>'
    return out, act


def pegs_xml(mu, lip, aside=0.0):
    """Two floating takers: y, z, pitch and gap, each driven stiffly. Side -1 works from -y."""
    out, act, eq = "", "", ""
    for n, s in (("near", -1), ("far", 1)):
        turn = "1 0 0 0" if s < 0 else "0 0 0 1"                           # the far one is the near one turned round
        bits = ""
        for i, k in enumerate((-1, 1)):
            ball = f'<geom name="{n}{i}_lip" type="sphere" size="{POST + lip}" pos="{k * aside} {PAST} 0" rgba=".95 .4 .1 1" mass=".001" contype="2" conaffinity="1" {soft(mu)}/>' if lip else ""
            bits += (f'<body name="{n}{i}" gravcomp="1"><joint name="{n}gap{i}" type="slide" axis="{k} 0 0" damping="1" armature=".05"/>'
                     + capsule(f"{n}{i}", (0, PAST - PEG, 0), (0, PAST, 0), POST, ".95 .4 .1 1", soft(mu)) + ball + "</body>")
            act += f'<position name="{n}gap{i}" joint="{n}gap{i}" kp="3000" kv="40"/>'
        out += (f'<body name="{n}" quat="{turn}"><joint name="{n}y" type="slide" axis="0 1 0" armature=".3"/><joint name="{n}z" type="slide" axis="0 0 1" armature=".3"/>'
                f'<joint name="{n}pitch" type="hinge" axis="1 0 0" armature=".01"/>'
                + capsule(f"{n}base", (-.05, PAST - PEG - .006, 0), (.05, PAST - PEG - .006, 0), .006, ".5 .5 .55 1", soft(mu), .05) + f"{bits}</body>")
        act += f'<position name="{n}y" joint="{n}y" kp="8000" kv="120"/><position name="{n}z" joint="{n}z" kp="8000" kv="120"/><position name="{n}pitch" joint="{n}pitch" kp="60" kv="1.5"/>'
    return out, act


def build(mu=0.3, pull=4.0, lip=0.003, catch=True, aside=0.002):
    hands, a1 = hands_xml(mu, pull)
    pegs, a2 = pegs_xml(mu, lip, aside)
    return mujoco.MjModel.from_xml_string(f'''<mujoco><option timestep="{H}" integrator="implicitfast" cone="elliptic" impratio="10"/><size memory="64M"/>
      <visual><global offwidth="1400" offheight="900"/></visual>
      <worldbody><light pos="0 -.3 1"/><light pos=".3 .4 .8"/>{hands}{pegs}{string_xml(mu, catch)}</worldbody>{CENTRED}<actuator>{a1}{a2}</actuator></mujoco>''')


# The move, for a taker on the -y side: seconds, then y, z of the point steered, pitch in degrees, half the gap.
X = (-0.0227, 0.033)                # where its crossing is


def take(start=-40, under=20, end=60, deeper=0.004, above=(-0.065, 0.085), shut=0.0052):
    """Keyframes. start, under, end: how far the pegs point up when they pinch, pass below the side string, and finish.
    deeper: how much lower than the crossing they pinch. above: where they come in from.
    shut: half the distance between the pegs when closed."""
    return [
        ("above", 0.0, *above, start, 0.028),
        ("into", 0.8, X[0], X[1] - deeper, start, 0.028),
        ("pinch", 0.5, X[0], X[1] - deeper, start, shut),
        ("out", 1.2, -0.085, 0.045, start + 5, shut),
        ("down", 1.0, -0.090, -0.035, (start + under) / 2, shut),
        ("under", 1.0, -0.040, -0.035, under, shut),
        ("up", 1.2, -0.015, 0.030, end, shut),
        ("open", 1.0, -0.020, 0.030, end, 0.040)]


TAKE = take(start=-57, end=45)


def ease(u):
    return u * u * u * (10 + u * (6 * u - 15))


def name(string, pegs):
    """Names the figure a closed string makes on four pegs, seen from above.

    Soldier's Bed is two straight sides and two doubled diagonals: six strands across the middle, with four crossings.
    The picture it follows is https://www.alysion.org/figures/cat4bed.gif . If a taker drops one of its two strands, a
    diagonal comes out single; if both do, what is left is a single X, which looks tidy but is not the figure.
    Counts crossings within a sixth of the figure's size from its centre, so strands that meet at a peg do not count."""
    c, box = pegs[:, :2].mean(0), np.ptp(pegs[:, :2], axis=0) / 3
    a = string[:, :2] - c
    b = np.roll(a, -1, 0)
    n, hits = len(a), 0
    for i in range(n):
        for j in range(i + 2, n - (i == 0)):
            u, v, w = b[i] - a[i], b[j] - a[j], a[j] - a[i]
            det = u[0] * v[1] - u[1] * v[0]
            if abs(det) > 1e-12:
                s, t = (w[0] * v[1] - w[1] * v[0]) / det, (w[0] * u[1] - w[1] * u[0]) / det
                if 0 <= s < 1 and 0 <= t < 1 and (np.abs(a[i] + s * u) < box / 2).all():
                    hits += 1
    across = int(((a[:, 1] < 0) != (b[:, 1] < 0)).sum())
    if (hits, across) == (4, 6):
        return "soldier's bed"
    return {0: "open loop", 1: "single X"}.get(hits, f"{hits} crossings")


class Game:
    """Plays keyframes on both takers at once. frames: list of (time, string points, body places)."""

    PEG_NAME = "{}{}"

    def __init__(self, record=False, pull=4.0, move=TAKE, **world):
        self.m = build(pull=pull, **world)
        self.d = mujoco.MjData(self.m)
        self.pull, self.frames, self.log = pull, [] if record else None, []
        self.at = np.array(move[0][2:], float)
        self.put(self.at, first=True)

    def put(self, at, first=False):
        y, z, p, g = at
        for n in ("near", "far"):
            for k, v in ((f"{n}y", y), (f"{n}z", z), (f"{n}pitch", np.radians(p)), (f"{n}gap0", g), (f"{n}gap1", g)):
                self.d.actuator(k).ctrl = v
                if first:
                    self.d.joint(k).qpos = v

    def tension(self):
        e = self.m.flex_edgenum[0]
        f = self.d.efc_force[self.d.efc_type == mujoco.mjtConstraint.mjCNSTR_EQUALITY]
        return np.abs(f[:e])

    def run(self, seconds, to=None):
        a, b = self.at, self.at if to is None else np.array(to, float)
        n = max(1, round(seconds / H))
        for k in range(n):
            if to is not None and k % 4 == 0:
                self.put(a + (b - a) * ease((k + 1) / n))
            mujoco.mj_step(self.m, self.d)
            if k % 40 == 0:
                self.log.append((self.d.time, float(np.median(self.tension()))))
                if self.frames is not None:
                    self.frames.append((self.d.time, self.d.flexvert_xpos.copy(), self.d.xpos.copy(), self.d.xquat.copy()))
        self.at = b

    def holding(self):
        """How many places each peg or post is touched by the string."""
        seen = {}
        for c in self.d.contact[:self.d.ncon]:
            g = max(c.geom)
            if g >= 0:
                k = self.m.geom(g).name.removesuffix("_lip")
                seen[k] = seen.get(k, 0) + 1
        return seen

    def snug(self, want=1.0, far=0.14, speed=0.05):
        """Draw the takers apart until the string pulls this hard. Returns the pull reached."""
        while self.at[0] > -far:
            try:
                self.run(0.04, self.at + [-0.04 * speed, 0, 0, 0])
            except ValueError:                      # an arm at the end of its reach stops there
                break
            if np.median(self.tension()) >= want:
                break
        self.run(0.2)
        return float(np.median(self.tension()))

    def pegs(self):
        return np.array([self.d.geom(n).xpos for n in PEGS])

    def strands(self):
        """Which of the four crossing strands lie against the pegs of the taker that should carry them, two for each taker.
        A strand is known by how far along the string it is, which the string's friction hardly changes before the hands let go."""
        p, n, out = self.d.flexvert_xpos, len(self.d.flexvert_xpos), {}
        for taker, parts in STRANDS.items():
            pegs = [self.d.geom(self.PEG_NAME.format(taker, i)) for i in (0, 1)]
            for a, b in parts:
                q = p[int(a * n):int(b * n)]
                gaps = []
                for g in pegs:
                    axis, half = g.xmat.reshape(3, 3)[:, 2], self.m.geom_size[g.id][1]
                    d = q - g.xpos
                    gaps.append(np.linalg.norm(d - np.outer(np.clip(d @ axis, -half, half), axis), axis=1).min())
                out[f"{taker} {a}"] = bool(min(gaps) < 0.008)
        return [k for k, v in out.items() if v]

    def figure(self):
        if not set(PEGS) <= set(self.holding()) or np.median(self.tension()) < 0.5:
            return "lost"
        return name(self.d.flexvert_xpos, self.pegs())

    def let_go(self):
        """The person lets go: the posts stop touching the string."""
        for g in range(self.m.ngeom):
            if self.m.geom(g).name.startswith("post"):
                self.m.geom_contype[g] = self.m.geom_conaffinity[g] = 0
                self.m.geom_rgba[g, 3] = 0.15
        for n in "LR":
            self.d.actuator(f"pull{n}").ctrl = 0


# How steeply the pegs point: at the pinch, under the side string, at the end. The last is what an SO-101 can reach (pair.py).
ANGLES = {"57 down to 45 up": take(-57, 20, 45), "steep, 50 down to 80 up": take(-50, 40, 80), "middle, 40 down to 60 up": take(-40, 20, 60),
          "flat, 30 down to 40 up": take(-30, 20, 40, 0.0075, (-0.055, 0.060))}
AIMS = [(0.0, 0.0, 0.0)] + [tuple(s * 0.004 * (k == i) for k in range(3)) for i in range(3) for s in (-1, 1)]
FRICTION = (0.2, 0.3, 0.5)


def play(move=TAKE, off=(0.0, 0.0, 0.0), **world):
    """The whole exchange with floating pegs. off: how far the cradle is from where both takers think it is."""
    g = Game(move=move, **world)
    for n in ("near", "far"):
        g.m.body(n).pos[:] = -np.array(off)
    for n in "LR":
        g.d.actuator(f"pull{n}").ctrl = g.pull
    g.run(0.6)
    held, strands = {}, {}
    for name, seconds, *to in move[1:]:
        g.run(seconds, to)
        held[name] = len(set(PEGS) & set(g.holding()))
        if name in ("out", "under"):
            strands[name] = len(g.strands())
    g.snug(1.0)
    g.let_go()
    g.run(0.3)
    g.snug(1.5)
    g.run(0.5)
    return {**world, "off": off, "held": held, "strands": strands, "figure": g.figure()}, g


def job(a):
    (name, angles, how), mu, off = a
    return {"case": name, **play(ANGLES[angles], off, mu=mu, **how)[0]}


BEST = "57 down to 45 up"
CASES = [(k, k, {}) for k in ANGLES] + [("57 to 45, no lips", BEST, {"lip": 0.0}), ("57 to 45, string passes through string", BEST, {"catch": False})]


if __name__ == "__main__":
    with Pool(11) as pool:
        rows = pool.map(job, itertools.product(CASES, FRICTION, AIMS), chunksize=1)
    for name, *_ in CASES:
        r = [x["figure"] for x in rows if x["case"] == name]
        print(name, r.count("soldier's bed"), "of", len(r), dict(collections.Counter(r)))
    path = pathlib.Path(__file__).resolve().parent.parent / "runs" / f"string-cradle-{datetime.datetime.now():%Y%m%d-%H%M%S}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({"run": path.stem, "rows": rows}, indent=1))
    print(path)
