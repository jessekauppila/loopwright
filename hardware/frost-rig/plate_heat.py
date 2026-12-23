# ~/.venvs/cad/bin/python hardware/frost-rig/plate_heat.py hardware/frost-rig/out/studies/plate.png
"""Steady temperature of a cold plate: k t lap(T) = h (T - Troom) off the Peltiers, T fixed on each 40 mm Peltier.
Estimates, not measurements. h = 10 W/m2K lumps convection, radiation and frost latent heat (from the 8 W desk estimate)."""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl, json, sys
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
IN = 25.4e-3; TR = 20.0; H = 10.0
def solve(W, Hh, t, k, pels, dx=4e-3):
    nx, nz = int(round(W/dx)), int(round(Hh/dx)); n = nx*nz
    xs = (np.arange(nx)+.5)*dx - W/2; zs = (np.arange(nz)+.5)*dx - Hh/2
    X, Z = np.meshgrid(xs, zs); idx = np.arange(n).reshape(nz, nx)
    fix = np.full((nz, nx), np.nan)
    for (px, pz, Tc) in pels:
        fix[(abs(X-px) <= .02) & (abs(Z-pz) <= .02)] = Tc
    G = k*t; A = sp.lil_matrix((n, n)); b = np.zeros(n)
    for j in range(nz):
        for i in range(nx):
            p = idx[j, i]
            if not np.isnan(fix[j, i]): A[p, p] = 1; b[p] = fix[j, i]; continue
            d = H*dx*dx
            for jj, ii in ((j+1,i),(j-1,i),(j,i+1),(j,i-1)):
                if 0 <= jj < nz and 0 <= ii < nx: A[p, idx[jj, ii]] = -G; d += G
            A[p, p] = d; b[p] = H*dx*dx*TR
    T = sl.spsolve(A.tocsr(), b).reshape(nz, nx)
    free = np.isnan(fix); q = H*dx*dx*(TR - T).sum()
    return xs, zs, T, free, q
CASES = [
 ("6 x 6 in, one Peltier (desk)", 6, 6, .25, 167, [(0,0,-14)]),
 ("12 x 12 in, one Peltier", 12, 12, .25, 167, [(0,0,-14)]),
 ("12 x 12 in, four Peltiers", 12, 12, .25, 167, [(x,z,-14) for x in (-3,3) for z in (-3,3)]),
 ("18 x 12 in, two Peltiers (top and bottom)", 18, 12, .25, 167, [(0,-3,-14),(0,3,-14)]),
 ("18 x 12 in, four near the corners", 18, 12, .25, 167, [(x,z,-14) for x in (-6,6) for z in (-3,3)]),
 ("18 x 12 in, six (the big layout)", 18, 12, .25, 167, [(x,z,-14) for x in (-6,0,6) for z in (-3,3)]),
 ("18 x 6 in strip, cold left end, warm right", 18, 6, .25, 167, [(-7.5,0,-16),(7.5,0,-2)]),
 ("18 x 6 in strip, same, 1/8 in plate", 18, 6, .125, 167, [(-7.5,0,-16),(7.5,0,-2)]),
 ("12 x 12 in stainless 1/8 in, four Peltiers", 12, 12, .125, 16, [(x,z,-14) for x in (-3,3) for z in (-3,3)]),
]
out = []; fig, axs = plt.subplots(3, 3, figsize=(15, 11.5), facecolor="#101418")
for ax, (name, w, hh, t, k, pels) in zip(axs.flat, CASES):
    p2 = [(x*IN, z*IN, Tc) for x, z, Tc in pels]
    xs, zs, T, free, q = solve(w*IN, hh*IN, t*IN, k, p2)
    Tf = T[free]; Lspread = (k*t*IN/H)**.5
    row = dict(name=name, mean=round(float(Tf.mean()),1), lo=round(float(Tf.min()),1), hi=round(float(Tf.max()),1),
               watts=round(float(q),1), per=round(float(q)/len(pels),1), L_cm=round(Lspread*100))
    out.append(row); print(row)
    im = ax.imshow(T, origin="lower", extent=[-w/2, w/2, -hh/2, hh/2], cmap="RdYlBu_r", vmin=-16, vmax=4)
    cs = ax.contour(xs/IN, zs/IN, T, levels=range(-16, 6, 2), colors="k", linewidths=.4)
    ax.clabel(cs, fontsize=7, fmt="%d")
    for x, z, _ in pels: ax.add_patch(plt.Rectangle((x-.79, z-.79), 1.57, 1.57, fill=False, ec="w", lw=1))
    ax.set_title(f"{name}\n{row['lo']} to {row['hi']} °C, {row['watts']} W in all", color="w", fontsize=10)
    ax.set_xlim(-9.5, 9.5); ax.set_ylim(-6.5, 6.5); ax.tick_params(colors="#889"); ax.set_aspect("equal")
fig.colorbar(im, ax=axs, shrink=.6, label="plate °C").ax.tick_params(colors="#ccc")
fig.savefig(sys.argv[1], dpi=90, bbox_inches="tight", facecolor=fig.get_facecolor())
json.dump(out, open(sys.argv[1].replace(".png", ".json"), "w"), indent=1)
