"""The frost cell as one assembly: a first model to look at and argue with, not yet parts to print.

    ~/.venvs/cad/bin/python hardware/frost-rig/cell.py          STLs and pictures in out/
    ~/.venvs/cad/bin/python hardware/frost-rig/cell.py --plate 150

It stands upright, like a window, so it can become a wall piece: the plate
faces the viewer, the cooler is behind it, the mist chamber is below it and
the Pi's bay above the cooler. x is to the right, y toward the viewer, z up;
the plate's front face is at y = 0. Millimetres.

Real shapes: the camera and humidity sensor (the makers' own files, from
fetch_vendor.py), the plate (make_plate.py), the Peltier module, and the Pi
3A+ board from its drawing. Placeholders, to be replaced once measured with
calipers: the CPU cooler, the mister, the H-bridge and the 40 mm fan.
"""
import argparse
import math
import pathlib
import subprocess
import sys

import cadquery as cq

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "frost-plate"))
import make_plate  # noqa: E402

VENDOR, OUT = HERE / "vendor", HERE / "out"
OPENSCAD = "/opt/homebrew/bin/openscad"
T = 3.175            # plate, 1/8 in
TEC, TEC_T = 40.0, 3.8
BASE = (40.0, 8.0, 45.0)   # cooler's copper base, x y z: placeholder
WALL = 3.0
DEPTH = 50.0         # frost chamber, plate to window
GAP = 2.0            # air gap between the plate and the printed bezel
LENS_AT = 95.0       # lens tip, from the plate


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane().box(x1 - x0, y1 - y0, z1 - z0).translate(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def rod(x, y0, y1, z, d):
    return cq.Workplane().add(cq.Solid.makeCylinder(d / 2, y1 - y0, cq.Vector(x, y0, z), cq.Vector(0, 1, 0)))


def build(p):
    """Every part: name -> (shape, colour, what it is)."""
    h = p / 2
    parts = {}
    holes = make_plate.holes(p)
    back = -T - TEC_T                       # back of the module
    # The plate, in the plane of the wall's face.
    plate = box(-h, h, -T, 0, -h, h).edges("|Y").fillet(make_plate.CORNER)
    for x, z in holes:
        plate = plate.cut(rod(x, -T - 1, 1, z, make_plate.HOLE))
    parts["plate"] = (plate, (0.08, 0.08, 0.09), "black anodized plate, made by SendCutSend")
    parts["peltier"] = (box(-TEC / 2, TEC / 2, back, -T, -TEC / 2, TEC / 2), (0.93, 0.93, 0.9), "TEC1-12706")
    foam = box(-h, h, back, -T, -h, h).cut(box(-TEC / 2 - 1, TEC / 2 + 1, back - 1, 0, -TEC / 2 - 1, TEC / 2 + 1))
    for x, z in holes:
        foam = foam.cut(rod(x, back - 1, 0, z, 6))
    parts["foam"] = (foam, (0.85, 0.75, 0.35), "closed-cell foam, cut to fit")
    # Cooler, placeholder: copper base, four heat pipes running back, fins with a 120 mm fan under them blowing up.
    bx, by, bz = BASE
    base_back = back - by
    parts["cooler_base"] = (box(-bx / 2, bx / 2, base_back, back, -bz / 2, bz / 2), (0.78, 0.45, 0.25), "cooler base (placeholder)")
    pipes = cq.Workplane()
    for x in (-15, -5, 5, 15):
        pipes = pipes.union(rod(x, base_back - 150, base_back, 0, 6))
    parts["heat_pipes"] = (pipes, (0.78, 0.45, 0.25), "heat pipes (placeholder)")
    fins = cq.Workplane()
    for k in range(42):
        y = base_back - 25 - k * 3
        fins = fins.union(box(-60, 60, y - 0.5, y, -25, 25))
    parts["fins"] = (fins, (0.75, 0.77, 0.8), "fin stack (placeholder: about 120 wide, 125 deep, 50 tall)")
    fy = (base_back - 25 - 41 * 3 + base_back - 25) / 2
    fan = box(-60, 60, fy - 60, fy + 60, -52, -27).cut(cq.Workplane().add(cq.Solid.makeCylinder(57, 30, cq.Vector(0, fy, -55), cq.Vector(0, 0, 1))))
    fan = fan.union(cq.Workplane().add(cq.Solid.makeCylinder(20, 25, cq.Vector(0, fy, -52), cq.Vector(0, 0, 1))))
    parts["fan_120"] = (fan, (0.2, 0.2, 0.22), "the cooler's 120 mm fan, blowing up through the fins")
    # Printed clamp: a frame round the cooler's base; nylon screws pull the plate onto it. Bars behind catch the base.
    clamp = box(-h, h, base_back - 3, back, -h, h).cut(box(-bx / 2 - 0.5, bx / 2 + 0.5, base_back - 4, back + 1, -bz / 2 - 0.5, bz / 2 + 0.5))
    clamp = clamp.cut(box(-bx / 2 - 0.5, bx / 2 + 0.5, base_back - 4, back + 1, -8, 8))   # the heat pipes pass here
    clamp = clamp.cut(box(-bx / 2 + 4, bx / 2 - 4, base_back - 4, base_back + 0.01, -bz / 2 + 4, bz / 2 - 4))
    for x, z in holes:
        clamp = clamp.cut(rod(x, base_back - 4, back + 1, z, 4.0))   # heat-set inserts
    parts["clamp"] = (clamp, (0.32, 0.33, 0.36), "printed clamp, PETG")
    screws = cq.Workplane()
    for x, z in holes:
        screws = screws.union(rod(x, base_back + 2, 0, z, 3)).union(rod(x, 0, 2, z, 5.5))
    parts["nylon_screws"] = (screws, (0.95, 0.95, 0.92), "M3 nylon screws")
    # The chamber: a printed shell round the plate, a mist chamber below, a window in front.
    ix, iz0, iz1 = h + 10, -h - 10, h + 10          # frost chamber's inside
    mz0 = iz0 - WALL - 50                              # mist chamber's floor
    shell = box(-ix - WALL, ix + WALL, -WALL, DEPTH, mz0 - WALL, iz1 + WALL)
    shell = shell.cut(box(-ix, ix, 0, DEPTH + 1, iz0, iz1))                     # frost chamber
    shell = shell.cut(box(-h - GAP, h + GAP, -WALL - 1, 1, -h - GAP, h + GAP))  # the plate sits in the back wall
    shell = shell.cut(box(-ix, ix, 0, DEPTH - WALL, mz0, iz0 - WALL))           # mist chamber
    shell = shell.cut(box(-ix + 10, ix - 10, DEPTH - 18, DEPTH - WALL - 2, iz0 - WALL - 1, iz0 + 1))  # vapour slot, at the front
    gutter = box(-h, h, 0, 10, iz0, iz0 + 4).cut(box(-h + 1, h - 1, 1, 9, iz0 + 1.5, iz0 + 5))
    # Melt water runs down the plate into the gutter, and through a hole into the mist chamber's cup side.
    shell = shell.union(gutter).cut(cq.Workplane().add(cq.Solid.makeCylinder(2, 10, cq.Vector(-h + 5, 5, iz0 - WALL - 3), cq.Vector(0, 0, 1))))
    for s in (-1, 1):   # lips that hide the light strips from the camera
        shell = shell.union(box(min(s * ix, s * (ix - 7)), max(s * ix, s * (ix - 7)), 12, 14, iz0, iz1))
    parts["chamber"] = (shell, (0.32, 0.33, 0.36), "printed chamber, black PETG")
    leds = cq.Workplane()
    for s in (-1, 1):
        leds = leds.union(box(min(s * ix, s * (ix - 2)), max(s * ix, s * (ix - 2)), 3, 11, iz0 + 2, iz1 - 2))
    parts["light_strips"] = (leds, (1.0, 0.85, 0.4), "high-CRI LED strip, low and grazing")
    parts["window"] = (box(-ix - WALL, ix + WALL, DEPTH, DEPTH + 3, iz0 - WALL, iz1 + WALL), (0.7, 0.85, 0.95, 0.35), "3 mm acrylic")
    ring = box(-ix - WALL, ix + WALL, DEPTH + 3, DEPTH + 6, iz0 - WALL, iz1 + WALL).cut(box(-ix + 4, ix - 4, DEPTH, DEPTH + 7, iz0 + 4, iz1 - 4))
    parts["window_ring"] = (ring, (0.32, 0.33, 0.36), "printed ring holding the window")
    # Mist chamber: the mister in a water cup, a 40 mm fan, a desiccant drawer. Placeholders but for size.
    mz = (mz0 + iz0 - WALL) / 2
    cup = cq.Workplane().add(cq.Solid.makeCylinder(20, 28, cq.Vector(-ix + 24, 22, mz0), cq.Vector(0, 0, 1)))
    cup = cup.cut(cq.Workplane().add(cq.Solid.makeCylinder(18.5, 28, cq.Vector(-ix + 24, 22, mz0 + 1.5), cq.Vector(0, 0, 1))))
    parts["water_cup"] = (cup, (0.8, 0.9, 1.0, 0.5), "water cup for the mister")
    parts["mister"] = (cq.Workplane().add(cq.Solid.makeCylinder(8, 2, cq.Vector(-ix + 24, 22, mz0 + 18), cq.Vector(0, 0, 1))),
                       (0.85, 0.85, 0.8), "Grove atomizer disc, floating (placeholder)")
    parts["fan_40"] = (box(-5, 5, 2, 42, mz0, mz0 + 40), (0.2, 0.2, 0.22), "40 mm fan, pushes damp air up the slot (placeholder)")
    parts["desiccant"] = (box(ix - 42, ix - 2, 4, 34, mz0, mz0 + 20), (0.9, 0.9, 0.95), "silica gel drawer")
    # Humidity sensor on the chamber's side wall, high up; its board is 25.4 x 17.8 mm.
    if (VENDOR / "sht45.step").exists():
        sht = cq.importers.importStep(str(VENDOR / "sht45.step")).rotate((0, 0, 0), (0, 1, 0), 90)   # parts toward +x, into the chamber
        sht = sht.translate((-ix + 0.01, 25, iz1 - 6))
    else:
        sht = box(-ix, -ix + 4.5, 25, 42.8, iz1 - 30, iz1 - 4.6)
    parts["sht45"] = (sht, (0.15, 0.35, 0.75), "SHT45 humidity sensor (Adafruit's model)")
    # Camera on four posts in front of the window, lens toward the plate.
    lens_x, lens_y = 14.4, 12.5
    cam_y = LENS_AT + 7.65
    if (VENDOR / "Camera_module_3_std_model_simple.stp").exists():
        cam = cq.importers.importStep(str(VENDOR / "Camera_module_3_std_model_simple.stp"))
        cam = cam.translate((-lens_x, -lens_y, 0)).rotate((0, 0, 0), (1, 0, 0), -90).translate((0, cam_y, 0))
    else:
        cam = box(-12, 12, cam_y - 10, cam_y + 2.6, -12, 12)
    parts["camera"] = (cam, (0.25, 0.55, 0.35), "Pi Camera Module 3 (Raspberry Pi's model)")
    # A frame on four posts, two bars to the middle, and a pad the camera screws to, with a hole for the lens.
    holder = box(-ix + 2 - 4, ix - 2 + 4, cam_y + 3, cam_y + 6, iz0 + 2 - 4, iz1 - 2 + 4).cut(box(-ix + 6, ix - 6, cam_y, cam_y + 7, iz0 + 6, iz1 - 6))
    holder = holder.union(box(-ix + 2, ix - 2, cam_y + 3, cam_y + 6, -3, 3)).union(box(-3, 3, cam_y + 3, cam_y + 6, iz0 + 2, iz1 - 2))
    holder = holder.union(box(-16, 16, cam_y + 3, cam_y + 6, -16, 16))
    for x in (-ix + 2, ix - 2):
        for z in (iz0 + 2, iz1 - 2):
            holder = holder.union(rod(x, DEPTH + 6, cam_y + 6, z, 6))
    parts["camera_holder"] = (holder, (0.32, 0.33, 0.36), "printed camera holder; posts set the distance")
    # Electronics bay above the cooler: the Pi 3A+ (from its drawing) and the H-bridge (placeholder).
    ez0 = 45
    bay = box(-75, 75, -170, -10, ez0, ez0 + 60).cut(box(-72, 72, -167, -13, ez0 + 3, ez0 + 61))
    parts["electronics_bay"] = (bay, (0.3, 0.3, 0.33, 0.6), "printed bay, open on top for now")
    pi = box(-70, -5, -100, -44, ez0 + 6, ez0 + 7.4)
    for x, y in ((-66.5, -96.5), (-8.5, -96.5), (-66.5, -47.5), (-8.5, -47.5)):
        pi = pi.cut(cq.Workplane().add(cq.Solid.makeCylinder(1.375, 3, cq.Vector(x, y, ez0 + 5), cq.Vector(0, 0, 1))))
    pi = pi.union(box(-62.5, -12.5, -50, -45, ez0 + 7.4, ez0 + 15.9))   # 40-pin header, 8.5 tall
    pi = pi.union(box(-14, -1, -73, -60, ez0 + 7.4, ez0 + 14.5))        # USB-A, 7.1 tall, past the edge
    parts["pi_3a"] = (pi, (0.1, 0.5, 0.2), "Raspberry Pi 3A+ (from its drawing)")
    parts["h_bridge"] = (box(10, 60, -100, -50, ez0 + 6, ez0 + 31), (0.75, 0.2, 0.2), "BTS7960 H-bridge (placeholder, about 50 x 50)")
    return parts


def export(parts, cut=False):
    """STLs and an OpenSCAD file that colours them; with cut, one cut down the middle to show the stack."""
    OUT.mkdir(exist_ok=True)
    lines = []
    for name, (shape, colour, _) in parts.items():
        path = OUT / f"{name}.stl"
        cq.exporters.export(shape, str(path), tolerance=0.05, angularTolerance=0.2)
        c = ", ".join(f"{v:.2f}" for v in colour)
        lines.append(f'color([{c}]) import("{path.name}");')
    body = "\n".join(lines)
    (OUT / "cell.scad").write_text(body + "\n")
    # A slab through the middle, x from -1 to 12: each part cut on its own so it keeps its colour.
    slab = "translate([-1, -500, -500]) cube([13, 1000, 1000]);"
    cut = [f'color([{", ".join(f"{v:.2f}" for v in colour)}]) intersection() {{ {slab} import("{name}.stl"); }}'
           for name, (_, colour, _) in parts.items()]
    (OUT / "cell_cut.scad").write_text("\n".join(cut) + "\n")


def render(scad, png, camera, size=(1400, 1100), full=False, fit=False):
    more = (["--render", "--backend=manifold"] if full else []) + (["--viewall", "--autocenter"] if fit else [])
    r = subprocess.run([OPENSCAD, *more, "-o", str(OUT / png), f"--imgsize={size[0]},{size[1]}", f"--camera={camera}",
                        "--colorscheme=Tomorrow", "--projection=p", str(OUT / scad)], capture_output=True, text=True)
    bad = [l for l in r.stderr.splitlines() if any(w in l for w in ("ERROR", "NotManifold", "not closed", "Can't open"))]
    if r.returncode or bad:
        raise SystemExit(f"{png}: {bad or r.stderr[-400:]}")


PRINTED = {"clamp": "ASA: it touches the cooler's warm base", "chamber": "PLA or ASA, black",
           "window_ring": "PLA, black", "camera_holder": "PLA", "electronics_bay": "PLA"}


def parts_sheet(parts):
    """Each printed part on its own, in one picture, with its size."""
    from PIL import Image, ImageDraw, ImageFont
    tiles = []
    for name, material in PRINTED.items():
        (OUT / f"part_{name}.scad").write_text(f'color([0.55, 0.57, 0.62]) import("{name}.stl");\n')
        bb = parts[name][0].val().BoundingBox()
        render(f"part_{name}.scad", f"part_{name}.png", "0,0,0,62,0,215,500", (700, 560), fit=True)
        tile = Image.open(OUT / f"part_{name}.png").convert("RGB")
        d = ImageDraw.Draw(tile)
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26)
        small = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 20)
        d.text((20, 16), name.replace("_", " "), fill=(20, 20, 20), font=font)
        d.text((20, 50), f"{bb.xlen:.0f} wide x {bb.zlen:.0f} tall x {bb.ylen:.0f} deep mm", fill=(70, 70, 70), font=small)
        d.text((20, 76), material, fill=(70, 70, 70), font=small)
        tiles.append(tile)
    sheet = Image.new("RGB", (700 * 3, 560 * 2), "white")
    for k, tile in enumerate(tiles):
        sheet.paste(tile, ((k % 3) * 700, (k // 3) * 560))
    sheet.save(OUT / "printed_parts.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--plate", type=float, default=80.0, help="plate's side, mm")
    args = ap.parse_args()
    parts = build(args.plate)
    export(parts)
    # camera = eye x,y,z, centre x,y,z
    render("cell.scad", "front.png", "300,430,160,0,-30,-25")
    render("cell.scad", "back.png", "-380,-560,220,0,-60,-10")
    render("cell_cut.scad", "cut.png", "560,-30,-10,0,-30,-10", full=True)
    parts_sheet(parts)
    for name, (_, _, what) in parts.items():
        print(f"{name:16} {what}")
    print(f"pictures in {OUT}")


if __name__ == "__main__":
    main()
