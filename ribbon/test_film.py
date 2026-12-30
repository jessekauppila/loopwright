import json
import time

import film


def test_a_run_is_filmed_under_its_own_name_and_timed(tmp_path, monkeypatch):
    monkeypatch.setenv("PRETEND_TAKES", str(tmp_path / "pi"))
    monkeypatch.setenv("PRETEND_SWING_FROM", "0")
    cam = film.Camera("pretend", fps=60, out=tmp_path)
    assert cam.start("eight-test", 1.0)
    started = time.monotonic()
    time.sleep(1.0)
    video = cam.finish(started)
    cam.close()
    assert video == tmp_path / "eight-test.mp4" and video.stat().st_size > 0
    rec = json.loads((tmp_path / "eight-test-video.json").read_text())
    assert rec["run"] == "eight-test" and rec["frames"] == len(rec["frame_times"])
    # the arm started LEAD_S after the first frame, so about that many frames in
    assert abs(rec["arm_start_frame"] / rec["fps"] - film.LEAD_S) < 0.5
    assert not list((tmp_path / "pi").glob("eight-test*"))          # the Pi's copy is gone once this one is checked


def test_a_dead_camera_never_stops_the_arm(tmp_path, capsys):
    cam = film.Camera("pretend", out=tmp_path)

    class Dead:
        def ask(self, *a, **k):
            raise SystemExit("The Pi hung up.")
    cam.rig = Dead()
    assert cam.start("eight-test", 1.0) is False                   # says so, raises nothing
    assert cam.finish(time.monotonic()) is None
    assert cam.start("eight-test-2", 1.0) is False
    assert "carry on unfilmed" in capsys.readouterr().out
