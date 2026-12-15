"""Does the stick, its clamp or the arm run into anything during a motion?

A first, coarse check. On paper, SO-101 only.

    python ribbon/collide.py                 the jaw motions from jaw.py, arm on a table
    python ribbon/collide.py --hung          the same with the arm hung from above

It loads the public SO-101 model into MuJoCo, adds the stick, the holder's
clamp block and the surface the base is bolted to, and steps through a motion
looking for anything closer than a margin.

What it does and does not cover:
- MuJoCo treats each printed part as its convex hull (the shape a stretched
  skin would take), so it sees parts as fatter than they are. A "hit" here
  means "look closer", and a clear result can be believed.
- Parts next to each other in the chain are skipped, because their hulls
  always overlap. Whether the holder clears the gripper body and its servo is
  checked in the CAD instead (hardware/ribbon-stick-holder/holder.scad).
- The ribbon is not included, nor the table's edge, cables or the camera.
"""
import argparse

import mujoco
import numpy as np

import arm
import jaw
from fetch_arms import urdf_path

CHAIN = ["base_link", "shoulder_link", "upper_arm_link", "lower_arm_link", "wrist_link", "gripper_link",
         "moving_jaw_so101_v1_link"]
PLAIN = {"base_link": "base", "shoulder_link": "shoulder", "upper_arm_link": "upper arm", "lower_arm_link": "forearm",
         "wrist_link": "wrist", "gripper_link": "gripper body", "moving_jaw_so101_v1_link": "holder yoke",
         "world": "mounting surface"}
# The clamp block of the holder, in the jaw's frame along the stick: from 32 to
# 83 mm out from the jaw's axis, 18 mm wide, and tall enough to cover the rib under it (see holder.scad).
CLAMP_FROM, CLAMP_TO, CLAMP_HALF = 0.032, 0.076, (0.009, 0.014)
STICK_RADIUS = 0.003


def build(stick):
    """The arm with the stick and clamp on the jaw, and the mounting surface."""
    path = urdf_path("so101")
    if not path.exists():
        raise SystemExit("run ribbon/fetch_arms.py so101 first: this check needs the arm's part shapes")
    spec = mujoco.MjSpec.from_file(str(path))
    holder = spec.body("moving_jaw_so101_v1_link")
    along = jaw.stick_dir()
    across = np.cross(jaw.JAW_AXIS, along)
    offset = jaw.STICK_PLANE * jaw.JAW_AXIS
    start, end = jaw.STICK_BUTT * along + offset, (jaw.STICK_BUTT + stick) * along + offset
    holder.add_geom(name="stick", type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[*start, *end], size=[STICK_RADIUS, 0, 0])
    quat = np.zeros(4)
    mujoco.mju_mat2Quat(quat, np.column_stack([along, across, jaw.JAW_AXIS]).flatten())
    holder.add_geom(name="clamp", type=mujoco.mjtGeom.mjGEOM_BOX, pos=(CLAMP_FROM + CLAMP_TO) / 2 * along + offset,
                    quat=quat, size=[(CLAMP_TO - CLAMP_FROM) / 2, *CLAMP_HALF])
    spec.worldbody.add_geom(name="surface", type=mujoco.mjtGeom.mjGEOM_PLANE, size=[2, 2, 0.01])
    model = spec.compile()
    return model, mujoco.MjData(model)


def _name(model, geom):
    own = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, geom)
    if own in ("stick", "clamp"):
        return own
    body = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, model.geom_bodyid[geom])
    return PLAIN.get(body, body)


def _apart(model, a, b):
    """How many joints lie between two geoms' bodies; the surface counts as joined to the base."""
    def place(g):
        body = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, model.geom_bodyid[g])
        return 0 if body == "world" else CHAIN.index(body)
    return abs(place(a) - place(b))


def check(angles, stick, margin=0.03):
    """Nearest approach of every pair of parts over a motion.

    angles: (T, 6) joint angles in jaw.py's order. margin: pairs further apart
    than this (metres) are not reported.
    Returns {(part, part): (gap in metres, row where it happens)}, nearest first.
    A negative gap means the two shapes overlap.
    """
    model, data = build(stick)
    model.geom_margin[:] = margin / 2  # MuJoCo adds the two parts' margins together
    joints = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n) for n in arm.A.urdf_joints + ["gripper"]]
    address = [model.jnt_qposadr[j] for j in joints]
    nearest = {}
    for row, q in enumerate(angles):
        data.qpos[address] = q
        mujoco.mj_forward(model, data)
        for c in data.contact[:data.ncon]:
            a, b = int(c.geom1), int(c.geom2)
            ours = {_name(model, a), _name(model, b)} & {"stick", "clamp"}
            # Skip neighbours, whose hulls always overlap. The stick and clamp are
            # tested against everything but the gripper body they are mounted on.
            if _apart(model, a, b) < (2 if ours else 3):
                continue
            pair = tuple(sorted((_name(model, a), _name(model, b))))
            if pair not in nearest or c.dist < nearest[pair][0]:
                nearest[pair] = (float(c.dist), row)
    return dict(sorted(nearest.items(), key=lambda kv: kv[1][0]))


def show(label, angles, stick):
    found = check(angles, stick)
    if not found:
        print(f"{label:<46} nothing within 3 cm")
        return found
    first = True
    for (a, b), (gap, row) in found.items():
        verdict = "OVERLAP" if gap < 0 else "close"
        print(f"{label if first else '':<46} {a + ' / ' + b:<32}{gap * 100:>7.1f} cm  {verdict:<8} {100 * row / len(angles):>4.0f}% round")
        first = False
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--stick", type=float, default=0.6, help="stick length, m (default 0.6)")
    ap.add_argument("--hung", action="store_true", help="hang the arm from above")
    args = ap.parse_args()
    arm.use("so101", hung=args.hung)
    where = "hung from above" if args.hung else "on a table"
    print(f"SO-101 {where}, stick {args.stick * 100:g} cm. Parts are tested as convex hulls, so an OVERLAP means look closer.")
    print("Gap: nearest the two parts come during the motion; negative means the hulls overlap.\n")
    print(f"{'motion':<46} {'parts':<32}{'gap':>10}")
    stick = args.stick
    show("figure-eight 150 cm, jaw held still", jaw.motion("locked", stick, 150, per_loop=360), stick)
    show("figure-eight 150 cm, jaw sideways", jaw.motion("sideways", stick, 150, per_loop=360), stick)
    show("figure-eight 150 cm, sideways, shoulder too", jaw.motion("sideways", stick, 150, per_loop=360, lean=1), stick)
    show("figure-eight 60 cm, jaw sideways", jaw.motion("sideways", stick, 60, share=0.75, per_loop=360), stick)
    for size in (20, 40, 60):
        pts, q0 = jaw.round_path(stick, size, per_loop=240)
        q, _ = jaw.follow(pts, q0, stick)
        show(f"circle {size} cm over the top", q, stick)


if __name__ == "__main__":
    main()
