"""Watch the pose check (arm_pose.py) on the model before the real arm does it. Opens Rerun; scrub the timeline.

    .venv/bin/python ribbon/arm_pose_sim.py                                   from the last scanned start pose
    .venv/bin/python ribbon/arm_pose_sim.py --start-raw 1188,1782,1591,1883,1720   encoder values from arm_scan.py

Uses the same plan, speeds and smooth profile as arm_pose.py, at real time; each Enter in the real run is shown as a
one-second pause. Draws the real arm shape from the public model (run ribbon/fetch_arms.py once), and a box around
all the space the arm sweeps, with its size from the base joint, so you can see how much room to clear. The base's
front is +x (red axis), its left +y (green), up +z (blue), measured from the middle of the base where it meets the
table. This is the model only: it shows what the commands should do, not what the arm will do.
"""
import argparse
import pathlib
import subprocess
import sys

import numpy as np
import rerun as rr

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arm  # noqa: E402
import arm_pose as ap  # noqa: E402

PAUSE = 1.0   # seconds standing for each Enter press


def frames(start):
    """(seconds, label, pose) at RATE per second through the whole check, as the real run would go."""
    out, t, here = [], 0.0, dict(start)
    out.append((t, "start", here))
    targets = ap.plan({j: 0.0 for j in ap.JOINTS}) + [("back to start", dict(start))]
    for label, pose in targets:
        t += PAUSE
        out.append((t, label, here))
        for p in ap.profile(here, pose):
            t += 1 / ap.RATE
            out.append((t, label, p))
        here = pose
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--start-raw", default="1188,1782,1591,1883,1720",
                   help="encoder values of pan, lift, elbow, wrist flex, wrist roll (default: the last scan)")
    p.add_argument("--save", help="write the recording to this .rrd file instead of opening the viewer")
    a = p.parse_args()
    raw = [int(x) for x in a.start_raw.split(",")]
    start = {j: (r - ap.HOMING) / ap.TICKS for j, r in zip(ap.JOINTS, raw)}

    rr.init("loopwright_arm_pose_check", spawn=not a.save)
    if a.save:
        rr.save(a.save)
    rr.log("/", rr.ViewCoordinates.RIGHT_HAND_Z_UP, static=True)
    rr.log("axes", rr.Arrows3D(origins=[[0, 0, 0]] * 3, vectors=np.eye(3) * 0.1,
                               colors=[[255, 0, 0], [0, 255, 0], [0, 0, 255]]), static=True)
    joints = None
    from fetch_arms import urdf_path
    model = urdf_path("so101")
    if model.exists():
        from rerun.urdf import UrdfTree
        tree = UrdfTree.from_file_path(model, entity_path_prefix="model")
        tree.log_to_recording()
        by_name = {j.name: j for j in tree.joints()}
        joints = {ours: by_name[theirs] for ours, theirs in zip(ap.JOINTS, arm.A.urdf_joints)}
    else:
        print("Drawing the arm as lines: run ribbon/fetch_arms.py once for the real shape.")
    rr.log("table", rr.Boxes3D(centers=[[0.1, 0, -0.005]], half_sizes=[[0.35, 0.3, 0.005]],
                               colors=[[90, 90, 90]]), static=True)
    home = arm.skeleton(np.zeros(5), 0.1)
    rr.log("home_pose", rr.LineStrips3D([home], colors=[[80, 160, 255, 90]], radii=0.004), static=True)
    path = frames(start)
    swept = np.array([arm.skeleton(np.radians([p[j] for j in ap.JOINTS]), 0.1) for _, _, p in path]).reshape(-1, 3)
    pad = 0.05                                             # the arm's own thickness and the gripper, roughly
    lo, hi = swept.min(axis=0) - pad, swept.max(axis=0) + pad
    lo[2] = 0.0
    rr.log("clear_this_space", rr.Boxes3D(mins=[lo], sizes=[hi - lo], colors=[[255, 80, 80, 60]],
                                          fill_mode="solid"), static=True)
    room = (f"Space the check sweeps (arm plus 5 cm), from the middle of the base: "
            f"{-lo[0] * 100:.0f} cm behind to {hi[0] * 100:.0f} cm in front, {-lo[1] * 100:.0f} cm to its right to "
            f"{hi[1] * 100:.0f} cm to its left, up to {hi[2] * 100:.0f} cm high.")
    print(room)
    if joints:   # our own drawing sits in the model's base frame, as in mounts.py
        for ours in ("table", "axes", "home_pose", "clear_this_space"):
            rr.log(ours, rr.CoordinateFrame(tree.root_link().name), static=True)
    for t, label, pose in path:
        rr.set_time("time", duration=t)
        q = np.radians([pose[j] for j in ap.JOINTS])
        pts = arm.skeleton(q, 0.1)
        if joints:
            for j, name in enumerate(ap.JOINTS):
                rr.log(f"model/joints/{name}", joints[name].compute_transform(float(q[j]), clamp=False))
        else:
            rr.log("arm", rr.LineStrips3D([pts], colors=[[255, 200, 60]], radii=0.008))
        rr.log("step", rr.TextDocument(room + "\n\n" + label + "\n\n" + "\n".join(f"{j}: {pose[j]:+6.1f} deg" for j in ap.JOINTS)))
    print(f"{t:.0f} s in all, not counting the time you take at each Enter.")
    if a.save:
        print(f"Saved {a.save}")


if __name__ == "__main__":
    main()
