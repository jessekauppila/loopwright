"""Pose check: does the real arm agree with its model (ribbon/arm.py)?

    ~/.venvs/lerobot/bin/python ribbon/arm_pose.py PORT
    ~/.venvs/lerobot/bin/python ribbon/arm_pose.py PORT --dry     print the plan and the expected motions, move nothing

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
TORQUE = {"shoulder_pan": 300, "shoulder_lift": 500, "elbow_flex": 450, "wrist_flex": 300, "wrist_roll": 300}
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


def move(robot, off, target, log, label):
    """Drive the five joints to `target` (model degrees) along a smooth profile, watching the lag."""
    start = read(robot, off)
    t0 = time.time()
    for k, pose in enumerate(profile(start, target)):
        robot.send_action({f"{j}.pos": pose[j] + off[j] for j in JOINTS})
        time.sleep(max(0.0, t0 + (k + 1) / RATE - time.time()))
        now = read(robot, off)
        lag = {j: now[j] - pose[j] for j in JOINTS}
        worst = max(JOINTS, key=lambda j: abs(lag[j]))
        if abs(lag[worst]) > TRACK:
            stop(robot, off, f"{worst} is {lag[worst]:+.1f} deg off its command during '{label}'")
    time.sleep(0.5)                                            # let it settle before the reading that is logged
    now = read(robot, off)
    log.append({"pose": label, "commanded": target, "reached": now,
                "error": {j: round(now[j] - target[j], 2) for j in JOINTS}})
    print("  reached: " + "  ".join(f"{j} {now[j]:+6.1f} ({now[j] - target[j]:+.1f})" for j in JOINTS))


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


def plan(home):
    steps = [("home", dict(home))]
    for j in JOINTS:
        out = dict(home)
        out[j] = home[j] + TEST
        steps += [(f"{j} +{TEST:g}", out), ("home", dict(home))]
    return steps


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("port")
    ap.add_argument("--dry", action="store_true", help="print the plan and the expected motions; move nothing")
    a = ap.parse_args()
    cal = json.loads((HERE / "calibration" / "ribbon_follower.json").read_text())
    off, lim = offsets(cal), limits(cal, offsets(cal))
    home = {j: 0.0 for j in JOINTS}
    steps = plan(home)
    for label, pose in steps:
        for j in JOINTS:
            if not lim[j][0] <= pose[j] <= lim[j][1]:
                raise SystemExit(f"'{label}' sends {j} to {pose[j]:+.0f} deg, outside {lim[j][0]:+.0f} to "
                                 f"{lim[j][1]:+.0f}: not run.")
    print("Gap between LeRobot's 0 and the model's 0, degrees: "
          + "  ".join(f"{j} {off[j]:+.1f}" for j in JOINTS))
    if a.dry:
        for j in JOINTS:
            print(f"  {j} +{TEST:g}: {expect(j, home)}")
        return

    from lerobot.robots.so_follower import SO101Follower, SO101FollowerConfig
    robot = SO101Follower(SO101FollowerConfig(port=a.port, id="ribbon_follower",
                                              calibration_dir=HERE / "calibration"))
    robot.bus.connect()
    log, run = [], datetime.datetime.now().strftime("pose-%Y%m%d-%H%M%S")
    try:
        if not robot.is_calibrated:
            raise SystemExit("The motors' calibration differs from ribbon/calibration/ribbon_follower.json: not run.")
        robot.bus.disable_torque()
        for m in robot.bus.motors:                             # hold where it is when torque comes on
            robot.bus.write("Goal_Position", m, robot.bus.read("Present_Position", m, normalize=False),
                            normalize=False)
        for m, t in TORQUE.items():
            robot.bus.write("Torque_Limit", m, t, normalize=False)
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
        input("\nDone. Enter to go back to the start pose and go limp ")
        move(robot, off, start, log, "start")
        print("Back at the start. Going limp.")
    except Stopped as e:
        print(f"\nStopped: {e}")
        input("Support the arm, then Enter to make it go limp ")
    except KeyboardInterrupt:
        print("\nStopped by Ctrl-C: torque cut.")
    finally:
        try:
            robot.bus.disable_torque()
        finally:
            robot.bus.disconnect(disable_torque=False)
        if log:
            out = HERE / "runs" / f"{run}.json"
            out.parent.mkdir(exist_ok=True)
            out.write_text(json.dumps({"run": run, "torque": TORQUE, "speed": SPEED, "test_degrees": TEST,
                                       "offsets": off, "moves": log}, indent=1))
            print(f"Log: {out}")


if __name__ == "__main__":
    main()
