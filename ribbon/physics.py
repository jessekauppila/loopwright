"""A physics guess at the ribbon: a chain with weight, falling through air.

The ribbon is a chain of points joined by links that do not stretch. The
first point is the stick tip. Every other point has weight, is pulled down
by gravity, and is slowed by the air. The air pushes hard against a ribbon
moving face-on and hardly at all against one sliding along its own length.

This is a guess to be corrected by footage, not a simulation to tune moves
in (see docs/decisions.md, Dec 7). What it leaves out: twist, the ribbon
moving out of the plane, bending stiffness, and the air the ribbon itself
drags along.

It has three settings, and only the first can be measured on a scale:
- weight: grams per square metre of ribbon.
- face_drag: how hard the air pushes on the ribbon's face. A flat plate
  held square to the wind is about 1.2 to 2.
- skin_drag: how hard the air pulls along the ribbon's length. Small.

With gravity off, skin_drag at zero and face_drag very large, a point can
only slide along the ribbon's own line, and the model turns into the
trailing chain's "path memory" (test_physics.py checks this).

Units are metres and seconds, x to the right and y up, in the plane facing
the camera.
"""
import math

import numpy as np

AIR = 1.2  # kg per cubic metre
G = 9.81


def drag_rates(weight, face_drag, skin_drag):
    """Speed lost per metre travelled, face-on and lengthways (1/m).

    A piece of ribbon moving face-on at speed v slows at face * v * v. The
    ribbon's width and the link length cancel out; only weight per area is
    left.
    """
    per_area = weight / 1000.0  # kg per square metre
    return 0.5 * AIR * face_drag / per_area, 0.5 * AIR * skin_drag / per_area


def simulate(tip_path, rate, length, links=60, weight=80.0, face_drag=1.5, skin_drag=0.02,
             gravity=G, down=None, start=None, substeps=None, passes=8, smoothing=0.01):
    """The ribbon's shape at every sample of a tip path.

    tip_path: (T, 2) or (T, 3) tip positions, `rate` samples a second.
    length: ribbon length. links: links it is divided into. Unlike the
        trailing chain, the shape settles as links are added.
    weight, face_drag, skin_drag: see the top of this file.
    down: the direction things fall, as a unit vector. Default: minus y in
        the plane, minus z in space. In space the air pushes equally on
        any movement across the ribbon's line, as if its face always met
        the air square on; a ribbon cutting edge-on would feel less.
    start: (links + 1, 2 or 3) starting shape, tip first. Default: hanging still.
    substeps: model steps per sample. Default: enough for 1200 a second or more.
    smoothing: how fast neighbouring points even out their speeds, square
        metres a second. A numerical aid, not a property of the ribbon.

    Returns (T, links + 1, 2 or 3), tip first.
    """
    tip_path = np.asarray(tip_path, float)
    dims = tip_path.shape[1]
    if down is None:
        down = np.eye(dims)[-1] * -1.0 if dims == 3 else np.array([0.0, -1.0])
    down = np.asarray(down, float)
    d = length / links
    face, skin = drag_rates(weight, face_drag, skin_drag)
    n = substeps or max(1, math.ceil(1200 / rate))
    h = 1.0 / (rate * n)
    rub = min(0.25, smoothing * h / (d * d))

    x = (tip_path[0] + d * np.arange(links + 1)[:, None] * down) if start is None else np.array(start, float)
    x[0] = tip_path[0]
    v = np.zeros_like(x)
    out = np.empty((len(tip_path), links + 1, dims))
    out[0] = x
    A = np.zeros((links, links))
    at = np.arange(links)
    gives = np.ones(links + 1)
    gives[0] = 0.0  # the tip is held
    for k in range(1, len(tip_path)):
        for s in range(1, n + 1):
            tip = tip_path[k - 1] + (tip_path[k] - tip_path[k - 1]) * (s / n)
            v[1:] += gravity * h * down

            # Air. Split each point's velocity into along the ribbon and across
            # it, and slow each part. Solved for the end of the step, so a very
            # large drag stops the point and does not throw it backwards.
            along = np.empty_like(x)
            along[1:-1] = x[:-2] - x[2:]
            along[0], along[-1] = x[0] - x[1], x[-2] - x[-1]
            along /= np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-12)
            v_along = (v * along).sum(axis=1, keepdims=True) * along
            v_across = v - v_along
            v_across /= 1.0 + h * face * np.linalg.norm(v_across, axis=1, keepdims=True)
            v_along /= 1.0 + h * skin * np.linalg.norm(v_along, axis=1, keepdims=True)
            v[1:] = (v_across + v_along)[1:]

            new = x + h * v
            new[0] = tip
            # Pull every link back to its length, all links at once: find the
            # pull along each link that puts them all right together, and
            # repeat until they are. The tip does not give.
            for _ in range(passes):
                g = new[1:] - new[:-1]
                off_length = (g * g).sum(axis=1) - d * d
                if np.abs(off_length).max() < 1e-9 * d * d:
                    break
                A[at, at] = 4 * (g * g).sum(axis=1) * (gives[:-1] + gives[1:])
                A[at[:-1], at[1:]] = A[at[1:], at[:-1]] = -4 * gives[1:-1] * (g[:-1] * g[1:]).sum(axis=1)
                pull = (2 * g) * np.linalg.solve(A, -off_length)[:, None]
                new[1:] += pull
                new[1:-1] -= pull[1:]
            v = (new - x) / h
            # A little rubbing between neighbours, so the slack ribbon does not
            # crumple into zigzags one link long. Those are the links showing,
            # not the ribbon.
            v[1:-1] += rub * (v[:-2] - 2 * v[1:-1] + v[2:])
            x = new
        out[k] = x
    return out


def gap_mm(a, b):
    """Average distance between two ribbons point for point, per frame, in mm.

    Both are (T, n, 2). If they have different numbers of points, the second
    is resampled to the first by distance along the ribbon.
    """
    a, b = np.asarray(a, float), np.asarray(b, float)
    if a.shape[1] != b.shape[1]:
        at = np.linspace(0.0, 1.0, a.shape[1])
        have = np.linspace(0.0, 1.0, b.shape[1])
        b = np.stack([np.stack([np.interp(at, have, f[:, c]) for c in range(f.shape[1])], axis=-1)
                      for f in b])
    return np.linalg.norm(a - b, axis=-1).mean(axis=1) * 1000
