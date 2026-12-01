"""Boil a public arm model (URDF) down to the few numbers the paper checks use.

    python ribbon/fetch_arms.py
    python ribbon/urdf_to_arm.py

Writes ribbon/arms/so101.json and so102.json: for each of the five joints its
position, axis and limits, the mass of the link it carries, and the servo
that drives it. The json files are kept in git so the checks run without the
downloads.
"""
import json
import pathlib
import xml.etree.ElementTree as ET

import numpy as np

from fetch_arms import urdf_path

OUT = pathlib.Path(__file__).resolve().parent / "arms"
RPM = 2 * np.pi / 60
KG_CM = 9.81 / 100

ARMS = {
    "so101": {
        "label": "SO-101",
        "source": "https://github.com/TheRobotStudio/SO-ARM100/blob/main/Simulation/SO101/so101_new_calib.urdf",
        # The model carries no servo figures. ST3215 at 12 V, maker's figures.
        "servo_speed": [45 * RPM] * 5,
        "servo_torque": [30 * KG_CM] * 5,
        "servo_note": "ST3215 at 12 V on every joint: 45 RPM no-load, 30 kg cm stall (Waveshare)",
        # Direction the gripper points along, and a direction square to it,
        # in the last joint's frame.
        "tool": [0, 0, -1], "tool_side": [1, 0, 0],
        "straight": [0.0, 0.0, -1.5708, 0.0, 0.0],
    },
    "so102": {
        "label": "SO-ARM102",
        "source": "https://github.com/roboninecom/SO-ARM102/blob/main/simulation/urdf/so_arm_102.urdf",
        "servo_speed": None, "servo_torque": None,  # taken from the model's own joint limits
        "servo_note": "from the model's joint limits: base and wrist flex 45 RPM, 30 kg cm; "
                      "shoulder and elbow 75 RPM, 50 kg cm; wrist roll 75 RPM, 17 kg cm",
        "tool": [1, 0, 0], "tool_side": [0, 0, 1],
        "straight": None,
    },
}
JOINTS = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll"]


def numbers(text):
    return [float(x) for x in text.split()]


def convert(name):
    spec = ARMS[name]
    root = ET.parse(urdf_path(name)).getroot()
    joints = {j.find("parent").get("link"): j for j in root.findall("joint") if j.get("type") == "revolute"}
    children = {j.find("child").get("link") for j in root.findall("joint")}
    link = next(l.get("name") for l in root.findall("link") if l.get("name") not in children)
    links = {l.get("name"): l for l in root.findall("link")}
    out = {k: spec[k] for k in ("label", "source", "servo_note", "tool", "tool_side")}
    out["joints"] = []
    for ours in JOINTS:  # walk the first five turning joints out from the base
        j = joints[link]
        link = j.find("child").get("link")
        origin, limit, inertial = j.find("origin"), j.find("limit"), links[link].find("inertial")
        out["joints"].append({
            "name": ours, "urdf_name": j.get("name"),
            "xyz": numbers(origin.get("xyz")), "rpy": numbers(origin.get("rpy", "0 0 0")),
            "axis": numbers(j.find("axis").get("xyz")),
            "limits": [float(limit.get("lower")), float(limit.get("upper"))],
            "link_mass": float(inertial.find("mass").get("value")),
            "link_com": numbers(inertial.find("origin").get("xyz")),
            "servo_speed": float(limit.get("velocity")), "servo_torque": float(limit.get("effort")),
        })
    for i, j in enumerate(out["joints"]):
        if spec["servo_speed"]:
            j["servo_speed"], j["servo_torque"] = spec["servo_speed"][i], spec["servo_torque"][i]
    out["straight"] = spec["straight"]
    OUT.mkdir(exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(out, indent=1))

    if out["straight"] is None:
        # Both models rest with the upper arm upright and the forearm level,
        # so a quarter turn of the elbow points the forearm and gripper up.
        import arm
        best = max((-np.pi / 2, np.pi / 2), key=lambda e: _tool_up(arm.load(name), e))
        out["straight"] = [0.0, 0.0, float(best), 0.0, 0.0]
        (OUT / f"{name}.json").write_text(json.dumps(out, indent=1))
    print(f"wrote {OUT / (name + '.json')}")


def _tool_up(model, elbow):
    q = np.zeros(5)
    q[2] = np.clip(elbow, *model.limits[2])
    pts = model.skeleton(q, 1.0)
    return pts[-1][2] - pts[-2][2]


if __name__ == "__main__":
    for name in ARMS:
        convert(name)
