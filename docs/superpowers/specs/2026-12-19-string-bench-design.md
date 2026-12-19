# String bench: design

Approved by Jesse in conversation, Dec 18-19, 2026. Short on purpose.

**Why.** The string figure project's open question is the tool: what can an
SO-101 hold a loop with, and let go of it with? One tool head that fits both a
hand grip and the arm makes the hand test a test of the robot's real tool.

**Approaches considered**

1. Tool and string bench: simulate the arm, a peg wall and a loop; print the
   best fork with a hand grip. **Picked.**
2. Game first (cameras, figure states, projector). The handoff's order. Needs
   recordings of Jesse playing, so it waits for him.
3. A quick MuJoCo sketch of every idea. Good to look at, settles little.

**What is built**

- `string/bench.py`: SO-101, two wall pegs standing in for a person's hand,
  and a closed loop, in MuJoCo.
- `string/moves.py`: three moves. *Carry*: take the hanging loop off the wall,
  hold it, put it back. *Hold*: pull the loop into Position 1 at 2 N.
  *Let go*: release it while it is still taut, leaving it on the wall.
- `string/compare.py`: every tool through every move while friction, string
  stiffness and the arm's aim are varied. `string/view.py`: Rerun recordings.
- Tools: pegs on the stock jaws; a fixed two-peg fork; a fork whose pegs pull
  back through a plate.
- `hardware/string-fork/`: the fork, with a shank that fits the ribbon stick
  holder's seat, and a hand grip with the same seat.

**Not goals.** Real cat's cradle figures, string crossing string, slack-string
behaviour, learning, cameras. The marionette bar comes after this.

**Constraints.** The ribbon keeps first call on the real arm. String behaviour
is a guess until tried by hand. Six motors, so the stock LeRobot set-up works,
except for the retracting fork, which needs a seventh.
