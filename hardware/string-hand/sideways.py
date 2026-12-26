"""The spreading pegs turned sideways, as string/roll.py needs them: the rail lies along the gripper and the pegs stick out of its side.

    ~/.venvs/cad/bin/python sideways.py       writes ref/side-<state>-<group>.stl and prints weights and overlaps

Frame and helpers as in layouts.py. The gripper servo turns a sector; its rack slides one carriage, and a small pinion in the
middle of the rail makes the other carriage mirror it. Plain blocks with real gear teeth: not a finished part.
"""
import functools
import math

import cadquery as cq
from cq_gears import RackGear, SpurGear

from layouts import BLOCK, DOWEL, MID, OPEN, PEG, PITCH, SHUT, SLACK, box, mesh, overlaps, save, upright, weigh

AXIS = -23.4                        # y in the arm model's gripper frame is z - AXIS here: model (x, y, z) = (x - MID, -z, y + AXIS)
CENTRE = -110 - AXIS                # y of the pegs' middle: ALONG in roll.py
TIP = -118.0                        # z of the peg tips: OUT + PAST in roll.py
ROOT = TIP + PEG                    # where the pegs leave their sockets
TOP = ROOT + 16                     # the carriages' faces
RAIL = TOP + BLOCK[2]               # the rail's mounting face
HALF_RAIL = 62.0
SMALL = 3.0                         # x of the pinion
GEAR_Z, PINION_Z = -30.0, -58.0


def down(r, z0, z1, y, x=MID):
    return upright(r, min(z0, z1), max(z0, z1), x, y)


@functools.cache
def teeth():
    """Sector, pinion, and the three racks, in mesh, with the pegs shut."""
    cut = {"module": 1, "backlash": SLACK}

    def rack(y0, y1, x, z, left):                                   # along y; left: its teeth point to -x
        r = cq.Workplane("XY").gear(RackGear(length=y1 - y0, width=5, height=1.75, **cut))
        return r.rotate((0, 0, 0), (0, 0, 1), 90 if left else -90).translate((x, y0 if left else y1, z))
    slide = lambda s, u: s.translate((0, u * math.pi, 0))
    keep = lambda s, y0, y1: s.intersect(box((-100, 100), (y0, y1), (-100, 100)))
    full = cq.Workplane("XY").gear(SpurGear(teeth_number=43, width=5, **cut)).translate((0, 0, GEAR_Z))
    a = rack(-60, 20, PITCH, GEAR_Z, True)
    a = keep(slide(a, mesh(full, a, slide)), -50, 7)
    b = rack(CENTRE - 60, CENTRE + 30, SMALL + 7, PINION_Z, True)
    b = keep(b, CENTRE - 44, CENTRE + 22)
    turn = lambda s, u: s.rotate((SMALL, CENTRE, 0), (SMALL, CENTRE, 1), u * 360 / 14)
    small = cq.Workplane("XY").gear(SpurGear(teeth_number=14, width=5, **cut)).translate((SMALL, CENTRE, PINION_Z))
    small = turn(small, mesh(b, small, turn))
    c = rack(CENTRE - 30, CENTRE + 60, SMALL - 7, PINION_Z, False)
    c = keep(slide(c, mesh(small, c, slide)), CENTRE - 22, CENTRE + 44)
    wedge = cq.Workplane("XY", origin=(0, 0, GEAR_Z - 1))
    for d in (11, -15, -40, -70, -100, -116):
        wedge = wedge.lineTo(40 * math.cos(math.radians(d)), 40 * math.sin(math.radians(d)))
    # fully open, the teeth that work at the shut end swing past the wrist's front face: 1 mm off their tips clears it
    nip = cq.Workplane("XY", origin=(0, 0, GEAR_Z - 1)).polyline([(40 * math.cos(math.radians(d)), 40 * math.sin(math.radians(d))) for d in (-24, -10, 4)] + [(0, 0)]).close().extrude(7)
    full = full.cut(nip.cut(upright(PITCH, -40, 0)))
    return full.intersect(wedge.close().extrude(7)).union(upright(10, GEAR_Z, -20.6)), small, a, b, c


def hand(half):
    t = half - SHUT
    sector, small, a, b, c = teeth()
    sector = sector.rotate((0, 0, 0), (0, 0, 1), math.degrees(t / PITCH))
    small = small.rotate((SMALL, CENTRE, 0), (SMALL, CENTRE, 1), math.degrees(t / 7))
    ends = (CENTRE - HALF_RAIL, CENTRE + HALF_RAIL)
    frame = box((-55, -36), (-28, -17.6), (-15, 15)).union(box((-55, MID + 9), (-38, -24.6), (-15, 9)))      # where the fixed jaw was, then across
    frame = frame.union(box((MID - 9, MID + 9), (-38, -24.6), (RAIL, 9))).union(box((MID - 9, MID + 9), ends, (RAIL, RAIL + 7)))
    frame = frame.union(box((MID, SMALL + 5), (CENTRE - 5, CENTRE + 5), (RAIL, RAIL + 7)))
    frame = frame.union(box((MID - 2.5, MID + 2.5), (-70, -30), (RAIL + 6, 4)).cut(                                                        # a rib against bending
        cq.Workplane("YZ", origin=(MID - 5, 0, 0)).polyline([(-71, RAIL + 7), (-71, 10), (-38, 10)]).close().extrude(10)))
    pinion = small.union(down(2, PINION_Z, RAIL + 1, CENTRE, SMALL))
    steel, moving, pegs, lips = [box((MID - 3.5, MID + 3.5), ends, (RAIL - 4.8, RAIL))], [], [], []
    for s in (1, -1):                                               # 1 is nearer the gripper, and driven by the sector
        y, mid = CENTRE + s * half, CENTRE + s * (half + 6.5)
        steel.append(box((MID - 8.5, MID + 8.5), (mid - 11.25, mid + 11.25), (TOP, RAIL - 1.5)))
        near, far = y - s * 4.5, mid + s * 11.25
        p = box((MID - 9, MID + 9), sorted((near, far)), (TOP - 6, TOP))
        p = p.union(down(7, ROOT, TOP, y).intersect(box((MID - 9, MID + 9), sorted((near, far)), (-200, 0))))
        wing = sorted((y + s * 4, far))
        if s == 1:
            p = p.union(box((MID, 30), wing, (TOP - 6, TOP))).union(box((SMALL + 8.8, SMALL + 13), wing, (PINION_Z, TOP)))
            p = p.union(b.translate((0, t, 0))).union(box((SMALL + 8.7, SMALL + 13), (CENTRE - 44 + t, CENTRE + 22 + t), (PINION_Z, PINION_Z + 5)))
            p = p.union(box((PITCH + 1.8, 30), wing, (TOP - 6, GEAR_Z + 5))).union(a.translate((0, t, 0)))
            p = p.union(box((PITCH + 1.7, 30), (wing[0], 7 + t), (GEAR_Z, GEAR_Z + 5)))
        else:
            p = p.union(box((MID, SMALL - 8), wing, (TOP - 6, TOP))).union(box((SMALL - 12.5, SMALL - 8.8), wing, (PINION_Z, TOP)))
            p = p.union(c.translate((0, -t, 0))).union(box((SMALL - 12.5, SMALL - 8.7), (CENTRE - 22 - t, CENTRE + 44 - t), (PINION_Z, PINION_Z + 5)))
        moving.append(p)
        pegs.append(down(DOWEL / 2, TIP, TOP - 2, y))
        lips.append(cq.Workplane("XY").sphere(7).translate((MID, y + s * 2, TIP)))
    return {"frame": [frame], "moving": moving, "gears": [sector, pinion], "steel": steel, "pegs": pegs, "lips": lips}


if __name__ == "__main__":
    for n, h in (("shut", SHUT), ("half", 24.0), ("open", OPEN)):
        g = hand(h)
        save(f"side-{n}", g)
        print(n, "own parts overlapping:", overlaps(g) or "none", "| solids per moving part", [p.solids().size() for p in g["moving"] + g["frame"]])
    print("grams", weigh(g))
    for k in ("frame", "moving", "gears"):
        for p in g[k]:
            b, c = p.val().BoundingBox(), p.val().Center()
            print(k, "x", round(b.xmin), round(b.xmax), "y", round(b.ymin), round(b.ymax), "z", round(b.zmin), round(b.zmax), "cm3", round(p.val().Volume() / 1000, 1))
