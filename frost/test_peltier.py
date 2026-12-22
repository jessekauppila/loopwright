"""The Peltier model against its own datasheet and simple balances."""
import dataclasses

import pytest

import peltier as pe

K = pe.KELVIN


def test_the_module_reproduces_its_sheet():
    hot = pe.T_SHEET
    pull, _, volts = pe.module(pe.I_MAX, hot - pe.DT_MAX, hot)
    assert pull == pytest.approx(0, abs=0.5)           # at full current and the largest difference, it pulls nothing
    assert volts == pytest.approx(pe.V_MAX, rel=0.01)
    most, _, _ = pe.module(pe.I_MAX, hot, hot)
    assert 45 < most < 65                               # sheets give about 50 to 57 W with no difference


def test_heat_out_is_heat_in_plus_power():
    pull, push, volts = pe.module(4.0, 260.0, 310.0)
    assert push == pytest.approx(pull + volts * 4.0, rel=1e-9)


def test_backwards_it_heats_the_plate():
    pull, _, _ = pe.module(-2.0, 260.0, 300.0)
    assert pull < 0


def test_a_settled_plate_balances_its_heat():
    p = pe.Plate(size=0.08, sink=0.3)
    s = pe.settle(p, 4.0)
    leak, _ = pe.load(p, s["plate_c"])
    assert leak == pytest.approx(s["pulled_w"], abs=0.2)
    pull, push, volts = pe.module(4.0, s["plate_c"] - s["pulled_w"] * pe.PASTE + K, s["hot_c"] + K)
    assert s["hot_c"] == pytest.approx(p.room + push * (p.sink + pe.PASTE), abs=0.3)


def test_better_heatsinks_smaller_plates_and_stronger_modules_go_colder():
    base = pe.Plate()
    t = lambda **k: pe.coldest(dataclasses.replace(base, **k))["plate_c"]
    assert t(sink=0.15) < t(sink=0.3) < t(sink=0.5)
    assert t(size=0.06) < t(size=0.10) < t(size=0.15)
    assert t(dt_max=66) < t(dt_max=55) < t(dt_max=45)


def test_a_cycle_cools_then_melts_quickly_backwards():
    p = pe.Plate(size=0.08)
    best = pe.coldest(p)
    rows = pe.cycle(p, best["amps"], [("cool", 900, None), ("melt", 120, -2.0)])
    assert [r for r in rows if r["phase"] == "cool"][-1]["plate_c"] == pytest.approx(best["plate_c"], abs=1.0)
    assert rows[-1]["plate_c"] > 5
