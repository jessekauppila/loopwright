"""Where the curved mirror goes: an off-axis parabolic trough at the outer end of a light pocket, the LED at its focus
facing it, sending a flat sheet of light toward the plate, tilted down a few degrees so each height band lands on its own
stretch of plate. 2D, heights stretched 4x for reading. Sketch, not the model.

    ~/.venvs/cad/bin/python hardware/frost-rig/mirror_sketch.py out/studies/mirror.png
"""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

F, ALPHA, V0, V1 = 18.0, np.radians(5.0), 3.6, 16.5     # focal length; sheet tilt; mirror segment, off-axis
EDGE, W, LED_Y = 45.0, 150.0, 0.0                       # window edge distance from the LED; plate width; LED height
X = 4.0                                                  # vertical stretch for the drawing
u_hat = np.array([np.cos(ALPHA), -np.sin(ALPHA)])        # beam: toward the plate, tilted down
v_hat = np.array([np.sin(ALPHA), np.cos(ALPHA)])
led = np.array([0.0, LED_Y])
def world(u, v): return led + np.outer(u, u_hat) + np.outer(v, v_hat)
v = np.linspace(V0, V1, 60); u = v ** 2 / (4 * F) - F
mir = world(u, v)
fig, ax = plt.subplots(figsize=(15, 5.2), facecolor="white")
def P(xy, **k): return ax.plot(xy[:, 0], xy[:, 1] * X, **k)
ax.fill_between([EDGE, EDGE + W], -6 * X, 0, color="#111")                       # plate
ax.fill_between([EDGE - 12, EDGE], -6 * X, 0, color="#e2d3b3")                   # flush strip
P(mir, color="#7a8899", lw=4, solid_capstyle="butt")
ax.add_patch(plt.Rectangle((-1.2, (LED_Y - 0.2) * X), 2.4, 2 * X, color="#ffd75e", ec="#333"))
for vv in np.linspace(V0 + 0.5, V1 - 0.5, 9):
    m = world(np.array([vv ** 2 / (4 * F) - F]), np.array([vv]))[0]
    t = m[1] / np.sin(ALPHA)                                                     # run until it reaches the plate
    hit = m + u_hat * t
    P(np.array([led, m]), color="#e8a33d", lw=0.7, alpha=0.6)
    P(np.array([m, hit]), color="#e8a33d", lw=1.1)
shield = world(np.array([0.5, 0.5]), np.array([-1.5, 2.6]))
P(shield, color="#333", lw=3)
ax.annotate("curved mirror (mirror film on a printed\nparabola), at the pocket's outer end", (mir[-1, 0], mir[-1, 1] * X), (-60, 80),
            fontsize=10, arrowprops=dict(arrowstyle="-", lw=.7))
ax.annotate("LED at the mirror's focus, facing the mirror;\na small shield stops its direct light", (0, LED_Y * X), (-60, 30),
            fontsize=10, arrowprops=dict(arrowstyle="-", lw=.7))
ax.annotate(f"one flat sheet, tilted down {np.degrees(ALPHA):.0f}°: every point on the plate\nsees the same angle and about the same brightness",
            (EDGE + 60, 9 * X), (EDGE + 40, 20 * X), fontsize=10, arrowprops=dict(arrowstyle="-", lw=.7))
ax.annotate("window edge", (EDGE, 0), (EDGE - 8, -14 * X), fontsize=10, arrowprops=dict(arrowstyle="-", lw=.7))
ax.set_xlim(-70, EDGE + W + 5); ax.set_ylim(-16 * X, 24 * X); ax.set_facecolor("#f4f6f8")
ax.set_yticks(np.arange(0, 25, 5) * X); ax.set_yticklabels(np.arange(0, 25, 5))
ax.set_xlabel("mm along the plate"); ax.set_ylabel("mm above the plate (drawn 4x taller)")
ax.set_title(f"focal length {F:.0f} mm; the sheet is {V1 - V0:.0f} mm tall and covers the plate from the window's edge", fontsize=11)
fig.savefig(sys.argv[1], dpi=100, bbox_inches="tight")
print("mirror spans", np.round(mir[[0, -1]], 1).tolist())
