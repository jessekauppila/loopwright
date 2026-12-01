"""How much torque each joint needs to follow a motion, and how fast the
servos could really drive it.

MuJoCo works out the torques from a rigid model of the arm: the joint
positions and link masses of the public SO-101 model, plus a stick.

What this leaves out, so the answers are still on the optimistic side:
- the servo's own motor and gears, which also have to be spun up;
- friction, backlash and the bend of the stick;
- the ribbon's pull.
Link shapes are rough (each link is treated as a small lump at its centre of
mass), and the gripper's mass stands in for whatever socket replaces it.
"""
import mujoco
import numpy as np

from arm import _FRAMES, _MASSES, JOINTS, SERVO_SPEED

# ST3215 at 12 V: 30 kg cm stall torque (maker's figure).
STALL_TORQUE = 30 * 9.81 / 100
_SHOULDER_LINK = (0.100, (-0.0307604, 0.0, -0.0252713))


def build(stick, stick_mass=0.02):
    """A MuJoCo model of the arm with a stick in place of the gripper's load."""
    lumps = [_SHOULDER_LINK] + [(m, com) for _, m, com in _MASSES]
    out = ['<mujoco><option gravity="0 0 -9.81"/><worldbody>']
    for name, frame, (mass, com) in zip(JOINTS, _FRAMES, lumps):
        quat = np.zeros(4)
        mujoco.mju_mat2Quat(quat, frame[:3, :3].flatten())
        r = 0.03  # spread of the lump, metres
        out.append(f'<body name="{name}" pos="{" ".join(map(str, frame[:3, 3]))}" quat="{" ".join(map(str, quat))}">'
                   f'<joint name="{name}" type="hinge" axis="0 0 1"/>'
                   f'<inertial pos="{" ".join(map(str, com))}" mass="{mass}" diaginertia="{mass * r * r} {mass * r * r} {mass * r * r}"/>')
    # The stick is a body of its own: a body given an explicit mass ignores its shapes.
    out.append(f'<body name="stick"><geom type="capsule" fromto="0 0 0 0 0 {-stick}" size="0.002" mass="{stick_mass}"/></body>')
    out.append("</body>" * len(JOINTS) + "</worldbody></mujoco>")
    model = mujoco.MjModel.from_xml_string("".join(out))
    return model, mujoco.MjData(model)


def torques(angles, speeds, accels, stick, stick_mass=0.02):
    """Torque (N m) at each joint for each row of angles, speeds and accelerations."""
    model, data = build(stick, stick_mass)
    out = np.empty_like(angles)
    for i in range(len(angles)):
        data.qpos[:], data.qvel[:], data.qacc[:] = angles[i], speeds[i], accels[i]
        mujoco.mj_inverse(model, data)
        out[i] = data.qfrc_inverse
    return out


def along_loop(angles, loop, samples=720):
    """Joint angles, and their first and second rates of change per metre of
    tip travel, at evenly spaced points round a closed loop."""
    seg = np.linalg.norm(np.diff(loop, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    step = s[-1] / samples
    even = np.arange(samples) * step
    q = np.stack([np.interp(even, s, angles[:, j]) for j in range(angles.shape[1])], axis=1)
    for _ in range(3):  # light smoothing, so sampling noise is not read as acceleration
        q = (np.roll(q, 1, axis=0) + 2 * q + np.roll(q, -1, axis=0)) / 4
    dq = (np.roll(q, -1, axis=0) - np.roll(q, 1, axis=0)) / (2 * step)
    ddq = (np.roll(q, -1, axis=0) - 2 * q + np.roll(q, 1, axis=0)) / step**2
    return q, dq, ddq


def servo_headroom(angles, loop, tip_speed, stick, stick_mass=0.02):
    """Largest share of a servo's available torque that any joint needs.

    A servo's torque falls in a straight line from stall torque at rest to
    nothing at its no-load speed. A result above 1 means the motion asks for
    more than that. Returns (share, joint name, peak torque of that joint).
    """
    q, dq, ddq = along_loop(angles, loop)
    speed, accel = dq * tip_speed, ddq * tip_speed**2
    need = np.abs(torques(q, speed, accel, stick, stick_mass))
    have = STALL_TORQUE * np.clip(1 - np.abs(speed) / SERVO_SPEED, 1e-6, None)
    share = need / have
    j = int(share.max(axis=0).argmax())
    return float(share.max()), JOINTS[j], float(need[:, j].max())


def drivable_speed(angles, loop, stick, stick_mass=0.02):
    """Fastest steady tip speed the servos' torque allows.

    Returns (speed, the joint that runs out first).
    """
    lo, hi = 0.0, 30.0
    share, joint, _ = servo_headroom(angles, loop, 1e-3, stick, stick_mass)
    if share > 1:
        return 0.0, joint  # cannot even hold the pose
    for _ in range(40):
        mid = (lo + hi) / 2
        share, j, _ = servo_headroom(angles, loop, mid, stick, stick_mass)
        if share > 1:
            hi, joint = mid, j
        else:
            lo = mid
    return lo, joint
