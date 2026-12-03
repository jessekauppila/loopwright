"""An arm on paper: where the stick tip is, and how fast it can go.

Two arms are described in ribbon/arms/: the SO-101 and Robonine's SO-ARM102.
Each file holds joint positions, limits, link masses and servo figures taken
from that arm's public model (see urdf_to_arm.py). Nothing here was measured
on a real arm. The stick is assumed to start at the wrist-roll joint, in
place of the gripper.

    import arm
    arm.use("so102")              # switch arm; "so101" is the default
    arm.use("so101", fast_base=True)
    arm.use("so101", hung=True)   # base bolted overhead, arm hanging down

Units are metres and radians, in the base's own frame: x points forward and
z away from whatever the base is bolted to. That is up for an arm on a
table, and down for a hung arm, whose gravity therefore pulls along +z.
"""
import json
import pathlib

import numpy as np

JOINTS = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll"]
ARMS = pathlib.Path(__file__).resolve().parent / "arms"

# ST3215-HS at 12 V, maker's figures: the fast servo tried on the base joint.
FAST_SPEED = 106 * 2 * np.pi / 60
FAST_TORQUE = 20 * 9.81 / 100


def _frame(xyz, rpy):
    r, p, y = rpy
    cr, sr, cp, sp, cy, sy = np.cos(r), np.sin(r), np.cos(p), np.sin(p), np.cos(y), np.sin(y)
    m = np.eye(4)
    m[:3, :3] = [[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
                 [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
                 [-sp, cp * sr, cp * cr]]
    m[:3, 3] = xyz
    return m


def _turn(axis, angle):
    """Rotation by `angle` about a unit axis, as a 4 x 4 transform."""
    x, y, z = axis
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    m = np.eye(4)
    m[:3, :3] = np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * (k @ k)
    return m


class Arm:
    def __init__(self, name, fast_base=False, hung=False):
        d = json.loads((ARMS / f"{name}.json").read_text())
        j = d["joints"]
        self.name, self.label, self.fast_base, self.hung = name, d["label"], fast_base, hung
        self.down = np.array([0.0, 0.0, 1.0 if hung else -1.0])  # the way gravity pulls
        self.servo_note = d["servo_note"]
        self.urdf_joints = [x["urdf_name"] for x in j]
        self.frames = [_frame(x["xyz"], x["rpy"]) for x in j]
        self.axes = [np.array(x["axis"]) / np.linalg.norm(x["axis"]) for x in j]
        self.limits = np.array([x["limits"] for x in j])
        self.masses = [(x["link_mass"], np.array(x["link_com"])) for x in j]  # the link each joint carries
        self.speed = np.array([x["servo_speed"] for x in j], float)    # no-load, rad/s
        self.torque = np.array([x["servo_torque"] for x in j], float)  # stall, N m
        if fast_base:
            self.speed[0], self.torque[0] = FAST_SPEED, FAST_TORQUE
            self.label += " + fast base servo"
        if hung:
            self.label += ", hung"
        self.tool, self.tool_side = np.array(d["tool"], float), np.array(d["tool_side"], float)
        self.straight = None if d["straight"] is None else np.array(d["straight"], float)
        if self.straight is not None:
            # Which way each joint turns: +1 if a positive angle tips the stick
            # forward (shoulder, elbow, wrist) or swings it toward +y (base).
            self.forward = np.ones(5)
            for i in (1, 2, 3):
                d_q = np.zeros(5)
                d_q[i] = 1e-4
                self.forward[i] = np.sign(self.tip(self.straight + d_q, 1.0)[0] - self.tip(self.straight - d_q, 1.0)[0])
            level = self.pose(0, np.pi / 2, 0)
            d_q = np.zeros(5)
            d_q[0] = 1e-4
            self.forward[0] = np.sign(self.tip(level + d_q, 1.0)[1] - self.tip(level - d_q, 1.0)[1])

    def pose(self, lift, elbow, wrist, base=0.0):
        """Joint angles for a pose given as forward tips from straight up.

        (0, 0, 0) is arm and stick in one line, pointing up. (0, 90 deg, 0)
        is the rest pose: upper arm upright, forearm and stick level.
        """
        return self.straight + self.forward * [base, lift, elbow, wrist, 0.0]

    def link_frames(self, q):
        m = np.eye(4)
        out = []
        for frame, axis, a in zip(self.frames, self.axes, q):
            m = m @ frame @ _turn(axis, a)
            out.append(m.copy())
        return out

    def skeleton(self, q, stick, tilt=0.0):
        """Points along the arm for joint angles q: base, five joints, stick tip.

        stick: stick length. tilt: angle between the stick and the wrist-roll
        axis; 0 means the stick continues the line of the forearm.
        Returns (7, 3). The last point is the tip, the one before it the
        stick's base.
        """
        frames = self.link_frames(q)
        pts = [np.zeros(3)] + [f[:3, 3] for f in frames]
        along = np.cos(tilt) * self.tool + np.sin(tilt) * self.tool_side
        pts.append(frames[-1][:3, 3] + stick * (frames[-1][:3, :3] @ along))
        return np.array(pts)

    def tip(self, q, stick, tilt=0.0):
        return self.skeleton(q, stick, tilt)[-1]

    def shoulder_load(self, q, stick, stick_mass=0.02):
        """Torque (N m) the shoulder-lift servo needs just to hold this pose still.

        An estimate: masses from the public model, and an assumed stick mass.
        """
        frames = self.link_frames(q)
        origin = frames[1][:3, 3]
        axis = frames[1][:3, :3] @ self.axes[1]
        parts = [(mass, (frames[i] @ np.array([*com, 1.0]))[:3])
                 for i, (mass, com) in enumerate(self.masses) if i >= 1]
        pts = self.skeleton(q, stick)
        parts.append((stick_mass, (pts[-1] + pts[-2]) / 2))
        total = sum(np.cross(where - origin, 9.81 * mass * self.down) for mass, where in parts)
        return float(abs(total @ axis))


def load(name, fast_base=False, hung=False):
    return Arm(name, fast_base, hung)


A = Arm("so101")  # the arm the functions below work on


def use(name, fast_base=False, hung=False):
    """Switch the arm every check uses. Returns it."""
    global A
    A = Arm(name, fast_base, hung)
    return A


def skeleton(q, stick, tilt=0.0):
    return A.skeleton(q, stick, tilt)


def tip(q, stick, tilt=0.0):
    return A.tip(q, stick, tilt)


def shoulder_load(q, stick, stick_mass=0.02):
    return A.shoulder_load(q, stick, stick_mass)


def jacobian(q, stick, tilt=0.0, h=1e-6):
    """How the tip moves for a small turn of each joint: (3, 5)."""
    q = np.asarray(q, float)
    cols = []
    for i in range(len(q)):
        d = np.zeros(len(q))
        d[i] = h
        cols.append((tip(q + d, stick, tilt) - tip(q - d, stick, tilt)) / (2 * h))
    return np.array(cols).T


def track(points, q_start, stick, tilt=0.0, home=None, pull=0.05):
    """Joint angles that carry the tip along a line of 3D points.

    Each step takes the smallest joint movement that reaches the next point,
    plus a gentle pull back toward the `home` pose so that a closed curve
    brings the arm back to where it started.

    Returns (angles (T, 5), miss (T,)): the miss is how far the tip ended
    from each point, which is large where the point is out of reach.
    """
    q = np.array(q_start, float)
    home = q.copy() if home is None else np.asarray(home, float)
    out, miss = [], []
    for target in points:
        jac = jacobian(q, stick, tilt)
        q = q + (np.eye(len(q)) - np.linalg.pinv(jac) @ jac) @ (pull * (home - q))
        for _ in range(8):
            err = target - tip(q, stick, tilt)
            if np.linalg.norm(err) < 1e-7:
                break
            jac = jacobian(q, stick, tilt)
            step = jac.T @ np.linalg.solve(jac @ jac.T + 1e-6 * np.eye(3), err)
            if np.abs(step).max() > 0.2:
                step *= 0.2 / np.abs(step).max()
            q = q + step
        out.append(q.copy())
        miss.append(np.linalg.norm(target - tip(q, stick, tilt)))
    return np.array(out), np.array(miss)
