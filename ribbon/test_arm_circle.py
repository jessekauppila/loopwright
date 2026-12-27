import numpy as np
import pytest

import arm_circle as ac


def test_path_starts_and_ends_at_rest_at_the_same_point():
    t, pts = ac.tip_path(0.08, 0.1, 3)
    assert np.allclose(pts[0], pts[-1], atol=1e-9)
    v = np.linalg.norm(np.diff(pts, axis=0), axis=1) / np.diff(t)
    assert v[0] < 0.01 and v[-1] < 0.01
    assert v.max() == pytest.approx(0.1, rel=0.02)


def test_path_goes_round_the_right_number_of_times():
    t, pts = ac.tip_path(0.08, 0.1, 3)
    length = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
    assert length == pytest.approx(3 * np.pi * 0.08, rel=0.01)


def test_default_circle_is_reachable_and_within_the_checks():
    _, _, poses, numbers = ac.plan(0.08, 0.1, 3)
    assert ac.problems(numbers) == []
    assert numbers["joint_span_deg"]["shoulder_pan"] < 0.5    # stays in the arm's own plane


def test_too_fast_is_refused():
    t, _, poses, _ = ac.plan(0.08, 0.3, 3)
    wide = {j: (-180.0, 180.0) for j in ac.JOINTS}
    assert any("deg/s" in x for x in ac.command_problems(t, poses, wide))


def test_learning_cancels_a_steady_sag():
    n = 200
    targets = np.zeros((n, 5))
    corr = np.zeros((n, 5))
    for _ in range(6):                                         # a plant that sags 3 degrees below what it is sent
        measured = targets + corr - 3.0
        corr = ac.learn(corr, targets, measured)
    assert np.abs((targets + corr - 3.0) - targets).max() < 0.05


def test_learning_cancels_a_steady_delay():
    n, d = 300, 6                                              # the arm answers d steps late
    t = np.arange(n) / 50
    targets = np.zeros((n, 5))
    targets[:, 1] = 20 * np.sin(2 * np.pi * t / 2.0)
    corr = np.zeros((n, 5))
    errors = []
    for _ in range(8):
        sent = targets + corr
        measured = np.vstack([np.repeat(sent[:1], d, axis=0), sent[:-d]])
        errors.append(np.abs(measured - targets)[50:-50, 1].mean())
        corr = ac.learn(corr, targets, measured)
    assert errors[-1] < errors[0] / 4


def test_correction_is_capped():
    corr = ac.learn(np.zeros((10, 5)), np.full((10, 5), 100.0), np.zeros((10, 5)))
    assert np.abs(corr).max() <= ac.MAX_CORRECTION
