# Ribbon stick holder, second version

A fork that takes the place of the SO-101's moving jaw, and a pointed collet
that clicks into its slit nose and holds the stick. Two hose clamps stay on
the nose and squeeze it shut; no bolts. Nothing here has been printed or fitted.

| | First holder | This one |
| --- | --- | --- |
| Plastic, PLA, 0.2 mm | 27 g with supports, plus a sleeve | 12.8 g fork with supports, 3.3 g collet without |
| Print time | 80 min | 45 + 14 min |
| Swing between the stops | 115 degrees | 90 degrees (45 each way) |

## Gripper body without its fixed jaw

`body.py` makes `stl/gripper-body.stl` from the official STEP file: the fixed
jaw cut off where the first holder cut it, and the cut's rim bevelled 1.5 mm.
What is left of the jaw's root is the fork's end stop on that side, so its
faces stay flat. Everything else is the official part: the gripper servo's
pocket and screw holes, the wrist mount, and the camera nut pockets (they sit
in the stop's root, so they stay). Rounding the rim with fillets gave an
invalid solid at every size tried; the bevel is a loft cut instead.

| | Stock body | This body |
| --- | --- | --- |
| PLA, 0.2 mm, supports on | 33.7 g, 1 h 42 min | 27.0 g, 1 h 16 min |

Print it as the file lies, with supports, like the stock body.

**A skeleton body was tried on paper and loses** (Dec 26). `fea.py` compares
bodies by finite element analysis (gmsh and scikit-fem, linear, solid PLA),
held at the wrist mount, under three loads: the gripper servo at stall torque
(about 30 kg cm, Feetech's figure), and the fork hitting each stop at twice
the force that torque gives. `body.py`'s `skeleton()` is the draft: pockets
up into the floor from below, and a hollow under the stop.

| Body | Solid | Printed (PLA, supports) | Stop on the floor's end: stress, movement | Stop on the jaw's root | Servo torque |
| --- | --- | --- | --- | --- | --- |
| This body | 42.6 cm3 | 27.0 g, 1 h 16 min | 7.1 MPa, 0.21 mm | 5.2 MPa, 0.14 mm | 1.5 MPa, 0.03 mm |
| Floor pockets | 38.2 cm3 | 27.8 g, 1 h 22 min | 14.8 MPa, 0.46 mm | 5.8 MPa | 1.8 MPa |
| Floor pockets and hollow | 35.4 cm3 | 27.6 g, 1 h 22 min | 14.8 MPa, 0.46 mm | 5.9 MPa | 1.8 MPa |

Stress is the 99.5th percentile; a finer mesh (170,000 elements) moved these
by under 15%. Hollowing took solid away but the print got heavier and slower:
the slicer already fills thick parts sparsely, and every pocket adds walls.
And the floor, which the fork's horns stop against, worked twice as hard.
The hardest-worked place in this body is that floor, 9 to 16 mm in from the
stop. For a lighter body, try the slicer first (fewer walls, less infill),
or windows through the thin walls, and run them through `fea.py`. Not
measured: absolute strength. A print is weaker than solid PLA, about half
as strong across its layers.

## Build

    hardware/ribbon-stick-holder-v2/build.sh            collet for the 4 mm wand
    hardware/ribbon-stick-holder-v2/build.sh 3 5        collets for other sticks too

It needs the first holder's `build.sh` to have fetched the official files. It
checks the meshes, slices, tests collisions over the travel and while sliding
on, and fails if either end stop is missing.

## How it works

- **End stops.** The gripper body's own flat faces meet the fork at about 45
  degrees each way. Towards the body, the back of the fork lands on a broad
  face; the other way, a horn on each ear lands on the body's side. Keep the
  software to 42 degrees.
- **Those stops need the fixed jaw cut off.** With the stock gripper body the
  stick meets the fixed jaw about 15 degrees from straight.
- **Collet.** Two fingers joined at the point. Pushed in from the front, they
  squeeze past a ring in the nose and click. Once the stick is in, they cannot
  squeeze, so the collet is locked until the stick is pulled. Order: collet,
  stick, tighten. The seat and ring are the first holder's, so its printed
  sleeves fit too (checked in the model).
- **Shear pin.** A piece of 1.75 mm printer filament goes across the nose,
  the collet and the stick, in the solid fork 3.2 mm behind the nose's start
  (moved Dec 27 from the collar: it is now 4 mm from the stick's butt and
  35.2 mm from the mouth, as the first holder and the spinner hubs, so one
  drilled stick and one sleeve fit all three. The seat is 1.7 mm deeper and
  the collar 2 mm shorter to make room; the weights and times in this file
  are from before that). It holds the stick, and it shears in a crash before the servo
  takes the blow (ribbon rule 8). Line the collet's slot up with the nose's
  slit and the holes line up; drill the stick 1.8 mm through the hole. A
  sheared pin is pushed out with a new one.
- **Point.** It reaches 30 mm past the clamps and thins out, so the stick
  bends gradually instead of at one sharp edge. Change `POINT` in `holder.py`.
- **Nose.** A slit along the top, and a cut across it at the fork so that it
  can close. Loosen the clamps two or three turns; they stay in their seats.
- **The stick comes straight out** at the middle of the swing, where the first
  holder turned 45 degrees. Calibrate the gripper joint again after fitting.

## Print

Files in `stl/`, already the right way up. The collet lies down so that its
layers run along the stick, and needs no supports. The fork needs supports
(tree, from the build plate only), for the undersides of its neck and nose.

The first fork (Dec 26) was printed without supports and failed: each horn
disc stood on the bed at a single point, the bottom of one drooped, and it
snapped off. Each disc now has a foot: 45 degree flats tangent to the disc
down to a flat on the bed, kept clear of the servo's hub, and on the lower
ear trimmed at both corners where it would touch the gripper body. The horn
plates' bed contact went from 0.4 to 0.7 cm2 and travel, stops and slide-on
still check clean. Still not checked: the plates' layers stack across them,
so a twist that bends a plate in its own plane pulls partly across layers.
If a plate cracks in use, print the fork in two halves, each on its plate.

## First fit (Dec 27, 2026)

The new gripper body and the fork are on the arm, with the 4 mm stick and the ribbon. Measured with
`ribbon/arm_scan.py`, torque off: the fork swings from 1156 to 2214 (93 degrees) between its stops, against
the design's 90. The gripper's range is set to 1190-2180 (`ribbon/calibration/README.md`). Under power,
`arm_nudge.py --joint gripper` moved it 5 and 10 degrees and back with the stick on, load 40-44 of 1000,
nothing rubbing. From a photo (an estimate): at the middle of its swing the stick points roughly 50-60
degrees off the forearm's line, out of the gripper's front, as the stock jaw does. Not checked yet: the servo
cable loops past the fork's horn plate; and the clamps and pin under a real swing.

## Not known yet

- The clamps: an 8 mm band closing on 18 mm is assumed (`BAND`, `ROOM`,
  `NOSE_R`).
- How hard a crash has to be to shear the pin: not worked out. The first
  holder's pin of the same filament sheared in a crash.
- Strength, by hand, against roughly 50 MPa for PLA: about 14 MPa where the
  nose meets the fork at half the servo's stall torque, and up to about 40
  along the bottom of the nose when the clamps close it fully. ASA would hold
  its squeeze better than PLA. Hitting a stop at speed was not worked out.
- Which side the clamps' screws sit on is free; over the slit was checked.
- The rest of the arm and the cable. The speed model in `ribbon/jaw.py` and
  the viewer describe this holder since Dec 18 (`--holder v1` for the first),
  with its weight guessed: the two clamps were taken as 6 g each.

`layouts.py` and `previews/layouts.png` are the rough layouts this came from.
