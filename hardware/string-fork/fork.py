"""Two-peg string fork: a head that fits the ribbon stick holder's seat or a hand grip, and a plate that pushes the loop off.

    ~/.venvs/cad/bin/python fork.py

The pegs and the push rod are 5/16 in (7.94 mm) hardwood dowel: smoother than a print, and cheap to swap.
Jaw frame of the SO-101, millimetres, as in ribbon-stick-holder-v2/holder.py: the gripper servo's axis is z through the
origin and the tool points along -y. Nothing here has been printed or fitted.
"""
import pathlib
import sys

import cadquery as cq

HERE = pathlib.Path(__file__).resolve().parent

# The seat, copied from ribbon-stick-holder-v2/holder.py. If those change, these must.
AXIS_X, MOUTH_Y, SEAT_END = -1.0, -67.0, -27.5      # the seat's centre line, its mouth, its far end
BORE_R, RING_IN, RING_W, RING_H = 5.1, 6.0, 1.6, 0.5
SHANK_R = 4.9

HALF = 40.0                     # each peg from the middle; string/bench.py's FORK_HALF
REACH = 54.0                    # peg showing in front of the parked plate
HEAD, PLATE = 12.0, 8.0         # thickness along the pegs
TALL = 16.0                     # head and plate, across the string; must be well over a peg's width or the string slips past
ROD_Z = 18.5                    # the push rod, beside the shank
DOWEL = 7.94
TIGHT, SLIDE = 8.1, 8.6         # bores: glued or pressed, and sliding. ASSUMED, try the dowel first
SOCKET = 10.0
GRIP_LONG, GRIP_WIDE, GRIP_DEEP = 100.0, 30.0, 24.0
KEY = 4.0                       # stops the head turning in the hand grip

BACK, FRONT = MOUTH_Y, MOUTH_Y - HEAD


def rod(r, y0, y1, x=AXIS_X, z=0.0):
    """A cylinder along the tool, from y0 out to y1."""
    return cq.Workplane("XZ", origin=(x, y0, z)).circle(r).extrude(y0 - y1)


def bar(y0, y1):
    """The shape the head and the plate share: a bar round both pegs, with a boss for the push rod. y0 is the arm's side."""
    d = y0 - y1
    b = cq.Workplane("XZ", origin=(AXIS_X, y0, 0)).slot2D(2 * HALF + TALL, TALL).extrude(d)
    boss = cq.Workplane("XZ", origin=(AXIS_X, y0, 0)).polyline([(-17, 0), (17, 0), (9, ROD_Z), (-9, ROD_Z)]).close().extrude(d)
    b = b.union(boss).union(rod(8.0, y0, y1, z=ROD_Z))
    return b.faces("<Y or >Y").chamfer(0.6)


def head():
    h = bar(BACK, FRONT)
    shank = rod(SHANK_R, SEAT_END, BACK - 0.5).faces(">Y").chamfer(1)
    ring_y = MOUTH_Y + RING_IN
    groove = rod(SHANK_R + 1, ring_y + RING_W / 2 + 0.2, ring_y - RING_W / 2 - 0.2).cut(rod(SHANK_R - RING_H - 0.2, 0, -200))
    shank = shank.cut(groove)
    # a slot lets the two halves squeeze past the click ring, and lets the hose clamps grip
    shank = shank.cut(cq.Workplane("XY").box(1.2, SEAT_END - BACK - 4, 30, centered=(True, False, True)).translate((AXIS_X, BACK + 4, 0)))
    h = h.union(shank)
    for s in (-1, 1):
        h = h.cut(rod(TIGHT / 2, FRONT + SOCKET, FRONT - 1, x=AXIS_X + s * HALF))
    h = h.cut(rod(SLIDE / 2, BACK + 1, FRONT - 1, z=ROD_Z))
    return h.cut(cq.Workplane("XY").box(KEY + 0.4, 3.0, 6, centered=(True, False, True)).translate((AXIS_X, BACK - 3, -10)))   # the grip's key goes here


def plate():
    p = bar(FRONT, FRONT - PLATE)
    for s in (-1, 1):
        p = p.cut(rod(SLIDE / 2, FRONT + 1, FRONT - PLATE - 1, x=AXIS_X + s * HALF))
    return p.cut(rod(TIGHT / 2, FRONT + 1, FRONT - PLATE + 2, z=ROD_Z))      # blind: the rod pushes on the floor


def knob():
    """A thumb button for the far end of the push rod. Drawn where it sits with the plate parked."""
    y = BACK + REACH + 4
    return rod(9, y + 12, y, z=ROD_Z).edges().chamfer(1).cut(rod(TIGHT / 2, y + 9, y - 1, z=ROD_Z))


def grip():
    g = cq.Workplane("XZ", origin=(AXIS_X, MOUTH_Y + GRIP_LONG, -4)).ellipse(GRIP_DEEP / 2, GRIP_WIDE / 2).extrude(GRIP_LONG)
    g = g.intersect(cq.Workplane("XY").box(80, 300, 40, centered=True).translate((0, 0, -12)))    # flat on the rod's side, so the rod clears
    g = g.faces("<Y or >Y").chamfer(1.2)
    seat = rod(BORE_R, SEAT_END + 1, MOUTH_Y - 1)
    y, w = MOUTH_Y + RING_IN, RING_W / 2
    ring = (cq.Workplane("XY").polyline([(BORE_R - RING_H, y - .4 * w), (BORE_R - RING_H, y + .4 * w), (BORE_R, y + w), (BORE_R + 2, y + w), (BORE_R + 2, y - w), (BORE_R, y - w)])
            .close().revolve(360, (0, 0, 0), (0, 1, 0)).translate((AXIS_X, 0, 0)))
    g = g.cut(seat.cut(ring))
    return g.union(cq.Workplane("XY").box(KEY, 5.0, 5, centered=(True, False, True)).translate((AXIS_X, MOUTH_Y - 2.5, -10)))


def dowels():
    """Two pegs and the push rod, plate parked."""
    return pegs().union(rod(DOWEL / 2, BACK + REACH + 13, FRONT - PLATE + 2, z=ROD_Z))


def pegs():
    one, two = (rod(DOWEL / 2, FRONT + SOCKET, FRONT - PLATE - REACH, x=AXIS_X + s * HALF) for s in (-1, 1))
    return one.union(two)


def save(shape, path, up=None):
    s = shape.val()
    n, ok = shape.solids().size(), s.isValid()
    print(f"{path}: solids {n}, valid {ok}, {s.Volume() / 1000:.1f} cm3")
    if (n != 1 or not ok) and path not in ("ref/dowels.stl", "ref/pegs.stl"):
        sys.exit("STOPPED: not one sound solid")
    if up:                      # stand it up for printing: 'front' puts the far face on the bed, 'back' the arm's side
        shape = shape.rotate((0, 0, 0), (1, 0, 0), 90 if up == "front" else -90)
        shape = shape.translate((0, 0, -shape.val().BoundingBox().zmin))
    cq.exporters.export(shape, str(HERE / path), tolerance=.02, angularTolerance=.1)


if __name__ == "__main__":
    for name, part, up in (("head", head(), "front"), ("plate", plate(), "front"), ("grip", grip(), "back"), ("knob", knob(), "back")):
        save(part, f"ref/{name}.stl")
        save(part, f"stl/{name}.stl", up)
    save(dowels(), "ref/dowels.stl")
    save(pegs(), "ref/pegs.stl")
    print(f"dowel, 5/16 in: two pegs {SOCKET + PLATE + REACH:.0f} mm, one push rod {BACK + REACH + 13 - (FRONT - PLATE + 2):.0f} mm")
