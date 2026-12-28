"""Spin the stick: servo 6 (the gripper's) turns endlessly in velocity mode, with a hub on its horn holding the
stick at CONE degrees from the spin axis (layout C of hardware/ribbon-spinner). The other five joints hold a pose
that aims the spin axis. The tip goes round a circle; nothing reverses, so the servos' torque hardly matters.

    .venv/bin/python ribbon/arm_spin.py --dry                        the pose, the circle and the checks, on paper
    .venv/bin/python ribbon/arm_spin.py --dry --aim forward --cone 20
    ~/.venvs/lerobot/bin/python ribbon/arm_spin.py PORT --rpm 10 --seconds 20
    ~/.venvs/lerobot/bin/python ribbon/arm_spin.py PORT --ladder 10 5 40 --seconds 15   faster each step until a guard

--aim up: the spin axis straight up; the tip circles level, the same height all the way round (gravity does no
work on the spin). --aim forward: the axis points at the camera, so the circle faces it (working rule 4); the
stick then dips on the way round, so it needs a smaller --cone or a shorter --stick to clear the table.

Only with the spinner hub fitted and every stick holder off (v1, or the v2 fork): both have end stops and would
be wrecked. The stick
goes on once the arm is at its pose and comes off before it leaves: which way it points on the way is not known,
so the moves are checked without it.

Guards while spinning: a joint of the arm drifting more than ap.TRACK off its pose stops everything; the spinner
slower than half its goal for over a second (blocked, tangled) stops it; any motor's load at 95% of its torque
limit for over 300 ms, or at 60 C, stops it. Servo 6 always goes back to position mode, limp, at the end.

Not measured yet: whether servo 6 spins at all with the position limits arm_range.py wrote to it (956-1782);
--open-limits writes 0-4095 for the spin and puts the old ones back after. Speed units are steps a second,
4096 a turn, so 1 RPM = 68.3 (Feetech's figure for the STS3215).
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
import arm_circle as ac  # noqa: E402
import arm_pose as ap  # noqa: E402
import jaw  # noqa: E402

CAL = json.loads((HERE / "calibration" / "ribbon_follower.json").read_text())
HUBS = {30: 0.0255, 45: 0.0330, 60: 0.0366}   # the hubs as drawn (hardware/ribbon-spinner/spinner.scad): the stick's
                       # angle from the spin axis, deg, and how far along servo 6's axis from the jaw frame's origin
                       # the stick's line crosses it, m. Another angle uses the nearest hub's figure
MIN_HEIGHT = 0.08      # m: the stick's whole sweep stays this far above the table
MIN_GAP = 0.05         # m: the stick's sweep, from 5 cm out, stays this far from the arm's own skeleton
STEPS_PER_RPM = 4096 / 60
MAX_RPM = 40.0         # the servo's no-load speed is about 45 RPM (stated)
ACCEL = 20             # Acceleration register: about 2000 steps/s^2 (100 each, Feetech), so 0 to 40 RPM in 1.4 s
RAMP_S = 3.0           # seconds to reach speed in software too, on top of the register
SLOW = 0.5             # under this share of the goal speed...
SLOW_S = 1.0           # ...for this long after the ramp: blocked, stop
SPIN_TORQUE = 400      # servo 6's Torque_Limit for spinning (LeRobot caps it at 500)
REST_S = 10.0          # between ladder steps, spinner stopped


def apex(cone_deg):
    return HUBS[min(HUBS, key=lambda c: abs(c - cone_deg))]


def axis_and_apex(q, cone_deg=45):
    """The spin axis (unit vector) and where the stick's line crosses it, for joint angles q (radians, six)."""
    m = jaw.jaw_frame(q)
    a = m[:3, :3] @ jaw.JAW_AXIS
    return a, m[:3, 3] + apex(cone_deg) * a


def cone(q, stick, cone_deg, n=72, along=12):
    """Points of the stick over one turn: (n, along, 3)."""
    a, o = axis_and_apex(q, cone_deg)
    u = np.cross(a, [0, 0, 1.0] if abs(a[2]) < 0.9 else [1.0, 0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(a, u)
    c = np.radians(cone_deg)
    phi = np.linspace(0, 2 * np.pi, n, endpoint=False)
    d = np.cos(c) * a + np.sin(c) * (np.cos(phi)[:, None] * u + np.sin(phi)[:, None] * v)
    s = np.linspace(0, stick, along)
    return o + s[None, :, None] * d[:, None, :]


def gap_to_arm(q, pts):
    """Nearest distance from points to the arm's skeleton segments (base to the wrist roll)."""
    sk = arm.skeleton(q[:5], 0.0)[:-1]
    best = np.inf
    for p0, p1 in zip(sk[:-1], sk[1:]):
        d = p1 - p0
        t = np.clip(((pts - p0) @ d) / max(d @ d, 1e-12), 0, 1)
        best = min(best, float(np.linalg.norm(pts - (p0 + t[:, None] * d), axis=1).min()))
    return best


def check(q, stick, cone_deg):
    pts = cone(q, stick, cone_deg)
    far = pts[:, pts.shape[1] // 3 if stick > 0.15 else 1:].reshape(-1, 3)
    out = {"lowest_m": round(float(pts[..., 2].min()), 3), "gap_to_arm_m": round(gap_to_arm(q, far), 3)}
    a, o = axis_and_apex(q, cone_deg)
    out["axis"] = [round(float(x), 3) for x in a]
    out["apex_m"] = [round(float(x), 3) for x in o]
    out["tip_circle_radius_m"] = round(stick * np.sin(np.radians(cone_deg)), 3)
    out["tip_height_m"] = [round(float(pts[:, -1, 2].min()), 3), round(float(pts[:, -1, 2].max()), 3)]
    return out


def choose_pose(aim, stick, cone_deg):
    """The pose nearest the arm's home that aims the spin axis and keeps the sweep clear. Model radians, six."""
    want = {"up": np.array([0, 0, 1.0]), "forward": np.array([1.0, 0, 0])}[aim]
    lim = np.radians([[ap.limits(CAL, ap.offsets(CAL))[j][k] for k in (0, 1)] for j in ap.JOINTS])
    best = None
    for lift in np.radians(np.arange(-30, 31, 10)):
        for elbow in np.radians(np.arange(0, 91, 10)):
            for wrist in np.radians(np.arange(-60, 61, 10)):
                for roll in np.radians(np.arange(-90, 91, 15)):
                    q = jaw.pose(lift, elbow, wrist, roll=roll, jaw=0.0)
                    if ((q[:5] < lim[:, 0]) | (q[:5] > lim[:, 1])).any():
                        continue
                    a, _ = axis_and_apex(q)
                    miss = np.degrees(np.arccos(np.clip(a @ want, -1, 1)))
                    if miss > 10:
                        continue
                    c = check(q, stick, cone_deg)
                    if c["lowest_m"] < MIN_HEIGHT or c["gap_to_arm_m"] < MIN_GAP:
                        continue
                    cost = miss + 0.2 * np.degrees(np.abs(q[:5]).sum())
                    if best is None or cost < best[0]:
                        best = (cost, q, miss, c)
    if best is None:
        return None
    return best[1], best[2], best[3]


def plan(aim, stick, cone_deg, rpm):
    got = choose_pose(aim, stick, cone_deg)
    if got is None:
        return None
    q, miss, c = got
    c |= {"aim": aim, "aim_miss_deg": round(float(miss), 1),
          "pose_deg": {j: round(float(v), 1) for j, v in zip(ap.JOINTS, np.degrees(q[:5]))},
          "tip_speed_m_s": round(2 * np.pi * c["tip_circle_radius_m"] * rpm / 60, 2)}
    return q, c


def problems(c, rpm):
    out = []
    if rpm > MAX_RPM:
        out.append(f"{rpm:g} RPM is over the {MAX_RPM:g} allowed (the servo's no-load speed is about 45)")
    return out


def spin(robot, off, rpm, seconds, torque_limit, prefix="spin"):
    """Spin servo 6 at rpm for `seconds` after the ramp, watching. Returns the record (samples and scores)."""
    goal = int(round(rpm * STEPS_PER_RPM))
    samples, slow_since, pinned_since, why = [], None, None, None
    home = ap.read(robot, off)
    t0 = time.time()
    total = RAMP_S + seconds
    last_temp = -1.0
    temps = {}
    try:
        while time.time() - t0 < total:
            t = time.time() - t0
            want = int(goal * min(1.0, t / RAMP_S))
            robot.bus.write("Goal_Velocity", "gripper", want, normalize=False)
            v = robot.bus.read("Present_Velocity", "gripper", normalize=False)
            load = {j: int(x) for j, x in robot.bus.sync_read("Present_Load", normalize=False).items()}
            now = ap.read(robot, off)
            if t - last_temp >= 1.0:
                temps = {j: int(x) for j, x in robot.bus.sync_read("Present_Temperature", normalize=False).items()}
                last_temp = t
            samples.append({"t": round(t, 3), "goal": want, "velocity": int(v), "load": load,
                            "pos": {j: round(now[j], 2) for j in ap.JOINTS}})
            drift = max(ap.JOINTS, key=lambda j: abs(now[j] - home[j]))
            if abs(now[drift] - home[drift]) > ap.TRACK:
                why = f"{drift} pushed {now[drift] - home[drift]:+.1f} deg off its pose"
                break
            if max(temps.values(), default=0) >= ac.STOP_C:
                why = f"{max(temps, key=temps.get)} at {max(temps.values())} C"
                break
            if t > RAMP_S and abs(v) < SLOW * goal:
                slow_since = slow_since or t
                if t - slow_since > SLOW_S:
                    why = f"spinning at {abs(v) / STEPS_PER_RPM:.1f} RPM against {rpm:g} asked: blocked or tangled"
                    break
            else:
                slow_since = None
            at = [j for j, x in load.items() if abs(x) >= ac.AT_LIMIT * torque_limit[j]]
            if at:
                pinned_since = pinned_since or t
                if (t - pinned_since) * 1000 > ac.MAX_AT_LIMIT_MS:
                    why = f"{at[0]} at its torque limit for over {ac.MAX_AT_LIMIT_MS} ms"
                    break
            else:
                pinned_since = None
            time.sleep(max(0.0, t0 + (len(samples)) / 20 - time.time()))          # 20 a second
    finally:
        robot.bus.write("Goal_Velocity", "gripper", 0, normalize=False)            # the register ramps it down
    deadline = time.time() + 5
    while time.time() < deadline and abs(robot.bus.read("Present_Velocity", "gripper", normalize=False)) > 20:
        time.sleep(0.1)
    steady = [s for s in samples if s["t"] > RAMP_S + 1]
    rpms = np.array([abs(s["velocity"]) / STEPS_PER_RPM for s in steady]) if steady else np.zeros(1)
    scores = {"rpm_mean": round(float(rpms.mean()), 2), "rpm_spread": round(float(rpms.std()), 2),
              "rpm_lowest": round(float(rpms.min()), 2),
              "peak_load": {j: max(abs(s["load"][j]) for s in samples) for j in samples[0]["load"]} if samples else {},
              "arm_drift_deg": round(max((abs(s["pos"][j] - home[j]) for s in samples for j in ap.JOINTS),
                                         default=0.0), 2),
              "temperature_after": {j: int(x) for j, x in
                                    robot.bus.sync_read("Present_Temperature", normalize=False).items()}}
    return {"run": datetime.datetime.now().strftime(f"{prefix}-%Y%m%d-%H%M%S"), "stopped": why, "scores": scores,
            "samples": samples}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("port", nargs="?")
    p.add_argument("--aim", choices=["up", "forward"], default="up")
    p.add_argument("--stick", type=float, default=60, help="stick length, cm (default 60)")
    p.add_argument("--cone", type=float, default=45, help="the stick's angle from the spin axis, deg (default 45)")
    p.add_argument("--rpm", type=float, default=10)
    p.add_argument("--seconds", type=float, default=15, help="at speed, after the ramp")
    p.add_argument("--ladder", nargs=3, type=float, metavar=("FROM", "STEP", "TO"), help="RPM, faster each step")
    p.add_argument("--open-limits", action="store_true", help="write servo 6's position limits 0-4095 while spinning")
    p.add_argument("--dry", action="store_true")
    a = p.parse_args()
    if not (10 <= a.stick <= 100 and 5 <= a.cone <= 80 and 1 <= a.rpm <= MAX_RPM and 3 <= a.seconds <= 120):
        raise SystemExit(f"Keep --stick 10-100 cm, --cone 5-80 deg, --rpm 1-{MAX_RPM:g}, --seconds 3-120.")
    rpms = [a.rpm]
    if a.ladder:
        lo, step, hi = a.ladder
        if not (1 <= lo <= hi <= MAX_RPM and step > 0 and (hi - lo) / step <= 20):
            raise SystemExit(f"Keep --ladder within 1-{MAX_RPM:g} RPM and at most 20 steps.")
        rpms = [round(lo + k * step, 2) for k in range(int(round((hi - lo) / step)) + 1)]
    stick = a.stick / 100
    got = plan(a.aim, stick, a.cone, max(rpms))
    if got is None:
        raise SystemExit(f"No pose aims the axis {a.aim} with a {a.stick:g} cm stick at {a.cone:g} deg and keeps it "
                         f"{MIN_HEIGHT * 100:.0f} cm off the table and {MIN_GAP * 100:.0f} cm off the arm. "
                         "Try a smaller --cone or a shorter --stick.")
    q, c = got
    if a.cone not in HUBS:
        print(f"No hub is drawn at {a.cone:g} deg (there are {', '.join(str(h) for h in sorted(HUBS))}); this plan is for one that is not built.")
    print(f"Spin axis {a.aim} (off by {c['aim_miss_deg']} deg): pose " +
          "  ".join(f"{j} {v:+.0f}" for j, v in c["pose_deg"].items()))
    print(f"  stick {a.stick:g} cm at {a.cone:g} deg: tip circle {c['tip_circle_radius_m'] * 200:.0f} cm across, "
          f"tip {c['tip_height_m'][0] * 100:.0f} to {c['tip_height_m'][1] * 100:.0f} cm above the table")
    print(f"  lowest point of the sweep {c['lowest_m'] * 100:.0f} cm,"
          f" nearest the arm {c['gap_to_arm_m'] * 100:.0f} cm. On paper; the hub's real size may move it a little.")
    for r in rpms:
        print(f"  {r:g} RPM: tip at {2 * np.pi * c['tip_circle_radius_m'] * r / 60:.2f} m/s, {r / 60:.2f} turns a second")
    bad = problems(c, max(rpms))
    if bad:
        raise SystemExit("Not run: " + "; ".join(bad) + ".")
    if a.dry:
        return
    if not a.port:
        raise SystemExit("Give the port to run on the arm, or --dry.")
    if input("Is the stick holder (v1 or the v2 fork) OFF, the spinner hub ON servo 6, and the stick OFF the hub (it goes on at the "
             "pose)? Type yes: ").strip().lower() != "yes":
        raise SystemExit("Not run.")
    off = ap.offsets(CAL)
    torque = {**ap.TORQUE, **ac.HOLDER_TORQUE, "gripper": SPIN_TORQUE}
    robot = ap.open_arm(a.port, torque=torque)
    old_limits, moves, start, records = None, [], None, []
    try:
        start = ap.read(robot, off)
        input("Keep a hand near the arm and clear the stick's circle. Enter switches torque on and moves to the "
              "pose, through home (Ctrl-C cuts torque) ")
        robot.configure()
        ap.move(robot, off, {j: 0.0 for j in ap.JOINTS}, moves, "home")
        ap.move(robot, off, c["pose_deg"], moves, "spin pose")
        input("At the pose. Fit the stick in the hub, tie the ribbon to its swivel, then Enter ")
        with robot.bus.torque_disabled("gripper"):
            if a.open_limits:
                old_limits = {r: robot.bus.read(r, "gripper", normalize=False)
                              for r in ("Min_Position_Limit", "Max_Position_Limit")}
                robot.bus.write("Min_Position_Limit", "gripper", 0, normalize=False)
                robot.bus.write("Max_Position_Limit", "gripper", 4095, normalize=False)
            robot.bus.set_operating_mode("velocity", "gripper")
            robot.bus.write("Acceleration", "gripper", ACCEL, normalize=False)
            robot.bus.write("Goal_Velocity", "gripper", 0, normalize=False)
        print(f"  servo 6 in velocity mode; its Max_Temperature_Limit reads "
              f"{robot.bus.read('Max_Temperature_Limit', 'gripper', normalize=False)} C")
        input(f"\nEnter to spin: {', '.join(f'{r:g}' for r in rpms)} RPM, {a.seconds:g} s each at speed ")
        print("\n  RPM asked   got (mean / lowest / spread)   arm drift deg   peak load   hottest C")
        for k, r in enumerate(rpms):
            if not ac.cool_enough(robot):
                break
            rec = spin(robot, off, r, a.seconds, torque)
            rec |= {"settings": {"aim": a.aim, "stick_m": stick, "cone_deg": a.cone, "rpm": r, "seconds": a.seconds,
                                 "ramp_s": RAMP_S, "accel_register": ACCEL, "torque_limit": torque,
                                 "open_limits": a.open_limits, "apex_m": apex(a.cone)}, "plan": c}
            (HERE / "runs" / f"{rec['run']}.json").write_text(json.dumps(rec, indent=1))
            records.append(rec)
            s = rec["scores"]
            print(f"  {r:>9g}   {s['rpm_mean']:>6.1f} / {s['rpm_lowest']:>5.1f} / {s['rpm_spread']:<5.1f}"
                  f"               {s['arm_drift_deg']:>5.1f}       {max(s['peak_load'].values(), default=0):>5}"
                  f"       {max(s['temperature_after'].values()):>3}")
            if rec["stopped"]:
                print(f"Stopped: {rec['stopped']}.")
                break
            if k < len(rpms) - 1:
                time.sleep(REST_S)
    except ap.Stopped as e:
        print(f"\nStopped: {e}")
        input("Support the arm, then Enter to make it go limp ")
        start = None
    except KeyboardInterrupt:
        print("\nStopped by Ctrl-C.")
        start = None
    finally:
        try:
            robot.bus.write("Goal_Velocity", "gripper", 0, normalize=False)
            time.sleep(1.5)
            robot.bus.disable_torque("gripper")
            robot.bus.set_operating_mode("position", "gripper")
            if old_limits:
                for reg, val in old_limits.items():
                    robot.bus.write(reg, "gripper", val, normalize=False)
            print("  servo 6 back in position mode, limp" + (", its limits put back" if old_limits else ""))
            if start is not None:
                input("\nTake the stick off the hub (the arm's moves are not checked with it on), then Enter to go "
                      "to the rest pose and go limp ")
                ap.finish(robot, off, moves, start)
        finally:
            ap.close_arm(robot)
    if len(records) > 1 or a.ladder:
        clean = [r for r in records if not r["stopped"]]
        summary = {"ladder": datetime.datetime.now().strftime("spin-ladder-%Y%m%d-%H%M%S"), "plan": c,
                   "rpms_planned": rpms, "runs": [r["run"] for r in records],
                   "fastest_clean_rpm": max((r["settings"]["rpm"] for r in clean), default=None),
                   "fastest_clean_tip_m_s": max((round(2 * np.pi * c["tip_circle_radius_m"] * r["scores"]["rpm_mean"]
                                                       / 60, 2) for r in clean), default=None),
                   "why": next((r["stopped"] for r in records if r["stopped"]), "every step ran"),
                   "steps": [{"rpm": r["settings"]["rpm"], "scores": r["scores"], "stopped": r["stopped"]}
                             for r in records]}
        out = HERE / "runs" / f"{summary['ladder']}.json"
        out.write_text(json.dumps(summary, indent=1))
        print(f"\nFastest clean: {summary['fastest_clean_rpm']} RPM, tip {summary['fastest_clean_tip_m_s']} m/s; "
              f"{summary['why']}.\nSummary: {out}")


if __name__ == "__main__":
    main()
