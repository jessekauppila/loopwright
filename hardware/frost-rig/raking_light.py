# ~/.venvs/cad/bin/python hardware/frost-rig/raking_light.py hardware/frost-rig/out/studies/light.png
"""How raking light fades across the plate. 2D: an LED bar (a line along the plate's edge) at distance s outside the
window's edge, emitting from heights y0..y1 above the plate, through a slit a0..a1 at the window's edge.
What is lit: a 1.5 mm tall frost face turned toward the light. Line source, so 1/r; Lambertian LED. Estimates."""
import numpy as np, sys, json
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
def profile(W, s, y0, y1, a0, a1, yt=1.5):
    xs = np.linspace(2, W, 300); E = np.zeros_like(xs)
    for ye in np.linspace(y0, y1, 200):
        dx = xs + s; dy = yt - ye; r = np.hypot(dx, dy)
        h = ye + (yt - ye) * s / dx                     # height where the ray crosses the slit
        ok = (h >= a0) & (h <= a1)
        E += ok * (dx / r) * (dx / r) / r
    return xs, E
W1, W2 = 140, 430
C = [("now: LED 22 mm out, slit 7-10 mm up", dict(s=22, y0=5, y1=16, a0=7, a1=10), "#e8a33d", "-"),
     ("slit lowered to 1-4 mm", dict(s=22, y0=0, y1=8, a0=1, a1=4), "#e8a33d", "--"),
     ("light 200 mm out, through a side window", dict(s=200, y0=0, y1=8, a0=1, a1=4), "#6fc3df", "-"),
     ("light 400 mm out", dict(s=400, y0=0, y1=8, a0=1, a1=4), "#6fc3df", "--")]
fig, axs = plt.subplots(1, 2, figsize=(14, 5), facecolor="#101418"); res = {}
for ax, W in zip(axs, (W1, W2)):
    for name, kw, c, ls in C:
        xs, E = profile(W, **kw); st = np.log2(E / E.max())
        ax.plot(xs, st, color=c, ls=ls, lw=2, label=name); res[f"{W}:{name}"] = round(float(st[-1]), 1)
    xs, E1 = profile(W, **C[1][1]); xs2, E2 = profile(W, **C[1][1]); both = E1 + E2[::-1]
    st = np.log2(both / both.max()); ax.plot(xs, st, color="#c9a0ff", lw=2, label="lowered slit, both opposite sides on")
    res[f"{W}:both"] = round(float(st.min()), 1)
    ax.axhline(0, color="#9be39b", lw=2, label="collimated sheet (lens or curved mirror): flat")
    ax.set_ylim(-7, .5); ax.set_xlim(0, W); ax.grid(color="#334", lw=.5)
    ax.set_title(f"plate {W / 25.4:.1f} in across the light", color="w"); ax.set_xlabel("mm from the lit edge", color="#ccc")
    ax.set_ylabel("brightness, stops below the brightest", color="#ccc"); ax.tick_params(colors="#99a")
    ax.set_facecolor("#161b20")
axs[0].legend(fontsize=8.5, facecolor="#161b20", labelcolor="#ddd", loc="lower left")
fig.savefig(sys.argv[1], dpi=90, bbox_inches="tight", facecolor=fig.get_facecolor()); print(json.dumps(res, indent=1))
