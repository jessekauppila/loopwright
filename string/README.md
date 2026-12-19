# String

What can an SO-101 hold a loop of string with, and let go of it with? A
simulated arm, two wall pegs standing in for a person's hand, and a closed
loop. Nothing here has been tried with real string or a real arm.

![Position 1 with the stock jaws, and with a fork](../docs/string-bench.jpg)

It reads the arm from a clone of TheRobotStudio's SO-ARM100 in
`~/GitHub/SO-ARM100`; set `SO_ARM100` if yours is elsewhere.

    .venv/bin/python string/view.py jaws carry      watch one move in Rerun
    .venv/bin/python string/compare.py              450 runs, every tool and move
    .venv/bin/python -m pytest string

| File | What it does |
| --- | --- |
| `bench.py` | The arm, the wall, the string and six tools |
| `ik.py` | Joint angles that put the pegs where they are wanted |
| `moves.py` | Four moves, and what is measured |
| `compare.py`, `view.py` | The comparison, and Rerun recordings |
| `cradle.py` | A real cat's cradle, taken by floating pegs |
| `pair.py` | The same, taken by two SO-101s |

## What it showed (Dec 19, 2026)

Each tool and move ran 18 times: three frictions, two stretches of string, and
the wall where the arm thinks it is or 5 mm off two ways.

| Tool | Take the loop, put it back | Hold at 2 N | Let go while taut | Hardest pull while letting go |
| --- | --- | --- | --- | --- |
| Pegs on the stock jaws | 8 | 18 | 18 | 3.0 N |
| Plain fork | 18 | 18 | 4 | 5.5 N |
| Fork, pegs draw back | 18 | 18 | 18 | 5.2 N |
| Fork, plate pushes the loop off | 18 | 18 | 18 | 3.0 N |
| **Spreading pegs** | 18 | 18 | 18 | 3.0 N |
| Spreading pegs, a collar on each | 18 | 18 | 18 | 2.9 N |

- **Spreading pegs came out best with no extra motor.** Two pegs that stay
  parallel and slide apart, driven by the gripper servo. They carry the slack
  loop that the stock jaws lose, and let go by closing. A fixed fork cannot
  pinch a crossing and then open inside the figure, which is how a person
  takes a cradle. That pinch has not been simulated.
- **Dropping one loop and keeping the other worked 13 times in 18** (3, 4 and
  6 of 6 from slippery to rough), with a collar pushed along one peg. It needs
  two more motors. The kept side goes slack and can bounce off its peg; having
  the arm take up the slack at once raised it from 8.
- **Holding is easy; letting go is the problem.** A taut string grips a peg
  and is dragged along by it. The partner would feel the pull double.
- **Push the loop off; do not draw the pegs out.** Both worked every time, but
  pushing barely raises the pull.
- **The stock jaws let go just as gently,** by closing, with no extra motor.
  Their weak spot is carrying a slack loop: it slid off when slippery, and one
  aim error made them touch the wall's pegs (by 0.7 mm).
- **A lip on the pegs made nothing better** and letting go worse.
- **A fixed fork goes in on its side, then rolls.** Wide enough to hand a loop
  back, it is too wide to enter a hanging one straight.
- **The arm's level reach is small:** about 0.24 to 0.36 m high when drawn back.
- **Holding takes 33 to 46% of stall torque** at the elbow, under LeRobot's
  50% cap but not by much. Whether servos overheat was not worked out.

## Two arms take a cat's cradle (Dec 19, 2026)

![Pinch, pull out, scoop under, open, and Soldier's Bed](../docs/string-pair.jpg)

    .venv/bin/python string/pair.py                 play it and open it in Rerun
    .venv/bin/python string/pair.py --sweep         27 runs with the arms
    .venv/bin/python string/cradle.py               105 runs with floating pegs

A cradle has a crossing on each side, so taking one needs two hands. Six posts
stand in for the person. Each pair of pegs pinches its crossing, pulls it out
over the side string, scoops under, comes up through the middle and opens; the
person lets go. Done right it makes Soldier's Bed: an X between two straight
sides. That X is what is scored.

Each row is 21 runs: three frictions, and the cradle where the arms think it
is or 4 mm off, six ways.

| Who takes it | Soldier's Bed |
| --- | --- |
| Floating pegs, from 40 degrees down to 60 up | 13 |
| the same, without lips on the pegs | 5 |
| the same, with string passing through string | 6 |
| Floating pegs, 50 down to 80 up | 8 |
| Floating pegs, 30 down to 40 up: all an SO-101 can reach | 6 |
| **Two SO-101s, 30 down to 40 up** | **1** |

- **It can be done, and is nowhere near reliable.** The arms' one success was
  with the aim perfect and middling friction. It is a fixed motion, played
  blind. The result is touchy: small changes to the start move these counts by
  a few either way.
- **The arm's reach is the first limit.** It cannot point the pegs steeply down
  and then steeply up in the same place. Tilting the pegs on the hand did not
  help; nor did shorter pegs, which gave room but lost the figure.
- **The pegs need lips for this,** 3 mm, though they did not help with a plain
  loop above.
- **The last pull is too hard:** the wrist reached its torque limit and the
  shoulder held at 64% of stall. Stop at less than 2 N.
- Guessed: the person's hands pull apart at 4 N, give way, and stay centred.

## Do not trust it for

- **How the string moves when slack.** It is modelled at 20 g a metre, perhaps
  ten times real cord, because the solver turned lighter string to elastic.
- **Friction.** 0.15 to 0.5 are guesses, and the plain fork's result depends on them.
- **String through plastic.** The string passes through the arm's own parts.
  In this bench it also passes through itself; in `cradle.py` it does not.
- The forks need the gripper's fixed jaw cut off; the recordings still draw it.
- The fork's moving pegs or plate need a seventh motor as simulated. The
  layouts in `hardware/string-hand/` drive the plate with the gripper servo.

## Next

Print `hardware/string-fork/` and play the robot's part by hand. Does a taut
loop stick to a plain fork, and does the plate free it?
