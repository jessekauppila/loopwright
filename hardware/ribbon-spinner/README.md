# Ribbon stick spinner

A servo at the wrist spins the stick continuously at a fixed tilt, so the tip draws a cone. The arm only places the
spin's centre and moves it slowly. Why: on Dec 26 the dome circle topped out at 0.6 m/s with the holder's motor at
its torque limit, and the ribbon wound round the stick; a steady, balanced spin has no reversals, so torque stops
being the limit. The cost is speed: an STS3215 turns at 45 RPM at most (Feetech's figure), about 0.75 turns a second.

**State: stage 2 of designing-bolt-on-parts, plain blocks. Nothing printed or fitted. Stopped for a choice of
layout.**

    ~/.venvs/cad/bin/python hardware/ribbon-spinner/layouts.py     writes ref/*.stl (gitignored)

The checks below were run by hand with the skill's `clash.py`; there is no `build.sh` yet (stage 6).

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

## Measured from the files, guessed, not checked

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
