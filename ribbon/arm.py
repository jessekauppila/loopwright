"""SO-101 geometry on paper: where the stick tip is, and how fast it can go.

The joint positions come from the public SO-101 model, not from a measured
arm:
https://github.com/TheRobotStudio/SO-ARM100/blob/main/Simulation/SO101/so101_new_calib.urdf
(read on Nov 30, 2026). The stick is assumed to start at the wrist-roll
output, in place of the gripper.

Units are metres and radians. x points forward from the base, z up.
"""
import numpy as np

JOINTS = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll"]

# (position, roll-pitch-yaw) of each joint in the frame of the one before,
# and its (lower, upper) limit. Every joint turns about its own z axis.
_ORIGINS = [
    ((0.0388353, 0.0, 0.0624), (3.14159, 0.0, -3.14159)),
    ((-0.0303992, -0.0182778, -0.0542), (-1.5708, -1.5708, 0.0)),
    ((-0.11257, -0.028, 0.0), (0.0, 0.0, 1.5708)),
    ((-0.1349, 0.0052, 0.0), (0.0, 0.0, -1.5708)),
    ((0.0, -0.0611, 0.0181), (1.5708, 0.0486795, 3.14159)),
]
LIMITS = np.array([(-1.91986, 1.91986), (-1.74533, 1.74533), (-1.69, 1.69),
                   (-1.65806, 1.65806), (-2.74385, 2.84121)])

# ST3215 servo at 12 V with no load: 45 RPM. Under load it will be slower.
SERVO_SPEED = 45 * 2 * np.pi / 60


def _frame(xyz, rpy):
    r, p, y = rpy
    cr, sr, cp, sp, cy, sy = np.cos(r), np.sin(r), np.cos(p), np.sin(p), np.cos(y), np.sin(y)
    m = np.eye(4)
    m[:3, :3] = [[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
                 [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
                 [-sp, cp * sr, cp * cr]]
    m[:3, 3] = xyz
    return m


_FRAMES = [_frame(*o) for o in _ORIGINS]


def skeleton(q, stick, tilt=0.0):
    """Points along the arm for joint angles q: base, five joints, stick tip.

    stick: stick length. tilt: angle between the stick and the wrist-roll
    axis; 0 means the stick continues the line of the forearm.
    Returns (7, 3). The last point is the tip, the one before it the stick's
    base.
    """
    m = np.eye(4)
    pts = [np.zeros(3)]
    for frame, a in zip(_FRAMES, q):
        c, s = np.cos(a), np.sin(a)
        turn = np.eye(4)
        turn[:2, :2] = [[c, -s], [s, c]]
        m = m @ frame @ turn
        pts.append(m[:3, 3].copy())
    along = np.array([np.sin(tilt), 0.0, -np.cos(tilt)])  # the tool points along -z
    pts.append(m[:3, 3] + stick * (m[:3, :3] @ along))
    return np.array(pts)


# Mass (kg) and centre of mass of the four links past the shoulder, each in
# its own joint's frame, from the same public model. The last is the gripper,
# standing in for whatever socket replaces it.
_MASSES = [
    (1, 0.103, (-0.0898471, -0.00838224, 0.0184089)),   # upper arm
    (2, 0.104, (-0.0980701, 0.00324376, 0.0182831)),    # forearm
    (3, 0.079, (-0.000103312, -0.0386143, 0.0281156)),  # wrist
    (4, 0.087, (0.000213627, 0.000245138, -0.025187)),  # gripper
]


def shoulder_load(q, stick, stick_mass=0.02):
    """Torque (N m) the shoulder-lift servo needs just to hold this pose still.

    An estimate: masses from the public model, and an assumed stick mass.
    """
    m = np.eye(4)
    frames = []
    for frame, a in zip(_FRAMES, q):
        c, s = np.cos(a), np.sin(a)
        turn = np.eye(4)
        turn[:2, :2] = [[c, -s], [s, c]]
        m = m @ frame @ turn
        frames.append(m.copy())
    origin, axis = frames[1][:3, 3], frames[1][:3, 2]
    parts = [(mass, (frames[i] @ np.array([*com, 1.0]))[:3]) for i, mass, com in _MASSES]
    pts = skeleton(q, stick)
    parts.append((stick_mass, (pts[-1] + pts[-2]) / 2))
    total = sum(np.cross(where - origin, [0.0, 0.0, -9.81 * mass]) for mass, where in parts)
    return float(abs(total @ axis))


def tip(q, stick, tilt=0.0):
    return skeleton(q, stick, tilt)[-1]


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
