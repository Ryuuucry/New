"""contact_sheet.py - mandatory look before a full render. render_fast.py refuses long renders until the sheet of that exact .blend is approved.
  python3 scripts/contact_sheet.py make --blend S.blend --scene S.json [--plan plan.json] --out checkpoints/qa
  (open checkpoints/qa/contact_sheet.jpg and look at every picture)
  python3 scripts/contact_sheet.py approve --blend S.blend --out checkpoints/qa --note "what was checked"
Pictures: just after every cut, the middle and the end of every shot, plus the middle of every beat of a plan (rig_and_anim.plan_from_audio)."""
import argparse, glob, hashlib, json, os, re, subprocess, sys, time
SK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOOK = ["framing: head and hands inside the picture", "nothing sinks into anything (hands, props, floor)", "eyes and head point at the right thing", "anticipation, hold and settle can be read", "faces readable, light and materials right", "captions will not cover the action"]
def sha(p): h = hashlib.sha256(); f = open(p, "rb"); [h.update(b) for b in iter(lambda: f.read(1 << 20), b"")]; return h.hexdigest()
def approved(blend, out=None):
    """True when some approved sheet belongs to exactly this file"""
    s = sha(blend); return any(q.get("approved") and q["blend_sha256"] == s for q in (json.load(open(p)) for p in glob.glob(f"{out or SK + '/checkpoints/qa'}/**/qa.json", recursive=True)))
def compose(files, labels, path, cols=7, w=270, gamma=.8):
    from PIL import Image, ImageDraw, ImageFont
    im = [Image.open(f).convert("RGB") for f in files]; h = int(w * im[0].height / im[0].width); S = Image.new("RGB", (cols * w, -(-len(im) // cols) * h)); ft = ImageFont.truetype(f"{SK}/fonts/ArchivoBlack-Regular.ttf", 15)
    for k, i in enumerate(im): i = i.resize((w, h)).point(lambda v: int(255 * (v / 255) ** gamma)); ImageDraw.Draw(i).text((6, 5), labels[k], fill="#ffe45c", font=ft, stroke_width=2, stroke_fill="black"); S.paste(i, (k % cols * w, k // cols * h))
    S.save(path, quality=88)
def main():
    p = argparse.ArgumentParser(); p.add_argument("cmd", choices=("make", "approve")); p.add_argument("--blend", required=True); p.add_argument("--scene"); p.add_argument("--plan"); p.add_argument("--out", default=f"{SK}/checkpoints/qa"); p.add_argument("--note", default=""); p.add_argument("--workers", default="2"); a = p.parse_args(); q = f"{a.out}/qa.json"
    if a.cmd == "approve":
        if len(a.note.split()) < 4: sys.exit("Write what was checked: --note \"...\"")
        d = json.load(open(q))
        if d["blend_sha256"] != sha(a.blend): sys.exit("The .blend changed after the sheet was made: run 'make' again.")
        d.update(approved=True, note=a.note, approved_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())); json.dump(d, open(q, "w"), indent=1); return print("QA_APPROVED", q)
    F = {}
    if a.plan:
        sys.path.insert(0, SK + "/scripts"); P = json.load(open(a.plan)); R = {s["id"]: (s["start"], s["end"]) for s in P["shots"]}; [F.setdefault((b["start"] + b["end"]) // 2, b["id"]) for b in P["beats"]]
    else: R = {k: v for k, v in json.load(open(a.scene))["frames"].items()}
    for k, (s, e) in R.items(): [F.setdefault(f, k) for f in (min(e, s + 2), (s + e) // 2, max(s, e - 2))]
    fr = sorted(F); D = f"{a.out}/frames"; os.makedirs(D, exist_ok=True); [os.remove(f) for f in glob.glob(D + "/frame_*.png")]
    subprocess.run([sys.executable, f"{SK}/scripts/render_fast.py", "--blend", a.blend, "--frames-dir", D, "--frames", ",".join(map(str, fr)), "--workers", a.workers, "--scale", "40", "--no-sync", "--force"], check=True)
    fs = sorted(glob.glob(D + "/frame_*.png")); n = [int(re.findall(r"(\d+)\.png", f)[0]) for f in fs]; missing = sorted(set(fr) - set(n)); compose(fs, [f"{i}  {F.get(i, '')}" for i in n], f"{a.out}/contact_sheet.jpg")
    json.dump(dict(blend=os.path.basename(a.blend), blend_sha256=sha(a.blend), frames=n, missing=missing, approved=False, look_for=LOOK), open(q, "w"), indent=1); print("CONTACT_SHEET", f"{a.out}/contact_sheet.jpg", len(fs), "pictures, missing", missing); [print("  look:", x) for x in LOOK]
if __name__ == "__main__": main()
