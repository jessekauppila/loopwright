"""The frost tile: a self-contained module that hangs on a wall like a deep shadow-box frame.

    ~/.venvs/cad/bin/python hardware/frost-rig/modules.py            every view, into out/modules/
    ~/.venvs/cad/bin/python hardware/frost-rig/modules.py --only wall

A tile is two units that meet at a plane:

  the tile   an insulated printed body. The black plate drops into it from behind and rests against a thin lip at
             the front, so no screw touches the plate. Behind the plate, a Peltier module on a water block sits in
             a printed cradle, pushed forward by four springs from an aluminium back plate that screws into the
             body's back. 1 in XPS foam board fills the rest. A hardwood French cleat on the back hangs it.
  the chamber  a printed box that sits on the tile's front, held by hidden magnets. Its front is a plain frame
             face; the glass sits in a recess behind it, held by turn buttons, as in a picture frame. Each side
             wall is hollow: an LED bar inside shines through a 2 mm slit in a card that forms the wall's inner
             face, just in front of the plate, so light skims across it. Cards slide out through the top.

Views: desk (one tile on a small 80/20 stand, mist unit below, camera in front, pump and radiator behind), tile
(the tile alone), chamber (the chamber alone), wall (six tiles in two rows on wall cleats, plumbing behind them).

Placeholders: water block (40 x 40 x 12), springs, LED bars, mist unit, pump, radiator, magnets. x runs to the
viewer's left when seen from the front, y toward the viewer, z up; the black plate's face is at y = 0. mm.
"""
import argparse
import json

import cadquery as cq

import cell
from cell import box, rod

W = 200.0                          # tile and chamber, outside, square
P, T = 152.4, cell.T_BIG           # black plate: 6 in square, 1/4 in
OPEN = 70.0                        # half the opening the camera sees through, front lip and frame alike
LIP = 2.0
TEC, TEC_T = cell.TEC, cell.TEC_T
BLOCK, BLOCK_T = 40.0, 12.0
YBP = -T - 25.4 - 0.25             # back plate's front face: one inch of foam behind the plate
BACK_T = 3.175
YT = YBP - BACK_T                  # tile's back
CLEAT = 38.0                       # 1.5 in hardwood cleats: also the gap behind the tile for hoses
YW = YT - CLEAT                    # the wall
DEPTH = 40.0                       # chamber: front lip to the glass
Y0 = LIP                           # chamber's back face, on the tile's front
YG = Y0 + DEPTH                    # glass's front
FACE = 6.0                         # frame face
SIDE = 16.0                        # hollow side walls
RAIL = 25.4
OUT = cell.HERE / "out" / "modules"
COL = {"plate": (0.08, 0.08, 0.09), "peltier": (0.93, 0.93, 0.9), "foam": (0.95, 0.6, 0.7), "body": (0.9, 0.9, 0.88),
       "asa": (0.32, 0.33, 0.36), "steel": (0.7, 0.72, 0.75), "block": (0.72, 0.74, 0.78), "spring": (0.85, 0.6, 0.3),
       "alu": (0.8, 0.82, 0.85), "wood": (0.72, 0.55, 0.36), "rail": (0.62, 0.64, 0.68), "tube": (0.55, 0.75, 0.95),
       "pump": (0.25, 0.45, 0.7), "fins": (0.75, 0.77, 0.8), "glass": (0.7, 0.85, 0.95, 0.3), "led": (1.0, 0.85, 0.4),
       "mist": (0.85, 0.9, 1.0), "frame": (0.93, 0.93, 0.91), "card": (0.15, 0.15, 0.16), "magnet": (0.55, 0.55, 0.6),
       "wall": (0.96, 0.96, 0.95), "cam": (0.1, 0.45, 0.2)}


def extrusion(axis, a0, a1, c1, c2):
    e = RAIL / 2
    s = cq.Workplane("XY").rect(RAIL, RAIL).extrude(a1 - a0)
    for dx, dy, w, h in ((e - 2, 0, 4.2, 6.5), (-e + 2, 0, 4.2, 6.5), (0, e - 2, 6.5, 4.2), (0, -e + 2, 6.5, 4.2)):
        s = s.cut(cq.Workplane("XY").center(dx, dy).rect(w, h).extrude(a1 - a0))
    if axis == "z":
        return s.translate((c1, c2, a0))
    if axis == "x":
        return s.rotate((0, 0, 0), (0, 1, 0), 90).translate((a0, c1, c2))
    return s.rotate((0, 0, 0), (1, 0, 0), -90).translate((c1, a0, c2))


def cyl(r, length, at, axis):
    return cq.Workplane().add(cq.Solid.makeCylinder(r, length, cq.Vector(*at), cq.Vector(*axis)))


def profile_x(points, x0, x1):
    """A prism along x from x0 to x1 whose cross-section is the given (y, z) points."""
    return cq.Workplane("YZ").polyline(points).close().extrude(x1 - x0).translate((x0, 0, 0))


def wall_cleat(x0, x1):
    """The wall's half of a French cleat: its top slopes down toward the wall, making a groove behind its front."""
    return profile_x([(YW, 12), (YT - 1, 12), (YT - 1, 69), (YW, 32)], x0, x1)


RING = [(x, z) for x in (-88, 0, 88) for z in (-88, 0, 88) if (x, z) != (0, 0)]


def tile(hose_to=-140.0):
    """One tile at the origin: name -> (shape, colour key, what)."""
    h = W / 2
    p = {}
    c = P / 2 + 0.3
    body = box(-h, h, YT, LIP, -h, h)
    body = body.cut(box(-c, c, YBP, 0, -c, c))                        # the plate and foam go in from behind
    body = body.cut(box(-OPEN, OPEN, -1, LIP + 1, -OPEN, OPEN))       # the front lip's opening
    body = body.cut(box(-85, 85, YT - 1, YBP + 0.01, -85, 85))       # back recess for the back plate
    for x, z in RING:
        body = body.cut(rod(x, LIP - 3, LIP + 1, z, 10.2))            # magnets
    for x, z in [(a, b) for a in (-80, 80) for b in (-80, 80)] + [(0, -80), (0, 80), (-80, 0), (80, 0)]:
        body = body.cut(rod(x, YBP - 1, YBP + 8, z, 5.6))             # heat-set inserts for the back plate
    p["tile_body"] = (body, "body", "printed body (PETG or ASA): the plate drops in from behind against a 2 mm lip; no screws touch the plate")
    p["black_plate"] = (box(-P / 2, P / 2, -T, 0, -P / 2, P / 2).edges("|Y").fillet(3), "plate",
                        "black anodized aluminium, 6 in square, 1/4 in, with no holes: the springs press it against the lip")
    yp, yk = -T - TEC_T, -T - TEC_T - BLOCK_T
    p["peltier"] = (box(-TEC / 2, TEC / 2, yp, -T, -TEC / 2, TEC / 2), "peltier", "TEC1-12706")
    blk = box(-BLOCK / 2, BLOCK / 2, yk, yp, -BLOCK / 2, BLOCK / 2)
    for x in (-8, 8):
        blk = blk.union(rod(x, YT - 10, yk, 0, 8))
    p["water_block"] = (blk, "block", "40 mm aluminium water block; its barbs come out through the back plate (placeholder)")
    cr = 28.0
    cradle = box(-cr, cr, yk - 2, yp + 2, -cr, cr).cut(box(-20.5, 20.5, yk, yp + 3, -20.5, 20.5)).cut(box(-14, 14, yk - 3, yk + 1, -14, 14))
    springs, screws = cq.Workplane(), cq.Workplane()
    for x, z in [(a, b) for a in (-24, 24) for b in (-24, 24)]:
        cradle = cradle.cut(rod(x, yk - 3, yk + 5, z, 4.0))
        springs = springs.union(rod(x, YBP, yk - 2, z, 7.5).cut(rod(x, YBP - 1, yk, z, 5.2)))
        screws = screws.union(rod(x, YT - 2.5, yk + 3, z, 3)).union(rod(x, YT - 3, YT, z, 5.5))
    p["cradle"] = (cradle, "asa", "printed cradle: holds the block and locates the Peltier")
    p["springs"] = (springs, "spring", "four springs: push cradle, block and Peltier forward, so the plate is pressed evenly (placeholder)")
    p["spring_screws"] = (screws, "steel", "M3 screws from behind, through the springs into the cradle; they only guide")
    foam = box(-c + 0.3, c - 0.3, YBP, -T, -c + 0.3, c - 0.3).cut(box(-cr - 1, cr + 1, YBP - 1, 0, -cr - 1, cr + 1))
    p["foam"] = (foam, "foam", "1 in XPS foam board, cut to fit: keeps room heat and damp air off the cold parts")
    back = box(-85, 85, YT, YBP, -85, 85).edges("|Y").fillet(4)
    bs = cq.Workplane()
    for x, z in [(a, b) for a in (-80, 80) for b in (-80, 80)] + [(0, -80), (0, 80), (-80, 0), (80, 0)]:
        back = back.cut(rod(x, YT - 1, YBP + 1, z, 4.4))
        bs = bs.union(rod(x, YT - 2.5, YBP + 6, z, 4)).union(rod(x, YT - 3, YT, z, 7))
    for x, z in [(a, b) for a in (-24, 24) for b in (-24, 24)]:
        back = back.cut(rod(x, YT - 1, YBP + 1, z, 3.4))
    for x in (-8, 8):
        back = back.cut(rod(x, YT - 1, YBP + 1, 0, 11))
    p["back_plate"] = (back, "alu", "1/8 in aluminium back plate: the cold stack hangs off it; unscrew it to lift everything out")
    p["back_screws"] = (bs, "steel", "eight M4 screws into heat-set inserts in the body")
    # Hardwood cleat on the back, its bottom sloping down toward the wall to drop into the wall cleat's groove.
    p["tile_cleat"] = (profile_x([(YT, 70), (YT, 98), (YW + 1, 98), (YW + 1, 33)], -h + 10, h - 10), "wood",
                       "hardwood French cleat, screwed to the back plate: the tile hangs by it")
    hose = cq.Workplane()
    for x, y in ((-8, YT - 14), (8, YT - 26)):                       # supply, return
        hose = hose.union(cq.Workplane().add(cq.Solid.makeCylinder(4, -hose_to, cq.Vector(x, y, hose_to), cq.Vector(0, 0, 1))))
        hose = hose.union(rod(x, y - 4, YT - 10, 0, 8))
    p["hoses"] = (hose, "tube", "8 mm hoses: from the barbs, down in the gap behind the tile")
    return p


def chamber():
    """The chamber, on the tile's front: name -> (shape, colour key, what)."""
    h = W / 2
    p = {}
    inner = h - SIDE
    shell = box(-h, h, Y0, YG + FACE, -h, h).cut(box(-inner, inner, Y0 - 1, YG, -h + 10, h - 10))
    shell = shell.cut(box(-OPEN, OPEN, YG - 1, YG + FACE + 1, -OPEN, OPEN))                 # the frame's opening
    shell = shell.cut(box(-inner - 2, inner + 2, YG - 3, YG, -h + 8, h - 8))                 # recess for the glass
    for s in (-1, 1):                                                                         # hollow side walls
        shell = shell.cut(box(*sorted((s * (inner + 0.01), s * (h - 3))), Y0 + 4, YG - 4, -h + 12, h - 12))
        shell = shell.cut(box(*sorted((s * (inner - 0.01), s * (inner + 3.2))), Y0 + 4, YG - 4, -h + 12, h + 1))  # card slot, open at the top
    for x, z in RING:
        shell = shell.cut(rod(x, Y0 - 1, Y0 + 3, z, 10.2))
    shell = shell.cut(cyl(6, 12, (-40, 20, -h - 1), (0, 0, 1)))                              # mist inlet, in the floor
    shell = shell.cut(cyl(2.5, 12, (40, YG - 8, -h - 1), (0, 0, 1)))                         # drain, at the front
    p["chamber"] = (shell, "frame", "printed chamber: a plain frame face in front, hollow sides for the lights; held on by magnets")
    p["glass"] = (box(-inner - 1.8, inner + 1.8, YG - 3, YG, -h + 8.2, h - 8.2), "glass", "3 mm glass or acrylic, in a recess behind the frame face")
    buttons = cq.Workplane()
    for x in (-inner + 6, inner - 6):
        for z in (-h + 14, h - 14):
            buttons = buttons.union(box(x - 6, x + 6, YG - 6, YG - 3, z - 3, z + 3))
    p["turn_buttons"] = (buttons, "asa", "four turn buttons, as on the back of a picture frame: they hold the glass in")
    cards, leds = cq.Workplane(), cq.Workplane()
    for s in (-1, 1):
        card = box(*sorted((s * inner, s * (inner + 3))), Y0 + 4.2, YG - 4.2, -h + 12.2, h + 4)
        card = card.cut(box(*sorted((s * (inner - 1), s * (inner + 4))), Y0 + 4.5, Y0 + 6.5, -OPEN, OPEN))   # the slit
        cards = cards.union(card)
        leds = leds.union(box(*sorted((s * (inner + 5), s * (inner + 11))), Y0 + 9, Y0 + 17, -h + 16, h - 16))
    p["slit_cards"] = (cards, "card", "the side walls' inner faces: printed cards with a 2 mm slit about 7 mm in front of the plate; they slide out the top")
    p["led_bars"] = (leds, "led", "LED bars hidden in the side walls; clip them at any depth (placeholder)")
    mags = cq.Workplane()
    for x, z in RING:
        mags = mags.union(rod(x, Y0 - 3, Y0 - 0.1, z, 10)).union(rod(x, Y0 + 0.1, Y0 + 3, z, 10))
    p["magnets"] = (mags, "magnet", "10 mm magnets, pairs in tile and chamber: the chamber pulls off by hand (placeholder)")
    p["sensor"] = (box(-10, 10, 20, 37.8, h - 14.6, h - 10), (0.15, 0.35, 0.75), "SHT45 humidity sensor, under the top")
    return p


def place(parts_list, offsets):
    """The same parts at several places: name -> (merged shape, colour, what)."""
    out = {}
    for name, (shape, col, what) in parts_list.items():
        merged = cq.Workplane()
        for x, z in offsets:
            merged = merged.union(shape.translate((x, 0, z)))
        out[name] = (merged, col, what + (f" ({len(offsets)} of them)" if len(offsets) > 1 else ""))
    return out


def desk():
    p = {}
    h = W / 2
    xs, zf = 130.0, -240.0                       # stand: uprights at +-xs, feet centred at zf
    yu = YW - RAIL / 2
    cam_y = cell.lens_distance(2 * OPEN) + 7.65
    st = cq.Workplane()
    for x in (-xs, xs):
        st = st.union(extrusion("z", zf + RAIL / 2, 120, x, yu)).union(extrusion("y", -260, cam_y + 40, x, zf))
    st = st.union(extrusion("x", -xs + RAIL / 2, xs - RAIL / 2, yu, 40))
    st = st.union(extrusion("x", -xs + RAIL / 2, xs - RAIL / 2, 20, zf))
    p["stand"] = (st, "rail", "80/20 1010 stand: the wall cleat bolts to its crossbar, as it would to a wall")
    p["wall_cleat"] = (wall_cleat(-xs + RAIL / 2, xs - RAIL / 2), "wood", "hardwood wall cleat, bolted to the stand")
    top = zf + RAIL / 2
    p["mist_unit"] = (box(-75, -5, -10, 50, top + 4, top + 89), "mist", "mist unit: mister in a cup and a 40 mm fan (placeholder)")
    p["mist_tray"] = (box(-80, 0, -14, 54, top, top + 4), "asa", "printed tray, bolted into the front crossbar's top slot")
    p["mist_duct"] = (cyl(6, -h - (top + 89) + 2, (-40, 20, top + 89), (0, 0, 1)).cut(cyl(4.5, 400, (-40, 20, top), (0, 0, 1))),
                      "tube", "12 mm duct up into the chamber's floor")
    yb = cam_y + 22
    post = extrusion("x", -xs + RAIL / 2, xs - RAIL / 2, yb, zf).union(extrusion("z", zf + RAIL / 2, -22, 0, yb))
    br = box(-12.7, 12.7, cam_y + 3, yb + 12.7, -22, -16).union(box(-14, 14, cam_y + 0.5, cam_y + 3, -22, 14))
    p["camera"] = (cell.camera_standin(cam_y), "cam", f"Camera Module 3, lens {cam_y - 7.65:.0f} mm from the plate")
    p["camera_post"] = (post, "rail", "80/20 crossbar and post: square, so the camera can't turn")
    p["camera_bracket"] = (br, "asa", "printed camera bracket")
    p["radiator"] = (box(-70, 70, -220, -168, top, top + 140), "fins", "120 mm radiator and fan (placeholder)")
    p["pump"] = (box(75, 120, -215, -175, top, top + 40), "pump", "12 V pump (placeholder)")
    return p


def wall_view():
    p = {}
    pitch_x, pitch_z = 230.0, 240.0
    spots = [(x, z) for x in (-pitch_x, 0, pitch_x) for z in (0, pitch_z)]
    p.update(place(tile(hose_to=-60.0), spots))
    p.update(place(chamber(), spots))
    x0, x1 = -pitch_x - W / 2, pitch_x + W / 2
    cleats = cq.Workplane()
    pipes = cq.Workplane()
    for z in (0, pitch_z):
        cleats = cleats.union(wall_cleat(x0, x1).translate((0, 0, z)))
        for dy in (-14, -26):
            pipes = pipes.union(cq.Workplane().add(cq.Solid.makeCylinder(5, x1 - x0 - 4, cq.Vector(x0 + 2, YT + dy, z - 65), cq.Vector(1, 0, 0))))
    p["wall_cleats"] = (cleats, "wood", "one hardwood cleat per row, screwed to the wall: tiles slide along it")
    p["manifolds"] = (pipes, "tube", "supply and return pipes under each row, behind the tiles: hidden from the front")
    p["wall"] = (box(x0 - 150, x1 + 150, YW - 20, YW, -W / 2 - 150, pitch_z + W / 2 + 150), "wall", "the gallery wall")
    p["hoses"] = (p["hoses"][0], "tube", "8 mm hoses from each tile down to its row's pipes, behind the tile")
    return p


GROUP = {**{k: "Tile" for k in ("tile_body", "black_plate", "peltier", "water_block", "cradle", "springs", "spring_screws",
                                "foam", "back_plate", "back_screws", "tile_cleat", "hoses")},
         **{k: "Chamber" for k in ("chamber", "glass", "turn_buttons", "slit_cards", "led_bars", "magnets", "sensor")},
         **{k: "Stand" for k in ("stand", "wall_cleat", "wall_cleats", "wall")},
         **{k: "Mist" for k in ("mist_unit", "mist_tray", "mist_duct")},
         **{k: "Camera" for k in ("camera", "camera_post", "camera_bracket")},
         **{k: "Water" for k in ("radiator", "pump", "manifolds")}}
APART = {"black_plate": (0, 40, 0), "peltier": (0, -20, 0), "water_block": (0, -45, 0), "cradle": (0, -60, 0), "springs": (0, -80, 0),
         "spring_screws": (0, -105, 0), "foam": (0, -30, 0), "back_plate": (0, -95, 0), "back_screws": (0, -115, 0),
         "tile_cleat": (0, -130, 0), "hoses": (0, -130, 0), "chamber": (0, 90, 0), "magnets": (0, 70, 0), "glass": (0, 150, 0),
         "turn_buttons": (0, 130, 0), "slit_cards": (0, 110, 0), "led_bars": (0, 110, 0), "sensor": (0, 90, 0)}
LAYOUTS = ("desk", "tile", "chamber", "wall")


def layout(name):
    parts = {}
    if name in ("desk", "tile"):
        parts.update(tile())
    if name in ("desk", "chamber"):
        parts.update(chamber())
    if name == "desk":
        parts.update(desk())
    if name == "wall":
        parts.update(wall_view())
    return {k: (s, COL[c] if isinstance(c, str) else c, w) for k, (s, c, w) in parts.items()}


def render(scad, png, cam, size="1100,850"):
    r = cell.subprocess.run([cell.OPENSCAD, "-o", str(png), f"--imgsize={size}", f"--camera={cam}", "--viewall", "--autocenter",
                             "--colorscheme=Tomorrow", "--projection=p", str(scad)], capture_output=True, text=True)
    if r.returncode or "ERROR" in r.stderr or "Can't open" in r.stderr:
        raise SystemExit(r.stderr[-500:])


def scad(d, parts, file, move=None, hide=()):
    lines = []
    for part, (_, colour, _) in parts.items():
        if part in hide:
            continue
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
    if name in ("tile", "chamber"):
        scad(d, parts, "apart.scad", {k: v[1] for k, v in APART.items()})
        render(d / "apart.scad", d / "apart.png", "0,0,0,72,0,240,0" if name == "chamber" else "0,0,0,70,0,300,0")


def sheet():
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 28)
    tiles = [("desk test", OUT / "desk" / "front.png"), ("tile, pulled apart", OUT / "tile" / "apart.png"),
             ("chamber, pulled apart", OUT / "chamber" / "apart.png"), ("six tiles on a wall", OUT / "wall" / "front.png")]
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
        print(f"{name:8} {len(parts)} parts -> {OUT / name}")
    if not args.only:
        sheet()


if __name__ == "__main__":
    main()
