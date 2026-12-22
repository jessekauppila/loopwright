"""The frost cartridge, and the pieces built from it: one plate held by an 80/20 frame, cartridges sprung against
its back, and a chamber that bolts on in front as its own unit.

    ~/.venvs/cad/bin/python hardware/frost-rig/modules.py            every layout, into out/modules/
    ~/.venvs/cad/bin/python hardware/frost-rig/modules.py --only desk

The cartridge is one part that works everywhere: a 40 mm water block and a Peltier module in a printed ASA frame,
foam round the module, and four springs on screws between the frame and a carrier that bolts to two 80/20 rails.
The Peltier's cold face stands at the front; whatever is put in front of it, the springs press it on evenly, and
make up for the printed frame creeping under load.

  module   the cartridge on its own: an 80 mm tile screwed to its front (plate-80mm.dxf), no frame
  desk     the first test, a small copy of the final piece: one cartridge behind a 160 mm plate in an 80/20 frame,
           the chamber unit in front, the camera on a square post, pump and radiator behind
  grid     four cartridges behind one 300 mm plate
  scatter  six cartridges behind one 440 x 360 mm plate, at uneven places: rails slide up and down, cartridges
           slide along them, and the plate needs no holes where they sit

The plate is held only at its border, with nylon screws into the front slots of a rectangle of 80/20 behind it,
standing off the frame on small printed pads, so its face is clean and no warm metal touches it: aluminium
clamped to aluminium round the border would leak in more heat than a Peltier module pulls out (rough estimate). The chamber is a separate unit: walls that slide over the outside of that rectangle and screw into its
side slots, with LED channels, a gutter, a mist inlet, a humidity sensor and a window; it comes off without
touching the plate or the cartridges.

Placeholders: the water block (40 x 40 x 12, the usual size), pump, radiator, mist unit, springs, and the 80/20
profile (1010, 1 inch, until Jesse confirms his). x right, y toward the viewer, z up; the plate's face is at
y = 0. Millimetres.
"""
import argparse
import json

import cadquery as cq

import cell
from cell import box, rod, make_plate

RAIL = 25.4          # 80/20 1010: 1 inch square (assumed; Jesse's profile not confirmed)
SLOT = 6.5
T_TILE, T_PLATE = cell.T, cell.T_BIG          # 1/8 in tile on a lone cartridge, 1/4 in for a plate the springs push on
TEC, TEC_T = cell.TEC, cell.TEC_T
FOOT = 80.0                                    # a cartridge's outline, and the lone tile
BLOCK, BLOCK_T = 40.0, 12.0
LIP = 2.0                                      # frame's lip behind the block
FRAME_T = BLOCK_T + LIP                        # cartridge frame, front to back
GAP = 4.0                                      # springs' visible gap between the frame and the carrier, on a lone tile
STANDOFF = 5.0                                 # the plate stands off the frame on printed pads: no metal touches it
CARRIER_T = RAIL - TEC_T - FRAME_T - GAP       # so the carrier's back sits on the rails, in the perimeter's depth
SPRINGS = ((-31, -12), (-31, 12), (31, -12), (31, 12))
RAIL_IN = FOOT / 2 - RAIL / 2                  # rails' centres above and below a cartridge row: inside its outline
DEPTH = cell.DEPTH                             # chamber, plate to window
OUT = cell.HERE / "out" / "modules"
COL = {"plate": (0.08, 0.08, 0.09), "peltier": (0.93, 0.93, 0.9), "foam": (0.85, 0.75, 0.35), "asa": (0.32, 0.33, 0.36),
       "screws": (0.95, 0.95, 0.92), "block": (0.72, 0.74, 0.78), "spring": (0.85, 0.6, 0.3), "rail": (0.62, 0.64, 0.68),
       "tube": (0.55, 0.75, 0.95, 0.75), "pump": (0.25, 0.45, 0.7), "fins": (0.75, 0.77, 0.8), "glass": (0.7, 0.85, 0.95, 0.3),
       "led": (1.0, 0.85, 0.4), "mist": (0.85, 0.9, 1.0), "chamber": (0.25, 0.26, 0.28), "cam": (0.1, 0.45, 0.2)}


def extrusion(axis, a0, a1, c1, c2):
    """A length of 1010 along axis ('x', 'y' or 'z') from a0 to a1, centred at (c1, c2) on the other two axes
    (x: y, z; y: x, z; z: x, y), with a slot down each face (drawn simply)."""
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


def cyl(r, length, at, axis):
    return cq.Workplane().add(cq.Solid.makeCylinder(r, length, cq.Vector(*at), cq.Vector(*axis)))


def cartridge(cx, cz, pf, sprung=True):
    """One cartridge whose Peltier's cold face is at y = pf, centred at (cx, cz). Parts by kind."""
    h = FOOT / 2
    yp = pf - TEC_T                  # Peltier's back, block's front, frame's front
    yb = yp - FRAME_T                # frame's back
    out = {"peltier": box(cx - TEC / 2, cx + TEC / 2, yp, pf, cz - TEC / 2, cz + TEC / 2)}
    i = h - make_plate.INSET
    corners = [(cx + a, cz + c) for a in (-i, i) for c in (-i, i)]
    foam = box(cx - h, cx + h, yp, pf, cz - h, cz + h).cut(box(cx - TEC / 2 - 1, cx + TEC / 2 + 1, yp - 1, pf + 1, cz - TEC / 2 - 1, cz + TEC / 2 + 1))
    o = BLOCK / 2 + 0.5
    frame = box(cx - h, cx + h, yb, yp, cz - h, cz + h).cut(box(cx - o, cx + o, yb + LIP, yp + 1, cz - o, cz + o))
    frame = frame.cut(box(cx - 15, cx + 15, yb - 1, yb + LIP + 1, cz - 15, cz + 15))            # the barbs pass the lip
    for x, z in corners:                     # a lone tile screws in here, from the front, into heat-set inserts
        foam = foam.cut(rod(x, yp - 1, pf + 1, z, 6))
        frame = frame.cut(rod(x, yb + 4, yp + 1, z, 4.0))
    block = box(cx - BLOCK / 2, cx + BLOCK / 2, yp - BLOCK_T, yp, cz - BLOCK / 2, cz + BLOCK / 2)
    for x in (cx - 8, cx + 8):
        block = block.union(rod(x, yp - BLOCK_T - 16, yp - BLOCK_T, cz, 8))                   # barbs, out the back
    out.update(foam=foam, block=block)
    if sprung:
        yc = yb - GAP - STANDOFF             # carrier's front: the springs span the standoff too
        carrier = box(cx - h, cx + h, yc - CARRIER_T, yc, cz - h, cz + h).cut(box(cx - 15, cx + 15, yc - CARRIER_T - 1, yc + 1, cz - 15, cz + 15))
        springs, screws = cq.Workplane(), cq.Workplane()
        for a, c in SPRINGS:
            x, z = cx + a, cz + c
            frame = frame.cut(rod(x, yb - 1, yb + 6, z, 8.5)).cut(rod(x, yb, yp - 3, z, 4.0))  # spring pocket, insert
            carrier = carrier.cut(rod(x, yc - CARRIER_T - 1, yc + 1, z, 3.4))
            springs = springs.union(rod(x, yc, yb + 6, z, 7.5).cut(rod(x, yc - 1, yb + 7, z, 5.2)))
            screws = screws.union(rod(x, yc - CARRIER_T, yp - 4, z, 3))
        # Two 1/4-20 bolts through the carrier into T-nuts in the rails behind; low heads, in the springs' gap.
        for s, tx in ((1, cx - 27), (-1, cx + 27)):
            carrier = carrier.cut(rod(tx, yc - CARRIER_T - 1, yc + 1, cz + s * RAIL_IN, 6.6))
            screws = screws.union(rod(tx, yc - CARRIER_T - 8, yc + 2.5, cz + s * RAIL_IN, 6.3))
        out.update(carrier=carrier, springs=springs, spring_screws=screws)
    out["cartridge_frame"] = frame
    return out


def plate(w, hgt, t, holes):
    p = box(-w / 2, w / 2, -t, 0, -hgt / 2, hgt / 2).edges("|Y").fillet(make_plate.CORNER)
    for x, z in holes:
        p = p.cut(rod(x, -t - 1, 1, z, make_plate.HOLE if t < 5 else 6.6))
    return p


def border_holes(w, hgt):
    """Where the plate screws into the perimeter's front slots: the slot centres, about every 100 mm."""
    e = RAIL / 2
    out = []
    for z in (-hgt / 2 + e, hgt / 2 - e):
        n = max(2, round((w - 2 * e) / 100) + 1)
        out += [(-w / 2 + e + k * (w - 2 * e) / (n - 1), z) for k in range(n)]
    for x in (-w / 2 + e, w / 2 - e):
        n = max(2, round((hgt - 2 * e) / 100) + 1)
        out += [(x, -hgt / 2 + e + k * (hgt - 2 * e) / (n - 1)) for k in range(1, n - 1)]
    return out


def frame(w, hgt, pf, rows, z_floor, feet_front):
    """The perimeter rectangle behind the plate's border, two uprights behind its sides, rails for each cartridge
    row between the uprights, and feet."""
    e = RAIL / 2
    pf -= STANDOFF                           # the frame's front face, behind the plate's pads
    yp, yr = pf - e, pf - RAIL - e           # perimeter's centre plane; uprights' and rails' centre plane
    f = cq.Workplane()
    for z in (-hgt / 2 + e, hgt / 2 - e):
        f = f.union(extrusion("x", -w / 2, w / 2, yp, z))
    for x in (-w / 2 + e, w / 2 - e):
        f = f.union(extrusion("z", -hgt / 2 + RAIL, hgt / 2 - RAIL, x, yp))
        f = f.union(extrusion("z", z_floor, hgt / 2, x, yr))
        f = f.union(extrusion("y", pf - 3 * RAIL - 200, feet_front, x, z_floor - e))
    for z in sorted({round(r + s * RAIL_IN, 3) for r in rows for s in (-1, 1)}):
        f = f.union(extrusion("x", -w / 2 + RAIL, w / 2 - RAIL, yr, z))
    return f


def water(barbs, pf, z_floor, x_mid, rad_w=140):
    """Supply and return pipes behind each row, risers in the middle down to a pump and radiator on the feet."""
    pf -= STANDOFF
    y_sup, y_ret = pf - 2 * RAIL - 12, pf - 2 * RAIL - 28
    tubes, rows = cq.Workplane(), {}
    for cx, cz, y_barb in barbs:
        rows.setdefault(cz, []).append(cx)
        tubes = tubes.union(rod(cx - 8, y_sup, y_barb, cz, 8)).union(rod(cx + 8, y_ret, y_barb, cz, 8))
    rx = (x_mid - 15, x_mid + 15)
    unit_z = z_floor + 90
    for cz, xs in rows.items():
        for y, x_r, d in ((y_sup, rx[0], -8), (y_ret, rx[1], 8)):
            xa, xb = min(min(xs) + d, x_r), max(max(xs) + d, x_r)
            if xb - xa > 0.5:
                tubes = tubes.union(cyl(4, xb - xa, (xa, y, cz), (1, 0, 0)))
    top = max(rows)
    for x, y in ((rx[0], y_sup), (rx[1], y_ret)):
        tubes = tubes.union(cyl(4, top - unit_z, (x, y, unit_z), (0, 0, 1)))
    ry = pf - 2 * RAIL - 50
    radiator = box(x_mid - rad_w / 2, x_mid + rad_w / 2, ry - 52, ry, z_floor + 5, z_floor + 5 + rad_w + 20)
    pump = box(x_mid - 25, x_mid + 25, ry - 100, ry - 56, z_floor + 5, z_floor + 45)
    return tubes, pump, radiator


def chamber(w, hgt, pf):
    """The chamber unit: walls that slide over the perimeter's outside and screw into its side slots, a window in
    front. Parts by kind."""
    ox, oz, wl = w / 2 + 0.5, hgt / 2 + 0.5, 3.0
    pf -= STANDOFF
    back = pf - RAIL + 4
    shell = box(-ox - wl, ox + wl, back, DEPTH, -oz - wl, oz + wl).cut(box(-ox, ox, back - 1, DEPTH + 1, -oz, oz))
    for z in (-hgt / 4, hgt / 4):            # thumb screws into the perimeter's side slots
        shell = shell.cut(cyl(2.2, w + 2 * wl + 10, (-ox - wl - 5, pf - RAIL / 2, z), (1, 0, 0)))
    for s in (-1, 1):                        # lips that hide the LED strips from the camera
        shell = shell.union(box(*sorted((s * ox, s * (ox - 14))), 14, 16, -oz, oz))
    gutter = box(-ox, ox, 0, 14, -oz, -oz + 8).cut(box(-ox + 2, ox - 2, 2, 12, -oz + 2, -oz + 9))
    shell = shell.union(gutter).cut(cyl(2.5, 10, (ox - 10, 7, -oz - wl - 2), (0, 0, 1)))       # drain
    mz = -oz + 35
    inlet = cyl(11, 22, (-ox - wl - 19, 32, mz), (1, 0, 0)).cut(cyl(9, 30, (-ox - wl - 25, 32, mz), (1, 0, 0)))
    shell = shell.union(inlet).cut(cyl(9, 2 * wl + 2, (-ox - wl - 1, 32, mz), (1, 0, 0)))
    leds = cq.Workplane()
    for s in (-1, 1):
        leds = leds.union(box(*sorted((s * ox, s * (ox - 10))), 3, 13, -oz + 12, oz - 12))
    window = box(-ox - wl, ox + wl, DEPTH, DEPTH + 3, -oz - wl, oz + wl)
    ring = box(-ox - wl, ox + wl, DEPTH + 3, DEPTH + 6, -oz - wl, oz + wl).cut(box(-ox + 6, ox - 6, DEPTH, DEPTH + 7, -oz + 6, oz - 6))
    mist = box(-ox - wl - 19 - 70, -ox - wl - 19, 2, 62, -oz - wl, -oz - wl + 85)
    sht = box(ox - 4.5, ox, 22, 39.8, oz - 32, oz - 6.6)
    return {"chamber": shell, "led_channels": leds, "window": window, "window_ring": ring, "mist_unit": mist, "sht45": sht}


CART = {"peltier": ("peltier", "TEC1-12706"), "foam": ("foam", "closed-cell foam round the module"),
        "block": ("block", "40 mm aluminium water block, barbs out the back (placeholder)"),
        "cartridge_frame": ("asa", "printed ASA cartridge frame: holds the block, heat-set inserts for a tile or the springs"),
        "springs": ("spring", "four compression springs (placeholder): they set the pressure on the Peltier"),
        "spring_screws": ("screws", "M3 screws through the springs, and two 1/4-20 bolts into the rails"),
        "carrier": ("asa", "printed carrier: bolts to two rails with T-nuts, slides along them")}


def layout(name):
    """Parts of one layout: name -> (shape, colour, what it is)."""
    parts = {}
    if name == "module":
        got = cartridge(0, 0, -T_TILE, sprung=False)
        i = FOOT / 2 - make_plate.INSET
        tile = plate(FOOT, FOOT, T_TILE, [(a, c) for a in (-i, i) for c in (-i, i)])
        screws = cq.Workplane()
        for a in (-i, i):
            for c in (-i, i):
                screws = screws.union(rod(a, -T_TILE - TEC_T - 10, 0, c, 3)).union(rod(a, 0, 2, c, 5.5))
        parts["plate"] = (tile, COL["plate"], "80 mm black tile, 1/8 in (plate-80mm.dxf), screwed straight to the cartridge")
        parts["tile_screws"] = (screws, COL["screws"], "four M3 nylon screws into the frame's heat-set inserts")
        for k, (col, what) in CART.items():
            if k in got:
                parts[k] = (got[k], COL[col], what)
        return parts
    w, hgt, places = {"desk": (160, 160, [(0.0, 0.0)]),
                      "grid": (300, 300, [(x, z) for x in (-55.0, 55.0) for z in (-55.0, 55.0)]),
                      "scatter": (440, 360, [(-140.0, -100.0), (30.0, -100.0), (140.0, -100.0), (-60.0, 10.0),
                                             (110.0, 10.0), (-10.0, 110.0)])}[name]
    pf = -T_PLATE
    kinds = {}
    for x, z in places:
        for k, s in cartridge(x, z, pf).items():
            kinds[k] = kinds.get(k, cq.Workplane()).union(s)
    n = len(places)
    each = lambda what: what + (f", {n} of them" if n > 1 else "")
    holes = border_holes(w, hgt)
    screws, pads = cq.Workplane(), cq.Workplane()
    for x, z in holes:
        screws = screws.union(rod(x, pf - STANDOFF - 8, 0, z, 6.3)).union(rod(x, 0, 1.5, z, 11))
        pads = pads.union(rod(x, pf - STANDOFF, pf, z, 14).cut(rod(x, pf - STANDOFF - 1, pf + 1, z, 6.6)))
    parts["plate"] = (plate(w, hgt, T_PLATE, holes), COL["plate"],
                      f"{w} x {hgt} mm black plate, 1/4 in, held only at its border: no holes where the cartridges sit")
    parts["plate_screws"] = (screws, COL["screws"], f"{len(holes)} nylon 1/4-20 screws into T-nuts, round the border: steel ones would carry heat in")
    parts["plate_pads"] = (pads, COL["asa"], "printed ASA pads, 5 mm: the plate never touches the warm frame")
    for k, (col, what) in CART.items():
        parts[k] = (kinds[k], COL[col], each(what))
    z_floor = -hgt / 2 - 70
    cam_y = cell.lens_distance(w) + 7.65
    front = cam_y + 40 if name == "desk" else DEPTH + 40
    parts["frame"] = (frame(w, hgt, pf, sorted({z for _, z in places}), z_floor, front), COL["rail"],
                      "80/20 1010 (assumed): a rectangle behind the plate's border, two uprights, a rail pair per row, feet")
    tubes, pump, rad = water([(x, z, pf - TEC_T - BLOCK_T - 16) for x, z in places], pf, z_floor, 0.0, 120 if n == 1 else 240)
    parts["tubes"] = (tubes, COL["tube"], "8 mm tube: supply and return behind each row, cartridges in parallel")
    parts["pump"] = (pump, COL["pump"], "12 V pump (placeholder)")
    parts["radiator"] = (rad, COL["fins"], ("120 mm radiator and fan, from the one-module kit" if n == 1 else "240 mm radiator and two fans")
                         + " (placeholder)")
    ch = chamber(w, hgt, pf)
    parts["chamber"] = (ch["chamber"], COL["chamber"], "chamber unit: walls over the frame's outside, thumb screws into its side slots, "
                        "gutter and drain, mist inlet, lips hiding the lights" + (" (prints in sections)" if w > 240 else ""))
    parts["led_channels"] = (ch["led_channels"], COL["led"], "CRI 95 LED strip in aluminium channel, grazing the plate from the sides")
    parts["window"] = (ch["window"], COL["glass"], "3 mm acrylic window")
    parts["window_ring"] = (ch["window_ring"], COL["asa"], "printed ring holding the window")
    parts["mist_unit"] = (ch["mist_unit"], COL["mist"], "mist unit: mister in a water cup and a 40 mm fan (placeholder)")
    parts["sht45"] = (ch["sht45"], (0.15, 0.35, 0.75), "SHT45 humidity sensor")
    if name == "desk":
        e = RAIL / 2
        zf = z_floor - e
        yb = cam_y + 22
        xs = w / 2 - e
        post = extrusion("x", -xs + e, xs - e, yb, zf).union(extrusion("z", zf + e, -22, 0, yb))
        bracket = box(-e, e, cam_y + 3, yb + e, -22, -16).union(box(-14, 14, cam_y + 0.5, cam_y + 3, -22, 14))
        bracket = bracket.cut(cyl(5.5, 10, (0, cam_y - 5, 0), (0, 1, 0))).cut(cyl(3.3, 10, (0, yb, -25), (0, 0, 1)))
        parts["camera"] = (cell.camera_standin(cam_y), COL["cam"], f"Camera Module 3, lens {cell.lens_distance(w):.0f} mm from the plate")
        parts["camera_post"] = (post, COL["rail"], "80/20 1010 crossbar and post: square, so the camera can't turn")
        parts["camera_bracket"] = (bracket, COL["asa"], "printed bracket: one T-nut bolt into the post, camera on M2 screws")
    return parts


LAYOUTS = ("module", "desk", "grid", "scatter")
GROUP = {**{k: "Cartridge" for k in CART}, "plate": "Plate", "plate_screws": "Plate", "plate_pads": "Plate", "tile_screws": "Plate", "frame": "Frame",
         "tubes": "Water", "pump": "Water", "radiator": "Water",
         **{k: "Chamber" for k in ("chamber", "led_channels", "window", "window_ring", "mist_unit", "sht45")},
         "camera": "Camera", "camera_post": "Camera", "camera_bracket": "Camera"}
APART = {"plate": (0, 50, 0), "plate_screws": (0, 70, 0), "plate_pads": (0, 30, 0), "tile_screws": (0, 80, 0), "foam": (0, 15, 0), "peltier": (0, 0, 0),
         "block": (0, -25, 0), "cartridge_frame": (0, -45, 0), "springs": (0, -60, 0), "spring_screws": (0, -75, 0),
         "carrier": (0, -85, 0), "frame": (0, -110, 0), "tubes": (0, -140, 0), "pump": (0, -160, 0), "radiator": (0, -160, 0),
         "chamber": (0, 110, 0), "led_channels": (0, 110, 0), "mist_unit": (0, 110, 0), "sht45": (0, 110, 0),
         "window": (0, 150, 0), "window_ring": (0, 160, 0), "camera": (0, 220, 0), "camera_post": (0, 220, 0), "camera_bracket": (0, 220, 0)}


def render(scad, png, cam):
    r = cell.subprocess.run([cell.OPENSCAD, "-o", str(png), "--imgsize=1100,850", f"--camera={cam}", "--viewall", "--autocenter",
                             "--colorscheme=Tomorrow", "--projection=p", str(scad)], capture_output=True, text=True)
    if r.returncode or "ERROR" in r.stderr or "Can't open" in r.stderr:
        raise SystemExit(r.stderr[-500:])


def save(name, parts):
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    for old in d.glob("*.stl"):
        old.unlink()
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
                                                 "group": GROUP.get(p, "Other"), "apart": APART.get(p, (0, -40, 0))}
                                                for p, (_, _, w) in parts.items()], indent=1))
    render(d / "view.scad", d / "front.png", "0,0,0,72,0,205,0")
    # The same from the front with the chamber and plate off, to show the cartridges behind it.
    hide = {"chamber", "led_channels", "window", "window_ring", "mist_unit", "sht45", "camera", "camera_post", "camera_bracket"}
    see = [ln for ln, part in zip(lines, parts) if part not in hide | {"plate", "plate_screws", "plate_pads"}]
    (d / "open.scad").write_text("\n".join(see) + "\n")
    render(d / "open.scad", d / "open.png", "0,0,0,72,0,205,0")
    render(d / "view.scad", d / "back.png", "0,0,0,62,0,25,0")


def exploded():
    """One cartridge pulled apart along its axis, with a piece of the plate it presses on."""
    d = OUT / "exploded"
    d.mkdir(parents=True, exist_ok=True)
    got = cartridge(0, 0, -T_PLATE)
    got["plate"] = box(-60, 60, -T_PLATE, 0, -60, 60).edges("|Y").fillet(make_plate.CORNER)
    away = {"plate": 60, "foam": 30, "peltier": 14, "block": -10, "cartridge_frame": -40, "springs": -70, "spring_screws": -100, "carrier": -100}
    col = {"plate": "plate", "foam": "foam", "peltier": "peltier", "block": "block", "cartridge_frame": "asa", "springs": "spring",
           "spring_screws": "screws", "carrier": "asa"}
    lines = []
    for k, dy in away.items():
        cq.exporters.export(got[k].translate((0, dy, 0)), str(d / f"{k}.stl"), tolerance=0.05, angularTolerance=0.2)
        lines.append(f'color([{", ".join(f"{v:.2f}" for v in COL[col[k]])}]) import("{k}.stl");')
    (d / "view.scad").write_text("\n".join(lines) + "\n")
    render(d / "view.scad", OUT / "cartridge_exploded.png", "0,0,0,70,0,232,0")


def sheet():
    """The layouts side by side in one picture: the lone module, and the others with the chamber and plate off."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 30)
    out = Image.new("RGB", (550 * 2, 425 * 2), "white")
    for k, name in enumerate(LAYOUTS):
        im = Image.open(OUT / name / ("front.png" if name == "module" else "open.png")).convert("RGB").resize((550, 425))
        ImageDraw.Draw(im).text((16, 12), name, fill=(20, 20, 20), font=font)
        out.paste(im, ((k % 2) * 550, (k // 2) * 425))
    out.save(OUT / "layouts.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", choices=LAYOUTS)
    args = ap.parse_args()
    for name in [args.only] if args.only else LAYOUTS:
        parts = layout(name)
        save(name, parts)
        print(f"{name:8} {len(parts)} parts -> {OUT / name}")
    exploded()
    if not args.only:
        sheet()


if __name__ == "__main__":
    main()
