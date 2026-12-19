#!/bin/bash
# Rebuild every file that comes from holder.scad: the print files, the page's
# models, and the arm model the Rerun viewer draws. Then check for collisions.
#
#   hardware/ribbon-stick-holder/build.sh
#   hardware/ribbon-stick-holder/build.sh 3.2 4.5      also a sleeve for a rod 3.2 mm at the mouth, 4.5 mm at the butt
set -e
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
py="$repo/.venv/bin/python"
cd "$here"
mkdir -p stl page/models
# The official print files the holder is built from. data/ is not kept in git.
mkdir -p "$repo/data/so101/print"
mkdir -p "$repo/data/so101/step"
if [ ! -s "$repo/data/so101/step/Moving_Jaw_SO101.step" ]; then
  echo "fetching Moving_Jaw_SO101.step..."
  curl -s -L -f -o "$repo/data/so101/step/Moving_Jaw_SO101.step" "https://raw.githubusercontent.com/TheRobotStudio/SO-ARM100/main/STEP/SO101/Follower_Specific/Moving_Jaw_SO101.step"
fi
for f in Moving_Jaw_SO101.stl Wrist_Roll_Follower_SO101.stl; do
  if [ ! -s "$repo/data/so101/print/$f" ]; then
    echo "fetching $f..."
    curl -s -L -f -o "$repo/data/so101/print/$f" "https://raw.githubusercontent.com/TheRobotStudio/SO-ARM100/main/STL/SO101/Individual/$f"
  fi
done
# The filleted shape comes from CadQuery when it is installed; otherwise the plain shapes in holder.scad are used.
shaped=false
if [ -x "$HOME/.venvs/cad/bin/python" ]; then
  "$HOME/.venvs/cad/bin/python" "$here/holder_cq.py" && shaped=true
fi
echo "filleted shape: $shaped"
scad() { openscad -D "shaped=$shaped" --backend=manifold --export-format binstl "$@" holder.scad >/tmp/holder-build.log 2>&1 || { cat /tmp/holder-build.log; exit 1; }
  # OpenSCAD carries on without a shape it cannot read, which would quietly leave parts out.
  if grep -qi "NotManifold\|not closed\|Can't open" /tmp/holder-build.log; then echo "STOPPED: a shape could not be read:"; grep -i "manifold\|closed\|open" /tmp/holder-build.log; exit 1; fi; }
echo "print files..."
scad -o stl/stick-holder.stl -D 'part="holder"'
scad -o stl/gripper-body-no-fixed-jaw.stl -D 'part="body"'
for d in 2 3 4 5 6; do scad -o "stl/sleeve-${d}mm.stl" -D 'part="sleeve"' -D "stick_d=$d"; done
# The first wand is 4 mm (measured 2026-12-14). A second sleeve for it with 0.1 mm of room where the
# standard one has 0.25, in case the standard one grips loosely. It has a flat on its lip to tell it apart.
scad -o "stl/sleeve-4mm-snug.stl" -D 'part="sleeve"' -D "stick_d=3.85" -D "sleeve_flat=true"
if [ -n "$1" ]; then
  scad -o "stl/sleeve-${1}-to-${2:-$1}mm.stl" -D 'part="sleeve"' -D "stick_d=$1" -D "stick_d_butt=${2:-$1}"
fi
(cd "$repo/ribbon" && "$py" -c "import holder_model as m; n = m.drop_crumbs(m.STL / 'stick-holder.stl'); print(f'  dropped {n} loose speck(s) from the holder')")
# Trimming against the swept servo and body leaves hairline slivers that a slicer flags (triangles
# with no area, edges shared by more than two faces). The swept shape is a join of over a hundred
# turned copies, and carries thousands of them itself; they are carved into whatever it trims.
# Sweeping in coarser steps does not remove them (tested 2026-12-14: 1, 3 and 6 degree steps, and
# without rejoining the yoke). So: clean every print file, and stop if any flaw is left.
(cd "$repo/ribbon" && "$py" -c "
import sys, holder_model as m
bad = False
for f in sorted(m.STL.glob('*.stl')):
    if f.name == 'holder-shaped.stl':
        continue
    before, after = m.clean_mesh(f)
    worst = after['no area'] + after['open edges'] + after['edges with more than two faces']
    fixed = before['no area'] + before['open edges'] + before['edges with more than two faces']
    if fixed or worst:
        print(f'  {f.name}: {fixed} mesh flaws found, {worst} left')
    bad = bad or worst > 0
print('  mesh check: ' + ('FLAWS LEFT' if bad else 'every print file is clean'))
sys.exit(1 if bad else 0)")
echo "page models..."
scad -o page/models/holder-0.stl -D 'part="placed_holder"' -D 'jaw_deg=0'
scad -o page/models/stick-0.stl -D 'part="placed_stick"' -D 'jaw_deg=0'
scad -o page/models/body.stl -D 'part="placed_body"'
scad -o page/models/body-stock.stl -D 'part="placed_body"' -D 'jaw_cut_z=200'
scad -o page/models/servo.stl -D 'part="placed_servo"'
echo "arm model for the viewer..."
(cd "$repo/ribbon" && "$py" holder_model.py v1)
echo "collisions with the servo and cut body (overlap in cubic mm; 0 means clear):"
line=" "
for d in -12 -10 0 25 45 65 85 100 103; do
  openscad -D "shaped=$shaped" --backend=manifold --export-format binstl -o /tmp/holder-clash.stl -D 'part="clash"' -D "jaw_deg=$d" holder.scad >/tmp/holder-build.log 2>&1 || true
  if grep -q "top level object is empty" /tmp/holder-build.log; then v=0; else
    v=$("$py" -c "import numpy as np; t=np.fromfile('/tmp/holder-clash.stl',dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]),offset=84)['v'].astype(float); print('%.1f'%abs(np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6))"); fi
  line="$line ${d}deg:$v"
done
echo "$line"
