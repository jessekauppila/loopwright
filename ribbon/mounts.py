"""Compare ways of holding the stick, on paper. No arm needed.

    python ribbon/mounts.py                          print the comparison table
    python ribbon/mounts.py --stick 0.8              the same for an 80 cm stick
    python ribbon/mounts.py --only dome,dome-sideways
    python ribbon/mounts.py --view dome --pattern figure-eight --size 100
    python ribbon/mounts.py --explore                the dome figure-eight, slimmer and with a wrist flick
    python ribbon/mounts.py --view dome --pattern figure-eight --size 150 --slim 0.4 --flick 1
    python ribbon/mounts.py --gaits                  the dome figure-eight, straight arm against squat arm
    python ribbon/mounts.py --view dome --pattern figure-eight --size 150 --slim 0.5 \\
        --fold 40 --lean 0 --curl 1 --flick 1
    python ribbon/mounts.py --view forward-square --pattern circle --size 20
    python ribbon/mounts.py --compare                both arms, with and without a fast base servo

Add --arm so102 for Robonine's SO-ARM102 (default so101), and --fast-base to
put the fast ST3215-HS servo on the base joint.

For each mount, pattern and size it finds the fastest tip speed at which no
joint has to turn faster than the servo's no-load rating. That is an upper
estimate: a loaded servo is slower, and acceleration is not considered.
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
from arm import JOINTS, shoulder_load, skeleton, tip, track
from patterns import PATTERNS

RUNS = pathlib.Path(__file__).resolve().parent.parent / "runs"
FORWARD, SIDE, UP = np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])

QUARTER = np.pi / 2

# bend: how far the shoulder, elbow and wrist are each tipped forward from
#   "arm and stick in one line, straight up", in radians. It puts the tip at
#   the middle of the pattern. (0, QUARTER, 0) is the arm's rest pose: upper
#   arm upright, forearm and stick level.
# tilt: angle between the stick and the wrist-roll axis, degrees.
# plane: the two directions the pattern is drawn in, or "square" for the
#   plane square to the stick (side to side, and across the stick).
MOUNTS = {
    "straight-up": {
        "about": "Whole arm and stick in one line, straight up. Pattern in the arm's own plane, camera at the side",
        "bend": (0, 0, 0), "tilt": 0, "plane": (FORWARD, UP)},
    "up-bent": {
        "about": "Stick straight up, forearm level under it. Pattern in the arm's own plane, camera at the side",
        "bend": (0, QUARTER, -QUARTER), "tilt": 0, "plane": (FORWARD, UP)},
    "up-overhead": {
        "about": "Stick straight up, forearm level under it. Pattern flat above the arm, camera overhead",
        "bend": (0, QUARTER, -QUARTER), "tilt": 0, "plane": "square"},
    "lean-side": {
        "about": "Stick leaning forward 45 degrees. Pattern in the arm's own plane, camera at the side",
        "bend": (0, QUARTER, -QUARTER / 2), "tilt": 0, "plane": (FORWARD, UP)},
    "lean-square": {
        "about": "Stick leaning forward 45 degrees. Pattern square to the stick, camera looking down the stick",
        "bend": (0, QUARTER, -QUARTER / 2), "tilt": 0, "plane": "square"},
    "forward-square": {
        "about": "Stick pointing level at the camera. Pattern square to the stick, camera in front",
        "bend": (0, QUARTER, 0), "tilt": 0, "plane": "square"},
    "angled-square": {
        "about": "As forward-square, but the stick sits in a socket angled 15 degrees off the wrist",
        "bend": (0, QUARTER, 0), "tilt": 15, "plane": "square"},
    # Dome mounts: arm and stick in one line, swung about the shoulder so the
    # tip paints a dome. The pattern is wrapped over the top of the dome, its
    # middle straight above the base. Only the base and shoulder joints move.
    # turn: 0 puts the pattern's long way front to back, 90 side to side.
    "dome": {
        "about": "Arm and stick in one line, swung over the top. Pattern wrapped on the dome, long way front to back",
        "dome": True, "turn": 0, "tilt": 0, "sizes": (30, 60, 100, 150)},
    "dome-sideways": {
        "about": "The same, with the pattern turned so its long way runs side to side",
        "dome": True, "turn": 90, "tilt": 0, "sizes": (30, 60, 100, 150)},
}


def fastest(turn_per_metre):
    """Fastest tip speed at each row before some joint passes its servo's no-load speed."""
    return (arm.A.speed / np.maximum(turn_per_metre, 1e-9)).min(axis=-1)


def within_limits(q):
    lim = arm.A.limits
    return bool(((q >= lim[:, 0] - 1e-6) & (q <= lim[:, 1] + 1e-6)).all())


def plane_of(mount, stick):
    m = MOUNTS[mount]
    if m["plane"] != "square":
        return m["plane"]
    pts = skeleton(arm.A.pose(*m["bend"]), stick, np.radians(m["tilt"]))
    along = (pts[-1] - pts[-2]) / stick
    across = np.cross(along, SIDE)
    across /= np.linalg.norm(across)
    if across @ (UP - FORWARD) < 0:  # prefer up, or back toward the arm when the stick is vertical
        across = -across
    return SIDE, across


def check(mount, pattern, size_cm, stick, per_loop=360, **dome):
    """Trace one pattern with one mount. Returns a dict of results."""
    m = MOUNTS[mount]
    if m.get("dome"):
        return check_dome(mount, pattern, size_cm, stick, per_loop * 4, **dome)
    tilt = np.radians(m["tilt"])
    pose = arm.A.pose(*m["bend"])
    centre = tip(pose, stick, tilt)
    flat = PATTERNS[pattern](np.linspace(0, 1, per_loop + 1), size_cm / 100)
    side, across = plane_of(mount, stick)
    loop = centre + flat[:, :1] * side + flat[:, 1:] * across
    lead_in = np.linspace(centre, loop[0], 40)

    q, _ = track(lead_in, pose, stick, tilt, home=pose)
    q, _ = track(loop, q[-1], stick, tilt, home=pose)        # first time round, to settle
    q, miss = track(loop, q[-1], stick, tilt, home=pose)     # the round that is measured

    seg = np.linalg.norm(np.diff(loop, axis=0), axis=1)
    turn_per_metre = np.abs(np.diff(q, axis=0)) / seg[:, None]
    worst = turn_per_metre.max(axis=0)
    limiting = int((worst / arm.A.speed).argmax())
    reachable = bool(miss.max() < 0.001)
    in_limits = within_limits(q)
    top_speed = float(fastest(worst))
    return {
        "mount": mount, "pattern": pattern, "size_cm": size_cm, "stick_m": stick,
        "reachable": reachable, "within_joint_limits": in_limits,
        "max_tip_speed_m_s": top_speed if reachable and in_limits else None,
        "limiting_joint": JOINTS[limiting],
        "joint_travel_deg": np.degrees(q.max(axis=0) - q.min(axis=0)).round(1).tolist(),
        "ribbon_clearance_cm": clearance(pose, stick, tilt) * 100,
        "loops_per_s": top_speed / seg.sum() if reachable and in_limits else None,
        "angles": q, "loop": loop, "turn_per_metre": turn_per_metre, "start_pose": pose,
    }


def check_dome(mount, pattern, size_cm, stick, per_loop=1440, slim=1.0, flick=0.0,
               fold=0.0, curl=0.0, lean=1.0):
    """Trace a pattern wrapped over the top of the dome the tip can paint.

    The shoulder-lift joint swings the arm and stick over the top, forward
    and back; the base joint turns the direction of the swing. Size is
    measured along the path the tip takes over the top.

    slim: squeezes the pattern's short way. 1 is the plain pattern; 0.5 makes
        a figure-eight half as wide, so the base joint has less turning to do.
    flick: how much the wrist bends along with the shoulder. 0 keeps arm and
        stick in one line. 1 bends the wrist as far as the shoulder swings,
        the same way, so the stick turns twice as fast as either joint.
    fold: degrees. 0 is arm and stick in one line. 40 makes the arm squat: the
        upper arm leans back 40 degrees, the forearm forward 40, and the stick
        still stands upright above the base.
    curl: how much the elbow bends along with the swing (it needs a fold to
        have room to move both ways).
    lean: how much the shoulder swings. 1 is the plain swing, 0 holds the
        upper arm still, and below 0 leans it back as the stick goes forward.
    """
    m = MOUNTS[mount]
    f = np.radians(fold)
    A = arm.A
    pan_axis = skeleton(A.pose(-f, 2 * f, -f), stick)[1][:2]

    def reach(lift):  # how far forward of the base joint's axis the tip is
        return tip(A.pose(-f + lift, 2 * f, -f), stick)[0] - pan_axis[0]

    lifts = np.linspace(-0.5, 0.5, 2001)
    top = float(np.interp(0.0, [reach(a) for a in lifts], lifts))  # lift that puts the tip above the base

    def swung(a):  # the pose after swinging by angle a from the top
        return A.pose(-f + top + lean * a, 2 * f + curl * a, -f + flick * a)

    swing = np.linspace(-2.0, 2.0, 4001)
    tips = np.array([tip(swung(a), stick) for a in swing])
    travelled = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(tips, axis=0), axis=1))])
    travelled -= np.interp(0.0, swing, travelled)  # distance along the tip's path, zero at the top

    u = (np.arange(per_loop) + 0.5) / per_loop  # half a step off, so no sample sits exactly on top
    flat = PATTERNS[pattern](u, size_cm / 100) * [1.0, slim]
    c, s = np.cos(np.radians(m["turn"])), np.sin(np.radians(m["turn"]))
    flat = flat @ np.array([[c, s], [-s, c]])
    # The swing can pass over the top, so its direction only matters up to a
    # half turn. Doubling the angle before unwrapping keeps it continuous there.
    heading = np.unwrap(2 * np.arctan2(flat[:, 1], flat[:, 0]), period=2 * np.pi) / 2
    heading -= np.pi * np.round(heading.mean() / np.pi)
    along = flat[:, 0] * np.cos(heading) + flat[:, 1] * np.sin(heading)  # signed distance from the top
    angle = np.interp(along, travelled, swing)

    q = np.array([swung(a) for a in angle])
    q[:, 0] = heading * A.forward[0]  # the base joint points the swing
    first = int(angle.argmax())  # start a run at the far end, leaning furthest forward
    q = np.roll(q, -first, axis=0)
    q = np.vstack([q, q[:1]])
    loop = np.array([tip(a, stick) for a in q])

    seg = np.linalg.norm(np.diff(loop, axis=0), axis=1)
    turn_per_metre = np.abs(np.diff(q, axis=0)) / seg[:, None]
    worst = turn_per_metre.max(axis=0)
    closes = bool(np.abs(heading[-1] - heading[0]) < 0.1)  # else the base would have to keep turning
    in_limits = bool(closes and within_limits(q))
    above_table = bool(skeleton_lowest(q, stick) > 0.05)
    ok = in_limits and above_table
    v = float(fastest(worst)) if ok else None
    accel = None
    if ok:
        rate = np.diff(q, axis=0) / (seg / v)[:, None]
        accel = float(np.abs(np.diff(rate, axis=0) / (seg[1:] / v)[:, None]).max())
    return {
        "mount": mount, "pattern": pattern, "size_cm": size_cm, "stick_m": stick,
        "slim": slim, "flick": flick, "fold": fold, "curl": curl, "lean": lean,
        "arm_overhang_cm": float(max(np.linalg.norm(skeleton(a, stick)[5, :2] - pan_axis) for a in q[::8]) * 100),
        "shoulder_hold_kg_cm": float(max(shoulder_load(a, stick) for a in q[::8]) / 9.81 * 100),
        "top_height_cm": float(loop[:, 2].max() * 100),
        "reachable": above_table, "within_joint_limits": in_limits,
        "max_tip_speed_m_s": v, "limiting_joint": JOINTS[int((worst / A.speed).argmax())],
        "joint_travel_deg": np.degrees(q.max(axis=0) - q.min(axis=0)).round(1).tolist(),
        "ribbon_clearance_cm": clearance(q[0], stick, 0.0) * 100,
        "loops_per_s": v / seg.sum() if v else None,
        "peak_joint_accel_deg_s2": np.degrees(accel) if accel else None,
        **(varying_speed(loop, turn_per_metre) if ok else {}),
        "angles": q, "loop": loop, "turn_per_metre": turn_per_metre, "start_pose": q[0],
    }


def skeleton_lowest(angles, stick):
    """Lowest height the stick tip or wrist reaches over a set of poses."""
    return min(skeleton(a, stick)[4:, 2].min() for a in angles[::8])


def varying_speed(loop, turn_per_metre):
    """Speeds if the tip need not hold one speed all the way round.

    At each point the tip goes as fast as the busiest joint allows. This
    ignores the time joints need to speed up and slow down, so it is a
    ceiling, not a plan.
    """
    limit = fastest(turn_per_metre)
    seg = np.linalg.norm(np.diff(loop, axis=0), axis=1)
    mid = (loop[:-1] + loop[1:]) / 2
    highest = mid[:, 2] > mid[:, 2].max() - 0.002  # the stretch through the top
    return {"speed_through_top_m_s": float(limit[highest].min()),
            "slowest_speed_m_s": float(limit.min()),
            "varying_loops_per_s": float(1.0 / (seg / limit).sum())}


def explore(stick):
    """Ways to get more tip speed out of the dome figure-eight."""
    print(f"{arm.A.label}: dome figure-eight, stick {stick * 100:g} cm. Servos: {arm.A.servo_note}")
    print("slim: width of the figure, 1 = plain.  flick: wrist bend as a share of the shoulder swing.")
    print("steady: one tip speed all the way round.  through top / at ends: the tip slows at the far")
    print("ends of the loops and speeds up over the top; a ceiling that ignores acceleration.\n")
    print(f"{'size cm':>8}{'slim':>6}{'flick':>7}{'steady m/s':>20}{'through top m/s':>17}{'at ends m/s':>13}{'loops a second':>16}")
    for size in (100, 150, 200):
        for slim in (1.0, 0.5):
            for flick in (0.0, 0.5, 1.0):
                r = check_dome("dome", "figure-eight", size, stick, slim=slim, flick=flick)
                v = r["max_tip_speed_m_s"]
                if v is None:
                    why = "hits the table" if not r["reachable"] else "past a joint limit"
                    print(f"{size:>8}{slim:>6g}{flick:>7g}{why:>20}")
                else:
                    print(f"{size:>8}{slim:>6g}{flick:>7g}{v:>20.2f}{r['speed_through_top_m_s']:>17.2f}"
                          f"{r['slowest_speed_m_s']:>13.2f}{r['varying_loops_per_s']:>16.1f}")
        print()


# Ways of driving the dome figure-eight: (fold, lean, curl, flick).
GAITS = {
    "line": (0, 1, 0, 0),
    "line, wrist flick": (0, 1, 0, 1),
    "squat, wrist only": (40, 0, 0, 1),
    "squat, elbow and wrist": (40, 0, 1, 1),
    "squat, all three": (40, 1, 1, 1),
    "squat, shoulder leans back": (40, -0.5, 1, 1),
}


def gaits(stick, size=150, slim=0.5):
    """Compare a straight arm with a squat one on the dome figure-eight."""
    from dynamics import along_loop, drivable_speed, torques

    print(f"{arm.A.label}: dome figure-eight {size:g} cm long, slim {slim:g}, stick {stick * 100:g} cm")
    print(f"servos: {arm.A.servo_note}")
    print("at ends / through top: limits from joint speed alone.")
    print("torque ok to: fastest steady tip speed the servos' torque allows (rigid arm, 20 g stick,")
    print("  motor and gear inertia left out, so still optimistic).")
    print("overhang: furthest the wrist gets from above the base.  hold: shoulder torque to hold still.")
    print("peak torque: most each joint needs at a steady 2.5 m/s, as base / shoulder / elbow / wrist.\n")
    print(f"{'gait':<28}{'at ends m/s':>12}{'through top m/s':>17}{'torque ok to m/s':>18}{'overhang cm':>13}"
          f"{'hold kg cm':>12}  {'peak torque kg cm':<22}joint travel deg")
    for name, (fold, lean, curl, flick) in GAITS.items():
        r = check_dome("dome", "figure-eight", size, stick, slim=slim, flick=flick, fold=fold, curl=curl, lean=lean)
        if r["max_tip_speed_m_s"] is None:
            why = "hits the table" if not r["reachable"] else "past a joint limit"
            print(f"{name:<28}{why:>29}{'':>18}{r['arm_overhang_cm']:>13.0f}{r['shoulder_hold_kg_cm']:>12.1f}"
                  f"  {'':<22}{r['joint_travel_deg'][:4]}")
            continue
        ok_to, _ = drivable_speed(r["angles"], r["loop"], stick)
        q, dq, ddq = along_loop(r["angles"], r["loop"])
        peak = np.abs(torques(q, dq * 2.5, ddq * 2.5**2, stick)).max(axis=0)[:4] / 9.81 * 100
        peaks = " / ".join(f"{x:.0f}" for x in peak)
        print(f"{name:<28}{r['slowest_speed_m_s']:>12.2f}{r['speed_through_top_m_s']:>17.2f}{ok_to:>18.2f}"
              f"{r['arm_overhang_cm']:>13.0f}{r['shoulder_hold_kg_cm']:>12.1f}  {peaks:<22}{r['joint_travel_deg'][:4]}")


def compare(stick, size=150, slim=0.5, fold=40):
    """The squat dome figure-eight on both arms, with and without a fast base servo."""
    from dynamics import drivable_speed

    before = (arm.A.name, arm.A.fast_base, arm.A.hung)
    print(f"dome figure-eight {size:g} cm long, slim {slim:g}, arm folded {fold:g} degrees, stick {stick * 100:g} cm (20 g)")
    print("at ends: steady tip speed from joint speed alone.   steady: the same with servo torque counted")
    print("(rigid arm; motor and gear inertia left out).   over top: ceiling if the tip slows at the loop ends.")
    print("shared by servo speed: each joint swings in proportion to how fast its servo is.\n")
    print(f"{'arm':<30}{'how the swing is made':<24}{'at ends':>9}{'steady':>8}  {'runs out first':<22}{'over top':>9}{'overhang cm':>13}{'hold kg cm':>12}")
    for name, fast in (("so101", False), ("so101", True), ("so102", False), ("so102", True)):
        A = arm.use(name, fast, before[2])
        share = A.speed[1:4] / A.speed[3]
        gaits_here = {"upper arm still": (0, 1, 1), "all three equally": (1, 1, 1),
                      "shared by servo speed": tuple(share)}
        for gait, (lean, curl, flick) in gaits_here.items():
            if gait == "shared by servo speed" and np.allclose(share, 1):
                continue
            r = check_dome("dome", "figure-eight", size, stick, slim=slim, fold=fold, lean=lean, curl=curl, flick=flick)
            if r["max_tip_speed_m_s"] is None:
                why = "hits the table" if not r["reachable"] else "past a joint limit"
                print(f"{A.label:<30}{gait:<24}{why:>17}")
                continue
            steady, joint = drivable_speed(r["angles"], r["loop"], stick)
            why = f"{joint} " + ("speed" if steady > 0.98 * r["max_tip_speed_m_s"] else "torque")
            print(f"{A.label:<30}{gait:<24}{r['max_tip_speed_m_s']:>9.2f}{steady:>8.2f}  {why:<22}"
                  f"{r['speed_through_top_m_s']:>9.1f}{r['arm_overhang_cm']:>13.0f}{r['shoulder_hold_kg_cm']:>12.1f}")
        print()
    arm.use(*before)


def hang(stick, size=150, slim=0.5, fold=40):
    """The squat dome figure-eight with the arm on a table and hung from above."""
    from dynamics import along_loop, drivable_speed, torques

    before = (arm.A.name, arm.A.fast_base, arm.A.hung)
    print(f"dome figure-eight {size:g} cm long, slim {slim:g}, arm folded {fold:g} degrees, stick {stick * 100:g} cm (20 g)")
    print("The joint movement is the same either way up; only the pull of gravity is turned over.")
    print("steady: fastest steady tip speed with servo torque counted (rigid arm; motor and gear inertia left out).")
    print("hold: most the shoulder needs to hold the arm still.   peak torque: most each joint needs at a steady")
    print("2.5 m/s, as base / shoulder / elbow / wrist.   ribbon gap: nearest a 1 m ribbon would come")
    print("to the arm if the tip stopped anywhere on the loop and the ribbon hung still.\n")
    print(f"{'arm':<36}{'how the swing is made':<20}{'at ends':>8}{'steady':>8}  {'runs out first':<22}"
          f"{'hold kg cm':>11}  {'peak torque kg cm':<20}{'ribbon gap cm':>14}")
    for name in ("so101", "so102"):
        for gait, (lean, curl, flick) in {"upper arm still": (0, 1, 1), "all three equally": (1, 1, 1)}.items():
            for hung in (False, True):
                A = arm.use(name, before[1], hung)
                r = check_dome("dome", "figure-eight", size, stick, slim=slim, fold=fold, lean=lean, curl=curl, flick=flick)
                if r["max_tip_speed_m_s"] is None:
                    print(f"{A.label:<36}{gait:<20}{'cannot make this movement':>30}")
                    continue
                steady, joint = drivable_speed(r["angles"], r["loop"], stick)
                why = f"{joint} " + ("speed" if steady > 0.98 * r["max_tip_speed_m_s"] else "torque")
                q, dq, ddq = along_loop(r["angles"], r["loop"])
                peak = np.abs(torques(q, dq * 2.5, ddq * 2.5**2, stick)).max(axis=0)[:4] / 9.81 * 100
                peaks = " / ".join(f"{x:.1f}" for x in peak)
                gap = min(clearance(pose, stick, 0.0) for pose in r["angles"][::16]) * 100
                print(f"{A.label:<36}{gait:<20}{r['max_tip_speed_m_s']:>8.2f}{steady:>8.2f}  {why:<22}"
                      f"{r['shoulder_hold_kg_cm']:>11.1f}  {peaks:<20}{gap:>14.1f}")
        print()
    arm.use(*before)


def clearance(pose, stick, tilt, ribbon=1.0):
    """Smallest gap between a still, hanging ribbon and the arm (not the stick)."""
    pts = skeleton(pose, stick, tilt)
    top = pts[-1]
    drop = ribbon if arm.A.hung else min(ribbon, top[2])  # on a table the ribbon stops at the table
    hang = top + np.linspace(0, drop, 200)[:, None] * arm.A.down
    body = np.concatenate([np.linspace(a, b, 40) for a, b in zip(pts[:-2], pts[1:-1])])
    return float(np.linalg.norm(hang[:, None] - body[None], axis=-1).min())


def table(stick, only=None):
    print(f"{arm.A.label}, stick {stick * 100:g} cm. Servos: {arm.A.servo_note}\n")
    names = [n for n in MOUNTS if only is None or n in only]
    for name in names:
        print(f"{name}: {MOUNTS[name]['about']}")
    print()
    print(f"{'mount':<16}{'pattern':<13}{'size cm':>8}{'max tip m/s':>20}  {'limiting joint':<15}{'ribbon gap cm':>14}{'loops a second':>16}")
    rows = []
    for mount in names:
        for pattern in PATTERNS:
            for size in MOUNTS[mount].get("sizes", (10, 20, 30)):
                r = check(mount, pattern, size, stick)
                v = r["max_tip_speed_m_s"]
                why = "out of reach" if not r["reachable"] else "past a joint limit"
                speed = f"{v:.2f}" if v is not None else why
                laps = f"{r['loops_per_s']:.1f}" if v is not None else "-"
                print(f"{mount:<16}{pattern:<13}{size:>8}{speed:>20}  "
                      f"{r['limiting_joint'] if v is not None else '-':<15}{r['ribbon_clearance_cm']:>14.1f}{laps:>16}")
                rows.append({k: r[k] for k in r if k not in ("angles", "loop", "turn_per_metre", "start_pose")})
    return rows


def timeline(loop, speed, loops, ramp=1.0, fps=60):
    """When the tip is where: it starts at rest at the loop's first point,
    reaches `speed` over `ramp` seconds, and goes round `loops` times.

    Returns (times, where), `where` being the place in the loop's list of
    points at each time, as a number that can fall between two points.
    """
    arc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(loop, axis=0), axis=1))])
    seconds = loops * arc[-1] / speed + ramp / 2  # the ramp covers half the ground it would at full speed
    t = np.arange(int(round(seconds * fps)) + 1) / fps
    x = np.clip(t / ramp, 0.0, 1.0)
    v = speed * x * x * (3 - 2 * x)
    travelled = np.concatenate([[0.0], np.cumsum((v[1:] + v[:-1]) / 2 / fps)])
    return t, v, np.interp(travelled % arc[-1], arc, np.arange(len(loop)))


def between(rows, where):
    """Rows of a table at places that fall between two rows."""
    lo = np.minimum(np.floor(where).astype(int), len(rows) - 2)
    share = (where - lo)[:, None]
    return rows[lo] * (1 - share) + rows[lo + 1] * share


def view(mount, pattern, size, stick, speed=None, loops=3, ribbon=1.0, physics=None, **dome):
    from physics import simulate

    import rerun as rr
    import rerun.blueprint as rrb

    r = check(mount, pattern, size, stick, **(dome if MOUNTS[mount].get("dome") else {}))
    v = r["max_tip_speed_m_s"]
    if v is None:
        sys.exit(f"{mount} cannot trace a {size:g} cm {pattern} with a {stick * 100:g} cm stick")
    tilt = np.radians(MOUNTS[mount]["tilt"])
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_id = f"mount-{stamp}-{arm.A.name}{'-fastbase' if arm.A.fast_base else ''}{'-hung' if arm.A.hung else ''}-{mount}-{pattern}-{size:g}cm-stick{stick * 100:g}cm"
    RUNS.mkdir(exist_ok=True)
    path = RUNS / f"{run_id}.rrd"

    blueprint = rrb.Blueprint(
        rrb.Horizontal(
            rrb.Spatial3DView(origin="/", contents=["/arm/**", "/tip/**", "/ribbon/**"], name="Arm (metres)"),
            rrb.Vertical(
                rrb.TimeSeriesView(origin="/joint_speed", name="Joint speed (deg/s)"),
                rrb.TimeSeriesView(origin="/joint_angle", name="Joint angle (deg)"),
                rrb.TextDocumentView(origin="/run", name="Run"),
            ),
            column_shares=[3, 2],
        ),
        collapse_panels=True,
    )
    rr.init("loopwright_ribbon_mounts", recording_id=run_id)
    rr.save(path, default_blueprint=blueprint)
    # A hung arm is drawn with its own z pointing down the screen.
    rr.log("/", rr.ViewCoordinates.RIGHT_HAND_Z_DOWN if arm.A.hung else rr.ViewCoordinates.RIGHT_HAND_Z_UP, static=True)

    shown = {"arm": arm.A.label}
    shown |= {k: r[k] for k in ("mount", "pattern", "size_cm", "stick_m", "slim", "flick", "fold", "curl", "lean",
                               "limiting_joint", "joint_travel_deg") if k in r}
    for k in ("arm_overhang_cm", "shoulder_hold_kg_cm", "speed_through_top_m_s"):
        if k in r:
            shown[k] = round(r[k], 1)
    shown["max_tip_speed_m_s"] = round(v, 2)
    shown["tip_speed_shown_m_s"] = round(speed or v, 2)
    shown["ribbon_m"] = ribbon
    shown |= {f"ribbon_{k}": val for k, val in (physics or {}).items()}
    shown["ribbon_clearance_cm"] = round(r["ribbon_clearance_cm"], 1)
    shown["loops_per_s"] = round(r["loops_per_s"], 2)
    about = MOUNTS[mount]["about"]
    if r.get("fold"):
        about = (f"Arm folded {r['fold']:g} degrees over the base, stick swung over the top. "
                 "Pattern wrapped on the dome, long way front to back")
        if arm.A.hung:
            about = (f"Arm hung from above and folded {r['fold']:g} degrees under the base, stick swung "
                     "through the bottom. Pattern wrapped on a bowl below the arm, long way front to back")
    doc = [f"# {run_id}", "", about + ".", "",
           f"On paper only: joint geometry from the public {arm.A.label.split(',')[0]} model, servo speed from the no-load rating.",
           "The yellow ribbon is the physics guess (see physics.py): not measured, and it passes through the table and the arm.", "",
           "Yellow: physics ribbon. Red: stick. White: tip. Tip path: purple where the joints hold the tip back most, cyan where it is freest. Dark grey: the ribbon hanging still at the start.",
           "", "| | |", "| --- | --- |"] + [f"| {k} | {val} |" for k, val in shown.items()]
    rr.log("run/summary", rr.TextDocument("\n".join(doc), media_type="text/markdown"), static=True)
    # The path, coloured by how fast the tip could go at each point:
    # purple where the joints hold it back most, cyan where it is freest.
    limit = fastest(r["turn_per_metre"])
    share = np.clip((limit - limit.min()) / max(np.ptp(limit), 1e-9), 0, 1)[:, None]
    colours = ((1 - share) * np.array(colour.PATH_SLOW) + share * np.array(colour.PATH_FREE)).astype(int)
    pieces = np.stack([r["loop"][:-1], r["loop"][1:]], axis=1)
    rr.log("tip/path", rr.LineStrips3D(pieces, colors=colours, radii=0.003), static=True)

    from fetch_arms import urdf_path
    model = urdf_path(arm.A.name)
    joints = None
    if model.exists():
        from rerun.urdf import UrdfTree
        tree = UrdfTree.from_file_path(model, entity_path_prefix="arm/model")
        tree.log_to_recording()
        by_name = {j.name: j for j in tree.joints()}
        joints = {ours: by_name[theirs] for ours, theirs in zip(JOINTS, arm.A.urdf_joints)}
        for ours in ("arm/stick", "tip/path", "tip/point", "ribbon/hanging_at_start", "ribbon/physics"):
            rr.log(ours, rr.CoordinateFrame(tree.root_link().name), static=True)  # our own drawing sits in the base's frame
    else:
        print("  drawing the arm as lines; run ribbon/fetch_arms.py once for the real shape")
    start = skeleton(r["start_pose"], stick, tilt)[-1]
    drop = 1.0 if arm.A.hung else min(1.0, start[2])
    rr.log("ribbon/hanging_at_start", rr.LineStrips3D([[start, start + drop * arm.A.down]], colors=colour.HANGING, radii=0.002), static=True)
    for i, name in enumerate(JOINTS):
        rr.log(f"joint_speed/{name}", rr.SeriesLines(names=name), static=True)
        rr.log(f"joint_angle/{name}", rr.SeriesLines(names=name), static=True)
    limiting = JOINTS.index(r["limiting_joint"])
    rr.log("joint_speed/servo_limit", rr.SeriesLines(names=f"servo limit of {r['limiting_joint']}", colors=[255, 255, 255]), static=True)

    times, tip_speed, where = timeline(r["loop"], speed or v, loops)
    angles = between(r["angles"], where)
    tips = np.array([skeleton(q, stick, tilt)[-1] for q in angles])
    cloth = simulate(tips, 60, ribbon, down=arm.A.down, **(physics or {}))
    turn = r["turn_per_metre"][np.minimum(where.astype(int), len(r["turn_per_metre"]) - 1)]
    for i, t in enumerate(times):
        rr.set_time("time", duration=float(t))
        pts = skeleton(angles[i], stick, tilt)
        if joints:
            for j, name in enumerate(JOINTS):
                rr.log(f"arm/joints/{name}", joints[name].compute_transform(float(angles[i][j]), clamp=False))
        else:
            rr.log("arm/body", rr.LineStrips3D([pts[:-1]], colors=colour.ARM_LINES, radii=0.008))
        rr.log("arm/stick", rr.LineStrips3D([pts[-2:]], colors=colour.STICK, radii=0.003))
        rr.log("tip/point", rr.Points3D([pts[-1]], colors=colour.TIP, radii=0.01))
        rr.log("ribbon/physics", rr.LineStrips3D([cloth[i]], colors=colour.PHYSICS, radii=0.006))
        speeds = np.degrees(turn[i] * tip_speed[i])
        for j, name in enumerate(JOINTS):
            rr.log(f"joint_speed/{name}", rr.Scalars(float(speeds[j])))
            rr.log(f"joint_angle/{name}", rr.Scalars(float(np.degrees(angles[i][j]))))
        rr.log("joint_speed/servo_limit", rr.Scalars(float(np.degrees(arm.A.speed[limiting]))))
    rr.disconnect()

    (RUNS / f"{run_id}.json").write_text(json.dumps(
        {"run_id": run_id, "kind": "mount check, on paper", "results": shown}, indent=2))
    print(f"run {run_id}\n  fastest tip speed {v:.2f} m/s, limited by {r['limiting_joint']}\n  recording: {path}")
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--stick", type=float, default=0.6, help="stick length, m (default 0.6)")
    ap.add_argument("--view", choices=list(MOUNTS), help="show one mount in Rerun instead of the table")
    ap.add_argument("--only", help="mounts to list in the table, e.g. dome,dome-sideways")
    ap.add_argument("--pattern", choices=list(PATTERNS), default="circle")
    ap.add_argument("--size", type=float, default=20, help="pattern size across, cm (default 20)")
    ap.add_argument("--explore", action="store_true", help="dome figure-eight: sweep slim and flick")
    ap.add_argument("--slim", type=float, default=1.0, help="dome mounts: width of the figure, 1 = plain")
    ap.add_argument("--flick", type=float, default=0.0, help="dome mounts: wrist bend as a share of the shoulder swing")
    ap.add_argument("--gaits", action="store_true", help="dome figure-eight: straight arm against squat arm")
    ap.add_argument("--fold", type=float, default=0.0, help="dome mounts: degrees of squat, 0 = arm in one line")
    ap.add_argument("--curl", type=float, default=0.0, help="dome mounts: elbow bend as a share of the swing")
    ap.add_argument("--lean", type=float, default=1.0, help="dome mounts: shoulder's share of the swing (default 1)")
    ap.add_argument("--arm", choices=["so101", "so102"], default="so101", help="which arm (default so101)")
    ap.add_argument("--fast-base", action="store_true", help="put the fast ST3215-HS servo on the base joint")
    ap.add_argument("--compare", action="store_true", help="dome figure-eight on both arms, with and without a fast base")
    ap.add_argument("--hung", action="store_true", help="hang the arm from above, base bolted overhead")
    ap.add_argument("--hang", action="store_true", help="dome figure-eight: arm on a table against arm hung from above")
    ap.add_argument("--speed", type=float, help="with --view: tip speed to show, m/s (default: the fastest the joints allow)")
    ap.add_argument("--loops", type=int, default=3, help="with --view: times round the pattern (default 3)")
    ap.add_argument("--ribbon", type=float, default=1.0, help="with --view: ribbon length, m (default 1.0)")
    ap.add_argument("--weight", type=float, default=80, help="with --view: ribbon weight, grams a square metre (default 80)")
    ap.add_argument("--face-drag", type=float, default=1.5, help="with --view: air drag on the ribbon's face (default 1.5)")
    ap.add_argument("--skin-drag", type=float, default=0.02, help="with --view: air drag along the ribbon (default 0.02)")
    ap.add_argument("--no-view", action="store_true", help="with --view: write the files but do not open the viewer")
    args = ap.parse_args()
    arm.use(args.arm, args.fast_base, args.hung)
    if args.hang:
        hang(args.stick, args.size if args.size != 20 else 150)
    elif args.compare:
        compare(args.stick, args.size if args.size != 20 else 150)
    elif args.explore:
        explore(args.stick)
    elif args.gaits:
        gaits(args.stick, args.size if args.size != 20 else 150)
    elif args.view:
        path = view(args.view, args.pattern, args.size, args.stick, speed=args.speed, loops=args.loops,
                    ribbon=args.ribbon, physics={"weight": args.weight, "face_drag": args.face_drag,
                                                 "skin_drag": args.skin_drag},
                    slim=args.slim, flick=args.flick,
                    fold=args.fold, curl=args.curl, lean=args.lean)
        if not args.no_view:
            rerun = pathlib.Path(sys.executable).parent / "rerun"
            subprocess.Popen([str(rerun), str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        table(args.stick, args.only.split(",") if args.only else None)


if __name__ == "__main__":
    main()
