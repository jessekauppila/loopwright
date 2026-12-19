# String hand: layouts

Three rough layouts for a tool that replaces the SO-101's jaws. Plain blocks,
drawn on the real gripper body and servo. Nothing is a finished part, and no
layout has been picked yet.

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

**Needed for a real cradle** (`string/pair.py`, two arms in simulation): a lip
about 3 mm proud on each peg's tip, not drawn yet. A collar or plate would then
have to pass over it. The rail's width, 124 mm, cleared the person's hands by
12 mm.

**Checked** (`./check.sh`): no moving part hits the gripper body, the servo or
its own layout's other parts, shut, half way and open. The gripper servo turns
99 degrees, inside its stock range of 110.

**Not checked:** strength, the rest of the arm, the cable, gear teeth, how the
hobby servos grip the collar rods, and the MGN7 sizes, which are from memory.

In every layout the gripper body is printed again without its fixed jaw. The
mount holds the rail at one end only, so it needs stiffening first.

`check.sh` needs `body_cut.stl` and `servo.stl` in `ref/`, copied from
`ribbon-stick-holder-v2/ref/`.
