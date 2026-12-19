"""Checks on the research tests' own moves.

    pytest ribbon
"""
import numpy as np
import pytest

import arm
import studies


@pytest.fixture(autouse=True)
def back_to_the_table():
    yield
    studies.setup(studies.WAND, False)
    arm.use("so101")


def test_a_cast_swings_back_stops_and_returns_to_where_it_started():
    studies.setup(0.3, False)
    angles, forward_at = studies.cast_motion(20, 0.4, 0.3)
    assert forward_at == pytest.approx(studies.CAST_WAIT + 0.4 + 0.3)
    assert np.allclose(angles[0], angles[-1])
    paused = angles[int((forward_at - 0.15) * studies.FPS)]
    assert np.allclose(paused, angles[int(forward_at * studies.FPS)])          # still through the pause
    elbow = np.degrees(angles[:, 2] - angles[0, 2])
    assert abs(elbow).max() == pytest.approx(40, abs=0.01)                     # 20 degrees each way


def test_the_servo_check_refuses_a_stroke_that_is_too_quick():
    studies.setup(0.3, False)
    assert not studies.allowed(studies.cast_motion(30, 0.1, 0.3)[0])[0]
    assert studies.allowed(studies.cast_motion(20, 1.0, 0.3)[0])[0]


def test_a_hung_arm_keeps_the_full_ribbon_and_falls_the_other_way():
    studies.setup(0.3, True)
    assert studies.short_ribbon() == 1.0 and arm.A.down[2] == 1.0
    studies.setup(0.3, False)
    assert studies.short_ribbon() == 0.5 and arm.A.down[2] == -1.0
