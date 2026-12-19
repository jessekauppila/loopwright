"""Checks on the physics ribbon that have known answers.

    pytest ribbon
"""
import numpy as np

from chain import hanging, path_memory
from patterns import tip_path
from physics import drag_rates, gap_mm, simulate


def link_lengths(ribbon):
    return np.linalg.norm(np.diff(ribbon, axis=-2), axis=-1)


def test_a_still_ribbon_stays_hanging():
    tip = np.tile([0.3, 0.2], (120, 1))
    ribbon = simulate(tip, rate=60, length=1.0, links=30)
    assert np.allclose(ribbon, hanging([0.3, 0.2], 1.0, 30), atol=1e-6)


def test_links_keep_their_length_and_the_tip_is_held():
    _, tip, _ = tip_path("figure-eight", 0.4, 2.0, seconds=3, rate=60)
    ribbon = simulate(tip, rate=60, length=1.0, links=40)
    assert np.allclose(ribbon[:, 0], tip)
    assert np.abs(link_lengths(ribbon) / (1.0 / 40) - 1).max() < 0.02


def test_a_ribbon_let_go_sideways_ends_up_hanging():
    links = 20
    start = np.stack([0.5 * np.arange(links + 1) / links, np.zeros(links + 1)], axis=-1)
    tip = np.zeros((60 * 20, 2))
    ribbon = simulate(tip, rate=60, length=0.5, links=links, start=start)
    assert np.abs(ribbon[-1] - hanging([0.0, 0.0], 0.5, links)).max() < 0.01


def test_it_falls_no_faster_than_gravity_allows():
    # The tip is held; the far end, let go level, cannot drop faster than free fall.
    links = 20
    start = np.stack([0.5 * np.arange(links + 1) / links, np.zeros(links + 1)], axis=-1)
    ribbon = simulate(np.zeros((7, 2)), rate=60, length=0.5, links=links, start=start,
                      face_drag=0.0, skin_drag=0.0)
    t = 6 / 60
    drop = -ribbon[-1, -1, 1]
    assert 0.5 * 0.5 * 9.81 * t * t < drop < 1.6 * 0.5 * 9.81 * t * t  # a free end whips a little past free fall


def test_with_no_weight_and_a_wall_of_air_it_becomes_the_path_memory():
    _, tip, _ = tip_path("circle", 0.4, 1.5, seconds=5, rate=240)
    ribbon = simulate(tip, rate=240, length=1.0, links=100, face_drag=1e6, skin_drag=0.0, gravity=0.0)
    memory = path_memory(tip, 1.0, 100)
    assert gap_mm(ribbon[-240:], memory[-240:]).mean() < 15


def test_a_heavier_ribbon_feels_the_air_less():
    light, _ = drag_rates(30, 1.5, 0.02)
    heavy, _ = drag_rates(120, 1.5, 0.02)
    assert np.isclose(light, 4 * heavy)


def test_in_space_it_matches_the_flat_model_on_a_flat_path():
    _, tip, _ = tip_path("figure-eight", 0.4, 2.0, seconds=2, rate=60)
    flat = simulate(tip, rate=60, length=0.8, links=30)
    upright = np.stack([tip[:, 0], np.zeros(len(tip)), tip[:, 1]], axis=-1)  # x across, z up
    solid = simulate(upright, rate=60, length=0.8, links=30)
    assert np.allclose(solid[:, :, [0, 2]], flat, atol=1e-6)
    assert np.allclose(solid[:, :, 1], 0.0, atol=1e-9)
