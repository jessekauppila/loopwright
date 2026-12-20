"""A take from end to end with a pretend Pi, and the choices the Pi program makes."""
import json
import pathlib
import sys
import types

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "pi"))
import fake_video
import reader
import ribbon_cam
import tags
import take


def mode(size, fps, crop, bits=8):
    return {"size": size, "fps": fps, "bit_depth": bits, "crop_limits": [0, 0, *crop]}


def test_the_widest_view_that_is_fast_enough_wins():
    module_2 = [mode([640, 480], 206, [1280, 960]), mode([1640, 1232], 83, [3280, 2464]), mode([1640, 1232], 41, [3280, 2464], 10),
                mode([1920, 1080], 47, [1920, 1080]), mode([3280, 2464], 21, [3280, 2464])]
    best = ribbon_cam.choose_mode(module_2)
    assert best["size"] == [1640, 1232] and best["fps"] == 83
    slow = [mode([640, 480], 30, [1280, 960]), mode([1640, 1232], 15, [3280, 2464])]
    assert ribbon_cam.choose_mode(slow)["fps"] == 30


@pytest.mark.parametrize("size,fps", [([1640, 1232], 83), ([1536, 864], 120), ([640, 480], 58)])
def test_the_picture_fits_what_the_pi_can_encode(size, fps):
    wide, high = ribbon_cam.picture_size(size, fps)
    assert -(-wide // 16) * -(-high // 16) * fps <= ribbon_cam.BLOCKS
    assert wide <= size[0] and wide / high == pytest.approx(size[0] / size[1], rel=0.01)
    assert wide >= 640


def test_in_the_dark_gain_goes_first_then_the_shutter_then_it_owns_up():
    assert ribbon_cam.exposure(4000, 10) == (1000, 4.0, 1.0)
    assert ribbon_cam.exposure(20000, 10) == (2000, 10, 1.0)
    shutter, gain, share = ribbon_cam.exposure(80000, 10)
    assert (shutter, gain) == (4000, 10) and share == pytest.approx(0.5)


def test_lost_frames_are_counted_and_do_not_bend_the_frame_rate():
    times = np.delete(np.arange(600) / 80 * 1e6, [100, 300, 301])
    fps, lost = take.steadiness(times)
    assert lost == 3 and fps == pytest.approx(80, rel=1e-3)


def test_frame_times_come_back_to_this_clock_through_drift():
    before, after = {"at": 100.0, "gap_s": 50.0}, {"at": 200.0, "gap_s": 50.01}
    assert take.to_here([150e6, 200.005e6, 250.01e6], before, after) == pytest.approx([100, 150, 200], abs=1e-3)


def test_a_name_cannot_reach_outside_the_takes_folder():
    with pytest.raises(RuntimeError):
        ribbon_cam.path_of("../../.ssh/config")


def film(monkeypatch, tmp_path, **environment):
    monkeypatch.setenv("PRETEND_TAKES", str(tmp_path / "ribbon-takes"))
    monkeypatch.setenv("PRETEND_HURRY", "1")
    for key, value in environment.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(take, "RUNS", tmp_path / "runs")
    args = types.SimpleNamespace(pi="pretend", seconds=3, fps=120, shutter=1000, distance=None, quiet=True, hurry=True,
                                 width_cm=56, height_cm=None, tag_cm=None)
    rig = take.Rig("pretend")
    out = take.film(rig, args, True)
    rig.close()
    return out, json.loads(next((tmp_path / "runs").glob("take-*.json")).read_text())


def test_a_whole_take_comes_back_timed_and_reads_the_true_speed(monkeypatch, tmp_path):
    import time
    began = time.monotonic()
    (video, fps, start), record = film(monkeypatch, tmp_path)
    plane, _ = tags.scale_of(video, fps, 0.56)
    found = reader.read_video(video, plane, fps, start=start)
    speed = found["tip_speed"][int(1.2 * fps):int(2.8 * fps)]
    assert np.median(speed) == pytest.approx(2.0, rel=0.03)
    # At 60 frames a second the reader's smoothing cuts tight turns, so even a
    # perfect reading of them is low. The take must add almost nothing to that.
    _, truth = fake_video.make("figure-eight", 60, 2.0, seconds=3.5, fps=60)
    perfect = reader.speed_of(truth["tip_px"] / 300, 60)[int(1.2 * fps):int(2.8 * fps)]
    assert perfect.min() < 1.82 and speed.min() == pytest.approx(perfect.min(), abs=0.05)
    assert record["scores"]["frames_lost"] == 0
    # The pretend Pi's clock is hours out; its frame times must still land within this test.
    assert began < record["frame_times"][0] < time.monotonic()
    assert record["scores"]["clock_within_s"] < 0.05
    assert not list((tmp_path / "ribbon-takes").iterdir())      # the Pi's copy went, after ours was checked


def test_lost_frames_do_not_move_the_start_of_the_swing(monkeypatch, tmp_path):
    (_, fps, start), record = film(monkeypatch, tmp_path, PRETEND_LOST="50,51,52,400")
    assert record["scores"]["frames_lost"] == 4
    assert record["swing_frame"] == round(14 * 60) - 4
    assert round(start * fps) == record["swing_frame"]


def test_a_video_that_arrives_broken_is_left_on_the_pi(monkeypatch, tmp_path):
    monkeypatch.setattr(take.Rig, "fetch", lambda self, path, to: pathlib.Path(to).write_bytes(b"half") > 0)
    with pytest.raises(SystemExit, match="still on the Pi"):
        film(monkeypatch, tmp_path)
    assert list((tmp_path / "ribbon-takes").glob("*.h264"))


def test_the_pi_program_says_what_is_wrong_and_keeps_going(monkeypatch, tmp_path):
    monkeypatch.setenv("PRETEND_TAKES", str(tmp_path / "ribbon-takes"))
    rig = take.Rig("pretend")
    with pytest.raises(SystemExit, match="up to 120 seconds"):
        rig.ask("record", name="x", seconds=999)
    assert rig.ask("about")["camera"] == "pretend"
    rig.close()
