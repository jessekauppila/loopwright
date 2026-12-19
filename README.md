# loopwright

A robot arm swings a ribbon on a stick. A camera scores what the ribbon does,
and a search maps which patterns, sizes and speeds hold a shape. The loop is
observe, score, decide, act, log, learn.

By Jesse Kauppila. More work: https://jesse-kauppila-portfolio.vercel.app

Ideas, corrections and collaboration are welcome; open an issue.

![The video reader on a synthetic clip](docs/reader-view.jpg)

*The video reader on a synthetic clip, in the Rerun viewer. Not real footage.*

## What exists today (14 December 2026)

All of it is in `ribbon/`.

| Exists | Does not exist yet |
| --- | --- |
| Two ribbon models: a trailing chain, and a chain with weight and air drag | An arm. The plan is a self-printed SO-101 driven by LeRobot; nothing is ordered |
| A paper comparison of ways to mount the stick on the arm | Any measurement from a real ribbon |
| A video reader (OpenCV) that finds the stick tip, the ribbon's line and tip speed | A real clip the reader can use: it has run on synthetic clips only |
| A tool that draws both models over a clip and measures the gap | The scoring, the search and the learning |

Every image in this repo is a rendering. One ribbon has been swung by hand and
judged by eye (`docs/decisions.md`); nothing has been measured from it.

## Run it

Python 3.12 in a `.venv` at the repo root, made with `uv`:

    uv venv --python 3.12 .venv
    uv pip install --python .venv/bin/python -r requirements.txt

The two ribbon models on a figure-eight:

    .venv/bin/python ribbon/predict.py --pattern figure-eight --size 60 --speed 1.5

The reader on a synthetic clip:

    .venv/bin/python ribbon/fake_video.py
    .venv/bin/python ribbon/reader.py runs/fake-figure-eight.mp4 --scale-m 1 --scale-px 300

The tests:

    .venv/bin/python -m pytest ribbon

Each run writes a Rerun recording to `runs/` and opens it in the viewer.
`ribbon/README.md` has the rest, with what each number is and is not.

## Also here

- `docs/` holds the plan (`ribbon-test-plan.md`), the decisions and their
  reasons (`decisions.md`) and research notes.
- `burr/` and `frost/` are two later projects on the same loop: six-piece
  burr puzzles in MuJoCo (`burr.py` works), and frost grown on cold glass
  (planned). They are parked while the ribbon is built.
- `string/` is a simulated bench for string figures: what can the arm hold a
  loop with, and let go of it with?
