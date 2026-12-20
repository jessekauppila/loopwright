#!/bin/zsh
# Draws the layouts and checks every moving part, in every state, against the real gripper body and servo.
cd ${0:A:h}; export PYTHONDONTWRITEBYTECODE=1
py=~/.venvs/cad/bin/python; S=~/.claude/skills/designing-bolt-on-parts/scripts
$py layouts.py || exit 1
$py sideways.py || exit 1
[ -s ref/wrist-0.stl ] || { echo "MISSING ref/wrist-*.stl: run wrist.py with the repo's own Python first"; exit 1; }
against=(ref/body_cut.stl ref/servo.stl)
one() { out=$($py $S/clash.py $1 --against $against --slide 0 -1 0 --steps 0 2>&1); echo "$? ${1:t} ${out##*$'\n'}" }
n=0; log=$(mktemp)
for f in ref/*-{moving,gears,steel,collars,motors,pegs,lips}.stl(N); do one $f >> $log & (( ++n % 4 )) || wait; done; wait
against=(ref/wrist-*.stl)                    # the sideways hand must also miss the wrist, rolled -150 to 150
for f in ref/side-*-{frame,moving,gears,steel,pegs,lips}.stl; do one $f >> $log & (( ++n % 4 )) || wait; done; wait
sort -r $log; echo "$n checked, $(grep -vc '^0 ' $log) failed"; ! grep -qv '^0 ' $log
