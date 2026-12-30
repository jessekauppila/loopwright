"""Circles over the top of the arm, the stick pointing up, with the stick holder's own servo swinging it.

    .venv/bin/python ribbon/arm_dome.py --view                            the plan on the model, with a ribbon, in Rerun
    .venv/bin/python ribbon/arm_dome.py --view --ribbon 0.4 --speed 0.3
    ~/.venvs/lerobot/bin/python ribbon/arm_dome.py --dry                  the plan's numbers and checks, no arm needed
    ~/.venvs/lerobot/bin/python ribbon/arm_dome.py PORT --runs 5          five runs, each corrected by the last
    .venv/bin/python ribbon/arm_dome.py --figure eight --size 100 --view  the big figure-eight, all six servos
    ~/.venvs/lerobot/bin/python ribbon/arm_dome.py PORT --figure eight --ladder 0.3 0.2 1.5 --max-speed 200
                                     faster each step until a guard trips; summary in runs/ladder-*.json

--figure eight is jaw.py's figure-eight over the dome (gait, "sideways"): the base sweeps the whole arm and stick
from side to side, the shoulder lift, elbow and wrist flex fold it in and out, and the holder's servo, turned
sideways by the wrist roll, takes --share of the base's turn. --size is the figure's length, cm. Off the figure
is then the distance to the nearest point of the planned figure, unsigned. Not yet run on the arm.

The arm squats with the stick straight up over the base, the wrist roll turned so the gripper servo (now the holder's
joint) swings the stick sideways while the shoulder lift, elbow and wrist flex move it front to back: the tip goes
round a circle on the dome over the top (jaw.round_path), the base joint still. This is jaw.py's "circle" motion
for the v1 holder, run on the real arm with all six servos; --holder v2 (the default) for the fork.

It reuses arm_circle.py's machinery: the timed stream with its runaway guard, the scores, the run-to-run
correction (now for six joints, the holder's included) and the checks on every command: range (the holder's own
recorded travel for servo 6), MAX_JOINT_SPEED, MAX_CORRECTION. The holder's zero comes from
calibration/jaw_zero.json (arm_circle.py --jaw-level). Off the circle is measured across, round the dome's axis.

The ribbon is only drawn in --view (the physics guess from physics.py; it passes through the arm). On the arm, tie
it on or not; nothing here senses it yet. Hanging still from a tip that points up, a ribbon drapes over the arm.
"""
import argparse
import datetime
import json
import pathlib
import subprocess
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arm  # noqa: E402
import arm_circle as ac  # noqa: E402
import arm_pose as ap  # noqa: E402
import colours as colour  # noqa: E402
import jaw  # noqa: E402

JOINTS6 = ap.JOINTS + ["gripper"]
CAL = json.loads((HERE / "calibration" / "ribbon_follower.json").read_text())
MIN_HEIGHT = 0.08               # metres: every point of arm and stick stays this far above the table
AXIS = (0.0, 0.0, 0.0)          # the dome circle's axis (x, y) and its radius across; set by plan()
FIGURE = "circle"               # "circle" (over the dome) or "eight" (the figure-eight); set by main()
LOOP = np.zeros((1, 3))         # one time round the planned figure, tip points; set by plan()


def setup(stick, holder="v2"):
    """Point arm_circle at the six-joint arm with the given holder (v1 or v2)."""
    jaw.use_holder(holder)
    zero = ac.load_jaw_zero(holder)
    if zero is None:
        raise SystemExit(f"The {holder} holder's zero has not been measured: run arm_circle.py --holder {holder} "
                         f"--stick LENGTH --jaw-level.")
    ac.HOLDER, ac.STICK, ac.JAW_ZERO, ac.JOINTS = holder, stick, zero, JOINTS6
    ac.tip_of, ac.send, ac.read_now, ac.off_path, ac.CENTRE_AXES = tip_of, send, read_now, off_path, [0, 1]


def q6(pose):
    return np.radians([pose[j] for j in JOINTS6])


def tip_of(pose):
    return jaw.tip(q6(pose), ac.STICK)


def jaw_to_pct(deg):
    g = CAL["gripper"]
    raw = ap.HOMING + ac.JAW_SIGN * (deg - ac.JAW_ZERO) * ap.TICKS
    return float(np.clip((raw - g["range_min"]) / (g["range_max"] - g["range_min"]) * 100, 0, 100))


def pct_to_jaw(pct):
    g = CAL["gripper"]
    return ac.raw_to_jaw(g["range_min"] + pct / 100 * (g["range_max"] - g["range_min"]))


def send(robot, off, cmd):
    action = {f"{j}.pos": cmd[j] + off[j] for j in ap.JOINTS}
    action["gripper.pos"] = jaw_to_pct(cmd["gripper"])
    robot.send_action(action)


def read_now(robot, off):
    obs = robot.get_observation()
    out = {j: obs[f"{j}.pos"] - off[j] for j in ap.JOINTS}
    out["gripper"] = pct_to_jaw(obs["gripper.pos"])
    return out


def off_path(got, size):
    if FIGURE == "eight":
        d = np.linalg.norm(got[:, None, :] - LOOP[None, ::4, :], axis=2)
        return d.min(axis=1) * 1000
    cx, cy, r = AXIS
    return (np.hypot(got[:, 0] - cx, got[:, 1] - cy) - r) * 1000


def limits6(off):
    """The real arm's calibrated ranges less ap.MARGIN, model degrees, the holder's servo included."""
    lim = ap.limits(CAL, off)
    g = CAL["gripper"]
    ends = sorted([ac.raw_to_jaw(g["range_min"]), ac.raw_to_jaw(g["range_max"])])
    lim["gripper"] = (ends[0] + ap.MARGIN, ends[1] - ap.MARGIN)
    return lim


def points_of(q):
    """Points along the arm and the stick, for the table check."""
    return np.vstack([arm.skeleton(q[:5], 0.1)[2:], np.array(jaw.stick_ends(q, ac.STICK))])


def plan(size_cm, speed, loops, share=0.5):
    """(times, tip points, poses (dicts, model degrees), numbers) for `loops` times round the figure."""
    global AXIS, LOOP
    q_loop = jaw.motion("circle" if FIGURE == "circle" else "sideways", ac.STICK, size_cm, share=share)
    angles = jaw.paced(q_loop, ac.STICK, speed, loops, ramp=ac.RAMP, fps=ap.RATE)
    t = np.arange(len(angles)) / ap.RATE
    tips = np.array([jaw.tip(q, ac.STICK) for q in angles])
    loop_tips = np.array([jaw.tip(q, ac.STICK) for q in q_loop])
    LOOP = loop_tips
    centre = loop_tips[:, :2].mean(0)
    AXIS = (float(centre[0]), float(centre[1]), float(np.hypot(*(loop_tips[:, :2] - centre).T).mean()))
    deg = np.degrees(angles)
    speeds = np.abs(np.diff(deg, axis=0)) / np.diff(t)[:, None]
    lim = np.degrees(jaw.limits())
    margin = np.minimum(deg.min(0) - lim[:, 0], lim[:, 1] - deg.max(0))
    home = np.r_[np.zeros(5), angles[0][5]]                   # the holder turns to its start at home, then the arm
    lead = home + (angles[0] - home) * np.linspace(0, 1, 60)[:, None]
    lowest = min(points_of(q)[:, 2].min() for q in np.vstack([lead, angles[::5]]))
    poses = [dict(zip(JOINTS6, row)) for row in deg]
    arc = float(np.linalg.norm(np.diff(loop_tips, axis=0), axis=1).sum())
    every = np.vstack([points_of(q) for q in angles[::5]])
    clear = {"front_m": round(float(every[:, 0].max()), 2), "behind_m": round(float(-every[:, 0].min()), 2),
             "left_m": round(float(every[:, 1].max()), 2), "right_m": round(float(-every[:, 1].min()), 2),
             "high_m": round(float(every[:, 2].max()), 2)}
    numbers = {"peak_joint_speed_deg_s": {j: round(float(v), 1) for j, v in zip(JOINTS6, speeds.max(0))},
               "joint_span_deg": {j: round(float(v), 1) for j, v in zip(JOINTS6, np.ptp(deg, axis=0))},
               "limit_margin_deg": {j: round(float(v), 1) for j, v in zip(JOINTS6, margin)},
               "lowest_point_m": round(float(lowest), 3), "tip_height_m": round(float(tips[:, 2].mean()), 3),
               "seconds": round(float(t[-1]), 2), "loop_seconds": round(arc / speed, 2), "loop_m": round(arc, 3),
               "reach_from_base": clear}
    return t, tips, poses, numbers


def problems(numbers):
    out = [f"{j} would come within {m} deg of its model limit"
           for j, m in numbers["limit_margin_deg"].items() if m < ap.MARGIN]
    if numbers["lowest_point_m"] < MIN_HEIGHT:
        out.append(f"the arm or stick would come {numbers['lowest_point_m'] * 100:.0f} cm from the table")
    return out


def parse_torque(text):
    """'500' for every joint, or 'wrist_flex=600,gripper=450'. Returns the overrides, checked."""
    if not text:
        return {}
    if "=" not in text:
        out = {j: int(text) for j in JOINTS6}
    else:
        out = {k.strip(): int(v) for k, v in (x.split("=") for x in text.split(","))}
    for j, v in out.items():
        if j not in JOINTS6:
            raise SystemExit(f"--torque: no joint called {j}; they are {', '.join(JOINTS6)}")
        top = min(ac.TORQUE_CEILING, 500) if j == "gripper" else ac.TORQUE_CEILING  # LeRobot sets its Max_Torque_Limit to 500
        if not 100 <= v <= top:
            raise SystemExit(f"--torque: keep {j} between 100 and {top}")
    return out


def balance(size_cm, speed, stick, shares=(0.0, 0.25, 0.4, 0.5, 0.6, 0.75, 1.0)):
    """For the figure-eight: how hard each share of the base's turn given to the holder works each joint.

    Each joint's use is the larger of its peak speed over MAX_JOINT_SPEED and its torque (the rigid model of
    jaw.py: motor, gears, friction and the ribbon left out, so optimistic) over what the servo has left at that speed.
    Returns rows (share, {joint: use}, worst joint, {joint: "s" speed or "t" torque, whichever is the larger}), and
    the share whose worst joint is least used.
    """
    from dynamics import along_loop

    no_load, stall = jaw.speeds()
    rows = []
    for share in shares:
        try:
            q = jaw.motion("sideways", stick, size_cm, share=share)
        except ValueError:
            continue
        loop = np.array([jaw.tip(a, stick) for a in q])
        qs, dq, ddq = along_loop(q, loop)
        w, a = dq * speed, ddq * speed ** 2
        need = np.abs(jaw.torques(qs, w, a, stick)).max(axis=0)
        have = (stall * np.clip(1 - np.abs(w) / no_load, 1e-6, None)).min(axis=0)
        by_speed, by_torque = np.degrees(np.abs(w)).max(axis=0) / ac.MAX_JOINT_SPEED, need / have
        row = dict(zip(JOINTS6, np.round(np.maximum(by_speed, by_torque), 2)))
        what = dict(zip(JOINTS6, np.where(by_speed >= by_torque, "s", "t")))
        rows.append((share, row, max(row, key=row.get), what))
    best = min(rows, key=lambda r: r[1][r[2]])[0]
    return rows, best


def view(t, poses, size_cm, speed, loops, ribbon):
    angles = np.array([q6(p) for p in poses])
    loop = np.array([jaw.tip(q, ac.STICK) for q in angles])
    run_id = datetime.datetime.now().strftime(f"{FIGURE}-plan-%Y%m%d-%H%M%S-{size_cm:g}cm-{speed:g}ms-ribbon{ribbon * 100:g}cm")
    shown = {"figure": FIGURE, "size_cm": size_cm, "tip_speed_m_s": speed, "loops": loops, "stick_m": ac.STICK, "ribbon_m": ribbon,
             "holder": ac.HOLDER, "jaw_zero_deg": ac.JAW_ZERO}
    about = ("A circle over the top, stick up, base joint still: the holder's servo swings the stick sideways, the "
             "shoulder lift, elbow and wrist flex front to back." if FIGURE == "circle" else
             "The figure-eight over the dome: the base sweeps the arm side to side, the holder's servo, turned "
             "sideways, sharing its turn.") + " This is the plan arm_dome.py would run."
    path, _ = jaw._record(run_id, about, shown, t, angles, ac.STICK, ribbon,
                          [(loop, np.tile(colour.PATH_FREE, (len(loop) - 1, 1)))])
    rerun = pathlib.Path(sys.executable).parent / "rerun"
    subprocess.Popen([str(rerun), "--port", "auto", "--bind", "127.0.0.1", str(path)],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Saved {path}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("port", nargs="?")
    p.add_argument("--figure", choices=["circle", "eight"], default="circle")
    p.add_argument("--size", type=float, help="circle across over the dome (default 20), or the figure-eight's "
                                              "length (default 100), cm")
    p.add_argument("--share", type=float, default=0.5, help="with --figure eight: the holder's share of the base's turn")
    p.add_argument("--speed", type=float, default=0.2, help="tip speed, m/s (default 0.2)")
    p.add_argument("--loops", type=int, default=3)
    p.add_argument("--runs", type=int, default=1)
    p.add_argument("--fresh", action="store_true", help="ignore the saved correction and start from none")
    p.add_argument("--stick", type=float, default=29, help="the stick's whole length, cm (default 29)")
    p.add_argument("--holder", choices=["v1", "v2"], default="v2",
                   help="which stick holder is on servo 6 (default v2, the fork)")
    p.add_argument("--ribbon", type=float, default=0.6, help="with --view: ribbon length drawn, m (default 0.6)")
    p.add_argument("--max-speed", type=float, default=ac.MAX_JOINT_SPEED,
                   help=f"joint speed cap, deg/s (default {ac.MAX_JOINT_SPEED:g}, at most {ac.SPEED_CEILING:g})")
    p.add_argument("--torque", help=f"Torque_Limit, of 1000: '500' for all, or 'wrist_flex=600,gripper=450' "
                                    f"(at most {ac.TORQUE_CEILING}; the gripper 500)")
    p.add_argument("--balance", action="store_true", help="with --figure eight: each joint's use at each --share")
    p.add_argument("--ladder", nargs=3, type=float, metavar=("FROM", "STEP", "TO"),
                   help="speeds in m/s: --runs runs at each, faster each step, until a guard or --follow-mm stops it; "
                        "a summary goes to runs/ladder-*.json")
    p.add_argument("--follow-mm", type=float, default=20.0,
                   help="with --ladder: stop once the last run at a speed is this far off the figure, rms (default 20)")
    p.add_argument("--film", metavar="PI",
                   help="film each run with the camera Pi, as you would ssh to it (jesse@ribboncam), or: pretend. "
                        "Leaves runs/<run>.mp4 and runs/<run>-video.json beside the run")
    p.add_argument("--dry", action="store_true")
    p.add_argument("--view", action="store_true")
    a = p.parse_args()
    if not 30 <= a.max_speed <= ac.SPEED_CEILING:
        raise SystemExit(f"Keep --max-speed 30-{ac.SPEED_CEILING:g} deg/s.")
    ac.MAX_JOINT_SPEED = a.max_speed
    torque = {**ac.HOLDER_TORQUE, **parse_torque(a.torque)}
    global FIGURE
    FIGURE = a.figure
    a.size = a.size or (20 if FIGURE == "circle" else 100)
    top = 40 if FIGURE == "circle" else 150
    if not (5 <= a.size <= top and 0 <= a.share <= 1 and 0.02 <= a.speed <= 1.5 and 1 <= a.loops <= 20 and 1 <= a.runs <= 20
            and 10 <= a.stick <= 70):
        raise SystemExit(f"Keep --size 5-{top} cm, --share 0-1, --speed 0.02-1.5 m/s, --loops 1-20, --runs 1-20, --stick 10-70 cm.")
    setup(a.stick / 100, a.holder)
    if a.balance:
        if FIGURE != "eight":
            raise SystemExit("--balance is for --figure eight.")
        rows, best = balance(a.size, a.speed, a.stick / 100)
        print(f"Figure-eight {a.size:g} cm at {a.speed:g} m/s: each joint's use, 1 = at its limit (speed cap "
              f"{ac.MAX_JOINT_SPEED:g} deg/s, or the model's torque). On paper.")
        print(f"{'share':>6}  " + "".join(f"{j:>14}" for j in JOINTS6) + "   busiest")
        for share, row, worst, what in rows:
            print(f"{share:>6}  " + "".join(f"{row[j]:>13.2f}{what[j]}" for j in JOINTS6) + f"   {worst}")
        print("s: its speed is the limit; t: its torque.")
        print(f"Most even: --share {best:g}")
        return
    t, tips, poses, numbers = plan(a.size, a.speed, a.loops, a.share)
    name = f"Dome circle {a.size:g} cm across" if FIGURE == "circle" else f"Figure-eight {a.size:g} cm long"
    print(f"{name}, stick {a.stick:g} cm, tip about {numbers['tip_height_m'] * 100:.0f} cm "
          f"above the table, at {a.speed:g} m/s, {a.loops} loops: {numbers['seconds']} s, "
          f"{numbers['loop_seconds']} s a loop ({1 / numbers['loop_seconds']:.1f} a second).")
    print("  peak joint speed, deg/s: " + "  ".join(f"{j} {v}" for j, v in numbers["peak_joint_speed_deg_s"].items()))
    print("  travel, deg: " + "  ".join(f"{j} {v}" for j, v in numbers["joint_span_deg"].items()))
    print(f"  lowest point of arm and stick: {numbers['lowest_point_m'] * 100:.0f} cm above the table")
    r = numbers["reach_from_base"]
    print(f"  space it sweeps, from the base: {r['front_m'] * 100:.0f} cm in front, {r['behind_m'] * 100:.0f} behind, "
          f"{r['left_m'] * 100:.0f} to its left, {r['right_m'] * 100:.0f} to its right, {r['high_m'] * 100:.0f} high")
    off = ap.offsets(CAL)
    lim = limits6(off)
    if a.ladder:
        return ladder(a, torque, lim)
    step, bad = make_step(a, a.speed, torque, lim, t, poses, numbers)
    if bad:
        raise SystemExit("Not run: " + "; ".join(dict.fromkeys(bad)) + "."
                         + (" Add --fresh to start the correction again." if any("with the correction" in b for b in bad)
                            else ""))
    if a.view:
        return view(t, poses, a.size, a.speed, a.loops, a.ribbon)
    if a.dry:
        return
    if not a.port:
        raise SystemExit("Give the port to run on the arm, or --dry / --view.")
    series(a, torque, lim, [step])


def make_step(a, speed, torque, lim, t=None, poses=None, numbers=None):
    """One speed's plan, saved correction and settings, ready for ac.run_series; and what would refuse it."""
    if t is None:
        t, _, poses, numbers = plan(a.size, speed, a.loops, a.share)
    bad = problems(numbers) + ac.command_problems(t, poses, lim)
    cfile = HERE / "runs" / f"{'dome' if FIGURE == 'circle' else 'eight'}-correction-{a.size:g}cm-{'' if FIGURE == 'circle' else f'share{a.share:g}-'}{speed:g}ms-{a.loops}loops-holder{a.holder}-stick{a.stick:g}cm.json"
    correction, history = ac.load_correction(cfile, len(poses), a.fresh)
    if history:
        print(f"  {speed:g} m/s: using the correction learned over {len(history)} run(s), largest "
              f"{np.abs(correction).max():.1f} deg")
    else:
        correction = ac.lead_start(poses)
    if np.abs(correction).max() > 0:
        bad += [f"with the correction, {x}" for x in ac.command_problems(t, ac.corrected(poses, correction), lim)]
    settings = {"tool": ac.tool_name(), "holder": ac.HOLDER, "jaw_zero_deg": ac.JAW_ZERO, "stick_length_m": ac.STICK,
                "figure": FIGURE, "size_cm": a.size, "share": a.share if FIGURE == "eight" else None, "speed_m_s": speed, "loops": a.loops, "axis": AXIS,
                "ramp_s": ac.RAMP, "rate_hz": ap.RATE, "p": 16, "torque_limit": {**ap.TORQUE, **torque},
                "max_joint_speed_deg_s": ac.MAX_JOINT_SPEED,
                "learning": {"gain": ac.GAIN, "lead_s": ac.LEAD_S, "smooth_s": ac.SMOOTH_S, "max_deg": ac.MAX_CORRECTION}}
    step = {"t": t, "poses": poses, "correction": correction, "history": history, "cfile": cfile, "numbers": numbers,
            "settings": settings, "label": f"{speed:g} m/s", "speed": speed}
    return step, bad


def to_start(robot, off, moves, first, from_home):
    got = ac.move_gripper(robot, jaw_to_pct(first["gripper"]))
    if from_home:
        print(f"  holder at {pct_to_jaw(got):.1f} deg (asked {first['gripper']:.1f})")
    ap.move(robot, off, {j: first[j] for j in ap.JOINTS}, moves, "dome start")


def series(a, torque, lim, steps, follow_mm=None):
    first = steps[0]
    camera = None
    if getattr(a, "film", None):
        import film
        camera = film.Camera(a.film)
    try:
        return _series(a, torque, lim, steps, follow_mm, camera)
    finally:
        if camera:
            camera.close()


def _series(a, torque, lim, steps, follow_mm, camera):
    first = steps[0]
    return ac.run_series(a.port, first["settings"], first["t"], first["poses"], first["correction"], first["history"],
                         first["cfile"], lim, first["numbers"], a.size / 100, a.runs, to_start,
                         kind="dome circle" if FIGURE == "circle" else "figure-eight",
                         prefix="dome" if FIGURE == "circle" else "eight", torque=torque, cal=CAL,
                         centre_label="fwd, side", steps=steps if len(steps) > 1 or follow_mm else None,
                         follow_mm=follow_mm, camera=camera)


def ladder(a, torque, lim):
    """Faster and faster, in one sitting, until something gives; then a summary of where it gave, and why."""
    lo, step, hi = a.ladder
    if not (0.02 <= lo <= hi <= 1.5 and step > 0 and (hi - lo) / step <= 20):
        raise SystemExit("Keep --ladder between 0.02 and 1.5 m/s, and at most 20 steps.")
    speeds = [round(lo + k * step, 3) for k in range(int(round((hi - lo) / step)) + 1)]
    steps, paper = [], None
    for v in speeds:
        st, bad = make_step(a, v, torque, lim)
        if bad:
            paper = f"{v:g} m/s refused on paper: " + "; ".join(dict.fromkeys(bad))
            break
        steps.append(st)
    print(f"Ladder: {', '.join(x['label'] for x in steps)}; {a.runs} run(s) at each, until a guard or "
          f"{a.follow_mm:g} mm off the figure stops it.")
    if paper:
        print(f"  the ladder ends there at most: {paper}.")
    if not steps:
        raise SystemExit("Nothing to run.")
    if a.dry or not a.port:
        if not a.dry:
            print("Give the port to run it on the arm.")
        return None
    done = series(a, torque, lim, steps, follow_mm=a.follow_mm)
    ended = next((d for d in done if d["ended"]), None)
    clean = [d for d in done if not d["ended"] and d["runs"]]
    summary = {"ladder": datetime.datetime.now().strftime("ladder-%Y%m%d-%H%M%S"),
               "figure": FIGURE, "size_cm": a.size, "share": a.share, "stick_cm": a.stick, "runs_per_step": a.runs,
               "max_joint_speed_deg_s": ac.MAX_JOINT_SPEED, "torque_limit": {**ap.TORQUE, **torque},
               "follow_mm": a.follow_mm, "speeds_planned": [x["speed"] for x in steps], "paper_limit": paper,
               "fastest_clean_m_s": max((x["speed"] for x, d in zip(steps, done) if d in clean), default=None),
               "ended_at": ended and ended["label"], "why": ended["ended"] if ended else
               ("every step ran" + (f"; {paper}" if paper else "")),
               "steps": [{"speed_m_s": x["speed"], "runs": d["runs"], "ended": d["ended"],
                          "off_figure_mm": d["scores"] and d["scores"]["off_circle_mm"],
                          "peak_load": d["scores"] and d["scores"]["peak_load"],
                          "at_limit_ms": d["scores"] and d["scores"]["at_limit_ms"],
                          "temperature_after": d["scores"] and d["scores"]["temperature_after"]}
                         for x, d in zip(steps, done)]}
    out = HERE / "runs" / f"{summary['ladder']}.json"
    out.write_text(json.dumps(summary, indent=1))
    print(f"\nLadder: fastest clean {summary['fastest_clean_m_s']} m/s; ended at {summary['ended_at']}: "
          f"{summary['why']}.\nSummary: {out}")
    return summary

if __name__ == "__main__":
    main()
