"""Checks on the coarse collision check.

    pytest ribbon
"""
import numpy as np
import pytest

import arm
import collide
import jaw
from fetch_arms import urdf_path

pytestmark = pytest.mark.skipif(not urdf_path("so101").exists(), reason="needs the arm shapes: run ribbon/fetch_arms.py so101")


@pytest.fixture(autouse=True)
def so101():
    arm.use("so101")
    yield
    arm.use("so101")


def test_a_stick_pointed_into_the_table_is_caught():
    down = jaw.pose(0, np.pi / 2, np.pi / 2)  # forearm level, wrist bent straight down
    assert jaw.tip(down, 0.6)[2] < 0
    found = collide.check(np.array([down]), 0.6)
    assert found[("mounting surface", "stick")][0] < 0


def test_a_wrist_folded_back_onto_the_arm_is_caught():
    back = jaw.pose(0, np.pi / 2, -2.6)  # wrist bent back far past upright (beyond its real limit)
    found = collide.check(np.array([back]), 0.6)
    assert any("upper arm" in pair and gap < 0.005 for pair, (gap, _) in found.items()), found


def test_the_upright_stick_is_clear():
    up = jaw.pose(0, np.pi / 2, -np.pi / 2)
    assert jaw.tip(up, 0.6)[2] > 0.7
    assert collide.check(np.array([up]), 0.6) == {}
