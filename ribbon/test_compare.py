"""Checks on the comparison, using fake videos whose ribbon is known.

    pytest ribbon
"""
import numpy as np

import fake_video
from compare import along, compare, fill_gaps, line_gap


def test_gaps_in_the_tip_track_are_filled():
    track = np.array([[0.0, 0.0], [np.nan, np.nan], [2.0, 4.0]])
    assert np.allclose(fill_gaps(track)[1], [1.0, 2.0])


def test_a_short_line_is_finished_hanging_down():
    shape = along([[0.0, 0.0], [0.5, 0.0]], 4, length=1.0)
    assert np.allclose(shape[-1], [0.5, -0.5])
    assert np.allclose(shape[2], [0.5, 0.0])


def test_a_line_on_the_prediction_has_no_gap():
    predicted = np.stack([np.linspace(0, 1, 50), np.zeros(50)], axis=-1)
    assert line_gap(predicted[:20], predicted) < 0.002
    assert abs(line_gap(predicted[:20] + [0.0, 0.1], predicted) - 0.1) < 0.002


def test_a_chain_video_matches_the_chain_and_not_the_physics():
    # The fake video is drawn from the trailing chain, so the chain driven by
    # the tip read back from it should land on the ribbon read from it. The
    # physics ribbon, which sags, should not.
    frames, truth = fake_video.make("figure-eight", size_cm=60, speed=2.0, links=100, seconds=3.0, fps=120)
    r = compare(frames, truth["fps"], 1 / truth["px_per_m"], length=truth["length"], chain_links=100)
    s = r["scores"]
    assert s["frames_scored"] > 100
    assert s["chain_gap_mm_mean"] < 15  # a pixel is 3.3 mm
    assert s["physics_gap_mm_mean"] > 3 * s["chain_gap_mm_mean"]
