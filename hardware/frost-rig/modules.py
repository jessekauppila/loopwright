"""The frost cell and its box: one Peltier module on a water block, inside a square of 80/20, with a box in front.

    ~/.venvs/cad/bin/python hardware/frost-rig/modules.py            every view, into out/modules/
    ~/.venvs/cad/bin/python hardware/frost-rig/modules.py --only desk

The cell is a 6 in square of 80/20 1010. Everything that makes cold hangs off a flat aluminium plate across its
back: four screws through four springs hold a printed cradle, the cradle holds the water block, and the Peltier
module sits on the block. The springs push the Peltier forward through the square's opening onto the black plate
on the front. So the block-to-Peltier joint, the one carrying all the heat, is made once on the back plate and
left alone; the front plate comes off without disturbing it. A block of 1 in XPS foam board fills the square
round the cradle, against the back of the black plate.

The black plate is held at its edge with nylon screws into the square's front slots, standing off it on printed
pads so no warm metal touches it. The box hangs on the square: a tongue along its top drops into the top rail's
top slot, and two thumb screws go into T-nuts in the side rails. A bezel on its back covers the plate's edges,
corners and screws. Its window is held by a printed ring with eight screws into heat-set inserts in the box's
front rim.

The light is hidden: each side wall has an opening, closed by a printed card with a thin slit near the plate, in
grooves, so light rakes across the plate from very low. Swap cards to move or widen the slit. Behind each card a
light hood holds an LED bar that slides toward or away from the plate on a knob. The mist unit sits on the right
foot (as seen from the front), bolted into its top slot, and feeds the box through a short duct low on the right wall.

  cell   the cell alone: square, back plate, cradle, springs, block, Peltier, foam, black plate
  box    the box alone: bezel, walls, window and ring, slit cards, light hoods, thumb screws, sensor
  desk   the first test: cell and box on an 80/20 stand, mist unit, camera, pump and radiator

Placeholders: water block (40 x 40 x 12, the usual size), springs, pump, radiator, mist unit, LED bars, and the
80/20 profile (1010 assumed until Jesse confirms his). x to the viewer's left (seen from the front), y toward the viewer, z up; the black plate's face
is at y = 0. Millimetres.
"""
import argparse
import json

import cadquery as cq

import cell
from cell import box, rod

RAIL, SLOT = 25.4, 6.5            # 80/20 1010 (assumed)
S = 152.4                          # the cell: a 6 in square of 1010
T = cell.T_BIG                     # black plate, 1/4 in
PAD = 3.0                          # printed pads between the black plate and the square
BACK_T = 3.175                     # back plate, 1/8 in aluminium
TEC, TEC_T = cell.TEC, cell.TEC_T
BLOCK, BLOCK_T = 40.0, 12.0
FOAM = 25.4                        # 1 in XPS board
DEPTH = 50.0                       # box: plate to window
WIN = S - 44                       # the bezel's opening: what the camera sees
YF = -T - PAD                      # square's front face
YB = YF - RAIL                     # square's back face
E = RAIL / 2
EDGE = S / 2 - E                   # slot centre lines
A = S / 2 + 0.25                   # box's inside, half width
WL = 3.0                           # box wall
ZD = -A + 6.5                      # mist inlet's height: above the floor, below the light hood
OUT = cell.HERE / "out" / "modules"
COL = {"plate": (0.08, 0.08, 0.09), "peltier": (0.93, 0.93, 0.9), "foam": (0.95, 0.6, 0.7), "asa": (0.32, 0.33, 0.36),
       "nylon": (0.95, 0.95, 0.92), "steel": (0.7, 0.72, 0.75), "block": (0.72, 0.74, 0.78), "spring": (0.85, 0.6, 0.3),
       "rail": (0.62, 0.64, 0.68), "alu": (0.8, 0.82, 0.85), "tube": (0.55, 0.75, 0.95), "pump": (0.25, 0.45, 0.7),
       "fins": (0.75, 0.77, 0.8), "glass": (0.7, 0.85, 0.95, 0.3), "led": (1.0, 0.85, 0.4), "mist": (0.85, 0.9, 1.0),
       "box": (0.22, 0.23, 0.25), "card": (0.15, 0.15, 0.16), "cam": (0.1, 0.45, 0.2)}


def extrusion(axis, a0, a1, c1, c2):
    """1010 along axis from a0 to a1, centred at (c1, c2) on the other two (x: y, z; y: x, z; z: x, y)."""
    s = cq.Workplane("XY").rect(RAIL, RAIL).extrude(a1 - a0)
    for dx, dy, w, h in ((E - 2, 0, 4.2, SLOT), (-E + 2, 0, 4.2, SLOT), (0, E - 2, SLOT, 4.2), (0, -E + 2, SLOT, 4.2)):
        s = s.cut(cq.Workplane("XY").center(dx, dy).rect(w, h).extrude(a1 - a0))
    s = s.cut(cq.Workplane("XY").circle(2.6).extrude(a1 - a0))
    if axis == "z":
        return s.translate((c1, c2, a0))
    if axis == "x":
        return s.rotate((0, 0, 0), (0, 1, 0), 90).translate((a0, c1, c2))
    return s.rotate((0, 0, 0), (1, 0, 0), -90).translate((c1, a0, c2))


def cyl(r, length, at, axis):
    return cq.Workplane().add(cq.Solid.makeCylinder(r, length, cq.Vector(*at), cq.Vector(*axis)))


def ring_points():
    """Eight points on the square's slot centre lines: corners and middles. Screws go here, front and back."""
    return [(x, z) for x in (-EDGE, 0, EDGE) for z in (-EDGE, 0, EDGE) if (x, z) != (0, 0)]


def the_cell():
    """The cell: name -> (shape, colour key, what it is)."""
    p = {}
    sq = cq.Workplane()
    for z in (-EDGE, EDGE):
        sq = sq.union(extrusion("x", -S / 2, S / 2, YF - E, z))
    for x in (-EDGE, EDGE):
        sq = sq.union(extrusion("z", -S / 2 + RAIL, S / 2 - RAIL, x, YF - E))
    p["square"] = (sq, "rail", "80/20 1010 (assumed): a 6 in square, four pieces joined with anchor fasteners or corner brackets")
    # Black plate on printed pads, nylon screws round its edge.
    plate = box(-S / 2, S / 2, -T, 0, -S / 2, S / 2).edges("|Y").fillet(3)
    pads, nyl = cq.Workplane(), cq.Workplane()
    for x, z in ring_points():
        plate = plate.cut(rod(x, -T - 1, 1, z, 6.6))
        pads = pads.union(rod(x, YF, -T, z, 14).cut(rod(x, YF - 1, 0, z, 6.6)))
        nyl = nyl.union(rod(x, YF - 8, 0, z, 6.3)).union(rod(x, 0, 2, z, 11))
    p["black_plate"] = (plate, "plate", "black anodized aluminium, 6 in square, 1/4 in; the box's bezel hides its edges, corners and screws")
    p["standoff_pads"] = (pads, "asa", "printed pads, 3 mm: the plate never touches the warm square")
    p["nylon_screws"] = (nyl, "nylon", "eight nylon 1/4-20 screws into T-nuts in the square's front slots (steel would carry heat in)")
    # The cartridge, hanging off the back plate.
    yp = -T - TEC_T                       # Peltier's back, block's front
    yk = yp - BLOCK_T                     # block's back
    p["peltier"] = (box(-TEC / 2, TEC / 2, yp, -T, -TEC / 2, TEC / 2), "peltier",
                    "TEC1-12706: stands a little proud of the square, pressed onto the plate by the springs")
    blk = box(-BLOCK / 2, BLOCK / 2, yk, yp, -BLOCK / 2, BLOCK / 2)
    for x in (-8, 8):
        blk = blk.union(rod(x, yk - 20, yk, 0, 8))
    p["water_block"] = (blk, "block", "40 mm aluminium water block, barbs out through the back plate (placeholder)")
    c, lip = 28.0, 2.0
    cradle = box(-c, c, yk - lip, yp + 2, -c, c).cut(box(-20.5, 20.5, yk, yp + 3, -20.5, 20.5)).cut(box(-14, 14, yk - lip - 1, yk + 1, -14, 14))
    springs, sscrews = cq.Workplane(), cq.Workplane()
    for x, z in ((a, b) for a in (-24, 24) for b in (-24, 24)):
        cradle = cradle.cut(rod(x, yk - lip - 1, yk + 6, z, 4.0))        # heat-set insert
        springs = springs.union(rod(x, YB, yk - lip, z, 7.5).cut(rod(x, YB - 1, yk, z, 5.2)))
        sscrews = sscrews.union(rod(x, YB - BACK_T - 2.5, yk + 4, z, 3)).union(rod(x, YB - BACK_T - 3, YB - BACK_T, z, 5.5))
    p["cradle"] = (cradle, "asa", "printed ASA cradle: holds the block and locates the Peltier; the only printed part of the cell")
    p["springs"] = (springs, "spring", "four compression springs between the back plate and the cradle (placeholder)")
    p["spring_screws"] = (sscrews, "steel", "four M3 screws from behind, through the springs, into the cradle's inserts")
    back = box(-S / 2, S / 2, YB - BACK_T, YB, -S / 2, S / 2).edges("|Y").fillet(3)
    bs = cq.Workplane()
    for x, z in ring_points():
        back = back.cut(rod(x, YB - BACK_T - 1, YB + 1, z, 6.6))
        bs = bs.union(rod(x, YB - BACK_T - 3, YB + 8, z, 6.3))
    for x, z in ((a, b) for a in (-24, 24) for b in (-24, 24)):
        back = back.cut(rod(x, YB - BACK_T - 1, YB + 1, z, 3.4))
    for x in (-8, 8):
        back = back.cut(rod(x, YB - BACK_T - 1, YB + 1, 0, 11))
    p["back_plate"] = (back, "alu", "1/8 in aluminium: the cartridge hangs off it; unbolt it to lift the whole cold stack out the back")
    p["back_screws"] = (bs, "steel", "eight 1/4-20 button-head screws into T-nuts in the square's back slots")
    h = RAIL * 2                                                         # foam fills the square's opening
    foam = box(-S / 2 + RAIL, S / 2 - RAIL, -T - FOAM, -T, -S / 2 + RAIL, S / 2 - RAIL).cut(box(-c - 1, c + 1, -60, 1, -c - 1, c + 1))
    p["foam"] = (foam, "foam", "1 in XPS foam board (the pink or blue sheets at a hardware store), cut to 4 in square with a hole")
    return p


def the_box():
    """The box: name -> (shape, colour key, what it is)."""
    p = {}
    w2 = WIN / 2
    shell = box(-A - WL, A + WL, 0, DEPTH, -A - WL, A + WL).cut(box(-A, A, -1, DEPTH + 1, -A, A))
    bezel = box(-A, A, 0, 3, -A, A).cut(box(-w2, w2, -1, 4, -w2, w2))
    for x, z in ring_points():
        bezel = bezel.cut(rod(x, -1, 2.5, z, 13))                       # pockets over the nylon screw heads
    shell = shell.union(bezel)
    # Behind the bezel the walls carry on back over the square: sides for the thumb screws, top for the tongue.
    for s in (-1, 1):
        shell = shell.union(box(*sorted((s * A, s * (A + WL))), YB + 4, 0, -S / 2 + 0.5, A + WL))   # stops above the base bar
    shell = shell.union(box(-A - WL, A + WL, YB + 4, 0, A, A + WL))
    shell = shell.union(box(-50, 50, YF - E - 2, YF - E + 2, A - 4, A))   # tongue into the top rail's top slot
    thumbs = cq.Workplane()
    for s in (-1, 1):
        shell = shell.cut(cyl(3.3, 2 * WL, (s * (A + WL + 1) - (2 * WL if s > 0 else 0) + (0 if s > 0 else 0), YF - E, 0), (1, 0, 0)))
        thumbs = thumbs.union(cyl(3.1, 9, (s * (A + WL) - (0 if s > 0 else 0), YF - E, 0), (-s, 0, 0)))
        thumbs = thumbs.union(cyl(8, 6, (s * (A + WL), YF - E, 0), (s, 0, 0)))
    # Front rim with heat-set inserts; the acrylic and the ring screw onto it.
    R = A + 12
    shell = shell.union(box(-R, R, DEPTH - 6, DEPTH, -R, R).cut(box(-A, A, DEPTH - 7, DEPTH + 1, -A, A)))
    rim_pts = [(x, z) for x in (-A - 6, 0, A + 6) for z in (-A - 6, 0, A + 6) if (x, z) != (0, 0)]
    for x, z in rim_pts:
        shell = shell.cut(rod(x, DEPTH - 6, DEPTH + 1, z, 4.0))
    # Light openings in the side walls, from just in front of the bezel to mid depth.
    for s in (-1, 1):
        shell = shell.cut(box(*sorted((s * (A - 1), s * (A + WL + 1))), 4, 34, -w2, w2))
    # Floor drains at its front corner; mist comes in low on the right (seen from the front; x is mirrored there).
    shell = shell.cut(cyl(2.5, WL + 2, (A - 10, 40, -A - WL - 1), (0, 0, 1)))
    shell = shell.cut(cyl(5.5, WL + 2, (-A - WL - 1, 25, ZD), (1, 0, 0)))
    p["box"] = (shell, "box", "printed box (PETG or ASA, black): bezel, walls, front rim; hangs by a tongue in the top rail's slot")
    p["thumb_screws"] = (thumbs, "steel", "two 1/4-20 thumb screws into T-nuts in the side rails: they lock the box on")
    acr, ring, rs = box(-R, R, DEPTH, DEPTH + 3, -R, R), box(-R, R, DEPTH + 3, DEPTH + 7, -R, R).cut(box(-A, A, DEPTH + 2, DEPTH + 8, -A, A)), cq.Workplane()
    for x, z in rim_pts:
        acr = acr.cut(rod(x, DEPTH - 1, DEPTH + 4, z, 3.4))
        ring = ring.cut(rod(x, DEPTH + 2, DEPTH + 8, z, 3.4))
        rs = rs.union(rod(x, DEPTH - 5, DEPTH + 7, z, 3)).union(rod(x, DEPTH + 7, DEPTH + 9, z, 5.5))
    p["window"] = (acr, "glass", "3 mm acrylic, drilled for the ring's screws")
    p["window_ring"] = (ring, "asa", "printed ring: clamps the acrylic to the rim")
    p["ring_screws"] = (rs, "steel", "eight M3 screws into heat-set inserts in the rim")
    # Slit cards in grooves over each opening, and a hood behind each with an LED bar that slides on a knob.
    cards, grooves, hoods, leds, knobs = (cq.Workplane() for _ in range(5))
    for s in (-1, 1):
        xo = s * (A + WL)                                                # wall's outside face
        span = lambda a, b: sorted((xo + s * a, xo + s * b))
        card = box(*span(0, 1.6), 2, 40, -w2 - 4, w2 + 4).cut(box(*span(-1, 3), 5, 7, -w2, w2))
        cards = cards.union(card)
        for z in (-w2 - 7, w2 + 4):                                      # grooves above and below the opening
            grooves = grooves.union(box(*span(0, 4), 2, 40, z, z + 3).cut(box(*span(0, 1.8), 1, 41, z + (2 if z > 0 else -1), z + (4 if z > 0 else 1))))
        hood = box(*span(4, 34), -2, 44, -w2 - 8, w2 + 8).cut(box(*span(3, 31), -1, 43, -w2 - 6, w2 + 6))
        hood = hood.cut(box(*span(14, 20), 4, 36, w2 + 5, w2 + 9))        # slot the knob rides in
        hoods = hoods.union(hood)
        leds = leds.union(box(*span(12, 22), 8, 18, -w2 + 2, w2 - 2))
        knobs = knobs.union(cyl(1.6, 12, (xo + s * 17, 13, w2 - 2), (0, 0, 1))).union(cyl(7, 6, (xo + s * 17, 13, w2 + 9), (0, 0, 1)))
    p["slit_cards"] = (cards, "card", "printed cards with a 2 mm slit 5 mm from the plate: light rakes in very low; swap cards to move or widen it")
    p["card_grooves"] = (grooves, "box", "grooves on the box's sides that hold the cards (part of the box print)")
    p["light_hoods"] = (hoods, "box", "printed hoods that keep the LEDs out of sight and stop stray light")
    p["led_bars"] = (leds, "led", "CRI 95 LED strip in aluminium channel: slides nearer or farther from the plate (placeholder)")
    p["led_knobs"] = (knobs, "asa", "knob on each hood: loosen, slide the LED bar, tighten")
    p["sensor"] = (box(A - 4.5, A, 22, 39.8, A - 32, A - 6.6), (0.15, 0.35, 0.75), "SHT45 humidity sensor, high on the left wall")
    return p


def the_stand(cam_y):
    """Stand, mist unit, camera and water for the desk test."""
    p = {}
    zb = -S / 2 - E                     # base bar under the square's bottom rail
    zf = -S / 2 - RAIL - E              # feet under the base bar
    xf = S / 2 + 85
    st = extrusion("x", -xf - E, xf + E, YF - E, zb)
    for x in (-xf, xf):
        st = st.union(extrusion("y", -240, cam_y + 40, x, zf))
    p["stand"] = (st, "rail", "80/20 1010: a base bar under the square, two feet")
    ztop = zf + E
    mist = box(-xf - 35, -xf + 35, 0, 60, ztop + 4, ztop + 89)
    p["mist_unit"] = (mist, "mist", "mist unit: mister in a water cup and a 40 mm fan (placeholder)")
    br = box(-xf - 38, -xf + 38, -3, 63, ztop, ztop + 4)
    for y in (12, 48):
        br = br.cut(cyl(3.3, 6, (-xf, y, ztop - 1), (0, 0, 1)))
    p["mist_bracket"] = (br, "asa", "printed tray: two T-nut bolts into the right foot's top slot")
    p["mist_duct"] = (cyl(5.5, (-xf + 35) * -1 - A - WL + 2, (-xf + 35, 25, ZD), (1, 0, 0)).cut(cyl(4, 200, (-xf + 30, 25, ZD), (1, 0, 0))),
                      "tube", "11 mm duct from the mist unit into the box, low on the right, under the light hood")
    yb = cam_y + 22
    post = extrusion("x", -xf + E, xf - E, yb, zf).union(extrusion("z", zf + E, -22, 0, yb))
    bracket = box(-E, E, cam_y + 3, yb + E, -22, -16).union(box(-14, 14, cam_y + 0.5, cam_y + 3, -22, 14))
    bracket = bracket.cut(cyl(5.5, 10, (0, cam_y - 5, 0), (0, 1, 0))).cut(cyl(3.3, 10, (0, yb, -25), (0, 0, 1)))
    p["camera"] = (cell.camera_standin(cam_y), "cam", f"Camera Module 3, lens {cam_y - 7.65:.0f} mm from the plate")
    p["camera_post"] = (post, "rail", "80/20 1010 crossbar and post: square, so the camera can't turn")
    p["camera_bracket"] = (bracket, "asa", "printed bracket: one T-nut bolt into the post, camera on M2 screws")
    ry = -160
    p["radiator"] = (box(-70, 70, ry - 52, ry, ztop, ztop + 140), "fins", "120 mm radiator and fan, from the one-module kit (placeholder)")
    p["pump"] = (box(80, 130, ry - 50, ry - 10, ztop, ztop + 40), "pump", "12 V pump (placeholder)")
    p["tubes"] = (rod(-8, ry, -T - TEC_T - BLOCK_T - 20, 0, 8).union(rod(8, ry, -T - TEC_T - BLOCK_T - 20, 0, 8)), "tube",
                  "8 mm tube from the block's barbs to the radiator; the loop closes through the pump")
    return p


GROUP = {"square": "Cell", "back_plate": "Cartridge", "back_screws": "Cartridge", "cradle": "Cartridge", "springs": "Cartridge",
         "spring_screws": "Cartridge", "water_block": "Cartridge", "peltier": "Cartridge", "foam": "Cell",
         "black_plate": "Black plate", "standoff_pads": "Black plate", "nylon_screws": "Black plate",
         "box": "Box", "thumb_screws": "Box", "window": "Box", "window_ring": "Box", "ring_screws": "Box", "sensor": "Box",
         "slit_cards": "Light", "card_grooves": "Light", "light_hoods": "Light", "led_bars": "Light", "led_knobs": "Light",
         "stand": "Stand", "mist_unit": "Mist", "mist_bracket": "Mist", "mist_duct": "Mist",
         "camera": "Camera", "camera_post": "Camera", "camera_bracket": "Camera", "radiator": "Water", "pump": "Water", "tubes": "Water"}
APART = {"black_plate": (0, 40, 0), "standoff_pads": (0, 20, 0), "nylon_screws": (0, 60, 0), "foam": (0, -15, 0),
         "peltier": (0, -30, 0), "water_block": (0, -50, 0), "cradle": (0, -65, 0), "springs": (0, -85, 0),
         "spring_screws": (0, -110, 0), "back_plate": (0, -100, 0), "back_screws": (0, -120, 0), "tubes": (0, -100, 0),
         "box": (0, 110, 0), "thumb_screws": (0, 110, 0), "sensor": (0, 110, 0), "card_grooves": (0, 110, 0),
         "slit_cards": (0, 110, 0), "light_hoods": (0, 110, 0), "led_bars": (0, 110, 0), "led_knobs": (0, 110, 0),
         "window": (0, 150, 0), "window_ring": (0, 165, 0), "ring_screws": (0, 180, 0)}
LAYOUTS = ("cell", "box", "desk")


def layout(name):
    parts = {}
    if name in ("cell", "desk"):
        parts.update(the_cell())
    if name in ("box", "desk"):
        parts.update(the_box())
    if name == "desk":
        parts.update(the_stand(cell.lens_distance(WIN) + 7.65))
    return {k: (s, COL[c] if isinstance(c, str) else c, w) for k, (s, c, w) in parts.items()}


def render(scad, png, cam):
    r = cell.subprocess.run([cell.OPENSCAD, "-o", str(png), "--imgsize=1100,850", f"--camera={cam}", "--viewall", "--autocenter",
                             "--colorscheme=Tomorrow", "--projection=p", str(scad)], capture_output=True, text=True)
    if r.returncode or "ERROR" in r.stderr or "Can't open" in r.stderr:
        raise SystemExit(r.stderr[-500:])


def scad(d, parts, file, move=None):
    lines = []
    for part, (_, colour, _) in parts.items():
        dy = (move or {}).get(part, 0)
        lines.append(f'color([{", ".join(f"{v:.2f}" for v in colour)}]) translate([0,{dy},0]) import("{part}.stl");')
    (d / file).write_text("\n".join(lines) + "\n")


def save(name, parts):
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    for old in d.glob("*.stl"):
        old.unlink()
    for part, (shape, _, _) in parts.items():
        cq.exporters.export(shape, str(d / f"{part}.stl"), tolerance=0.05, angularTolerance=0.2)
    rig = cq.Assembly(name=f"frost_{name}")
    for part, (shape, colour, _) in parts.items():
        rig.add(shape, name=part, color=cq.Color(*colour[:3], colour[3] if len(colour) > 3 else 1.0))
    rig.export(str(d / f"{name}.glb"), tolerance=0.2, angularTolerance=0.4)
    rig.export(str(d / f"{name}.step"))
    (d / f"{name}.json").write_text(json.dumps([{"name": p, "label": p.replace("_", " "), "what": w, "placeholder": "placeholder" in w,
                                                 "group": GROUP.get(p, "Other"), "apart": APART.get(p, (0, 0, 0))}
                                                for p, (_, _, w) in parts.items()], indent=1))
    scad(d, parts, "view.scad")
    render(d / "view.scad", d / "front.png", "0,0,0,72,0,205,0")
    render(d / "view.scad", d / "back.png", "0,0,0,62,0,25,0")
    scad(d, parts, "apart.scad", {k: v[1] for k, v in APART.items()})
    render(d / "apart.scad", d / "apart.png", "0,0,0,70,0,240,0")


def sheet():
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 28)
    tiles = [("cell, pulled apart", OUT / "cell" / "apart.png"), ("cell from the back", OUT / "cell" / "back.png"),
             ("box, pulled apart", OUT / "box" / "apart.png"), ("desk test", OUT / "desk" / "front.png")]
    out = Image.new("RGB", (1100, 850), "white")
    for k, (label, f) in enumerate(tiles):
        im = Image.open(f).convert("RGB").resize((550, 425))
        ImageDraw.Draw(im).text((16, 12), label, fill=(20, 20, 20), font=font)
        out.paste(im, ((k % 2) * 550, (k // 2) * 425))
    out.save(OUT / "views.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", choices=LAYOUTS)
    args = ap.parse_args()
    for name in [args.only] if args.only else LAYOUTS:
        parts = layout(name)
        save(name, parts)
        print(f"{name:5} {len(parts)} parts -> {OUT / name}")
    if not args.only:
        sheet()


if __name__ == "__main__":
    main()
