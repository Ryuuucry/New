#!/bin/bash
# gauge.sh <video.mp4> <vo_words.json> <shots.txt> <outdir>: checker without transcription; log in /tmp/measure.log
CHK=${CHK:-$HOME/tools/ricks-clips-checker/scripts}; H=$(cd "$(dirname "$0")" && pwd)
S=$(paste -sd, "$3"); mkdir -p "$4"
python3 "$CHK/measure.py" "$1" --out "$4" --jobs 2 --shots "$S" > /tmp/measure.log 2>&1 ||
  python3 "$CHK/measure.py" "$1" --out "$4" --jobs 1 --shots "$S" >> /tmp/measure.log 2>&1 || { tail -n 25 /tmp/measure.log; exit 1; }
python3 "$H/vo_words_to_checker.py" "$2" "$4/words.json" && python3 "$CHK/compare.py" "$4" > /tmp/compare.log 2>&1; r=$?
echo "exit $r: $4/report.md"; exit $r
