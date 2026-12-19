"""Checks on the wild patterns: the lines, the timing and the joints that follow them.

    pytest ribbon
"""
import numpy as np
import pytest

import jaw
import studies
import wild


@pytest.fixture(autouse=True)
def wand_on_a_table():
    studies.setup(0.3, False)
    yield
    studies.setup(0.3, False)


def test_the_stroke_is_slow_at_its_ends_and_fast_in_the_middle():
    p, pace = wild.calligraphy()
    assert np.isclose(np.ptp(p, axis=0).max(), 1)
    assert np.isclose(pace[0], 0.25) and np.isclose(pace[-1], 0.25) and np.isclose(pace.max(), 1, atol=1e-4)
    assert np.allclose(p, -p[::-1], atol=1e-2)     # the second curl is the first turned half round


def test_the_kolam_closes_and_is_the_same_a_quarter_turn_round():
    p, _ = wild.kolam(n=1601, laps=1)
    assert np.allclose(p[0], p[-1], atol=1e-9)
    quarter = p @ np.array([[0, 1], [-1, 0]])
    assert max(np.linalg.norm(p - x, axis=1).min() for x in quarter[::50]) < 0.01


def test_the_storm_tightens_and_speeds_up():
    _, pace = wild.storm()
    assert (np.diff(pace) > 0).all() and np.isclose(pace[-1], 1)


def test_the_tip_follows_the_line():
    line = wild.kolam(n=200, laps=1)[0]
    size, q = wild.solve(line, 0.3, 0.2)
    pts, _ = wild.on_dome(line * size, 0.3)
    assert size == 0.2
    assert np.linalg.norm([jaw.tip(a, 0.3) for a in q] - pts, axis=1).max() < 1e-4


def test_the_timing_starts_and_stops_at_rest_and_its_rates_agree_with_the_angles():
    line, pace = wild.calligraphy()
    run = wild.Run(wild.solve(line, 0.3, 0.3)[1], pace, 0.3)
    t, q, dq, ddq, v, s = run.at(1.0, 960)
    assert v[0] == 0 and v[-1] == 0 and s[0] == 0 and np.isclose(s[-1], run.length)
    assert v.max() <= 1.0 + 1e-9 and v.max() > 0.95
    seen = np.gradient(q, t, axis=0)
    assert np.abs(seen - dq)[2:-2].max() < 0.02 * np.abs(dq).max()
    seen2 = np.gradient(dq, t, axis=0)
    assert np.abs(seen2 - ddq)[2:-2].max() < 0.05 * np.abs(ddq).max()


def test_weaker_servos_are_slower():
    line, pace = wild.calligraphy(n=400)
    run = wild.Run(wild.solve(line, 0.3, 0.3)[1], pace, 0.3)
    full, half = run.fastest()[0], run.fastest(0.5)[0]
    assert 0 < half < full
    assert run.strain(0.98 * full)[0] <= 1 < run.strain(1.05 * full)[0]


def test_the_lift_raises_the_whole_figure():
    q = wild.eights(0.3, (55, 25), 90, loops=4, per_loop=120)
    z = np.array([jaw.tip(a, 0.3)[2] for a in q])
    assert z[-121:].mean() > z[:120].mean() + 0.05
    assert np.allclose(z[-240:-120], z[-120:], atol=1e-3)     # the last two loops are both fully lifted


def test_steady_leaves_out_the_easing_at_both_ends():
    line, pace = wild.kolam(laps=1)
    run = wild.Run(wild.solve(line, 0.3, 0.2)[1], pace, 0.3)
    t, _, _, _, v, _ = run.at(0.5, 240)
    full = run.steady(0.5, t)
    assert full.any() and np.allclose(v[full], 0.5, atol=1e-6)
    assert v[~full].min() == 0
