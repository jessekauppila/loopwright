"""Three rough layouts for a stick spinner at the SO-101's wrist, in plain blocks. Stage 2 of
designing-bolt-on-parts: where things sit and what they hit, nothing finished.

    ~/.venvs/cad/bin/python layouts.py            writes ref/*.stl (gitignored) and prints the numbers

Jaw frame (the first and second holders' frame), millimetres: the gripper servo's (servo 6's) axis is z
through the origin, the tool points along -y, the wrist is at +y. The wrist roll's axis is the line
x = -20.2, z = -0.1, along y. Every stock shape comes from the official SO-101 files in data/so101/.

  A  yoke:     the spare servo (servo 7) in a cage on servo 6's horn, spin axis along the forearm at jaw 45.
               Servo 6 tilts the spin axis. Uses the spare servo.
  B  plate:    gripper body and servo 6 off; a plate on the wrist roll's horn holds the spinner, spin axis
               across the forearm. Lighter; the spinner could be servo 6 itself.
  C  hub:      nothing off but the jaw. Servo 6 runs in velocity mode and a hub on its horn holds the stick,
               spin axis across the forearm (servo 6's own axis). No new servo, no new cable.
"""
import math
import pathlib
import sys

import cadquery as cq
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data/so101"
sys.path.insert(0, str(pathlib.Path.home() / ".claude/skills/designing-bolt-on-parts/scripts"))
from print_check import read, write  # noqa: E402

CONE = 45.0          # [deg] the stick's angle from the spin axis. Swappable hubs: 20, 30, 45
STICK_D = 6.0        # [mm] carbon tube
STICK = 600.0        # [mm]
NEAR = 200.0         # [mm] how much of the swept stick is checked against the wrist (the rest is pose-dependent)
HUB = 8.0            # [mm] hub's stand-off beyond the horn face, to where the stick's axis meets the spin axis
HUB_R = 11.0         # [mm] hub disc; the counterweight boss stays inside this radius
WALL = 2.5           # [mm] cage wall
BACK = 19.0          # [mm] A: the spinner's back from servo 6's axis (servo 6's case reaches 16.1 near it)
MOUNT_Y = 14.0       # [mm] B: the stock body is kept above this, so the mount on the roll's horn is the stock one
INLINE = 45.0        # [deg] A: jaw angle at which the spin axis lies along the forearm, as for the first holder

# The STS3215 in its own model file (measured from sts3215_03a_v1.stl, millimetres): case 45.4 x 24.8, shaft on
# the line x = 12.5, y = 0, output (horn, radius 10) on the -z face at z = -17.7, idler boss to z = +20.2.
SHAFT_X, HORN_Z, BOSS_Z = 12.5, -17.7, 20.2
SCREW_HEAD = 3.5     # [mm] the horn's centre screw stands about 0.6 mm proud of the horn (the first hub touched it)
CASE = ((-22.7, 22.7), (-12.4, 12.4), (-15.6, 18.6))
PIVOT = np.array([20.2, 18.8, -23.4])   # servo 6's axis in the roll frame, from the URDF "gripper" joint


def rpy(r, p, y):
    cx, sx, cy, sy, cz, sz = math.cos(r), math.sin(r), math.cos(p), math.sin(p), math.cos(y), math.sin(y)
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return rz @ ry @ rx


def hom(R, t):
    T = np.eye(4)
    T[:3, :3], T[:3, 3] = R, t
    return T


RX90 = rpy(-math.pi / 2, 0, 0)
ROLL_TO_JAW = hom(np.eye(3), (0, 0, -18.9)) @ hom(RX90, (0, 0, 0)) @ hom(np.eye(3), -PIVOT)   # holder.scad's to_jaw_frame(0)
# URDF, metres to millimetres: wrist_link -> gripper_link (roll frame) at roll 0
WRIST_TO_ROLL = np.linalg.inv(hom(rpy(1.5708, 0.0486795, 3.14159), np.array([0, -0.0611, 0.0181]) * 1000))


def place(corners, T):
    v = corners.reshape(-1, 3)
    return (v @ T[:3, :3].T + T[:3, 3]).reshape(corners.shape)


def mesh(name, T, scale=1000.0):
    return place(read(DATA / "assets" / name) * scale, T)


def references():
    """Everything that does not move with the part, in the jaw frame at jaw 0 and roll 0."""
    vis = lambda xyz, r: hom(rpy(*r), np.array(xyz) * 1000)
    j_from_w = ROLL_TO_JAW @ WRIST_TO_ROLL
    out = {
        "servo6": mesh("sts3215_03a_v1.stl", ROLL_TO_JAW @ vis((0.0077, 0.0001, -0.0234), (-1.5708, 0, 0))),
        "body": mesh("wrist_roll_follower_so101_v1.stl", ROLL_TO_JAW @ vis((0, -0.000218, 0.00095), (-3.14159, 0, 0))),
        "servo5": mesh("sts3215_03a_no_horn_v1.stl", j_from_w @ vis((0, -0.0424, 0.0306), (1.5708, 1.5708, 0))),
        "wrist": mesh("wrist_roll_pitch_so101_v2.stl", j_from_w @ vis((0, -0.028, 0.0181), (-1.5708, -1.5708, 0))),
    }
    jaw = read(DATA / "print/Moving_Jaw_SO101.stl")   # print file is already in the jaw frame (as v2 uses it)
    return out, jaw


def box(x, y, z):
    return cq.Workplane("XY").box(x[1] - x[0], y[1] - y[0], z[1] - z[0], centered=False).translate((x[0], y[0], z[0]))


def spinner_parts(length=STICK):
    """In the spinner servo's own frame: the cage, the hub with the stick's root and a counterweight, and the swept stick."""
    cage = box((CASE[0][0] - WALL, CASE[0][1] + WALL), (CASE[1][0] - WALL, CASE[1][1] + WALL), (CASE[2][0], CASE[2][1] + WALL))
    cage = cage.cut(box(CASE[0], CASE[1], (CASE[2][0] - 1, CASE[2][1])))
    apex = HORN_Z - HUB
    hub = cq.Workplane("XY").circle(HUB_R).extrude(-HUB).translate((SHAFT_X, 0, HORN_Z))
    hub = hub.cut(cq.Workplane("XY").circle(SCREW_HEAD).extrude(-2.0).translate((SHAFT_X, 0, HORN_Z + .01)))   # horn screw's head
    # the stick leaves the apex at CONE from the -z spin axis: drawn at phase 0, plus the whole cone it sweeps
    c, s = math.cos(math.radians(CONE)), math.sin(math.radians(CONE))
    r = STICK_D / 2
    prof = [(0, 0), (r / c, 0), (r / c + NEAR * s, -NEAR * c), (max(0.01, NEAR * s - r / c), -NEAR * c)]
    swept = (cq.Workplane("XZ").polyline(prof).close().revolve(360, (0, 0, 0), (0, 1, 0))
             .translate((SHAFT_X, 0, apex)))
    stick = (cq.Workplane("XY").circle(r).extrude(-length)
             .rotate((0, 0, 0), (0, 1, 0), -CONE).translate((SHAFT_X, 0, apex)))
    return cage, hub, swept, stick


def solid_mesh(shape, path):
    cq.exporters.export(shape, str(path), tolerance=.05, angularTolerance=.2)
    return read(path)


def corners_of(shape, T, tmp):
    return place(solid_mesh(shape, tmp), T)


def axis_frame(origin, x_to, z_to):
    """4x4 taking the servo's own x and z axes to x_to and z_to (unit vectors), its origin to origin."""
    x, z = np.array(x_to, float), np.array(z_to, float)
    y = np.cross(z, x)
    return hom(np.column_stack([x, y, z]), origin)


def layout_a():
    """Spinner's long side along servo 6's axis (z), its shaft pointing out along the forearm at jaw INLINE."""
    phi = math.radians(-90 - INLINE)                     # in-line direction in the part's own frame (v1's stick_polar)
    d = np.array([math.cos(phi), math.sin(phi), 0])
    back = BACK + BOSS_Z                                  # own z = +20.2 is the back; output is own -z
    # the case is centred on servo 6's mid-plane (z -22.7..22.7), so the shaft sits 12.5 mm to +z of it
    return axis_frame(origin=d * back, x_to=(0, 0, 1), z_to=-d), d


def layout_b():
    """Plate on the roll's horn at y = 23.4; spinner hangs below it on the roll axis, shaft across the forearm (+z)."""
    roll = np.array([-20.2, 0, -0.1])
    top = MOUNT_Y                                         # the spinner's cage hangs from the stock mount's underside
    # own x along -y (long side hanging), own z along -z so the output (own -z) points +z
    T = axis_frame(origin=roll + np.array([0, top - 22.7 - WALL, 0]), x_to=(0, -1, 0), z_to=(0, 0, -1))
    # the stock gripper body's own wrist mount, untouched: its top 10 mm, from the official STEP file (v2 body.py's frame)
    step = cq.importers.importStep(str(DATA / "step/Wrist_Roll_Follower_SO101.step"))
    mount = step.rotate((0, 0, 0), (1, 0, 0), 90).translate((-20.2, 24.35, 0.118)).intersect(box((-60, 20), (MOUNT_Y, 40), (-40, 40)))
    plate = mount.union(box((-20.2 - 14, -20.2 + 14), (top - 1, MOUNT_Y + .5), (-14, 14)))
    return T, plate, roll


def layout_c():
    """Servo 6 is the spinner. Its horn is on the +z side at z = 15.4..17.5 (measured): hub there, spin axis +z."""
    # servo's own frame -> jaw frame for servo 6 itself: own z -> -z, own x 12.5 -> 0
    return axis_frame(origin=(-SHAFT_X, 0, -0.2), x_to=(1, 0, 0), z_to=(0, 0, -1))


def save(path, corners):
    write(path, corners)
    return path


if __name__ == "__main__":
    ref = HERE / "ref"
    ref.mkdir(exist_ok=True)
    stock, jaw = references()
    for k, v in stock.items():
        save(ref / f"{k}.stl", v)
    save(ref / "stock_jaw.stl", jaw)
    tmp = ref / "_tmp.stl"
    cage, hub, swept, stick = spinner_parts()
    servo_own = read(DATA / "assets/sts3215_03a_v1.stl") * 1000
    short = spinner_parts(150.0)[3]                       # a shorter stick, for the pictures only

    # A: moves with servo 6 (about z): ears of the stock jaw, two arms out to the cage, cage, spinner, hub, swept stick
    TA, d = layout_a()
    ears = cq.importers.importStep(str(DATA / "step/Moving_Jaw_SO101.step")).intersect(box((-50, 50), (-11, 50), (-50, 50)))
    reach = BACK + BOSS_Z + WALL
    arm = lambda z0, z1: (cq.Workplane("XY").rect(reach, 20, centered=(False, True)).extrude(z1 - z0)
                          .translate((0, 0, z0)).rotate((0, 0, 0), (0, 0, 1), math.degrees(math.atan2(d[1], d[0]))))
    yoke = ears.union(arm(18.6, 24)).union(arm(-24, -18.6))
    save(ref / "A_yoke.stl", np.concatenate([solid_mesh(yoke, tmp), corners_of(cage, TA, tmp)]))
    save(ref / "A_spinner.stl", place(servo_own, TA))
    save(ref / "A_hub.stl", corners_of(hub, TA, tmp))
    save(ref / "A_swept.stl", corners_of(swept, TA, tmp))
    save(ref / "A_stick.stl", corners_of(stick, TA, tmp))
    save(ref / "A_short.stl", corners_of(short, TA, tmp))

    # B: moves with the wrist roll (about the roll axis): plate, cage, spinner, hub, swept stick
    TB, plate, roll = layout_b()
    save(ref / "B_mount.stl", np.concatenate([solid_mesh(plate, tmp), corners_of(cage, TB, tmp)]))
    save(ref / "B_spinner.stl", place(servo_own, TB))
    save(ref / "B_hub.stl", corners_of(hub, TB, tmp))
    save(ref / "B_swept.stl", corners_of(swept, TB, tmp))
    save(ref / "B_stick.stl", corners_of(stick, TB, tmp))
    save(ref / "B_short.stl", corners_of(short, TB, tmp))

    # C: servo 6 itself spins: hub on its horn and the swept stick
    TC = layout_c()
    save(ref / "C_hub.stl", corners_of(hub, TC, tmp))
    save(ref / "C_swept.stl", corners_of(swept, TC, tmp))
    save(ref / "C_stick.stl", corners_of(stick, TC, tmp))
    save(ref / "C_short.stl", corners_of(short, TC, tmp))
    tmp.unlink()

    for name, T in (("A", TA), ("B", TB), ("C", TC)):
        out = T[:3, :3] @ np.array([0, 0, -1.0])
        tip = T[:3, :3] @ np.array([SHAFT_X, 0, HORN_Z - HUB]) + T[:3, 3]
        print(f"{name}: spin axis {out.round(3).tolist()}, stick's root (cone apex) at {tip.round(1).tolist()} mm")
    print("A: in-line direction in the part's frame", d.round(3).tolist())
