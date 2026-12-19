"""The stick holder as true solid geometry, with filleted joins.

    ~/.venvs/cad/bin/python hardware/ribbon-stick-holder/holder_cq.py

holder.scad draws the holder from simple shapes and cannot round the corners
where they meet. This builds the same shapes in CadQuery on the official
SO-101 STEP file of the moving jaw, fillets the joins, and writes
stl/holder-shaped.stl. holder.scad then does what it did before on that shape:
trims it against the space the servo and gripper body sweep through, and cuts
the bore, slit, screw holes and hose clamp slot. (Those cuts are left to
OpenSCAD because cutting the filleted solid here left holes in its mesh.)

Dimensions are read from holder.scad, so there is one place to change them.
Nothing here has been printed or test-fitted.
"""
import collections
import math
import pathlib
import re

import cadquery as cq
from OCP.BRepTools import BRepTools

HERE = pathlib.Path(__file__).resolve().parent
STEP = HERE.parent.parent / "data" / "so101" / "step" / "Moving_Jaw_SO101.step"

P = {m[1]: float(m[2]) for m in re.finditer(r"^(\w+)\s*=\s*(-?[\d.]+);", (HERE / "holder.scad").read_text(), re.M)}
P["grip_len"] = 2 * P["lug_len"] + P["seat_len"]
GRIP_START = P["root_start"] + P["root_len"] + P["relief_w"]
CLAMP_END = GRIP_START + P["grip_len"]
NOSE_R = P["bore_d"] / 2 + 4
BORE_R = (P["bore_d"] + P["fit"]) / 2
SCREW_Z = P["bore_d"] / 2 + (P["block_above"] - P["bore_d"] / 2) / 2 + 1
POLAR = -90 - P["inline_deg"]  # the stick's direction in the jaw's frame, degrees
HALF_W = P["block_w"] / 2
KEEL_LOW = NOSE_R + P["band_gap"] + P["keel_h"]


def box(x, y, z):
    """A box from (x0, x1), (y0, y1), (z0, z1)."""
    return (cq.Workplane("XY").box(x[1] - x[0], y[1] - y[0], z[1] - z[0], centered=False)
            .translate((x[0], y[0], z[0])))


def along(s0, s1, radius):
    """A cylinder along the stick (the x axis of the stick's frame)."""
    return cq.Workplane("YZ").circle(radius).extrude(s1 - s0).translate((s0, 0, 0))


def across(s, z, radius, length=60):
    """A cylinder across the stick (the y axis of the stick's frame), centred."""
    return cq.Workplane("XZ").circle(radius).extrude(length).translate((s, length / 2, z))


def to_jaw(shape):
    """From the stick's frame (x along the stick) to the jaw's frame."""
    return shape.rotate((0, 0, 0), (0, 0, 1), POLAR)


def stick_xy(s, w):
    a = math.radians(POLAR)
    return (s * math.cos(a) - w * math.sin(a), s * math.sin(a) + w * math.cos(a))


def hull2d(points):
    pts = sorted(set((round(x, 6), round(y, 6)) for x, y in points))
    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                     - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(pts) + half(reversed(pts))


def prism(points, z0, z1):
    """The outline round a set of points, as a slab from z0 to z1."""
    return cq.Workplane("XY").polyline(hull2d(points)).close().extrude(z1 - z0).translate((0, 0, z0))


def rect(x, y):
    return [(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])]


def stick_rect(s, w):
    return [stick_xy(a, b) for a in s for b in w]


def turned(points, degrees):
    a = math.radians(degrees)
    return [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in points]


def cracks(shape, tolerance=0.02, angular=0.15):
    """How many edges of the shape's triangle mesh are not shared by exactly two
    triangles. Anything but zero means the print file would have holes in it."""
    BRepTools.Clean_s(shape.val().wrapped)  # drop any stored mesh: faces meshed at different times do not line up
    points, triangles = shape.val().tessellate(tolerance, angular)
    name = {}
    index = [name.setdefault((round(v.x, 4), round(v.y, 4), round(v.z, 4)), len(name)) for v in points]
    count = collections.Counter()
    for a, b, c in triangles:
        a, b, c = index[a], index[b], index[c]
        for e in ((a, b), (b, c), (c, a)):
            if e[0] != e[1]:
                count[(min(e), max(e))] += 1
    return sum(1 for n in count.values() if n != 2)


def stage(name, shape):
    """Say whether the solid is still sound after a step."""
    holes = cracks(shape)
    print(f"  {name}: {'sound' if shape.val().isValid() and not holes else f'NOT SOUND ({holes} open edges in its mesh)'}")
    return shape


def build():
    jaw = cq.importers.importStep(str(STEP))
    yoke = jaw.intersect(box((-50, 50), (P["finger_cut_y"], 50), (-50, 50)))
    root_s = (P["root_start"], P["root_start"] + P["root_len"])

    # The wedge from the yoke to the clamp's root: the outline round both, full
    # height at the yoke and tapering to the root's height.
    yoke_block = rect((-10, 9), (P["finger_cut_y"], P["finger_cut_y"] + 14))
    outline = yoke_block + stick_rect(root_s, (-HALF_W, HALF_W))
    reach = max(x * math.cos(math.radians(POLAR)) + y * math.sin(math.radians(POLAR)) for x, y in yoke_block)
    taper = (cq.Workplane("XZ").polyline([(-60, -24), (reach, -24), (root_s[0], -P["block_below"]), (root_s[1], -P["block_below"]),
                                         (root_s[1], P["block_above"]), (root_s[0], P["block_above"]), (reach, 24), (-60, 24)])
             .close().extrude(120).translate((0, 60, 0)))
    wedge = prism(outline, -24, 24).intersect(to_jaw(taper))

    nose = along(root_s[1] - 1, CLAMP_END, NOSE_R).faces(">X").chamfer(1.5)
    clamp = box(root_s, (-HALF_W, HALF_W), (-P["block_below"], P["block_above"])).union(nose)
    for start in (GRIP_START, CLAMP_END - P["lug_len"]):
        clamp = clamp.union(box((start, start + P["lug_len"]), (-HALF_W, HALF_W), (-2, P["block_above"])))
    clamp = clamp.union(box((root_s[0] - P["keel_back"], CLAMP_END), (-3, 3), (-KEEL_LOW, 0)))  # runs back into the wedge

    brace = prism(rect((3, 9), (P["finger_cut_y"], P["finger_cut_y"] + 11))
                  + stick_rect((CLAMP_END - P["lug_len"], CLAMP_END), (HALF_W - 3, HALF_W + 2)),
                  -P["block_below"], -P["block_below"] + P["brace_h"])
    pad = rect((5, 9.5), (-20, -5))
    pads = [prism(pad + turned(pad, P["stop_reach"] / 2) + turned(pad, P["stop_reach"]), z0, z1)
            for z0, z1 in ((18.5, 24), (-24, -18.5))]

    added = wedge.union(to_jaw(clamp)).union(brace)
    for p in pads:
        added = added.union(p)
    stage("new shapes", added)
    body = stage("joined to the yoke", yoke.union(added).clean())

    # Fillet the edges that the new shapes brought: every edge that was not
    # already an edge of the stock yoke. One at a time, so one stubborn edge does
    # not lose the rest.
    def key(edge):
        c = edge.Center()
        return (round(c.x, 2), round(c.y, 2), round(c.z, 2), round(edge.Length(), 2))
    stock = {key(e) for e in yoke.edges().vals()}
    done = skipped = 0
    for radius in (2.0, 1.0):
        for wanted in [key(e) for e in body.edges().vals() if key(e) not in stock and e.Length() > 2 * radius + 1]:
            match = [e for e in body.edges().vals() if key(e) == wanted]
            if not match:
                continue
            try:
                rounded = body.newObject(match).fillet(radius)
                if rounded.val().isValid() and abs(rounded.val().Volume() - body.val().Volume()) < 400 and not cracks(rounded):
                    body, done = rounded, done + 1
                else:
                    skipped += 1
            except Exception:
                skipped += 1
    print(f"  fillets: {done} edges rounded, {skipped} left sharp")
    stage("after fillets", body)

    return body


if __name__ == "__main__":
    print("building the holder in CadQuery...")
    shaped = build()
    out = HERE / "stl" / "holder-shaped.stl"
    BRepTools.Clean_s(shaped.val().wrapped)
    cq.exporters.export(shaped, str(out), tolerance=0.02, angularTolerance=0.15)
    solids = shaped.solids().vals()
    print(f"  {len(solids)} solid(s), {sum(s.Volume() for s in solids) / 1000:.1f} cm3, valid: {shaped.val().isValid()}")
    print(f"wrote {out}")
