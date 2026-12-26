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
import json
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
CAM_Y = 0.0          # set by build(): where the camera's board sits


def lens_distance(p):
    """How far the lens tip stands from the plate so the plate fills the picture's height, mm. Camera Module 3
    standard sees about 41 degrees high (Raspberry Pi's figure, about 0.75 of the distance); it focuses from about
    100 mm. A 10 mm margin round the plate."""
    return max(100.0, (p + 10) / 0.75)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane().box(x1 - x0, y1 - y0, z1 - z0).translate(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def rod(x, y0, y1, z, d):
    return cq.Workplane().add(cq.Solid.makeCylinder(d / 2, y1 - y0, cq.Vector(x, y0, z), cq.Vector(0, 1, 0)))


POST_D, POST_FLAT = 8.0, 1.0     # a D-shaped post: 8 mm round with a 1 mm flat, so nothing on it can turn
# Camera Module 3's M2 holes, in its own drawing's frame, and its lens centre.
CAM_HOLES = ((2.0, 2.0), (14.5, 2.0), (2.0, 23.0), (14.5, 23.0))
LENS_XY = (14.4, 12.5)


def d_rod(y0, y1, z, d=POST_D, flat=POST_FLAT, x=0.0):
    """A D-shaped rod along y, its flat on top."""
    return rod(x, y0, y1, z, d).cut(box(x - d, x + d, y0 - 1, y1 + 1, z + d / 2 - flat, z + d))


def camera_standin(cam_y):
    """Camera Module 3 as three boxes, measured off Raspberry Pi's file: board, lens housing, lens. For the web model."""
    local = box(0, 23.86, 0, 25, -0.7, 0).union(box(9, 19.8, 7.1, 17.9, -5.55, -0.7)).union(
        cq.Workplane().add(cq.Solid.makeCylinder(4.25, 4.65, cq.Vector(*LENS_XY, -7.65), cq.Vector(0, 0, 1))))
    return local.translate((-LENS_XY[0], -LENS_XY[1], 0)).rotate((0, 0, 0), (1, 0, 0), -90).translate((0, cam_y, 0))


def camera_post(top, cam_y):
    """The stick holder's idea, turned to the camera: one D-shaped post standing out of the chamber's top, and a
    carriage that slides along it. The carriage's collar has a slit; a small hose clamp squeezes it shut on the post.
    The flat stops it turning, so the picture never rotates; a stop ring behind it marks the distance, so it goes
    back to the same place after the camera comes off."""
    zp = top + 10
    post = d_rod(DEPTH - 18, cam_y + 60, zp)
    socket = box(-12, 12, DEPTH - 22, DEPTH + 6, top, zp + 9).cut(d_rod(DEPTH - 19, DEPTH + 7, zp, POST_D + 0.3, POST_FLAT - 0.15))
    socket = socket.cut(box(-0.75, 0.75, DEPTH - 23, DEPTH + 7, zp, zp + 10))             # slit: it clamps too
    collar_y0, collar_y1 = cam_y - 12, cam_y + 14
    collar = cq.Workplane().add(cq.Solid.makeCylinder(9, collar_y1 - collar_y0, cq.Vector(0, collar_y0, zp), cq.Vector(0, 1, 0)))
    collar = collar.cut(d_rod(collar_y0 - 1, collar_y1 + 1, zp, POST_D + 0.3, POST_FLAT - 0.15))
    collar = collar.cut(box(-0.75, 0.75, collar_y0 - 1, collar_y1 + 1, zp, zp + 10))     # slit along the top
    band = (cam_y - 4, cam_y + 5)
    collar = collar.cut(rod(0, band[0], band[1], zp, 30).cut(rod(0, band[0] - 1, band[1] + 1, zp, 16.6)))   # seat for the clamp
    # Arm down to the pad, and the pad the camera screws to, with stand-offs that clear its back.
    arm = box(-4, 4, cam_y + 3, cam_y + 11, 12, zp - 7)
    pad = box(-15.5, 10.5, cam_y + 3, cam_y + 6, -13.5, 13.5)
    for hx, hy in CAM_HOLES:
        x, z = hx - LENS_XY[0], -(hy - LENS_XY[1])
        pad = pad.union(rod(x, cam_y + 0.3, cam_y + 3, z, 4.2)).cut(rod(x, cam_y, cam_y + 7, z, 1.8))   # M2 screws thread in
    carriage = collar.union(arm).union(pad)
    stop = cq.Workplane().add(cq.Solid.makeCylinder(8, 6, cq.Vector(0, collar_y1 + 0.5, zp), cq.Vector(0, 1, 0)))
    stop = stop.cut(d_rod(collar_y1, collar_y1 + 7, zp, POST_D + 0.3, POST_FLAT - 0.15)).cut(box(-0.75, 0.75, collar_y1, collar_y1 + 7, zp - 10, zp))
    clamp_band = rod(0, band[0] + 0.5, band[1] - 0.5, zp, 20).cut(rod(0, band[0], band[1], zp, 17))
    clamp_band = clamp_band.union(box(-4, 4, band[0] + 0.5, band[1] - 0.5, zp + 9, zp + 14))
    return {
        "camera_post": (post, (0.7, 0.72, 0.75), "8 mm D-shaft, bought (or printed in ASA); its flat stops twisting"),
        "post_socket": (socket, (0.32, 0.33, 0.36), "printed socket on the chamber's top; slit, so a screw can pinch the post"),
        "camera_carriage": (carriage, (0.32, 0.33, 0.36), "printed carriage: slit collar, arm, and the pad the camera screws to"),
        "stop_ring": (stop, (0.85, 0.45, 0.2), "printed stop ring: marks the distance, so it comes back the same"),
        "hose_clamp": (clamp_band, (0.25, 0.45, 0.7), "small hose clamp, squeezes the collar onto the post"),
    }


# Arctic Freezer 36, from Arctic's drawing (ACFRE00121A): 126 wide, 159 from the base to the top of the fins,
# 104 across its two fans; the fins start about 45 mm from the base. The base's size is not on the drawing.
F36_W, F36_TOP, F36_FINS_FROM, F36_DEEP, FAN_T = 126.0, 159.0, 45.0, 104.0, 25.0
PITCH = 130.0        # cells side by side: the cooler's 126 mm, and a little air
T_BIG = 6.35         # 1/4 in, for a plate over several modules, to spread the cold between them


def cold_cell(cx, cz, back, span):
    """One cold cell centred at (cx, cz) on the plate's back: module, cooler, clamp, screws. Upright, so the heat
    pipes run level, as they do in a PC; the fans blow up, like a chimney."""
    bx, by, bz = BASE
    base_back = back - by
    out = {"peltier": box(cx - TEC / 2, cx + TEC / 2, back, back + TEC_T, cz - TEC / 2, cz + TEC / 2),
           "cooler_base": box(cx - bx / 2, cx + bx / 2, base_back, back, cz - bz / 2, cz + bz / 2)}
    fin_y0, fin_y1 = back - F36_TOP, back - F36_FINS_FROM
    pipes = cq.Workplane()
    for x in (-15, -5, 5, 15):
        pipes = pipes.union(rod(cx + x, fin_y0 + 3, base_back, cz, 6))
    out["heat_pipes"] = pipes
    fin_h = F36_DEEP - 2 * FAN_T          # the fins' depth along the air
    fins = cq.Workplane()
    for k in range(int((fin_y1 - fin_y0) / 2.5)):
        y = fin_y0 + k * 2.5
        fins = fins.union(box(cx - F36_W / 2, cx + F36_W / 2, y, y + 0.5, cz - fin_h / 2, cz + fin_h / 2))
    out["fins"] = fins
    fans = cq.Workplane()
    fy = (fin_y0 + fin_y1) / 2
    for z0 in (cz - fin_h / 2 - FAN_T, cz + fin_h / 2):
        f = box(cx - 60, cx + 60, fy - 57, fy + 57, z0, z0 + FAN_T)
        f = f.cut(cq.Workplane().add(cq.Solid.makeCylinder(56, FAN_T + 2, cq.Vector(cx, fy, z0 - 1), cq.Vector(0, 0, 1))))
        f = f.union(cq.Workplane().add(cq.Solid.makeCylinder(20, FAN_T, cq.Vector(cx, fy, z0), cq.Vector(0, 0, 1))))
        fans = fans.union(f)
    out["fans"] = fans
    # Printed clamp: a frame round the base, as wide as the cell's share of the plate; bars behind catch the base.
    c = span / 2 - 2
    clamp = box(cx - c, cx + c, base_back - 3, back, cz - c, cz + c)
    clamp = clamp.cut(box(cx - bx / 2 - 0.5, cx + bx / 2 + 0.5, base_back - 4, back + 1, cz - bz / 2 - 0.5, cz + bz / 2 + 0.5))
    clamp = clamp.cut(box(cx - bx / 2 - 0.5, cx + bx / 2 + 0.5, base_back - 4, back + 1, cz - 8, cz + 8))   # heat pipes pass
    clamp = clamp.cut(box(cx - bx / 2 + 4, cx + bx / 2 - 4, base_back - 4, base_back + 0.01, cz - bz / 2 + 4, cz + bz / 2 - 4))
    screws = cq.Workplane()
    d = span / 2 - make_plate.INSET
    for x, z in ((cx + a, cz + b) for a in (-d, d) for b in (-d, d)):
        clamp = clamp.cut(rod(x, base_back - 4, back + 1, z, 4.0))   # heat-set inserts
        screws = screws.union(rod(x, base_back + 2, 0, z, 3)).union(rod(x, 0, 2, z, 5.5))
    out["clamp"], out["nylon_screws"] = clamp, screws
    return out


def build(p, mount="post", cells=1):
    """Every part: name -> (shape, colour, what it is). A cells x cells grid of cold cells behind one plate of side p."""
    h = p / 2
    parts = {}
    t = T if cells == 1 else T_BIG
    holes = make_plate.holes(p, cells)
    centres = make_plate.centres(p, cells)
    span = p / cells                         # each cell's share of the plate
    back = -t - TEC_T                        # back of the modules
    # The plate, in the plane of the wall's face.
    plate = box(-h, h, -t, 0, -h, h).edges("|Y").fillet(make_plate.CORNER)
    for x, z in holes:
        plate = plate.cut(rod(x, -t - 1, 1, z, make_plate.HOLE))
    parts["plate"] = (plate, (0.08, 0.08, 0.09), f"black anodized plate, {t:.3g} mm, made by SendCutSend")
    foam = box(-h, h, back, -t, -h, h)
    for cx, cz in centres:
        foam = foam.cut(box(cx - TEC / 2 - 1, cx + TEC / 2 + 1, back - 1, 0, cz - TEC / 2 - 1, cz + TEC / 2 + 1))
    for x, z in holes:
        foam = foam.cut(rod(x, back - 1, 0, z, 6))
    parts["foam"] = (foam, (0.85, 0.75, 0.35), "closed-cell foam, cut to fit")
    each = {k: cq.Workplane() for k in ("peltier", "cooler_base", "heat_pipes", "fins", "fans", "clamp", "nylon_screws")}
    for cx, cz in centres:
        for k, shape in cold_cell(cx, cz, back, span).items():
            each[k] = each[k].union(shape)
    n = len(centres)
    parts["peltier"] = (each["peltier"], (0.93, 0.93, 0.9), "TEC1-12706" + (f", {n} of them" if n > 1 else ""))
    parts["cooler_base"] = (each["cooler_base"], (0.78, 0.45, 0.25), "Arctic Freezer 36 base (size to measure)")
    parts["heat_pipes"] = (each["heat_pipes"], (0.78, 0.45, 0.25), "Freezer 36 heat pipes (drawn simply)")
    parts["fins"] = (each["fins"], (0.75, 0.77, 0.8), "Freezer 36 fins: 126 wide, ends 159 from the base (Arctic's drawing)")
    parts["fan_120"] = (each["fans"], (0.2, 0.2, 0.22), "Freezer 36's two 120 mm fans, blowing up through the fins")
    parts["clamp"] = (each["clamp"], (0.32, 0.33, 0.36), "printed clamp, ASA, one per cell")
    parts["nylon_screws"] = (each["nylon_screws"], (0.95, 0.95, 0.92), "M3 nylon screws")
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
    global CAM_Y
    CAM_Y = cam_y = lens_distance(p) + 7.65
    if (VENDOR / "Camera_module_3_std_model_simple.stp").exists():
        cam = cq.importers.importStep(str(VENDOR / "Camera_module_3_std_model_simple.stp"))
        cam = cam.translate((-lens_x, -lens_y, 0)).rotate((0, 0, 0), (1, 0, 0), -90).translate((0, cam_y, 0))
    else:
        cam = box(-12, 12, cam_y - 10, cam_y + 2.6, -12, 12)
    parts["camera"] = (cam, (0.25, 0.55, 0.35), "Pi Camera Module 3 (Raspberry Pi's model)")
    if mount == "frame":
        # A frame on four posts, two bars to the middle, and a pad the camera screws to. Solid, but the distance is fixed.
        holder = box(-ix + 2 - 4, ix - 2 + 4, cam_y + 3, cam_y + 6, iz0 + 2 - 4, iz1 - 2 + 4).cut(box(-ix + 6, ix - 6, cam_y, cam_y + 7, iz0 + 6, iz1 - 6))
        holder = holder.union(box(-ix + 2, ix - 2, cam_y + 3, cam_y + 6, -3, 3)).union(box(-3, 3, cam_y + 3, cam_y + 6, iz0 + 2, iz1 - 2))
        holder = holder.union(box(-16, 16, cam_y + 3, cam_y + 6, -16, 16))
        for x in (-ix + 2, ix - 2):
            for z in (iz0 + 2, iz1 - 2):
                holder = holder.union(rod(x, DEPTH + 6, cam_y + 6, z, 6))
        parts["camera_holder"] = (holder, (0.32, 0.33, 0.36), "printed camera frame on four posts; the posts set the distance")
    else:
        parts.update(camera_post(iz1 + WALL, cam_y))
    # Electronics bay above the coolers: the Pi 3A+ (from its drawing) and one motor driver per cell (placeholders).
    # The 12 V supply stays outside, on the floor or behind: it is wired to the mains.
    top_fans = max(cz for _, cz in centres) + (F36_DEEP - 2 * FAN_T) / 2 + FAN_T
    ez0 = max(iz1 + WALL, top_fans) + 8
    bw = max(150.0, p) / 2
    bay = box(-bw, bw, -180, -10, ez0, ez0 + 60).cut(box(-bw + 3, bw - 3, -177, -13, ez0 + 3, ez0 + 61))
    parts["electronics_bay"] = (bay, (0.3, 0.3, 0.33, 0.6), "printed bay, open on top for now")
    px = -bw + 5
    pi = box(px, px + 65, -100, -44, ez0 + 6, ez0 + 7.4)
    for x, y in ((3.5, -96.5), (61.5, -96.5), (3.5, -47.5), (61.5, -47.5)):
        pi = pi.cut(cq.Workplane().add(cq.Solid.makeCylinder(1.375, 3, cq.Vector(px + x, y, ez0 + 5), cq.Vector(0, 0, 1))))
    pi = pi.union(box(px + 7.5, px + 57.5, -50, -45, ez0 + 7.4, ez0 + 15.9))   # 40-pin header, 8.5 tall
    pi = pi.union(box(px + 56, px + 69, -73, -60, ez0 + 7.4, ez0 + 14.5))      # USB-A, 7.1 tall, past the edge
    parts["pi_3a"] = (pi, (0.1, 0.5, 0.2), "Raspberry Pi 3A+ (from its drawing)")
    drivers = cq.Workplane()
    for k in range(len(centres)):
        x0 = px + 75 + (k % 4) * 52
        y0 = -170 + (k // 4) * 60
        drivers = drivers.union(box(x0, x0 + 45, y0, y0 + 55, ez0 + 3, ez0 + 23))
    parts["h_bridge"] = (drivers, (0.75, 0.2, 0.2), "Cytron MD13S driver, one per cell (size to measure)")
    return parts


# For the 3D page: which group each part is in, and where it moves when the rig is pulled apart (mm, x y z).
GROUPS = {
    "Cold stack": {"plate": (0, 30, 0), "peltier": (0, 12, 0), "foam": (0, 20, 0), "clamp": (0, 0, 0), "nylon_screws": (0, 55, 0)},
    "Cooler": {"cooler_base": (0, -15, 0), "heat_pipes": (0, -15, 0), "fins": (0, -40, 0), "fan_120": (0, -40, -50)},
    "Chamber": {"chamber": (0, 80, 0), "light_strips": (0, 80, 0), "window": (0, 120, 0), "window_ring": (0, 140, 0), "sht45": (-40, 80, 0)},
    "Mist": {"water_cup": (0, 80, -70), "mister": (0, 80, -55), "fan_40": (0, 80, -70), "desiccant": (40, 80, -70)},
    "Camera": {"camera": (0, 200, -20), "camera_post": (0, 150, 20), "post_socket": (0, 120, 10), "camera_carriage": (0, 200, 20),
               "stop_ring": (0, 230, 20), "hose_clamp": (0, 200, 45), "camera_holder": (0, 200, 0)},
    "Electronics": {"electronics_bay": (0, 0, 60), "pi_3a": (0, 0, 110), "h_bridge": (0, 0, 110)},
}
PLACEHOLDER = {"cooler_base", "heat_pipes", "mister", "fan_40", "h_bridge"}


def export(parts, cut=False):
    """STLs and an OpenSCAD file that colours them; with cut, one cut down the middle to show the stack."""
    OUT.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, (shape, colour, _) in parts.items():
        path = OUT / f"{name}.stl"
        cq.exporters.export(shape, str(path), tolerance=0.05, angularTolerance=0.2)
        c = ", ".join(f"{v:.2f}" for v in colour)
        lines.append(f'color([{c}]) import("{path.name}");')
    body = "\n".join(lines)
    (OUT / "cell.scad").write_text(body + "\n")
    # The whole rig as one coloured model, for a 3D viewer (glTF) and for CAD programs (STEP).
    def assembly(light):
        rig = cq.Assembly(name="frost_cell")
        for name, (shape, colour, _) in parts.items():
            solids = shape.solids().vals()
            if light and name == "camera":   # Raspberry Pi's file is 30 MB of detail; the web model gets a stand-in
                shape = camera_standin(CAM_Y)
            rig.add(shape, name=name, color=cq.Color(*colour[:3], colour[3] if len(colour) > 3 else 1.0))
        return rig
    assembly(True).export(str(OUT / "frost_cell.glb"), tolerance=0.2, angularTolerance=0.4)
    assembly(False).export(str(OUT / "frost_cell.step"))
    listed = [{"name": n, "label": n.replace("_", " "), "group": g, "what": parts[n][2], "apart": v, "placeholder": n in PLACEHOLDER}
              for g, members in GROUPS.items() for n, v in members.items() if n in parts]
    (OUT / "frost_cell_parts.json").write_text(json.dumps(listed, indent=1))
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
           "window_ring": "PLA, black", "camera_carriage": "PLA or ASA", "post_socket": "PLA or ASA",
           "stop_ring": "PLA", "electronics_bay": "PLA"}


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
    sheet = Image.new("RGB", (700 * 3, 560 * math.ceil(len(tiles) / 3)), "white")
    for k, tile in enumerate(tiles):
        sheet.paste(tile, ((k % 3) * 700, (k // 3) * 560))
    sheet.save(OUT / "printed_parts.png")


def main():
    global OUT
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cells", type=int, default=1, help="a cells x cells grid of cold cells behind one plate")
    ap.add_argument("--plate", type=float, help="plate's side, mm: 80 for one cell, else cells x 130")
    ap.add_argument("--camera-mount", choices=("post", "frame"), default="post", help="one D-shaped post with a sliding carriage, or a frame on four posts")
    args = ap.parse_args()
    plate = args.plate or (80.0 if args.cells == 1 else args.cells * PITCH)
    OUT = HERE / "out" / (f"{args.cells}x{args.cells}" if args.cells > 1 else "1-cell")
    parts = build(plate, args.camera_mount, args.cells)
    export(parts)
    k = (plate + 160) / 240          # pull the views back for bigger rigs
    view = lambda *v: ",".join(f"{a * k:.0f}" for a in v[:3]) + "," + ",".join(f"{a * k:.0f}" for a in v[3:])
    render("cell.scad", "front.png", view(300, 430 + CAM_Y, 160, 0, -30, -25))
    render("cell.scad", "back.png", view(-380, -560, 220, 0, -60, -10))
    render("cell_cut.scad", "cut.png", view(560 + CAM_Y, -30, -10, 0, -30 + CAM_Y / 3, -10), full=True)
    parts_sheet(parts)
    for name, (_, _, what) in parts.items():
        print(f"{name:16} {what}")
    print(f"pictures in {OUT}")


if __name__ == "__main__":
    main()
