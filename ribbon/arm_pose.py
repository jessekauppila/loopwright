"""Pose check: does the real arm agree with its model (ribbon/arm.py)?

    ~/.venvs/lerobot/bin/python ribbon/arm_pose.py PORT
    ~/.venvs/lerobot/bin/python ribbon/arm_pose.py PORT --dry     print the plan and the expected motions, move nothing
    ~/.venvs/lerobot/bin/python ribbon/arm_pose.py PORT --only shoulder_pan --p 32    one joint, a stiffer gain

After each move it prints a roughness score per moving joint: how far the joint's measured speed strays from the
commanded speed, root mean square, in degrees a second. Smooth following scores low; stick-slip jerks score high.
It also prints how evenly the commands went out (the spread of the time between them).

The arm goes slowly to the model's zero pose ("home": upper arm straight up, forearm level and pointing forward,
wrist in line with the forearm), then turns one joint at a time 30 degrees and back. Before each joint it prints
which way the model says the arm will move. Watch, and note any joint that goes the other way, and whether the home
pose looks right. Ends back where it started, then goes limp.

It drives the arm through LeRobot's own follower driver (SO101Follower) with the repo's calibration, so it also tests
the path later runs will use. Assumptions this checks: the model's zero is the pose LeRobot's calibration asked for
(encoder 2047 on every joint), and a positive model angle is a positive LeRobot angle.

Safety: each joint's goal is set to where it already is before torque comes on (LeRobot's connect switches torque on
holding whatever goal the motor has, which reads 0 after power-up). Moves are smooth and slow. If any joint lags its
commanded angle by more than TRACK degrees, every goal is set to where the arm is; if it still moves, torque is cut.
Ctrl-C cuts torque, so keep a hand near the arm. Writes only RAM settings beyond what LeRobot's own connect writes.
"""
import argparse
import datetime
import json
import pathlib
import sys
import time

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arm  # noqa: E402

JOINTS = arm.JOINTS                     # the five the model knows; the gripper is left where it is
TORQUE = {"shoulder_pan": 300, "shoulder_lift": 500, "elbow_flex": 450, "wrist_flex": 300, "wrist_roll": 300,
          "gripper": 300}
SPEED = 12.0                            # average degrees a second for a move
RATE = 50                               # commands a second
TRACK = 10.0                            # degrees a joint may lag its command before the arm is stopped
TEST = 30.0                             # degrees each joint turns in its test
MARGIN = 5.0                            # degrees kept clear of each calibrated end
TICKS = 4095 / 360                      # LeRobot's degree scale (resolution - 1 over a turn)
HOMING = 2047                           # the encoder value LeRobot's calibration gives the pose it asks for


def offsets(cal):
    """Model angle = LeRobot angle - offset. LeRobot's 0 degrees is the middle of the recorded range, the model's
    is the calibration pose (encoder 2047); this is the gap between them, per joint, in degrees."""
    return {j: ((cal[j]["range_min"] + cal[j]["range_max"]) / 2 - HOMING) / TICKS * -1 for j in JOINTS}


def limits(cal, off):
    """Model-angle range each joint may be sent to: the calibrated range less MARGIN at each end."""
    out = {}
    for j in JOINTS:
        mid = (cal[j]["range_min"] + cal[j]["range_max"]) / 2
        lo = (cal[j]["range_min"] - mid) / TICKS - off[j] + MARGIN
        hi = (cal[j]["range_max"] - mid) / TICKS - off[j] - MARGIN
        out[j] = (lo, hi)
    return out


def profile(a, b, speed=SPEED, rate=RATE):
    """Smooth steps from pose a to pose b (dicts of degrees): starts and ends at rest, no joint faster on average
    than `speed`. Returns a list of poses, the last one b."""
    span = max(abs(b[j] - a[j]) for j in a)
    n = max(int(np.ceil(span / speed * rate)), rate)          # at least a second
    s = (1 - np.cos(np.pi * np.arange(1, n + 1) / n)) / 2
    return [{j: a[j] + (b[j] - a[j]) * x for j in a} for x in s]


def expect(joint, home, degrees=TEST):
    """In words, which way the model says the arm moves when `joint` turns `degrees` from `home` (degrees)."""
    q0 = np.radians([home[j] for j in JOINTS])
    q1 = q0.copy()
    q1[JOINTS.index(joint)] += np.radians(degrees)
    if joint == "wrist_roll":
        frames = arm.A.link_frames(q0)
        axis = frames[4][:3, :3] @ arm.A.axes[4]
        outward = arm.tip(q0, 0.1) - frames[4][:3, 3]
        turn = "clockwise" if axis @ outward > 0 else "counter-clockwise"
        return f"the gripper turns {turn}, seen from the elbow looking toward the gripper"
    p0, p1 = arm.tip(q0, 0.1), arm.tip(q1, 0.1)               # a point 10 cm past the wrist roll joint
    dx, dy, dz = (p1 - p0) * 100
    if joint == "shoulder_pan":
        side = "left" if dy > 0 else "right"
        return f"the arm swings to its {side} (seen from behind it, facing the way it points)"
    parts = [f"{'up' if dz > 0 else 'down'} {abs(dz):.0f} cm", f"{'forward' if dx > 0 else 'back'} {abs(dx):.0f} cm"]
    parts.sort(key=lambda t: -float(t.split()[1]))
    return f"the gripper moves {parts[0]} and {parts[1]}"


class Stopped(Exception):
    pass


def roughness(times, commanded, measured):
    """RMS gap between measured and commanded speed, degrees a second, for one joint over one move."""
    t = np.asarray(times)
    v_cmd = np.diff(commanded) / np.diff(t)
    v_meas = np.diff(measured) / np.diff(t)
    return float(np.sqrt(np.mean((v_meas - v_cmd) ** 2)))


def move(robot, off, target, log, label):
    """Drive the five joints to `target` (model degrees) along a smooth profile, watching the lag."""
    start = read(robot, off)
    t0 = time.time()
    trace = []                                                 # (seconds, commanded pose, measured pose)
    for k, pose in enumerate(profile(start, target)):
        robot.send_action({f"{j}.pos": pose[j] + off[j] for j in JOINTS})
        time.sleep(max(0.0, t0 + (k + 1) / RATE - time.time()))
        now = read(robot, off)
        trace.append((time.time() - t0, pose, now))
        lag = {j: now[j] - pose[j] for j in JOINTS}
        worst = max(JOINTS, key=lambda j: abs(lag[j]))
        if abs(lag[worst]) > TRACK:
            stop(robot, off, f"{worst} is {lag[worst]:+.1f} deg off its command during '{label}'")
    time.sleep(0.5)                                            # let it settle before the reading that is logged
    now = read(robot, off)
    times = [t for t, _, _ in trace]
    moving = [j for j in JOINTS if abs(target[j] - start[j]) > 1]
    rough = {j: round(roughness(times, [c[j] for _, c, _ in trace], [m[j] for _, _, m in trace]), 2) for j in moving}
    gaps = np.diff(times) * 1000
    log.append({"pose": label, "commanded": target, "reached": now,
                "error": {j: round(now[j] - target[j], 2) for j in JOINTS},
                "roughness_deg_s": rough, "command_gap_ms": {"mean": round(float(gaps.mean()), 1),
                                                             "sd": round(float(gaps.std()), 1),
                                                             "max": round(float(gaps.max()), 1)},
                "trace": [{"t": round(t, 4), "cmd": {j: round(c[j], 2) for j in JOINTS},
                           "pos": {j: round(m[j], 2) for j in JOINTS}} for t, c, m in trace]})
    print("  reached: " + "  ".join(f"{j} {now[j]:+6.1f} ({now[j] - target[j]:+.1f})" for j in JOINTS))
    if rough:
        print("  roughness, deg/s: " + "  ".join(f"{j} {r:.1f}" for j, r in rough.items())
              + f"   (commands every {gaps.mean():.0f} ms, spread {gaps.std():.0f} ms, longest {gaps.max():.0f} ms)")


def read(robot, off):
    obs = robot.get_observation()
    return {j: obs[f"{j}.pos"] - off[j] for j in JOINTS}


def stop(robot, off, why):
    """Hold where the arm is; if it keeps moving, cut torque."""
    here = read(robot, off)
    robot.send_action({f"{j}.pos": here[j] + off[j] for j in JOINTS})
    time.sleep(0.3)
    later = read(robot, off)
    if max(abs(later[j] - here[j]) for j in JOINTS) > 3:
        robot.bus.disable_torque()
        raise Stopped(f"{why}. It kept moving after being told to hold: torque cut.")
    raise Stopped(f"{why}. Holding where it is.")


def open_arm(port, p=16, torque=None):
    """Connect through LeRobot's follower driver with the repo's calibration. Torque stays off; every goal is set to
    where its joint already is and the torque limits are written, so robot.configure() can switch torque on safely."""
    from lerobot.robots.so_follower import SO101Follower, SO101FollowerConfig
    robot = SO101Follower(SO101FollowerConfig(port=port, id="ribbon_follower",
                                              calibration_dir=HERE / "calibration", position_p_coefficient=p))
    robot.bus.connect()
    if not robot.is_calibrated:
        robot.bus.disconnect(disable_torque=True)
        raise SystemExit("The motors' calibration differs from ribbon/calibration/ribbon_follower.json: not run.")
    robot.bus.disable_torque()
    for m in robot.bus.motors:                                 # hold where it is when torque comes on
        robot.bus.write("Goal_Position", m, robot.bus.read("Present_Position", m, normalize=False), normalize=False)
    for m, t in {**TORQUE, **(torque or {})}.items():
        robot.bus.write("Torque_Limit", m, t, normalize=False)
    return robot


def close_arm(robot, p=16):
    """Torque off, LeRobot's gain back if another was used (the motor keeps it), port closed."""
    try:
        robot.bus.disable_torque()
        if p != 16:
            for m in robot.bus.motors:
                robot.bus.write("P_Coefficient", m, 16)
            print("Gain set back to 16.")
    finally:
        robot.bus.disconnect(disable_torque=False)


REST = HERE / "calibration" / "rest_pose.json"


def rest_pose():
    """The pose the arm sits in stably when limp (model degrees), saved with --save-rest; None if not saved."""
    return json.loads(REST.read_text())["pose"] if REST.exists() else None


def save_rest(port):
    """Read where the arm is now, limp, and keep it as the rest pose. Torque stays off."""
    cal = json.loads((HERE / "calibration" / "ribbon_follower.json").read_text())
    robot = open_arm(port)
    try:
        here = read(robot, offsets(cal))
    finally:
        close_arm(robot)
    lim = limits(cal, offsets(cal))
    for j in JOINTS:                                          # never aim at an end stop: keep MARGIN clear
        here[j] = min(max(here[j], lim[j][0]), lim[j][1])
    low = min(float(arm.skeleton(np.radians([p[j] for j in JOINTS]), 0.1)[2:, 2].min())
              for p in profile({j: 0.0 for j in JOINTS}, here))
    print(f"On the way from home to here, the model's lowest point is {low * 100:.0f} cm above the base's foot.")
    if low < 0.02:
        print("That is at or below the table: check the move in the simulation before trusting it.")
    REST.write_text(json.dumps({"pose": {j: round(v, 1) for j, v in here.items()},
                                "saved": datetime.datetime.now().isoformat(timespec="seconds"),
                                "about": "where the arm rests stably with its motors off; scripts end here"},
                               indent=1))
    print("Rest pose saved: " + "  ".join(f"{j} {v:+.1f}" for j, v in here.items()))


def finish(robot, off, log, start):
    """End a run: through home to the rest pose (or back to the start if none is saved), then torque off."""
    rest = rest_pose()
    move(robot, off, {j: 0.0 for j in JOINTS}, log, "home")
    move(robot, off, rest or start, log, "rest" if rest else "start")
    print("At rest. Going limp." if rest else "Back at the start (no rest pose saved). Going limp.")


def plan(home, only=None):
    steps = [("home", dict(home))]
    for j in [only] if only else JOINTS:
        out = dict(home)
        out[j] = home[j] + TEST
        steps += [(f"{j} +{TEST:g}", out), ("home", dict(home))]
    return steps


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("port")
    ap.add_argument("--dry", action="store_true", help="print the plan and the expected motions; move nothing")
    ap.add_argument("--only", choices=JOINTS, help="test only this joint (still goes to home first)")
    ap.add_argument("--p", type=int, default=16, help="position gain for this run (LeRobot's 16; factory 32)")
    ap.add_argument("--save-rest", action="store_true",
                    help="keep where the limp arm is now as its rest pose; moves nothing")
    a = ap.parse_args()
    if a.save_rest:
        save_rest(a.port)
        return
    cal = json.loads((HERE / "calibration" / "ribbon_follower.json").read_text())
    off, lim = offsets(cal), limits(cal, offsets(cal))
    home = {j: 0.0 for j in JOINTS}
    if not 8 <= a.p <= 64:
        raise SystemExit("Keep --p between 8 and 64.")
    steps = plan(home, a.only)
    for label, pose in steps:
        for j in JOINTS:
            if not lim[j][0] <= pose[j] <= lim[j][1]:
                raise SystemExit(f"'{label}' sends {j} to {pose[j]:+.0f} deg, outside {lim[j][0]:+.0f} to "
                                 f"{lim[j][1]:+.0f}: not run.")
    print("Gap between LeRobot's 0 and the model's 0, degrees: "
          + "  ".join(f"{j} {off[j]:+.1f}" for j in JOINTS))
    if a.dry:
        for j in [a.only] if a.only else JOINTS:
            print(f"  {j} +{TEST:g}: {expect(j, home)}")
        return

    robot = open_arm(a.port, a.p)
    log, run = [], datetime.datetime.now().strftime("pose-%Y%m%d-%H%M%S")
    try:
        start = read(robot, off)
        print("Start: " + "  ".join(f"{j} {start[j]:+.1f}" for j in JOINTS))
        input("Keep a hand near the arm. Enter switches torque on and moves to home (Ctrl-C cuts torque) ")
        robot.configure()                                      # LeRobot's own settings; torque on, holding
        for label, pose in steps:
            if label != "home":
                j = label.split()[0]
                input(f"\n{label}: the model says {expect(j, home)}. Enter to move ")
            else:
                print(f"\n{label}: upper arm straight up, forearm level and forward, wrist in line with the forearm")
            move(robot, off, pose, log, label)
        input("\nDone. Enter to go to the rest pose and go limp ")
        finish(robot, off, log, start)
    except Stopped as e:
        print(f"\nStopped: {e}")
        input("Support the arm, then Enter to make it go limp ")
    except KeyboardInterrupt:
        print("\nStopped by Ctrl-C: torque cut.")
    finally:
        close_arm(robot, a.p)
        if log:
            out = HERE / "runs" / f"{run}.json"
            out.parent.mkdir(exist_ok=True)
            out.write_text(json.dumps({"run": run, "p": a.p, "only": a.only, "torque": TORQUE, "speed": SPEED,
                                       "test_degrees": TEST,
                                       "offsets": off, "moves": log}, indent=1))
            print(f"Log: {out}")


if __name__ == "__main__":
    main()
