#!/bin/bash
# finalize.sh <master.mp4> <PROD>: save the clean master, then make final.mp4 (video copy) and final_phone.mp4 (720x1280), no captions
set -e; M=$1; D=$2; T=$(mktemp -d /tmp/finalize.XXXX); A=$D/audio/mix.wav; mkdir -p "$D/renders"
put() { cp "$1" "$2"; cmp "$1" "$2"; echo "saved $2 ($(stat -c %s "$2") bytes)"; }
put "$M" "$D/renders/master_clean.mp4"  # first: /tmp is lost when Colab resets
AU="-map 0:v:0 -map 1:a:0 -c:a aac -b:a 192k -ar 48000 -movflags +faststart -shortest"
ffmpeg -y -v error -i "$M" -i "$A" -c:v copy $AU "$T/final.mp4"; put "$T/final.mp4" "$D/final.mp4"
ffmpeg -y -v error -i "$M" -i "$A" -vf scale=720:1280:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p -c:v libx264 -preset slow -crf 27 \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv $AU "$T/final_phone.mp4"; put "$T/final_phone.mp4" "$D/final_phone.mp4"
rm -r "$T"
