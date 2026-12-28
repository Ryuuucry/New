#!/usr/bin/env python3
"""resume.py - pick up after a disconnect. One command, safe to run at any time, never starts a second render.
  python3 scripts/resume.py            pull from HF, unpack saved frames, continue the render DETACHED (survives a closed chat or lost connection)
  python3 scripts/resume.py --status   only report: frames done, workers alive, next steps"""
import argparse, json, os, subprocess, sys, tarfile
from pathlib import Path
SK = Path(__file__).resolve().parent.parent; FR = SK / "checkpoints/frames_v3"; BL = SK / "checkpoints/scene_v3.blend"; LOG = Path("/tmp/render_resume.log")
def running(): return [l.split()[0] for l in subprocess.run(["ps", "-eo", "pid,comm,args"], capture_output=True, text=True).stdout.splitlines() if "render_fast.py" in l and l.split()[1].startswith("python")]
def done(): return {int(p.stem[-4:]) for p in FR.glob("frame_*.png") if p.stat().st_size > 1000}
def report(n):
    d = done(); r = running(); print(f"FRAMES {len(d)}/{n}  RENDER {'RUNNING pid ' + ','.join(r) if r else 'not running'}"); S = json.loads((SK / "STATE.json").read_text()); print("NEXT", *S.get("next_step", []), sep="\n  "); return d, r
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--status", action="store_true"); a.add_argument("--frames", type=int, default=900); a.add_argument("--workers", default="4"); a.add_argument("--scale", default="67"); A = a.parse_args()
    if A.status or running(): report(A.frames); sys.exit()
    if not os.environ.get("HF_TOKEN"): sys.exit("HF_TOKEN missing: set it in the environment, never in a file")
    subprocess.run([sys.executable, str(SK / "scripts/sync_hf.py"), "--skill-dir", str(SK), "--pull"], check=True, stdout=subprocess.DEVNULL); FR.mkdir(parents=True, exist_ok=True)
    for t in sorted(FR.glob("chunk_*.tar")):
        with tarfile.open(t) as z:
            for m in z.getmembers():
                p = FR / Path(m.name).name
                if m.isfile() and p.suffix == ".png" and not p.exists(): p.write_bytes(z.extractfile(m).read())
    d, _ = report(A.frames)
    if len(d) >= A.frames: sys.exit("ALL FRAMES DONE: go to Assemble (SKILL.md section 0, step 10)")
    if not BL.exists(): sys.exit("checkpoints/scene_v3.blend missing: rebuild it (SKILL.md section 0, steps 5-8)")
    subprocess.Popen([sys.executable, str(SK / "scripts/render_fast.py"), "--blend", str(BL), "--frames-dir", str(FR), "--frames", f"1-{A.frames}", "--workers", A.workers, "--scale", A.scale, "--sync-every", "60"], stdout=LOG.open("w"), stderr=subprocess.STDOUT, start_new_session=True, cwd=SK)
    print(f"RENDER STARTED DETACHED: {A.frames - len(d)} frames left, log {LOG}. Check with --status.")
