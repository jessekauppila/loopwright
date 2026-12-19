# Ribbon stick holder, second version

A fork that takes the place of the SO-101's moving jaw, and a pointed collet
that clicks into its slit nose and holds the stick. Two hose clamps stay on
the nose and squeeze it shut; no bolts. Nothing here has been printed or fitted.

| | First holder | This one |
| --- | --- | --- |
| Plastic, PLA, 0.2 mm | 27 g with supports, plus a sleeve | 11.6 g fork, 3.3 g collet, no supports |
| Print time | 80 min | 39 + 14 min |
| Swing between the stops | 115 degrees | 90 degrees (45 each way) |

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
- **Point.** It reaches 30 mm past the clamps and thins out, so the stick
  bends gradually instead of at one sharp edge. Change `POINT` in `holder.py`.
- **Nose.** A slit along the top, and a cut across it at the fork so that it
  can close. Loosen the clamps two or three turns; they stay in their seats.
- **The stick comes straight out** at the middle of the swing, where the first
  holder turned 45 degrees. Calibrate the gripper joint again after fitting.

## Print

Files in `stl/`, already the right way up, no supports. The collet lies down
so that its layers run along the stick.

## Not known yet

- The clamps: an 8 mm band closing on 18 mm is assumed (`BAND`, `ROOM`,
  `NOSE_R`).
- Whether friction alone holds the stick. Nothing else does: the first
  holder's filament pin, which also sheared in a crash, is gone.
- Strength, by hand, against roughly 50 MPa for PLA: about 14 MPa where the
  nose meets the fork at half the servo's stall torque, and up to about 40
  along the bottom of the nose when the clamps close it fully. ASA would hold
  its squeeze better than PLA. Hitting a stop at speed was not worked out.
- Which side the clamps' screws sit on is free; over the slit was checked.
- The rest of the arm and the cable. The speed model in `ribbon/jaw.py` and
  the viewer describe this holder since Dec 18 (`--holder v1` for the first),
  with its weight guessed: the two clamps were taken as 6 g each.

`layouts.py` and `previews/layouts.png` are the rough layouts this came from.
