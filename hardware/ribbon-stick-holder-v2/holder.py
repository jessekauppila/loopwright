"""Ribbon stick holder, second version: a fork with a slit nose, two hose clamps that stay on it, and a
pointed collet that clicks in from the front.

    ~/.venvs/cad/bin/python holder.py            fork, and a collet for the 4 mm wand
    ~/.venvs/cad/bin/python holder.py 3 5 6      collets for other sticks as well

Jaw frame, millimetres: the gripper servo's axis is z through the origin, the stick points along -y,
the gripper body is on the -x side. The fork prints lying on x = BED. Not printed or fitted yet.
"""
import collections
import math
import pathlib
import sys

import cadquery as cq
from OCP.BRepTools import BRepTools

HERE = pathlib.Path(__file__).resolve().parent
STEP = HERE.parents[1] / "data/so101/step/Moving_Jaw_SO101.step"

STOP = 45.0                    # [deg] swing each way at which the fork meets the gripper body
UNDERSIDE = 13.6               # the body's flat underside, below the servo's axis: the stop on its side
SIDE = 8.6                     # the body's side face, across from the axis: the stop the other way
BED = -10.0
FOOT_R = 10.0                  # the horn disc's radius; its foot is drawn tangent to it
STICK_X = -1.0                 # the stick's axis; 1 mm off centre so that nose and ears share one flat side
NOSE_R, SEAT = 9.0, 0.8        # what the clamps squeeze, and how deep their seats are
BAND, ROOM = 9.5, 13.0         # seat for an 8 mm band, and the length its screw housing takes. ASSUMED, measure the clamp
COLLAR_END, LIP = 3.0, 3.0     # the collar was 5 when it held the pin
GRIP = COLLAR_END + 2 * ROOM + LIP
NOSE_Y = -33.0                 # where the nose starts
SLIT, RELIEF = 3.0, 1.5        # the slit along the nose's top, and the cut across it that frees the nose from the fork
BORE_R = 5.1                   # the collet's seat. Same size, depth and click ring as the first holder, so its sleeves fit
POCKET = 7.2                   # how far the seat runs on into the solid fork: 39.2 from the mouth, the first holder's
RING_IN, RING_W, RING_H = 6.0, 1.6, 0.5   # the click ring: how far in from the mouth, how wide, how high
COLLET_R, LIP_R, LIP_W = 4.9, 6.5, 1.5
SLOT, SLOT_PAST = 1.2, 12.0    # the collet's slot, and how far past the mouth it runs
POINT, TIP_R = 30.0, 3.5       # how far the collet reaches past the nose, and its radius there
MOUTH_Y = NOSE_Y - GRIP
PIN_D = 1.95                   # the shear pin's hole: 1.75 mm printer filament, through nose, collet and stick, along z
PIN_Y = MOUTH_Y + 35.2         # the standard (docs/decisions.md, Dec 27): 35.2 from the mouth, 4 from the stick's butt, as the
                               # first holder and the spinner hubs, so one drilled stick and one sleeve fit them all. It is
                               # in the solid fork now, 3.2 behind the nose's start, not in the collar


def box(x, y, z):
    return cq.Workplane("XY").box(x[1] - x[0], y[1] - y[0], z[1] - z[0], centered=False).translate((x[0], y[0], z[0]))


def slab(points, z0, z1):
    return cq.Workplane("XY").polyline(points).close().extrude(z1 - z0).translate((0, 0, z0))


def rod(r, y0, length, r2=None):
    """Along the stick, from y0 outwards."""
    w = cq.Workplane("XZ", origin=(STICK_X, y0, 0)).circle(r)
    return w.extrude(length) if r2 is None else w.workplane(offset=length).circle(r2).loft()


def seat_y(i):
    return NOSE_Y - COLLAR_END - ROOM * (i + .5)


def nose():
    """Round towards the cap, eight-sided underneath so that it prints on a flat."""
    r, a = NOSE_R, NOSE_R * math.tan(math.pi / 8)
    n = cq.Workplane("XZ", origin=(STICK_X, NOSE_Y, 0)).circle(r).extrude(GRIP).intersect(box((STICK_X, 40), (-200, 0), (-40, 40)))
    n = n.union(cq.Workplane("XZ", origin=(STICK_X, NOSE_Y, 0)).polyline([(0, -r), (-a, -r), (-r, -a), (-r, a), (-a, r), (0, r)]).close().extrude(GRIP))
    for i in (0, 1):
        ring = cq.Workplane("XZ", origin=(STICK_X, seat_y(i) + BAND / 2, 0)).circle(30).circle(r - SEAT).extrude(BAND)
        n = n.cut(ring)
    return n


def closed(shape):
    """Whether the shape's triangle mesh has every edge shared by exactly two triangles."""
    BRepTools.Clean_s(shape.val().wrapped)
    points, triangles = shape.val().tessellate(.02, .1)
    name = {}
    i = [name.setdefault((round(v.x, 4), round(v.y, 4), round(v.z, 4)), len(name)) for v in points]
    n = collections.Counter(frozenset(e) for a, b, c in triangles for e in ((i[a], i[b]), (i[b], i[c]), (i[c], i[a])) if e[0] != e[1])
    return all(k == 2 for k in n.values())


class Near(cq.Selector):
    """Edges whose middle is within `far` of a point. None in the point means any value."""

    def __init__(self, x=None, y=None, z=None, far=.6):
        self.at, self.far = (x, y, z), far

    def filter(self, edges):
        return [e for e in edges if all(w is None or abs(c - w) < self.far for c, w in zip(e.Center().toTuple(), self.at))]


def rounded(shape, where, sizes, what):
    """Round the edges `where` picks out, at the largest size that leaves a sound, closed solid."""
    for size in sizes:
        try:
            new = shape.edges(where).fillet(size)
        except Exception:
            continue
        if new.val().isValid() and new.solids().size() == shape.solids().size() and closed(new):
            print(f"  {what}: rounded at {size} mm")
            return new
    print(f"  {what}: LEFT SHARP")
    return shape


def fork():
    jaw = cq.importers.importStep(str(STEP))
    ears = jaw.intersect(box((-10, 10), (-11.5, 50), (-50, 50)))
    ears = ears.cut(slab([(-12, -1.5), (-10, -2.6), (-5.5, -12), (-12, -12)], -30, 30))   # corners that would catch before the stop does
    # a foot under each horn disc, so that it stands on a flat instead of a point: 45 degree flats tangent to the disc,
    # clear of the servo's hub, and on the lower ear clear of the gripper body's corners
    c = FOOT_R / math.sqrt(2)
    hub = cq.Workplane("XY").circle(11.5).extrude(41.2).translate((0, 0, -20.6))
    for z0, z1 in ((-24, -18.8), (18.8, 24)):
        foot = slab([(0, 0), (-c, -c), (BED, -(2 * c + BED)), (BED, 2 * c + BED), (-c, c)], z0, z1).cut(hub)
        if z0 < 0:
            foot = foot.cut(box((BED - 1, BED + 1), (3.3, 10), (z0 - 1, z1 + 1)))
            foot = foot.cut(box((BED - 1, BED + 1), (-10, -2.9), (z0 - 1, z1 + 1)))
        ears = ears.union(foot)
    r2 = math.sqrt(2)
    k = UNDERSIDE * r2                        # the stop face is the line x - y = k, at STOP = 45 degrees
    side = [(9.5, -11), (9.5, -22), (STICK_X + NOSE_R, NOSE_Y), (BED, NOSE_Y), (BED, BED - k), (-3, -3 - k), (-3.5, -15), (-5, -11)]
    body = slab(side, -24, 24)
    body = rounded(body, Near(9.5, -22, 0), (8, 5), "top of the bridge, towards the nose")
    body = rounded(body, Near(-3, -3 - k, 0), (3, 2), "hollow of the neck")
    # the plan: from the ears, in a curve, down to the nose; and the hollow the servo sits in
    plan = (cq.Workplane("YZ").moveTo(-7, -24).lineTo(-16, -24).spline([(-25, -18.5), (NOSE_Y, -NOSE_R)], tangents=[(-1, 0), (-1, .35)], includeCurrent=True)
            .lineTo(NOSE_Y, NOSE_R).spline([(-25, 18.5), (-16, 24)], tangents=[(1, .35), (1, 0)], includeCurrent=True).lineTo(-7, 24).close().extrude(80).translate((-40, 0, 0)))
    body = body.intersect(plan)
    for z, side_name in ((24, 'upper'), (-24, 'lower')):
        body = rounded(body, Near(9.5, None, z, .3), (2.5, 2, 1.5, 1), f'outer rim, {side_name}')
    hollow = cq.Workplane("YZ").moveTo(5, -18.6).lineTo(-17.5, -18.6).lineTo(-20.8, -15.5).threePointArc((-22.5, 0), (-20.8, 15.5)).lineTo(-17.5, 18.6).lineTo(5, 18.6).close().extrude(80).translate((-40, 0, 0))
    for y, z in ((-17.5, 18.6), (-17.5, -18.6), (-20.8, 15.5), (-20.8, -15.5)):
        hollow = rounded(hollow, Near(0, y, z), (4, 2, 1), 'inside corner of the fork')
    body = body.cut(hollow)
    # the other stop: a horn on each ear that meets the body's side face
    m = SIDE * r2
    horn = [(5, -13), (9.5, -15), (21.5, 2.5), (21.5, 21.5 - m), (14.2, 14.2 - m), (12.2, 3), (7, 7), (7, -8)]
    horns = slab(horn, -24, -18.8).union(slab(horn, 18.8, 24)).edges("|Z").edges(">X").fillet(1.5)
    for z in (24, -24):
        horns = rounded(horns, Near((9.5 + 21.5) / 2, (-15 + 2.5) / 2, z), (1.5, 1), "stop horn's outer rim")
    horns = horns.cut(cq.Workplane("XY").circle(11.5).extrude(41.2).translate((0, 0, -20.6)))      # clear of the servo's hub
    body = body.union(horns)
    out = ears.union(body).union(nose())
    # the collet's seat, with a peaked roof so it prints without support inside, and the click ring left standing in it
    top = BORE_R * math.sqrt(2)
    roof = (cq.Workplane("XZ", origin=(STICK_X, NOSE_Y + POCKET, 0)).polyline([(BORE_R / math.sqrt(2), -BORE_R / math.sqrt(2)), (top, 0), (BORE_R / math.sqrt(2), BORE_R / math.sqrt(2))])
            .close().extrude(GRIP + POCKET + 1))
    seat = rod(BORE_R, NOSE_Y + POCKET, GRIP + POCKET + 1).union(roof)
    y, w = MOUTH_Y + RING_IN, RING_W / 2               # sloped sides, so it rides up and drops in
    ring = (cq.Workplane("XY").polyline([(BORE_R - RING_H, y - .4 * w), (BORE_R - RING_H, y + .4 * w), (BORE_R, y + w), (BORE_R + 4, y + w), (BORE_R + 4, y - w), (BORE_R, y - w)])
            .close().revolve(360, (0, 0, 0), (0, 1, 0)).translate((STICK_X, 0, 0)))
    out = out.cut(seat.cut(ring))
    out = out.cut(box((STICK_X, 40), (MOUTH_Y - 1, NOSE_Y), (-SLIT / 2, SLIT / 2)))
    out = out.cut(box((STICK_X, 40), (NOSE_Y - RELIEF, NOSE_Y), (-12, 12)))
    out = out.cut(pin(PIN_D))
    print("fork's mesh is closed:", closed(out))
    return out


def pin(d, length=40):
    """Across the stick at PIN_Y, along z: the line where the shear pin goes (the hole, or the pin itself)."""
    return cq.Workplane("XY").circle(d / 2).extrude(length).translate((STICK_X, PIN_Y, -length / 2))


def collet(d):
    """Two long fingers joined at the point. They squeeze together to pass the ring and click out again; with the stick in,
    they cannot squeeze, so the collet is locked. Prints lying down, slot upright, so its layers run along the stick."""
    back = NOSE_Y + POCKET - .5
    c = rod(COLLET_R, back, back - MOUTH_Y + LIP_W).faces(">Y").chamfer(1)
    c = c.union(rod(LIP_R, MOUTH_Y - .1, LIP_W)).union(rod(COLLET_R, MOUTH_Y - LIP_W, POINT - LIP_W, TIP_R))
    groove = rod(COLLET_R + 1, MOUTH_Y + RING_IN + RING_W / 2 + .2, RING_W + .4).cut(rod(COLLET_R - RING_H - .2, 0, 200))
    c = c.cut(groove).cut(rod(d / 2 + .08, back + 1, 200))
    c = c.cut(box((-20, 20), (MOUTH_Y - SLOT_PAST, back + 1), (-SLOT / 2, SLOT / 2)))
    c = c.cut(pin(PIN_D))                # lines up with the nose's when the collet's slot lines up with the nose's slit
    return c.intersect(box((STICK_X - TIP_R + .1, 40), (-200, 0), (-40, 40)))


def extras(d=4.0):
    """The stick and two clamps with their screw housings, for the collision check."""
    e = rod(d / 2, NOSE_Y + POCKET - .5, 125).union(pin(1.75, 2 * NOSE_R + 2))
    for i in (0, 1):
        y = seat_y(i)
        e = e.union(rod(NOSE_R + .9, y + 4, 8).cut(rod(NOSE_R - SEAT, y + 5, 10)))
        e = e.union(box((STICK_X + NOSE_R, STICK_X + NOSE_R + 8), (y - 6, y + 6), (-8, 8)))
    return e


def save(shape, path, check=True):
    s = shape.val()
    print(f"{path}: solids {shape.solids().size()}, valid {s.isValid()}, {s.Volume() / 1000:.1f} cm3")
    if check and (shape.solids().size() != 1 or not s.isValid()):
        sys.exit("STOPPED: not one sound solid")
    cq.exporters.export(shape, str(HERE / path), tolerance=.02, angularTolerance=.1)


if __name__ == "__main__":
    f = fork()
    save(f, "ref/fork.stl")
    save(extras(), "ref/extras.stl", False)
    save(f.rotate((0, 0, 0), (0, 1, 0), -90).translate((0, 0, -BED)), "stl/fork.stl")
    for d in [4.0] + [float(a) for a in sys.argv[1:]]:
        k = collet(d)
        if d == 4.0:
            save(k, "ref/collet.stl")
        save(k.rotate((0, 0, 0), (0, 1, 0), -90).translate((0, 0, TIP_R - .1 - STICK_X)), f"stl/collet-{d:g}mm.stl")
