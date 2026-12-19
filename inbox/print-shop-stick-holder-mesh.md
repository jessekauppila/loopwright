# From print-shop: mesh flaws in `stick-holder.stl`

Written 2026-12-14 by the print-shop session, at Jesse's request. Nothing in this repo was changed; this file is the only thing added.

## What happened

`print-shop/output/so101/follower-3.3mf` (upper arm, stick holder, two 4 mm sleeves) was opened in Bambu Studio 2.9.2. Studio shows an orange warning triangle beside `stick-holder.stl` in the object list. The other three parts have none. The plate still slices ("Slice ok", 3h32m, 80.9 g) and Jesse plans to print it as it is.

## What the file shows

Checked on `hardware/ribbon-stick-holder/stl/stick-holder.stl` (sha1 starts 0551198f94, 42,084 triangles), by merging identical vertices and counting the faces on each edge:

| Check | Result |
|---|---|
| Zero-area triangles (two corners at the same point) | 320 |
| Edges shared by more than two faces, zero-area triangles left out | 17 |
| Open edges (shared by an odd number of faces) | 0 |
| Where the 17 edges are, in the file's own coordinates (mm) | x 9.9 to 10.7, y -5.4 to -3.4, z -19.4 to -18.7 |

So the flaw is one small spot, under 1 mm across in x and z, plus slivers. The mesh is closed.

The same check on the files around it:

| File | Zero-area triangles | Edges not shared by exactly two faces |
|---|---|---|
| `stl/holder-shaped.stl` (the CadQuery shape) | 0 | 0 |
| `stl/gripper-body-no-fixed-jaw.stl` | 0 | 0 |
| every `stl/sleeve-*.stl` | 0 | 0 |
| print-shop's stock `moving-jaw.stl` | 0 | 0 |

The inputs are clean, so the flaw comes from a later step: the OpenSCAD boolean in `holder.scad` for `part="holder"`, or `drop_crumbs` in `ribbon/holder_model.py`, which rewrites the file afterwards. I did not find out which.

## Not checked

- Studio's own wording for the warning. I could not read the tooltip.
- Whether the spot shows as a fault in the sliced layers. Jesse was asked to scroll the preview there.
- `ribbon/holder_model.py` has uncommitted changes in this working tree; I did not read them.

## Suggested fix

1. Find what sits at that spot (near x 10, y -4, z -19) in `holder.scad`. A likely cause is two shapes meeting along a shared edge or face there; a small overlap or gap between them would remove it.
2. Check whether `drop_crumbs` writes the zero-area triangles, by running the count on the file before and after it.
3. Add the count to `build.sh` so a flawed print file stops the build, the way the "NotManifold" check already does.

## The check, to re-run

```sh
~/.venvs/cad/bin/python -I -c "import numpy as np,collections,sys; raw=open(sys.argv[1],'rb').read(); n=int(np.frombuffer(raw,'<u4',1,80)[0]); T=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]); t=np.frombuffer(raw,T,n,84); u,i=np.unique(t['v'].reshape(-1,3),axis=0,return_inverse=True); f=[x for x in i.reshape(-1,3).tolist()]; c=collections.Counter(tuple(sorted(e)) for a,b,d in f if len({a,b,d})==3 for e in ((a,b),(b,d),(d,a))); print('zero-area',sum(len({a,b,d})<3 for a,b,d in f),'bad edges',sum(k!=2 for k in c.values()))" hardware/ribbon-stick-holder/stl/stick-holder.stl
```

Expected on a clean file: `zero-area 0 bad edges 0`.

## Resolved (2026-12-14, loopwright session)

Fixed in commit `d407ac0`. The check above now prints `zero-area 0 bad edges 0` on `stl/stick-holder.stl` (sha1 starts 1508d69c4c) and on the copy sliced into `print-shop/output/so101/follower-3.3mf`.

- **Which step made the flaws:** the OpenSCAD boolean, not `drop_crumbs`. `drop_crumbs` only rewrites the file when it drops a loose piece, and it dropped none; the flawed file was OpenSCAD's own output.
- **Why (corrected later the same day):** I first blamed the step that joins the stock yoke back on after trimming. That was wrong. Tested directly: the shape the holder is trimmed against, the servo and gripper body swept through the jaw's travel in 1 degree steps, has 3,367 zero-area triangles and 1,067 bad edges of its own, and they are carved into anything it trims. The plain OpenSCAD holder, with no CadQuery shape, has them too. Trimming without rejoining the yoke still left 492, and sweeping in 3 or 6 degree steps left over 200. The spot near x 10, y -4, z -19 is where an end-stop pad meets the edge of an ear.
- **What was done:** suggestion 3, and a clean-up in place of suggestion 1. `build.sh` now runs `clean_mesh` in `ribbon/holder_model.py` on every print file (merge corners within 0.001 mm, drop squashed triangles, split their neighbours so the surface stays closed) and stops if any flaw is left. Volume and outer size are unchanged.
- **Not done:** the slivers are still made by the sweep; the clean-up removes them and the build stops if it cannot. Removing them at the source would mean trimming against a smoother shape than a join of turned copies, which is a redesign of that step. Whether Studio's warning triangle is gone has not been confirmed by eye.
