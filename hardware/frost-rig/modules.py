"""The frost module on two rails: a sandwich across two 80/20 rails, with a chamber that wraps round it.

    ~/.venvs/cad/bin/python hardware/frost-rig/modules.py            every view, into out/modules/
    ~/.venvs/cad/bin/python hardware/frost-rig/modules.py --only big

Decided Dec 22, 2026 (docs/decisions.md). Every printed part fixes to the rails with a ridge in a slot and a screw
into a T-nut inside the slot; no screw passes through a rail.

  rails      two 80/20 1010 rails, above and below the plate. The spine. A taller piece adds a rail in the middle.
  plate      black anodized aluminium, 1/8 in, a plain rectangle. It slides in from the side, like a sheet of film into a
             film holder, along grooves in two printed strips that sit in the rails' front slots; a printed latch
             closes the open end. Only plastic touches it.
  module     a Peltier on a water block in a printed cradle, pushed onto the plate's back by four spring screws from
             a printed back plate that sits in the rails' back slots. 1 in XPS foam fills the space between the rails.
  chamber    a printed box, open at the back, that slides over the sandwich: ridges on its top and bottom ride in
             the rails' top and bottom slots, and a thumb screw into a T-nut locks it. Gasket cord where it meets
             the plate. Double glass, put in from inside and held by snap tabs, with a warming strip at the outer
             pane's edge. A light housing on each side: an LED bar behind two blades that slide in a track, the
             gap between them the slit. A mist chamber in the floor; ports underneath.

Views: desk (one module on an 80/20 stand, camera in front, mister, pump and radiator), module (the sandwich alone),
chamber (the chamber alone), big (18 x 12 in plate, three rails, six modules, one chamber, on a wall), quick (stage 1:
a Peltier on a CPU cooler under a small offcut, on the desk).

Placeholders: water block (40 x 40 x 12), springs, LED bars, mister, pump, radiator, CPU cooler. x runs to the
viewer's left when seen from the front, y toward the viewer, z up; the plate's face is at y = 0. mm.
"""
import argparse
import json

import cadquery as cq

import cell

RAIL = 25.4
T = 3.175                             # plate, 1/8 in (was 1/4): engraving blanks, cut to size
GAP = 6.0                             # plate back to rails' front: room for a hollow web in the strips (was 3)
YRF = -T - GAP                        # rails' front face
YRB = YRF - RAIL                      # rails' back face
YRC = (YRF + YRB) / 2
TEC, TEC_T, BLOCK = 40.0, 3.8, 12.0
BP = 5.0                              # printed back plate
Y_CH = 4.5                            # chamber's back edge (gasket in front of the strips)
Y_IN = 40.5                           # front of the chamber's hollow
Y_G1, Y_G2 = 42.5, 51.5               # inner and outer panes' backs; 3 mm panes, 6 mm gap
RIB = 0.9                             # the ribs stand 0.6 mm proud, leaving 0.3 mm play
SKIN, WALL = 2.0, 11.0                # chamber walls: two 2 mm skins round a 7 mm air gap
Y_FACE = 55.5                         # frame face, 6 mm; 1 mm behind it for the warming strip
HERE_DXF_SIZE, HOLE_IN, HOLE_D = 152.4, 15.0, 3.2   # bench plate: 6 in square, M3 countersunk holes 15 mm in (plate_dxf.py)
OUT = cell.HERE / "out" / "modules"
COL = {"plate": (0.08, 0.08, 0.09), "peltier": (0.93, 0.93, 0.9), "foam": (0.95, 0.6, 0.7), "print": (0.87, 0.82, 0.74),
       "asa": (0.32, 0.33, 0.36), "steel": (0.25, 0.26, 0.28), "block": (0.72, 0.74, 0.78), "spring": (0.85, 0.6, 0.3),
       "tnut": (0.8, 0.5, 0.2), "rail": (0.62, 0.64, 0.68), "tube": (0.55, 0.75, 0.95), "drain": (0.55, 0.75, 0.6),
       "pump": (0.25, 0.45, 0.7), "fins": (0.75, 0.77, 0.8), "glass": (0.7, 0.85, 0.95, 0.3), "led": (1.0, 0.85, 0.4),
       "mist": (0.85, 0.92, 1.0), "frame": (0.93, 0.93, 0.91), "blade": (0.48, 0.42, 0.33), "gasket": (0.15, 0.15, 0.16),
       "warm": (0.85, 0.3, 0.3), "wall": (0.96, 0.96, 0.95), "cam": (0.1, 0.45, 0.2), "alu": (0.8, 0.82, 0.85)}


def B(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return cell.box(x0, x1, y0, y1, z0, z1)


def cyl(r, length, at, axis):
    return cq.Workplane().add(cq.Solid.makeCylinder(r, length, cq.Vector(*at), cq.Vector(*axis)))


def U(shapes):
    out = None
    for s in shapes:
        out = s if out is None else out.union(s)
    return out


def ribs(sx, pz, s):
    """Three 1 mm ribs each side of the groove, along its length: the plate touches the strip only on these."""
    out = []
    for z in (pz - 5.2, pz - 3.0, pz - 0.8):
        z0, z1 = sorted((s * (z - 0.5), s * (z + 0.5)))
        out += [B(-sx, sx, 0.3, RIB, z0, z1), B(-sx, sx, -T - RIB, -T - 0.3, z0, z1)]
    return out


def channel(sx, pz, s):
    """A sealed air channel in the web, right behind the back ribs, where the cold has the shortest way to the rail."""
    z0, z1 = sorted((s * (pz - 8.0), s * pz))
    return B(-sx + 3, sx - 3, YRF + 1.6, -T - RIB - 1.6, z0, z1)


def ring(a, b, y0, y1, w):
    """A rectangular loop, half-sizes a (x) and b (z), w wide, from y0 to y1."""
    return B(-a, a, y0, y1, -b, b).cut(B(-a + w, a - w, y0 - 1, y1 + 1, -b + w, b - w))


def extrusion(axis, a0, a1, c1, c2):
    """80/20 1010 with a slot in each face. axis x: centred at y=c1, z=c2; axis z: at x=c1, y=c2; axis y: x=c1, z=c2."""
    e = RAIL / 2
    s = cq.Workplane("XY").rect(RAIL, RAIL).extrude(a1 - a0)
    for dx, dy, w, h in ((e - 2, 0, 4.2, 6.5), (-e + 2, 0, 4.2, 6.5), (0, e - 2, 6.5, 4.2), (0, -e + 2, 6.5, 4.2)):
        s = s.cut(cq.Workplane("XY").center(dx, dy).rect(w, h).extrude(a1 - a0))
    if axis == "z":
        return s.translate((c1, c2, a0))
    if axis == "x":
        return s.rotate((0, 0, 0), (0, 1, 0), 90).translate((a0, c1, c2))
    return s.rotate((0, 0, 0), (1, 0, 0), -90).translate((c1, a0, c2))


class Piece:
    """One plate's worth: plate half-sizes px, pz; rails run x from -rx to rx; modules at (x, z)."""

    def __init__(self, px, pz, modules, rx, middle=False, posts=False):
        self.px, self.pz, self.modules, self.rx, self.middle, self.posts = px, pz, modules, rx, middle, posts
        # outer rails' centres: beside the plate's edge for the strips, or behind the corner holes for posts
        self.zr = pz - HOLE_IN if posts else pz + 3.8
        self.ox, self.oz = px - 6.2, pz - 6.2      # the opening the camera sees
        self.cx, self.cz = px + 31.0, self.zr + RAIL / 2 + 14.0  # chamber, outside: double walls, 2 + 7 + 2 mm
        self.sx = px + 8.0                         # strips' length, each way

    def rails_z(self):
        return [-self.zr, self.zr] + ([0.0] if self.middle else [])

    def sandwich(self):
        p, px, pz, zr = {}, self.px, self.pz, self.zr
        p["rails"] = (U(extrusion("x", -self.rx, self.rx, YRC, z) for z in self.rails_z()), "rail",
                      "80/20 1010 rails: the spine" + (", with a middle rail behind the plate" if self.middle else ""))
        p["plate"] = (B(-px, px, -T, 0, -pz, pz), "plate",
                      f"black anodized aluminium, 1/8 in, {2 * px / 25.4:.0f} x {2 * pz / 25.4:.0f} in, no holes: slides in from the side")
        strips, latch, nuts, screws = [], [], [], []
        for s in (() if self.posts else (1, -1)):
            g0, g1 = sorted((s * (pz - 6.2), s * (pz + 0.8)))          # the groove's z span
            r0, r1 = sorted((s * (zr - RAIL / 2), s * (zr + RAIL / 2)))
            b0, b1 = sorted((s * (pz + 0.8), s * (zr + RAIL / 2)))
            strips.append(U([B(-self.sx, self.sx, YRF, -T - RIB, r0, r1).cut(channel(self.sx, pz, s)),  # hollow web against the rail
                             B(-self.sx, self.sx, -T - RIB, 2.3, b0, b1),                 # body beyond the plate's edge, joined to the web
                             B(-self.sx, self.sx, RIB, 2.3, g0, g1),                      # front lip over the plate's edge
                             *ribs(self.sx, pz, s),                                       # the plate touches only these
                             B(-self.sx, self.sx, YRF - 2, YRF, s * zr - 3, s * zr + 3),  # ridge into the front slot
                             B(-self.sx, -px - 0.5, -T - 0.3, 0.3, g0, g1)]))             # closed end
            latch.append(B(px + 0.5, self.sx, -T - 0.3, 0.3, g0, g1).union(B(self.sx, self.sx + 3, -T - 0.3, 2.3, g0 - 1, g1 + 1)))
            for x in (-px + 25, 0, px - 25):
                screws.append(cyl(1.5, 2.3 - YRF + 3.5, (x, 2.3, s * zr), (0, -1, 0)).union(cyl(3, 2.5, (x, 2.3, s * zr), (0, 1, 0))))
                nuts.append(B(x - 5, x + 5, YRF - 4.0, YRF - 2.05, s * zr - 3, s * zr + 3))
        if self.posts:
            self.corner_posts(p, nuts)
        else:
            p["strips"] = (U(strips), "print", "printed strips in the rails' front slots, grooved like a film holder: the plate slides along them and touches only ribs; a sealed air channel in the web behind them")
            p["latch"] = (U(latch), "asa", "printed latch closing the grooves' open end, like a film holder's flap")
            p["strip_screws"] = (U(screws), "steel", "M5 screws from the strips into T-nuts in the front slots")
        bays = [(-zr + RAIL / 2, zr - RAIL / 2)] if not self.middle else [(-zr + RAIL / 2, -RAIL / 2), (RAIL / 2, zr - RAIL / 2)]
        fx = self.px if self.posts else self.sx
        foam = U(B(-fx, fx, YRB, -T - 0.5, a, b) for a, b in bays)          # up to 0.5 mm from the plate's back
        for mx, mz in self.modules:
            foam = foam.cut(B(mx - 30, mx + 30, YRB - 1, 0, mz - 30, mz + 30))
        p["foam"] = (foam, "foam", "1 in XPS board, cut 1-2 mm oversize and pressed in between the rails: trapped on every side, no glue")
        pel, blk, crad, spr, sscr, back, bscr, hose = [], [], [], [], [], [], [], []
        yb = -T - TEC_T - BLOCK                                           # block's back
        for mx, mz in self.modules:
            pel.append(B(mx - TEC / 2, mx + TEC / 2, -T - TEC_T, -T, mz - TEC / 2, mz + TEC / 2))
            blk.append(B(mx - 20, mx + 20, yb, -T - TEC_T, mz - 20, mz + 20))
            c = B(mx - 28, mx + 28, yb - 4, yb + 8, mz - 28, mz + 28).cut(B(mx - 20.3, mx + 20.3, yb, yb + 9, mz - 20.3, mz + 20.3))
            for dx in (-10, 10):
                c = c.cut(cell.rod(mx + dx, yb - 5, yb + 1, mz, 9))
            crad.append(c)
            for dx in (-24, 24):
                for dz in (-24, 24):
                    spr.append(cell.rod(mx + dx, YRB, yb - 4, mz + dz, 7).cut(cell.rod(mx + dx, YRB - 1, yb, mz + dz, 3.6)))
                    sscr.append(cell.rod(mx + dx, YRB - BP - 3, yb + 4, mz + dz, 3).union(cell.rod(mx + dx, YRB - BP - 3, YRB - BP, mz + dz, 7)))
            if self.middle:
                z0, z1 = (0.4, zr + RAIL / 2) if mz > 0 else (-zr - RAIL / 2, -0.4)
                x0, x1 = mx - 60, mx + 60
            else:
                z0, z1, x0, x1 = -zr - RAIL / 2, zr + RAIL / 2, -px, px
            bp = B(x0, x1, YRB - BP, YRB, z0, z1)
            for z in self.rails_z():
                if z0 < z < z1:
                    bp = bp.union(B(x0 + 8, x1 - 8, YRB, YRB + 2, z - 3, z + 3))
                    for x in (x0 + 15, x1 - 15):
                        bscr.append(cell.rod(x, YRB - BP - 3, YRB + 4, z, 5).union(cell.rod(x, YRB - BP - 3, YRB - BP, z, 9)))
                        nuts.append(B(x - 5, x + 5, YRB + 2.05, YRB + 4, z - 3, z + 3))
            for dx in (-24, 24):
                for dz in (-24, 24):
                    bp = bp.cut(cell.rod(mx + dx, YRB - BP - 1, YRB + 1, mz + dz, 3.4))
            for dx in (-10, 10):
                bp = bp.cut(cell.rod(mx + dx, YRB - BP - 1, YRB + 1, mz, 11))
            back.append(bp)
            low = -self.cz - 70
            for k, dx in enumerate((-10, 10)):
                yh = YRB - BP - 14 - 12 * k
                hose.append(U([cell.rod(mx + dx, yh, yb, mz, 8), cyl(4, mz - low, (mx + dx, yh, low), (0, 0, 1)),
                               cyl(9, 22, (mx + dx, yh, low - 22), (0, 0, 1))]))
        n = len(pel)
        p["peltier"] = (U(pel), "peltier", "Peltier module, 40 x 40 mm" + (f" ({n} of them)" if n > 1 else ""))
        p["water_block"] = (U(blk), "block", "40 mm water block, G1/4 barbs on the back (placeholder)")
        p["cradle"] = (U(crad), "asa", "printed cradle holding the water block")
        p["springs"] = (U(spr), "spring", "compression springs, four per module: they press the Peltier onto the plate (placeholder)")
        p["spring_screws"] = (U(sscr), "steel", "heatsink spring screws, M3, through the back plate into the cradle")
        p["back_plate"] = (U(back), "asa", "printed back plate: ridges in the rails' back slots, screwed into T-nuts")
        p["back_screws"] = (U(bscr), "steel", "M5 screws from the back plate into T-nuts in the back slots")
        p["cooling_hoses"] = (U(hose), "tube", "10/13 mm hoses out the back and down, each ending in a quick-disconnect")
        p["t_nuts"] = (U(nuts), "tnut", "T-nuts inside the slots: every screw stops in one")
        return p

    def corner_posts(self, p, nuts):
        """The bench plate: four countersunk M3 corner holes; black nylon flat-head screws through the edge holders' pads
        into T-nuts in the rails' front slots."""
        px, pz = self.px, self.pz
        plate, screws = p["plate"][0], []
        for x in (-px + HOLE_IN, px - HOLE_IN):
            for z in (-pz + HOLE_IN, pz - HOLE_IN):
                plate = plate.cut(cyl(HOLE_D / 2, T + 2, (x, -T - 1, z), (0, 1, 0)).union(
                    cq.Workplane().add(cq.Solid.makeCone(1.6, 3.1, 1.5, cq.Vector(x, -1.5, z), cq.Vector(0, 1, 0)))))
                screws.append(cq.Workplane().add(cq.Solid.makeCone(1.5, 3.0, 1.5, cq.Vector(x, -1.5, z), cq.Vector(0, 1, 0)))
                              .union(cyl(1.4, 1.5 - YRF + 4, (x, YRF - 4, z), (0, 1, 0))))
                nuts.append(B(x - 5, x + 5, YRF - 4.0, YRF - 2.05, z - 3, z + 3))
        p["plate"] = (plate, "plate", f"black anodized aluminium, 1/8 in, {2 * px / 25.4:.0f} x {2 * pz / 25.4:.0f} in, cut from a "
                      "12 in engraving blank; four M3 countersunk corner holes, drilled (plate_dxf.py has a template)")
        p["plate_screws"] = (U(screws), "gasket", "black nylon M3 flat-head screws, flush with the plate, into T-nuts")

    def chamber(self):
        p, ox, oz, cx, cz, zr = {}, self.ox, self.oz, self.cx, self.cz, self.zr
        hx, hz = cx - WALL, cz - WALL
        sh = B(-cx, cx, YRB, Y_FACE + 6, -cz, cz)
        sh = sh.cut(B(-hx, hx, YRB - 1, Y_CH, -zr - RAIL / 2 - 0.3, zr + RAIL / 2 + 0.3))   # open back over the sandwich
        for z in self.rails_z():
            sh = sh.cut(B(-cx - 1, cx + 1, YRB - 0.3, YRF + 0.3, z - RAIL / 2 - 0.3, z + RAIL / 2 + 0.3))
        sh = sh.cut(B(-hx, hx, Y_CH, Y_IN, -hz, hz))                     # light housings and the space in front of the plate
        sh = sh.cut(B(-ox, ox, Y_IN - 1, Y_FACE + 7, -oz, oz))           # the window
        sh = sh.cut(B(-ox - 8.5, ox + 8.5, Y_IN - 0.5, Y_FACE, -oz - 8.5, oz + 8.5))   # glass recess
        for s in (1, -1):                                                 # ridges riding in the rails' top and bottom slots
            sh = sh.union(B(-hx + 10, hx - 10, YRC - 3, YRC + 3, s * (zr + RAIL / 2 + 0.5), s * (zr + RAIL / 2 - 2)))   # reaches past the 0.3 mm clearance to join the wall
        for x in (-hx + 14, hx - 14):
            sh = sh.cut(cyl(2.7, 20, (x, YRC, zr + RAIL / 2 - 1), (0, 0, 1)))
        sh = sh.cut(ring(cx - SKIN, cz - SKIN, YRF + 2, Y_FACE + 6 - SKIN, cx - hx - 2 * SKIN))   # sealed still-air gap
        floor = [(-ox + 10, Y_CH + 1), (ox - 30, Y_IN - 10)]                # ports through the floor, sleeved across the gap
        for x, y in floor:
            sh = sh.union(cyl(6, WALL, (x, y, -cz), (0, 0, 1))).cut(cyl(3.5, WALL + 2, (x, y, -cz - 1), (0, 0, 1)))
        p["chamber"] = (sh, "frame", "printed chamber, open at the back, double-walled (2 mm skins, 7 mm sealed air gap): slides over the rails")
        p["glass_inner"] = (B(-ox - 6, ox + 6, Y_G1, Y_G1 + 3, -oz - 6, oz + 6), "glass", "inner pane, 3 mm, put in from inside")
        p["glass_outer"] = (B(-ox - 8, ox + 8, Y_G2, Y_G2 + 3, -oz - 8, oz + 8), "glass", "outer pane, 3 mm")
        p["glass_gaskets"] = (ring(ox + 6, oz + 6, Y_G1 + 3, Y_G2, 3).union(ring(ox + 6, oz + 6, Y_G1 - 2, Y_G1, 2.5)),
                              "gasket", "gasket cord in printed grooves: between the panes and behind the inner pane")
        p["warm_strip"] = (ring(ox + 8, oz + 8, Y_G2 + 3, Y_FACE, 3), "warm", "warming strip round the outer pane's edge, hidden by the frame face")
        tabs = []
        for s in (1, -1):
            for t in (-0.5, 0.5):
                tabs.append(B(t * ox - 6, t * ox + 6, Y_IN - 3, Y_G1 - 2, s * (oz + 4), s * (oz + 8.5)))
                tabs.append(B(s * (ox + 4), s * (ox + 8.5), Y_IN - 3, Y_G1 - 2, t * oz - 6, t * oz + 6))
        p["snap_tabs"] = (U(tabs), "asa", "printed snap tabs holding the glass from inside (PETG)")
        p["gasket"] = (ring(ox + 4, oz + 4, 2.3, Y_CH, 2.5), "gasket", "gasket cord where the chamber meets the plate and strips")
        blades, leds = [], []
        slit0, slit1 = Y_CH + 2.5, Y_CH + 5.5                             # a 3 mm slit, 7-10 mm in front of the plate
        for s in (1, -1):
            for y0, y1 in ((Y_CH, slit0), (slit1, Y_IN)):
                blades.append(B(-ox, ox, y0, y1, s * oz, s * (oz + 1)))
                blades.append(B(s * ox, s * (ox + 1), y0, y1, -oz, oz))
            leds.append(B(-ox + 10, ox - 10, slit0 - 2, slit1 + 6, s * (hz - 6), s * (hz - 2)))
            leds.append(B(s * (hx - 6), s * (hx - 2), slit0 - 2, slit1 + 6, -oz + 10, oz - 10))
        p["blades"] = (U(blades), "blade", "two blades per side sliding in a track; the gap between them is the slit (card at first)")
        p["led_bars"] = (U(leds), "led", "LED bar on each side, each on its own channel: the Pi switches sides on and off (placeholder)")
        p["mist_plenum"] = (B(-ox + 20, ox - 20, Y_IN - 15, Y_IN - 4, -hz + 1, -oz - 6).cut(B(-ox + 22, ox - 22, Y_IN - 11, Y_IN - 9, -oz - 7, -oz - 3)),
                            "mist", "mist chamber in the floor: mist rises through a slit by the glass")
        p["gutter"] = (B(-ox, ox, 0.3, Y_CH, -oz, -oz + 2), "drain", "gutter at the plate's foot, sloping to the drain")
        ports = [cyl(7, 14, (x, y, -cz - 14), (0, 0, 1)).union(cyl(4, 60, (x, y, -cz - 74), (0, 0, 1)))
                 for x, y in floor]
        p["ports"] = (U(ports), "tube", "push-fit G1/4 bulkheads underneath: drain (gutter) and mist in, tubes hanging below")
        p["thumb_screws"] = (U(cyl(2.5, 18, (x, YRC, zr + RAIL / 2 - 1), (0, 0, 1)).union(cyl(7, 6, (x, YRC, cz + 0.5), (0, 0, 1)))
                               for x in (-hx + 14, hx - 14)), "steel", "thumb screws locking the chamber to the rail's top slot")
        return p


DESK = Piece(76.2, 76.2, [(0, 0)], 150.0)
BIG = Piece(228.6, 152.4, [(x, z) for x in (-152.4, 0, 152.4) for z in (-76.2, 76.2)], 252.6, middle=True)


def desk():
    p, pc = {}, DESK
    xs, zf = pc.rx + RAIL / 2, -280.0
    up = U(extrusion("z", zf + RAIL / 2, pc.zr + 60, x, YRC) for x in (-xs, xs))
    feet = U(extrusion("y", -260, 260, x, zf) for x in (-xs, xs)).union(extrusion("x", -xs + RAIL / 2, xs - RAIL / 2, -240, zf))
    p["stand"] = (up.union(feet), "rail", "80/20 stand: the rails' ends bolt to two uprights with corner brackets")
    cam_y = cell.lens_distance(2 * pc.oz) + 7.65
    yb = cam_y + 22
    post = extrusion("x", -xs + RAIL / 2, xs - RAIL / 2, yb, zf).union(extrusion("z", zf + RAIL / 2, -22, 0, yb))
    p["camera"] = (cell.camera_standin(cam_y), "cam", f"Camera Module 3, lens {cam_y - 7.65:.0f} mm from the plate")
    p["camera_post"] = (post, "rail", "80/20 crossbar and post for the camera")
    p["camera_bracket"] = (B(-12.7, 12.7, cam_y + 3, yb + 12.7, -22, -16).union(B(-14, 14, cam_y + 0.5, cam_y + 3, -22, 14)), "asa",
                           "printed camera bracket")
    top = zf + RAIL / 2
    p["mister"] = (B(20, 90, 0, 70, top, top + 70), "mist", "ultrasonic mister in its water cup, with a small fan (placeholder)")
    p["radiator"] = (B(-70, 70, -230, -178, top, top + 140), "fins", "120 mm radiator and fan (placeholder)")
    p["pump"] = (B(80, 125, -225, -185, top, top + 40), "pump", "12 V pump and reservoir, G1/4 (placeholder)")
    return p


BENCH = Piece(76.2, 76.2, [(0, 0)], 130.0, posts=True)
EDGE_L = {"z": 76.0, "x": 70.0}  # cassette and LED half-lengths: top and bottom run past the corners, sides stop short
LED_D, LED_H = 11.5, -5.0        # the LED's emitting face: 11.5 mm out from the plate's edge, 5 mm below the plate's face
BAR = (2.0, 21.0, YRF, -6.0)     # 1/8 x 3/4 in aluminium flat bar: d range, h range (its back on the rails' front faces)
WALL_OUT = (25.0, 27.0)          # the holder's outer wall, d range
ROOF = 20.0                      # top of the holder and the cassettes' roofs, h
CASSETTES = {"+z": ("parabola", 9.0), "-z": ("flat", None), "+x": ("parabola", 6.0), "-x": ("parabola", 12.0)}


def cassette(kind, f, L, alpha=5.0, v0=6.0, band=13.0):
    """One cassette in the edge's frame: d out from the plate's edge, h above the plate's face, s along the edge.
    The LED faces out of the plate (+h); the cassette's mirror turns its light back over the plate as one sheet tilted
    down alpha. 'parabola': an off-axis parabolic trough, focus at the LED, focal length f. 'flat': a flat mirror, for
    comparison. Returns the printed shell, the mirror film, and the two slit blades."""
    import numpy as np
    a = np.radians(alpha)
    F = np.array([LED_D, LED_H])
    uh = np.array([-np.cos(a), -np.sin(a)])             # the sheet's direction: toward the plate, tilted down
    vh = np.array([-np.sin(a), np.cos(a)])
    if kind == "parabola":
        vs = np.linspace(v0, v0 + band, 28)
        curve = [F + (v * v / (4 * f) - f) * uh + v * vh for v in vs]
    else:                                                # flat: turns +h into uh
        n = uh - np.array([0.0, 1.0]); n /= np.linalg.norm(n)
        t = np.array([n[1], -n[0]])
        mid = F + np.array([0.0, 10.0])
        curve = [mid + k * t for k in np.linspace(-9, 9, 2)]
        if curve[0][1] > curve[-1][1]:
            curve = curve[::-1]
    out = [(c - F) / np.linalg.norm(c - F) for c in curve]
    film = [tuple(c) for c in curve] + [tuple(c + 0.4 * o) for c, o in zip(curve[::-1], out[::-1])]
    back = [tuple(c + 0.4 * o) for c, o in zip(curve, out)] + [tuple(c + 2.0 * o) for c, o in zip(curve[::-1], out[::-1])]

    def prism(pts, l0=-L, l1=L):
        return cq.Workplane("XY").polyline(pts).close().extrude(l1 - l0).translate((0, 0, l0))

    lo = min(curve, key=lambda c: c[1]); hi = max(curve, key=lambda c: c[1])
    shell = U([prism(back),
               cell.box(min(hi[0], lo[0]) - 2, WALL_OUT[0] - 0.2, ROOF - 2, ROOF, -L, L),            # roof
               cell.box(hi[0] - 1.5, hi[0] + 1.5, hi[1], ROOF - 1, -L, L),                          # web to the roof
               cell.box(lo[0], WALL_OUT[0] - 0.2, lo[1] - 1.8, lo[1] - 0.4, -L, L),               # web to the wall
               cell.box(BAR[0] + 0.2, WALL_OUT[0] - 0.2, LED_H + 0.4, ROOF, -L - 2, -L),           # end caps
               cell.box(BAR[0] + 0.2, WALL_OUT[0] - 0.2, LED_H + 0.4, ROOF, L, L + 2)])
    shell = shell.cut(prism(film, -L - 3, L + 3))
    blades = U([cell.box(2.2, 3.2, LED_H + 0.4, 0.6, -L, L),                                       # low blade: also the shield
                cell.box(2.2, 3.2, min(hi[1] + 1.5, ROOF - 2.2), ROOF - 2.2, -L, L)])
    blades = blades.cut(shell).cut(prism(film, -L - 3, L + 3))
    return shell, prism(film), blades


def holder(side):
    """The printed holder along one edge, in the edge's frame. Top and bottom: a strip behind the plate on the rail's front
    face, with pads under the plate's two corners, then a floor and two walls past the edge: the notch for the bar.
    Sides: just the two walls, joined at the ends over the bar; the bar under them sits on the rails."""
    Lc = EDGE_L[side[1]]
    L = Lc + 5
    low = BAR[2] if side[1] == "x" else BAR[2] - 3
    inner = cell.box(0.0, BAR[0], low, -0.3, -L, L)
    outer = cell.box(*WALL_OUT, low, ROOF, -L, L)
    ends = U([cell.box(0.0, WALL_OUT[1], BAR[3], ROOF, -L, -Lc - 2.2), cell.box(0.0, WALL_OUT[1], BAR[3], ROOF, Lc + 2.2, L)])
    if side[1] == "x":
        return U([inner, outer, ends])
    floor = cell.box(0.0, WALL_OUT[1], BAR[2] - 3, BAR[2], -L, L)
    strip = cell.box(-HOLE_IN - 8, 0.0, YRF, -T - 0.3, -BENCH.px, BENCH.px)
    pads = U(cyl(4, 0.3, (-HOLE_IN, -T - 0.3, s), (0, 1, 0)) for s in (-BENCH.px + HOLE_IN, BENCH.px - HOLE_IN))
    body = U([inner, outer, ends, floor, strip, pads])
    for s in (-BENCH.px + HOLE_IN, 0.0, BENCH.px - HOLE_IN):
        body = body.cut(cyl(1.7, 20, (-HOLE_IN, YRF - 1, s), (0, 1, 0)))
    return body


def to_edge(shape, side):
    """Edge frame (X = d out from the edge, Y = h, Z = s along it) to world."""
    pc = BENCH
    if side == "+x":
        return shape.translate((pc.px, 0, 0))
    if side == "-x":
        return shape.rotate((0, 0, 0), (0, 1, 0), 180).translate((-pc.px, 0, 0))
    if side == "+z":
        return shape.rotate((0, 0, 0), (0, 1, 0), -90).translate((0, 0, pc.pz))
    return shape.rotate((0, 0, 0), (0, 1, 0), 90).translate((0, 0, -pc.pz))


def bench():
    """The open bench: the plate on four corner screws, and a light unit on each edge, all out in the open. Each unit: a
    printed holder with a notch, a plain aluminium bar in it (the heatsink; drill two holes), an RGBW LED strip on the bar
    facing out, and a swappable cassette over it whose mirror turns the light back across the plate. The side units' bars
    span between the two rails and screw into them; the top and bottom holders screw to the rails behind the plate and
    hold its corners. Cassettes differ per side here only to compare them: parabolas of 6, 9 and 12 mm and a flat mirror."""
    p, pc = {}, BENCH
    xs, zf = pc.rx + RAIL / 2, -280.0
    up = U(extrusion("z", zf + RAIL / 2, pc.zr + 40, x, YRC) for x in (-xs, xs))
    feet = U(extrusion("y", -260, 260, x, zf) for x in (-xs, xs)).union(extrusion("x", -xs + RAIL / 2, xs - RAIL / 2, -240, zf))
    p["stand"] = (up.union(feet), "rail", "80/20 stand: the rails' ends bolt to two uprights with corner brackets")
    hold, bars, leds, shells, films, blades, scr, nuts = [], [], [], [], [], [], [], []
    for side, (kind, f) in CASSETTES.items():
        hold.append(to_edge(holder(side), side))
        Lc = EDGE_L[side[1]]
        bar = cell.box(BAR[0], BAR[1], BAR[2], BAR[3], -Lc - 5, Lc + 5)
        if side[1] == "x":                                  # side bars: screws down into the rails' front slots
            for s in (-pc.zr, pc.zr):
                bar = bar.cut(cyl(1.7, 10, (19.0, BAR[2] - 1, s), (0, 1, 0)))
                scr.append(to_edge(cyl(1.5, BAR[3] - BAR[2] + 4, (19.0, BAR[2] - 4, s), (0, 1, 0))
                                   .union(cyl(2.8, 1.6, (19.0, BAR[3], s), (0, 1, 0))), side))
                nuts.append(to_edge(B(14, 24, YRF - 4.0, YRF - 2.05, s - 3, s + 3), side))
        else:                                               # top and bottom: holder screws into the rail behind the plate
            scr.append(to_edge(cyl(1.5, -T - 0.3 - YRF + 4, (-HOLE_IN, YRF - 4, 0.0), (0, 1, 0))
                               .union(cyl(2.8, 1.6, (-HOLE_IN, -T - 0.3 - 1.6, 0.0), (0, 1, 0))), side))
            nuts.append(to_edge(B(-HOLE_IN - 3, -HOLE_IN + 3, YRF - 4.0, YRF - 2.05, -5, 5), side))
        bars.append(to_edge(bar, side))
        leds.append(to_edge(cell.box(LED_D - 5, LED_D + 5, -6.0, LED_H, -Lc, Lc), side))
        sh, fi, bl = cassette(kind, f, Lc)
        shells.append(to_edge(sh, side)); films.append(to_edge(fi, side)); blades.append(to_edge(bl, side))
    p["edge_holders"] = (U(hold), "print", "printed edge holders: a notch for the bar and two walls the cassette clips between; "
                         "top and bottom ones also hold the plate's corners")
    p["heatsink_bars"] = (U(bars), "alu", "1/8 x 3/4 in aluminium flat bar, cut to length, two holes drilled: the LEDs' heatsink; "
                          "the side bars sit on the rails")
    p["led_strips"] = (U(leds), "led", "RGBW LED strip (SK6812) on each bar, facing out of the plate")
    p["cassettes"] = (U(shells), "asa", "swappable cassettes, printed: top a 9 mm parabola, sides 6 and 12 mm parabolas, "
                      "bottom a flat mirror, all sending the light down 5 deg across the plate")
    p["mirror_film"] = (U(films), "fins", "mirror vinyl on each cassette's curve")
    p["slit_blades"] = (U(blades), "blade", "two slit blades at each cassette's mouth; the low one also stops the LED's direct light")
    p["unit_screws"] = (U(scr), "steel", "M3 screws into T-nuts: side bars into the rails, top and bottom holders into the rails")
    p["unit_nuts"] = (U(nuts), "tnut", "T-nuts for the light units")
    cam_y = cell.lens_distance(2 * pc.oz) + 7.65
    yb = cam_y + 22
    p["camera"] = (cell.camera_standin(cam_y), "cam", f"Camera Module 3, lens {cam_y - 7.65:.0f} mm from the plate")
    p["camera_post"] = (extrusion("x", -xs + RAIL / 2, xs - RAIL / 2, yb, zf).union(extrusion("z", zf + RAIL / 2, -22, 0, yb)), "rail",
                        "80/20 crossbar and post for the camera")
    return p


def big():
    p, pc = {}, BIG
    yw = YRB - 60
    p["wall"] = (B(-pc.cx - 200, pc.cx + 200, yw - 20, yw, -pc.cz - 260, pc.cz + 200), "wall", "the gallery wall")
    p["wall_brackets"] = (U(B(x - 10, x + 10, yw, YRB, z - 8, z + 8) for z in pc.rails_z() for x in (-pc.px - 8, pc.px + 8)),
                          "asa", "brackets from the rails' back slots to the wall")
    low = -pc.cz - 70
    p["manifolds"] = (U(cyl(6, 2 * pc.px + 40, (-pc.px - 20, YRB - BP - 14 - 12 * k, low - 30 - 16 * k), (1, 0, 0)) for k in (0, 1)),
                      "tube", "supply and return pipes under the piece, in view: plumbing as part of the work")
    return p


def quick():
    """Stage 1: a Peltier on a CPU cooler, a small aluminium offcut on top, lying on the desk, frost side up."""
    p = {}
    p["cooler"] = (B(-45, 45, -45, 45, 0, 40).union(B(-20, 20, -20, 20, 40, 46)), "fins", "a CPU cooler (placeholder)")
    p["fan"] = (cyl(44, 15, (0, 0, -15), (0, 0, 1)), "asa", "92 mm fan")
    p["peltier"] = (B(-20, 20, -20, 20, 46, 46 + TEC_T), "peltier", "Peltier module, TEC1-12706")
    p["offcut"] = (B(-35, 35, -35, 35, 49.8, 56.15), "alu", "aluminium offcut, 70 mm, 1/4 in")
    p["foam_ring"] = (B(-60, 60, -60, 60, 46, 49.8).cut(B(-21, 21, -21, 21, 45, 51)), "foam", "foam sheet round the Peltier, under the offcut")
    p["clamp_screws"] = (U(cyl(1.5, 40, (x, y, 20), (0, 0, 1)) for x, y in ((-30, -30), (30, 30))), "steel",
                         "two nylon screws clamping the offcut to the cooler")
    p["probe"] = (cyl(1.5, 40, (0, -60, 57.5), (0, 1, 0)), "steel", "temperature probe taped to the offcut")
    return p


GROUP = {**{k: "Sandwich" for k in ("rails", "plate", "strips", "latch", "strip_screws", "foam", "peltier", "water_block", "cradle",
                                    "springs", "spring_screws", "back_plate", "back_screws", "cooling_hoses", "t_nuts")},
         **{k: "Chamber" for k in ("chamber", "glass_inner", "glass_outer", "glass_gaskets", "warm_strip", "snap_tabs", "gasket",
                                   "blades", "led_bars", "mist_plenum", "gutter", "ports", "thumb_screws")},
         **{k: "Stand and wall" for k in ("stand", "wall", "wall_brackets")},
         **{k: "Camera" for k in ("camera", "camera_post", "camera_bracket")},
         **{k: "Water and mist" for k in ("mister", "radiator", "pump", "manifolds")},
         **{k: "Quick test" for k in ("cooler", "fan", "offcut", "foam_ring", "clamp_screws", "probe")},
         **{k: "Sandwich" for k in ("plate_screws",)},
         **{k: "Lights" for k in ("edge_holders", "heatsink_bars", "led_strips", "cassettes", "mirror_film", "slit_blades",
                                  "unit_screws", "unit_nuts")}}
APART = {"plate": (190, 0, 0), "latch": (110, 0, 0), "foam": (0, -35, 0), "peltier": (0, -55, 0), "water_block": (0, -75, 0),
         "cradle": (0, -95, 0), "springs": (0, -110, 0), "spring_screws": (0, -150, 0), "back_plate": (0, -130, 0),
         "back_screws": (0, -150, 0), "cooling_hoses": (0, -130, 0), "strip_screws": (0, 25, 0),
         "chamber": (0, 70, 0), "glass_inner": (0, 120, 0), "glass_gaskets": (0, 135, 0), "glass_outer": (0, 150, 0),
         "warm_strip": (0, 160, 0), "snap_tabs": (0, 100, 0), "gasket": (0, 20, 0), "ports": (0, 70, 0), "thumb_screws": (0, 70, 40),
         "offcut": (0, 0, 40), "clamp_screws": (0, 0, 60), "probe": (0, 0, 40)}
APART_Q = {"offcut": (0, 0, 40), "clamp_screws": (0, 0, 60), "probe": (0, 0, 40), "peltier": (0, 0, 20), "foam_ring": (0, 0, 10)}
LAYOUTS = ("desk", "module", "chamber", "big", "quick", "bench")


def layout(name):
    parts = {}
    if name in ("desk", "module"):
        parts.update(DESK.sandwich())
    if name in ("desk", "chamber"):
        parts.update(DESK.chamber())
    if name == "desk":
        parts.update(desk())
    if name == "big":
        parts.update(BIG.sandwich())
        parts.update(BIG.chamber())
        parts.update(big())
    if name == "quick":
        parts.update(quick())
    if name == "bench":
        parts.update(BENCH.sandwich())
        parts.update(bench())
    return {k: (s, COL[c] if isinstance(c, str) else c, w) for k, (s, c, w) in parts.items()}


def render(scad, png, cam, size="1100,850", proj="p", fit=True):
    r = cell.subprocess.run([cell.OPENSCAD, "-o", str(png), f"--imgsize={size}", f"--camera={cam}", *(["--viewall", "--autocenter"] if fit else []),
                             "--colorscheme=Tomorrow", f"--projection={proj}", str(scad)], capture_output=True, text=True)
    if r.returncode or "ERROR" in r.stderr or "Can't open" in r.stderr:
        raise SystemExit(r.stderr[-500:])


def scad(d, parts, file, move=None, hide=()):
    lines = []
    for part, (_, colour, _) in parts.items():
        if part in hide:
            continue
        dx, dy, dz = (move or {}).get(part, (0, 0, 0))
        lines.append(f'color([{", ".join(f"{v:.2f}" for v in colour)}]) translate([{dx},{dy},{dz}]) import("{part}.stl");')
    (d / file).write_text("\n".join(lines) + "\n")


def save(name, parts):
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    for old in d.glob("*"):
        old.unlink()
    apart = APART_Q if name == "quick" else APART
    for part, (shape, _, _) in parts.items():
        cq.exporters.export(shape, str(d / f"{part}.stl"), tolerance=0.05, angularTolerance=0.2)
    rig = cq.Assembly(name=f"frost_{name}")
    for part, (shape, colour, _) in parts.items():
        rig.add(shape, name=part, color=cq.Color(*colour[:3], colour[3] if len(colour) > 3 else 1.0))
    rig.export(str(d / f"{name}.glb"), tolerance=0.2, angularTolerance=0.4)
    rig.export(str(d / f"{name}.step"))
    (d / f"{name}.json").write_text(json.dumps([{"name": p, "label": p.replace("_", " "), "what": w, "placeholder": "placeholder" in w,
                                                 "group": GROUP.get(p, "Other"), "apart": apart.get(p, (0, 0, 0))}
                                                for p, (_, _, w) in parts.items()], indent=1))
    glass = ("glass_inner", "glass_outer")
    scad(d, parts, "view.scad", hide=glass)
    render(d / "view.scad", d / "front.png", "0,0,0,72,0,205,0")
    render(d / "view.scad", d / "back.png", "0,0,0,62,0,25,0")
    if name == "desk":                                   # cut down the middle: the ribbed grooves and the walls' air gap
        cut = ["chamber", "strips", "plate", "rails", "peltier", "water_block", "foam", "glass_inner", "glass_outer"]
        (d / "cut.scad").write_text("".join(
            f'color([{", ".join(f"{v:.2f}" for v in parts[k][1][:3])}]) difference() {{ import("{k}.stl"); '
            f'translate([0, -500, -500]) cube(1000); }}\n' for k in cut if k in parts))
        render(d / "cut.scad", d / "cut.png", "0,0,0,90,0,90,0", proj="o")
        render(d / "cut.scad", d / "cut_groove.png", f"0,-5,{DESK.pz + 12},90,0,90,140", proj="o", fit=False)
    if name in ("module", "chamber", "quick"):
        scad(d, parts, "apart.scad", apart, hide=() if name == "chamber" else glass)
        render(d / "apart.scad", d / "apart.png", "0,0,0,65,0,235,0" if name == "module" else "0,0,0,68,0,215,0")


def sheet():
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 28)
    tiles = [("desk test", OUT / "desk" / "front.png"), ("the sandwich, pulled apart", OUT / "module" / "apart.png"),
             ("the chamber, pulled apart", OUT / "chamber" / "apart.png"), ("scaled up: 18 x 12 in, six modules", OUT / "big" / "front.png")]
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
