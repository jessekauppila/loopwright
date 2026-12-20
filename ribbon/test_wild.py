"""Checks on the wild patterns: the lines, the timing and the joints that follow them.

    pytest ribbon
"""
import numpy as np
import pytest

import jaw
import lengths
import longrun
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


def tightest(p):
    d = np.gradient(p, axis=0)
    dd = np.gradient(d, axis=0)
    return (np.linalg.norm(d, axis=1) ** 3 / np.abs(d[:, 0] * dd[:, 1] - d[:, 1] * dd[:, 0]))[3:-3].min()


def test_three_large_loops_turn_more_gently_than_four_small_ones():
    assert tightest(wild.kolam(loop=1.6, dots=3)[0]) > 2 * tightest(wild.kolam()[0])


def test_winding_stays_on_the_ball_and_covers_more_of_it_than_one_figure_eight():
    size = wild.largest_ball(0.3)
    q = wild.wound(0.3, size, per_loop=240)
    assert wild.inside(q)
    one, all_ = (np.array([jaw.tip(a, 0.3) for a in x]) for x in (wild.wound(0.3, size, turns=1, wind=0, per_loop=240), q))
    assert np.allclose(sorted(one[:-1, 2]), sorted(all_[:240, 2]), atol=1e-6)      # turning the base changes no heights
    assert wild.covered(all_, 0.3) > 2 * wild.covered(one, 0.3)


def test_the_petals_meet_at_the_top_and_the_base_sweeps_there_and_back():
    q = wild.petals(0.3, 100, each=3, sweeps=2, per_loop=240)
    top = jaw.tip(jaw.top_pose(0.3, 40, jaw.rolls()[1]), 0.3)
    near = np.linalg.norm([jaw.tip(a, 0.3) - top for a in q], axis=1) < 0.05
    assert (np.diff(near.astype(int)) == 1).sum() == 2 * 3 * 2        # two petals a loop, each through the top
    assert wild.inside(q) and np.allclose(q[0], q[-1], atol=1e-6)
    assert np.ptp(q[:, 0]) > np.radians(130)


def test_a_lasting_speed_keeps_every_servo_inside_its_rated_load():
    q = wild.wound(0.3, 100, turns=2)
    run = wild.Run(q, np.ones(len(q)), 0.3)
    top = run.fastest()[0]
    held = run.lasting(top)
    assert 0 < held <= top and run.load(held).max() <= 1
    assert run.load(0.9 * held).max() < run.load(top).max()


def test_the_long_run_ends_where_it_began_and_stays_inside_the_joints():
    q, _ = longrun.line(0.3, 10)
    assert np.allclose(q[0], q[-1], atol=1e-6) and wild.inside(q)


def test_a_longer_ribbon_reaches_further_down():
    run, peak, _, speed = lengths.motion("circle", 0.3, True)
    short, long = (lengths.ribbon(run, peak, r) for r in (0.5, 1.0))
    assert speed["speed_m_s"] <= speed["fastest_m_s"]
    assert 0 < short["held_m"] <= 0.5 and long["reaches_down_m"] > short["reaches_down_m"]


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
