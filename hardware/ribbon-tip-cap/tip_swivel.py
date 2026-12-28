"""A ring with an eye that turns freely around the tip of the ribbon stick, so the ribbon can leave the stick in any
direction without wrapping it. The ribbon's own twist is taken by a fishing swivel between the eye and the ribbon.

    ~/.venvs/cad/bin/python tip_swivel.py            for a 4 mm stick
    ~/.venvs/cad/bin/python tip_swivel.py 3.96       5/32 inch

Two ways, both printed flat with no supports:
  bearing-ring   presses onto an MR74ZZ ball bearing (4 x 7 x 2.5 mm), whose bore goes straight on the stick.
                 Lip side down on the bed. Hold the bearing on the stick with glue on the inner race only, or
                 a turn of heat-shrink either side.
  spool + plain-ring + washer   no bearing: the spool glues on the stick, the ring turns on it, the washer glues
                 on the stick above to keep the ring on.
Every fit here is a guess until one is printed.
"""
import pathlib
import sys

import cadquery as cq

HERE = pathlib.Path(__file__).resolve().parent
BRG_OD, BRG_W = 7.0, 2.5      # MR74ZZ
PRESS = -0.05                 # on the bearing's outside diameter: slightly tight
LIP, LIP_ID = 0.6, 5.9        # a lip under the bearing's outer race only (the inner race is about 4.9 across)
WALL = 1.3                    # of the ring, around the bearing or the spool
GLUE = 0.15                   # on the stick's diameter, for glued parts
RUN = 0.3                     # on the spool's diameter, for the plain ring to turn
SLEEVE = 0.8                  # the spool's wall around the stick
FLANGE, FLANGE_OVER = 1.0, 1.2  # the spool's flange and the washer: thickness, and how far they stand out past the sleeve
RING_H = 2.6                  # the plain ring's height
EYE_D, EYE_OUT, TAB_W = 2.2, 2.4, 5.0   # the eye: hole, its centre past the ring's outside, the tab's width


def ring(bore, height, lip=None):
    r = bore / 2 + WALL
    k = cq.Workplane("XY").circle(r).extrude(height)
    tab = (cq.Workplane("XY").center(r + EYE_OUT - (r + EYE_OUT) / 2, 0).rect(r + EYE_OUT, TAB_W).extrude(height)
           .union(cq.Workplane("XY").center(r + EYE_OUT, 0).circle(TAB_W / 2).extrude(height)))
    k = k.union(tab).cut(cq.Workplane("XY").center(r + EYE_OUT, 0).circle(EYE_D / 2).extrude(height))
    if lip:
        k = k.cut(cq.Workplane("XY").circle(lip / 2).extrude(LIP))
        return k.cut(cq.Workplane("XY").workplane(offset=LIP).circle(bore / 2).extrude(height))
    return k.cut(cq.Workplane("XY").circle(bore / 2).extrude(height))


def parts(d):
    sleeve = d + GLUE + 2 * SLEEVE
    spool = (cq.Workplane("XY").circle(sleeve / 2 + FLANGE_OVER).extrude(FLANGE)
             .union(cq.Workplane("XY").circle(sleeve / 2).extrude(FLANGE + RING_H + 0.3))
             .cut(cq.Workplane("XY").circle((d + GLUE) / 2).extrude(20)))
    washer = (cq.Workplane("XY").circle(sleeve / 2 + FLANGE_OVER).extrude(FLANGE)
              .cut(cq.Workplane("XY").circle((d + GLUE) / 2).extrude(FLANGE)))
    return {"bearing-ring": ring(BRG_OD + PRESS, BRG_W + LIP, lip=LIP_ID),
            f"spool-{d:g}mm": spool, f"plain-ring-{d:g}mm": ring(sleeve + RUN, RING_H), f"washer-{d:g}mm": washer}


if __name__ == "__main__":
    for d in [float(x) for x in sys.argv[1:]] or [4.0]:
        for name, k in parts(d).items():
            assert k.val().isValid() and len(k.solids().vals()) == 1, name
            cq.exporters.export(k, str(HERE / "stl" / f"{name}.stl"), tolerance=.02, angularTolerance=.1)
            b = k.val().BoundingBox()
            print(f"{name}: {k.val().Volume() / 1000 * 1.24:.2f} g solid PLA, {b.xlen:.1f} x {b.ylen:.1f} x {b.zlen:.1f} mm")
