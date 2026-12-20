"""Two SO-101s with spreading pegs take a cat's cradle from a person's hands (six posts) and try for Soldier's Bed.

Each arm works from the side, pegs in line with its gripper. That cannot swing far enough to make the real figure: roll.py is
the layout that does, and builds on the classes here.

    python string/pair.py               play it once and open it in Rerun
    python string/pair.py --sweep       vary friction and aim, and switch the lips and string contact off

The string, the hands and the move come from cradle.py; here real arms do it, with their reach, weight and servo limits.
Both arms stand facing each other across the cradle and play the same joint angles. Metres, newtons.
"""
import datetime
import json
import pathlib
import subprocess
import sys
import xml.etree.ElementTree as ET
from multiprocessing import Pool

import mujoco
import numpy as np

import cradle
from bench import JOINTS, SO101, SPREAD_MIN, SPREAD_RATE, STALL
from cradle import H, PAST, POST, capsule, ease, soft, take

DISTANCE, HEIGHT = 0.34, 0.21     # from each arm's base to the middle of the cradle
ASIDE = 0.002                       # and how far that ball sits outward of the peg, so the two can shut
LIP = 0.003                         # how far the ball on each peg's tip stands proud
PEG = 0.056                         # peg showing. 40 mm was tried, for more arm room, and lost the figure
ROOT = -0.067                       # where the pegs leave their carriages, in the gripper's frame: from hardware/string-hand
MOVE = take(start=-30, under=20, end=40, deeper=0.0075, above=(-0.055, 0.060), shut=0.0052)
TICK = 0.02
RUNS = pathlib.Path(__file__).resolve().parent.parent / "runs"


def arm_xml(mu, lip, aside=0.0):
    root = ET.parse(SO101).getroot()
    root.find("compiler").set("meshdir", str(SO101.parent / "assets"))
    for g in root.iter("geom"):
        if g.get("mesh"):
            g.set("contype", "0"); g.set("conaffinity", "0")
    body = {b.get("name"): b for b in root.iter("body")}
    grip, jaw = body["gripper"], body["moving_jaw_so101_v1"]
    for g in [g for g in jaw.findall("geom") if "jaw" in (g.get("mesh") or "")]:
        jaw.remove(g)
    eq = root.find("equality")
    add = lambda parent, xml: parent.append(ET.fromstring(xml))
    add(grip, '<geom name="rail" type="box" size=".062 .009 .008" pos="0 0 -.046" contype="0" conaffinity="0" mass=".045" rgba=".45 .5 .6 1"/>')
    add(grip, capsule("base", (-.055, 0, ROOT + .006), (.055, 0, ROOT + .006), .006, ".45 .5 .6 1", soft(mu), .01))
    for i, s in enumerate((-1, 1)):
        ball = f'<geom name="peg{i}_lip" type="sphere" size="{POST + lip}" pos="{s * aside} 0 {ROOT - PEG}" rgba=".95 .4 .1 1" mass=".001" contype="2" conaffinity="1" {soft(mu)}/>' if lip else ""
        add(grip, f'<body name="carriage{i}" pos="{s * SPREAD_MIN} 0 0"><joint name="carriage{i}" type="slide" axis="{s} 0 0" damping="1" armature=".01"/>'
                  + capsule(f"peg{i}", (0, 0, ROOT), (0, 0, ROOT - PEG), POST, ".95 .4 .1 1", soft(mu), .025) + ball + "</body>")
        add(eq, f'<joint joint1="carriage{i}" joint2="gripper" polycoef="0 {SPREAD_RATE} 0 0 0" solref="{4 * H} 1"/>')
    return ET.tostring(root, encoding="unicode")


def build(**world):
    return scene(**world).compile()


def scene(mu=0.3, lip=LIP, catch=True, aside=ASIDE, off=(0.0, 0.0, 0.0)):
    """off: how far the cradle really is from where both arms think it is."""
    hands, act = cradle.hands_xml(mu, 0)
    world = mujoco.MjSpec.from_string(f'''<mujoco><option timestep="{H}" integrator="implicitfast" cone="elliptic" impratio="10"/><size memory="32M"/>
      <visual><global offwidth="1400" offheight="900"/><headlight ambient=".4 .4 .4"/></visual>
      <worldbody><light pos="0 -.5 1.2"/><light pos=".4 .5 1"/>{hands}{cradle.string_xml(mu, catch)}</worldbody>{cradle.CENTRED}<actuator>{act}</actuator></mujoco>''')
    for name, s in (("near", -1), ("far", 1)):
        place = world.worldbody.add_frame(pos=[-off[0], s * DISTANCE - off[1], -HEIGHT - off[2]], quat=[np.cos(s * np.pi / 4), 0, 0, -np.sin(s * np.pi / 4)])
        world.attach(mujoco.MjSpec.from_string(arm_xml(mu, lip, aside)), prefix=name + "_", frame=place)
    return world


class Reach:
    """Shoulder, elbow and wrist angles that put the steered point at a distance and height from the base, at a pitch."""

    def __init__(self):
        self.m = mujoco.MjModel.from_xml_string(arm_xml(0.3, 0))
        self.d = mujoco.MjData(self.m)
        self.q = [self.m.joint(j).qposadr[0] for j in JOINTS]
        self.lo, self.hi = np.array([self.m.joint(j).range for j in JOINTS[1:4]]).T
        self.last = None

    def pose(self, a):
        self.d.qpos[self.q] = [0, *a, np.pi / 2, 0]
        mujoco.mj_kinematics(self.m, self.d)
        b = self.d.body("gripper")
        out = -b.xmat.reshape(3, 3)[:, 2]
        p = b.xpos - (ROOT - PEG + PAST) * out
        return np.array([p[0], p[2], np.arctan2(out[2], out[0])])

    def solve(self, x, z, pitch):
        want = np.array([x, z, np.radians(pitch)])

        def miss(a):
            e = self.pose(a) - want
            e[2] = (e[2] + np.pi) % (2 * np.pi) - np.pi
            return e * [1, 1, 0.1]
        starts = [self.last] if self.last is not None else [np.array([i, j, k]) for i in (-1.2, -.4, .4, 1.2) for j in (-1.2, -.4, .4, 1.2) for k in (-1, 0, 1)]
        best = (1e9, None)
        for a in starts:
            e, damp = miss(a), 1e-4
            for _ in range(80):
                J = np.array([(miss(a + h) - e) / 1e-6 for h in np.eye(3) * 1e-6]).T
                b = np.clip(a - np.linalg.solve(J.T @ J + damp * np.eye(3), J.T @ e), self.lo, self.hi)
                f = miss(b)
                if f @ f < e @ e:
                    a, e, damp = b, f, damp / 5
                else:
                    damp *= 5
                if e @ e < 1e-12 or damp > 1e5:
                    break
            # of the postures that work, the one furthest from the joint limits
            room = min((a - self.lo).min(), (self.hi - a).min())
            score = -room if e @ e < 1e-7 else 10 + e @ e
            if score < best[0]:
                best = (score, a, np.sqrt(e @ e))
        if best[0] > 9:
            raise ValueError(f"cannot reach {x:.3f}, {z:.3f} at {pitch:.0f} degrees: off by {best[2] * 1000:.0f} mm")
        self.last = best[1]
        return best[1]


class Pair(cradle.Game):
    """cradle.Game with arms in place of floating pegs."""

    PEG_NAME = "{}_peg{}"

    def __init__(self, record=False, pull=4.0, move=MOVE, quick=False, **world):
        self.move, self.quick, self.m = move, quick, build(**world)
        self.d, self.reach = mujoco.MjData(self.m), Reach()
        self.pull, self.frames, self.log, self.load, self.gap = pull, [] if record else None, [], [], 1.0
        self.act = np.array([[self.m.actuator(f"{n}_{j}").id for j in JOINTS] for n in ("near", "far")])
        self.q = np.array([[self.m.joint(f"{n}_{j}").qposadr[0] for j in JOINTS] for n in ("near", "far")])
        own = lambda n: [g for g in range(self.m.ngeom) if self.m.body(self.m.geom_bodyid[g]).name in (f"{n}_gripper", f"{n}_wrist", f"{n}_moving_jaw_so101_v1")
                         and self.m.geom_group[g] != 3 and "follower" not in (self.m.mesh(self.m.geom_dataid[g]).name if self.m.geom_dataid[g] >= 0 else "")]
        self.bulk = own("near"), own("far")                       # the gripper's printed shell still has the fixed jaw that would be cut off, so leave it out
        self.posts = [g for g in range(self.m.ngeom) if self.m.geom(g).name.startswith("post")]
        self.at = np.array(move[0][2:], float)
        self.put(self.at)
        for n in (0, 1):
            self.d.qpos[self.q[n]] = self.order
            for i in (0, 1):
                self.d.joint(("near", "far")[n] + f"_carriage{i}").qpos = SPREAD_RATE * self.order[5]
        self.d.ctrl[self.act] = self.order
        for n in "LR":
            self.d.actuator(f"pull{n}").ctrl = pull

    def put(self, at):
        y, z, pitch, gap = at
        self.order = np.array([0, *self.reach.solve(DISTANCE + y, HEIGHT + z, pitch), np.pi / 2, (gap - SPREAD_MIN) / SPREAD_RATE])

    def run(self, seconds, to=None):
        a, b = self.at, self.at if to is None else np.array(to, float)
        ticks, n = max(1, round(seconds / TICK)), round(TICK / H)
        for k in range(ticks):
            before = self.d.ctrl[self.act].copy()
            if to is not None:
                self.put(a + (b - a) * ease((k + 1) / ticks))
            for i in range(1, n // 4 + 1):
                self.d.ctrl[self.act] = before + (self.order - before) * i / (n // 4)
                mujoco.mj_step(self.m, self.d, 4)
            self.log.append((self.d.time, float(np.median(self.tension()))))
            self.load.append(np.abs(self.d.actuator_force[self.act]) / STALL)
            if k % 5 == 0 and not self.quick:     # the slowest part, and it changes nothing
                near = min(mujoco.mj_geomDistance(self.m, self.d, g, h, .1, None) for a_, b_ in ((self.bulk[0], self.bulk[1]), (self.bulk[0] + self.bulk[1], self.posts)) for g in a_ for h in b_)
                self.gap = min(self.gap, near)
            if self.frames is not None:
                self.frames.append((self.d.time, self.d.xpos.copy(), self.d.xquat.copy(), self.d.flexvert_xpos.copy(), self.log[-1][1], self.load[-1].copy()))
        self.at = b

    def let_go(self):
        self.released = self.d.time
        super().let_go()

    def holding(self):
        return {k.replace("_peg", "").replace("_base", "base"): v for k, v in super().holding().items()}

    def pegs(self):
        return np.array([self.d.geom(f"{n}_peg{i}").xpos for n in ("near", "far") for i in (0, 1)])


def play(record=False, snug=1.0, speed=0.05, stop=False, game=None, **world):
    """The whole exchange. Returns its scores and the Pair.

    snug: how hard the arms pull before the person lets go. speed: how fast they then back away, in m/s.
    stop: give up as soon as an arm has dropped one of its two strands, to save time. stop="out" never goes
    further than pulling the crossing out, which is enough to judge the pinch.
    """
    g = (game or Pair)(record, **world)
    out = {**{k: v for k, v in world.items() if k not in ("move", "quick")}, "held": {}, "strands": {}}
    g.run(0.6)
    for name, seconds, *to in g.move[1:]:
        g.run(seconds, to)
        out["held"][name] = sorted(set(cradle.PEGS) & set(g.holding()))
        if name in ("out", "under"):
            out["strands"][name] = len(g.strands())
            if stop == name or stop and out["strands"][name] < 4:
                return {**out, "figure": f"strand dropped by {name}" if out["strands"][name] < 4 else "not finished", "ok": False}, g
    out["snug"] = round(g.snug(snug), 2)
    g.let_go()
    out["pull"] = round(g.snug(1.5, far=0.13, speed=speed), 2)
    g.run(1.0)
    out["figure"], out["ok"] = g.figure(), None
    out["ok"] = out["figure"] == "soldier's bed" and set(out["strands"].values()) == {4}
    load = np.array(g.load)
    out["holding_load"] = {j: round(float(v), 2) for j, v in zip(JOINTS, load[-25:].mean(0).max(0))}
    out["peak_load"] = round(float(load.max()), 2)
    out["closest_mm"] = round(g.gap * 1000, 1)
    return out, g


def job(world):
    try:
        return play(**world)[0]
    except ValueError as e:
        return {**world, "ok": False, "figure": "not played", "error": str(e)}


def sweep():
    aims = [(0, 0, 0)] + [tuple(s * 0.004 * (k == i) for k in range(3)) for i in range(3) for s in (-1, 1)]
    jobs = [dict(mu=mu, off=off) for mu in (0.2, 0.3, 0.5) for off in aims]
    jobs += [dict(mu=mu, lip=0.0) for mu in (0.2, 0.3, 0.5)] + [dict(mu=mu, catch=False) for mu in (0.2, 0.3, 0.5)]
    with Pool(11) as pool:
        rows = pool.map(job, jobs, chunksize=1)
    for r in rows:
        print("ok  " if r["ok"] else "FAIL", {k: r.get(k) for k in ("mu", "off", "lip", "catch", "figure", "pull", "peak_load", "closest_mm", "error") if r.get(k) is not None})
    main = rows[:21]
    print("main", sum(r["ok"] for r in main), "of", len(main), {mu: sum(r["ok"] for r in main if r["mu"] == mu) for mu in (0.2, 0.3, 0.5)},
          "no lips", sum(r["ok"] for r in rows[21:24]), "of 3; no string contact", sum(r["ok"] for r in rows[24:]), "of 3")
    path = RUNS / f"string-pair-{datetime.datetime.now():%Y%m%d-%H%M%S}.json"
    path.write_text(json.dumps({"run": path.stem, "rows": rows}, indent=1))
    print(path)


if __name__ == "__main__":
    RUNS.mkdir(exist_ok=True)
    if "--sweep" in sys.argv:
        sweep()
    else:
        import view
        out, g = play(record=True)
        path = RUNS / f"string-pair-{datetime.datetime.now():%Y%m%d-%H%M%S}.rrd"
        view.record_pair(g, path)
        path.with_suffix(".json").write_text(json.dumps({"run": path.stem, **out}, indent=1))
        print(out, path, sep="\n")
        if "--quiet" not in sys.argv:
            subprocess.Popen([str(pathlib.Path(sys.executable).parent / "rerun"), str(path)])
