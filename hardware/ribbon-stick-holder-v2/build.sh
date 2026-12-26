#!/bin/zsh
# Draws every part, cleans it, and runs every check. Stops at the first failure.
#   hardware/ribbon-stick-holder-v2/build.sh          fork, and a collet for the 4 mm wand
#   hardware/ribbon-stick-holder-v2/build.sh 3 5      collets for other sticks too
set -e -o pipefail
cd ${0:A:h}; export PYTHONDONTWRITEBYTECODE=1
py=~/.venvs/cad/bin/python; S=~/.claude/skills/designing-bolt-on-parts/scripts
mkdir -p ref stl previews
for n in body_stock:'in_roll_frame_body() stock_body()' servo:'in_roll_frame_servo() stock_servo()'; do
  [ -s ref/${n%%:*}.stl ] && continue
  echo "use <../ribbon-stick-holder/holder.scad>\nto_jaw_frame(0) ${n#*:};" > _ref.scad
  openscad --backend=manifold --export-format binstl -o ref/${n%%:*}.stl _ref.scad 2>/dev/null; rm _ref.scad
done
[ -s ref/stock_jaw.stl ] || cp ../../data/so101/print/Moving_Jaw_SO101.stl ref/stock_jaw.stl
$py holder.py "$@"
$py body.py                     # the gripper body without its fixed jaw: stl/gripper-body.stl and ref/body_cut.stl
log=$(mktemp -d); jobs=()
run() { local name=$1; shift; "$@" > $log/$name 2>&1 & jobs+=($name:$!) }
for f in stl/*.stl; do run "1 ${f:t}" $py $S/print_check.py $f --clean --slice; done
run "2 travel" $py $S/clash.py ref/fork.stl --against ref/servo.stl ref/body_cut.stl --angles -44.5 -40 -30 -20 -10 0 10 20 30 40 44.5
run "3 stick and clamps" $py $S/clash.py ref/extras.stl --against ref/servo.stl ref/body_cut.stl --angles -45 -20 0 20 45
run "4 sliding on" $py $S/clash.py ref/fork.stl --against ref/servo.stl ref/body_cut.stl --stock ref/stock_jaw.stl --slide 0 -1 0
run "5 collet in place" $py $S/clash.py ref/collet.stl --against ref/fork.stl ref/extras.stl --slide 0 -1 0 --steps 0
run "6 clamps in their seats" $py $S/clash.py ref/extras.stl --against ref/fork.stl --slide 0 -1 0 --steps 0
bad=0
for j in $jobs; do wait ${j##*:} || bad=1; echo "-- ${j%:*}"; cat "$log/${j%:*}"; done
# The stops must touch: a little past 45 degrees each way the fork has to run into the gripper body.
for a in -47 47.5; do
  if $py $S/clash.py ref/fork.stl --against ref/body_cut.stl --angles $a > $log/stop; then echo "STOP MISSING at $a degrees"; bad=1; else grep -q "FAIL: up to" $log/stop && echo "stop engages by $a degrees" || { cat $log/stop; bad=1; }; fi
done
$py $S/render.py previews/mounted.png ref/fork.stl:orange ref/collet.stl:seagreen ref/extras.stl:steelblue ref/servo.stl:dimgray ref/body_cut.stl:silver --views 30/25 120/20 0/90
$py $S/render.py previews/parts.png ref/fork.stl:orange ref/collet.stl:seagreen --views 30/35 120/30
$py $S/render.py previews/fork.png stl/fork.stl
$py $S/render.py previews/collet.png stl/collet-4mm.stl:seagreen --views 30/25 120/20 0/90
rm -r $log
[ $bad = 0 ] && echo "ALL PASSED" || { echo "SOMETHING FAILED"; exit 1; }
