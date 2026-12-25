"""Mark used assets, add stage 2 entries and sync results. finish_stage2.py <work episode dir> <PROD>"""
import json, shutil, sys, urllib.request
from pathlib import Path
work, prod = map(Path, sys.argv[1:3])
mf = prod / "assets-manifest.json"; m = json.loads(mf.read_text()); rows = {a["id"]: a for a in m["assets"]}
rows.pop("sky-dome", None)                       # stars are drawn in scene code
def add(i, name, typ, tag, source, lic, usage, **k):
    rows[i] = {"id": i, "name": name, "type": typ, "tag": tag, "source": source, "license": lic, "usage": usage, "status": "used", **k}
CAP = "S01 S03 S06-S08 S11 S13"
for i, n, u in [("prop-headset", "Radio headset", "all shots"), ("prop-neckring", "Pressure suit neck ring", CAP), ("prop-neckring-blue", "Blue neck ring", CAP),
                ("prop-santahat", "Santa hat", "S09"), ("prop-beard", "Santa beard", "S09")]:
    add(i, n, "model", "blender_glb", "Original", "ORIGINAL", u)
for i, slug, typ, u in [("tex-wall", "beige_wall_001", "texture", "S10"), ("tex-moon", "moon_01", "texture", "S09"), ("mdl-monitor", "television_02", "model", "S04 S05 S12"),
                        ("mdl-chair", "SchoolChair_01", "model", "S04 S05 S10 S12"), ("mdl-toolbox", "metal_toolbox", "model", "S10"), ("mdl-table", "WoodenTable_01", "model", "S10")]:
    q = urllib.request.Request(f"https://api.polyhaven.com/info/{slug}", headers={"User-Agent": "asset-manifest/1.0"})
    info = json.load(urllib.request.urlopen(q, timeout=20))
    add(i, info["name"], typ, "polyhaven_cc0", "Poly Haven", "CC0", u, url=f"https://polyhaven.com/a/{slug}", author=", ".join(info["authors"]))
for a in rows.values():
    a["status"] = "used"
m["assets"] = list(rows.values()); mf.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n")
shutil.copytree(work / "scene", prod / "scene", dirs_exist_ok=True)
(prod / "renders").mkdir(exist_ok=True)
for f in (work / "renders").iterdir():
    shutil.copy2(f, prod / "renders" / f.name)
print(len(rows), "assets;", sorted(p.name for p in (prod / "renders").iterdir()))
