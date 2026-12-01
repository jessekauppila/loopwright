"""Compare ways of holding the stick, on paper. No arm needed.

    python ribbon/mounts.py                          print the comparison table
    python ribbon/mounts.py --stick 0.8              the same for an 80 cm stick
    python ribbon/mounts.py --only dome,dome-sideways
    python ribbon/mounts.py --view dome --pattern figure-eight --size 100
    python ribbon/mounts.py --view forward-square --pattern circle --size 20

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

from arm import JOINTS, LIMITS, SERVO_SPEED, skeleton, tip, track
from patterns import PATTERNS

RUNS = pathlib.Path(__file__).resolve().parent.parent / "runs"
FORWARD, SIDE, UP = np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])

# pose: the joint angles that put the tip at the middle of the pattern.
#   Zero is the model's rest pose: upper arm vertical, forearm level, stick
#   pointing forward. The fourth angle (wrist flex) raises the stick.
# tilt: angle between the stick and the wrist-roll axis, degrees.
# plane: the two directions the pattern is drawn in, or "square" for the
#   plane square to the stick (side to side, and across the stick).
MOUNTS = {
    "straight-up": {
        "about": "Whole arm and stick in one line, straight up. Pattern in the arm's own plane, camera at the side",
        "pose": [0.0, 0.0, -1.5708, 0.0, 0.0], "tilt": 0, "plane": (FORWARD, UP)},
    "up-bent": {
        "about": "Stick straight up, forearm level under it. Pattern in the arm's own plane, camera at the side",
        "pose": [0.0, 0.0, 0.0, -1.5708, 0.0], "tilt": 0, "plane": (FORWARD, UP)},
    "up-overhead": {
        "about": "Stick straight up, forearm level under it. Pattern flat above the arm, camera overhead",
        "pose": [0.0, 0.0, 0.0, -1.5708, 0.0], "tilt": 0, "plane": "square"},
    "lean-side": {
        "about": "Stick leaning forward 45 degrees. Pattern in the arm's own plane, camera at the side",
        "pose": [0.0, 0.0, 0.0, -0.7854, 0.0], "tilt": 0, "plane": (FORWARD, UP)},
    "lean-square": {
        "about": "Stick leaning forward 45 degrees. Pattern square to the stick, camera looking down the stick",
        "pose": [0.0, 0.0, 0.0, -0.7854, 0.0], "tilt": 0, "plane": "square"},
    "forward-square": {
        "about": "Stick pointing level at the camera. Pattern square to the stick, camera in front",
        "pose": [0.0, 0.0, 0.0, 0.0, 0.0], "tilt": 0, "plane": "square"},
    "angled-square": {
        "about": "As forward-square, but the stick sits in a socket angled 15 degrees off the wrist",
        "pose": [0.0, 0.0, 0.0, 0.0, 0.0], "tilt": 15, "plane": "square"},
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


def plane_of(mount, stick):
    m = MOUNTS[mount]
    if m["plane"] != "square":
        return m["plane"]
    pts = skeleton(m["pose"], stick, np.radians(m["tilt"]))
    along = (pts[-1] - pts[-2]) / stick
    across = np.cross(along, SIDE)
    across /= np.linalg.norm(across)
    if across @ (UP - FORWARD) < 0:  # prefer up, or back toward the arm when the stick is vertical
        across = -across
    return SIDE, across


def check(mount, pattern, size_cm, stick, per_loop=360):
    """Trace one pattern with one mount. Returns a dict of results."""
    m = MOUNTS[mount]
    if m.get("dome"):
        return check_dome(mount, pattern, size_cm, stick, per_loop * 4)
    tilt = np.radians(m["tilt"])
    pose = np.array(m["pose"], float)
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
    limiting = int(worst.argmax())
    reachable = bool(miss.max() < 0.001)
    in_limits = bool(((q >= LIMITS[:, 0]) & (q <= LIMITS[:, 1])).all())
    return {
        "mount": mount, "pattern": pattern, "size_cm": size_cm, "stick_m": stick,
        "reachable": reachable, "within_joint_limits": in_limits,
        "max_tip_speed_m_s": float(SERVO_SPEED / worst.max()) if reachable and in_limits else None,
        "limiting_joint": JOINTS[limiting],
        "joint_travel_deg": np.degrees(q.max(axis=0) - q.min(axis=0)).round(1).tolist(),
        "ribbon_clearance_cm": clearance(pose, stick, tilt) * 100,
        "loops_per_s": float(SERVO_SPEED / worst.max() / seg.sum()) if reachable and in_limits else None,
        "angles": q, "loop": loop, "turn_per_metre": turn_per_metre, "start_pose": pose,
    }


def check_dome(mount, pattern, size_cm, stick, per_loop=1440):
    """Trace a pattern wrapped over the top of the dome the tip can paint.

    The arm and stick stay in one straight line. The shoulder-lift joint
    swings that line over the top, forward and back; the base joint turns
    the direction of the swing. Size is measured along the dome's surface.
    """
    m = MOUNTS[mount]
    straight = np.array([0.0, 0.0, -1.5708, 0.0, 0.0])
    pan_axis = skeleton(straight, stick)[1][:2]

    def reach(lift):  # how far forward of the base joint's axis the tip is
        return tip(straight + [0, lift, 0, 0, 0], stick)[0] - pan_axis[0]

    lifts = np.linspace(LIMITS[1, 0], LIMITS[1, 1], 2001)
    top = float(np.interp(0.0, [reach(a) for a in lifts], lifts))  # lift that puts the tip above the base
    radius = abs(reach(top + 1e-4) - reach(top - 1e-4)) / 2e-4     # tip's distance from the shoulder axis

    u = (np.arange(per_loop) + 0.5) / per_loop  # half a step off, so no sample sits exactly on top
    flat = PATTERNS[pattern](u, size_cm / 100)
    c, s = np.cos(np.radians(m["turn"])), np.sin(np.radians(m["turn"]))
    flat = flat @ np.array([[c, s], [-s, c]])
    # The swing can pass over the top, so its direction only matters up to a
    # half turn. Doubling the angle before unwrapping keeps it continuous there.
    heading = np.unwrap(2 * np.arctan2(flat[:, 1], flat[:, 0]), period=2 * np.pi) / 2
    heading -= np.pi * np.round(heading.mean() / np.pi)
    along = flat[:, 0] * np.cos(heading) + flat[:, 1] * np.sin(heading)  # signed distance from the top

    q = np.tile(straight, (per_loop, 1))
    q[:, 0] = -heading  # a positive base angle turns the arm toward -y
    q[:, 1] = top + along / radius
    first = int(q[:, 1].argmax())  # start a run at the far end, leaning furthest forward
    q = np.roll(q, -first, axis=0)
    q = np.vstack([q, q[:1]])
    loop = np.array([tip(a, stick) for a in q])

    seg = np.linalg.norm(np.diff(loop, axis=0), axis=1)
    turn_per_metre = np.abs(np.diff(q, axis=0)) / seg[:, None]
    worst = turn_per_metre.max(axis=0)
    closes = bool(np.abs(heading[-1] - heading[0]) < 0.1)  # else the base would have to keep turning
    in_limits = bool(closes and ((q >= LIMITS[:, 0]) & (q <= LIMITS[:, 1])).all())
    v = float(SERVO_SPEED / worst.max()) if in_limits else None
    return {
        "mount": mount, "pattern": pattern, "size_cm": size_cm, "stick_m": stick,
        "reachable": True, "within_joint_limits": in_limits,
        "max_tip_speed_m_s": v, "limiting_joint": JOINTS[int(worst.argmax())],
        "joint_travel_deg": np.degrees(q.max(axis=0) - q.min(axis=0)).round(1).tolist(),
        "ribbon_clearance_cm": clearance(q[0], stick, 0.0) * 100,
        "loops_per_s": v / seg.sum() if v else None,
        "dome_radius_m": float(radius),
        "angles": q, "loop": loop, "turn_per_metre": turn_per_metre, "start_pose": q[0],
    }


def clearance(pose, stick, tilt, ribbon=1.0):
    """Smallest gap between a still, hanging ribbon and the arm (not the stick)."""
    pts = skeleton(pose, stick, tilt)
    top = pts[-1]
    drop = min(ribbon, top[2])  # the ribbon stops at the table
    hang = top - np.linspace(0, drop, 200)[:, None] * UP
    body = np.concatenate([np.linspace(a, b, 40) for a, b in zip(pts[:-2], pts[1:-1])])
    return float(np.linalg.norm(hang[:, None] - body[None], axis=-1).min())


def table(stick, only=None):
    print(f"stick {stick * 100:g} cm, servo limit {np.degrees(SERVO_SPEED):.0f} deg/s (no-load rating)\n")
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


def view(mount, pattern, size, stick):
    import rerun as rr
    import rerun.blueprint as rrb

    r = check(mount, pattern, size, stick)
    v = r["max_tip_speed_m_s"]
    if v is None:
        sys.exit(f"{mount} cannot trace a {size:g} cm {pattern} with a {stick * 100:g} cm stick")
    tilt = np.radians(MOUNTS[mount]["tilt"])
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_id = f"mount-{stamp}-{mount}-{pattern}-{size:g}cm-stick{stick * 100:g}cm"
    RUNS.mkdir(exist_ok=True)
    path = RUNS / f"{run_id}.rrd"

    blueprint = rrb.Blueprint(
        rrb.Horizontal(
            rrb.Spatial3DView(origin="/", contents=["/arm/**", "/tip/**", "/ribbon/**"], name="Arm (metres)"),
            rrb.Vertical(
                rrb.TimeSeriesView(origin="/joint_speed", name="Joint speed at the fastest tip speed (deg/s)"),
                rrb.TimeSeriesView(origin="/joint_angle", name="Joint angle (deg)"),
                rrb.TextDocumentView(origin="/run", name="Run"),
            ),
            column_shares=[3, 2],
        ),
        collapse_panels=True,
    )
    rr.init("loopwright_ribbon_mounts", recording_id=run_id)
    rr.save(path, default_blueprint=blueprint)
    rr.log("/", rr.ViewCoordinates.RIGHT_HAND_Z_UP, static=True)

    shown = {k: r[k] for k in ("mount", "pattern", "size_cm", "stick_m", "limiting_joint", "joint_travel_deg")}
    shown["max_tip_speed_m_s"] = round(v, 2)
    shown["ribbon_clearance_cm"] = round(r["ribbon_clearance_cm"], 1)
    shown["loops_per_s"] = round(r["loops_per_s"], 2)
    doc = [f"# {run_id}", "", MOUNTS[mount]["about"] + ".", "",
           "On paper only: joint geometry from the public SO-101 model, servo speed from the no-load rating.",
           "", "| | |", "| --- | --- |"] + [f"| {k} | {val} |" for k, val in shown.items()]
    rr.log("run/summary", rr.TextDocument("\n".join(doc), media_type="text/markdown"), static=True)
    rr.log("tip/path", rr.LineStrips3D([r["loop"]], colors=[255, 60, 200], radii=0.002), static=True)
    start = skeleton(r["start_pose"], stick, tilt)[-1]
    drop = min(1.0, start[2])
    rr.log("ribbon/hanging_at_start", rr.LineStrips3D([[start, start - drop * UP]], colors=[70, 130, 255], radii=0.002), static=True)
    for i, name in enumerate(JOINTS):
        rr.log(f"joint_speed/{name}", rr.SeriesLines(names=name), static=True)
        rr.log(f"joint_angle/{name}", rr.SeriesLines(names=name), static=True)
    rr.log("joint_speed/servo_limit", rr.SeriesLines(names="servo limit", colors=[255, 255, 255]), static=True)

    seg = np.linalg.norm(np.diff(r["loop"], axis=0), axis=1)
    times = np.concatenate([[0.0], np.cumsum(seg / v)])
    for i, t in enumerate(times):
        rr.set_time("time", duration=float(t))
        pts = skeleton(r["angles"][i], stick, tilt)
        rr.log("arm/body", rr.LineStrips3D([pts[:-1]], colors=[200, 200, 200], radii=0.008))
        rr.log("arm/stick", rr.LineStrips3D([pts[-2:]], colors=[255, 200, 60], radii=0.003))
        rr.log("tip/point", rr.Points3D([pts[-1]], colors=[255, 255, 255], radii=0.01))
        speeds = np.degrees(r["turn_per_metre"][min(i, len(seg) - 1)] * v)
        for j, name in enumerate(JOINTS):
            rr.log(f"joint_speed/{name}", rr.Scalars(float(speeds[j])))
            rr.log(f"joint_angle/{name}", rr.Scalars(float(np.degrees(r["angles"][i][j]))))
        rr.log("joint_speed/servo_limit", rr.Scalars(float(np.degrees(SERVO_SPEED))))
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
    ap.add_argument("--no-view", action="store_true", help="with --view: write the files but do not open the viewer")
    args = ap.parse_args()
    if args.view:
        path = view(args.view, args.pattern, args.size, args.stick)
        if not args.no_view:
            rerun = pathlib.Path(sys.executable).parent / "rerun"
            subprocess.Popen([str(rerun), str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        table(args.stick, args.only.split(",") if args.only else None)


if __name__ == "__main__":
    main()
