"""Checks on the trailing-chain model that have known answers.

    pytest ribbon
"""
import numpy as np

from chain import hanging, path_memory, trail
from patterns import tip_path


def link_lengths(chain):
    return np.linalg.norm(np.diff(chain, axis=-2), axis=-1)


def test_links_keep_their_length():
    _, tip, _ = tip_path("figure-eight", 0.2, 1.5, seconds=2, rate=1500)
    chain = trail(tip, length=1.0, links=50)
    assert np.allclose(link_lengths(chain), 1.0 / 50, atol=1e-9)
    assert np.allclose(chain[:, 0], tip)


def test_still_tip_leaves_the_ribbon_still():
    tip = np.tile([0.3, 0.2], (100, 1))
    chain = trail(tip, length=1.0, links=20)
    assert np.allclose(chain, hanging([0.3, 0.2], 1.0, 20))


def test_straight_pull_gives_a_straight_ribbon():
    x = np.linspace(0.0, 30.0, 30001)  # 1 mm steps, thirty ribbon lengths
    tip = np.stack([x, np.zeros_like(x)], axis=-1)
    last = trail(tip, length=1.0, links=20)[-1]
    assert np.allclose(last[:, 1], 0.0, atol=1e-3)
    assert np.allclose(last[:, 0], 30.0 - np.linspace(0, 1, 21), atol=1e-3)


def test_first_link_on_a_circle_settles_at_the_tractrix_radius():
    # A point towed at distance d by a leader on a circle of radius R settles
    # on a circle of radius sqrt(R^2 - d^2).
    R, d = 0.10, 0.05
    a = np.linspace(0, 40 * np.pi, 200001)
    tip = R * np.stack([np.cos(a), np.sin(a)], axis=-1)
    last = trail(tip, length=d, links=1)[-1]
    assert np.isclose(np.linalg.norm(last[1]), np.sqrt(R**2 - d**2), atol=1e-4)


def test_more_links_bring_the_chain_closer_to_the_path_memory():
    _, tip, _ = tip_path("circle", 0.2, 1.5, seconds=4, rate=3000)
    gaps = []
    for links in (10, 40, 160):
        chain = trail(tip, 1.0, links)[-1]
        memory = path_memory(tip, 1.0, links)[-1]
        gaps.append(np.linalg.norm(chain - memory, axis=-1).mean())
    assert gaps[0] > gaps[1] > gaps[2]
