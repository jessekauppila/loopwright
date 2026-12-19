"""What the gripper servo adds if it swings the stick. On paper, SO-101 only.

The stick is fixed to the moving jaw's pivot in place of the jaw, so servo 6
becomes one more swing joint. The wrist-roll servo chooses which way that
joint acts: in the plane of the swing, or sideways across it.

    python ribbon/jaw.py                      table: arm on a table and hung, three figure sizes
    python ribbon/jaw.py --lean 1             the same with the shoulder swinging too
    python ribbon/jaw.py --view sideways      show the jaw sharing the base joint's turn, in Rerun
    python ribbon/jaw.py --view sideways --hung --size 100 --share 0.5
    python ribbon/jaw.py --view swing         show the jaw adding to the swing
    python ribbon/jaw.py --view locked        the jaw held still, for comparison
    python ribbon/jaw.py --circles            circles over the top of the dome, base joint still
    python ribbon/jaw.py --spirals            spirals, four times round
    python ribbon/jaw.py --view spiral --size 80
    python ribbon/jaw.py --sequence           a circle, then a spiral, then the figure-eight, in one recording

The jaw joint's place and axis are from the public SO-101 model; its travel
and where the stick sits are from the holder's drawing (HOLDERS below; the
second holder unless --holder v1). The weight of the holder is a guess. Nothing here was measured, and the same
things are left out as in dynamics.py: the servos' own motors and gears,
friction, the stick's bend and the ribbon's pull.
"""
import argparse
import datetime
import json
import pathlib
import subprocess
import sys

import numpy as np

import arm
import colours as colour
from arm import _frame, _turn
from patterns import PATTERNS

RUNS = pathlib.Path(__file__).resolve().parent.parent / "runs"
NAMES = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "jaw"]

# The "gripper" joint of so101_new_calib.urdf, in the wrist-roll link's frame.
JAW_FRAME = _frame([0.0202, 0.0188, -0.0234], [1.5708, 0.0, 0.0])
JAW_AXIS = np.array([0.0, 0.0, 1.0])
JAW_MASS, JAW_COM = 0.012, np.array([-0.00157495, -0.0300244, 0.0192755])
# The two stick holders, each in place of the moving jaw. All in the jaw's frame, metres and radians.
#   limits: the jaw travel to keep to in software.  inline: the jaw angle that puts the stick in line with the forearm.
#   butt: how far out from the jaw's axis the stick's butt end is.  side: how far the stick sits off the axis, across it.
#   added: what the holder and its hardware weigh beyond the stock jaw's 12 g. A guess for both.
#   clamp: a box round the part that holds the stick, for the collision check: from, to, half-width, half-height.
HOLDERS = {
    # hardware/ribbon-stick-holder: bolted clamp, stick turned 45 degrees. Printed Dec 2026, not yet fitted.
    "v1": {"folder": "ribbon-stick-holder", "limits": (-0.174533, 1.74533), "inline": np.radians(45), "butt": 0.036,
           "side": 0.0, "added": 0.015, "clamp": (0.032, 0.076, 0.009, 0.014)},
    # hardware/ribbon-stick-holder-v2: fork, two hose clamps, pointed collet. Stops at 45 degrees each way; keep to 42.
    # Not printed. added: fork 11.6 g and collet 3.3 g from the slicer, two clamps guessed at 6 g each, less the jaw.
    "v2": {"folder": "ribbon-stick-holder-v2", "limits": (-np.radians(42), np.radians(42)), "inline": 0.0, "butt": 0.028,
           "side": -0.001, "added": 0.015, "clamp": (0.028, 0.068, 0.014, 0.010)},
}
STICK_PLANE = 0.0189  # the stick lies in the gripper's middle plane, this far along the jaw's axis


def use_holder(name):
    """Choose which stick holder the model describes."""
    global HOLDER, JAW_LIMITS, INLINE, STICK_BUTT, STICK_SIDE, HOLDER_MASS
    h = HOLDERS[name]
    HOLDER, JAW_LIMITS, INLINE, STICK_BUTT, STICK_SIDE, HOLDER_MASS = name, h["limits"], h["inline"], h["butt"], h["side"], h["added"]


use_holder("v2")

SHARES = (0.25, 0.5, 0.75, 1.0)


def _arm():
    if arm.A.name != "so101":
        sys.exit("jaw.py knows the jaw joint of the SO-101 only")
    return arm.A


def stick_dir():
    """The stick's direction in the jaw's own frame."""
    return (JAW_FRAME[:3, :3] @ _turn(JAW_AXIS, INLINE)[:3, :3]).T @ _arm().tool


def stick_start():
    """Where the stick's butt end is, in the jaw's own frame."""
    return STICK_BUTT * stick_dir() + STICK_PLANE * JAW_AXIS + STICK_SIDE * np.array([1.0, 0.0, 0.0])


def speeds():
    A = _arm()
    return np.append(A.speed, A.speed[4]), np.append(A.torque, A.torque[4])


def limits():
    return np.vstack([_arm().limits, JAW_LIMITS])


def jaw_frame(q):
    return _arm().link_frames(q[:5])[-1] @ JAW_FRAME @ _turn(JAW_AXIS, q[5])


def stick_ends(q, stick):
    """The stick's butt end and tip for joint angles q."""
    m = jaw_frame(q)
    start = m[:3, 3] + m[:3, :3] @ stick_start()
    return start, start + stick * (m[:3, :3] @ stick_dir())


def tip(q, stick):
    return stick_ends(q, stick)[1]


def jacobian(q, stick, h=1e-6):
    """How the tip moves for a small turn of each of the six joints: (3, 6)."""
    cols = []
    for i in range(6):
        d = np.zeros(6)
        d[i] = h
        cols.append((tip(q + d, stick) - tip(q - d, stick)) / (2 * h))
    return np.array(cols).T


def pose(lift, elbow, wrist, base=0.0, roll=0.0, jaw=None):
    q = np.zeros(6)
    q[:5] = _arm().pose(lift, elbow, wrist, base)
    q[4], q[5] = roll, INLINE if jaw is None else jaw
    return q


def rolls():
    """Wrist-roll angles that put the jaw's axis along the wrist's axis
    (the jaw then adds to the swing), and square to it (the jaw acts sideways)."""
    A = _arm()
    grid = np.linspace(-1.6, 1.6, 6401)
    align = []
    for r in grid:
        q = pose(0, np.pi / 2, 0, roll=r)
        wrist_axis = A.link_frames(q[:5])[3][:3, :3] @ A.axes[3]
        align.append(abs((jaw_frame(q)[:3, :3] @ JAW_AXIS) @ wrist_axis))
    align = np.array(align)
    return float(grid[align.argmax()]), float(grid[align.argmin()])


def gait(stick, size, slim=0.5, fold=40, lean=0.0, curl=1.0, flick=1.0, snap=0.0, roll=0.0, per_loop=1440):
    """The dome figure-eight as mounts.check_dome draws it, on six joints.

    snap: how much the jaw bends along with the swing, as flick does for the
    wrist. It only adds to the swing when `roll` lines the jaw up with the wrist.
    Returns joint angles (per_loop + 1, 6), closed.
    """
    A = _arm()
    f = np.radians(fold)
    pan = A.skeleton(A.pose(-f, 2 * f, -f), stick)[1][:2]
    lifts = np.linspace(-0.5, 0.5, 2001)
    top = float(np.interp(0.0, [tip(pose(-f + a, 2 * f, -f, roll=roll), stick)[0] - pan[0] for a in lifts], lifts))
    probe = pose(-f + top, 2 * f, -f, roll=roll)
    d = np.zeros(6)
    d[5] = 1e-4
    sign = np.sign(tip(probe + d, stick)[0] - tip(probe - d, stick)[0]) or 1.0

    def swung(a):
        return pose(-f + top + lean * a, 2 * f + curl * a, -f + flick * a, roll=roll, jaw=INLINE + sign * snap * a)

    swing = np.linspace(-2.0, 2.0, 4001)
    tips = np.array([tip(swung(a), stick) for a in swing])
    travelled = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(tips, axis=0), axis=1))])
    travelled -= np.interp(0.0, swing, travelled)
    u = (np.arange(per_loop) + 0.5) / per_loop
    flat = PATTERNS["figure-eight"](u, size / 100) * [1.0, slim]
    heading = np.unwrap(2 * np.arctan2(flat[:, 1], flat[:, 0]), period=2 * np.pi) / 2
    heading -= np.pi * np.round(heading.mean() / np.pi)
    along = flat[:, 0] * np.cos(heading) + flat[:, 1] * np.sin(heading)
    angle = np.interp(along, travelled, swing)
    q = np.array([swung(a) for a in angle])
    q[:, 0] = heading * A.forward[0]
    q = np.roll(q, -int(angle.argmax()), axis=0)
    return np.vstack([q, q[:1]])


def share_sideways(q_ref, stick, share):
    """The same tip path with the base joint turning only (1 - share) of the
    way. The jaw, turned sideways, makes up the rest; the shoulder, elbow and
    wrist shift a little to keep the tip on the path.

    Returns (angles, miss): the miss is the furthest the tip ends from the path.
    """
    free = [1, 2, 3, 5]
    out, worst = [], 0.0
    for q0 in q_ref:
        x = tip(q0, stick)
        q = q0.copy()
        q[0] *= 1 - share
        for _ in range(40):
            err = x - tip(q, stick)
            if np.linalg.norm(err) < 1e-9:
                break
            step = np.linalg.pinv(jacobian(q, stick)[:, free]) @ err
            if np.abs(step).max() > 0.2:
                step *= 0.2 / np.abs(step).max()
            q[free] += step
        worst = max(worst, float(np.linalg.norm(x - tip(q, stick))))
        out.append(q)
    return np.array(out), worst


def motion(mode, stick, size, share=0.5, snap=1.0, **gait_settings):
    """Joint angles for one way of using the jaw: 'locked', 'swing' or 'sideways'."""
    along, square = rolls()
    if mode == "locked":
        return gait(stick, size, roll=along, **gait_settings)
    if mode == "swing":
        return gait(stick, size, snap=snap, roll=along, **gait_settings)
    if mode in ("circle", "spiral"):
        pts, q0 = round_path(stick, size, turns=1 if mode == "circle" else 4)
        q, miss = follow(pts, q0, stick)
        if miss > 1e-4:
            raise ValueError(f"the tip leaves the path by {miss * 1000:.1f} mm")
        return q
    q, miss = share_sideways(gait(stick, size, roll=square, **gait_settings), stick, share)
    if miss > 1e-4:
        raise ValueError(f"the tip leaves the path by {miss * 1000:.1f} mm")
    return q


def top_pose(stick, fold=40, roll=0.0):
    """The squat pose that holds the tip straight above the base joint."""
    A = _arm()
    f = np.radians(fold)
    pan = A.skeleton(A.pose(-f, 2 * f, -f), stick)[1][:2]
    lifts = np.linspace(-0.5, 0.5, 2001)
    top = float(np.interp(0.0, [tip(pose(-f + a, 2 * f, -f, roll=roll), stick)[0] - pan[0] for a in lifts], lifts))
    return pose(-f + top, 2 * f, -f, roll=roll)


def round_path(stick, size, turns=1, fold=40, per_loop=720):
    """Points for a circle (turns=1) or a spiral over the top of the dome.

    The path lies on the ball the tip sweeps about the shoulder, centred
    straight above the base. size: the widest it gets, in cm, measured over
    the dome. A spiral winds out from a quarter of that and back in, `turns`
    times round in all, so it closes.
    Returns (points, start pose).
    """
    A = _arm()
    _, square = rolls()
    q0 = top_pose(stick, fold, square)
    top = tip(q0, stick)
    shoulder = A.link_frames(q0[:5])[1][:3, 3]
    centre = np.array([top[0], top[1], shoulder[2]])
    radius = top[2] - shoulder[2]
    u = (np.arange(turns * per_loop + 1)) / (turns * per_loop)
    wide = (size / 200) / radius  # angle from the top at the widest
    if turns > 1:
        wide = wide * (0.25 + 0.75 * (1 - np.cos(2 * np.pi * u)) / 2)
    around = 2 * np.pi * turns * u
    pts = centre + radius * np.stack([np.sin(wide) * np.cos(around), np.sin(wide) * np.sin(around),
                                      np.cos(wide) * np.ones_like(around)], axis=1)
    return pts, q0


def follow(points, q0, stick, free=(1, 2, 3, 5), pull=0.05):
    """Joint angles that carry the tip along a closed line of points with the
    base joint (and wrist roll) held still. It goes round twice and keeps the
    second time, with a gentle pull toward the start pose so the joints close.

    Returns (angles, miss).
    """
    free = list(free)
    q = q0.copy()
    for lap in range(2):
        out, worst = [], 0.0
        for x in points:
            jac = jacobian(q, stick)[:, free]
            q[free] += (np.eye(len(free)) - np.linalg.pinv(jac) @ jac) @ (pull * (q0[free] - q[free]))
            for _ in range(20):
                err = x - tip(q, stick)
                if np.linalg.norm(err) < 1e-9:
                    break
                step = np.linalg.pinv(jacobian(q, stick)[:, free]) @ err
                if np.abs(step).max() > 0.2:
                    step *= 0.2 / np.abs(step).max()
                q[free] += step
            worst = max(worst, float(np.linalg.norm(x - tip(q, stick))))
            out.append(q.copy())
    return np.array(out), worst


def rounds(stick, sizes=(20, 40, 60, 80, 100), turns=1):
    """Circles (or spirals) over the top of the dome, drawn with the base still."""
    before = (arm.A.name, arm.A.fast_base, arm.A.hung)
    what = "circle" if turns == 1 else f"spiral, {turns} times round"
    print(f"SO-101, {what} over the top of the dome, base joint still, jaw turned sideways, stick {stick * 100:g} cm")
    print("Without the jaw joint the arm cannot draw these at all: the base joint would have to turn right round.")
    print("steady: one tip speed all the way round, from joint speed alone.   torque ok to: the same with servo torque counted.")
    print(f"jaw range: the jaw angles used; holder {HOLDER} allows {np.degrees(JAW_LIMITS[0]):.0f} to {np.degrees(JAW_LIMITS[1]):.0f}.\n")
    print(f"{'':<7}{'size cm':>8}{'steady m/s':>12}  {'limited by':<14}{'torque ok to':>13}  {'runs out first':<15}"
          f"{'turns a second':>15}{'jaw range deg':>16}   travel deg: shoulder elbow wrist jaw")
    rows = []
    for hung in (False, True):
        arm.use(before[0], before[1], hung)
        for size in sizes:
            pts, q0 = round_path(stick, size, turns)
            q, miss = follow(pts, q0, stick)
            where = "hung" if hung else "table"
            if miss > 1e-4:
                print(f"{where:<7}{size:>8}{'out of reach':>26}")
                continue
            r = report(q, stick)
            jaw_range = f"{np.degrees(q[:, 5].min()):.0f} to {np.degrees(q[:, 5].max()):.0f}"
            if not r["ok"]:
                print(f"{where:<7}{size:>8}{'past a joint limit':>26}{'':>44}{jaw_range:>16}")
                continue
            length = float(np.linalg.norm(np.diff(r['loop'], axis=0), axis=1).sum())
            t = r["joint_travel_deg"]
            print(f"{where:<7}{size:>8}{r['steady_m_s']:>12.2f}  {r['steady_limited_by']:<14}{r['torque_ok_to_m_s']:>13.2f}  "
                  f"{r['torque_runs_out']:<15}{turns * r['torque_ok_to_m_s'] / length:>15.1f}{jaw_range:>16}   {[t[1], t[2], t[3], t[5]]}")
            rows.append({"where": where, "size_cm": size, "turns": turns, "jaw_range": jaw_range,
                         **{k: v for k, v in r.items() if k not in ("loop", "turn_per_metre")}})
        print()
    arm.use(*before)
    return rows


def stick_mass(stick):
    """What a stick of this length is taken to weigh, kg: 20 g up to 60 cm, then 33 g a metre. A guess.
    A 4 mm solid fibreglass rod is about 24 g a metre; 33 puts a 2.7 m fly rod at 90 g."""
    return max(0.02, 0.033 * stick)


def build(stick, mass=None):
    """A MuJoCo model of the arm with the stick on the jaw joint."""
    import mujoco

    stick_kg = stick_mass(stick) if mass is None else mass

    A = _arm()
    out = [f'<mujoco><option gravity="{" ".join(map(str, 9.81 * A.down))}"/><worldbody>']
    frames = list(A.frames) + [JAW_FRAME]
    axes = list(A.axes) + [JAW_AXIS]
    lump = JAW_MASS + HOLDER_MASS
    masses = list(A.masses) + [(lump, JAW_COM * JAW_MASS / lump)]
    for name, frame, axis, (mass, com) in zip(NAMES, frames, axes, masses):
        quat = np.zeros(4)
        mujoco.mju_mat2Quat(quat, frame[:3, :3].flatten())
        r = 0.01 if name == "jaw" else 0.03  # spread of the lump, metres
        i = mass * r * r
        out.append(f'<body name="{name}" pos="{" ".join(map(str, frame[:3, 3]))}" quat="{" ".join(map(str, quat))}">'
                   f'<joint name="{name}" type="hinge" axis="{" ".join(map(str, axis))}"/>'
                   f'<inertial pos="{" ".join(map(str, com))}" mass="{mass}" diaginertia="{i} {i} {i}"/>')
    out.append(f'<body name="stick"><geom type="capsule" fromto="{" ".join(map(str, stick_start()))} {" ".join(map(str, stick_start() + stick * stick_dir()))}" size="0.002" mass="{stick_kg}"/></body>')
    out.append("</body>" * 6 + "</worldbody></mujoco>")
    model = mujoco.MjModel.from_xml_string("".join(out))
    return model, mujoco.MjData(model)


def torques(q, dq, ddq, stick):
    import mujoco

    model, data = build(stick)
    out = np.empty_like(q)
    for i in range(len(q)):
        data.qpos[:], data.qvel[:], data.qacc[:] = q[i], dq[i], ddq[i]
        mujoco.mj_inverse(model, data)
        out[i] = data.qfrc_inverse
    return out


def torque_ok(angles, loop, stick):
    """Fastest steady tip speed the servos' torque allows, and the joint that runs out."""
    from dynamics import along_loop

    q, dq, ddq = along_loop(angles, loop)
    speed, torque = speeds()
    lo, hi, joint = 0.0, 30.0, "-"
    for _ in range(30):
        v = (lo + hi) / 2
        need = np.abs(torques(q, dq * v, ddq * v * v, stick))
        have = torque * np.clip(1 - np.abs(dq * v) / speed, 1e-6, None)
        used = need / have
        if used.max() > 1:
            hi, joint = v, NAMES[int(used.max(axis=0).argmax())]
        else:
            lo = v
    return lo, joint


def report(q, stick, at=2.5):
    """Speeds, loads and travel for one closed motion."""
    from dynamics import along_loop

    speed, _ = speeds()
    loop = np.array([tip(a, stick) for a in q])
    seg = np.linalg.norm(np.diff(loop, axis=0), axis=1)
    per_m = np.abs(np.diff(q, axis=0)) / seg[:, None]
    limit = (speed / np.maximum(per_m, 1e-9)).min(axis=1)
    busiest = (per_m / speed).argmax(axis=1)
    mid = (loop[:-1] + loop[1:]) / 2
    high = mid[:, 2] > mid[:, 2].max() - 0.002
    lim = limits()
    in_limits = bool(((q >= lim[:, 0] - 1e-6) & (q <= lim[:, 1] + 1e-6)).all())
    lowest = min(min(tip(a, stick)[2], jaw_frame(a)[2, 3]) for a in q[::8])
    ok_to, runs_out = torque_ok(q, loop, stick)
    qs, dq, ddq = along_loop(q, loop)
    peak = np.abs(torques(qs, dq * at, ddq * at**2, stick)).max(axis=0) / 9.81 * 100
    return {
        "ok": in_limits and lowest > 0.05, "within_joint_limits": in_limits,
        "steady_m_s": float(limit.min()), "steady_limited_by": NAMES[int(busiest[limit.argmin()])],
        "over_top_m_s": float(limit[high].min()),
        "torque_ok_to_m_s": ok_to, "torque_runs_out": runs_out,
        "peak_torque_kg_cm": peak.round(1).tolist(),
        "joint_travel_deg": np.degrees(q.max(axis=0) - q.min(axis=0)).round(0).astype(int).tolist(),
        "jaw_accel_deg_s2": float(np.degrees(np.abs(ddq[:, 5]).max() * at**2)),
        "loop": loop, "turn_per_metre": per_m,
    }


def best_sideways(stick, size, **gait_settings):
    """The share of the turn that gives the jaw's best torque-limited speed."""
    best = None
    for share in SHARES:
        try:
            r = report(motion("sideways", stick, size, share=share, **gait_settings), stick)
        except ValueError:
            continue
        if r["ok"] and (best is None or r["torque_ok_to_m_s"] > best[1]["torque_ok_to_m_s"]):
            best = (share, r)
    return best


def table(stick, sizes=(150, 100, 60), **gait_settings):
    before = (arm.A.name, arm.A.fast_base, arm.A.hung)
    along, square = rolls()
    print(f"SO-101, dome figure-eight, slim 0.5, arm folded 40 degrees, stick {stick * 100:g} cm ({stick_mass(stick) * 1000:.0f} g), holder {HOLDER} adds {HOLDER_MASS * 1000:g} g (a guess)")
    print(f"jaw travel {np.degrees(JAW_LIMITS[0]):.0f} to {np.degrees(JAW_LIMITS[1]):.0f} deg; the stick is in line with the forearm at {np.degrees(INLINE):.0f}")
    print(f"wrist roll {np.degrees(along):.0f} deg puts the jaw in the swing, {np.degrees(square):.0f} deg turns it sideways")
    print("steady: one tip speed all the way round, from joint speed alone.   torque ok to: the same with servo torque counted.")
    print("jaw load: most the jaw servo needs at a steady 2.5 m/s.   jaw turnaround: its hardest acceleration at 2.5 m/s.\n")
    print(f"{'':<9}{'figure cm':>10}  {'jaw':<28}{'steady m/s':>11}{'over top':>10}{'torque ok to':>14}  {'runs out first':<15}"
          f"{'jaw load kg cm':>15}{'jaw turnaround deg/s2':>23}{'jaw travel deg':>16}")
    rows = []
    for hung in (False, True):
        arm.use(before[0], before[1], hung)
        for size in sizes:
            cases = [("held still", report(motion("locked", stick, size, **gait_settings), stick)),
                     ("adds to the swing", report(motion("swing", stick, size, **gait_settings), stick))]
            best = best_sideways(stick, size, **gait_settings)
            if best:
                cases.append((f"sideways, {best[0]:g} of the turn", best[1]))
            for label, r in cases:
                where = "hung" if hung else "table"
                if not r["ok"]:
                    print(f"{where:<9}{size:>10}  {label:<28}{'cannot make this movement':>35}")
                    continue
                print(f"{where:<9}{size:>10}  {label:<28}{r['steady_m_s']:>11.2f}{r['over_top_m_s']:>10.1f}{r['torque_ok_to_m_s']:>14.2f}"
                      f"  {r['torque_runs_out']:<15}{r['peak_torque_kg_cm'][5]:>15.1f}{r['jaw_accel_deg_s2']:>23.0f}{r['joint_travel_deg'][5]:>16}")
                rows.append({"where": where, "size_cm": size, "jaw": label,
                             **{k: v for k, v in r.items() if k not in ("loop", "turn_per_metre")}})
            print()
    arm.use(*before)
    return rows


def _record(run_id, about, shown, times, angles, stick, ribbon, paths, lines=None, scores=None, marks=None, weight=80.0):
    """Write a Rerun recording of a motion: joint angles at each time.

    paths: list of (points, colours) for the tip's planned path, drawn still.
    lines: other things to draw moving, {name: ((T, n, 3) points, colour)}.
    scores: numbers to plot against time in place of the joint angles, {name: (T,) values}.
    marks: still points to draw, {name: (point, colour)}.
    weight: the physics ribbon's weight, grams per square metre.
    Returns (path, the physics ribbon at each time).
    """
    import rerun as rr
    import rerun.blueprint as rrb

    from fetch_arms import urdf_path
    from holder_model import ribbon_urdf
    from physics import simulate

    A = _arm()
    RUNS.mkdir(exist_ok=True)
    path = RUNS / f"{run_id}.rrd"
    # Start the camera where it takes in the base, the whole pattern and the ribbon hanging from it.
    seen = np.array([tip(a, stick) for a in angles[::10]])
    seen = np.vstack([seen, seen + 0.5 * ribbon * A.down, np.zeros((1, 3))])
    middle = (seen.min(axis=0) + seen.max(axis=0)) / 2
    away = np.array([0.6, -1.0, 0.0]) - 0.8 * A.down
    eye = middle + away / np.linalg.norm(away) * 1.7 * np.linalg.norm(np.ptp(seen, axis=0))
    blueprint = rrb.Blueprint(
        rrb.Horizontal(
            rrb.Spatial3DView(origin="/", contents=["/arm/**", "/tip/**", "/ribbon/**", "/mark/**"], name="Arm (metres)",
                               eye_controls=rrb.EyeControls3D(position=eye, look_target=middle, eye_up=-A.down)),
            rrb.Vertical(
                rrb.TimeSeriesView(origin="/joint_speed", name="Joint speed (deg/s)"),
                rrb.TimeSeriesView(origin="/score", name="Score") if scores else rrb.TimeSeriesView(origin="/joint_angle", name="Joint angle (deg)"),
                rrb.TextDocumentView(origin="/run", name="Run"),
            ),
            column_shares=[3, 2],
        ),
        collapse_panels=True,
    )
    rr.init("loopwright_ribbon_jaw", recording_id=run_id)
    rr.save(path, default_blueprint=blueprint)
    rr.log("/", rr.ViewCoordinates.RIGHT_HAND_Z_DOWN if A.hung else rr.ViewCoordinates.RIGHT_HAND_Z_UP, static=True)

    with_holder = ribbon_urdf(HOLDER)
    model = with_holder or urdf_path(A.name)
    drawn = (f"The arm is drawn with the stick holder in place of the jaws (hardware/{HOLDERS[HOLDER]['folder']}); it has not been fitted to an arm."
             if with_holder else
             "The arm is drawn with its stock gripper; the stick starts where the holder would hold it.")
    doc = [f"# {run_id}", "", about, "",
           "On paper only: joint geometry from the public SO-101 model, servo figures from the maker.", drawn,
           "The yellow ribbon is the physics guess (see physics.py): not measured, and it passes through the arm and whatever the arm is bolted to.",
           "", "| | |", "| --- | --- |"] + [f"| {k} | {val} |" for k, val in shown.items()]
    rr.log("run/summary", rr.TextDocument("\n".join(doc), media_type="text/markdown"), static=True)
    for i, (points, colours) in enumerate(paths):
        rr.log(f"tip/path/{i}", rr.LineStrips3D(np.stack([points[:-1], points[1:]], axis=1), colors=colours, radii=0.003), static=True)

    joints = None
    if model.exists():
        from rerun.urdf import UrdfTree
        tree = UrdfTree.from_file_path(model, entity_path_prefix="arm/model")
        tree.log_to_recording()
        by_name = {j.name: j for j in tree.joints()}
        joints = [by_name[n] for n in A.urdf_joints + ["gripper"]]
        ours = ["arm/stick", "arm/body", "tip/point", "ribbon/hanging_at_start", "ribbon/physics"]
        ours += [f"ribbon/{name}" for name in (lines or {})] + [f"mark/{name}" for name in (marks or {})]
        for entity in ours + [f"tip/path/{i}" for i in range(len(paths))]:
            rr.log(entity, rr.CoordinateFrame(tree.root_link().name), static=True)
    else:
        print("  drawing the arm as lines; run ribbon/fetch_arms.py once for the real shape")
    tips = np.array([tip(a, stick) for a in angles])
    drop = 1.0 if A.hung else min(1.0, tips[0][2])
    rr.log("ribbon/hanging_at_start", rr.LineStrips3D([[tips[0], tips[0] + drop * A.down]], colors=colour.HANGING, radii=0.002), static=True)
    for name in NAMES:
        rr.log(f"joint_speed/{name}", rr.SeriesLines(names=name), static=True)
        rr.log(f"joint_angle/{name}", rr.SeriesLines(names=name), static=True)
    rr.log("joint_speed/servo_limit", rr.SeriesLines(names="servo limit", colors=[255, 255, 255]), static=True)

    speed_limit, _ = speeds()
    rate = np.degrees(np.gradient(angles, times, axis=0))
    cloth = simulate(tips, 60, ribbon, weight=weight, down=A.down)
    for name, (point, mark_colour) in (marks or {}).items():
        rr.log(f"mark/{name}", rr.Points3D([point], colors=mark_colour, radii=0.02, labels=name), static=True)
    slug = {name: "".join(c if c.isalnum() else "_" for c in name) for name in (scores or {})}
    for name in slug:
        rr.log(f"score/{slug[name]}", rr.SeriesLines(names=name), static=True)
    for i, t in enumerate(times):
        rr.set_time("time", duration=float(t))
        if joints:
            for j, joint in enumerate(joints):
                rr.log(f"arm/joints/{NAMES[j]}", joint.compute_transform(float(angles[i][j]), clamp=False))
        else:
            pts = [np.zeros(3)] + [f[:3, 3] for f in A.link_frames(angles[i][:5])] + [jaw_frame(angles[i])[:3, 3]]
            rr.log("arm/body", rr.LineStrips3D([pts], colors=colour.ARM_LINES, radii=0.008))
        rr.log("arm/stick", rr.LineStrips3D([list(stick_ends(angles[i], stick))], colors=colour.STICK, radii=0.003))
        rr.log("tip/point", rr.Points3D([tips[i]], colors=colour.TIP, radii=0.01))
        rr.log("ribbon/physics", rr.LineStrips3D([cloth[i]], colors=colour.PHYSICS, radii=0.006))
        for name, (frames, line_colour) in (lines or {}).items():
            rr.log(f"ribbon/{name}", rr.LineStrips3D([frames[i]], colors=line_colour, radii=0.004))
        for name, values in (scores or {}).items():
            rr.log(f"score/{slug[name]}", rr.Scalars(float(values[i])))
        for j, name in enumerate(NAMES):
            rr.log(f"joint_speed/{name}", rr.Scalars(float(abs(rate[i][j]))))
            rr.log(f"joint_angle/{name}", rr.Scalars(float(np.degrees(angles[i][j]))))
        rr.log("joint_speed/servo_limit", rr.Scalars(float(np.degrees(speed_limit[5]))))
    rr.disconnect()
    (RUNS / f"{run_id}.json").write_text(json.dumps({"run_id": run_id, "kind": "jaw check, on paper", "results": shown}, indent=2))
    return path, cloth


def view(mode, stick, size, share=0.5, speed=None, loops=3, ribbon=1.0, **gait_settings):
    """Write a Rerun recording of one way of using the jaw."""
    from mounts import between, timeline

    A = _arm()
    q = motion(mode, stick, size, share=share, **gait_settings)
    r = report(q, stick)
    if not r["ok"]:
        sys.exit("the arm cannot make this movement")
    shown_speed = speed or r["torque_ok_to_m_s"]
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_id = f"jaw-{stamp}-{'hung-' if A.hung else ''}{mode if mode in ('circle', 'spiral') else mode + '-figure-eight'}-{size:g}cm-stick{stick * 100:g}cm"
    about = {"locked": "The jaw is held still; the stick stays in line with the forearm",
             "swing": "The jaw bends along with the elbow and wrist, adding to the swing",
             "sideways": f"The jaw is turned sideways and takes {share:g} of the base joint's turn",
             "circle": "A circle over the top with the base joint still: the jaw moves the tip sideways, the other joints front to back",
             "spiral": "A spiral over the top with the base joint still: the jaw moves the tip sideways, the other joints front to back"}[mode]
    shown = {"arm": A.label, "jaw": mode, "figure_cm": size, "stick_m": stick, "tip_speed_shown_m_s": round(shown_speed, 2),
             "steady_m_s": round(r["steady_m_s"], 2), "steady_limited_by": r["steady_limited_by"],
             "torque_ok_to_m_s": round(r["torque_ok_to_m_s"], 2), "torque_runs_out": r["torque_runs_out"],
             "joint_travel_deg": r["joint_travel_deg"], "holder_g_guess": HOLDER_MASS * 1000, "ribbon_m": ribbon}
    if mode == "sideways":
        shown["share_of_turn"] = share
    # The path, purple where the joints hold the tip back most, cyan where it is freest.
    speed_limit, _ = speeds()
    limit = (speed_limit / np.maximum(r["turn_per_metre"], 1e-9)).min(axis=1)
    mix = np.clip((limit - limit.min()) / max(np.ptp(limit), 1e-9), 0, 1)[:, None]
    colours = ((1 - mix) * np.array(colour.PATH_SLOW) + mix * np.array(colour.PATH_FREE)).astype(int)
    times, _, where = timeline(r["loop"], shown_speed, loops)
    path, _ = _record(run_id, about + ".", shown, times, between(q, where), stick, ribbon, [(r["loop"], colours)])
    print(f"run {run_id}\n  shown at {shown_speed:.2f} m/s; torque allows {r['torque_ok_to_m_s']:.2f}, joint speed {r['steady_m_s']:.2f}\n  recording: {path}")
    return path


def paced(q, stick, speed, loops, ramp=0.6, fps=60):
    """Joint angles at each frame for going round a closed motion `loops` times,
    easing up to `speed` at the start and back to rest at the end."""
    from mounts import between

    loop = np.array([tip(a, stick) for a in q])
    arc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(loop, axis=0), axis=1))])
    seconds = loops * arc[-1] / speed + ramp  # each ramp covers half the ground it would at full speed
    t = np.arange(int(round(seconds * fps)) + 1) / fps
    x = np.clip(np.minimum(t, seconds - t) / ramp, 0.0, 1.0)
    v = speed * x * x * (3 - 2 * x)
    travelled = np.concatenate([[0.0], np.cumsum((v[1:] + v[:-1]) / 2 / fps)])
    travelled *= loops * arc[-1] / travelled[-1]  # land exactly back at the start
    return between(q, np.interp(travelled % arc[-1], arc, np.arange(len(q))))


def eased(a, b, seconds=1.2, fps=60):
    """Joint angles moving from pose a to pose b, starting and ending at rest."""
    x = np.linspace(0, 1, int(round(seconds * fps)) + 1)[1:-1, None]
    return a + (b - a) * (x * x * (3 - 2 * x))


def sequence(stick, ribbon=1.0, circle=None, spiral=None, eight=150, run_id=None, notes=""):
    """One recording: a circle over the top, then a spiral, then the figure-eight.

    The circle and spiral default to sizes the stick can reach (a 60 cm stick: 40 and 60 cm).
    Each is shown at 1.5 m/s (2.5 for the figure-eight), or at nine tenths of what torque allows if that is less.
    Returns (path, the table of results shown in the recording).
    """
    import collide

    A = _arm()
    _, square = rolls()
    circle, spiral = circle or round(200 * stick / 3), spiral or round(100 * stick)
    rest = top_pose(stick, 40, square)
    round_q = {}
    for name, size, turns in (("circle", circle, 1), ("spiral", spiral, 4)):
        pts, q0 = round_path(stick, size, turns)
        round_q[name], miss = follow(pts, q0, stick)
        if miss > 1e-4:
            sys.exit(f"the arm cannot reach a {size:g} cm {name}")
    acts = [(f"circle, {circle:g} cm", round_q["circle"], 1.5, 3),
            (f"spiral out to {spiral:g} cm and back", round_q["spiral"], 1.5, 1),
            (f"figure-eight, {eight:g} cm, jaw sharing the base's turn", motion("sideways", stick, eight), 2.5, 3)]
    frames, paths, rows, last = [], [], [], rest
    for name, q, speed, loops in acts:
        r = report(q, stick)
        speed = round(min(speed, 0.9 * r["torque_ok_to_m_s"]), 2)
        frames += [eased(last, q[0]), paced(q, stick, speed, loops)]
        last = q[0]
        paths.append((np.array([tip(a, stick) for a in q]), colour.PATH_FREE))
        rows.append(f"{name}: shown at {speed:g} m/s; torque allows {r['torque_ok_to_m_s']:.1f}")
    frames.append(eased(last, rest))
    angles = np.vstack(frames)
    times = np.arange(len(angles)) / 60
    lim = limits()
    inside = bool(((angles >= lim[:, 0] - 1e-6) & (angles <= lim[:, 1] + 1e-6)).all())
    near = collide.check(angles[::2], stick)
    worst = "nothing within 3 cm" if not near else "; ".join(f"{a} / {b} {gap * 100:.1f} cm" for (a, b), (gap, _) in near.items())
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_id = run_id or f"jaw-{stamp}-{'hung-' if A.hung else ''}sequence-circle-spiral-figure-eight-stick{stick * 100:g}cm"
    shown = {"arm": A.label, "stick_m": stick, "ribbon_m": ribbon, "seconds": round(float(times[-1]), 1),
             "within_joint_limits": inside, "jaw_range_deg": f"{np.degrees(angles[:, 5].min()):.0f} to {np.degrees(angles[:, 5].max()):.0f}",
             "collision_check": worst}
    shown |= {f"part_{i + 1}": row for i, row in enumerate(rows)}
    about = ("A circle over the top, then a spiral, then the figure-eight, with a short eased move between each. "
             "In the circle and spiral the base joint is still: the jaw moves the tip sideways and the other joints front to back. "
             "The moves between the figures are plain joint moves and were not planned as ribbon moves.")
    path, _ = _record(run_id, notes + about, shown, times, angles, stick, ribbon, paths)
    print(f"run {run_id}\n  {times[-1]:.0f} s; " + "; ".join(rows) + f"\n  joint limits kept: {inside}; collision check: {worst}\n  recording: {path}")
    return path, shown


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--stick", type=float, default=0.6, help="stick length, m (default 0.6)")
    ap.add_argument("--size", type=float, default=150, help="figure-eight length, cm (default 150)")
    ap.add_argument("--lean", type=float, default=0.0, help="shoulder's share of the swing (default 0, upper arm still)")
    ap.add_argument("--view", choices=["locked", "swing", "sideways", "circle", "spiral"], help="show one way of using the jaw in Rerun")
    ap.add_argument("--sequence", action="store_true", help="show a circle, then a spiral, then the figure-eight, in Rerun")
    ap.add_argument("--circles", action="store_true", help="table: circles over the top of the dome with the base still")
    ap.add_argument("--spirals", action="store_true", help="table: spirals over the top of the dome with the base still")
    ap.add_argument("--share", type=float, default=0.5, help="with --view sideways: share of the base's turn the jaw takes")
    ap.add_argument("--hung", action="store_true", help="with --view: hang the arm from above")
    ap.add_argument("--speed", type=float, help="with --view: tip speed to show, m/s (default: what torque allows)")
    ap.add_argument("--loops", type=int, default=3, help="with --view: times round the figure (default 3)")
    ap.add_argument("--ribbon", type=float, default=1.0, help="with --view: ribbon length, m (default 1.0)")
    ap.add_argument("--holder", choices=list(HOLDERS), default="v2", help="which stick holder (default v2: fork and hose clamps)")
    ap.add_argument("--no-view", action="store_true", help="with --view: write the files but do not open the viewer")
    args = ap.parse_args()
    arm.use("so101", hung=args.hung)
    use_holder(args.holder)
    if args.sequence:
        path, _ = sequence(args.stick, ribbon=args.ribbon)
        if not args.no_view:
            rerun = pathlib.Path(sys.executable).parent / "rerun"
            subprocess.Popen([str(rerun), "--port", "auto", "--bind", "127.0.0.1", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif args.circles or args.spirals:
        rounds(args.stick, turns=4 if args.spirals else 1)
    elif args.view:
        path = view(args.view, args.stick, args.size, share=args.share, speed=args.speed, loops=args.loops,
                    ribbon=args.ribbon, lean=args.lean)
        if not args.no_view:
            rerun = pathlib.Path(sys.executable).parent / "rerun"
            subprocess.Popen([str(rerun), "--port", "auto", "--bind", "127.0.0.1", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        table(args.stick, lean=args.lean)


if __name__ == "__main__":
    main()
