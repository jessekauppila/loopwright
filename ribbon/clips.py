"""The clips of people moving light things through the air, and what Jesse thinks of them.

The list is clips.json, kept by hand. Nothing is downloaded: the page shows each
clip in its own site's player, or links to it. Ratings are made on the page
(python ribbon/studies.py --show, then "Movement clips") and kept apart, in
clip_ratings.json, so rebuilding the page or changing the list never loses one.
"""
import json
import pathlib
import re
import threading

HERE = pathlib.Path(__file__).resolve().parent
LIST, RATINGS = HERE / "clips.json", HERE / "clip_ratings.json"
_saving = threading.Lock()


def player(url):
    """The address that plays this link inside another page, or None if it can only be linked to."""
    for pattern, address in ((r"(?:youtube\.com/(?:watch\?v=|shorts/)|youtu\.be/)([\w-]{11})", "https://www.youtube-nocookie.com/embed/{}"),
                             (r"vimeo\.com/(\d+)", "https://player.vimeo.com/video/{}"),
                             (r"instagram\.com/(?:[\w.]+/)?(?:p|reel)/([\w-]+)", "https://www.instagram.com/p/{}/embed/")):
        found = re.search(pattern, url)
        if found:
            return address.format(found.group(1))
    return None


def load():
    """Every clip, with where it plays."""
    return [c | {"player": None if c.get("link_only") else player(c["url"])} for c in json.loads(LIST.read_text())]


def ratings(file=None):
    file = file or RATINGS
    return json.loads(file.read_text()) if file.exists() else {}


def clean(answer):
    """One well-formed rating, or ValueError."""
    if not isinstance(answer, dict):
        raise ValueError("a rating is a set of named answers")
    score, why, moment, wanted = answer.get("rating"), answer.get("why", ""), answer.get("moment", ""), answer.get("try", False)
    if isinstance(score, bool) or score not in (None, 1, 2, 3, 4, 5) or not isinstance(why, str) or not isinstance(moment, str) or not isinstance(wanted, bool):
        raise ValueError("not a rating")
    return {"rating": score, "why": why[:1000], "moment": moment[:100], "try": wanted}


def save(clip, answer, file=None):
    """Keep one clip's rating, leaving the others as they are."""
    file = file or RATINGS
    if clip not in {c["id"] for c in json.loads(LIST.read_text())}:
        raise ValueError(f"no clip called {clip}")
    answer = clean(answer)
    with _saving:
        kept = ratings(file) | {clip: answer}
        temp = file.with_suffix(".tmp")
        temp.write_text(json.dumps(dict(sorted(kept.items())), indent=2, ensure_ascii=False) + "\n")
        temp.replace(file)
