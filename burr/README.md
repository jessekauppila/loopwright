# Burr puzzles

A six-piece burr puzzle in MuJoCo, plus a grid solver that scores whether the
way in is one path (a labyrinth) or a maze.

Set up the repo's `.venv` first (see the top-level README), then from this
folder:

    python burr.py view            open the puzzle in the interactive viewer
    python burr.py drop            drop it on the floor: does it hold together?
    python burr.py probe           push each piece each way, others held: which can move?
    python burr.py slack           repeat the probe at several clearances
    python burr.py labyrinth       grid search: is the way in one path, or a maze?
    python burr.py xml             write burr.xml

Add `--gap 0.4` (millimetres) to change the clearance between pieces, and
`--remove X1,Z2` to leave pieces out as if already taken off.

## What has been checked (Nov 27, 2026)

- Dropped from 20 mm, the puzzle holds together.
- The probe agrees with the grid solver on the order pieces come off.
- With the key piece removed, the second piece can twist free, a move the
  grid solver does not allow. The same twist appears at every clearance from
  0.1 to 1.2 mm, so it comes from the shape, not the fit.
- The viewer has not been tested; everything was run without a screen.

## Rechecked on macOS (Nov 28, 2026)

Python 3.12.14, mujoco 4.0.1, numpy 2.5.5, Apple silicon.

- `drop`: held together, largest shift between pieces 0.30 mm.
- `probe --remove X1`: Z2 comes out along -y by twisting, as before.
- `labyrinth`: trivial, a piece comes off straight away, as before.
- `view`: starts with no error and macOS lists it as a foreground app. No
  code change was needed. Nobody has yet looked at the window to confirm the
  puzzle draws correctly.

## Limits

- The piece set was found by a search program (`design_search.py`). It is not
  a named classic, and some pieces have single-cube nubs that would print
  poorly. Treat it as a simulation toy.
- The probe tries one piece at a time. Moves that need two pieces travelling
  together are not found.
- The labyrinth score is a grid search with no physics.
- The current puzzle scores as trivial: its key slides out on the first move.

## Next

A design search that favours long, unbranching solutions with no twist
shortcuts. `design_search.py` is the starting point: it assigns the contested
cubes at random and keeps designs the solver can take apart.
