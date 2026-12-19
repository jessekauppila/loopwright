"""The trailing-chain ribbon predictor.

The ribbon is a chain of points. The first point is the stick tip. Each other
point follows the point before it at a fixed distance: when its leader moves,
it is pulled straight toward the leader until it is one link length away.

The model knows nothing about gravity, air, speed or the ribbon's material.
It is the reference the real ribbon is compared against, not a simulation.

Units are metres, x to the right and y up, in the plane facing the camera.
"""
import math

import numpy as np


def hanging(tip, length, links):
    """A ribbon hanging straight down from the tip: (links + 1, 2) points."""
    d = length / links
    pts = np.empty((links + 1, 2))
    pts[:, 0] = tip[0]
    pts[:, 1] = tip[1] - d * np.arange(links + 1)
    return pts


def trail(tip_path, length, links, start=None):
    """Predict the ribbon shape at every step of a tip path.

    tip_path: (T, 2) tip positions. Steps should be small beside the link
        length (half a link or less), or the chain cuts corners that the
        model itself would not.
    length: ribbon length. links: number of links it is divided into.
    start: (links + 1, 2) starting shape, tip first. Default: hanging still.

    Returns (T, links + 1, 2): the chain at every step, tip first.
    """
    tip_path = np.asarray(tip_path, float)
    d = length / links
    pts = hanging(tip_path[0], length, links) if start is None else np.array(start, float)
    xs, ys = pts[:, 0].tolist(), pts[:, 1].tolist()
    out = np.empty((len(tip_path), links + 1, 2))
    for t, (tx, ty) in enumerate(tip_path.tolist()):
        xs[0], ys[0] = tx, ty
        for i in range(1, links + 1):
            dx, dy = xs[i] - xs[i - 1], ys[i] - ys[i - 1]
            dist = math.hypot(dx, dy)
            if dist > 0.0:
                k = d / dist
                xs[i], ys[i] = xs[i - 1] + dx * k, ys[i - 1] + dy * k
        out[t, :, 0], out[t, :, 1] = xs, ys
    return out


def path_memory(tip_path, length, links, start=None):
    """The ribbon as a pure memory of the path, for comparison with the chain.

    This is what the chain becomes as the links get very short: every point
    travels along the line the tip drew, and the ribbon is the last
    ribbon-length of it. Before the tip has travelled that far, the rest lies
    along the starting shape.

    Returns (T, links + 1, 2), tip first, with points spaced evenly along it.
    """
    tip_path = np.asarray(tip_path, float)
    first = hanging(tip_path[0], length, links) if start is None else np.asarray(start, float)
    line = np.vstack([first[::-1], tip_path[1:]])  # ribbon end ... tip start ... tip now
    arc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    back = np.linspace(0.0, length, links + 1)  # distance back from the tip
    tip_arc = arc[len(first) - 1:]  # arc position of the tip at each step
    want = tip_arc[:, None] - back[None, :]
    return np.stack([np.interp(want, arc, line[:, 0]),
                     np.interp(want, arc, line[:, 1])], axis=-1)
