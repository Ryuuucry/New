#!/bin/bash
# stills.sh <name> <frames> [cols] [cell width]: GPU stills and a labelled contact sheet in /tmp
export CHROME=${CHROME:-/tmp/gpu/chrome}; E=${ENGINE:-/root/work/stickman-engine/.claude/skills/claude-3d-animated-shorts/engine}
H=$(cd "$(dirname "$0")" && pwd); D=/tmp/stickman_frames/christmas/$1; rm -rf $D; mkdir -p $D
node $H/audit.cjs $E $D 432 768 --stills $2 > $D/log.txt 2>&1; echo "exit $?"; sort $D/log.txt | uniq -c | head -12 | cut -c1-500
python3 $H/sheet.py $D $D.jpg ${3:-6} ${4:-216}
