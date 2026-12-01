"""Download the public SO-101 model (URDF and meshes) for the 3D view.

    python ribbon/fetch_so101.py

The files go in data/so101/, which is not kept in git (about 15 MB). Source:
https://github.com/TheRobotStudio/SO-ARM100/tree/main/Simulation/SO101
Without them, mounts.py --view draws the arm as plain lines.
"""
import pathlib
import re
import urllib.request

SOURCE = "https://raw.githubusercontent.com/TheRobotStudio/SO-ARM100/main/Simulation/SO101/"
HERE = pathlib.Path(__file__).resolve().parent.parent / "data" / "so101"
URDF = HERE / "so101_new_calib.urdf"


def main():
    (HERE / "assets").mkdir(parents=True, exist_ok=True)
    if not URDF.exists():
        urllib.request.urlretrieve(SOURCE + URDF.name, URDF)
    meshes = sorted(set(re.findall(r'filename="([^"]+)"', URDF.read_text())))
    for i, name in enumerate(meshes, 1):
        target = HERE / name
        if target.exists() and target.stat().st_size > 0:
            continue
        print(f"{i}/{len(meshes)} {name}")
        urllib.request.urlretrieve(SOURCE + name, target)
    print(f"SO-101 model is in {HERE}")


if __name__ == "__main__":
    main()
