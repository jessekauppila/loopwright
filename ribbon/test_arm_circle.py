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
    _, _, _, numbers = ac.plan(0.08, 0.3, 3)
    assert any("deg/s" in x for x in ac.problems(numbers))
