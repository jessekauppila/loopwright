"""Tip patterns: a closed curve for the stick tip, with a speed along it.

Units are metres and seconds, x to the right and y up.
"""
import numpy as np


def circle(u, size):
    """A circle `size` across. u runs 0 to 1 around it, starting at the right."""
    a = 2 * np.pi * u
    return np.stack([size / 2 * np.cos(a), size / 2 * np.sin(a)], axis=-1)


def figure_eight(u, size):
    """A figure-eight on its side, `size` across and half as tall.

    It starts at the crossing in the middle.
    """
    a = 2 * np.pi * u
    return np.stack([size / 2 * np.sin(a), size / 4 * np.sin(2 * a)], axis=-1)


PATTERNS = {"circle": circle, "figure-eight": figure_eight}


def tip_path(pattern, size, speed, seconds, rate, ramp=1.0):
    """Sample the tip along a pattern at `rate` samples a second.

    The tip starts at rest and reaches `speed` (metres a second, measured
    along the curve) over `ramp` seconds on a smooth curve, then holds it.

    Returns (times, positions, speeds).
    """
    curve = PATTERNS[pattern]
    u = np.linspace(0.0, 1.0, 4001)
    pts = curve(u, size)
    arc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    around = arc[-1]

    t = np.arange(int(round(seconds * rate)) + 1) / rate
    x = np.clip(t / ramp, 0.0, 1.0) if ramp > 0 else np.ones_like(t)
    v = speed * x * x * (3 - 2 * x)
    travelled = np.concatenate([[0.0], np.cumsum((v[1:] + v[:-1]) / 2 / rate)])
    where = np.interp(travelled % around, arc, u)
    return t, curve(where, size), v
