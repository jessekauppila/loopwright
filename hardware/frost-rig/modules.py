"""The frost module, from the first desk test to pieces made of many modules, on 80/20 rails.

    ~/.venvs/cad/bin/python hardware/frost-rig/modules.py            every layout, into out/modules/
    ~/.venvs/cad/bin/python hardware/frost-rig/modules.py --only desk

One module is the same few parts wherever it goes: an 80 mm black plate (or
its place on a bigger plate), a Peltier module in foam, a heat sink, and a
printed ASA clamp that holds them together with four nylon screws and bolts
to two 80/20 rails with T-nuts. The clamp's front, screws and plate are the
same in every layout; only its back changes with the heat sink.

  desk     the first test: one module on an Arctic Freezer 36 in a small 80/20 frame, with the chamber and the camera
  module   the reusable module: the same, on a 40 mm water block
  grid     four modules behind one 1/4 in plate: one picture, a gradient across it
  row      four modules, each with its own plate, along one pair of rails: a frieze
  scatter  six modules on rails at different heights, slid to uneven places: a constellation

Water: each module's block has two barbs at the back; they run to a supply
and a return pipe behind each row, which run down to one pump and radiator.
Modules sit in parallel, so each gets water at the same temperature.
Placeholders: the water block (40 x 40 x 12, the usual size), the pump and
radiator, and the 80/20 profile (1010, 1 inch, until Jesse confirms his).
x right, y toward the viewer, z up; the plate's face is at y = 0. Millimetres.
"""
import argparse
import json

import cadquery as cq

import cell
from cell import box, rod, make_plate

RAIL = 25.4          # 80/20 1010: 1 inch square (assumed; Jesse's profile not confirmed)
SLOT = 6.5           # its slot opening; 1/4-20 T-nuts
T1, T_BIG = cell.T, cell.T_BIG
TEC, TEC_T = cell.TEC, cell.TEC_T
FOOT = 80.0          # a module's footprint on the plate, and the clamp's outside: the 80 mm plate is one module
HOLE_AT = FOOT / 2 - make_plate.INSET     # nylon screws at +-34, as in plate-80mm.dxf
BLOCK = (40.0, 12.0)                      # water block: side, thickness
RAIL_Z = FOOT / 2 + RAIL / 2              # desk: rails' centres above and below the module, beside the tower cooler
RAIL_IN = FOOT / 2 - RAIL / 2             # water: rails' centres behind the module, inside its outline
OUT = cell.HERE / "out" / "modules"
COL = {"plate": (0.08, 0.08, 0.09), "peltier": (0.93, 0.93, 0.9), "foam": (0.85, 0.75, 0.35), "clamp": (0.32, 0.33, 0.36),
       "screws": (0.95, 0.95, 0.92), "block": (0.72, 0.74, 0.78), "copper": (0.78, 0.45, 0.25), "fins": (0.75, 0.77, 0.8),
       "fan": (0.2, 0.2, 0.22), "rail": (0.62, 0.64, 0.68), "tube": (0.55, 0.75, 0.95, 0.75), "pump": (0.25, 0.45, 0.7)}


def extrusion(axis, a0, a1, c1, c2):
    """A length of 1010 along axis ('x', 'y' or 'z') from a0 to a1, centred at (c1, c2) on the other two axes, with
    a slot down each face (drawn simply)."""
    r = RAIL / 2
    s = cq.Workplane("XY").rect(RAIL, RAIL).extrude(a1 - a0)
    for dx, dy, w, h in ((r - 2, 0, 4.2, SLOT), (-r + 2, 0, 4.2, SLOT), (0, r - 2, SLOT, 4.2), (0, -r + 2, SLOT, 4.2)):
        s = s.cut(cq.Workplane("XY").center(dx, dy).rect(w, h).extrude(a1 - a0))
    s = s.cut(cq.Workplane("XY").circle(2.6).extrude(a1 - a0))
    if axis == "z":
        return s.translate((c1, c2, a0))
    if axis == "x":
        return s.rotate((0, 0, 0), (0, 1, 0), 90).translate((a0, c1, c2))
    return s.rotate((0, 0, 0), (1, 0, 0), -90).translate((c1, a0, c2))


def module(cx, cz, t, sink="water"):
    """One module centred at (cx, cz) behind a plate t thick. Returns parts by kind, and where its rails' front face is."""
    b = -t - TEC_T                                   # back of the Peltier module
    deep = BLOCK[1] if sink == "water" else cell.BASE[1]
    yc = b - deep - 3                                # back of the clamp: the rails' front face
    h = FOOT / 2
    ox, oz = (BLOCK[0] / 2 + 0.5,) * 2 if sink == "water" else (cell.BASE[0] / 2 + 0.5, cell.BASE[2] / 2 + 0.5)
    out = {"peltier": box(cx - TEC / 2, cx + TEC / 2, b, b + TEC_T, cz - TEC / 2, cz + TEC / 2)}
    foam = box(cx - h, cx + h, b, -t, cz - h, cz + h).cut(box(cx - TEC / 2 - 1, cx + TEC / 2 + 1, b - 1, 0, cz - TEC / 2 - 1, cz + TEC / 2 + 1))
    # The clamp: a square frame round the heat sink's base, lips behind it at top and bottom, a tab up and down to the rails.
    clamp = box(cx - h, cx + h, yc, b, cz - h, cz + h).cut(box(cx - ox, cx + ox, yc - 1, b + 1, cz - oz, cz + oz))
    lip = lambda s: box(cx - ox, cx + ox, yc, yc + 3, *sorted((cz + s * (oz - 5), cz + s * oz)))
    clamp = clamp.union(lip(1)).union(lip(-1))
    if sink == "water":
        # Two 1/4-20 bolts straight back through the clamp into T-nuts in rails behind it: nothing sticks out past
        # the plate. Bolt the clamp to the rails first, then the Peltier and plate go on with the nylon screws.
        for s, tx in ((1, cx - 27), (-1, cx + 27)):
            clamp = clamp.cut(rod(tx, yc - 1, b + 1, cz + s * RAIL_IN, 6.6)).cut(rod(tx, b - 7, b + 1, cz + s * RAIL_IN, 12))
    else:
        # On the desk the tower cooler fills the back, so tabs reach up and down to rails beside it.
        for s, tx in ((1, cx - 20), (-1, cx + 20)):
            tab = box(tx - 15, tx + 15, yc, yc + 6, cz + h if s > 0 else cz - h - RAIL, cz + h + RAIL if s > 0 else cz - h)
            clamp = clamp.union(tab).cut(rod(tx, yc - 1, yc + 7, cz + s * RAIL_Z, 6.6))
    screws = cq.Workplane()
    for x, z in ((cx + a, cz + c) for a in (-HOLE_AT, HOLE_AT) for c in (-HOLE_AT, HOLE_AT)):
        foam = foam.cut(rod(x, b - 1, 0, z, 6))
        clamp = clamp.cut(rod(x, yc - 1, b + 1, z, 4.0))                                # heat-set inserts
        screws = screws.union(rod(x, yc + 2, 0, z, 3)).union(rod(x, 0, 2, z, 5.5))
    out.update(foam=foam, clamp=clamp, screws=screws)
    if sink == "water":
        blk = box(cx - BLOCK[0] / 2, cx + BLOCK[0] / 2, b - BLOCK[1], b, cz - BLOCK[0] / 2, cz + BLOCK[0] / 2)
        for x in (cx - 8, cx + 8):
            blk = blk.union(rod(x, b - BLOCK[1] - 16, b - BLOCK[1], cz, 8))            # barbs, out the back
        out["block"] = blk
    else:
        tower = cell.cold_cell(cx, cz, b, FOOT)
        out.update(cooler_base=tower["cooler_base"], heat_pipes=tower["heat_pipes"], fins=tower["fins"], fans=tower["fans"])
    return out, yc


def plate(size_x, size_z, t, cx=0.0, cz=0.0, centres=((0.0, 0.0),)):
    p = box(cx - size_x / 2, cx + size_x / 2, -t, 0, cz - size_z / 2, cz + size_z / 2).edges("|Y").fillet(make_plate.CORNER)
    for mx, mz in centres:
        for x, z in ((mx + a, mz + c) for a in (-HOLE_AT, HOLE_AT) for c in (-HOLE_AT, HOLE_AT)):
            p = p.cut(rod(x, -t - 1, 1, z, make_plate.HOLE))
    return p


def frame(rows, x0, x1, yr, z_floor, off=RAIL_Z, front=60):
    """Rails for each row (the given z of each module row) at +-off, two uprights at x0 and x1 behind them, and feet
    reaching front mm ahead of the rails."""
    rails = cq.Workplane()
    zs = sorted({round(z + s * off, 3) for z in rows for s in (-1, 1)})
    for z in zs:
        rails = rails.union(extrusion("x", x0 - RAIL / 2, x1 + RAIL / 2, yr - RAIL / 2, z))
    top = max(zs) + RAIL
    for x in (x0, x1):
        rails = rails.union(extrusion("z", z_floor, top, x, yr - RAIL * 1.5))
        rails = rails.union(extrusion("y", yr - 260, yr + front, x, z_floor - RAIL / 2))    # feet, front to back
    return rails


def water(mods, yr, z_floor, x_mid):
    """Supply and return pipes behind each row, down to a pump and radiator on the feet. Returns (tubes, pump, radiator)."""
    tubes = cq.Workplane()
    y_sup, y_ret = yr - RAIL * 2 - 12, yr - RAIL * 2 - 28
    rows = {}
    for cx, cz, y_barb in mods:
        rows.setdefault(cz, []).append(cx)
        tubes = tubes.union(rod(cx - 8, y_sup, y_barb, cz, 8)).union(rod(cx + 8, y_ret, y_barb, cz, 8))
    unit_z = z_floor + 90
    rx = (x_mid - 15, x_mid + 15)                                   # risers, in the middle, hidden behind
    for cz, xs in rows.items():
        for y, x_r, d in ((y_sup, rx[0], -8), (y_ret, rx[1], 8)):
            xa, xb = min(min(xs) + d, x_r), max(max(xs) + d, x_r)
            tubes = tubes.union(cq.Workplane().add(cq.Solid.makeCylinder(4, xb - xa, cq.Vector(xa, y, cz), cq.Vector(1, 0, 0))))
        for x, y in ((rx[0], y_sup), (rx[1], y_ret)):              # risers down to the pump and radiator
            z0, z1 = sorted((unit_z, cz))
            tubes = tubes.union(cq.Workplane().add(cq.Solid.makeCylinder(4, z1 - z0, cq.Vector(x, y, z0), cq.Vector(0, 0, 1))))
    ry = yr - RAIL * 2 - 60
    radiator = box(x_mid - 70, x_mid + 70, ry - 52, ry, z_floor + 5, z_floor + 165)
    pump = box(x_mid - 25, x_mid + 25, ry + 4, ry + 50, z_floor + 5, z_floor + 45)
    return tubes, pump, radiator


def layout(name):
    """Parts of one layout: name -> (shape, colour, what it is)."""
    sink = "tower" if name == "desk" else "water"
    if name in ("desk", "module"):
        places, plates = [(0.0, 0.0)], [(FOOT, FOOT, T1, 0.0, 0.0, ((0.0, 0.0),))]
    elif name == "grid":
        places = [(x, z) for x in (-48.0, 48.0) for z in (-48.0, 48.0)]
        plates = [(2 * 48 + FOOT + 12, 2 * 48 + FOOT + 12, T_BIG, 0.0, 0.0, tuple(places))]
    elif name == "row":
        places = [(x, 0.0) for x in (-195.0, -65.0, 65.0, 195.0)]
        plates = [(FOOT, FOOT, T1, x, z, ((x, z),)) for x, z in places]
    else:   # scatter: three rows at uneven heights, modules slid to uneven places
        places = [(-170.0, 0.0), (35.0, 0.0), (150.0, 0.0), (-80.0, 150.0), (120.0, 150.0), (-10.0, 330.0)]
        plates = [(FOOT, FOOT, T1, x, z, ((x, z),)) for x, z in places]
    t = plates[0][2]
    kinds, yr = {}, 0.0
    for x, z in places:
        got, yr = module(x, z, t, sink)
        for k, s in got.items():
            kinds[k] = kinds.get(k, cq.Workplane()).union(s)
    parts = {}
    pl = cq.Workplane()
    for sx, sz, tt, x, z, centres in plates:
        pl = pl.union(plate(sx, sz, tt, x, z, centres))
    n = len(places)
    each = lambda what: what + (f", {n} of them" if n > 1 else "")
    parts["plate"] = (pl, COL["plate"], "one 1/4 in plate over all four" if name == "grid" else each("80 mm black plate, the file already made"))
    parts["peltier"] = (kinds["peltier"], COL["peltier"], each("TEC1-12706"))
    parts["foam"] = (kinds["foam"], COL["foam"], "closed-cell foam round each module")
    parts["clamp"] = (kinds["clamp"], COL["clamp"], each("printed ASA clamp: four nylon screws to the plate, two T-nut bolts to the rails"))
    parts["nylon_screws"] = (kinds["screws"], COL["screws"], "M3 nylon screws")
    xs = [x for x, _ in places]
    # Water: the uprights stand inside the outer modules' outline, so nothing shows past the plates from the front.
    # Desk: they stand outside the tower cooler's fins.
    clear = -(FOOT / 2 - RAIL / 2) if sink == "water" else cell.F36_W / 2 + RAIL / 2 + 4
    x0, x1 = min(xs) - clear, max(xs) + clear
    rows = sorted({z for _, z in places})
    z_floor = min(rows) - RAIL_IN - 200 if sink == "water" else min(rows) - 140
    if sink == "water":
        parts["frame"] = (frame(rows, x0, x1, yr, z_floor, RAIL_IN), COL["rail"], "80/20 1010 (assumed): rails behind each row, two uprights, feet")
    else:
        cam_y = cell.lens_distance(FOOT) + 7.65
        parts["frame"] = (frame(rows, x0, x1, yr, z_floor, RAIL_Z, front=cam_y + 30 - yr), COL["rail"],
                          "80/20 1010 (assumed): two rails, two uprights, feet reaching forward to the camera")
        desk_extras(parts, x0, x1, z_floor, cam_y)
    if sink == "tower":
        parts["cooler_base"] = (kinds["cooler_base"], COL["copper"], "Freezer 36 base (size to measure)")
        parts["heat_pipes"] = (kinds["heat_pipes"], COL["copper"], "Freezer 36 heat pipes")
        parts["fins"] = (kinds["fins"], COL["fins"], "Freezer 36 fins (Arctic's drawing)")
        parts["fans"] = (kinds["fans"], COL["fan"], "Freezer 36's two fans, blowing up")
    else:
        parts["water_block"] = (kinds["block"], COL["block"], each("40 mm aluminium water block, barbs out the back (placeholder)"))
        if name != "module":
            barbs = [(x, z, yr + 3 - 16) for x, z in places]
            tubes, pump, rad = water(barbs, yr, z_floor, (x0 + x1) / 2)
            parts["tubes"] = (tubes, COL["tube"], "8 mm tube: supply and return behind each row, modules in parallel")
            parts["pump"] = (pump, COL["pump"], "12 V pump (placeholder)")
            parts["radiator"] = (rad, COL["fins"], "radiator and fan, one for every module (placeholder)")
    return parts


CHAMBER = ("chamber", "light_strips", "window", "window_ring", "water_cup", "mister", "fan_40", "desiccant", "sht45")


def desk_extras(parts, x0, x1, z_floor, cam_y):
    """The desk test's chamber (cell.py's, round the 80 mm plate) and the camera on an 80/20 post in front of it."""
    built = cell.build(FOOT)
    for k in CHAMBER:
        parts[k] = built[k]
    parts["camera"] = (cell.camera_standin(cam_y), (0.1, 0.45, 0.2), "Camera Module 3, lens 120 mm from the plate (makers' file, simplified)")
    # A crossbar between the feet, a post up from it, and a printed bracket from the post's top to the camera's holes.
    zf = z_floor - RAIL / 2
    yb = cam_y + 22
    post = extrusion("x", x0, x1, yb, zf).union(extrusion("z", zf + RAIL / 2, -22, 0, yb))
    parts["camera_post"] = (post, COL["rail"], "80/20 1010 crossbar and post: square, so the camera can't turn")
    bracket = box(-RAIL / 2, RAIL / 2, cam_y + 3, yb + RAIL / 2, -22, -16).union(box(-14, 14, cam_y + 0.5, cam_y + 3, -22, 14))
    bracket = bracket.cut(cq.Workplane().add(cq.Solid.makeCylinder(5.5, 10, cq.Vector(0, cam_y - 5, 0), cq.Vector(0, 1, 0))))
    bracket = bracket.cut(cq.Workplane().add(cq.Solid.makeCylinder(3.3, 10, cq.Vector(0, yb, -25), cq.Vector(0, 0, 1))))
    parts["camera_bracket"] = (bracket, COL["clamp"], "printed bracket: one T-nut bolt into the post, camera on M2 screws")


def save(name, parts):
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    lines = []
    for part, (shape, colour, _) in parts.items():
        cq.exporters.export(shape, str(d / f"{part}.stl"), tolerance=0.05, angularTolerance=0.2)
        lines.append(f'color([{", ".join(f"{v:.2f}" for v in colour)}]) import("{part}.stl");')
    (d / "view.scad").write_text("\n".join(lines) + "\n")
    rig = cq.Assembly(name=f"frost_{name}")
    for part, (shape, colour, _) in parts.items():
        rig.add(shape, name=part, color=cq.Color(*colour[:3], colour[3] if len(colour) > 3 else 1.0))
    rig.export(str(d / f"{name}.glb"), tolerance=0.2, angularTolerance=0.4)
    rig.export(str(d / f"{name}.step"))
    (d / f"{name}.json").write_text(json.dumps([{"name": p, "label": p.replace("_", " "), "what": w, "placeholder": "placeholder" in w,
                                                 "group": GROUP.get(p, "Heat sink"), "apart": APART.get(p, (0, -40, 0))}
                                                for p, (_, _, w) in parts.items()], indent=1))
    for view, cam in (("front", "0,0,0,72,0,205,0"), ("back", "0,0,0,62,0,25,0")):
        r = cell.subprocess.run([cell.OPENSCAD, "-o", str(d / f"{view}.png"), "--imgsize=1100,850", f"--camera={cam}", "--viewall", "--autocenter",
                                 "--colorscheme=Tomorrow", "--projection=p", str(d / "view.scad")], capture_output=True, text=True)
        if r.returncode or "ERROR" in r.stderr:
            raise SystemExit(r.stderr[-500:])


LAYOUTS = ("desk", "module", "grid", "row", "scatter")
# For the 3D page: each part's group, and where it moves when the rig is pulled apart (mm, x y z).
GROUP = {"plate": "Module", "nylon_screws": "Module", "foam": "Module", "peltier": "Module", "clamp": "Module", "frame": "Frame",
         **{k: "Chamber" for k in CHAMBER}, "camera": "Camera", "camera_post": "Camera", "camera_bracket": "Camera"}
APART = {"nylon_screws": (0, 90, 0), "plate": (0, 60, 0), "foam": (0, 32, 0), "peltier": (0, 12, 0), "clamp": (0, -20, 0),
         "water_block": (0, -45, 0), "tubes": (0, -80, 0), "pump": (0, -110, 0), "radiator": (0, -110, 0), "frame": (0, -60, 0),
         **{k: (0, 60, 0) for k in CHAMBER}, "window": (0, 90, 0), "window_ring": (0, 100, 0),
         "camera": (0, 140, 0), "camera_bracket": (0, 140, 0), "camera_post": (0, 140, 0)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", choices=LAYOUTS)
    args = ap.parse_args()
    for name in [args.only] if args.only else LAYOUTS:
        parts = layout(name)
        save(name, parts)
        print(f"{name:8} {len(parts)} parts -> {OUT / name}")
    exploded()
    sheet()


def exploded():
    """One water module pulled apart along its axis, in one picture: plate, screws, foam, Peltier, clamp, block."""
    d = OUT / "exploded"
    d.mkdir(parents=True, exist_ok=True)
    got, _ = module(0, 0, T1, "water")
    got["plate"] = plate(FOOT, FOOT, T1)
    away = {"screws": 85, "plate": 55, "foam": 28, "peltier": 8, "clamp": -30, "block": -95}
    colour = {"screws": COL["screws"], "plate": COL["plate"], "foam": COL["foam"], "peltier": COL["peltier"], "clamp": COL["clamp"], "block": COL["block"]}
    lines = []
    for k, dy in away.items():
        cq.exporters.export(got[k].translate((0, dy, 0)), str(d / f"{k}.stl"), tolerance=0.05, angularTolerance=0.2)
        lines.append(f'color([{", ".join(f"{v:.2f}" for v in colour[k])}]) import("{k}.stl");')
    (d / "view.scad").write_text("\n".join(lines) + "\n")
    r = cell.subprocess.run([cell.OPENSCAD, "-o", str(OUT / "module_exploded.png"), "--imgsize=1100,850", "--camera=0,0,0,70,0,232,0",
                             "--viewall", "--autocenter", "--colorscheme=Tomorrow", "--projection=p", str(d / "view.scad")], capture_output=True, text=True)
    if r.returncode or "ERROR" in r.stderr:
        raise SystemExit(r.stderr[-500:])


def sheet():
    """The five layouts side by side, front views, in one picture."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 30)
    tiles = []
    for name in LAYOUTS:
        f = OUT / name / "front.png"
        if f.exists():
            im = Image.open(f).convert("RGB").resize((550, 425))
            ImageDraw.Draw(im).text((16, 12), name, fill=(20, 20, 20), font=font)
            tiles.append(im)
    out = Image.new("RGB", (550 * 3, 425 * 2), "white")
    for k, im in enumerate(tiles):
        out.paste(im, ((k % 3) * 550, (k // 3) * 425))
    out.save(OUT / "layouts.png")


if __name__ == "__main__":
    main()
