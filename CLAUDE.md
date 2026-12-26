# Loopwright

Physical-AI feedback loops as art. Each project here is the same loop on a
different material: observe, score, decide, act, log, learn.

## Projects

| Folder | What it is | State (Dec 14, 2026) |
| --- | --- | --- |
| `ribbon/` | An SO-101 arm swings a ribbon on a stick; a camera scores it; a search maps which patterns, sizes and speeds hold a shape | First to be built. No arm bought; the arm is decided (a self-printed SO-101 follower). Two ribbon models, the mount check, a video reader and a model-against-clip comparison work, on synthetic clips only. One hand test filmed (Dec 1), not usable by the reader. Next step is a clip filmed to the reader's needs |
| `frost/` | A rig grows window frost on cold glass and learns to steer it between pattern types | Planned. Dometic cooler, a Pi and a Pi camera on hand; parts list written, nothing ordered |
| `burr/` | Six-piece burr puzzles in MuJoCo, with a grid solver that scores whether a solution is one path (a labyrinth) or a maze | `burr.py` works. The design search for labyrinth puzzles is not built |
| `string/` | An SO-101 and a person pass string figures back and forth | Two simulated arms take a cat's cradle and make Soldier's Bed, 45 times in 48 (`string/roll.py`). The tool for it, two spreading pegs, is a rough layout with real gears (`hardware/string-hand/sideways.py`). Nothing is printed. Next step is a gear test print, and correcting the arms' aim from a camera |

Read `docs/` before proposing anything. `docs/decisions.md` records what has
been decided and why; add to it whenever a decision is made.

## About me

I already work in robotics and controls (ABB and KUKA programming, data
center controls). Robot motion is not what I'm here to learn. I want to learn
sensing, scoring, capturing my own judgment, and learning from results. What
matters most is that the result is worth looking at.

## How to work with me

- Before proposing anything, read the relevant plan in `docs/` and tell me
  where the work stands against it.
- Propose the smallest next step that can be tested on its own.
- Say plainly what is measured and what is an estimate.
- Ask before assuming anything about hardware I have not confirmed.
- Human judgment is ground truth; scores and detectors are instruments.

## Shared stack

Python. Rerun for logging and viewing. LeRobotDataset format for runs, with a
table of settings and scores beside it. OpenCV for scoring. A fixed grid
first, then Bayesian optimisation, then learned models. LeRobot's SO-101
driver for the arm. MuJoCo for rigid-body previews only.

## Rules that apply across projects

1. Build one project first. Move code into a shared `core/` folder only when
   a second project needs it.
2. Keep large files out of git: videos, Rerun recordings and datasets go on a
   drive or the Hugging Face Hub, with a pointer in the repo.
3. Every run gets a run ID, its settings, and its scores, so runs can be
   compared.
4. Hardware runs happen on my own computer. A cloud session sees only this
   repo.

## Ribbon working rules (from the precedents)

1. Improve run by run on the real rig. Do not rely on simulating the ribbon.
2. Predict the ribbon with the trailing-chain model: each point follows the
   one before it at a fixed distance, starting from the stick tip.
3. Start every run with the ribbon hanging still, and repeat runs.
4. Keep patterns in one plane facing the camera at first.
5. An action is a few numbers per run (pattern, size, speed, tilt), not
   frame-by-frame control.
6. Score the instant that matters, as well as averages.
7. For closed-loop learning: one hand-led demonstration through the leader
   arm, then corrections over about ten tries.
8. Protect the servos: smooth curves, capped acceleration, a flexible stick,
   a breakaway mount, rest between runs.

## Live documents outside the repo

- Ribbon test plan: https://claude.ai/artifact/2vD617U8mBLchHjM1F5vy5
  (a copy is in `docs/ribbon-test-plan.md`)
- Frost handoff and order list: https://claude.ai/artifact/Eg8V9L6QHz5ne2FoRfyKcv
  (not yet copied into the repo)
