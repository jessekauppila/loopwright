"""The cat's cradle: does string catch on string, and does the take make Soldier's Bed for the right reason?"""
import numpy as np
import pytest

import cradle
import pair


def test_the_cradle_hangs_together_before_anyone_touches_it():
    g = cradle.Game()
    for n in "LR":
        g.d.actuator(f"pull{n}").ctrl = g.pull
    g.run(1.0)
    assert {f"post{h}{i}" for h in "LR" for i in range(3)} <= set(g.holding())
    assert np.median(g.tension()) > 0.3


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
    out, g = pair.play()
    assert out["ok"] and out["closest_mm"] > 5


def test_the_arm_refuses_what_it_cannot_reach():
    with pytest.raises(ValueError, match="cannot reach"):
        pair.Reach().solve(0.8, 0.2, 0)


def test_the_solver_lands_where_it_was_sent():
    r = pair.Reach()
    a = r.solve(pair.DISTANCE, pair.HEIGHT, 0)
    assert r.pose(a) == pytest.approx([pair.DISTANCE, pair.HEIGHT, 0], abs=2e-3)
