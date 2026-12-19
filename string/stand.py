"""The bench two arms would need to try pair.py for real: board, the person's stand-in hands on slides, and a camera overhead.

    python string/stand.py          draws docs/string-stand.jpg and checks that the arms never touch any of it

Metres, with the middle of the cradle at zero and the arms' bases on the board. Rough blocks: nothing here is a finished design.
"""
import pathlib

import mujoco
import numpy as np

import pair

BOARD = -pair.HEIGHT                # the board's top
CAMERA = 0.45                       # lens above the cradle: saw 91% of the string on average, never under 84% (Dec 19, 2026)
WIDE, LONG = 0.50, 1.00             # the board
SLIDE = -0.045                      # underside of each hand's plate
LOOK = dict(contype=0, conaffinity=0, group=2)


def box(body, name, lo, hi, rgba):
    lo, hi = np.array(lo, float), np.array(hi, float)
    body.add_geom(name=name, type=mujoco.mjtGeom.mjGEOM_BOX, pos=(lo + hi) / 2, size=(hi - lo) / 2, rgba=rgba, mass=0.001, **LOOK)


def build():
    s = pair.scene()
    w, wood, metal = s.worldbody, [.72, .56, .38, 1], [.55, .57, .6, 1]
    box(w, "stand_board", (-WIDE / 2, -LONG / 2, BOARD - .018), (WIDE / 2, LONG / 2, BOARD), wood)
    for n, k in (("L", -1), ("R", 1)):
        x = lambda a, b: sorted((k * a, k * b))
        (a, b) = x(.071, .150)
        box(s.body(f"hand{n}"), f"stand_plate{n}", (a, -.056, SLIDE), (b, .056, SLIDE + .015), [.3, .6, .9, 1])
        (a, b) = x(.105, .205)
        box(w, f"stand_rail{n}", (a, -.010, SLIDE - .012), (b, .010, SLIDE), metal)
        (a, b) = x(.115, .195)
        box(w, f"stand_post{n}", (a, -.035, BOARD), (b, .035, SLIDE - .012), wood)
    box(w, "stand_mast", (.205, -.012, BOARD), (.229, .012, CAMERA + .03), metal)
    box(w, "stand_boom", (-.02, -.012, CAMERA + .03), (.229, .012, CAMERA + .054), metal)
    box(w, "stand_camera", (-.016, -.016, CAMERA), (.016, .016, CAMERA + .03), [.05, .05, .05, 1])
    s.worldbody.add_camera(name="overhead", pos=[0, 0, CAMERA - .001], fovy=50)
    return s.compile()


if __name__ == "__main__":
    from PIL import Image
    pair.build = lambda **_: build()
    g = pair.Pair()
    m, worst, pics = g.m, {}, []
    stand = [i for i in range(m.ngeom) if m.geom(i).name.startswith("stand_")]
    # the moving parts of both arms; the fixed jaw is part of the gripper's shell and would be cut off, so the shell is left out
    arms = [i for i in range(m.ngeom) if m.body(m.geom_bodyid[i]).name.startswith(("near_", "far_")) and m.geom_group[i] != 3
            and not m.body(m.geom_bodyid[i]).name.endswith("_base") and "follower" not in (m.mesh(m.geom_dataid[i]).name if m.geom_dataid[i] >= 0 else "")]
    look = mujoco.MjvOption()
    look.geomgroup[3] = 0
    ren = mujoco.Renderer(m, 600, 800)

    def check(when):
        for a in arms:
            for b in stand:
                d = mujoco.mj_geomDistance(m, g.d, a, b, .2, None) * 1000
                key = m.geom(b).name
                if d < worst.get(key, (1e9,))[0]:
                    worst[key] = (round(d, 1), when, m.body(m.geom_bodyid[a]).name)

    def shot():
        c = mujoco.MjvCamera()
        c.lookat[:], c.distance, c.azimuth, c.elevation = (0, 0, .03), 1.35, 150, -22
        for view in (c, "overhead"):
            ren.update_scene(g.d, view, look)
            pics.append(ren.render().copy())

    run = g.run
    def watched(seconds, to=None):
        a = g.at.copy()
        parts = max(1, round(seconds / 0.1)) if to is not None else 1
        if parts == 1:
            run(seconds, to)
            check(g.d.time.__round__(2))
            return
        for k in range(parts):
            run(seconds / parts, a + (np.array(to, float) - a) * pair.ease((k + 1) / parts))
            check(g.d.time.__round__(2))
    g.run = watched
    g.run(0.6)
    for name, seconds, *to in g.move[1:]:
        g.run(seconds, to)
        if name in ("pinch", "under"):
            shot()
    for part, (mm, when, arm) in sorted(worst.items(), key=lambda x: x[1][0]):
        print(f"{part}: nearest {mm} mm, to {arm}, at {when} s")
    rows = [np.hstack(pics[i::2]) for i in (0, 1)]
    Image.fromarray(np.vstack(rows)[::2, ::2]).save(pathlib.Path(__file__).resolve().parent.parent / "docs/string-stand.jpg", quality=90)
