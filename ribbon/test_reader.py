"""The video reader, checked against fake videos where the truth is known."""
import numpy as np
import pytest

import fake_video
import reader


@pytest.fixture(scope="module")
def clip():
    return fake_video.make("figure-eight", size_cm=60, speed=2.0, seconds=3.0)


@pytest.fixture(scope="module")
def found(clip):
    frames, truth = clip
    return reader.read_frames(frames, fps=truth["fps"], metres_per_pixel=1 / truth["px_per_m"])


def test_finds_the_tip_marker_to_within_two_pixels(clip, found):
    _, truth = clip
    assert found["tip_found"].all()
    assert np.linalg.norm(found["tip_px"] - truth["tip_px"], axis=1).max() < 2.0


def test_measures_tip_speed_to_within_five_percent(clip, found):
    _, truth = clip
    steady = truth["t"] > 1.2  # after the one second run-up
    middle = found["tip_speed"][steady][:-2]  # the last two frames have no speed: nothing after them
    assert np.abs(middle - 2.0).max() < 0.1
    assert abs(found["summary"]["tip_speed_median_m_s"] - np.median(truth["tip_speed"])) < 0.1


def test_centre_line_follows_the_ribbon_from_tip_to_tail(clip, found):
    _, truth = clip
    for i in (0, 150, 250, 359):  # hanging still, mid run-up, and at speed
        line, true = found["centre_px"][i], truth["ribbon_px"][i]
        gaps = np.linalg.norm(line[:, None] - true[None], axis=-1).min(axis=1)
        assert gaps.max() < 6.0, f"frame {i}"                      # every point lies on the ribbon
        assert np.linalg.norm(line[0] - true[0]) < 12.0            # and it starts at the tip
        assert np.linalg.norm(line[-1] - true[-1]) < 12.0          # and ends at the tail


def test_measures_ribbon_length_where_the_ribbon_does_not_cross_itself(clip, found):
    assert abs(found["ribbon_length_m"][0] - 1.0) < 0.05  # hanging straight


def test_a_frame_with_no_marker_is_reported_missing_not_guessed(clip):
    frames, truth = clip
    blank = np.zeros_like(frames[:3])
    out = reader.read_frames(blank, fps=truth["fps"], metres_per_pixel=1 / truth["px_per_m"])
    assert not out["tip_found"].any()
    assert np.isnan(out["tip_speed"]).all()


def test_reads_the_same_from_a_compressed_video_file(clip, found, tmp_path):
    frames, truth = clip
    path = tmp_path / "clip.mp4"
    fake_video.write(frames, path, truth["fps"])
    out = reader.read_video(path, metres_per_pixel=1 / truth["px_per_m"])
    assert len(out["tip_px"]) == len(frames)
    assert np.linalg.norm(out["tip_px"] - truth["tip_px"], axis=1).max() < 3.0
    assert abs(out["summary"]["tip_speed_median_m_s"] - found["summary"]["tip_speed_median_m_s"]) < 0.05


def test_slow_motion_footage_needs_the_real_frame_rate(clip, tmp_path):
    frames, truth = clip
    path = tmp_path / "slow.mp4"
    fake_video.write(frames, path, 30)  # filmed at 120, saved to play at 30, as phones do
    slow = reader.read_video(path, metres_per_pixel=1 / truth["px_per_m"])
    right = reader.read_video(path, metres_per_pixel=1 / truth["px_per_m"], fps=120)
    assert abs(slow["summary"]["tip_speed_median_m_s"] - 0.5) < 0.05
    assert abs(right["summary"]["tip_speed_median_m_s"] - 2.0) < 0.1


def test_traces_the_whole_ribbon_in_most_frames_of_a_looping_figure_eight(clip, found):
    # Where the tail ends on or beside another part of the ribbon, one frame
    # cannot say which strand is which, and the line stops short.
    _, truth = clip
    whole = [np.linalg.norm(line[-1] - true[-1]) < 12 and abs(length - 1.0) < 0.1
             for line, true, length in zip(found["centre_px"], truth["ribbon_px"], found["ribbon_length_m"])]
    assert np.mean(whole) > 0.85


def test_traces_the_whole_ribbon_in_every_frame_when_it_does_not_lie_on_itself():
    frames, truth = fake_video.make("circle", size_cm=40, speed=2.0, seconds=2.0)
    out = reader.read_frames(frames, truth["fps"], 1 / truth["px_per_m"])
    assert np.abs(out["ribbon_length_m"] - 1.0).max() < 0.05
