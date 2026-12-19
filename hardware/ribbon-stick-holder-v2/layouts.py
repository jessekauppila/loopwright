"""Two rough layouts for the second stick holder, in plain blocks. Jaw frame, millimetres:
the gripper servo's axis is z through the origin. Nothing here is a finished part.

  straight: the fork runs straight past the servo and the stick points straight out of it. Prints on x = BED.
  bent:     the stock bridge stays and the stick leaves at 45 degrees, as in the first holder. Prints on z = -24.
"""
import pathlib

import cadquery as cq

STEP = pathlib.Path(__file__).resolve().parents[2] / "data/so101/step/Moving_Jaw_SO101.step"
NOSE, BAND, ROOM, LIP = 18.0, 9.5, 13.0, 3.0   # nose across; seat for an 8 mm band; room for its screw housing; end lips
GRIP = 2 * ROOM + 2 * LIP
BED = -10.0
WAND = 4.0


def box(x, y, z):
    return cq.Workplane("XY").box(x[1] - x[0], y[1] - y[0], z[1] - z[0], centered=False).translate((x[0], y[0], z[0]))


def nose(flat=True):
    """The round end the bands squeeze, along -y from y = 0: a saddle and a loose cap, each with a V for the wand. Cap towards +x."""
    n = cq.Workplane("XZ").circle(NOSE / 2).extrude(GRIP)
    n = n.union(box((-NOSE / 2, 0), (-GRIP, 0), (-5, 5)))                       # a flat underneath to print on
    for i in (0, 1):                                                           # shallow seats so the bands cannot walk off
        y = -(LIP + ROOM * (i + .5))
        n = n.cut(cq.Workplane("XZ").circle(30).circle(NOSE / 2 - .8).extrude(BAND).translate((0, y + BAND / 2, 0)))
    v = cq.Workplane("XZ").rect(WAND * .95, WAND * .95).extrude(GRIP + 2).rotate((0, 0, 0), (0, 1, 0), 45).translate((0, 1, 0))
    n = n.cut(v)
    gap = .75
    return n.intersect(box((-30, -gap), (-GRIP, 0), (-30, 30))), n.intersect(box((gap, 30), (-GRIP, -.5), (-30, 30)))


def extras(y0):
    """What moves with the holder: the wand, and two clamps with their screw housings on the cap's side."""
    e = cq.Workplane("XZ").circle(WAND / 2).extrude(80).translate((0, y0, 0))
    for i in (0, 1):
        y = y0 - (LIP + ROOM * (i + .5))
        e = e.union(cq.Workplane("XZ").circle(NOSE / 2 + .7).circle(NOSE / 2 - .8).extrude(8).translate((0, y + 4, 0)))
        e = e.union(box((NOSE / 2 - .5, NOSE / 2 + 8), (y - 6, y + 6), (-8, 8)))
    return e


def straight():
    jaw = cq.importers.importStep(str(STEP))
    ears = jaw.intersect(box((-50, 50), (-11, 50), (-50, 50)))
    arms = box((BED, 8), (-31, -10), (18.6, 24)).union(box((BED, 8), (-31, -10), (-24, -18.6)))
    bridge = cq.Workplane("YZ").polyline([(-24, -24), (-24, 24), (-31, 24), (-40, 9), (-40, -9), (-31, -24)]).close().extrude(18).translate((BED, 0, 0))
    saddle, cap = nose()
    y0 = -38
    # The corner nearest the gripper body is cut back, or it hits the servo and body when the stick swings that way.
    corner = cq.Workplane("XY").polyline([(-30, -9.5), (-8.5, -9.5), (-4, -14), (-4, -25), (-10, -33), (-30, -33)]).close().extrude(60).translate((0, 0, -30))
    body = ears.union(arms.union(bridge).cut(corner))
    body = body.cut(box((.75, 30), (-60, y0 + 2), (-9.5, 9.5)))
    return body.union(saddle.translate((0, y0, 0))), cap.translate((0, y0, 0)), extras(y0)


def bent():
    jaw = cq.importers.importStep(str(STEP))
    yoke = jaw.intersect(box((-50, 50), (-27, 50), (-50, 50)))
    turn = lambda s: s.rotate((0, 0, 0), (0, 1, 0), -90).rotate((0, 0, 0), (0, 0, 1), -45)   # cap towards +z, then 45 degrees round
    saddle, cap = nose()
    y0 = -43
    out = box((-9, 9), (y0 - GRIP, y0), (-24, -6)).cut(cq.Workplane("XZ").circle(NOSE / 2 + 3.5).extrude(GRIP - 2 * LIP).translate((0, y0 - LIP, 0)))
    tie = cq.Workplane("XY").polyline([(-10, -16), (9, -16), (9, -27), (-14, -50), (-27, -37), (-12, -22)]).close().extrude(24).translate((0, 0, -24))
    post = box((-3, 3), (y0 - GRIP, y0), (-24, -7.5))
    windows = [box((-12, 12), (y0 - LIP - ROOM * i - ROOM / 2 - BAND / 2, y0 - LIP - ROOM * i - ROOM / 2 + BAND / 2), (-13, -8.2)) for i in (0, 1)]
    for w in windows:
        post = post.cut(w)
    root = box((-9, 9), (y0 - .1, y0 + 9), (-24, 9))
    lower = out.union(post).union(root).rotate((0, 0, 0), (0, 0, 1), -45)
    return yoke.union(tie).union(lower).union(turn(saddle.translate((0, y0, 0)))), turn(cap.translate((0, y0, 0))), turn(extras(y0))


if __name__ == "__main__":
    for name, make in (("straight", straight), ("bent", bent)):
        for part, s in zip(("holder", "cap", "extras"), make()):
            print(name, part, "solids", s.solids().size(), "valid", s.val().isValid(), f"{s.val().Volume() / 1000:.1f} cm3")
            cq.exporters.export(s, f"ref/{name}_{part}.stl", tolerance=.03, angularTolerance=.15)
        h = make()[0]
        h = h.rotate((0, 0, 0), (0, 1, 0), -90) if name == "straight" else h
        cq.exporters.export(h, f"ref/{name}_print.stl", tolerance=.03, angularTolerance=.15)
