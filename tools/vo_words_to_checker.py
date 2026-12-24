#!/usr/bin/env python3
"""Convert audio/vo_words.json (bare list OR validate_plan object) -> checker <out>/words.json."""
import json, sys
from pathlib import Path

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
raw = json.loads(src.read_text(encoding="utf-8"))
words_in = raw["words"] if isinstance(raw, dict) else raw
words = [{"w": str(x["w"]).strip(), "s": round(float(x["s"]), 3), "e": round(float(x["e"]), 3)} for x in words_in]
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text(json.dumps({"model": "faster-whisper", "text": " ".join(x["w"] for x in words).strip(), "words": words}, indent=0), encoding="utf-8")
print(f"Wrote {len(words)} words -> {dst}")
