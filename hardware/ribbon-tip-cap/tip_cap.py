"""A cap with an eye for the tip of the ribbon stick: glue it on, and a split ring and swivel go through the eye.

    ~/.venvs/cad/bin/python tip_cap.py            for a 4 mm stick
    ~/.venvs/cad/bin/python tip_cap.py 3.96 5     other sticks (5/32 inch is 3.96)

Prints standing, open end on the bed, no supports. The bore is the stick plus FIT, for glue.
"""
import pathlib
import sys

import cadquery as cq

HERE = pathlib.Path(__file__).resolve().parent
FIT = 0.15            # added to the stick's diameter for the bore: a guess until one is printed
WALL = 1.2            # around the stick
DEPTH = 12.0          # of stick inside the cap
ROOF = 1.6            # solid above the stick's end
TAB_T, TAB_H = 2.4, 6.0   # the eye's tab: thickness, and height above the roof
EYE_D = 2.2           # the eye, for a small split ring


def cap(d):
    r = d / 2 + FIT / 2 + WALL
    body = cq.Workplane("XY").circle(r).extrude(DEPTH + ROOF)
    body = body.faces("<Z").chamfer(0.4)                                   # the edge on the bed
    body = body.cut(cq.Workplane("XY").circle(d / 2 + FIT / 2).extrude(DEPTH))
    # the tab: as wide as the cap, rounded over the top, loft-free so it stays a clean solid
    tab = (cq.Workplane("XZ").moveTo(-r, DEPTH + ROOF - .01).lineTo(-r, DEPTH + ROOF + TAB_H - r)
           .threePointArc((0, DEPTH + ROOF + TAB_H), (r, DEPTH + ROOF + TAB_H - r))
           .lineTo(r, DEPTH + ROOF - .01).close().extrude(TAB_T / 2, both=True))
    eye = (cq.Workplane("XZ").center(0, DEPTH + ROOF + TAB_H - r).circle(EYE_D / 2).extrude(TAB_T, both=True))
    return body.union(tab).cut(eye)


if __name__ == "__main__":
    for d in [float(x) for x in sys.argv[1:]] or [4.0]:
        k = cap(d)
        assert k.val().isValid() and len(k.solids().vals()) == 1
        out = HERE / "stl" / f"tip-cap-{d:g}mm.stl"
        cq.exporters.export(k, str(out), tolerance=.02, angularTolerance=.1)
        print(f"{out.name}: {k.val().Volume() / 1000 * 1.24:.2f} g solid PLA, {2 * (d / 2 + FIT / 2 + WALL):.2f} mm across, "
              f"{DEPTH + ROOF + TAB_H:.1f} mm long, eye {EYE_D} mm with {min(TAB_H - (d/2+FIT/2+WALL) - EYE_D/2 + (d/2+FIT/2+WALL) - EYE_D/2, (d/2+FIT/2+WALL) - EYE_D/2):.1f} mm around it")
