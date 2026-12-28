---
title: "Checking and plating a printed part that spins a whole turn, and the one-collet standard"
date: 2026-12-27
category: best-practices
module: hardware/ribbon-spinner
problem_type: best_practice
component: tooling
severity: medium
applies_when:
  - "Designing a 3D-printed part that bolts onto the SO-101 and turns a whole revolution"
  - "Adding a groove, seat or pocket to a part that prints leaning over"
  - "Writing a build script that decides supports from the slicer's warnings"
  - "Putting several parts on one Bambu Studio plate from the command line when one has its own supports"
  - "Drawing a new stick holder or collet seat for the ribbon arm"
tags:
  - so-101
  - openscad
  - collision-check
  - bambu-studio
  - print-supports
  - manifold-mesh
  - collet-standard
  - hose-clamp
---

# Checking and plating a printed part that spins a whole turn, and the one-collet standard

## Context

On Dec 27 the ribbon spinner hub (`hardware/ribbon-spinner/`) was redrawn several times in one sitting: hubs at
30, 45 and 60 degrees (the 20 was dropped), a 1.5 mm pocket over the servo horn, plier windows at the horn screws,
two hose-clamp seats in place of pinch screws, a fatter nose (18 to 20.4 mm) and 6.8 mm driver paths. The hub bolts
to servo 6's horn in place of the moving jaw and turns continuously.

Each redraw turned up a fault that an earlier check had let through, or that only showed at the next stage (build,
slice, plate). A second collet design, drawn for the second stick holder, also caused real confusion about which
collet fits which holder.

Nothing has been printed. Everything here comes from CAD checks, command-line slices and the print shop's preflight.
Earlier sessions were searched for history, but the extractor read no messages from them.

## Guidance

1. **Check a spinning part as itself, with what rides on it, over the whole turn.** Run the clash check on the hub
   and on the "stick" shape (the stick plus both hose clamps and their screw housings) every 10 degrees, against
   servo 6, the gripper body, servo 5 and the wrist. Then turn everything they sweep with the neighbouring joint
   (wrist roll, 0 to 315 in 45s) against servo 5 and the wrist link.
2. **Make the swept shape from the uncut solid.** The finished hub (pocket, windows, holes), turned in 10 degree
   steps, gave a mesh the clash check could not close ("NotManifold"). `solid()` is the body minus the keepout and
   the bed cut. It is never smaller than the hub, so the check errs on the safe side.
3. **Match the slicer's warning on "floating", not "floating regions".** Bambu Studio also says "floating
   cantilever". With the narrow match, the 60 degree hub was logged "no supports" with the warning showing.
4. **End a step on a leaning cylinder in a ramp.** Square hose-clamp seats left islands of about 0.2 mm2 on the
   nose's underside at all three angles (`islands.py` found them; the slicer then wanted supports on all three).
   A 2.4 mm ramp toward the mouth removed them.
5. **Keep helper shapes off tangent.** With the root block level with the nose (10.2 mm) the 45 degree hub had one
   edge shared by more than two faces. Drawn 0.2 mm over (10.4), the mesh was clean.
6. **Place the parts on the plate yourself when one has its own supports.** Studio arranges before per-part
   settings exist. With three hubs on one plate the sliced paths of two crossed and the slice failed ("gcode path
   conflicts"). `spread()` in print-shop's `kit/spinner_plate.py` lines the parts up 65 mm apart.
7. **One collet for every holder: the first holder's slit sleeve.** The standard, from
   `hardware/ribbon-stick-holder/holder.scad`:
   - a 10 mm bore (drawn 10.25);
   - a click ring 6 mm in from the mouth;
   - 39.2 mm from the mouth to the stick's butt stop;
   - the shear pin 4 mm from the butt (35.2 mm from the mouth).

   The spinner hubs follow it. The second holder's fork was moved to it (seat 5.5 to 7.2 mm deep, collar 5 to 3 mm,
   pin from about 9 mm to 4 mm from the butt). The pointed collet is retired. Do not draw another collet.
8. **Say what is measured, estimated and not checked, every time.** The lists are under Examples.

## Why This Matters

- **Sweep check.** The layout's swept stick was clean, yet the 60 degree hub's clamp was 4.8 mm3 into the wrist link
  with the wrist rolled 180 degrees (3.4 at 135). Raising its clamp 4 mm cleared it. A check of the stick's cone
  alone would have passed.
- **Warning match.** The job note would have said "no supports" for a part the slicer flags. That is the fault
  that snapped the second holder's first fork.
- **Ramps and tangent faces.** Both stop the build late, after minutes of slicing, and neither points at its cause
  without the island check or the mesh check.
- **Plate placement.** The failure shows only as "NOT SLICED" unless the log is read.
- **Collet standard.** Two collets with different pin positions meant a stick drilled for one would not pin in the
  other, and Jesse, with two good printed sleeves, could not tell from the reports which holder took them.

## When to Apply

- Any printed part that turns continuously, or through a large angle, beside fixed parts.
- Any build script that reads slicer warnings or builds swept shapes.
- Any feature cut round a cylinder that prints leaning (grooves, seats, rings).
- Any plate with more than one part where one part has its own support settings.
- Any new holder for the ribbon stick: use the sleeve standard above.

## Examples

The swept shape from the uncut solid, and the stick carrying its clamps (`spinner.scad`):

```
module solid() difference() { body(); keepout();
    translate([-50, -50, bed_z - 50]) cube([100, 100, 50]); }
module stick() { along_stick() ... cylinder(d = 6, h = stick_len); clamps(); }
... else if (part == "envelope")
    for (a = [0 : spin_step : 360 - spin_step]) rotate([0, 0, a]) { solid(); stick(); }
```

The warning match (`build.sh`), before and after:

```
if grep -q "floating regions" "$log"; then ...
if grep -q "floating" "$log"; then ...
```

A seat with a ramp where there was a square groove:

```
rotate_extrude($fn = 96) polygon([[nose_d/2 - seat_deep, 0], [nose_d/2 + 1, 0],
    [nose_d/2 + 1, band_w + seat_ramp*(1 + seat_deep)/seat_deep], [nose_d/2 - seat_deep, band_w]]);
```

One plate, three hubs (in print-shop):

```
~/.venvs/cad/bin/python kit/spinner_plate.py spinner-hubs-r01 hub-30 hub-45 hub-60
```

Result: 3 h 5 min, 61.9 g, supports on the 60 degree hub only (8 min). Preflight on the command-line slice ended
PASS and was not logged.

**Measured (from the official files or the meshes):**
- the horn's radius, 10.0 mm, and its face at z 17.5;
- the stock jaw's pocket rim at z 16.0 (1.5 mm deep);
- the gripper body starting 12.4 mm out and rising to 27.9;
- clash and slide-on: pass, all three hubs;
- the 45 degree hub sliced: 12.9 g and 45 min with default walls, 19.6 g and 1 h 8 min at 4 walls and 40% infill.

**Estimated:**
- the pillars between the plier windows, about 84 mm2;
- the hose clamps, about 6 g each;
- tip speeds at 40 RPM with a 60 cm stick: 1.8 m/s at 45 degrees, 2.2 at 60.

**Jesse's measurements:**
- clamp band 8 mm, housing 10.6 mm wide, stamped 8/22, 18 mm outside when closed;
- printed sleeves 9.5 mm across (drawn 9.75);
- screwdriver 6 mm.

**Not checked:**
- the print itself;
- a sleeve in a printed hub;
- how far the clamps close (the seats were made 18.8 mm to grip either way);
- the 20 mm bridged seat on the horn, and bed grip on a 0.6 cm2 rim;
- servo 6 in velocity mode;
- the whole 60 cm sweep on the real arm.

Still open: the second holder's hose-clamp seats are 16.4 mm across, and its README's weights and times predate the
pin move.

## Related

- `hardware/ribbon-spinner/README.md`: the part's log, stages 7 to 9.
- `docs/decisions.md`, 2026-12-27: fixed hubs, hose clamps, the one collet.
- `~/.claude/skills/designing-bolt-on-parts/lessons.md`: the same lessons in one line each.
- In print-shop, `docs/solutions/workflow-issues/check-the-real-slice-and-build-not-the-defaults.md`: read per-part
  settings back from the real slice. The closest neighbour to point 6.
- In print-shop, `docs/solutions/workflow-issues/bambu-studio-two-nozzle-projects-built-outside-the-window.md`:
  Studio putting preset values back over settings a script wrote.
