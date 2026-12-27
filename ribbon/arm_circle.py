"""Phase 2, first step: the bare gripper traces circles in the arm's own vertical plane, logged.

    ~/.venvs/lerobot/bin/python ribbon/arm_circle.py PORT                     8 cm circle at 0.10 m/s, 3 loops
    ~/.venvs/lerobot/bin/python ribbon/arm_circle.py PORT --speed 0.2 --loops 5
    ~/.venvs/lerobot/bin/python ribbon/arm_circle.py --dry                    the plan's numbers, no arm needed
    .venv/bin/python ribbon/arm_circle.py --view                              watch the plan on the model in Rerun
    ~/.venvs/lerobot/bin/python ribbon/arm_circle.py PORT --runs 5            five runs, each corrected by the last
    ~/.venvs/lerobot/bin/python ribbon/arm_circle.py PORT --stick 25 --size 12    the tip of a stick held in the gripper

The circle is in the vertical plane straight out in front of the base, so the shoulder pan and wrist roll stay
still and a side camera sees it face-on. The point traced is TIP metres past the wrist roll joint, about the end of
the closed gripper, plus --stick: how far a stick held straight out from the fingertips reaches past them. With a
stick, the circle's centre is the one, among a grid in the arm's plane, where the joints move least while staying
15 degrees inside their ranges and the whole arm and stick 8 cm above the table (found once, kept in ribbon/runs/). The tip speeds up from rest over RAMP seconds, holds `--speed` (metres a second along the
circle), slows to rest over RAMP seconds and stops where it began. Joint angles come from the model's path follower
(arm.track), checked before anything moves: every point reached within 1 mm, every joint inside its range, no joint
faster than MAX_JOINT_SPEED.

Each run gets a run id and a JSON file in ribbon/runs/ with its settings and scores: how far the real tip (worked
out from the measured joints) strayed from the circle, each joint's roughness and lag, peak loads, and the motor
temperatures before and after. Uses the safe connect from arm_pose.py; a joint lagging its command by more than
TRACK plus LAG_S seconds of its own speed stops the arm.

Run-to-run correction: after each run, each joint's miss at every moment (planned angle less measured angle) is
read LEAD_S seconds ahead (the arm answers late), smoothed over SMOOTH_S seconds, and GAIN of it is added to the
commands for the next run. So the next run aims higher where the arm sagged and earlier where it lagged. The
correction is kept in ribbon/runs/ for each circle (size, speed, loops) and carries over between sessions;
--fresh starts again from none. Scores are always against the planned circle, never the corrected commands.
Corrected commands go through the same range and speed checks; no correction exceeds MAX_CORRECTION degrees.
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
GAIN = 0.7                     # share of the last run's miss added to the next run's commands
LEAD_S = 0.12                  # how late the arm answers, from the first run: the miss is read this far ahead
SMOOTH_S = 0.1                 # moving-average window for the correction, so encoder steps are not learned
MAX_CORRECTION = 15.0          # degrees, any joint, any moment
REST_S = 5.0                   # seconds holding still between runs


def best_centre(size, tip):
    """Where in the arm's plane a circle `size` across, traced `tip` metres past the wrist roll, needs least joint
    motion, keeping 15 degrees inside the model's ranges and everything 8 cm above the table. Cached."""
    cache = HERE / "runs" / f"circle-centre-{size * 100:g}cm-tip{tip * 100:g}cm.json"
    if cache.exists():
        return tuple(json.loads(cache.read_text())["centre"])
    print("Finding where to put the circle (once for this size and stick)...")
    home, lim, best = np.zeros(5), np.degrees(arm.A.limits), None
    u = np.linspace(0, 1, 61)
    for cx in np.arange(0.20, 0.70, 0.04):
        for cz in np.arange(0.15, 0.60, 0.04):
            pts = np.stack([cx + size / 2 * np.cos(2 * np.pi * u), np.zeros_like(u),
                            cz + size / 2 * np.sin(2 * np.pi * u)], axis=1)
            q0, m0 = arm.track(np.linspace(arm.tip(home, tip), pts[0], 30), home, tip, home=home)
            q, miss = arm.track(np.vstack([pts, pts]), q0[-1], tip, home=q0[-1])
            q, miss = q[len(u):], miss[len(u):]
            if max(miss.max(), m0.max()) > 1e-3:
                continue
            d = np.degrees(q)
            margin = np.minimum(d.min(0) - lim[:, 0], lim[:, 1] - d.max(0))[1:4].min()
            low = min(arm.skeleton(x, tip)[2:, 2].min() for x in q)
            span = np.ptp(d, axis=0)[1:4].max()
            if margin >= 15 and low >= 0.08 and (best is None or span < best[0]):
                best = (span, (round(float(cx), 2), round(float(cz), 2)))
    if best is None:
        raise SystemExit(f"No place in reach for a {size * 100:g} cm circle with this stick.")
    cache.parent.mkdir(exist_ok=True)
    cache.write_text(json.dumps({"centre": best[1], "joint_span_deg": round(float(best[0]), 1)}))
    return best[1]


def tip_path(size, speed, loops, rate=ap.RATE, centre=None, ramp=RAMP):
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
    cx, cz = centre or CENTRE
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
    for j in JOINTS:                                          # speed and the real range: command_problems
        if numbers["limit_margin_deg"][j] < ap.MARGIN:
            out.append(f"{j} would come within {numbers['limit_margin_deg'][j]} deg of its model limit")
    return out


def tip_of(pose):
    return arm.tip(np.radians([pose[j] for j in JOINTS]), TIP)


def stream(robot, off, times, targets, sent):
    """Send each command at its time; return the trace (t, target, sent, measured, load). Stops the arm if a joint
    strays too far from its planned angle."""
    trace = []
    t0 = time.time()
    for k, (t, want, cmd) in enumerate(zip(times, targets, sent)):
        robot.send_action({f"{j}.pos": cmd[j] + off[j] for j in JOINTS})
        time.sleep(max(0.0, t0 + t - time.time()))
        now = ap.read(robot, off)
        load = robot.bus.sync_read("Present_Load", normalize=False)
        trace.append((time.time() - t0, want, cmd, now, {j: int(load[j]) for j in JOINTS}))
        dt = t - times[k - 1] if k else 1 / ap.RATE
        prev = targets[k - 1] if k else want
        for j in JOINTS:
            allowed = ap.TRACK + LAG_S * abs(want[j] - prev[j]) / dt
            if abs(now[j] - want[j]) > allowed:
                ap.stop(robot, off, f"{j} is {now[j] - want[j]:+.1f} deg off its planned angle at {t:.2f} s "
                                    f"(allowed {allowed:.1f})")
    return trace


def scores(trace, size):
    times = [x[0] for x in trace]
    want = np.array([tip_of(x[1]) for x in trace])
    got = np.array([tip_of(x[3]) for x in trace])
    err = np.linalg.norm(got - want, axis=1) * 1000
    cx, cz = CENTRE
    off_circle = (np.hypot(got[:, 0] - cx, got[:, 2] - cz) - size / 2) * 1000
    late = min(range(0, 30), key=lambda k: np.mean(np.linalg.norm(got[k:] - want[:len(want) - k], axis=1)))
    out = {"tip_error_mm": {"rms": round(float(np.sqrt(np.mean(err ** 2))), 2), "max": round(float(err.max()), 2)},
           "tip_error_share_of_circle": round(float(np.sqrt(np.mean(err ** 2)) / (size * 1000)), 4),
           "off_circle_mm": {"rms": round(float(np.sqrt(np.mean(off_circle ** 2))), 2),
                             "max": round(float(np.abs(off_circle).max()), 2)},
           # against the plan's own average point: the path dwells at its start, so that is not the centre
           "drawn_centre_offset_mm": [round(float(v), 1) for v in (got[:, [0, 2]].mean(0) - want[:, [0, 2]].mean(0)) * 1000],
           "late_ms": int(late * 1000 / ap.RATE),
           "roughness_deg_s": {}, "lag_deg": {}, "peak_load": {}}
    for j in JOINTS:
        c = [x[1][j] for x in trace]
        m = [x[3][j] for x in trace]
        if np.ptp(c) > 1:
            out["roughness_deg_s"][j] = round(ap.roughness(times, c, m), 2)
            out["lag_deg"][j] = {"rms": round(float(np.sqrt(np.mean((np.array(m) - c) ** 2))), 2),
                                 "max": round(float(np.abs(np.array(m) - c).max()), 2)}
        out["peak_load"][j] = int(max(abs(x[4][j]) for x in trace))
    gaps = np.diff(times) * 1000
    out["command_gap_ms"] = {"mean": round(float(gaps.mean()), 1), "sd": round(float(gaps.std()), 1),
                             "max": round(float(gaps.max()), 1)}
    return out


def learn(correction, targets, measured, gain=GAIN, lead_s=LEAD_S, smooth_s=SMOOTH_S, rate=ap.RATE):
    """The next run's correction (T, 5) degrees: this one's, plus `gain` of the miss read `lead_s` ahead and
    smoothed. targets and measured are (T, 5) arrays of degrees."""
    miss = np.asarray(targets, float) - np.asarray(measured, float)
    lead = int(round(lead_s * rate))
    ahead = np.vstack([miss[lead:], np.repeat(miss[-1:], lead, axis=0)]) if lead else miss
    w = max(1, int(round(smooth_s * rate)) | 1)              # odd window
    pad = np.pad(ahead, ((w // 2, w // 2), (0, 0)), mode="edge")
    kernel = np.ones(w) / w
    smooth = np.stack([np.convolve(pad[:, k], kernel, mode="valid") for k in range(pad.shape[1])], axis=1)
    return np.clip(np.asarray(correction, float) + gain * smooth, -MAX_CORRECTION, MAX_CORRECTION)


def corrected(poses, correction):
    return [{j: p[j] + correction[i][k] for k, j in enumerate(JOINTS)} for i, p in enumerate(poses)]


def command_problems(times, commands, lim):
    """Range and speed checks on the commands actually to be sent."""
    deg = np.array([[c[j] for j in JOINTS] for c in commands])
    speeds = np.abs(np.diff(deg, axis=0)) / np.diff(times)[:, None]
    out = []
    for k, j in enumerate(JOINTS):
        if speeds[:, k].max() > MAX_JOINT_SPEED:
            out.append(f"{j} would turn {speeds[:, k].max():.0f} deg/s, over {MAX_JOINT_SPEED:g}")
        if deg[:, k].min() < lim[j][0] or deg[:, k].max() > lim[j][1]:
            out.append(f"{j} would reach {deg[:, k].min():+.0f} to {deg[:, k].max():+.0f} deg, outside its "
                       f"calibrated {lim[j][0]:+.0f} to {lim[j][1]:+.0f}")
    return out


def correction_file(size, speed, loops):
    stick = round((TIP - 0.10) * 100)
    return HERE / "runs" / (f"circle-correction-{size * 100:g}cm-{speed:g}ms-{loops}loops"
                            + (f"-stick{stick}cm" if stick else "") + ".json")


def load_correction(path, n, fresh):
    if fresh or not path.exists():
        return np.zeros((n, len(JOINTS))), []
    d = json.loads(path.read_text())
    c = np.array(d["correction"])
    if c.shape != (n, len(JOINTS)) or d.get("centre") != list(CENTRE) or d.get("tip") != TIP:
        print("The saved correction is for a different plan: starting from none.")
        return np.zeros((n, len(JOINTS))), []
    return c, d["runs"]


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
    arm_pose_sim.show(frames, extra={"circle": pts}, tip=TIP,
                      title=f"circle {size * 100:g} cm, {speed:g} m/s, {loops} loops, tip {TIP * 100:g} cm past the wrist roll")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("port", nargs="?")
    p.add_argument("--size", type=float, default=8, help="circle diameter, cm (default 8)")
    p.add_argument("--speed", type=float, default=0.10, help="tip speed along the circle, m/s (default 0.10)")
    p.add_argument("--loops", type=int, default=3)
    p.add_argument("--runs", type=int, default=1, help="runs back to back, each corrected by the one before")
    p.add_argument("--fresh", action="store_true", help="ignore the saved correction and start from none")
    p.add_argument("--stick", type=float, default=0, help="cm of stick past the gripper's fingertips (default none)")
    p.add_argument("--dry", action="store_true", help="print the plan's numbers; move nothing")
    p.add_argument("--view", action="store_true", help="show the plan on the model in Rerun; move nothing")
    a = p.parse_args()
    size = a.size / 100
    global TIP, CENTRE
    if not 0 <= a.stick <= 70:
        raise SystemExit("Keep --stick 0-70 cm.")
    if a.stick:
        TIP = 0.10 + a.stick / 100
        CENTRE = best_centre(size, TIP)
    if not (2 <= a.size <= 20 and 0.02 <= a.speed <= 1.0 and 1 <= a.loops <= 20 and 1 <= a.runs <= 20):
        raise SystemExit("Keep --size 2-20 cm, --speed 0.02-1.0 m/s, --loops 1-20, --runs 1-20.")
    t, pts, poses, numbers = plan(size, a.speed, a.loops)
    print(f"Circle {a.size:g} cm across at {a.speed:g} m/s, {a.loops} loops"
          + (f", traced by a stick reaching {a.stick:g} cm past the fingertips" if a.stick else "")
          + f", centred {CENTRE[0] * 100:.0f} cm in front of the base and {CENTRE[1] * 100:.0f} cm up: {numbers['seconds']} s, "
          f"{numbers['loop_seconds']} s a loop at full speed.")
    print("  peak joint speed, deg/s: " + "  ".join(f"{j} {v}" for j, v in numbers["peak_joint_speed_deg_s"].items()))
    print("  closest to a limit, deg: " + "  ".join(f"{j} {v}" for j, v in numbers["limit_margin_deg"].items()))
    cal = json.loads((HERE / "calibration" / "ribbon_follower.json").read_text())
    off = ap.offsets(cal)
    lim = ap.limits(cal, off)                                 # the real arm's calibrated range, less ap.MARGIN
    bad = problems(numbers) + command_problems(t, poses, lim)
    cfile = correction_file(size, a.speed, a.loops)
    correction, history = load_correction(cfile, len(poses), a.fresh)
    if history:
        print(f"  using the correction learned over {len(history)} run(s), largest "
              f"{np.abs(correction).max():.1f} deg")
    commands = corrected(poses, correction)
    if history:
        bad += [f"with the correction, {x}" for x in command_problems(t, commands, lim)]
    if bad:
        raise SystemExit("Not run: " + "; ".join(dict.fromkeys(bad)) + ".")
    if a.view:
        view(size, a.speed, a.loops)
        return
    if a.dry:
        return
    if not a.port:
        raise SystemExit("Give the port to run on the arm, or --dry / --view.")

    settings = {"stick_past_fingertips_m": a.stick / 100, "size_m": size, "speed_m_s": a.speed, "loops": a.loops, "centre_m": CENTRE, "tip_m": TIP,
                "ramp_s": RAMP, "rate_hz": ap.RATE, "p": 16, "torque_limit": ap.TORQUE,
                "learning": {"gain": GAIN, "lead_s": LEAD_S, "smooth_s": SMOOTH_S, "max_deg": MAX_CORRECTION}}
    robot = ap.open_arm(a.port)
    record = None
    try:
        start = ap.read(robot, off)
        input("Keep a hand near the arm and the space in front clear. Enter switches torque on and moves to the "
              "circle's start, through home (Ctrl-C cuts torque) ")
        robot.configure()
        moves = []
        ap.move(robot, off, {j: 0.0 for j in JOINTS}, moves, "home")       # from rest, through the upright pose
        ap.move(robot, off, commands[0], moves, "circle start")
        input(f"\nAt the circle's start. Enter to run {a.runs} time(s), {numbers['seconds']} s each, "
              f"{REST_S:g} s rest between ")
        print("\n run   tip error mm (rms / worst)   off the circle mm   drawn centre mm (fwd, up)   late ms   "
              "peak load   hottest C")
        for n in range(a.runs):
            run = datetime.datetime.now().strftime("circle-%Y%m%d-%H%M%S")
            record = {"run": run, "kind": "bare gripper circle", "settings": settings, "plan": numbers,
                      "correction_from_runs": list(history), "correction_largest_deg":
                          round(float(np.abs(correction).max()), 2)}
            trace = stream(robot, off, list(t), poses, commands)
            s = scores(trace, size)
            temps = {j: int(v) for j, v in robot.bus.sync_read("Present_Temperature", normalize=False).items()}
            record |= {"scores": s, "temperature_after": temps,
                       "trace": [{"t": round(x[0], 4), "target": {j: round(x[1][j], 2) for j in JOINTS},
                                  "sent": {j: round(x[2][j], 2) for j in JOINTS},
                                  "pos": {j: round(x[3][j], 2) for j in JOINTS}, "load": x[4]} for x in trace]}
            out = HERE / "runs" / f"{run}.json"
            out.write_text(json.dumps(record, indent=1))
            record = None
            print(f" {len(history) + 1:>3}   {s['tip_error_mm']['rms']:>8.1f} / {s['tip_error_mm']['max']:<8.1f}"
                  f"          {s['off_circle_mm']['rms']:>6.1f}            {s['drawn_centre_offset_mm'][0]:+6.1f}, "
                  f"{s['drawn_centre_offset_mm'][1]:+6.1f}            {s['late_ms']:>4}     "
                  f"{max(s['peak_load'].values()):>5}       {max(temps.values()):>3}")
            history.append(run)
            correction = learn(correction, [[x[1][j] for j in JOINTS] for x in trace],
                               [[x[3][j] for j in JOINTS] for x in trace])
            cfile.write_text(json.dumps({"centre": list(CENTRE), "tip": TIP, "runs": history,
                                         "correction": np.round(correction, 3).tolist()}))
            commands = corrected(poses, correction)
            bad = command_problems(t, commands, lim)
            if bad:
                print("Stopping the series: the next correction would be refused: " + "; ".join(bad) + ".")
                break
            if n < a.runs - 1:
                ap.move(robot, off, commands[0], moves, "circle start")
                time.sleep(REST_S)
        input("\nEnter to go to the rest pose and go limp ")
        ap.finish(robot, off, moves, start)
    except ap.Stopped as e:
        print(f"\nStopped: {e}")
        if record:
            record["stopped"] = str(e)
        input("Support the arm, then Enter to make it go limp ")
    except KeyboardInterrupt:
        print("\nStopped by Ctrl-C: torque cut.")
        if record:
            record["stopped"] = "Ctrl-C"
    finally:
        ap.close_arm(robot)
        if record:                                            # a run that did not finish
            (HERE / "runs" / f"{record['run']}.json").write_text(json.dumps(record, indent=1))
        print(f"Correction kept in {cfile}" if cfile.exists() else "")


if __name__ == "__main__":
    main()
