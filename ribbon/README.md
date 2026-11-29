# Ribbon

An SO-101 arm swings a ribbon on a stick. A camera scores what the ribbon
does, and a search maps which patterns, sizes and speeds hold a shape.

The plan is in `../docs/ribbon-test-plan.md`. There is no arm and no camera
yet. What exists is a digital test of the predictor.

## The digital test: the trailing-chain predictor

Give it a tip pattern and it draws the ribbon shape the trailing-chain model
predicts. From the repo root, with the `.venv` set up:

    .venv/bin/python ribbon/predict.py --pattern circle --size 20 --speed 1.5 --length 1.0
    .venv/bin/python ribbon/predict.py --pattern figure-eight --links 1000
    .venv/bin/python -m pytest ribbon

Each run writes `runs/<run id>.rrd` (the Rerun recording) and
`runs/<run id>.json` (settings and scores), then opens the Rerun viewer.
`runs/` is not kept in git.

| File | What it holds |
| --- | --- |
| `chain.py` | The model: each point follows the one before it at a fixed distance. Also the "path memory" line it is compared with |
| `patterns.py` | Circle and figure-eight tip paths, with a smooth ramp up to speed |
| `predict.py` | The command: runs the model, logs to Rerun, writes the run files |
| `test_chain.py` | Five checks with known answers |

In the viewer:

- **Pink line:** the chain model's ribbon.
- **Blue line:** the last ribbon-length of the tip's path, the plan's "the
  ribbon is a memory of the path" rule.
- **Grey line:** the whole tip path. **White dot:** the tip.
- **Plots:** tip speed, and the average gap between pink and blue.

## What the digital test showed (Nov 28, 2026)

These are properties of the model, computed here. Nothing was measured on a
real ribbon.

- **The number of links changes the answer a great deal.** On a 20 cm circle
  with a 1 m ribbon, the average gap between the chain and the path memory
  is about 360 mm at 10 links, 62 mm at 200 and 13 mm at 1000. Short links
  redraw the path; long links spiral inward.
- **Long links leave a dead tail.** Each link on a circle settles on a
  smaller circle than the one before. Once the chain reaches the centre, the
  rest of the ribbon stops moving and stays where it was last dragged.
- **Speed does not change the shape.** The model is geometry only. Slow and
  fast runs draw the same ribbon; only the clock differs.

So the link length is a setting that has to come from a real ribbon. The hand
test footage is the first chance to fit it.

## Next

The hand test from the plan: a dowel, two or three ribbons and a phone
filming in slow motion, to find what tip speed holds a shape. Its footage
also gives the first real ribbon shapes to set the link length against.
