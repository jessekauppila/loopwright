"""The same exchange as pair.py with the arms turned: each stands at an end of the cradle, its gripper lying along the string
and its pegs sticking out sideways, so the swing from steeply down to steeply up is the wrist rolling.

Why: the real Soldier's Bed needs the pegs to pinch about 57 degrees down and finish 40 or more up. An SO-101 working from the
side cannot swing its long tool that far, at any tilt of the pegs; its roll joint turns about 320 degrees.

    python string/roll.py               play it once and save a Rerun recording
    python string/roll.py --sweep       friction and aim varied, then lips and string contact switched off
"""
import datetime
import json
import sys
import xml.etree.ElementTree as ET
from multiprocessing import Pool

import mujoco
import numpy as np

import cradle
import pair
from bench import JOINTS, SO101, SPREAD_MIN, SPREAD_RATE, STALL
from cradle import H, PAST, PEG, POST, capsule, soft, take

PLACE = (0.42, -0.08, 0.10)         # the near arm's base: how far past the cradle's middle along the string, across it, and how far below it
ALONG = 0.11                        # middle of the pegs, along the gripper from its frame
OUT = 0.10                          # the steered point, sideways from the gripper's axis
SIDE = 1                            # which side of the gripper the pegs stick out of: 1 or -1
MOVE = take(start=-57, under=20, end=45, above=(-0.052, 0.073))
MOVE[6:] = [("up", 1.2, -0.030, 0.030, 45, 0.0052), ("open", 1.0, -0.035, 0.030, 45, 0.040)]     # finish further back, clear of the hands
MOVE = [(n, t, y, z - 0.002, pitch, gap) for n, t, y, z, pitch, gap in MOVE]        # 2 mm lower: in the middle of what works (runs/, Dec 19)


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
    eq, add = root.find("equality"), lambda parent, xml: parent.append(ET.fromstring(xml))
    back, tip, mid = SIDE * (OUT + PAST - PEG), SIDE * (OUT + PAST), -ALONG           # where the pegs leave their carriages, and end
    add(grip, f'<geom name="rail" type="box" size=".009 .008 .062" pos="0 {back - SIDE * .021} {mid}" contype="0" conaffinity="0" mass=".045" rgba=".45 .5 .6 1"/>')
    add(grip, capsule("base", (0, back - SIDE * .006, mid - .055), (0, back - SIDE * .006, mid + .055), .006, ".45 .5 .6 1", soft(mu), .01))
    add(grip, f'<geom name="bracket" type="box" size=".012 .020 .010" pos="0 {SIDE * .018} -.058" contype="0" conaffinity="0" mass=".03" rgba=".45 .5 .6 1"/>')     # a first guess: not drawn yet
    for i, s in enumerate((-1, 1)):
        ball = f'<geom name="peg{i}_lip" type="sphere" size="{POST + lip}" pos="0 {tip} {-s * aside}" rgba=".95 .4 .1 1" mass=".001" contype="2" conaffinity="1" {soft(mu)}/>' if lip else ""
        add(grip, f'<body name="carriage{i}" pos="0 0 {mid - s * SPREAD_MIN}"><joint name="carriage{i}" type="slide" axis="0 0 {-s}" damping="1" armature=".01"/>'
                  + capsule(f"peg{i}", (0, back, 0), (0, tip, 0), POST, ".95 .4 .1 1", soft(mu), .025) + ball + "</body>")
        add(eq, f'<joint joint1="carriage{i}" joint2="gripper" polycoef="0 {SPREAD_RATE} 0 0 0" solref="{4 * H} 1"/>')
    return ET.tostring(root, encoding="unicode")


def build(mu=0.3, lip=0.003, catch=True, aside=0.002, off=(0.0, 0.0, 0.0), place=PLACE):
    hands, act = cradle.hands_xml(mu, 0)
    world = mujoco.MjSpec.from_string(f'''<mujoco><option timestep="{H}" integrator="implicitfast" cone="elliptic" impratio="10"/><size memory="32M"/>
      <visual><global offwidth="1400" offheight="900"/><headlight ambient=".4 .4 .4"/></visual>
      <worldbody><light pos="0 -.5 1.2"/><light pos=".4 .5 1"/>{hands}{cradle.string_xml(mu, catch)}</worldbody>{cradle.CENTRED}<actuator>{act}</actuator></mujoco>''')
    x, y, z = place
    for name, s in (("near", 1), ("far", -1)):                      # the far arm is the near one turned half round
        frame = world.worldbody.add_frame(pos=[-s * x - off[0], s * y - off[1], -z - off[2]], quat=[1, 0, 0, 0] if s > 0 else [0, 0, 0, 1])
        world.attach(mujoco.MjSpec.from_string(arm_xml(mu, lip, aside)), prefix=name + "_", frame=frame)
    return world.compile()


class Reach:
    """All five joints, for the steered point's place, the pegs' pitch, and the gripper level. The gripper may turn a little
    sideways as the arm pans: the arm has no joint left to take that out."""

    def __init__(self, place=PLACE):
        self.m = mujoco.MjModel.from_xml_string(arm_xml(0.3, 0))
        self.d, self.place, self.last = mujoco.MjData(self.m), place, None
        self.q = [self.m.joint(j).qposadr[0] for j in JOINTS]
        self.lo, self.hi = np.array([self.m.joint(j).range for j in JOINTS[:5]]).T

    def miss(self, q, want, pitch):
        self.d.qpos[self.q] = [*q, 0]
        mujoco.mj_kinematics(self.m, self.d)
        b = self.d.body("gripper")
        X = b.xmat.reshape(3, 3)
        turn = (np.arctan2(SIDE * X[2, 1], SIDE * X[1, 1]) - pitch + np.pi) % (2 * np.pi) - np.pi
        return np.r_[(b.xpos - ALONG * X[:, 2] + SIDE * OUT * X[:, 1] - want) * 10, turn, X[2, 2]]

    def solve(self, y, z, pitch):
        want, p = np.array([self.place[0], y - self.place[1], z + self.place[2]]), np.radians(pitch)
        starts = [self.last] if self.last is not None else [np.array([0, a, b, c, r]) for a in (-1., 0, 1) for b in (-1., 0, 1) for c in (-1., 0, 1) for r in (-1.5, 0, 1.5)]
        best = (-1.0, None)
        for q in starts:
            e, damp = self.miss(q, want, p), 1e-3
            for _ in range(60):
                J = np.array([(self.miss(q + h, want, p) - e) / 1e-6 for h in np.eye(5) * 1e-6]).T
                b = np.clip(q - np.linalg.solve(J.T @ J + damp * np.eye(5), J.T @ e), self.lo, self.hi)
                f = self.miss(b, want, p)
                if f @ f < e @ e:
                    q, e, damp = b, f, damp / 5
                else:
                    damp *= 5
                if e @ e < 1e-12 or damp > 1e6:
                    break
            room = min((q - self.lo).min(), (self.hi - q).min())
            if e @ e < 1e-7 and room > best[0]:
                best = (room, q)
        if best[1] is None:
            raise ValueError(f"cannot reach y {y:.3f}, z {z:.3f} at {pitch:.0f} degrees")
        self.last = best[1]
        return best[1]


class Roll(pair.Pair):
    """pair.Pair with the arms at the ends of the cradle."""

    def __init__(self, record=False, pull=4.0, move=MOVE, quick=False, place=PLACE, **world):
        self.move, self.quick, self.m = move, quick, build(place=place, **world)
        self.d, self.reach = mujoco.MjData(self.m), Reach(place)
        self.pull, self.frames, self.log, self.load, self.gap = pull, [] if record else None, [], [], 1.0
        self.act = np.array([[self.m.actuator(f"{n}_{j}").id for j in JOINTS] for n in ("near", "far")])
        self.q = np.array([[self.m.joint(f"{n}_{j}").qposadr[0] for j in JOINTS] for n in ("near", "far")])
        self.start()
        # the whole arm this time, except the carriages and pegs, which are meant to come close, and the jaw that is cut off
        own = lambda n: [g for g in range(self.m.ngeom) if (b := self.m.body(self.m.geom_bodyid[g]).name).startswith(n) and "carriage" not in b
                         and self.m.geom_group[g] != 3 and "follower" not in (self.m.mesh(self.m.geom_dataid[g]).name if self.m.geom_dataid[g] >= 0 else "")]
        self.bulk = own("near"), own("far")
        self.posts = [g for g in range(self.m.ngeom) if self.m.geom(g).name.startswith("post")]

    def start(self):
        self.at = np.array(self.move[0][2:], float)
        self.put(self.at)
        for n, name in enumerate(("near", "far")):
            self.d.qpos[self.q[n]] = self.order
            for i in (0, 1):
                self.d.joint(f"{name}_carriage{i}").qpos = SPREAD_RATE * self.order[5]
        self.d.ctrl[self.act] = self.order
        for n in "LR":
            self.d.actuator(f"pull{n}").ctrl = self.pull

    def put(self, at):
        y, z, pitch, gap = at
        self.order = np.array([*self.reach.solve(y, z, pitch), (gap - SPREAD_MIN) / SPREAD_RATE])


def play(record=False, **world):
    return pair.play(record, game=Roll, **world)


def job(world):
    try:
        return play(**world)[0]
    except ValueError as e:
        return {**world, "ok": False, "figure": "not played", "error": str(e)}


def sweep():
    aims = [(0.0, 0.0, 0.0)] + [tuple(s * 0.004 * (k == i) for k in range(3)) for i in range(3) for s in (-1, 1)]
    jobs = [dict(mu=mu, off=off) for mu in (0.2, 0.3, 0.5) for off in aims]
    jobs += [dict(mu=mu, lip=0.0) for mu in (0.2, 0.3, 0.5)] + [dict(mu=mu, catch=False) for mu in (0.2, 0.3, 0.5)]
    with Pool(11) as pool:
        rows = pool.map(job, jobs, chunksize=1)
    for r in rows:
        print("ok  " if r["ok"] else "FAIL", {k: r.get(k) for k in ("mu", "off", "lip", "catch", "strands", "figure", "pull", "peak_load", "closest_mm", "error") if r.get(k) is not None})
    print("main", sum(r["ok"] for r in rows[:21]), "of 21; no lips", sum(r["ok"] for r in rows[21:24]), "of 3; no string contact", sum(r["ok"] for r in rows[24:]), "of 3")
    path = pair.RUNS / f"string-roll-{datetime.datetime.now():%Y%m%d-%H%M%S}.json"
    path.write_text(json.dumps({"run": path.stem, "rows": rows}, indent=1))
    print(path)


if __name__ == "__main__":
    pair.RUNS.mkdir(exist_ok=True)
    if "--sweep" in sys.argv:
        sweep()
    else:
        import view
        out, g = play(record=True)
        path = pair.RUNS / f"string-roll-{datetime.datetime.now():%Y%m%d-%H%M%S}.rrd"
        view.record_pair(g, path)
        path.with_suffix(".json").write_text(json.dumps({"run": path.stem, **out}, indent=1))
        print(out, path, sep="\n")
