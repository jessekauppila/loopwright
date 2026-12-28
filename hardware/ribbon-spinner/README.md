# Ribbon stick spinner

A servo at the wrist spins the stick continuously at a fixed tilt, so the tip draws a cone. The arm only places the
spin's centre and moves it slowly. Why: on Dec 26 the dome circle topped out at 0.6 m/s with the holder's motor at
its torque limit, and the ribbon wound round the stick; a steady, balanced spin has no reversals, so torque stops
being the limit. The cost is speed: an STS3215 turns at 45 RPM at most (Feetech's figure), about 0.75 turns a second.

**State (Dec 26): layout C chosen (Jesse: "Sure"). The hub is designed and checked through release; nothing is
printed or fitted. Servo 6 has not been put in velocity mode.**

## The hub (layout C)

Servo 6, the gripper servo, spins; a printed hub replaces the moving jaw on its horn and holds the stick at a fixed
angle off the spin axis. The wrist roll and wrist flex aim the spin axis. No new servo, no new cable.

| File | What it is |
| --- | --- |
| `spinner.scad` | Every dimension, the hub, and the shapes the checks use |
| `build.sh` | Builds every print file, cleans them, slices them, and runs every check; stops at the first failure |
| `islands.py` | Finds layers that would start in mid-air (Bambu Studio's warning names no place) |
| `layouts.py` | Stage 2's blocks, and the reference shapes in the jaw frame (`ref/`, gitignored) |
| `previews/` | `hub-45.png` (four sides), `mounted-45.png` (on the gripper with 200 mm of stick), `hubs.png` (30, 45, 60 side on), `stage3-hub.png` (before the keepout and finish), `layout-*.png` |

    hardware/ribbon-spinner/build.sh          about 7 minutes; stl/ and log/ are gitignored

### What to print

| File | Print | PLA, 0.2 mm | Note |
| --- | --- | --- | --- |
| `stl/hub-45.stl` | as it lies, the pocket's rim on the bed, **no supports**, a brim (only the rim, 0.6 cm2, is on the bed under a 68 mm part that leans) | 13.0 g, 44 min | The one to print first |
| `stl/sleeve-6mm.stl` | upright, lip down, no supports | 1.8 g, 22 min | For the 6 mm tube |
| `stl/sleeve-4.5mm.stl` | the same | 2.3 g, 24 min | Only for the tapered kit rod's 4.5 mm butt |
| `stl/hub-30.stl` | as the 45, no supports | 13.8 g, 46 min | Later: for spinning toward the camera, tip 32 cm off the axis |
| `stl/hub-60.stl` | as the 45, **supports on** (the slicer finds a floating cantilever without) | 14.9 g with supports, 55 min | Later: the fastest, tip 53 cm off the axis, spin axis up |

The seat on the horn is the pocket's ceiling: a bridge 20 mm across, 1.5 mm above the bed, so it will be rougher than
a face printed on the bed. The window ceilings bridge 8.6 mm. If the seat prints badly, `pocket_d = 0` puts the flat
face back on the bed.

Job note: `~/GitHub/print-shop/inbox/loopwright-spinner-hub45-r01-job.md` (print ID spinner-hub45-r01; the hub and the 6 mm sleeve).

ASA holds a clamp's squeeze better than PLA (the first holder's lesson); PLA is fine for a first fit.

What else it needs, all as for the first stick holder unless said:
- the four screws that hold the moving jaw (or the first holder) to the horn now: the hub's plate under their heads is
  3.5 mm, the stock jaw's. Blue threadlocker on them is worth it: the horn now turns one way all the time.
- two small hose clamps, an 8 mm band closing on 18.8 mm (the seats are 9.5 mm wide, 13 mm apart). Jesse's
  clamps: band 8 mm, housing 10.6 mm wide, stamped 8/22, 18 mm outside when closed (his measurements, Dec 27); their
  smallest inside size is not known, so the nose was made 20.4 mm and the seats 18.8. They replace the two M3 pinch screws (Dec 27);
- a short piece of 1.75 mm filament as the shear pin through the hub, the sleeve and the stick (drill the tube 1.8 mm
  through the pin hole);
- the stick: a carbon tube 6 mm outside, 4 mm inside, cut to 60 cm (WHABEST 6x4x1000 mm, about 24 g a metre, stated by
  the listing and matching carbon's density);
- a ball-bearing swivel with a snap at the stick's far end, the ribbon on the snap (emma kites size 4 was the pick);

### How it works

- **Horn.** The four horn screws drop straight down paths 6.8 mm across (5.6 until Dec 27; Jesse's driver is 6 mm) through the hub to their seats, 3.5 mm above
  the horn, where the stock jaw seats them. The paths come out of the neck's sides as ovals; that is the driver's way
  in. A 6 mm recess clears the horn's centre screw.
- **Pocket (Dec 27, asked for by Jesse).** The hub drops 1.5 mm over the horn, as the stock jaw does (its rim ends at
  z = 16.0, pocket radius 10.0, both measured; here 10.15 for a printed fit). The rim is radius 11.5; the gripper body
  starts 12.4 out. It centres the hub and takes side load off the screws.
- **Plier windows (Dec 27, asked for by Jesse).** Above each horn screw's seat a window 8.6 mm wide and 6 mm high
  opens to the side: the head's path and 1.5 mm each side for a jaw, so a stripped head can be gripped. Mounted, the
  gripper body covers the +y side below 27.9; turn the hub by hand until the screw faces the open side. Between the
  windows four pillars are left, about 84 mm2 in all (a rough estimate, not measured on the mesh), near the relief cut's 86. Windows wide enough for
  ordinary pliers would meet each other: the heads are 9.9 mm apart. Socket-head screws are the better defence.
- **Clamp (Dec 27, Jesse's choice).** The collet seat is the first holder's: a 10 mm bore with a ring the sleeve's
  groove snaps over, a 3 mm slit, a cross cut that frees the pinching part from its root, and the pin hole 4 mm from
  the butt, all measured from the butt stop, so the first holder's sleeves fit (`build.sh` builds them from
  `../ribbon-stick-holder/holder.scad`). The squeeze is the second holder's: a round nose with two seats for hose
  clamps, no pinch screws, lugs or nuts. Each seat ends in a ramp toward the mouth; a square step left islands of
  0.2 mm2 on the leaning nose's underside. The clamps' screw housings go over the slit, the side toward the spin
  axis, and are in the collision check that way (8 mm high, 12 x 16: ASSUMED). The second holder's pointed collet
  uses the same bore and ring, and from Dec 27 the same pin position.
- **Angle.** `cone` is the stick's angle from the spin axis: 30, 45 or 60 degrees, one hub each (20 was dropped on
  Dec 27: about 0.8 m/s at the tip). Past 45 the keepout over the body is flat, not a 45 degree cone, so the 60 hub
  needs supports; its clamp is 4 mm higher still, because with the wrist rolled 135 to 180 degrees the wrist link came
  4.8 mm3 into its sweep. The stick leans
  between two horn screws. Its butt sits far enough out that the bore stays clear of the drivers' paths.
- **The gripper body.** Rises to 27.9 mm (z, jaw frame) from 12.4 to 30 mm out from servo 6's axis, round its +y side
  (measured on the official body). Below 28.9 the hub is only its round foot, radius 11 (the horn is 10); beyond it,
  the hub's underside is a 45 degree cone rising outward. That keeps it clear over a whole turn and prints without
  supports. For the 45 degree hub the stick's line then crosses the axis 31.6 mm up rather than 25.5.
- **No counterweight.** To balance the 45 degree hub (14.4 g, 13.8 mm off the axis), the tube (14.6 g, its middle
  227 mm off), the sleeve and a swivel (guessed 1.5 g at 439 mm), about 4,200 g mm has to go opposite: 280 g at 15 mm,
  or 105 g at 40 mm. That is more than everything it would balance. It is not needed at this speed: at 45 RPM the
  out-of-balance force is about 0.09 N (9 grams' weight), and with the spin axis level it asks servo 6 for at most
  0.04 N m, about 1.4% of its stall torque (30 kg cm, stated). With the spin axis straight up, gravity asks nothing.
  A faster motor changes this: at 3 turns a second the force is about 1.5 N.

| Hub | Stick's line crosses the axis | Butt stop from there | Tip of a 60 cm stick off the axis | Tip speed at 0.6 to 0.75 turns a second |
| --- | --- | --- | --- | --- |
| 60 | 36.9 mm up | 15.5 mm | 533 mm | 2.0 to 2.5 m/s |
| 45 | 33.0 mm up | 20.5 mm | 439 mm | 1.7 to 2.1 m/s |
| 30 | 25.5 mm up | 30.7 mm | 315 mm | 1.2 to 1.5 m/s |

Tip speeds are estimates: Feetech's no-load speed, less for load.

### Before it spins (not done here; `ribbon/*.py`)

- Servo 6 must be put in velocity mode (LeRobot's `OperatingMode.VELOCITY`, 1), and back to position mode after.
- The position limits `arm_range.py` wrote into servo 6 (956 to 1782) and LeRobot's lower gripper limits (torque 500,
  current 250) were set for the holder. Check what each does in velocity mode before the first spin.
- Recalibrate the gripper joint afterwards if it goes back to holding the first holder.

## The three layouts

Jaw frame, as for both stick holders: servo 6's axis is z, the tool points along -y, the wrist roll's axis runs along
y at x = -20.2. All three spin a 60 cm, 6 mm carbon tube at 45 degrees off the spin axis (`CONE`) from a hub
8 mm off the horn (`HUB`). The tip draws a circle of radius 42 cm; at 0.6 to 0.75 turns a second that is
**1.6 to 2.0 m/s** (estimate: Feetech's no-load speed, less for load; same for every layout, same servo).

| | A: yoke on servo 6 | B: plate on the wrist roll | C: hub on servo 6 |
| --- | --- | --- | --- |
| Picture | `previews/layout-A.png` | `previews/layout-B.png` | `previews/layout-C.png` |
| What spins | the spare servo (servo 7) | servo 7, or servo 6 moved there | servo 6 itself, in velocity mode |
| Spin axis | along the forearm at jaw 45; servo 6 tilts it | across the forearm; roll and wrist flex aim it | across the forearm (servo 6's axis); roll and wrist flex aim it |
| Stick's root (cone apex) | 65 mm out from servo 6's axis, about 88 mm past the roll's horn face | on the roll axis, 47 mm past the horn face, 26 mm to the side | on servo 6's axis, 26 mm out from its mid-plane |
| Comes off | the moving jaw / stick holder | the gripper body below its top 10 mm, servo 6, the jaw | the moving jaw / stick holder |
| Goes on, solid volume of the blocks | ears, two arms and a cage, 27 cm3; hub 3 cm3; servo 55 g (retailers' figure) | stock mount and cage, 31 cm3; hub 3 cm3; a servo 55 g | hub, 3 cm3 |
| Weight change at the wrist (estimate) | about +70 to +85 g, its centre 57 mm past the roll's horn face | about -20 to -50 g | about -20 g (the holder off, a hub and a counterweight on) |
| Clash, worst, mm3 (stock jaw's own: 0.2) | 0 from jaw 30 to 76; at jaw 0 to 20 the cage, hub and stick hit the gripper body (up to 4,425) | 0 at every roll angle tried (0 to 315 in 45s) | 0 at roll 0 to 315 in 45s, with the stock gripper body, fixed jaw on |
| Usable travel | jaw 30 to 76: the spin axis tilts 15 degrees one way and 31 the other | the roll's whole range | not needed: servo 6 is the spinner |
| New cable for servo 7 | chained off servo 6's second port; crosses only servo 6's 46 degrees of tilt, as a slack loop | servo 6's cable, through the roll as today | none |
| What it keeps | the jaw tilt, live | nothing of the gripper | the gripper body; the spare servo stays a spare |

What each check covered: each block as a separate mesh against servo 6, the stock gripper body, servo 5 and the
wrist link (all from the official SO-101 files and URDF, in the same frame as the second holder's references, checked
to 0.1 mm against them). The swept stick is the first 200 mm of the stick turned a whole revolution about the spin
axis. Every run's control forced the shapes together first and saw an overlap.

## Recommendation: C first, A if a live tilt turns out to matter

- **C is one 3 cm3 printed hub** on a motor that is already there and already wired. Every check is clean with the
  stock gripper body, fixed jaw on. It tests the whole idea, spinning, the counterweight and the swivel, at the same
  speed as A or B, because it is the same servo.
- **B is the same spin axis as C** with more parts and a servo moved; it gains only weight, about 40 g lighter than C.
  Keep it in mind if the wrist runs hot.
- **A adds about 80 g, 57 mm further out**, which loads wrist flex and the shoulder more (about 0.08 N m more on wrist
  flex at rest, against about 2.9 N m stall: an estimate). What it buys is servo 6 tilting the spin axis while it
  spins, 46 degrees of it. Wrist flex already tilts the axis, so A pays off only if tilting the cone at the wrist
  and moving the arm separately both turn out to be wanted.
- **This differs from the plan going in**, which was A. The checks did not rule A out; C simply does the first test
  with almost nothing new.

## The part's log

| Stage | Changed | Clash over travel (worst, mm3) | Slide-on against stock | Pieces, mesh | Weight (stock part's) | Print time, bed contact | Sharp / rounded edges |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 Interface | Official SO-101 files placed in the jaw frame: servo 6, gripper body, servo 5, wrist link, moving jaw | Stock jaw on servo 6: 0.2. Stock body on the wrist link: 34 at roll 180, 0 elsewhere | Not checked (A keeps the stock jaw's ears, B the stock body's mount, C is a hub on the horn) | Stock files read whole by `print_check.read` | Not sliced. Stock jaw 20.7 cm3 solid; stock body 33.7 g with supports (the second holder's slice) | Not checked | Not checked |
| 2 Layout | Three layouts in blocks: A, B, C | A: 0 from jaw 30 to 76, 4,425 at jaw 0. B: 0 (mount equals the stock body's, 34 at roll 180). C: 0 | Not checked | Blocks only; meshes not cleaned | Solid volumes above; not sliced | Not checked | All sharp (blocks) |
| 3 Function | C only. Hub on the horn: four screws through a 3.5 mm plate (stock jaw's), straight driver paths, centre-screw recess; the first holder's clamp, bore and sleeves at 20, 30, 45 degrees (as built then); horn face on the bed | Hub over a whole turn, 15 degree steps: 0.1 (servo 6's horn face), but 68 against the gripper body at 45 to 165 degrees, from the neck: fixed by the keepout in stage 4 | Not checked | 1, clean after making the lugs hull onto the nose (2 bad edges where faces coincided) | 13.3 g (stock jaw not sliced) | 45 min; 3.2 cm2. The slicer found floating regions: a 0.3 mm2 island where the nose left the root past its rounded edge; fixed (root 0.5 mm deeper, nose started inside it) | Rounded: blocks 2 mm, mouth chamfered. Sharp: hole and slot edges, the foot |
| 4 Strength | A revolved 45 degree keepout over the gripper body's top (27.9 mm, measured), so the neck is only the round foot below 28.9; the stick's crossing point raised to 31.6 mm (45 degree hub) so the clamp's underside clears it. Thinnest section between stick and horn: the relief cut, 86 mm2 (the half-round under the bore, the first holder's); next, the neck at the four driver paths, 282 mm2. At the relief cut the spinning stick's weight and spin bend it about 0.07 N m, about 0.7 MPa, against roughly 50 MPa for solid PLA (half that across layers): no rib needed | 0.1 at every angle, every hub; envelope against servo 5 and wrist at roll 0 to 315: 0 | Lowered onto the horn along its axis, 0 to 20 mm: 0.1 at 0 (the horn face), 0 after | 1, clean | 14.3 g | 49 min, 3.2 cm2; no supports | As stage 3 |
| 5 Finish | One shape: foot and clamp root joined by their hull, tapering to the nose. The inside corner where the foot meets the 45 degree underside rounded 3 mm (3, 2 and 1 tried; 3, the largest, still clears over a turn). The bed edge chamfered 0.5 mm. Looked at from four sides twice; the clumsiest thing left, the driver paths opening on the neck as ovals, stays: the screw heads must pass straight down | 0.1, every hub, every angle | 0.1 at 0, 0 after | 1, clean | 14.4 g | 49 min, 2.9 cm2; no supports (hub 20: supports) | Rounded: the neck's inside corner 3 mm, the clamp's blocks 2 mm, the lugs hulled onto the nose (no corner under them), the mouth. Chamfered: the bed edge 0.5 mm. Sharp: the edges of holes, slit, relief cut, nut traps and the seat's shoulders |
| 6 Release | `build.sh`: every print file (three hubs, two sleeves), cleaned, sliced, island check, clash over a whole turn for hub and 200 mm of stick, the swept envelope against servo 5 and the wrist over the roll, slide-on, pictures; stops at the first failure. Job note written | As stage 5 | As stage 5 | 5 files, clean | Hub 45: 14.4 g; sleeves 1.8 and 2.3 g | See "What to print" | As stage 5 |
| 7 Pocket, windows, 60 (Dec 27) | The hub drops 1.5 mm over the horn; a plier window at each horn screw; hubs now 30, 45, 60 (20 dropped); the 60 with a flat keepout, raised 4 mm | Hub and 200 mm of stick over a whole turn, all three: pass. Envelope over the roll: pass (the 60 was 4.8 against the wrist link at roll 180 before the 4 mm) | Lowered onto the horn, 0 to 20 mm: pass, all three | 1, clean, all three | 14.8 g (45) | 51 min; 0.6 cm2 on the bed, 6.3 cm2 over air (the pocket's ceiling and the windows: bridges) | As stage 5; the windows' edges sharp |
| 8 Hose clamps (Dec 27) | Pinch screws, nuts and lugs off; two hose-clamp seats on a round nose, each ending in a ramp; the root block lowered to the nose | Hub, and stick with both clamps and their housings, over a whole turn, all three: pass. Envelope over the roll: pass | Pass, all three | 1, clean, all three | 11.3 g (45), plus two clamps (guessed 6 g each) | 42 min; 0.6 cm2 on the bed, 6.1 cm2 over air | The seats' ramps; the rest as before |
| 9 Fatter nose (Dec 27) | Nose 18 to 20.4 mm so the seats are 18.8 across, for clamps that may not close under about 16.7; root block to match | All three, hub and stick with clamps over a turn, envelope over the roll: pass | Pass, all three | 1, clean (level with the nose the root left an edge with more than two faces on the 45; 0.2 mm over cured it) | 13.0 g (45) | 44 min; 0.6 cm2 on the bed, 6.3 cm2 over air | As stage 8 |

## Measured from the files, guessed, not checked (layouts, Dec 26)

- **Measured from the official files:** the STS3215's case, 45.4 x 24.8 mm; its shaft 12.5 mm from the case's centre;
  the horn, radius 10, its face 17.7 mm from the case's centre along the shaft; the horn screw's head standing about
  0.6 mm proud (a hub without a recess for it touched it: 14 mm3); servo 6's horn on its +z side in the jaw frame.
- **Stated by others:** the servo's 55 g and 45 RPM.
- **Guessed:** the weights of printed parts (solid volume, not sliced), the tip speeds under load, the wrist torque.
- **Not checked:**
  - the rest of the arm and the table against the stick's whole 60 cm cone. It depends on the pose, so it belongs in
    the arm's model (`ribbon/arm_pose_sim.py`) once a layout is chosen;
  - A over the wrist roll's range (checked at roll 0 only);
  - for C, whether servo 6 runs in velocity mode with the position limits `arm_range.py` wrote to it (956 to 1782),
    and LeRobot's lower torque and current limits for the gripper (500, 250); both need changing for the spinner;
  - the counterweight's size, the hub's clamp on the tube, the swivel at the tip (stage 3).

## The hub: measured, guessed, not checked

- **Measured from the official STEP of the moving jaw:** the horn holes (four 3.2 mm on a 7 mm radius at 45 degrees),
  the counterbores (5.4 mm, seats at z = 21), the plate under them (3.5 mm), the horn face (z = 17.5), the centre
  recess (6 mm, 1.5 deep). Sampled on a 0.5 mm grid, the hub's interface never removes material the stock ear has; the
  stock's teardrop holes suit printing on its side, and the hub prints the other way up.
- **Measured from the official body:** its height round servo 6 (27.9 mm from 12.4 to 30 mm out).
- **Computed:** volumes, centroids, the section areas, the imbalance (with the tube at 24 g a metre).
- **Guessed:** the swivel's weight (1.5 g), the loads (the stick's own weight and spin; the ribbon's pull is left out),
  strength across layers (half of solid PLA's), and the fit tolerances (the first holder's, which fit its sleeves).
- **Not checked:** the whole 60 cm cone against the rest of the arm and the table (pose-dependent; for the arm's
  model); servo 6 in velocity mode with its stored limits; how long the horn screws stay tight spinning one way; the
  print itself.
