"""Checks on the clip list, the ratings and the page that shows them.

    pytest ribbon
"""
import functools
import http.client
import http.server
import json
import threading

import pytest

import clips
import shake
import studies
import wild


@pytest.fixture
def kept(tmp_path, monkeypatch):
    """Ratings go to a spare file, so the checks never touch Jesse's."""
    monkeypatch.setattr(clips, "RATINGS", tmp_path / "ratings.json")
    return clips.RATINGS


def test_every_clip_is_whole_and_its_copies_are_real_tests():
    seen = clips.load()
    assert len({c["id"] for c in seen}) == len(seen)
    tests = {**studies.STUDIES, **shake.MOVES, **wild.PATTERNS}
    for c in seen:
        assert c["title"] and c["family"] and c["seen"] and c["url"].startswith("https://")
        for copy in c.get("copies", []):
            assert copy["test"] in tests and c["differs"]


@pytest.mark.parametrize("url, plays", [
    ("https://www.youtube.com/watch?v=ef3-0bZAsJE", "https://www.youtube-nocookie.com/embed/ef3-0bZAsJE"),
    ("https://youtu.be/-kTR5du4bsM", "https://www.youtube-nocookie.com/embed/-kTR5du4bsM"),
    ("https://www.youtube.com/shorts/ZFWYLWdT3RI", "https://www.youtube-nocookie.com/embed/ZFWYLWdT3RI"),
    ("https://vimeo.com/150402507", "https://player.vimeo.com/video/150402507"),
    ("https://www.instagram.com/spey_ambassador/reel/Dg4ixQTi2lN/", "https://www.instagram.com/p/Dg4ixQTi2lN/embed/"),
    ("https://midcurrent.com/?p=9333", None)])
def test_links_turn_into_players(url, plays):
    assert clips.player(url) == plays


def test_saving_one_rating_leaves_the_others(kept):
    clips.save("S5", {"rating": 5, "why": "the folds", "moment": "0:04", "try": True})
    clips.save("C1", {"rating": 4})
    assert clips.ratings()["S5"]["why"] == "the folds" and clips.ratings()["C1"]["rating"] == 4


@pytest.mark.parametrize("clip, answer", [("nope", {"rating": 3}), ("S5", {"rating": 6}), ("S5", {"rating": True}), ("S5", {"why": 3}), ("S5", [])])
def test_bad_ratings_are_refused(kept, clip, answer):
    with pytest.raises(ValueError):
        clips.save(clip, answer)
    assert not kept.exists()


def test_the_page_server_saves_and_returns_ratings(kept, tmp_path):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(studies.Files, directory=str(tmp_path)))
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def ask(method, kind="application/json", **body):
        c = http.client.HTTPConnection("127.0.0.1", server.server_port)
        c.request(method, "/ratings", json.dumps(body) if body else None, {"Content-Type": kind})
        r = c.getresponse()
        return r.status, json.loads(r.read())

    try:
        assert ask("GET") == (200, {})
        assert ask("POST", clip="S5", answer={"rating": 5})[0] == 200
        assert ask("POST", clip="S5", answer={"rating": 9})[0] == 400
        assert ask("POST", kind="text/plain", clip="S5", answer={"rating": 1})[0] == 404   # what another website could send
        assert ask("GET")[1]["S5"]["rating"] == 5
    finally:
        server.shutdown()


def test_a_page_for_a_website_has_no_local_addresses_and_no_ratings(kept, tmp_path, monkeypatch):
    monkeypatch.setattr(studies, "RUNS", tmp_path)
    clips.save("S5", {"rating": 5, "why": "a private note"})
    studies.export(tmp_path / "site", "https://example.test/recordings")
    page = (tmp_path / "site" / "index.html").read_text()
    assert "127.0.0.1" not in page and "a private note" not in page and '"saves": false' in page
    assert "https://app.rerun.io/version/" in page and "https://example.test/recordings/" in page
