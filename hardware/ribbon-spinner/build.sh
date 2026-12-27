#!/bin/bash
# Every print file of the stick spinner hub (layout C), and every check on them. Stops at the first failure.
#
#   hardware/ribbon-spinner/build.sh
#
# Needs OpenSCAD, CadQuery and scipy in ~/.venvs/cad, Bambu Studio, and the official SO-101 files in data/so101/
# (hardware/ribbon-stick-holder/build.sh fetches the print and STEP files; ribbon/fetch_arms.py the model's meshes).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
cad="$HOME/.venvs/cad/bin/python"
skill="$HOME/.claude/skills/designing-bolt-on-parts/scripts"
cd "$here"
mkdir -p stl ref log previews
log="$here/log/build.txt"

scad() {  # OpenSCAD carries on without a shape it cannot read, and past a failed assert: stop on either
  openscad --backend=manifold --export-format binstl "$@" >"$log" 2>&1 || { cat "$log"; exit 1; }
  if grep -qi "NotManifold\|not closed\|Can't open\|Assertion\|ERROR:\|WARNING:" "$log"; then echo "STOPPED:"; cat "$log"; exit 1; fi
}

for f in "$repo/data/so101/step/Moving_Jaw_SO101.step" "$repo/data/so101/assets/sts3215_03a_v1.stl" \
         "$repo/data/so101/assets/wrist_roll_follower_so101_v1.stl"; do
  [ -s "$f" ] || { echo "STOPPED: missing $f (see the top of this file)"; exit 1; }
done

echo "reference shapes (servo 6, gripper body with its fixed jaw, servo 5, wrist), from the official files..."
"$cad" layouts.py >"$log" 2>&1 || { cat "$log"; exit 1; }

echo "hubs at 20, 30 and 45 degrees..."
for c in 20 30 45; do
  scad -D 'part="hub"' -D "cone=$c" -o "stl/hub-$c.stl" spinner.scad
  grep ECHO "$log" | sed 's/^ECHO: /  /'
  scad -D 'part="stick"' -D "cone=$c" -o "ref/stick-$c.stl" spinner.scad
  scad -D 'part="envelope"' -D "cone=$c" -o "ref/envelope-$c.stl" spinner.scad
done

echo "sleeves, from the first holder (same bore, ridge and pin, so they fit this hub)..."
( cd ../ribbon-stick-holder
  for d in 6 4.5; do
    scad -D 'part="sleeve"' -D "stick_d=$d" -o "$here/stl/sleeve-${d}mm.stl" holder.scad
  done )

echo "mesh, bed and weight (PLA)..."
: >log/supports.txt
for f in stl/*.stl; do
  "$cad" "$skill/print_check.py" "$f" --clean >/dev/null
  "$cad" "$skill/print_check.py" "$f" --slice >"$log" || { cat "$log"; exit 1; }
  if grep -q "floating regions" "$log"; then
    # the slicer's warning names no place, so print it with supports and say so in log/supports.txt (the job note)
    echo "$(basename "$f"): supports on (the slicer finds floating regions without)" >>log/supports.txt
    "$cad" "$skill/print_check.py" "$f" --slice --supports >"$log" || { cat "$log"; exit 1; }
    if grep -q "floating regions" "$log"; then echo "STOPPED: floating regions in $f even with supports"; exit 1; fi
  else
    echo "$(basename "$f"): no supports" >>log/supports.txt
  fi
  sed -n '1,9p' "$log" | grep -v "^PASS"
done
echo "islands (a layer starting in mid-air; the hub at 45 degrees must have none, it prints without supports)..."
"$cad" islands.py stl/*.stl || true
"$cad" islands.py stl/hub-45.stl >/dev/null
grep -q "^hub-45.stl: no supports" log/supports.txt || { echo "STOPPED: hub-45 needs supports"; exit 1; }

turn="$(seq -s ' ' 0 10 350)"
for c in 20 30 45; do
  echo "clash, cone $c: the hub and 200 mm of stick spun a whole turn against servo 6, the body, servo 5 and the wrist..."
  for part in "stl/hub-$c.stl" "ref/stick-$c.stl"; do
    # shellcheck disable=SC2086
    "$cad" "$skill/clash.py" "$part" --against ref/servo6.stl ref/body.stl ref/servo5.stl ref/wrist.stl \
      --axis 0 0 1 --angles $turn >"log/clash-$(basename "$part" .stl).txt" 2>&1 \
      || { cat "log/clash-$(basename "$part" .stl).txt"; exit 1; }
    tail -1 "log/clash-$(basename "$part" .stl).txt" | sed "s|^|  $(basename "$part"): |"
  done
  echo "clash, cone $c: everything the hub and stick sweep, turned with the wrist roll against servo 5 and the wrist..."
  "$cad" "$skill/clash.py" "ref/envelope-$c.stl" --against ref/servo5.stl ref/wrist.stl \
    --axis 0 1 0 --pivot -20.2 0 -0.1 --angles 0 45 90 135 180 225 270 315 >"log/clash-envelope-$c.txt" 2>&1 \
    || { cat "log/clash-envelope-$c.txt"; exit 1; }
  tail -1 "log/clash-envelope-$c.txt" | sed 's/^/  envelope: /'
done

echo "slide-on: each hub lowered onto servo 6's horn along its axis, as it is fitted..."
for c in 20 30 45; do
  "$cad" "$skill/clash.py" "stl/hub-$c.stl" --against ref/servo6.stl ref/body.stl --slide 0 0 1 --steps 0 1 3 6 10 20 \
    >"log/slide-$c.txt" 2>&1 || { cat "log/slide-$c.txt"; exit 1; }
  tail -1 "log/slide-$c.txt" | sed "s/^/  hub-$c: /"
done

echo "pictures..."
"$cad" "$skill/render.py" previews/hub-45.png stl/hub-45.stl:orange --views 30/20 210/20 30/-35 0/90
"$cad" "$skill/render.py" previews/hubs.png stl/hub-20.stl:orange stl/hub-30.stl:gold stl/hub-45.stl:darkorange --views 0/0
"$cad" "$skill/render.py" previews/mounted-45.png stl/hub-45.stl:orange ref/stick-45.stl:steelblue \
  ref/servo6.stl:dimgray ref/body.stl:silver ref/servo5.stl:dimgray ref/wrist.stl:silver --views 30/25 120/20 210/25 0/90
echo "all checks passed"
