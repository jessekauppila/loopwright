"""Phase 2, first step: the bare gripper traces circles in the arm's own vertical plane, logged.

    ~/.venvs/lerobot/bin/python ribbon/arm_circle.py PORT                     8 cm circle at 0.10 m/s, 3 loops
    ~/.venvs/lerobot/bin/python ribbon/arm_circle.py PORT --speed 0.2 --loops 5
    ~/.venvs/lerobot/bin/python ribbon/arm_circle.py --dry                    the plan's numbers, no arm needed
    .venv/bin/python ribbon/arm_circle.py --view                              watch the plan on the model in Rerun

The circle is in the vertical plane straight out in front of the base, so the shoulder pan and wrist roll stay
still and a side camera sees it face-on. The point traced is TIP metres past the wrist roll joint, about the end of
the closed gripper. The tip speeds up from rest over RAMP seconds, holds `--speed` (metres a second along the
circle), slows to rest over RAMP seconds and stops where it began. Joint angles come from the model's path follower
(arm.track), checked before anything moves: every point reached within 1 mm, every joint inside its range, no joint
faster than MAX_JOINT_SPEED.

Each run gets a run id and a JSON file in ribbon/runs/ with its settings and scores: how far the real tip (worked
out from the measured joints) strayed from the circle, each joint's roughness and lag, peak loads, and the motor
temperatures before and after. Uses the safe connect from arm_pose.py; a joint lagging its command by more than
TRACK plus LAG_S seconds of its own speed stops the arm.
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
import arm_pose as ap  # noqa: E402

JOINTS = ap.JOINTS
TIP = 0.10                     # metres past the wrist roll joint: the end of the closed gripper, roughly
CENTRE = (0.34, 0.18)          # metres forward of and above the base: where an 8 cm circle needs least joint motion
RAMP = 1.0                     # seconds to reach speed, and to stop
MAX_JOINT_SPEED = 120.0        # degrees a second; the servos' no-load speed is about 270
LAG_S = 0.25                   # seconds of a joint's own speed it may lag by, on top of ap.TRACK


def tip_path(size, speed, loops, rate=ap.RATE, centre=CENTRE, ramp=RAMP):
    """(times, points (T, 3)): the tip from rest round `loops` circles and back to rest at the start point."""
    around = np.pi * size * loops
    ramp = min(ramp, around / speed)                          # a short run: ramps take all of it
    cruise = (around - speed * ramp) / speed                  # each smooth ramp covers speed * ramp / 2
    total = cruise + 2 * ramp
    t = np.arange(int(np.ceil(total * rate)) + 1) / rate
    t[-1] = total

    def travelled(x):
        x = np.asarray(x, float)
        up = np.clip(x / ramp, 0, 1)
        dist_up = speed * ramp * (up ** 3 - up ** 4 / 2)       # integral of smoothstep speed
        hold = np.clip(x - ramp, 0, cruise) * speed
        down = np.clip((x - ramp - cruise) / ramp, 0, 1)
        dist_down = speed * ramp * (down - down ** 3 + down ** 4 / 2)
        return dist_up + hold + dist_down

    angle = travelled(t) / (size / 2)                         # radians round the circle, from its right-hand point
    cx, cz = centre
    pts = np.stack([cx + size / 2 * np.cos(angle), np.zeros_like(angle), cz + size / 2 * np.sin(angle)], axis=1)
    return t, pts


def plan(size, speed, loops):
    """Joint angles (degrees, dicts) for the circle, the pose it starts from, and the checks' numbers."""
    t, pts = tip_path(size, speed, loops)
    home = np.zeros(5)
    lead = np.linspace(arm.tip(home, TIP), pts[0], 60)
    q_lead, miss_lead = arm.track(lead, home, TIP, home=home)
    q, miss = arm.track(pts, q_lead[-1], TIP, home=q_lead[-1])
    deg = np.degrees(q)
    speeds = np.abs(np.diff(deg, axis=0)) / np.diff(t)[:, None]
    lim = np.degrees(arm.A.limits)
    margin = np.minimum(deg.min(0) - lim[:, 0], lim[:, 1] - deg.max(0))
    poses = [dict(zip(JOINTS, row)) for row in deg]
    numbers = {"tip_miss_mm": round(float(max(miss.max(), miss_lead.max()) * 1000), 3),
               "peak_joint_speed_deg_s": {j: round(float(v), 1) for j, v in zip(JOINTS, speeds.max(0))},
               "joint_span_deg": {j: round(float(v), 1) for j, v in zip(JOINTS, np.ptp(deg, axis=0))},
               "limit_margin_deg": {j: round(float(v), 1) for j, v in zip(JOINTS, margin)},
               "seconds": round(float(t[-1]), 2), "loop_seconds": round(float(np.pi * size / speed), 2)}
    return t, pts, poses, numbers


def problems(numbers):
    out = []
    if numbers["tip_miss_mm"] > 1:
        out.append(f"the model misses the circle by {numbers['tip_miss_mm']} mm: out of reach")
    for j in JOINTS:
        if numbers["peak_joint_speed_deg_s"][j] > MAX_JOINT_SPEED:
            out.append(f"{j} would turn {numbers['peak_joint_speed_deg_s'][j]} deg/s, over {MAX_JOINT_SPEED:g}")
        if numbers["limit_margin_deg"][j] < ap.MARGIN:
            out.append(f"{j} would come within {numbers['limit_margin_deg'][j]} deg of its model limit")
    return out


def tip_of(pose):
    return arm.tip(np.radians([pose[j] for j in JOINTS]), TIP)


def stream(robot, off, times, poses):
    """Send each pose at its time; return the trace. Stops the arm if a joint lags too far."""
    trace = []
    t0 = time.time()
    prev = poses[0]
    for k, (t, pose) in enumerate(zip(times, poses)):
        robot.send_action({f"{j}.pos": pose[j] + off[j] for j in JOINTS})
        time.sleep(max(0.0, t0 + t - time.time()))
        now = ap.read(robot, off)
        load = robot.bus.sync_read("Present_Load", normalize=False)
        trace.append((time.time() - t0, pose, now, {j: int(load[j]) for j in JOINTS}))
        dt = t - times[k - 1] if k else 1 / ap.RATE
        for j in JOINTS:
            allowed = ap.TRACK + LAG_S * abs(pose[j] - prev[j]) / dt
            if abs(now[j] - pose[j]) > allowed:
                ap.stop(robot, off, f"{j} is {now[j] - pose[j]:+.1f} deg off its command at {t:.2f} s "
                                    f"(allowed {allowed:.1f})")
        prev = pose
    return trace


def scores(trace, size):
    times = [t for t, *_ in trace]
    err = np.array([np.linalg.norm(tip_of(m) - tip_of(c)) for _, c, m, _ in trace]) * 1000
    out = {"tip_error_mm": {"rms": round(float(np.sqrt(np.mean(err ** 2))), 2), "max": round(float(err.max()), 2)},
           "tip_error_share_of_circle": round(float(np.sqrt(np.mean(err ** 2)) / (size * 1000)), 4),
           "roughness_deg_s": {}, "lag_deg": {}, "peak_load": {}}
    for j in JOINTS:
        c = [x[1][j] for x in trace]
        m = [x[2][j] for x in trace]
        if np.ptp(c) > 1:
            out["roughness_deg_s"][j] = round(ap.roughness(times, c, m), 2)
            out["lag_deg"][j] = {"rms": round(float(np.sqrt(np.mean((np.array(m) - c) ** 2))), 2),
                                 "max": round(float(np.abs(np.array(m) - c).max()), 2)}
        out["peak_load"][j] = int(max(abs(x[3][j]) for x in trace))
    gaps = np.diff(times) * 1000
    out["command_gap_ms"] = {"mean": round(float(gaps.mean()), 1), "sd": round(float(gaps.std()), 1),
                             "max": round(float(gaps.max()), 1)}
    return out


def view(size, speed, loops):
    import arm_pose_sim
    t, pts, poses, numbers = plan(size, speed, loops)
    start = {j: 0.0 for j in JOINTS}
    frames, clock = [(0.0, "home", start)], 0.0
    for p in ap.profile(start, poses[0]):
        clock += 1 / ap.RATE
        frames.append((clock, "to the circle's start", p))
    clock += 1.0                                              # the Enter before the loops
    frames += [(clock + float(tt), f"circle {size * 100:g} cm at {speed:g} m/s", p) for tt, p in zip(t, poses)]
    arm_pose_sim.show(frames, extra={"circle": pts}, title=f"circle {size * 100:g} cm, {speed:g} m/s, {loops} loops")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("port", nargs="?")
    p.add_argument("--size", type=float, default=8, help="circle diameter, cm (default 8)")
    p.add_argument("--speed", type=float, default=0.10, help="tip speed along the circle, m/s (default 0.10)")
    p.add_argument("--loops", type=int, default=3)
    p.add_argument("--dry", action="store_true", help="print the plan's numbers; move nothing")
    p.add_argument("--view", action="store_true", help="show the plan on the model in Rerun; move nothing")
    a = p.parse_args()
    size = a.size / 100
    if not (2 <= a.size <= 20 and 0.02 <= a.speed <= 1.0 and 1 <= a.loops <= 20):
        raise SystemExit("Keep --size 2-20 cm, --speed 0.02-1.0 m/s, --loops 1-20.")
    t, pts, poses, numbers = plan(size, a.speed, a.loops)
    print(f"Circle {a.size:g} cm across at {a.speed:g} m/s, {a.loops} loops: {numbers['seconds']} s, "
          f"{numbers['loop_seconds']} s a loop at full speed.")
    print("  peak joint speed, deg/s: " + "  ".join(f"{j} {v}" for j, v in numbers["peak_joint_speed_deg_s"].items()))
    print("  closest to a limit, deg: " + "  ".join(f"{j} {v}" for j, v in numbers["limit_margin_deg"].items()))
    bad = problems(numbers)
    cal = json.loads((HERE / "calibration" / "ribbon_follower.json").read_text())
    lim = ap.limits(cal, ap.offsets(cal))                    # the real arm's calibrated range, less ap.MARGIN
    for j in JOINTS:
        lo, hi = min(q[j] for q in poses), max(q[j] for q in poses)
        if lo < lim[j][0] or hi > lim[j][1]:
            bad.append(f"{j} would reach {lo:+.0f} to {hi:+.0f} deg, outside its calibrated {lim[j][0]:+.0f} to "
                       f"{lim[j][1]:+.0f}")
    if bad:
        raise SystemExit("Not run: " + "; ".join(bad) + ".")
    if a.view:
        view(size, a.speed, a.loops)
        return
    if a.dry:
        return
    if not a.port:
        raise SystemExit("Give the port to run on the arm, or --dry / --view.")

    off = ap.offsets(cal)
    run = datetime.datetime.now().strftime("circle-%Y%m%d-%H%M%S")
    settings = {"size_m": size, "speed_m_s": a.speed, "loops": a.loops, "centre_m": CENTRE, "tip_m": TIP,
                "ramp_s": RAMP, "rate_hz": ap.RATE, "p": 16, "torque_limit": ap.TORQUE}
    record = {"run": run, "kind": "bare gripper circle", "settings": settings, "plan": numbers}
    robot = ap.open_arm(a.port)
    try:
        record["temperature_before"] = {j: int(v) for j, v in
                                        robot.bus.sync_read("Present_Temperature", normalize=False).items()}
        start = ap.read(robot, off)
        input("Keep a hand near the arm and the space in front clear. Enter switches torque on and moves to the "
              "circle's start (Ctrl-C cuts torque) ")
        robot.configure()
        moves = []
        ap.move(robot, off, poses[0], moves, "circle start")
        input(f"\nAt the circle's start. Enter to trace {a.loops} loops ({numbers['seconds']} s) ")
        trace = stream(robot, off, list(t), poses)
        record["scores"] = scores(trace, size)
        record["trace"] = [{"t": round(x[0], 4), "cmd": {j: round(x[1][j], 2) for j in JOINTS},
                            "pos": {j: round(x[2][j], 2) for j in JOINTS}, "load": x[3]} for x in trace]
        s = record["scores"]
        print(f"  tip error: {s['tip_error_mm']['rms']} mm rms, {s['tip_error_mm']['max']} mm at worst "
              f"({s['tip_error_share_of_circle'] * 100:.1f}% of the circle's size)")
        print("  lag, deg rms: " + "  ".join(f"{j} {v['rms']}" for j, v in s["lag_deg"].items()))
        print("  roughness, deg/s: " + "  ".join(f"{j} {v}" for j, v in s["roughness_deg_s"].items()))
        print("  peak load (of 1000): " + "  ".join(f"{j} {v}" for j, v in s["peak_load"].items()))
        print(f"  commands every {s['command_gap_ms']['mean']} ms, spread {s['command_gap_ms']['sd']} ms, "
              f"longest {s['command_gap_ms']['max']} ms")
        record["temperature_after"] = {j: int(v) for j, v in
                                       robot.bus.sync_read("Present_Temperature", normalize=False).items()}
        print("  temperature, C, before -> after: " + "  ".join(
            f"{j} {record['temperature_before'][j]}->{record['temperature_after'][j]}" for j in JOINTS))
        input("\nEnter to go back to the start pose and go limp ")
        ap.move(robot, off, start, moves, "start")
        print("Back at the start. Going limp.")
    except ap.Stopped as e:
        print(f"\nStopped: {e}")
        record["stopped"] = str(e)
        input("Support the arm, then Enter to make it go limp ")
    except KeyboardInterrupt:
        print("\nStopped by Ctrl-C: torque cut.")
        record["stopped"] = "Ctrl-C"
    finally:
        ap.close_arm(robot)
        out = HERE / "runs" / f"{run}.json"
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps(record, indent=1))
        print(f"Run {run}: {out}")


if __name__ == "__main__":
    main()
