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
| `roll.py` | The same, taken by two SO-101s: the layout that works |
| `pair.py` | An earlier layout that does not, and the code they share |
| `plan.py` | Scores a move written as JSON, whoever wrote it |
| `stand.py` | The bench it would need, and whether the arms hit it |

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

![Come in, pinch, pull out, scoop under, open, and Soldier's Bed](../docs/string-roll.jpg)

    .venv/bin/python string/roll.py                 play it and save a Rerun recording
    .venv/bin/python string/roll.py --sweep         27 runs with the arms
    .venv/bin/python string/plan.py                 score a plan on 24 tries
    .venv/bin/python string/cradle.py               126 runs with floating pegs

A cradle has a crossing on each side, so taking one needs two hands. Six posts
stand in for the person. Each pair of pegs pinches its crossing, pulls it out
over the side string, scoops under, comes up through the middle and opens; the
person lets go.

**Correction.** Until the afternoon of Dec 19 this page counted a single X as
Soldier's Bed. It is not: [the figure](https://www.alysion.org/figures/catcradle.htm)
has two straight sides and two *doubled* diagonals, so four crossings. A single
X is what is left when both arms drop one of their two strands. The earlier
counts (14, 3, 6, 4, 8 and 3 of 21) were of the wrong thing.

| Who takes it, scored properly | Soldier's Bed |
| --- | --- |
| **Two SO-101s rolling their wrists, aim up to 2 mm off each way** | **46 of 48** |
| the same, aim 4 mm off one way at a time, three frictions | 17 of 21 |
| the same, without lips on the pegs | 0 of 3 |
| the same, with string passing through string | 1 of 3 |
| Two SO-101s reaching in from the sides (`pair.py`) | 0 of 21 |
| Floating pegs, 57 degrees down to 45 up, aim 4 mm off | 15 of 21 |
| Floating pegs, 50 down to 80 up | 9 of 21 |
| Floating pegs, 40 down to 60 up | 0 of 21 |
| Floating pegs, 30 down to 40 up | 2 of 21 |

The 46 of 48 used fresh tries, not those the move was tuned on. `pair.py` was
scored before the palms (below) were added.

- **Each arm must catch both strands of its crossing.** With fewer than four
  strands between them the figure never came out.
- **That takes a steep pinch:** 55 to 65 degrees down caught all four in 40 of
  40 tries, 45 in 4 of 20. The finish has to point 40 up or more.
- **So the arms had to move.** From the side, an SO-101 cannot swing its tool
  that far, with the pegs mounted at any tilt. Standing at the ends of the
  cradle, gripper along the string and pegs out sideways, the swing is its
  wrist rolling, and every joint has room to spare.
- **A finger needs a palm.** On bare posts the middle-finger loop could be
  dragged off the bottom; that explained all 5 failures in 24. A 20 mm ball at
  the root of each middle post stopped it. The real bench needs one too.
- **The pegs need lips:** a 14 mm bead on each 8 mm peg, set 2 mm outward.
- **Where it is fragile:** the cradle 4 mm toward the near arm's side (0 of 3).
  Errors along the string do no harm. That is what a camera has to measure.
- **Not settled:** the arms clear the hands by as little as 2 mm; a servo
  still reaches its torque limit in the final pull; the bracket between gripper
  and rail is a guessed block. The steep tests above ran without palms.
- Guessed: the person's hands pull apart at 4 N, give way, and stay centred.

### Handing it to a model

`plan.py` takes a move as JSON, checks that the arm can reach it, plays it 24
times and prints how often it worked, how it failed and the nearest miss.
`--example` prints our own plan in that form. Whoever writes the plan is judged
on the same tries.

## The bench for it

**Out of date:** this is for the earlier layout, arms at the sides. `stand.py`
has to be redone with the arms at the ends, 420 mm from the middle along the
string and 80 mm across, the cradle 100 mm above their bases. The camera result
should be checked again too.

![The bench, and what its camera sees](../docs/string-stand.jpg)

Rough blocks, from `string/stand.py`: a board of 1.0 by 0.5 m, an arm at each
end with its base 340 mm from the middle, the cradle 210 mm above the board,
and the person's two hands as sliding plates with three posts each, pulled
apart at 4 N (a 400 g weight over a pulley would do it). The arms miss
everything; the nearest is a hand's plate, by 5 mm.

**Camera: straight above, lens about 450 mm over the cradle.** It saw 91% of
the string on average and never under 84%. A second one tilted 30 degrees saw
88%, and the two together would give depth. One on the wrist saw 82%, level
from the side 71%. Counted by line of sight only: not resolution, lighting, or
a person's hands in the way.

With a real person, the arms now stand where the person's forearms would come
in. That has not been worked out.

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
