#!/bin/bash
# build_all.sh [asset ...]: build -> qa_check --require-pass -> export -> check. Two at a time. Logs in $TMP.
S=${BSKILLS:-/root/work/skills}; export BLENDER_EXE=${BLENDER_EXE:-/usr/local/bin/blender}
RUN=$S/blender-core/scripts/run_in_blender.py; HERE=$(cd "$(dirname "$0")" && pwd)
export TMP=/tmp/stickman_frames/christmas OUT=${OUT:-/root/work/productions/christmas/scene/assets} RUN HERE
mkdir -p $TMP $OUT
one(){ a=$1; b=$TMP/$a.blend; l=$TMP/$a
  python3 $RUN --empty $HERE/build_assets.py -- $a $b > $l.build.log 2>&1 || { echo "FAIL build $a"; tail -c 900 $l.build.log; return; }
  python3 $RUN --blend $b --tool qa_check --require-pass -- --profile render --max-tris 400000 > $l.qa.json 2>$l.qa.err; q=$?
  if [ $q != 0 ]; then echo "FAIL qa $a ($q)"; python3 -c "
import json;d=json.load(open('$l.qa.json'));print('  err',d.get('errors',d)[:4] if isinstance(d.get('errors'),list) else str(d)[:400])"; return; fi
  python3 $RUN --blend $b --tool export_asset -- --preset gltf --out $OUT/$a.glb --no-anim --set export_image_format=JPEG export_image_quality=88 > $l.exp.log 2>&1 || { echo "FAIL export $a"; tail -c 500 $l.exp.log; return; }
  python3 -c "
import json;d=json.load(open('$l.qa.json'));t=sum(o.get('tris',0) for o in d['objects'].values());print('PASS $a tris',t,'warn',len(d.get('warnings',[])))"; ls -la $OUT/$a.glb | awk '{print "     ",$5}'; }
export -f one
printf '%s\n' "$@" | xargs -P 2 -I{} bash -c 'one {}'
