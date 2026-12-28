#!/usr/bin/env python3
"""char_refs.py - look up how a character REALLY looks on the web before modelling / refining it.
  char_refs.py --name Darkseid --fandom dc --page "Uxas (New Earth)" --page "Uxas (Prime Earth)" [--out /tmp/audit_3d_anim/char_refs]
Sources: Wikipedia + Fandom wiki page images (MediaWiki API). Saves raw images + contact sheet + sources.json to --out (scratch).
Use as LOOK reference only (silhouette, costume pieces, palette, proportions): never texture or trace the downloaded art into the video."""
import argparse, io, json, re, urllib.parse, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) reference-fetch/1.0"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=15).read()
def api(a, **q): return json.loads(get(a + "?" + urllib.parse.urlencode(dict(q, action="query", format="json", redirects=1)))).get("query", {}).get("pages", {}).values()


def main():
    p = argparse.ArgumentParser(); p.add_argument("--name", required=True); p.add_argument("--fandom", default=""); p.add_argument("--page", action="append", default=[]); p.add_argument("--max", type=int, default=8); p.add_argument("--out", default="/tmp/audit_3d_anim/char_refs"); a = p.parse_args()
    out = Path(a.out) / re.sub(r"\W+", "_", a.name.lower()); out.mkdir(parents=True, exist_ok=True); key = [w.lower() for w in [a.name] + [re.sub(r"\(.*", "", x).strip() for x in a.page]]; found = []
    for base, pages in [("https://en.wikipedia.org/w/api.php", [a.name])] + ([(f"https://{a.fandom}.fandom.com/api.php", a.page or [a.name])] if a.fandom else []):
        for t in pages:
            try:
                for q in api(base, titles=t, prop="pageimages|images", piprop="original", imlimit=100):
                    if q.get("original"): found.append((t, q["original"]["source"]))
                    fs = [i["title"] for i in q.get("images", []) if any(k in i["title"].lower() for k in key) and not i["title"].lower().endswith(".svg")][:6]
                    if fs: found += [(i["title"], i["imageinfo"][0]["url"]) for i in api(base, titles="|".join(fs), prop="imageinfo", iiprop="url") if i.get("imageinfo")]
            except Exception as e: print("SKIP", t, repr(e)[:100])
    ims, src, seen = [], [], set()
    for t, u in found:
        if u.split("/revision")[0] in seen or len(ims) >= a.max: continue
        seen.add(u.split("/revision")[0])
        try: im = Image.open(io.BytesIO(get(u))).convert("RGB")
        except Exception as e: print("SKIP", t, repr(e)[:80]); continue
        im.thumbnail((1200, 1600)); im.save(out / f"{len(ims):02d}.jpg", quality=90); ims.append(im); src.append(dict(n=len(src), title=t, url=u))
    if not ims: raise SystemExit("NO REFS FOUND - search the web by hand, do not model from memory")
    W = Image.new("RGB", (330 * len(ims), 520), (18, 18, 24)); d = ImageDraw.Draw(W)
    for i, m in enumerate(ims): W.paste(ImageOps.contain(m, (322, 490)), (330 * i + 4, 4)); d.text((330 * i + 6, 500), f"{i} {src[i]['title'][:44]}", fill=(255, 220, 89))
    W.save(out / "sheet.jpg", quality=88); (out / "sources.json").write_text(json.dumps(src, indent=1)); print("REFS", len(ims), out / "sheet.jpg")
if __name__ == "__main__": main()
