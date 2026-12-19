#!/bin/zsh
# Draws every part, cleans and slices it, and checks it against the stick holder and the arm. Stops at the first failure.
# HOLDER_REF: the ref/ folder that ribbon-stick-holder-v2/build.sh makes (fork.stl, extras.stl, servo.stl, body_cut.stl).
set -e -o pipefail
cd ${0:A:h}; export PYTHONDONTWRITEBYTECODE=1
py=~/.venvs/cad/bin/python; S=~/.claude/skills/designing-bolt-on-parts/scripts
H=${HOLDER_REF:-../ribbon-stick-holder-v2/ref}
for f in fork servo body_cut; do [ -s $H/$f.stl ] || { echo "MISSING $H/$f.stl: build the second stick holder first, or set HOLDER_REF"; exit 1; }; done
mkdir -p ref stl previews
$py fork.py
log=$(mktemp -d); jobs=()
run() { local name=$1; shift; "$@" > $log/$name 2>&1 & jobs+=($name:$!) }
for f in head plate grip knob; do run "1 print $f" $py $S/print_check.py stl/$f.stl --clean --slice; done
run "2 head over the swing" $py $S/clash.py ref/head.stl --against $H/servo.stl $H/body_cut.stl --angles -42 -20 0 20 42
run "3 plate and pegs over the swing" $py $S/clash.py ref/plate.stl --against $H/servo.stl $H/body_cut.stl --angles -42 -20 0 20 42
run "4 head in the holder's seat" $py $S/clash.py ref/head.stl --against $H/fork.stl --slide 0 -1 0 --steps 0
run "5 head in the hand grip" $py $S/clash.py ref/head.stl --against ref/grip.stl --slide 0 -1 0 --steps 0
run "6 rod and pegs against the grip" $py $S/clash.py ref/dowels.stl --against ref/grip.stl --slide 0 -1 0 --steps 0
run "7 rod and pegs in the head" $py $S/clash.py ref/dowels.stl --against ref/head.stl --slide 0 -1 0 --steps 0
run "8 thumb button along the grip, full push" $py $S/clash.py ref/knob.stl --against ref/grip.stl ref/head.stl --slide 0 -1 0 --steps 0 15 30 45 56
run "9 plate along the pegs, full push" $py $S/clash.py ref/plate.stl --against ref/pegs.stl ref/head.stl --slide 0 -1 0 --steps 0 15 30 45 56
bad=0
for j in $jobs; do wait ${j##*:} || bad=1; echo "-- ${j%:*}"; cat "$log/${j%:*}"; done
$py $S/render.py previews/in-hand.png ref/head.stl:orange ref/plate.stl:seagreen ref/dowels.stl:burlywood ref/grip.stl:steelblue ref/knob.stl:seagreen
$py $S/render.py previews/on-arm.png ref/head.stl:orange ref/plate.stl:seagreen $H/fork.stl:steelblue $H/servo.stl:dimgray $H/body_cut.stl:silver
rm -r $log
[ $bad = 0 ] && echo "ALL PASSED" || { echo "SOMETHING FAILED"; exit 1; }
