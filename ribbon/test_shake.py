"""Checks on the shakes: the fold count, the tip's path and the joints that follow it.

    pytest ribbon
"""
import numpy as np
import pytest

import jaw
import shake
import studies


@pytest.fixture(autouse=True)
def wand_on_a_table():
    studies.setup(0.3, False)
    yield
    studies.setup(0.3, False)


def test_folds_are_counted_where_the_line_turns_back():
    x = np.linspace(0, 1, 400)
    assert shake.folds(np.sin(2 * np.pi * 2 * x), 0.5) == 4       # two whole waves turn back four times
    assert shake.folds(x, 0.1) == 0
    assert shake.folds(x + 0.01 * np.sin(60 * x), 0.1) == 0       # ripples too small to count


def test_waves_on_a_sloping_ribbon_still_count():
    x = np.linspace(0, 1, 400)
    sloping = 0.04 * np.sin(2 * np.pi * 2 * x) - 2 * x
    assert shake.folds(sloping, 0.03) == 0
    assert shake.folds(shake.off_slope(sloping), 0.03) == 4


@pytest.mark.parametrize("move", ["zigzag", "corkscrew"])
def test_the_tip_goes_as_wide_as_asked_and_starts_and_ends_still(move):
    start = np.array([0.5, 0.0, 0.5])
    t, pts, steady, _ = shake.path(move, 0.1, 3, start, fps=240)
    assert np.isclose(np.ptp(pts[steady][:, 1]), 0.1, atol=1e-3)
    assert np.allclose(pts[t < shake.WAIT], start) and np.allclose(pts[-10:], pts[-1])


def test_the_snake_keeps_its_distance_from_the_base_and_its_speed():
    start = np.array([0.5, 0.0, 0.5])
    _, pts, steady, _ = shake.path("snake", 0.1, 3, start, speed=1.5, fps=240)
    assert np.allclose(np.linalg.norm((pts - shake.axis())[:, :2], axis=1), np.linalg.norm((start - shake.axis())[:2]))
    along = np.linalg.norm(np.diff(pts[steady][:, :2], axis=0), axis=1) * 240
    assert np.allclose(along, 1.5, rtol=0.03)


@pytest.mark.parametrize("stick, hung", list(shake.POSES))
def test_the_joints_put_the_tip_on_the_path_in_every_set_up(stick, hung):
    studies.setup(stick, hung)
    q0 = shake.stance(stick, hung)
    for move, speed in (("zigzag", None), ("corkscrew", None), ("snake", 1.0)):
        pts = shake.path(move, 0.05, 3, jaw.tip(q0, stick), speed)[1]
        q = shake.follow(pts, shake.turned(q0) if move == "snake" else q0, stick)
        assert q is not None
        assert np.linalg.norm([jaw.tip(a, stick) for a in q] - pts, axis=1).max() < 1e-5


def test_every_pose_is_inside_the_joints_travel_with_the_tip_out_in_front():
    for stick, hung in shake.POSES:
        studies.setup(stick, hung)
        q, lim = shake.stance(stick, hung), jaw.limits()
        assert ((q > lim[:, 0] + 0.1) & (q < lim[:, 1] - 0.1)).all()
        assert jaw.tip(q, stick)[0] > 0.35


def test_the_ribbon_hangs_clear_of_the_mount():
    for stick, hung in shake.POSES:
        studies.setup(stick, hung)
        height = jaw.tip(shake.stance(stick, hung), stick)[2]      # above a table, or below a ceiling
        assert height > (0.1 if hung else studies.short_ribbon() + 0.03)


def test_a_quicker_shake_strains_the_servos_more():
    q0 = shake.stance(0.3, False)
    slow, fast = (shake.strain(shake.follow(shake.path("zigzag", 0.1, f, jaw.tip(q0, 0.3), fps=240)[1], q0, 0.3), 240, 0.3)[0] for f in (2, 4))
    assert slow < fast


def test_a_metre_of_ribbon_shaken_quickly_folds_and_shaken_slowly_does_not():
    start = np.array([0.0, 0.0, 2.0])
    assert shake.held("zigzag", 0.1, 4, None, start, 1.0)[0] > 2
    assert shake.held("zigzag", 0.1, 1, None, start, 1.0)[0] < 1
