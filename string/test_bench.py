import functools

import mujoco
import numpy as np
import pytest

import bench
from ik import Reach
from moves import TAUT, play

play = functools.cache(play)


def test_tension_agrees_with_the_push_on_the_wall_pegs():
    """An independent check: two strands pull each way, so the wall carries twice the tension plus the string's weight."""
    _, p = play("fork", "hold")
    up, f = 0.0, np.zeros(6)
    for i, c in enumerate(p.d.contact[:p.d.ncon]):
        name = p.m.geom(max(c.geom)).name
        if name.startswith("wall"):
            mujoco.mj_contactForce(p.m, p.d, i, f)
            up += abs(f[:3] @ c.frame.reshape(3, 3)[:, 2])
    assert up == pytest.approx(2 * bench.tension(p.d) + 9.81 * bench.STRING_KG_M * bench.LOOP, rel=0.15)


def test_a_held_string_is_taut_and_barely_stretched():
    out, _ = play("fork", "hold")
    assert out["ok"] and out["pull_end"] >= TAUT
    assert abs(out["stretch_pct"]) < 3


def test_stretchy_string_stretches_more():
    assert play("fork", "hold", stretch="stretchy")[0]["stretch_pct"] > play("fork", "hold")[0]["stretch_pct"] + 1


def test_the_stock_jaws_take_the_loop_and_put_it_back():
    out, _ = play("jaws", "carry")
    assert out["taken"] and out["returned"] and out["clearance_mm"] > 0


def test_a_plain_peg_drags_a_taut_string_instead_of_slipping_out():
    out, _ = play("fork", "letgo")
    assert not out["ok"] and out["yank"] > 1.4 * out["pull_start"]


def test_closing_the_jaws_lets_go_without_a_yank():
    out, _ = play("jaws", "letgo")
    assert out["ok"] and out["yank"] < 1.2 * out["pull_start"]


def test_a_loop_that_misses_the_pegs_is_not_called_a_success():
    """The wall 60 mm to one side: the arm must not score a carry."""
    try:
        out, _ = play("jaws", "carry", wall_shift=(0.06, 0.0))
    except ValueError:
        return
    assert not out["ok"]


def test_nonsense_is_refused():
    with pytest.raises(ValueError):
        bench.build("spoon")
    with pytest.raises(ValueError):
        bench.build("retract", lip=0.002)
    with pytest.raises(ValueError, match="cannot reach"):
        Reach(bench.build("fork")).solve(np.array([0.8, 0, 0.3]))


def test_pushing_the_loop_off_pulls_less_than_drawing_the_pegs_back():
    push, pull = play("pusher", "letgo")[0], play("retract", "letgo")[0]
    assert push["ok"] and push["yank"] < pull["yank"]


def test_the_jaws_still_hold_when_the_aim_is_5_mm_out():
    assert play("jaws", "hold", wall_shift=(0.005, -0.005))[0]["ok"]


def test_spreading_pegs_carry_a_slippery_loop_that_the_stock_jaws_lose():
    assert play("spread", "carry", mu=0.15)[0]["ok"]
    assert not play("jaws", "carry", mu=0.15)[0]["ok"]


def test_spreading_pegs_let_go_by_closing():
    out, _ = play("spread", "letgo")
    assert out["ok"] and out["yank"] < 1.2 * out["pull_start"]


def test_a_collar_drops_one_loop_and_keeps_the_other():
    assert play("sleeves", "dropone")[0]["ok"]
    with pytest.raises(ValueError, match="cannot drop one"):
        play("spread", "dropone")
