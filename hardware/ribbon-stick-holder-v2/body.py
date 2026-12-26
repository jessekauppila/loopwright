"""The SO-101 follower's gripper body (Wrist_Roll_Follower_SO101) with its fixed jaw cut off and the cut's rim bevelled.

    ~/.venvs/cad/bin/python body.py

The cut is the first holder's (`jaw_cut_z` in ../ribbon-stick-holder/holder.scad): everything above z = CUT in the
body's own frame goes. What is left of the jaw's root is the fork's end stop on that side, so its faces stay flat;
only the rim of the cut is bevelled. The servo pocket, the screw holes, the wrist mount and the camera nut
pockets are the official file's, untouched. Writes stl/gripper-body.stl (as the official file lies, z up) and
ref/body_cut.stl (in the fork's frame, for the checks).
"""
import pathlib
import sys

import cadquery as cq

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from holder import save  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
STEP = HERE.parents[1] / "data/so101/step/Wrist_Roll_Follower_SO101.step"
CUT = 42.0                       # [mm] the body's own z; the same as jaw_cut_z
CHAMFER = 1.5                    # [mm] bevel round the cut's rim, which is the fork's stop face


def cut_body():
    body = cq.importers.importStep(str(STEP)).solids()
    return body.intersect(cq.Workplane().box(300, 300, 100 + CUT, centered=(True, True, False)).translate((0, 0, -100)))


def bevelled(body, r=CHAMFER):
    """Bevel the cut's rim by r: keep the body below CUT - r, and above that only a cap lofted from the body's own
    outline at CUT - r to that outline at CUT drawn in by r. (Rounding the edges with fillets left an invalid solid on
    this file at every size tried, 0.6 to 1.5 mm.)"""
    s = body.solids().vals()[0]
    low = cq.Workplane().add(s).section(CUT - r).faces().val().outerWire()
    top = cq.Workplane().add(s).section(CUT - 1e-3).faces().val().outerWire().offset2D(-r, "arc")[0].translate((0, 0, 1e-3))
    cap = cq.Workplane().add(cq.Solid.makeLoft([low, top], True))
    keep = cq.Workplane().box(300, 300, 100 + CUT - r, centered=(True, True, False)).translate((0, 0, -100)).union(cap)
    out = body.intersect(keep)
    print(f"  cut rim bevelled {r} mm: {(s.Volume() - out.val().Volume()):.0f} mm3 off")
    return out


def to_fork_frame(shape):
    """Body's own frame to the fork's: holder.scad's to_jaw_frame(0) in_roll_frame_body(), worked out."""
    return shape.rotate((0, 0, 0), (1, 0, 0), 90).translate((-20.2, 24.35, 0.118))


if __name__ == "__main__":
    b = bevelled(cut_body())
    save(b, "stl/gripper-body.stl")
    save(to_fork_frame(b), "ref/body_cut.stl")
