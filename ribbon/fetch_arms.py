"""Download the public arm models (URDF and meshes) used by the paper checks.

    python ribbon/fetch_arms.py            both arms
    python ribbon/fetch_arms.py so102      one arm

The files go in data/<arm>/, which is not kept in git (about 15 MB an arm).
They are needed for the real arm shape in mounts.py --view, and to rebuild
ribbon/arms/*.json with urdf_to_arm.py. Without them the view draws the arm
as plain lines.
"""
import pathlib
import re
import sys
import urllib.request

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
ARMS = {
    "so101": ("https://raw.githubusercontent.com/TheRobotStudio/SO-ARM100/main/Simulation/SO101/",
              "so101_new_calib.urdf"),
    "so102": ("https://raw.githubusercontent.com/roboninecom/SO-ARM102/main/simulation/urdf/",
              "so_arm_102.urdf"),
}


def urdf_path(arm):
    return DATA / arm / ARMS[arm][1]


def fetch(arm):
    source, name = ARMS[arm]
    urdf = urdf_path(arm)
    urdf.parent.mkdir(parents=True, exist_ok=True)
    if not urdf.exists():
        urllib.request.urlretrieve(source + name, urdf)
    meshes = sorted(set(re.findall(r'filename="([^"]+)"', urdf.read_text())))
    for i, mesh in enumerate(meshes, 1):
        target = urdf.parent / mesh
        if target.exists() and target.stat().st_size > 0:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        print(f"{arm} {i}/{len(meshes)} {mesh}")
        urllib.request.urlretrieve(source + mesh, target)
    print(f"{arm} model is in {urdf.parent}")


if __name__ == "__main__":
    for arm in sys.argv[1:] or ARMS:
        fetch(arm)
