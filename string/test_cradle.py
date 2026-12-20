"""The cat's cradle: does string catch on string, and does the take make Soldier's Bed for the right reason?"""
import numpy as np
import pytest

import cradle
import pair
import plan
import roll


def test_the_cradle_hangs_together_before_anyone_touches_it():
    g = cradle.Game()
    for n in "LR":
        g.d.actuator(f"pull{n}").ctrl = g.pull
    g.run(1.0)
    assert {f"post{h}{i}" for h in "LR" for i in range(3)} <= set(g.holding())
    assert np.median(g.tension()) > 0.3


def drawn(*corners):
    """A string pulled straight from corner to corner, and the four pegs."""
    c = {"a": (-.04, -.1), "b": (.04, -.1), "c": (.04, .1), "d": (-.04, .1)}
    p = np.array([c[k] for k in corners]) + [(.0011 * i, .0007 * (i % 3)) for i in range(len(corners))]   # no two strands on top of each other
    q = np.vstack([p, p[:1]])
    line = np.vstack([np.linspace(u, v, 24, endpoint=False) for u, v in zip(q, q[1:])])
    return np.c_[line, np.zeros(len(line))], np.array([(*c[k], 0) for k in "abcd"])


def test_soldiers_bed_is_two_sides_and_two_doubled_diagonals():
    assert cradle.name(*drawn(*"acadbdcb")) == "soldier's bed"
    assert cradle.name(*drawn(*"adbcacbd")) == "4 crossings"                # a doubled side as well: not the figure


def test_a_single_x_is_not_soldiers_bed():
    assert cradle.name(*drawn(*"abdc")) == "single X"
    assert cradle.name(*drawn(*"abcd")) == "open loop"


def test_floating_pegs_make_soldiers_bed():
    out, _ = cradle.play()
    assert out["figure"] == "soldier's bed"


def test_string_catches_on_string_only_when_told_to():
    def most(catch):
        g, n = cradle.Game(catch=catch), 0
        for n_ in "LR":
            g.d.actuator(f"pull{n_}").ctrl = g.pull
        for _ in range(20):
            g.run(0.05)
            n = max(n, sum(max(c.geom) < 0 for c in g.d.contact[:g.d.ncon]))
        return n
    assert most(True) > 0 and most(False) == 0


def test_pegs_without_lips_lose_the_crossing():
    assert cradle.play(lip=0.0)[0]["figure"] != "soldier's bed"


def test_two_arms_make_soldiers_bed_and_touch_nothing():
    out, g = roll.play()
    assert out["ok"] and out["strands"] == {"out": 4, "under": 4} and out["closest_mm"] > 2


def test_the_arm_refuses_what_it_cannot_reach():
    with pytest.raises(ValueError, match="cannot reach"):
        pair.Reach().solve(0.8, 0.2, 0)


def test_the_solver_lands_where_it_was_sent():
    r = pair.Reach()
    a = r.solve(pair.DISTANCE, pair.HEIGHT, 0)
    assert r.pose(a) == pytest.approx([pair.DISTANCE, pair.HEIGHT, 0], abs=2e-3)


def test_the_roll_layout_lands_where_it_was_sent():
    r = roll.Reach()
    assert np.abs(r.miss(r.solve(-0.0227, 0.029, -57), np.array([r.place[0], -0.0227 - r.place[1], 0.029 + r.place[2]]), np.radians(-57))).max() < 1e-3


def test_a_plan_is_checked_before_it_is_played():
    assert plan.reachable(plan.OURS) is None
    far = {**plan.OURS, "place": [0.9, -0.08, 0.10]}
    assert "cannot reach" in plan.reachable(far)
