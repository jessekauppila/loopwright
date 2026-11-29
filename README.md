# loopwright

Physical-AI feedback loops as art: a ribbon swung by a robot arm, frost grown
on cold glass, and burr puzzles whose solutions are a single path.

Each project is the same loop on a different material: observe, score,
decide, act, log, learn.

- `ribbon/` — plan in `docs/ribbon-test-plan.md`
- `frost/` — plan in the frost handoff doc (linked from `CLAUDE.md`)
- `burr/` — `burr.py`, a six-piece burr puzzle in MuJoCo with a labyrinth score
- `docs/` — plans, decisions and research notes

Start with `CLAUDE.md`.

## Setup

Python 3.12 in a `.venv` at the repo root, made with `uv`:

    uv venv --python 3.12 .venv
    uv pip install --python .venv/bin/python -r requirements.txt
    source .venv/bin/activate
