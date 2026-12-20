"""The gripper frame of the arm's model and the jaw frame the hand is drawn in, millimetres."""
import numpy as np


def to_jaw(p):
    p = np.atleast_2d(p)
    return np.c_[p[:, 0] - 20.2, p[:, 2] + 23.4, -p[:, 1]]
