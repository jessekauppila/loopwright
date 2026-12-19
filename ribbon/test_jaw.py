"""Checks on the jaw joint used as a swing joint.

    pytest ribbon
"""
import numpy as np
import pytest

import arm
import jaw


@pytest.fixture(autouse=True)
def so101():
    arm.use("so101")
    yield
    arm.use("so101")


def test_stick_continues_the_forearm_at_the_inline_angle():
    q = jaw.pose(0, np.pi / 2, 0)
    along = (jaw.tip(q, 0.6) - jaw.tip(q, 0.1)) / 0.5
    pts = arm.skeleton(q[:5], 0.6)
    assert np.allclose(along, (pts[-1] - pts[-2]) / 0.6, atol=1e-6)


def test_turning_the_jaw_swings_the_tip_at_its_distance_from_the_jaw_axis():
    q = jaw.pose(0, np.pi / 2, 0)
    assert np.isclose(np.linalg.norm(jaw.jacobian(q, 0.6)[:, 5]), 0.6 + jaw.STICK_BUTT, atol=1e-5)


def test_roll_chooses_between_the_swing_and_sideways():
    along, square = jaw.rolls()
    assert np.isclose(abs(along - square), np.pi / 2, atol=0.01)
    in_swing = jaw.jacobian(jaw.pose(0, np.pi / 2, 0, roll=along), 0.6)[:, 5]
    sideways = jaw.jacobian(jaw.pose(0, np.pi / 2, 0, roll=square), 0.6)[:, 5]
    assert abs(in_swing[1]) < 0.01 * np.linalg.norm(in_swing)   # no sideways movement
    assert abs(sideways[1]) > 0.99 * np.linalg.norm(sideways)   # all sideways


def test_sharing_the_turn_keeps_the_tip_path_and_halves_the_base_travel():
    _, square = jaw.rolls()
    ref = jaw.gait(0.6, 150, roll=square, per_loop=240)
    q, miss = jaw.share_sideways(ref, 0.6, 0.5)
    assert miss < 1e-4
    assert np.isclose(np.ptp(q[:, 0]), np.ptp(ref[:, 0]) / 2, rtol=1e-6)
    assert np.ptp(q[:, 5]) < np.radians(30)


def test_sideways_jaw_raises_the_steady_speed_but_swinging_does_not():
    kw = dict(per_loop=360)
    locked = jaw.report(jaw.motion("locked", 0.6, 150, **kw), 0.6)
    swing = jaw.report(jaw.motion("swing", 0.6, 150, **kw), 0.6)
    side = jaw.report(jaw.motion("sideways", 0.6, 150, share=0.5, **kw), 0.6)
    assert locked["steady_limited_by"] == "shoulder_pan"
    assert swing["steady_m_s"] < 1.05 * locked["steady_m_s"]
    assert side["steady_m_s"] > 1.5 * locked["steady_m_s"]
    assert side["torque_ok_to_m_s"] > 1.2 * locked["torque_ok_to_m_s"]
    assert swing["over_top_m_s"] > 1.2 * locked["over_top_m_s"]


def test_a_circle_over_the_top_needs_no_base_turn():
    pts, q0 = jaw.round_path(0.6, 40, per_loop=180)
    q, miss = jaw.follow(pts, q0, 0.6)
    assert miss < 1e-4
    assert np.ptp(q[:, 0]) == 0 and np.ptp(q[:, 4]) == 0   # base and wrist roll never move
    assert np.allclose(q[0], q[-1], atol=0.02)             # the joints come back to where they started
    r = jaw.report(q, 0.6)
    assert r["ok"] and r["steady_m_s"] > 2.0


def test_a_longer_stick_weighs_more_in_the_torque_model():
    import mujoco

    assert jaw.stick_mass(0.3) == jaw.stick_mass(0.6) == 0.02
    assert jaw.stick_mass(2.7) == pytest.approx(0.09, abs=0.002)
    for stick in (0.3, 1.0):
        model, _ = jaw.build(stick)
        body = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "stick")
        assert model.body_mass[body] == pytest.approx(jaw.stick_mass(stick))
