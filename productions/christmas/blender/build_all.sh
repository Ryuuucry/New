#!/bin/bash
# build_all.sh [asset ...]: build -> qa_check --require-pass -> export -> check. Two at a time. Logs in $TMP.
S=${BSKILLS:-/root/work/skills}; export BLENDER_EXE=${BLENDER_EXE:-/usr/local/bin/blender}
RUN=$S/blender-core/scripts/run_in_blender.py; HERE=$(cd "$(dirname "$0")" && pwd)
export TMP=/tmp/stickman_frames/christmas OUT=${OUT:-/root/work/productions/christmas/scene/assets} RUN HERE
mkdir -p $TMP $OUT
one(){ a=$1; b=$TMP/$a.blend; l=$TMP/$a
  python3 $RUN --empty $HERE/build_assets.py -- $a $b > $l.build.log 2>&1 || { echo "FAIL build $a"; tail -c 900 $l.build.log; return; }
  objs=$(python3 -c "
import json;print(' '.join(json.loads(open('$l.build.log').read())['objects']))")
  : > $l.qa.txt
  # parts mounted on each other are checked together; free-standing objects of a set one at a time
  case $a in prop-*) sets=("$objs");; *) sets=($objs);; esac
  for o in "${sets[@]}"; do
    python3 $RUN --blend $b --tool qa_check --require-pass -- --profile render --max-tris 400000 --objects $o > $l.qa.json 2>$l.qa.err; q=$?
    python3 -c "
import json;d=json.load(open('$l.qa.json'));t=sum(o.get('tris',0) for o in d.get('objects',{}).values());print('$a','PASS' if $q==0 else 'FAIL',list(d.get('objects',{})),'tris',t,'warn',len(d.get('warnings',[])),d.get('errors',str(d)[:300])[:4])" | tee -a $l.qa.txt
    [ $q = 0 ] || return; done
  python3 $RUN --blend $b --tool export_asset -- --preset gltf --out $OUT/$a.glb --objects $objs --no-anim --set export_image_format=JPEG export_image_quality=88 > $l.exp.log 2>&1 || { echo "FAIL export $a"; tail -c 500 $l.exp.log; return; }
  ls -la $OUT/$a.glb | awk '{print "     ",$5}'; }
export -f one
printf '%s\n' "$@" | xargs -P 2 -I{} bash -c 'one {}'
