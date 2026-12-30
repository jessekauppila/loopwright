"""Phase 2, first step: the bare gripper traces circles in the arm's own vertical plane, logged.

    ~/.venvs/lerobot/bin/python ribbon/arm_circle.py PORT                     8 cm circle at 0.10 m/s, 3 loops
    ~/.venvs/lerobot/bin/python ribbon/arm_circle.py PORT --speed 0.2 --loops 5
    ~/.venvs/lerobot/bin/python ribbon/arm_circle.py --dry                    the plan's numbers, no arm needed
    .venv/bin/python ribbon/arm_circle.py --view                              watch the plan on the model in Rerun
    ~/.venvs/lerobot/bin/python ribbon/arm_circle.py PORT --runs 5            five runs, each corrected by the last
    ~/.venvs/lerobot/bin/python ribbon/arm_circle.py PORT --stick 25 --size 12    a stick held in the gripper's fingers
    ~/.venvs/lerobot/bin/python ribbon/arm_circle.py PORT --holder v1 --stick 29 --size 12   the printed stick holder

The circle is in the vertical plane straight out in front of the base, so the shoulder pan and wrist roll stay
still and a side camera sees it face-on. The point traced is TIP metres past the wrist roll joint, about the end of
the closed gripper, plus --stick: how far a stick held straight out from the fingertips reaches past them.

With --holder v1 the stick holder of hardware/ribbon-stick-holder is on in place of the moving jaw, and --stick is
the stick's whole length from its butt end in the clamp. The geometry is jaw.py's model of that holder. The
gripper servo, which now swings the stick, is held still at JAW_DEG (the holder's drawing puts the stick in line
with the forearm there) while the shoulder lift, elbow and wrist flex trace the circle. Its angle is turned into
LeRobot's 0-100 gripper scale assuming the model's jaw zero is encoder 2047, as for the other joints: check it with
--jaw-check before the first circle.

With a stick, the circle's centre is the one, among a grid in the arm's plane, where the joints move least while staying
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
HOLDER = None                  # None, "v1" or "v2": the stick holder in place of the moving jaw (jaw.py)
STICK = 0.0                    # with a holder: the stick's whole length, metres
JAW_DEG = 45.0                 # with a holder: where the gripper servo holds the stick; by default the angle that
                               # puts it in line with the forearm on the holder's drawing (v1 45, v2 0)
JAW_SIGN = -1                  # with the v1 holder fitted, the model's jaw angle grows as the encoder falls: its
                               # recorded travel, 933-1805, is 98 to 21 deg this way, against the drawing's 100 to -10.
                               # Taken to be the same for v2, on the same servo and horns: --jaw-level checks it
JAW_ZERO = 0.0                 # degrees to add to the model's jaw angle so it matches the real stick: measured by
                               # --jaw-level and kept in calibration/jaw_zero.json, one entry per holder
HOLDER_TORQUE = {"wrist_flex": 400,   # with a holder: the wrist carries the stick, and sat at 300 (its usual cap) in
                 "gripper": 400}      # all five of the first stick circles (Dec 26); the holder's servo sat at 300
                                      # in the dome circle at 0.6 m/s. Of 1000; LeRobot caps the gripper at 500.
HOLDER_P = 32                  # with a holder: servo 6's position gain, the motor's own default. At LeRobot's 16 the
                               # v2 fork stopped 7.6 deg off its goal with the stick on (Dec 27); arm_nudge.py,
                               # which leaves the motor's 32, brought it back within 0.7 deg
FREE = [1, 2, 3]               # the joints that trace the circle: shoulder lift, elbow, wrist flex
CENTRE = (0.34, 0.18)          # metres forward of and above the base: where an 8 cm circle needs least joint motion
RAMP = 1.0                     # seconds to reach speed, and to stop
MAX_JOINT_SPEED = 120.0        # degrees a second; the servos' no-load speed is about 270
LAG_S = 0.25                   # seconds of a joint's own speed it may lag by, on top of ap.TRACK
GAIN = 0.7                     # share of the last run's miss added to the next run's commands
LEAD_S = 0.12                  # how late the arm answers, from the first run: the miss is read this far ahead
SMOOTH_S = 0.1                 # moving-average window for the correction, so encoder steps are not learned
MAX_CORRECTION = 15.0          # degrees, any joint, any moment
REST_S = 5.0                   # seconds holding still between runs
# Going nearer the edge without cooking the servos. The servos guard themselves too: read off this arm (Dec 26),
# a load over 80 (Overload_Torque, %) for 200 ms (Protection_Time) drops the motor to 20% (Protective_Torque).
# Whether that 80% is of full torque or of Torque_Limit is not known, so stay under it either way.
SPEED_CEILING = 220.0          # deg/s: the most --max-speed may set; the servos' no-load speed is about 270
TORQUE_CEILING = 700           # of 1000: the most --torque may set, below the servos' own 80% cutback
AT_LIMIT = 0.95                # a load this share of a joint's Torque_Limit counts as at the limit
MAX_AT_LIMIT_MS = 300          # a run with any joint this long at its limit ends the series: more correction
                               # would only ask that joint for more, and heat it
HOT_C = 50                     # before a run, wait while any motor is this hot...
COOL_C = 45                    # ...until all are this cool (up to COOL_WAIT_S)
COOL_WAIT_S = 600
STOP_C = 60                    # end the series; the servos' own cutoff is usually 70 (not read off this arm)


def tool_tip(q):
    """The traced point for the five arm joints q (radians): the gripper end or fingertip stick, or the holder's
    stick tip with the gripper servo at JAW_DEG."""
    if HOLDER:
        import jaw
        return jaw.tip(np.r_[q, np.radians(JAW_DEG)], STICK)
    return arm.tip(q, TIP)


def tool_points(q):
    """Points along the arm and stick, for the check that nothing comes near the table."""
    pts = list(arm.skeleton(q, 0.1)[2:])
    if HOLDER:
        import jaw
        pts += list(jaw.stick_ends(np.r_[q, np.radians(JAW_DEG)], STICK))
    else:
        pts.append(tool_tip(q))
    return np.array(pts)


def tool_name():
    if HOLDER:
        return f"holder{HOLDER}-stick{STICK * 100:g}cm-jaw{JAW_DEG:g}"
    return f"tip{TIP * 100:g}cm"


def plane_y():
    """The circle's plane: where the traced point sits sideways at the home pose (the free joints keep it there)."""
    return float(tool_tip(np.zeros(5))[1])


def track(points, q0, home, pull=0.05):
    """The model's path follower for whichever tool is on. Without the holder it is arm.track itself, so plans
    (and the corrections learned for them) stay as they were; with it, the same method moving only the FREE
    joints. Returns (angles (T, 5), miss (T,))."""
    if not HOLDER:
        return arm.track(points, q0, TIP, home=home, pull=pull)
    q = np.array(q0, float)
    home = np.asarray(home, float)

    def jac(q):
        cols = []
        for i in FREE:
            d = np.zeros(5)
            d[i] = 1e-6
            cols.append((tool_tip(q + d) - tool_tip(q - d)) / 2e-6)
        return np.array(cols).T

    out, miss = [], []
    for target in points:
        j = jac(q)
        q[FREE] += (np.eye(len(FREE)) - np.linalg.pinv(j) @ j) @ (pull * (home[FREE] - q[FREE]))
        for _ in range(8):
            err = target - tool_tip(q)
            if np.linalg.norm(err) < 1e-7:
                break
            j = jac(q)
            step = j.T @ np.linalg.solve(j @ j.T + 1e-6 * np.eye(3), err)
            if np.abs(step).max() > 0.2:
                step *= 0.2 / np.abs(step).max()
            q[FREE] += step
        out.append(q.copy())
        miss.append(np.linalg.norm(target - tool_tip(q)))
    return np.array(out), np.array(miss)


def circle_points(centre, size, angle):
    cx, cz = centre
    angle = np.asarray(angle, float)
    return np.stack([cx + size / 2 * np.cos(angle), np.full_like(angle, plane_y()),
                     cz + size / 2 * np.sin(angle)], axis=1)


def best_centre(size):
    """Where in the arm's plane a circle `size` across needs least joint motion for the tool that is on, keeping
    15 degrees inside the model's ranges and everything 8 cm above the table. Cached per size and tool."""
    cache = HERE / "runs" / f"circle-centre-{size * 100:g}cm-{tool_name()}.json"
    if cache.exists():
        return tuple(json.loads(cache.read_text())["centre"])
    print("Finding where to put the circle (once for this size and stick)...")
    home, lim, best = np.zeros(5), np.degrees(arm.A.limits), None
    u = np.linspace(0, 1, 61)
    for cx in np.arange(0.20, 0.70, 0.04):
        for cz in np.arange(0.15, 0.60, 0.04):
            pts = circle_points((cx, cz), size, 2 * np.pi * u)
            q0, m0 = track(np.linspace(tool_tip(home), pts[0], 30), home, home)
            q, miss = track(np.vstack([pts, pts]), q0[-1], q0[-1])
            q, miss = q[len(u):], miss[len(u):]
            if max(miss.max(), m0.max()) > 1e-3:
                continue
            d = np.degrees(q)
            margin = np.minimum(d.min(0) - lim[:, 0], lim[:, 1] - d.max(0))[1:4].min()
            low = min(tool_points(x)[:, 2].min() for x in q)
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
    return t, circle_points(centre or CENTRE, size, angle)


def plan(size, speed, loops):
    """Joint angles (degrees, dicts) for the circle, the pose it starts from, and the checks' numbers."""
    t, pts = tip_path(size, speed, loops)
    home = np.zeros(5)
    lead = np.linspace(tool_tip(home), pts[0], 60)
    q_lead, miss_lead = track(lead, home, home)
    q, miss = track(pts, q_lead[-1], q_lead[-1])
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
    return tool_tip(np.radians([pose[j] for j in JOINTS]))


def send(robot, off, cmd):
    """Send one command (model degrees, by joint) to the arm."""
    robot.send_action({f"{j}.pos": cmd[j] + off[j] for j in JOINTS})


def read_now(robot, off):
    """Where the joints are, model degrees."""
    return ap.read(robot, off)


def off_path(got, size):
    """How far each measured tip point is off the planned figure, mm, signed."""
    cx, cz = CENTRE
    return (np.hypot(got[:, 0] - cx, got[:, 2] - cz) - size / 2) * 1000


CENTRE_AXES = [0, 2]           # the drawn centre is compared in these axes: forward and up


def stream(robot, off, times, targets, sent):
    """Send each command at its time; return the trace (t, target, sent, measured, load). Stops the arm if a joint
    strays too far from its planned angle."""
    trace = []
    t0 = time.time()
    for k, (t, want, cmd) in enumerate(zip(times, targets, sent)):
        send(robot, off, cmd)
        time.sleep(max(0.0, t0 + t - time.time()))
        now = read_now(robot, off)
        load = robot.bus.sync_read("Present_Load", normalize=False)
        trace.append((time.time() - t0, want, cmd, now, {j: int(load[j]) for j in JOINTS}))
        dt = t - times[k - 1] if k else 1 / ap.RATE
        prev = targets[k - 1] if k else want
        for j in JOINTS:
            allowed = ap.TRACK + LAG_S * abs(want[j] - prev[j]) / dt
            if abs(now[j] - want[j]) > allowed:
                try:
                    ap.stop(robot, off, f"{j} is {now[j] - want[j]:+.1f} deg off its planned angle at {t:.2f} s "
                                        f"(allowed {allowed:.1f})")
                except ap.Stopped as e:
                    e.trace = trace             # so a stopped run is kept up to the moment it stopped
                    raise
    return trace


def trace_json(trace):
    return [{"t": round(x[0], 4), "target": {j: round(x[1][j], 2) for j in JOINTS},
             "sent": {j: round(x[2][j], 2) for j in JOINTS},
             "pos": {j: round(x[3][j], 2) for j in JOINTS}, "load": x[4]} for x in trace]


def scores(trace, size, torque=None):
    """torque: each joint's Torque_Limit, to count the time it spent at that limit."""
    times = [x[0] for x in trace]
    want = np.array([tip_of(x[1]) for x in trace])
    got = np.array([tip_of(x[3]) for x in trace])
    err = np.linalg.norm(got - want, axis=1) * 1000
    off_circle = off_path(got, size)
    late = min(range(0, 30), key=lambda k: np.mean(np.linalg.norm(got[k:] - want[:len(want) - k], axis=1)))
    out = {"tip_error_mm": {"rms": round(float(np.sqrt(np.mean(err ** 2))), 2), "max": round(float(err.max()), 2)},
           "tip_error_share_of_circle": round(float(np.sqrt(np.mean(err ** 2)) / (size * 1000)), 4),
           "off_circle_mm": {"rms": round(float(np.sqrt(np.mean(off_circle ** 2))), 2),
                             "max": round(float(np.abs(off_circle).max()), 2)},
           # against the plan's own average point: the path dwells at its start, so that is not the centre
           "drawn_centre_offset_mm": [round(float(v), 1) for v in
                                       (got[:, CENTRE_AXES].mean(0) - want[:, CENTRE_AXES].mean(0)) * 1000],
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
    if torque:
        out["at_limit_ms"] = {j: int(sum(abs(x[4][j]) >= AT_LIMIT * torque[j] for x in trace) * 1000 / ap.RATE)
                              for j in JOINTS if j in torque}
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


def cool_enough(robot):
    """Before a run: wait while any motor is HOT_C or more, until all are COOL_C. False ends the series."""
    waited = 0
    while True:
        temps = {j: int(v) for j, v in robot.bus.sync_read("Present_Temperature", normalize=False).items()}
        hot = max(temps, key=temps.get)
        if temps[hot] >= STOP_C:
            print(f"Stopping the series: {hot} is at {temps[hot]} C.")
            return False
        if temps[hot] < (COOL_C if waited else HOT_C):
            return True
        if waited >= COOL_WAIT_S:
            print(f"Stopping the series: {hot} still at {temps[hot]} C after {waited} s.")
            return False
        if waited % 30 == 0:
            print(f"       resting: {hot} at {temps[hot]} C, waiting for {COOL_C} C")
        time.sleep(5)
        waited += 5


START_LEAD_S = {"gripper": 0.2}  # seconds early each joint's commands start out, before any correction is learned:
                                 # the v2 fork ran 199 ms behind its commands in the 0.2 m/s figure-eight (Dec 27),
                                 # and at 0.6 m/s that put it 11 deg behind and stopped the run before it could learn


def lead_start(poses, rate=ap.RATE):
    """A first correction that sends the joints in START_LEAD_S that many seconds early: each command becomes the
    planned angle that long ahead, held at the end."""
    c = np.zeros((len(poses), len(JOINTS)))
    for j, lead in START_LEAD_S.items():
        if j in JOINTS and HOLDER:
            k, n = JOINTS.index(j), int(round(lead * rate))
            col = np.array([p[j] for p in poses])
            ahead = np.r_[col[n:], np.full(n, col[-1])]
            c[:, k] = ahead - col
    return c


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
    name = tool_name()
    return HERE / "runs" / (f"circle-correction-{size * 100:g}cm-{speed:g}ms-{loops}loops"
                            + ("" if name == "tip10cm" else f"-{name}") + ".json")


def load_correction(path, n, fresh):
    if fresh or not path.exists():
        return np.zeros((n, len(JOINTS))), []
    d = json.loads(path.read_text())
    c = np.array(d["correction"])
    if c.shape != (n, len(JOINTS)) or d.get("centre") != list(CENTRE) or d.get("tip", TIP) != TIP \
            or d.get("tool", tool_name()) != tool_name():
        print("The saved correction is for a different plan: starting from none.")
        return np.zeros((n, len(JOINTS))), []
    return c, d["runs"]


def jaw_zero_file():
    return HERE / "calibration" / "jaw_zero.json"


def load_jaw_zero(holder):
    """The holder's measured zero, or None. Sets JAW_SIGN too, where --jaw-level measured it."""
    global JAW_SIGN
    f = jaw_zero_file()
    d = json.loads(f.read_text()) if f.exists() else {}
    if holder not in d:
        return None
    if "sign" in d[holder]:
        JAW_SIGN = int(d[holder]["sign"])
    elif holder != "v1":                # v1's sign was found by use (Dec 26); every other holder's is measured
        return None
    return float(d[holder]["zero_deg"])


def sign_from(raw_up, raw_level, q, jaw_deg):
    """JAW_SIGN from two readings: the encoder with the stick's tip held up, and with it level. The model's jaw
    angle must turn the stick up the same way the encoder says it went up."""
    if abs(raw_up - raw_level) < 10 * ap.TICKS:
        return None
    model_up = stick_pitch(q, jaw_deg + 1) - stick_pitch(q, jaw_deg)        # degrees up per model degree of jaw
    return int(np.sign(raw_up - raw_level) * np.sign(model_up))


def stick_level_jaw(q):
    """The model's jaw angle (degrees) that puts the stick level for arm joints q (radians)."""
    j = JAW_DEG
    for _ in range(5):
        j -= stick_pitch(q, j)          # the jaw turns the stick in the arm's plane, one for one
    return j


def raw_to_jaw(raw):
    return JAW_SIGN * (raw - ap.HOMING) / ap.TICKS + JAW_ZERO


def gripper_target(cal, jaw_deg):
    """LeRobot's 0-100 gripper value for a jaw angle (model degrees), assuming the model's jaw zero is encoder 2047
    as for the other joints, turning the way JAW_SIGN says. Refuses angles within MARGIN of the calibrated ends."""
    g = cal["gripper"]
    raw = ap.HOMING + JAW_SIGN * (jaw_deg - JAW_ZERO) * ap.TICKS
    lo, hi = g["range_min"] + ap.MARGIN * ap.TICKS, g["range_max"] - ap.MARGIN * ap.TICKS
    if not lo <= raw <= hi:
        raise SystemExit(f"Holding the stick at {jaw_deg:g} deg needs the gripper servo at encoder {raw:.0f}, outside "
                         f"its calibrated {g['range_min']}-{g['range_max']} less the margin. Record the holder's range "
                         f"first (see ribbon/calibration/README.md).")
    return (raw - g["range_min"]) / (g["range_max"] - g["range_min"]) * 100


def holder_gain(robot):
    """With a holder on, give servo 6 HOLDER_P after LeRobot's configure() has set every joint to 16."""
    if HOLDER:
        robot.bus.write("P_Coefficient", "gripper", HOLDER_P)


def move_gripper(robot, target, seconds=2.0):
    """Turn the gripper servo slowly to `target` on LeRobot's 0-100 scale, and leave it holding there."""
    start = robot.get_observation()["gripper.pos"]
    n = int(seconds * ap.RATE)
    for k in range(1, n + 1):
        x = (1 - np.cos(np.pi * k / n)) / 2
        robot.send_action({"gripper.pos": start + (target - start) * x})
        time.sleep(1 / ap.RATE)
    time.sleep(0.5)
    return robot.get_observation()["gripper.pos"]


LIFT_PCT = 30.0                # how far from the middle of the fork's travel, of 100, the stick is lifted before the
                               # arm leaves rest: about 20 deg above in line for v2


def lift_pct():
    """Where on LeRobot's 0-100 scale the fork holds the stick up, clear of the table, while the arm goes from rest
    to home: toward the end of its travel where the model puts the tip higher with the arm at home."""
    import jaw
    lo, hi = jaw.JAW_LIMITS
    up_is_hi = jaw.tip(np.r_[np.zeros(5), hi], STICK)[2] > jaw.tip(np.r_[np.zeros(5), lo], STICK)[2]
    # the model's jaw angle grows with the encoder, and so with the 0-100 scale, when JAW_SIGN is +1
    return 50.0 + LIFT_PCT * (1 if up_is_hi == (JAW_SIGN > 0) else -1)


def lift_stick(robot):
    """Before leaving rest with the v2 fork on: raise the stick, which settle_stick left at the low end of its
    travel. Left there, a 29 cm stick's tip comes down to the table as the arm reaches out to home (seen Dec 30)."""
    if HOLDER and HOLDER != "v1":
        move_gripper(robot, lift_pct(), seconds=2.0)


def settle_stick(robot, off=None):
    """At rest, with a holder on: lower the stick slowly to the end of its travel that gravity takes it to, so it
    does not drop there when the motors go limp. v1: against the fixed jaw, 98 of 100 (seen Dec 26). v2: the end
    where the model puts the stick's tip lower in the pose the arm is in, 2 of 100 from it."""
    if HOLDER == "v1":
        move_gripper(robot, 98.0, seconds=3.0)
    elif HOLDER and off is not None:
        import jaw
        here = ap.read(robot, off)
        q = np.radians([here[j] for j in ap.JOINTS[:5]])
        lo, hi = jaw.JAW_LIMITS
        low_end = lo if jaw.tip(np.r_[q, lo], STICK)[2] < jaw.tip(np.r_[q, hi], STICK)[2] else hi
        # the model's jaw angle grows as the encoder falls when JAW_SIGN is -1, and LeRobot's 0-100 rises with it
        at_top_of_scale = (low_end == lo) == (JAW_SIGN < 0)
        move_gripper(robot, 98.0 if at_top_of_scale else 2.0, seconds=3.0)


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
    arm_pose_sim.show(frames, extra={"circle": pts}, tip=TIP, points=tool_points,
                      jaw=np.radians(JAW_DEG) if HOLDER else None,
                      title=f"circle {size * 100:g} cm, {speed:g} m/s, {loops} loops, {tool_name()}")


def run_series(port, settings, t, poses, correction, history, cfile, lim, numbers, size, runs, to_start, kind, prefix,
               torque=None, cal=None, centre_label="fwd, up", steps=None, follow_mm=None, camera=None):
    """Home, to the start, then `runs` runs, each corrected by the one before, each logged; then rest and go limp.
    to_start(robot, off, moves, first_command, from_home) takes the arm from home (or the end of a run) to the start.

    steps: for a ladder, a list of dicts with keys t, poses, correction, history, cfile, numbers, settings, label,
    run one after the other in one sitting, each `runs` times; the first step that ends early ends the ladder, and
    so does one whose last run strays more than follow_mm (rms) off its figure. Without steps, the arguments make
    the one step. camera: a film.Camera, to film each run under its own name; it never raises.
    Returns, per step run: {"label", "runs", "ended" (why it ended early, or None), "scores"}."""
    if steps is None:
        steps = [{"t": t, "poses": poses, "correction": correction, "history": history, "cfile": cfile,
                  "numbers": numbers, "settings": settings, "label": None}]
    off = ap.offsets(cal)
    limits = {**ap.TORQUE, **(torque or {})}
    robot = ap.open_arm(port, torque=torque)
    record, done, filming = None, [], None
    try:
        start = ap.read(robot, off)
        input("Keep a hand near the arm and the space in front clear. Enter switches torque on and moves to the "
              "circle's start, through home (Ctrl-C cuts torque) ")
        robot.configure()
        holder_gain(robot)
        moves = []
        lift_stick(robot)
        ap.move(robot, off, {j: 0.0 for j in ap.JOINTS}, moves, "home")    # from rest, through the upright pose
        first = steps[0]
        to_start(robot, off, moves, corrected(first["poses"], first["correction"])[0], True)
        total = sum(x["numbers"]["seconds"] for x in steps) * runs
        input(f"\nAt the start. Enter to run {runs} time(s){f' at each of {len(steps)} steps' if len(steps) > 1 else ''}"
              f", {total:.0f} s of running in all, {REST_S:g} s rest between ")
        for k, step in enumerate(steps):
            t, poses, correction, history, cfile = (step[x] for x in ("t", "poses", "correction", "history", "cfile"))
            commands = corrected(poses, correction)
            result = {"label": step["label"], "runs": [], "ended": None, "scores": None}
            done.append(result)
            if k:
                print(f"\nNext: {step['label']}")
                bad = command_problems(t, commands, lim)
                if bad:
                    result["ended"] = "refused: " + "; ".join(bad)
                    print("Not run: " + result["ended"] + ".")
                    break
                to_start(robot, off, moves, commands[0], False)
                time.sleep(REST_S)
            elif step["label"]:
                print(f"\n{step['label']}")
            print(f" run   tip error mm (rms / worst)   off the circle mm   drawn centre mm ({centre_label})   late ms   "
                  "peak load   hottest C")
            for n in range(runs):
                if not cool_enough(robot):
                    result["ended"] = "too hot"
                    break
                run = datetime.datetime.now().strftime(f"{prefix}-%Y%m%d-%H%M%S")
                record = {"run": run, "kind": kind, "settings": step["settings"], "plan": step["numbers"],
                          "correction_from_runs": list(history), "correction_largest_deg":
                              round(float(np.abs(correction).max()), 2)}
                if camera and camera.start(run, t[-1]):
                    filming = True
                started = record["started_monotonic"] = time.monotonic()
                trace = stream(robot, off, list(t), poses, commands)
                s = scores(trace, size, limits)
                temps = {j: int(v) for j, v in robot.bus.sync_read("Present_Temperature", normalize=False).items()}
                record |= {"scores": s, "temperature_after": temps,
                           "trace": [{"t": round(x[0], 4), "target": {j: round(x[1][j], 2) for j in JOINTS},
                                      "sent": {j: round(x[2][j], 2) for j in JOINTS},
                                      "pos": {j: round(x[3][j], 2) for j in JOINTS}, "load": x[4]} for x in trace]}
                (HERE / "runs" / f"{run}.json").write_text(json.dumps(record, indent=1))
                record = None
                result["runs"].append(run)
                result["scores"] = s | {"temperature_after": temps}
                print(f" {len(history) + 1:>3}   {s['tip_error_mm']['rms']:>8.1f} / {s['tip_error_mm']['max']:<8.1f}"
                      f"          {s['off_circle_mm']['rms']:>6.1f}            {s['drawn_centre_offset_mm'][0]:+6.1f}, "
                      f"{s['drawn_centre_offset_mm'][1]:+6.1f}            {s['late_ms']:>4}     "
                      f"{max(s['peak_load'].values()):>5}       {max(temps.values()):>3}")
                if filming:
                    camera.finish(started)
                    filming = None
                history.append(run)
                pinned = {j: ms for j, ms in s["at_limit_ms"].items() if ms}
                if pinned:
                    print("       at its torque limit: " + ", ".join(f"{j} {ms} ms" for j, ms in pinned.items()))
                if pinned and max(pinned.values()) > MAX_AT_LIMIT_MS:
                    worst = max(pinned, key=pinned.get)
                    result["ended"] = f"{worst} spent {pinned[worst]} ms at its torque limit"
                    print(f"Stopping the series: a joint spent over {MAX_AT_LIMIT_MS} ms at its torque limit. Raise "
                          "--torque for it, slow down, or give its work to another joint.")
                    break
                correction = learn(correction, [[x[1][j] for j in JOINTS] for x in trace],
                                   [[x[3][j] for j in JOINTS] for x in trace])
                cfile.write_text(json.dumps({"centre": list(CENTRE), "tip": TIP, "tool": tool_name(), "runs": history,
                                             "correction": np.round(correction, 3).tolist()}))
                commands = corrected(poses, correction)
                bad = command_problems(t, commands, lim)
                if bad:
                    result["ended"] = "the next correction would be refused: " + "; ".join(bad)
                    print("Stopping the series: " + result["ended"] + ".")
                    break
                if n < runs - 1:
                    to_start(robot, off, moves, commands[0], False)
                    time.sleep(REST_S)
            if (not result["ended"] and follow_mm and result["scores"]
                    and result["scores"]["off_circle_mm"]["rms"] > follow_mm):
                result["ended"] = (f"still {result['scores']['off_circle_mm']['rms']:.0f} mm off the figure after "
                                   f"{runs} run(s), over {follow_mm:g}")
                print("Stopping the ladder: " + result["ended"] + ".")
            if result["ended"]:
                break
        input("\nEnter to go to the rest pose and go limp ")
        ap.finish(robot, off, moves, start)
        settle_stick(robot, off)
    except ap.Stopped as e:
        print(f"\nStopped: {e}")
        if record:
            record["stopped"] = str(e)
            record["trace"] = trace_json(getattr(e, "trace", []))
        if done:
            done[-1]["ended"] = f"stopped: {e}"
        input("Support the arm, then Enter to make it go limp ")
    except KeyboardInterrupt:
        print("\nStopped by Ctrl-C: torque cut.")
        if record:
            record["stopped"] = "Ctrl-C"
        if done:
            done[-1]["ended"] = "Ctrl-C"
    finally:
        ap.close_arm(robot)
        if record:                                            # a run that did not finish
            (HERE / "runs" / f"{record['run']}.json").write_text(json.dumps(record, indent=1))
        if camera and filming:                                # its video too, now the arm is safe
            camera.finish(started, stopped=(record or {}).get("stopped", "ended early"))
        if len(steps) == 1:
            print(f"Correction kept in {steps[0]['cfile']}" if steps[0]["cfile"].exists() else "")
    return done


def main():
    global TIP, CENTRE, HOLDER, STICK, JAW_DEG, JAW_ZERO
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("port", nargs="?")
    p.add_argument("--size", type=float, default=8, help="circle diameter, cm (default 8)")
    p.add_argument("--speed", type=float, default=0.10, help="tip speed along the circle, m/s (default 0.10)")
    p.add_argument("--loops", type=int, default=3)
    p.add_argument("--runs", type=int, default=1, help="runs back to back, each corrected by the one before")
    p.add_argument("--fresh", action="store_true", help="ignore the saved correction and start from none")
    p.add_argument("--stick", type=float, default=0,
                   help="cm of stick: past the fingertips, or with --holder its whole length (default none)")
    p.add_argument("--holder", choices=["v1", "v2"], help="a printed stick holder is on in place of the moving jaw: "
                   "v1 the bolted clamp, v2 the fork with hose clamps and collet")
    p.add_argument("--jaw-deg", type=float, default=None,
                   help="with --holder: where the gripper servo holds the stick, model degrees (default: in line "
                        "with the forearm on the holder's drawing, v1 45, v2 0)")
    p.add_argument("--jaw-level", action="store_true",
                   help="with --holder: go to home, let the stick go limp, you set it level by hand, and the jaw's "
                        "zero is measured and saved; no circle")
    p.add_argument("--jaw-check", action="store_true",
                   help="with --holder: go to home, turn the stick to --jaw-deg, and ask whether it lies in line with "
                        "the forearm; no circle")
    p.add_argument("--dry", action="store_true", help="print the plan's numbers; move nothing")
    p.add_argument("--view", action="store_true", help="show the plan on the model in Rerun; move nothing")
    a = p.parse_args()
    size = a.size / 100
    if not 0 <= a.stick <= 70:
        raise SystemExit("Keep --stick 0-70 cm.")
    cal = json.loads((HERE / "calibration" / "ribbon_follower.json").read_text())
    if a.holder:
        import jaw
        jaw.use_holder(a.holder)
        if not a.stick:
            raise SystemExit("With --holder, give the stick's whole length with --stick.")
        if a.jaw_deg is None:
            a.jaw_deg = float(np.degrees(jaw.INLINE))
        lo, hi = np.degrees(jaw.JAW_LIMITS)
        if not lo <= a.jaw_deg <= hi:
            raise SystemExit(f"The {a.holder} holder swings {lo:.0f} to {hi:.0f} deg: --jaw-deg {a.jaw_deg:g} is outside.")
        HOLDER, STICK, JAW_DEG = a.holder, a.stick / 100, a.jaw_deg
        if a.jaw_level:
            if not a.port:
                raise SystemExit("--jaw-level needs the port.")
            return jaw_level(a.port, cal)
        zero = load_jaw_zero(HOLDER)
        if zero is None:
            raise SystemExit(f"The {HOLDER} holder's zero has not been measured: run --jaw-level first.")
        JAW_ZERO = zero
        grip = gripper_target(cal, JAW_DEG)
        if a.jaw_check:
            if not a.port:
                raise SystemExit("--jaw-check needs the port.")
            return jaw_check(a.port, cal, grip)
        CENTRE = best_centre(size)
    elif a.stick:
        TIP = 0.10 + a.stick / 100
        CENTRE = best_centre(size)
    if not (2 <= a.size <= 20 and 0.02 <= a.speed <= 1.0 and 1 <= a.loops <= 20 and 1 <= a.runs <= 20):
        raise SystemExit("Keep --size 2-20 cm, --speed 0.02-1.0 m/s, --loops 1-20, --runs 1-20.")
    t, pts, poses, numbers = plan(size, a.speed, a.loops)
    print(f"Circle {a.size:g} cm across at {a.speed:g} m/s, {a.loops} loops"
          + (f", traced by the tip of a {a.stick:g} cm stick in the {HOLDER} holder held at {JAW_DEG:g} deg" if HOLDER
             else f", traced by a stick reaching {a.stick:g} cm past the fingertips" if a.stick else "")
          + f", centred {CENTRE[0] * 100:.0f} cm in front of the base and {CENTRE[1] * 100:.0f} cm up: {numbers['seconds']} s, "
          f"{numbers['loop_seconds']} s a loop at full speed.")
    print("  peak joint speed, deg/s: " + "  ".join(f"{j} {v}" for j, v in numbers["peak_joint_speed_deg_s"].items()))
    print("  closest to a limit, deg: " + "  ".join(f"{j} {v}" for j, v in numbers["limit_margin_deg"].items()))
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
        raise SystemExit("Not run: " + "; ".join(dict.fromkeys(bad)) + "."
                         + (" Add --fresh to start the correction again." if any("with the correction" in b for b in bad)
                            else ""))
    if a.view:
        view(size, a.speed, a.loops)
        return
    if a.dry:
        return
    if not a.port:
        raise SystemExit("Give the port to run on the arm, or --dry / --view.")

    settings = {"tool": tool_name(), "holder": HOLDER, "jaw_deg": JAW_DEG if HOLDER else None,
                "stick_past_fingertips_m": 0 if HOLDER else a.stick / 100, "stick_length_m": STICK if HOLDER else None,
                "size_m": size, "speed_m_s": a.speed, "loops": a.loops, "centre_m": CENTRE, "tip_m": TIP,
                "ramp_s": RAMP, "rate_hz": ap.RATE, "p": 16, "torque_limit": {**ap.TORQUE, **(HOLDER_TORQUE if HOLDER else {})},
                "learning": {"gain": GAIN, "lead_s": LEAD_S, "smooth_s": SMOOTH_S, "max_deg": MAX_CORRECTION}}

    def to_start(robot, off, moves, first, from_home):
        if from_home and HOLDER:
            got = move_gripper(robot, grip)
            print(f"  stick held at {JAW_DEG:g} deg: gripper {got:.1f} of 100 (asked {grip:.1f})")
        ap.move(robot, off, first, moves, "circle start")

    run_series(a.port, settings, t, poses, correction, history, cfile, lim, numbers, size, a.runs, to_start,
               kind="bare gripper circle" if not HOLDER else "stick circle", prefix="circle",
               torque=HOLDER_TORQUE if HOLDER else None, cal=cal)


def stick_pitch(q, jaw_deg):
    """The holder's stick, degrees above level (forward), for arm joints q (radians) and the jaw angle."""
    import jaw
    butt, end = jaw.stick_ends(np.r_[q, np.radians(jaw_deg)], STICK)
    v = end - butt
    return float(np.degrees(np.arctan2(v[2], np.hypot(v[0], v[1]))))


def jaw_level(port, cal):
    """Measure the jaw's zero: the arm holds at home, the gripper servo goes limp, you turn the stick by hand until
    it is level, and the encoder then says where level is. Saved to calibration/jaw_zero.json for this holder."""
    import select
    off = ap.offsets(cal)
    robot = ap.open_arm(port, torque=HOLDER_TORQUE)
    try:
        start = ap.read(robot, off)
        input("Keep a hand near the arm. Enter switches torque on and moves to home (Ctrl-C cuts torque) ")
        robot.configure()
        holder_gain(robot)
        moves = []
        lift_stick(robot)
        ap.move(robot, off, {j: 0.0 for j in JOINTS}, moves, "home")
        robot.bus.disable_torque("gripper")
        print("\nAt home; the stick is now limp. Two readings, by hand:")
        print("  1. Lift the stick's tip about 30 deg above level (the phone's level app laid along it), hold it, Enter.")
        print("  2. Bring it down to level (0 deg), hold it, Enter.\n")
        sign = None
        while sign is None:                     # the arm stays up at home: never leave this by raising
            raws = []
            for what in ("tip held up about 30 deg", "level"):
                while True:
                    raw = robot.bus.read("Present_Position", "gripper", normalize=False)
                    print(f"\r  {what}: encoder {raw}   ", end="", flush=True)
                    if select.select([sys.stdin], [], [], 0.1)[0]:
                        sys.stdin.readline()
                        break
                raws.append(raw)
                print()
            here = ap.read(robot, off)
            q = np.radians([here[j] for j in JOINTS])
            sign = sign_from(raws[0], raws[1], q, stick_level_jaw(q))
            if sign is None:
                print(f"  Those two are only {abs(raws[0] - raws[1]) / ap.TICKS:.0f} deg apart. Again: tip about "
                      "30 deg up, Enter; then level, Enter.")
        global JAW_SIGN
        JAW_SIGN = sign
        level = stick_level_jaw(q)
        zero = level - JAW_SIGN * (raw - ap.HOMING) / ap.TICKS
        print(f"  Tip up was encoder {raws[0]}, level {raws[1]}: the encoder {'rises' if raws[0] > raws[1] else 'falls'} "
              f"as the tip rises, so JAW_SIGN is {JAW_SIGN:+d}.")
        robot.bus.write("Goal_Position", "gripper", int(raw), normalize=False)   # hold where it is, not a stale goal
        robot.bus.enable_torque("gripper")
        print(f"\n  Level is encoder {raw}. The model's jaw angle for a level stick here is {level:.1f} deg, so the "
              f"zero is {zero:+.1f} deg.")
        f = jaw_zero_file()
        d = json.loads(f.read_text()) if f.exists() else {}
        d[HOLDER] = {"zero_deg": round(zero, 2), "sign": JAW_SIGN, "tip_up_encoder": int(raws[0]), "level_encoder": int(raw), "arm_deg": {j: round(here[j], 2) for j in JOINTS},
                     "measured": datetime.datetime.now().isoformat(timespec="seconds")}
        f.write_text(json.dumps(d, indent=2))
        print(f"  Saved {f}.")
        input("\nEnter to go to the rest pose and go limp ")
        ap.finish(robot, off, moves, start)
        settle_stick(robot, off)
    except ap.Stopped as e:
        print(f"\nStopped: {e}")
        input("Support the arm, then Enter to make it go limp ")
    except KeyboardInterrupt:
        print("\nStopped by Ctrl-C: torque cut, nothing saved.")
    finally:
        ap.close_arm(robot)


def jaw_check(port, cal, grip):
    """Home, then the stick to JAW_DEG: does it lie in line with the forearm, as the holder's drawing says?"""
    off = ap.offsets(cal)
    robot = ap.open_arm(port, torque=HOLDER_TORQUE)
    try:
        start = ap.read(robot, off)
        input("Keep a hand near the arm. Enter switches torque on and moves to home (Ctrl-C cuts torque) ")
        robot.configure()
        holder_gain(robot)
        moves = []
        lift_stick(robot)
        ap.move(robot, off, {j: 0.0 for j in JOINTS}, moves, "home")
        input(f"\nAt home. Enter to turn the stick slowly to {JAW_DEG:g} deg ")
        got = move_gripper(robot, grip)
        here = ap.read(robot, off)
        g = cal["gripper"]
        raw = g["range_min"] + got / 100 * (g["range_max"] - g["range_min"])
        jaw_now = raw_to_jaw(raw)
        pitch = stick_pitch(np.radians([here[j] for j in JOINTS]), jaw_now)
        print(f"  gripper at {got:.1f} of 100 (asked {grip:.1f}): the model's jaw angle {jaw_now:.1f} deg.")
        if abs(got - grip) > 3:
            print(f"  IT ENDED {abs(got - grip):.1f} of 100 OFF ITS GOAL: something holds it (the table, a cable), its "
                  "gain is too low for the stick, or it turns the other way from what the model expects. Answer n below.")
        print("  joints now: " + "  ".join(f"{j} {here[j]:+.1f}" for j in JOINTS))
        print(f"\n  With the arm where it really is, the model says the stick points {abs(pitch):.1f} deg "
              f"{'above' if pitch >= 0 else 'below'} level.")
        print("  Measure the stick against level (a phone's level app laid along it, or by eye from the side), and")
        print("  give Claude both numbers: the difference is the correction.")
        input("\nEnter to go to the rest pose and go limp ")
        ap.finish(robot, off, moves, start)
        settle_stick(robot, off)
    except ap.Stopped as e:
        print(f"\nStopped: {e}")
        input("Support the arm, then Enter to make it go limp ")
    except KeyboardInterrupt:
        print("\nStopped by Ctrl-C: torque cut.")
    finally:
        ap.close_arm(robot)


if __name__ == "__main__":
    main()
