"""The bring-up sequence's judgements, without an arm."""
import pytest

import bringup as bu

GOOD = {i: (12.1, 30) for i in range(1, 7)}


def test_scan_wants_all_six_twice_at_12_volts():
    assert bu.judge_scan([GOOD, GOOD])["passes"] == 2
    with pytest.raises(bu.Failed, match="not 1-6"):
        bu.judge_scan([GOOD, {i: GOOD[i] for i in range(1, 4)}])        # the chain dropping out after the elbow
    with pytest.raises(bu.Failed, match="V"):
        bu.judge_scan([GOOD | {6: (9.0, 30)}])
    with pytest.raises(bu.Failed, match="cool"):
        bu.judge_scan([GOOD | {6: (12.0, 55)}])


def test_range_must_change_and_match_the_drawing():
    before = {"range_min": 956, "range_max": 1782}
    got = bu.judge_range(before, {"range_min": 1190, "range_max": 2180}, 90)   # the v2 fork, Dec 27
    assert got["travel_deg"] == pytest.approx(93, abs=0.5) and got["middle"] == 1685
    with pytest.raises(bu.Failed, match="did not change"):
        bu.judge_range(before, before, 90)
    with pytest.raises(bu.Failed, match="stop is missing"):
        bu.judge_range(before, {"range_min": 1190, "range_max": 1700}, 90)


def test_nudge_judged_on_reach_return_and_load():
    ok = {"ok": True, "moves": [{"deg": 4.4, "load": -40}, {"deg": 0.6, "load": 40}]}   # the fork, 5 deg, Dec 27
    assert bu.judge_nudge(ok, 5)["out_deg"] == 4.4
    with pytest.raises(bu.Failed, match="guard"):
        bu.judge_nudge({"ok": False, "why": "ran to 1993: guard cut torque"}, 5)
    with pytest.raises(bu.Failed, match="reached only"):
        bu.judge_nudge({"ok": True, "moves": [{"deg": 1.0, "load": 0}, {"deg": 0.0, "load": 0}]}, 5)
    with pytest.raises(bu.Failed, match="came back"):
        bu.judge_nudge({"ok": True, "moves": [{"deg": 5.0, "load": 0}, {"deg": 3.0, "load": 0}]}, 5)
    with pytest.raises(bu.Failed, match="rubs"):
        bu.judge_nudge({"ok": True, "moves": [{"deg": 5.0, "load": 600}, {"deg": 0.2, "load": 0}]}, 5)


def test_every_part_has_its_steps():
    for name, part in bu.PARTS.items():
        assert all(s in bu.ACTIONS for s in bu.STEPS[part["kind"]]), name
