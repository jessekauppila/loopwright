"""The thermal model against answers worked by hand."""
import dataclasses

import numpy as np
import pytest

import thermal as th


def fixed_air(monkeypatch, h_top, h_bot):
    monkeypatch.setattr(th, "radiate", lambda surface, seen: 0.0 * surface)
    monkeypatch.setattr(th, "h_air", lambda surface, air, rig, speed, faces_up: h_top if faces_up else h_bot)


def test_settled_glass_matches_heat_flowing_through_three_layers(monkeypatch):
    fixed_air(monkeypatch, 8.0, 12.0)
    rig = th.Rig(pads=0)
    flow = (rig.room - rig.cooler) / (1 / 8 + rig.thickness / th.GLASS_K + 1 / 12)
    top, bottom, _ = th.steady(rig)
    assert top == pytest.approx(rig.room - flow / 8, abs=0.01)
    assert bottom == pytest.approx(rig.cooler + flow / 12, abs=0.01)
    run = th.simulate(rig, [("cool", 60, False, True)], every=600)
    assert run["top"][-1].mean() == pytest.approx(top, abs=0.05)


def test_the_pads_heat_held_in_the_glass_adds_up(monkeypatch):
    fixed_air(monkeypatch, 0.0, 0.0)
    rig = th.Rig()
    run = th.simulate(rig, [("melt", 5, True, False)], start=-10.0, every=300)
    x = run["x"]
    per_area = th.pad_flux(rig, x).mean()
    expected = -10 + per_area * 300 / (th.GLASS_RHO * th.GLASS_C * rig.thickness)
    held = (run["top"][-1].mean() + run["bottom"][-1].mean()) / 2
    assert held == pytest.approx(expected, abs=0.3)
    # Two pads of 3.7 W under a 15 cm pane: 7.4 W into 0.0225 m2, as long as the strips are counted right.
    assert per_area * rig.width ** 2 == pytest.approx(2 * th.PAD_W * th.PAD_LONG / rig.width * rig.width / th.PAD_LONG, rel=1e-6)


def test_water_vapour_matches_the_tables():
    assert th.vapour_water(20) == pytest.approx(2339, rel=0.005)
    assert th.vapour_ice(-10) == pytest.approx(259.9, rel=0.005)
    point, kind = th.frost_point(0.40 * th.vapour_water(20))
    assert kind == "dew" and point == pytest.approx(6.0, abs=0.2)
    point, kind = th.frost_point(0.15 * th.vapour_water(20))
    assert kind == "frost" and point < 0


def test_a_fan_under_the_glass_is_what_gets_it_below_freezing():
    still, blown = th.steady(th.Rig())[0], th.steady(th.Rig(under_fan=1.5))[0]
    assert still > -1 and blown < -5


def test_pads_at_the_ends_clear_a_small_pane_but_not_the_middle_of_a_wide_one():
    plan = [("cool", 40, False, True), ("melt", 8, True, False)]
    for width, cleared in ((0.10, 1.0), (0.15, 0.7)):
        rig = th.Rig(width=width, hood=True, under_fan=1.5)
        share = th.summarise(rig, th.simulate(rig, plan, every=20), plan)["share_cleared_by_end_of_melt"]
        assert share == 1.0 if cleared == 1.0 else share < cleared
