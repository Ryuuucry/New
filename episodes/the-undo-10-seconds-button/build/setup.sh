#!/bin/bash
# Rebuild the episode workspace on a fresh Colab VM. Run: bash build/setup.sh
set -e
SRC=$(cd "$(dirname "$0")/.." && pwd); L=/root/local; SLUG=the-undo-10-seconds-button
mkdir -p $L/build $L/gl /tmp/undo_blend/img "$STICKMAN_PRODUCTIONS_DIR"
[ -d $L/stickman-engine ] || cp -r ~/tools/stickman-engine $L/; [ -d $L/blender-skills ] || cp -r ~/tools/blender-skills $L/
echo '{"file_format_version":"1.0.0","ICD":{"library_path":"/usr/lib64-nvidia/libEGL_nvidia.so.0"}}' > $L/gl/10_nvidia.json
echo '{"file_format_version":"1.0.0","ICD":{"library_path":"/usr/lib64-nvidia/libGLX_nvidia.so.0","api_version":"1.4.312"}}' > $L/gl/nvidia_icd.json
BIN=$(ls /tmp/ms-playwright/chromium*/chrome*linux64/{chrome-headless-shell,chrome} 2>/dev/null | head -1 || true)
cat > $L/chrome-gpu.sh <<X
#!/bin/bash
export __EGL_VENDOR_LIBRARY_FILENAMES=$L/gl/10_nvidia.json VK_ICD_FILENAMES=$L/gl/nvidia_icd.json LD_LIBRARY_PATH=/usr/lib64-nvidia
exec $BIN --no-sandbox --ignore-gpu-blocklist --enable-gpu --use-angle=vulkan --enable-features=Vulkan --disable-vulkan-surface "\$@"
X
chmod +x $L/chrome-gpu.sh
cat > $L/env.sh <<X
export STICKMAN_PRODUCTIONS_DIR=$STICKMAN_PRODUCTIONS_DIR PROD=$STICKMAN_PRODUCTIONS_DIR/$SLUG
export ENGINE=$L/stickman-engine/.claude/skills/claude-3d-animated-shorts/engine CHROME=$L/chrome-gpu.sh
export RUN=/root/tools/blender-skills/skills/blender-core/scripts/run_in_blender.py PH=/root/tools/polyhaven_fetch.py BTMP=/tmp/undo_blend
export BLENDER_EXE=\${BLENDER_EXE:-\$(ls -d /opt/blender*/blender | head -1)} POLYHAVEN_CACHE_DIR=/tmp/polyhaven_cache
X
. $L/env.sh
[ -f $PROD/public/audio/voice.wav ] || python3 -I $SRC/build/fetch_stage1.py $PROD
[ -f $PROD/audio/mix_stage1.wav ] || cp $PROD/audio/mix.wav $PROD/audio/mix_stage1.wav
cp $SRC/build/*.{py,cjs} $L/build/; cp $SRC/scene/* $PROD/scene/; cp $SRC/audio/*.py $PROD/audio/; cp $PROD/audio/vo_words.json $PROD/scene/
for h in kiara_interior dikhololo_night cayley_interior snowy_park_01 urban_street_01; do python3 $PH get $h --res 1k --fmt hdr; done | grep -c asset:
for t in wood_table_001 wood_floor beige_wall_001 white_plaster_02 pavement_02; do python3 $PH get $t --res 1k --fmt pbr; done | grep -c asset:
python3 $PH get street_lamp_01 --res 1k --fmt gltf | grep asset:
mkdir -p $PROD/scene/{hdr,assets/street_lamp}; cp $POLYHAVEN_CACHE_DIR/*/*_1k.hdr $PROD/scene/hdr/; cp -r $POLYHAVEN_CACHE_DIR/street_lamp_01/* $PROD/scene/assets/street_lamp/
python3 $L/build/img.py
cd $ENGINE; python3 - <<'P'
p='styx/characters.mjs'; s=open(p).read()
if 'person.pose?.' not in s:
    a="overridePose=pose=>{"; b="if (person.hands) applyStyxHands(pose,person.hands);"; assert s.count(a)==s.count(b)==1
    s=s.replace(a,"overridePose=(pose,view)=>{").replace(b,b+"\n        person.pose?.(pose,view,renderPerson,cameraPosition);"); open(p,'w').write(s)
P
[ -f styx/local/kit.mjs ] || node styx/setup.cjs
echo SETUP OK; sha256sum $PROD/public/audio/voice.wav $PROD/audio/vo_words.json $PROD/script.txt | cut -c1-12
