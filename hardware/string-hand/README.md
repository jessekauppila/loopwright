# String hand: layouts

## The one to build: pegs sideways

![Open, from four sides](previews/sideways-open.png)

`sideways.py` draws the hand that works in simulation (`string/roll.py`). The
rail lies along the gripper and the pegs stick out of its side. The gripper
servo turns a sector, whose rack slides the inner carriage; a 14-tooth pinion
in the middle of the rail makes the outer one mirror it. 99 degrees of servo
opens the pegs from 10 to 85 mm. No extra motor. About 125 g, estimated.

**Checked** (`./check.sh`, 75 checks with the older layouts): no part hits the
gripper body, the servo, or each other, shut, half way and open; nor the wrist
at any roll. The frame meets the gripper body on purpose, where the fixed jaw
was: they print as one. The teeth that pass the wrist are 1 mm short.

**Not checked:** strength and bending (the rail hangs 124 mm from one end),
whether teeth this small print and run well, screws, and the servo's cable.

## Earlier layouts, pegs in line

Three rough layouts for a tool that replaces the SO-101's jaws. Plain blocks,
drawn on the real gripper body and servo. Nothing is a finished part. The
spreading pegs are the one being taken further.

![Spreading pegs with real gear teeth and lips](previews/spreading-pegs.png)

![Spreading pegs shut and open; with collars, one loop dropped; push plate](previews/layouts.png)

| | Spreading pegs (recommended) | With a collar on each peg | Fixed pegs, push plate |
| --- | --- | --- | --- |
| Motors beyond the arm's six | none | two hobby servos | none |
| What the gripper servo does | slides the pegs 10 to 85 mm apart | the same | pushes the plate 54 mm |
| Can close on a crossing, then open | yes | yes | no |
| Can drop one loop and keep the other | no | yes, 13 of 18 in simulation | no |
| Weight, estimated | 105 g | 142 g | 51 g |
| Must be bought | MGN7 rail, two carriages | the same, two servos | dowel |

The weight replaces that of both stock jaws.

**Needed for a real cradle** (found with the earlier layout, `string/pair.py`): a
14 mm bead on each peg's tip, set 2 mm outward so the pair can shut. A collar
or plate cannot pass it, so this and dropping one loop do not go together yet. The rail's width, 124 mm, cleared the person's hands by
12 mm.

**Checked** (`./check.sh`): no moving part hits the gripper body, the servo or
its own layout's other parts, shut, half way and open. The gripper servo turns
99 degrees, inside its stock range of 110.

**Not checked:** strength, the rest of the arm, the cable, whether printed
teeth this small run well, and how the hobby servos grip the collar rods. The
MGN7 sizes match a bearing shop's listing, not the maker's drawing.

**Gears:** module 1, from `cq_gears` (Apache-2.0, commit e73874c), with 0.15 mm of
backlash, a guess. 43 teeth a turn on the servo, a 14-tooth idler, two racks.
They mesh without overlapping, shut, half way and open.

In every layout the gripper body is printed again without its fixed jaw. The
mount holds the rail at one end only, so it needs stiffening first.

`check.sh` needs `body_cut.stl` and `servo.stl` in `ref/`, copied from
`ribbon-stick-holder-v2/ref/`.
