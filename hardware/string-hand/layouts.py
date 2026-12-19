"""Three rough layouts for a string tool in place of the SO-101's jaws. Plain blocks: gears are drawn as their pitch shapes.

    ~/.venvs/cad/bin/python layouts.py        writes ref/<layout>-<state>-<group>.stl and prints weights

Jaw frame, millimetres, as in string-fork/fork.py: the gripper servo's axis is z through the origin, the tool points
along -y, and the wrist rolls about the line x = MID, z = 0. Nothing here is a finished part.
"""
import math
import pathlib

import cadquery as cq

HERE = pathlib.Path(__file__).resolve().parent
MID = -20.2
SHUT, OPEN = 5.0, 42.5              # peg centre from MID
PITCH = 21.7                        # the sector's radius: 37.5 mm of slide for 99 degrees of servo
RAIL_BACK = -28.0                   # an MGN7 rail's mounting face, facing forward
BLOCK = (22.5, 17.0, 8.0)           # MGN7C carriage: long, wide, height over the rail's base. From memory, CHECK the maker's sheet
TOP = RAIL_BACK - BLOCK[2]
DOWEL, PEG = 7.94, 56.0             # peg diameter, and how much shows
NOSE = TOP - 16                     # front of the peg's socket
PLA = 1.24e-3 * 0.85                # g/mm3, with some infill missing. A guess
STEEL = 7.8e-3


def box(x, y, z):
    return cq.Workplane("XY").box(x[1] - x[0], y[1] - y[0], z[1] - z[0], centered=False).translate((x[0], y[0], z[0]))


def along(r, y0, y1, x, z=0.0):
    return cq.Workplane("XZ", origin=(x, y0, z)).circle(r).extrude(y0 - y1)


def upright(r, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY", origin=(x, y, z0)).circle(r).extrude(z1 - z0)


def mount():
    """Replaces the fixed jaw: grows out of the gripper body where that jaw was, and runs across in front of the servo."""
    return box((-55, -36), (-24, -17.6), (-15, 15)).union(box((MID - 62, MID + 62), (RAIL_BACK, -19.5), (-9, 9)))


def spread(half):
    """Both pegs on one rail, driven apart by the gripper servo: sector, rack, idler, second rack."""
    t = half - SHUT
    turn = math.degrees(t / PITCH)
    rail = box((MID - 62, MID + 62), (RAIL_BACK - 4.8, RAIL_BACK), (-3.5, 3.5))
    frame = mount().union(box((-7, 7), (-40, -19.5), (-24, -18))).union(box((-7, 7), (RAIL_BACK, -19.5), (-24, -8)))
    idler = upright(7, -36, -25, 0, -PITCH - 6 - 7).union(upright(2, -36, -18, 0, -PITCH - 6 - 7))
    at = lambda deg: (PITCH * math.cos(math.radians(deg)), PITCH * math.sin(math.radians(deg)))
    sector = cq.Workplane("XY", origin=(0, 0, -30)).lineTo(*at(-195)).threePointArc(at(-140), at(-85)).close().extrude(5)
    sector = sector.rotate((0, 0, 0), (0, 0, 1), turn).union(upright(10, -30, -20.6))
    parts, steel, pegs = [], [rail], []
    for s in (1, -1):
        c = MID + s * (half + 6.5)                                          # the block's centre; the peg sits at its inner end
        steel.append(box((c - 11.25, c + 11.25), (TOP, RAIL_BACK - 1.5), (-8.5, 8.5)))
        x = MID + s * half
        inner = x - s * 4.5
        outer = c + s * 11.25
        p = box(sorted((inner, outer)), (TOP - 6, TOP), (-9, 9)).union(along(7, TOP, NOSE, x).intersect(box(sorted((inner, inner + s * 30)), (-200, 0), (-9, 9))))
        if s == 1:                                                          # this one meets the sector and the idler
            p = p.union(box((outer - 1, 20 + t), (TOP - 6, TOP), (-9, 9))).union(box((10 + t, 20 + t), (TOP - 6, TOP), (-30, 9)))
            p = p.union(box((10 + t, 20 + t), (TOP - 6, -PITCH), (-30, -25))).union(box((-42 + t, 20 + t), (-PITCH - 6, -PITCH), (-30, -25)))
        else:                                                               # this one passes underneath
            y = -PITCH - 6 - 14
            p = p.union(box((-42 - t, -22 - t), (y - 6, y), (-36, 9)).cut(box((-200, 200), (TOP, 0), (-12, 12))))
            p = p.union(box((-42 - t, 42 - t), (y - 6, y), (-36, -31)))
        parts.append(p)
        pegs.append(along(DOWEL / 2, TOP - 2, NOSE - PEG, x))
    return {"frame": [frame], "moving": parts, "gears": [sector, idler], "steel": steel, "pegs": pegs}


def collars(half, push=(0, 0)):
    """spread, with a hobby servo on each slide that drives a collar along its peg by a rod over the gripper's top."""
    g = spread(half)
    g["collars"], g["motors"] = [], []
    for s, out in zip((1, -1), push):
        x = MID + s * half
        ring = along(8, NOSE - out, NOSE - 6 - out, x).cut(along(4.4, 0, -300, x)).intersect(box(sorted((x - s * 4.5, x + s * 30)), (-300, 0), (-20, 60)))
        ring = ring.union(box(sorted((x - s * 4.5, x + s * 6)), (NOSE - 6 - out, NOSE - out), (5, 40)))
        ring = ring.union(box(sorted((x, x + s * 5)), (NOSE - 6 - out, NOSE + 64 - out), (35, 40)))
        g["collars"].append(ring)
        a = x + s * 6
        g["motors"].append(box(sorted((a, a + s * 23)), (TOP - 6, TOP + 6), (9.5, 33)))
    return g


def pushplate(u):
    """Fixed pegs, and the gripper servo pushes a plate along them with a crank and a link. u: 0 parked to 1 pushed."""
    r, long, z = 35.0, 66.5, (-30, -25)
    a = math.radians(50 - 100 * u)
    pin = (r * math.cos(a), r * math.sin(a))
    end = (28.0, pin[1] - math.sqrt(long ** 2 - (pin[0] - 28.0) ** 2))
    frame = box((-55, -36), (-30, -17.6), (-15, 15)).union(box((MID - 48, MID + 48), (-32, -20), (-8, 8)))
    plate = box((MID - 48, MID + 54), (end[1] - 4, end[1] + 4), (-8, 8)).union(box((22, 33.8), (end[1] - 4, end[1] + 4), (-30, 8)))
    for s in (-1, 1):
        plate = plate.cut(along(4.4, 0, -300, MID + s * 40))

    def link(p, q, z):
        d = math.dist(p, q)
        return (cq.Workplane("XY").slot2D(d + 8, 8).extrude(z[1] - z[0]).rotate((0, 0, 0), (0, 0, 1), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))
                .translate(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z[0])))
    crank = link((0, 0), pin, z).union(upright(10, -30, -20.6))
    return {"frame": [frame], "moving": [plate], "gears": [crank, link(pin, end, (-35.5, -30.5))],
            "pegs": [along(DOWEL / 2, -22, -94, MID + s * 40) for s in (-1, 1)], "steel": []}, end


def weigh(g):
    v = lambda k: sum(p.val().Volume() for p in g.get(k, []))
    w = {"printed": (v("frame") + v("moving") + v("gears") + v("collars")) * PLA, "pegs": v("pegs") * 0.7e-3, "rail and blocks": 48 if g["steel"] else 0, "motors": 14 * len(g.get("motors", []))}
    return {**{k: round(x) for k, x in w.items()}, "all": round(sum(w.values()))}


def save(name, g):
    for k, parts in g.items():
        if parts:
            cq.exporters.export(cq.Workplane(obj=cq.Compound.makeCompound([p.val() for p in parts])), str(HERE / f"ref/{name}-{k}.stl"), tolerance=.05)


def overlaps(g):
    """Every pair of this layout's own parts that share space, but for the pairs meant to."""
    flat = [(k, i, p) for k, ps in g.items() for i, p in enumerate(ps)]
    meant = {("moving", "pegs"), ("frame", "pegs"), ("frame", "gears"), ("frame", "steel"), ("steel", "steel")}   # the blocks wrap the rail
    out = []
    for n, (k, i, p) in enumerate(flat):
        for l, j, q in flat[n + 1:]:
            if (k, l) in meant or (l, k) in meant:
                continue
            v = sum(s.Volume() for s in p.intersect(q).solids().vals())
            if v > 1:
                out.append((f"{k}{i}", f"{l}{j}", round(v)))
    return out


if __name__ == "__main__":
    states = {"spread": [(n, spread(h)) for n, h in (("shut", SHUT), ("half", 24), ("open", OPEN))],
              "collars": [(n, collars(h, p)) for n, h, p in (("shut", SHUT, (0, 0)), ("open", OPEN, (0, 0)), ("dropone", OPEN, (PEG, 0)))],
              "pushplate": [(f"{int(u * 100)}", pushplate(u)[0]) for u in (0, .5, 1)]}
    for name, them in states.items():
        print(name, weigh(them[0][1]))
        for state, g in them:
            save(f"{name}-{state}", g)
            print("  ", state, "own parts overlapping:", overlaps(g) or "none")
    print("push plate travel", round(pushplate(0)[1][1] - pushplate(1)[1][1], 1), "mm; parked at y", round(pushplate(0)[1][1], 1))
