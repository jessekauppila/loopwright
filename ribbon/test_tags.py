"""The sheet of tags, checked on drawn clips where the scale and the camera are known."""
import cv2
import numpy as np
import pytest

import compare
import fake_video
import reader
import tags

FPS = 120


def camera(turn_deg, px_per_m=300.0, away=1.5, middle=(480, 288)):
    """Where points on the swing plane (metres, y down) land in a picture taken from the side by turn_deg."""
    a = np.radians(turn_deg)
    lens = px_per_m * away
    return np.array([[lens, 0, middle[0]], [0, lens, middle[1]], [0, 0, 1]]) @ \
        np.array([[np.cos(a), 0, 0], [0, 1, 0], [-np.sin(a), 0, away]])


def held_up(plane, frames, width=0.56, wobble=0.0, noise=3.0, size=(960, 720)):
    """A sheet held at the middle of the swing plane, seen by that camera."""
    flat = tags.sheet("poster-18x24in", dpi=100)
    px = 100 / 0.0254 * tags.WIDTH / 100 / width
    to_m = np.array([[1 / px, 0, -flat.shape[1] / 2 / px], [0, 1 / px, -flat.shape[0] / 2 / px], [0, 0, 1]])
    rng = np.random.default_rng(1)
    for _ in range(frames):
        shake = np.array([[1, 0, rng.normal(0, wobble)], [0, 1, rng.normal(0, wobble)], [0, 0, 1]])
        big = cv2.warpPerspective(flat, np.diag([4, 4, 1]) @ plane @ shake @ to_m, (size[0] * 4, size[1] * 4), borderValue=40)
        seen = cv2.resize(big, size, interpolation=cv2.INTER_AREA)
        yield cv2.cvtColor(np.clip(seen + rng.normal(0, noise, seen.shape), 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)


def read_sheet(turn, width=0.56, **how):
    return tags.scale_from(((i * 5, f) for i, f in enumerate(held_up(camera(turn), 20, width, **how))), FPS, width)


@pytest.mark.parametrize("turn", [0, 10, 25])
@pytest.mark.parametrize("width", [0.56, 0.252])
def test_the_sheet_measures_the_whole_swing_from_any_angle(turn, width):
    plane, report = read_sheet(turn, width)
    real = np.array([[-0.5, 0], [0.5, 0], [0, -0.4], [0, 0.5], [0.4, 0.4]])
    got = tags.to_plane(tags.to_plane(real, camera(turn)), plane)
    for a, b in ((0, 1), (2, 3), (0, 4)):
        assert np.linalg.norm(got[a] - got[b]) == pytest.approx(np.linalg.norm(real[a] - real[b]), rel=0.02)
    assert np.allclose(tags.from_plane(got, plane), tags.to_plane(real, camera(turn)), atol=1e-6)
    if width == 0.56:
        assert report["turned_deg"] == pytest.approx(turn, abs=6)


def test_a_sheet_held_crooked_still_leaves_up_as_up():
    a = np.radians(8)
    tipped = camera(0) @ np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    plane, _ = tags.scale_from(((i * 5, f) for i, f in enumerate(held_up(tipped, 20))), FPS, 0.56)
    down = tags.to_plane([480.0, 388], plane) - tags.to_plane([480.0, 288], plane)
    assert abs(down[0]) < 0.01 and down[1] == pytest.approx(100 / 300, rel=0.02)


def test_no_sheet_or_one_never_held_still_gives_no_scale():
    blank = np.zeros((720, 960, 3), np.uint8)
    with pytest.raises(ValueError):
        tags.scale_from(((i * 5, blank) for i in range(40)), FPS, 0.56)
    one = list(held_up(camera(0), 2))
    with pytest.raises(ValueError):                                   # seen twice, half a second apart
        tags.scale_from([(0, one[0]), (60, one[1])], FPS, 0.56)
    assert "moved" in tags.words(read_sheet(0, wobble=0.02)[1])


def test_the_printed_sheets_hold_the_right_size_and_can_be_read():
    for kind, (wide, _, size) in tags.SHEETS.items():
        page = tags.sheet(kind, dpi=150)
        found = tags.find(cv2.cvtColor(page, cv2.COLOR_GRAY2BGR), tags.detector())
        assert (found[1, 1, 0] - found[0, 0, 0]) / 150 * 2.54 == pytest.approx(tags.WIDTH * size, abs=0.05)
        assert wide > tags.WIDTH * size


def test_a_clip_filmed_from_the_side_reads_true_speeds_with_the_sheet(tmp_path):
    """Sheet first, then the swing, through a video file; the camera is 20 degrees off square."""
    swing, truth = fake_video.make("figure-eight", size_cm=60, speed=2.0, seconds=3.0, fps=FPS)
    flat_to_m = np.array([[1 / 300, 0, -480 / 300], [0, 1 / 300, -288 / 300], [0, 0, 1]])
    side = camera(20) @ flat_to_m
    path, pages = tmp_path / "clip.mp4", list(held_up(camera(20), 10))
    frames = [p for p in pages for _ in range(10)] + [cv2.warpPerspective(f, side, (960, 720)) for f in swing]
    fake_video.write(np.array(frames), path, FPS)

    plane, _ = tags.scale_of(path, FPS, 0.56)
    start = len(pages) * 10 / FPS
    found = reader.read_video(path, plane, FPS, start=start)
    assert len(found["tip_px"]) == len(swing)
    steady = found["tip_speed"][truth["t"] > 1.2][:-2]
    assert np.abs(steady - 2.0).max() < 0.12
    one_scale = reader.read_video(path, 1 / 300, FPS, start=start)["tip_speed"][truth["t"] > 1.2][:-2]
    assert np.abs(one_scale - 2.0).max() > 0.3                         # what the tags put right
    out = compare.compare(reader.video_frames(path, int(round(start * FPS))), FPS, plane, 1.0)
    assert out["scores"]["chain_gap_mm_mean"] < 15


def test_separate_stickers_on_a_board_measure_true():
    size, see = (0.66, 0.51, 0.16), camera(15)
    seen = tags.to_plane(tags.corners(size), see)
    plane, report = tags.map_from(seen, size)
    got = tags.to_plane(tags.to_plane(np.array([[-0.5, 0.2], [0.5, -0.2]]), see), plane)
    assert np.linalg.norm(got[0] - got[1]) == pytest.approx(np.hypot(1.0, 0.4), rel=1e-3)
    assert report["corner_error_mm"] < 0.01
    assert tags.map_from(seen, (0.66, 0.48, 0.16))[1]["corner_error_mm"] > 3      # a wrong measurement shows


def test_each_sticker_is_its_own_tag_at_the_right_size():
    for i in range(4):
        squares, ids, _ = tags.detector().detectMarkers(tags.sticker(i, dpi=100))
        assert ids.ravel().tolist() == [i]
        assert np.linalg.norm(squares[0][0][0] - squares[0][0][1]) / 100 * 2.54 == pytest.approx(tags.STICKER, abs=0.06)
