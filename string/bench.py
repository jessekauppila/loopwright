"""An SO-101, two wall pegs and a closed loop of string, in MuJoCo.

The wall pegs stand in for a person's hand. Metres, kilograms, newtons. The arm faces +x; the pegs point back at it.

What is guessed: friction, the string's weight and stretch, every tool's weight. The string is heavier than real cord
(20 g a metre, against 1 to 3) because the solver goes soft on light string: at 5 g a metre it stretched by half.
Left out: string touching string, string touching the arm's own plastic, the cable, backlash, flex, heat.
"""
import os
import pathlib
import xml.etree.ElementTree as ET

import mujoco
import numpy as np

SO101 = pathlib.Path(os.environ.get("SO_ARM100", "~/GitHub/SO-ARM100")).expanduser() / "Simulation/SO101/so101_new_calib.xml"
STEP = 0.0005               # longer steps let the string stretch and slip through pegs
LOOP = 0.38                 # string length all the way round
SEGMENTS = 48
STRING_R, STRING_KG_M = 0.001, 0.02
PEG_R = 0.004
WALL_X = (0.28, 0.33)       # tips and roots of the wall pegs
STRING_X = 0.30             # where along them the loop hangs
WALL_Z, WALL_HALF = 0.33, 0.020
WALL_LIP = 0.002            # how far the ball on a peg's tip stands proud
STALL = 3.35                # N m, the servo limit in the public model
JOINTS = ("shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper")
TOOLS = ("jaws", "fork", "retract", "pusher", "spread", "sleeves")
FORK_HALF = 0.040           # half the gap between a fork's pegs: 80 mm apart passes the wall's pegs with about 1 cm each side
PEG_LENGTH = 0.050          # longer than the two sets of pegs overlap, or the crossbar hits the wall's
STROKE = PEG_LENGTH + 0.007  # how far the pegs or the plate slide: the pegs' round tips have to end up behind the plate
SPREAD_MIN, SPREAD_RATE = 0.005, 0.0217     # spreading pegs: half their gap when shut, and how much it grows per radian of the gripper servo
STRETCH = {"stiff": 0.99, "stretchy": 0.9}


def build(tool="fork", mu=0.3, stretch="stiff", wall_shift=(0.0, 0.0), lip=0.0):
    """wall_shift: how far (y, z) the wall really is from where the arm thinks it is. lip: on the tool's pegs."""
    if tool not in TOOLS:
        raise ValueError(f"tool must be one of {TOOLS}, not {tool!r}")
    if tool in ("retract", "pusher", "sleeves") and lip:
        raise ValueError("these pegs cannot have a lip: the plate has to slide past their tips")
    root = ET.parse(SO101).getroot()
    root.find("compiler").set("meshdir", str(SO101.parent / "assets"))
    ET.SubElement(root, "option", timestep=str(STEP), integrator="implicitfast", cone="elliptic", impratio="10")
    ET.SubElement(root, "size", memory="64M")
    for g in root.iter("geom"):                     # the arm's own plastic touches nothing
        if g.get("mesh"):
            g.set("contype", "0"); g.set("conaffinity", "0")
    soft = dict(friction=f"{mu}", solref=f"{2 * STEP} 1", solimp=".99 .99 .001")

    def peg(body, name, a, b, r=PEG_R, ball=0.0, rgba=".95 .4 .1 1", mass="0.002"):
        kw = dict(contype="2", conaffinity="1", rgba=rgba, mass=mass, **soft)
        ET.SubElement(body, "geom", name=name, type="capsule", size=f"{r}", fromto=" ".join(f"{v:.5f}" for v in (*a, *b)), **kw)
        if ball:
            ET.SubElement(body, "geom", name=name + "_lip", type="sphere", size=f"{r + ball}", pos=" ".join(f"{v:.5f}" for v in b), **kw)

    body = {b.get("name"): b for b in root.iter("body")}
    grip, jaw = body["gripper"], body["moving_jaw_so101_v1"]
    if tool == "jaws":                              # a peg on each jaw's tip, drawn back along the finger so the string cannot fall off behind
        peg(grip, "tool0", (-0.016, 0, -0.060), (-0.0109, 0, -0.125), ball=lip)
        peg(jaw, "tool1", (0.0, -0.055, 0.0189), (-0.0085, -0.103, 0.0189), ball=lip)
    elif tool in ("spread", "sleeves"):             # both pegs stay level and slide apart on a rail; the gripper servo drives them through a rack
        for b in (grip, jaw):
            for g in [g for g in b.findall("geom") if "jaw" in (g.get("mesh") or "")]:
                b.remove(g)
        grey, root_z, eq = ".45 .5 .6 1", -0.078, root.find("equality")
        eq = ET.SubElement(root, "equality") if eq is None else eq
        ET.SubElement(grip, "geom", type="box", size=".052 .009 .012", pos="0 0 -.062", contype="0", conaffinity="0", mass="0.045", rgba=grey)
        for i, s in enumerate((-1, 1)):
            b = ET.SubElement(grip, "body", name=f"carriage{i}", pos=f"{s * SPREAD_MIN} 0 0")
            ET.SubElement(b, "joint", name=f"carriage{i}", type="slide", axis=f"{s} 0 0", damping="1", armature="0.01")
            ET.SubElement(eq, "joint", joint1=f"carriage{i}", joint2="gripper", polycoef=f"0 {SPREAD_RATE} 0 0 0", solref=f"{4 * STEP} 1")
            peg(b, f"tool{i}", (0, 0, root_z), (0, 0, root_z - PEG_LENGTH), ball=lip, mass="0.012")
            if tool == "sleeves":                   # a small motor on each carriage pushes a collar along its peg
                ET.SubElement(b, "geom", type="box", size=".006 .011 .012", pos=f"{s * .008} .02 -.062", contype="0", conaffinity="0", mass="0.014", rgba=".2 .2 .2 1")
                c = ET.SubElement(b, "body", name=f"collar{i}")
                ET.SubElement(c, "joint", name=f"slide{i}", type="slide", axis="0 0 -1", range=f"0 {STROKE}", damping="2", armature="0.01")
                ET.SubElement(root.find("actuator"), "position", name=f"slide{i}", joint=f"slide{i}", kp="800", kv="15", ctrlrange=f"0 {STROKE}", forcerange="-10 10")
                peg(c, f"bar{i}", (0, -.006, root_z + .008), (0, .006, root_z + .008), r=0.008, rgba=".2 .7 .4 1", mass="0.004")
    else:                                           # hardware/string-fork in the second ribbon holder, which takes the moving jaw's place
        for g in [g for g in jaw.findall("geom") if g.get("mesh")]:
            jaw.remove(g)
        grey = ".45 .5 .6 1"
        ET.SubElement(jaw, "geom", type="box", size=".009 .026 .010", pos="-0.001 -0.043 0.0189", contype="0", conaffinity="0", mass="0.027", rgba=grey)
        x, z, bar, thick, half = -0.001, 0.0189, -0.079, 0.008, FORK_HALF
        holder = plate = jaw
        if tool in ("retract", "pusher"):           # one of the two slides: the pegs back through the plate, or the plate forward along the pegs
            moving = ET.SubElement(jaw, "body", name="slider")
            holder, plate, way = (moving, jaw, "0 1 0") if tool == "retract" else (jaw, moving, "0 -1 0")
            ET.SubElement(moving, "joint", name="slide", type="slide", axis=way, range=f"0 {STROKE}", damping="2", armature="0.01")
            ET.SubElement(root.find("actuator"), "position", name="slide", joint="slide", kp="800", kv="15", ctrlrange=f"0 {STROKE}", forcerange="-20 20")
            ET.SubElement(jaw, "geom", type="box", size=".010 .012 .010", pos="-0.001 -0.030 0.040", contype="0", conaffinity="0", mass="0.020", rgba=grey)
        peg(plate, "bar", (x - half, bar, z), (x + half, bar, z), r=thick, rgba=grey, mass="0.010")
        for i, s in enumerate((-1, 1)):
            peg(holder, f"tool{i}", (x + s * half, bar, z), (x + s * half, bar - thick - PEG_LENGTH, z), ball=lip)

    world, (dy, dz) = root.find("worldbody"), wall_shift
    ET.SubElement(world, "geom", name="floor", type="plane", size="1 1 .1", contype="2", conaffinity="1", rgba=".2 .2 .2 1", **soft)
    ET.SubElement(world, "geom", name="board", type="box", size=".006 .08 .05", pos=f"{WALL_X[1] + .006} {dy} {WALL_Z + dz}", contype="0", conaffinity="0", rgba=".5 .4 .3 1")
    ET.SubElement(world, "geom", name="backstop", type="plane", size="1 1 .1", pos=f"{WALL_X[1]} 0 0", zaxis="-1 0 0",   # string passes through boxes, not planes
                  contype="2", conaffinity="1", rgba="0 0 0 0", **soft)
    for i, s in enumerate((-1, 1)):
        y, h = s * WALL_HALF + dy, WALL_Z + dz
        peg(world, f"wall{i}", (WALL_X[1], y, h), (WALL_X[0], y, h), ball=WALL_LIP, rgba=".3 .6 .9 1")

    half = WALL_HALF + PEG_R + STRING_R + 0.001
    top, drop = WALL_Z + dz + PEG_R + STRING_R + 0.0005, LOOP / 2 - 2 * half
    ring = np.array([[-half, 0], [half, 0], [half, -drop], [-half, -drop], [-half, 0]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))]
    u = np.linspace(0, s[-1], SEGMENTS, endpoint=False)
    pts = np.c_[np.full(SEGMENTS, STRING_X), np.interp(u, s, ring[:, 0]) + dy, np.interp(u, s, ring[:, 1]) + top]
    flex = ET.SubElement(world, "flexcomp", name="string", type="direct", dim="1", radius=str(STRING_R), mass=str(STRING_KG_M * LOOP), rgba="1 1 .3 1",
                         point=" ".join(f"{v:.6f}" for v in pts.ravel()), element=" ".join(f"{i} {(i + 1) % SEGMENTS}" for i in range(SEGMENTS)))
    ET.SubElement(flex, "contact", selfcollide="none", contype="1", conaffinity="2", condim="3", **soft)
    d = STRETCH[stretch]
    ET.SubElement(flex, "edge", equality="true", solref=f"{2 * STEP} 1", solimp=f"{d} {d} .001")
    return mujoco.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))


def tension(d):
    """The string's tension: the middle value over all its segments."""
    f = d.efc_force[d.efc_type == mujoco.mjtConstraint.mjCNSTR_EQUALITY]
    return float(np.median(np.abs(f))) if len(f) else 0.0


def string_length(d):
    x = d.flexvert_xpos
    return float(np.linalg.norm(np.roll(x, -1, 0) - x, axis=1).sum())


def touching(m, d):
    """Which pegs the string is on: 'wall0', 'wall1', 'tool0', 'tool1'."""
    on = set()
    for c in d.contact[:d.ncon]:
        g = max(c.geom)
        if g >= 0:
            on.add(m.geom(g).name.removesuffix("_lip"))
    return on & {"wall0", "wall1", "tool0", "tool1"}
