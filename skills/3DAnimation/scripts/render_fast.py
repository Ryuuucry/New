#!/usr/bin/env python3
"""render_fast.py - auto-calibrated multi-worker GPU renderer (Colab T4 -> rented RTX).

  render_fast.py --blend S.blend [--frames-dir checkpoints/frames_v3] [--frames 1-900|10,20,30-40] [--workers N] [--force]
                 [--bench-only] [--no-sync] [--sync-every 90]

manager: probe HW -> 1-worker preflight (VRAM/RSS/s-per-frame) -> safe worker cap -> 1 vs N benchmark -> persistent workers
worker : loads the .blend ONCE, claims contiguous chunks atomically, writes .tmp.png -> rename.
A worker that dies with -9/137 halves the pool; only unfinished frames are requeued."""
import argparse, atexit, json, os, shutil, subprocess, sys, threading, time
from pathlib import Path
SK = Path(__file__).resolve().parent.parent
WORKER = r'''
import bpy, sys, os, json, time
D, OUT, TAG = sys.argv[sys.argv.index("--") + 1:][:3]
S = bpy.context.scene; P = bpy.context.preferences.addons["cycles"].preferences; got = None
names = ""
P.compute_device_type = "CUDA"; P.refresh_devices(); names = " ".join(d.name for d in P.devices if d.type == "CUDA")
for b in (("CUDA", "OPTIX") if "T4" in names else ("OPTIX", "CUDA")):      # T4 has no RT cores: OPTIX only adds a JIT stall
    try: P.compute_device_type = b
    except TypeError: continue
    P.refresh_devices()
    if any(d.type == b for d in P.devices):
        for d in P.devices: d.use = d.type == b
        got = b; break
if not got: print("NO_GPU"); sys.exit(9)                                      # never fall back to CPU silently
S.cycles.device = "GPU"; S.render.resolution_percentage = int(os.environ.get("RF_SCALE", "100")); S.render.use_persistent_data = True; S.render.image_settings.file_format = "PNG"; S.render.image_settings.compression = 15
if hasattr(S.cycles, "denoising_use_gpu"): S.cycles.denoising_use_gpu = True
SKY = json.loads(S.get("sky_by_frame", "{}")); sn = S.world.node_tree.nodes.get("SkyMix")
def sky(f):                                                                  # touch the world only when it really changes
    v = SKY.get(str(f))
    if v is not None and sn and abs(sn.outputs[0].default_value - v) > 1e-4: sn.outputs[0].default_value = v
print("WORKER_READY", TAG, got, flush=True)
while True:
    job = None
    for c in sorted(f for f in os.listdir(D) if f.endswith(".todo")):
        try: os.rename(f"{D}/{c}", f"{D}/{c[:-5]}.w{TAG}"); job = f"{D}/{c[:-5]}.w{TAG}"; break
        except OSError: continue
    if not job: break
    for f in json.load(open(job)):
        o = f"{OUT}/frame_{f:04d}.png"
        if os.path.exists(o): continue
        t = time.time(); S.frame_set(f); sky(f); S.render.filepath = f"{OUT}/frame_{f:04d}.{TAG}.tmp.png"; bpy.ops.render.render(write_still=True); os.replace(S.render.filepath, o)
        print("FRAME", f, round(time.time() - t, 3), flush=True)
    os.rename(job, job.rsplit(".", 1)[0] + ".done")
'''


def q(cmd): return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True).stdout.strip()
def gpu():
    try: u, t, g = (float(x) for x in q(["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu", "--format=csv,noheader,nounits"]).splitlines()[0].split(","))
    except Exception: raise SystemExit("No NVIDIA GPU visible - refusing CPU render")
    return u, t, g
def ram_avail(): return next(int(l.split()[1]) / 1024 for l in open("/proc/meminfo") if l.startswith("MemAvailable"))
def rss(pid):
    try: return next(int(l.split()[1]) / 1024 for l in open(f"/proc/{pid}/status") if l.startswith("VmRSS"))
    except Exception: return 0
def valid(p):
    try:
        if p.stat().st_size < 5000: return False
        with open(p, "rb") as f: a = f.read(8); f.seek(-12, 2); return a == b"\x89PNG\r\n\x1a\n" and f.read(8)[4:] == b"IEND"
    except OSError: return False
def nvenc(): return subprocess.run("ffmpeg -v error -f lavfi -i color=s=256x256:d=0.2 -c:v h264_nvenc -f null -", shell=True, stderr=subprocess.DEVNULL).returncode == 0


class Pool:
    def __init__(s, blend, out, jobs, logs, threads): atexit.register(s.stop); s.b, s.o, s.j, s.l, s.th = blend, out, jobs, logs, threads; s.ps = {}; s.n = 0; s.vram = s.rss = 0; s.util = []
    def spawn(s):
        s.n += 1; w = s.j / "worker.py"; w.write_text(WORKER)
        s.ps[s.n] = subprocess.Popen(["blender", "-b", str(s.b), "--threads", str(s.th), "--python-exit-code", "4", "--python", str(w), "--", str(s.j), str(s.o), str(s.n)], stdout=open(s.l / f"w{s.n}.log", "w"), stderr=subprocess.STDOUT)
    def stop(s): [p.terminate() for p in s.ps.values() if p.poll() is None]
    def poll(s):
        u, _, g = gpu(); s.vram = max(s.vram, u); s.util.append(g); s.rss = max(s.rss, sum(rss(p.pid) for p in s.ps.values() if p.poll() is None))
def write_jobs(jobs, frames, size):
    for f in jobs.glob("*.*"):
        if f.suffix != ".py": f.unlink()
    runs, cur = [], []
    for f in frames:
        if cur and (f != cur[-1] + 1 or len(cur) >= size): runs.append(cur); cur = []
        cur.append(f)
    if cur: runs.append(cur)
    for r in runs: (jobs / f"{r[0]:05d}.todo").write_text(json.dumps(r))
def times(logs): return [(int(l.split()[1]), float(l.split()[2])) for p in logs.glob("w*.log") for l in open(p, errors="ignore") if l.startswith("FRAME")]


def bench(blend, frames, nw, tmp, threads, size):
    out, jobs, logs = tmp / f"b{nw}", tmp / f"j{nw}", tmp / f"l{nw}"
    for d in (out, jobs, logs): shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    v0 = gpu()[0]; write_jobs(jobs, frames, size); P = Pool(blend, out, jobs, logs, threads)
    for _ in range(nw): P.spawn()
    first = None
    while any(p.poll() is None for p in P.ps.values()):
        P.poll(); n = len(times(logs)); time.sleep(.25)
        if n >= nw and first is None: first = (time.time(), n)
    P.poll(); done = len(times(logs)); el = time.time() - (first[0] if first else time.time()); warm = done - (first[1] if first else 0)
    fpm = 60 * warm / el if warm > 0 and el > 0 else 0; bad = [p.returncode for p in P.ps.values() if p.returncode]
    ut = P.util[len(P.util) // 2:]
    return dict(workers=nw, peak_vram_mb=round(P.vram - v0), peak_ram_mb=round(P.rss), gpu_util=round(sum(ut) / max(1, len(ut))), sec_per_frame=round(60 / fpm, 2) if fpm else None, frames_per_min=round(fpm, 1), failed=bad)


def main():
    import signal; signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    a = argparse.ArgumentParser(); a.add_argument("--blend", required=True); a.add_argument("--frames-dir", default=str(SK / "checkpoints/frames_v3")); a.add_argument("--frames", default="1-900"); a.add_argument("--workers", type=int, default=0)
    a.add_argument("--no-qa-gate", action="store_true", help="only for tests: skip the approved contact sheet"); a.add_argument("--force", action="store_true"); a.add_argument("--bench-only", action="store_true"); a.add_argument("--no-sync", action="store_true"); a.add_argument("--sync-every", type=int, default=90); a.add_argument("--max-workers", type=int, default=4); a.add_argument("--scale", type=int, default=100, help="internal resolution %% (overlay_2d upscales to 1080x1920)"); A = a.parse_args(); os.environ["RF_SCALE"] = str(A.scale)
    out = Path(A.frames_dir); out.mkdir(parents=True, exist_ok=True); tmp = Path("/tmp/audit_3d_anim/rf"); tmp.mkdir(parents=True, exist_ok=True); prof_p = SK / "checkpoints/hw_profile.json"
    frames = sorted({f for part in A.frames.split(",") for f in (range(int(part.split("-")[0]), int(part.split("-")[1]) + 1) if "-" in part else [int(part)])})
    if len(frames) > 60 and not A.no_qa_gate and not A.bench_only:
        import contact_sheet
        if not contact_sheet.approved(A.blend): sys.exit("QA GATE: no approved contact sheet for this .blend. Run scripts/contact_sheet.py make, look at every picture, then approve (HOW_TO_USE.md, step 6).")
    for f in out.glob("*.tmp.png"): f.unlink()
    if A.force: [(out / f"frame_{f:04d}.png").unlink(missing_ok=True) for f in frames]
    for f in frames:
        p = out / f"frame_{f:04d}.png"
        if p.exists() and not valid(p): p.unlink()
    todo = [f for f in frames if not (out / f"frame_{f:04d}.png").exists()]
    cores = os.cpu_count(); _, vt, _ = gpu(); name, drv = q(["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"]).split(", ")
    key = f"{name}|{Path(A.blend).stem}|{subprocess.run(['md5sum', A.blend], capture_output=True, text=True).stdout[:8]}|{A.scale}"
    prof = json.loads(prof_p.read_text()) if prof_p.exists() else {}
    nw = A.workers
    if not nw and prof.get("key") == key: nw = prof["workers"]
    if not nw:
        span = frames[-1] - frames[0]; t6 = [frames[0] + int(span * k / 5.01) for k in range(6)]
        one = bench(A.blend, t6, 1, tmp, cores, 1); print("BENCH", json.dumps(one), flush=True)
        fv = vt - gpu()[0]; capv = int(fv * .80 // max(one["peak_vram_mb"], 1)); capr = int(ram_avail() * .75 // max(one["peak_ram_mb"], 1)); cap = max(1, min(capv, capr, A.max_workers)); rows = [one]
        print(f"CAPS vram={capv} ram={capr} -> {cap}", flush=True)
        for n in sorted({min(2, cap), cap} - {1}):
            r = bench(A.blend, [f + d for f in t6 for d in range(1, 1 + max(1, n // 2) + 1)], n, tmp, max(1, cores // n), 1); print("BENCH", json.dumps(r), flush=True); rows.append(r)
        nw = max((r for r in rows if not r["failed"]), key=lambda r: r["frames_per_min"])["workers"]
        prof = dict(key=key, gpu=name, driver=drv, vram_mb=vt, ram_avail_mb=round(ram_avail()), cores=cores, caps=dict(vram=capv, ram=capr), bench=rows, workers=nw, nvenc=nvenc()); prof_p.write_text(json.dumps(prof, indent=1))
    print("WORKERS", nw, "TODO", len(todo), flush=True)
    if A.bench_only or not todo: return
    jobs, logs = tmp / "jobs", tmp / "logs"; [shutil.rmtree(d, ignore_errors=True) or d.mkdir(parents=True) for d in (jobs, logs)]
    write_jobs(jobs, todo, 15); P = Pool(A.blend, out, jobs, logs, max(1, cores // nw)); [P.spawn() for _ in range(nw)]; t0 = time.time(); mark = 0; syn = None
    while True:
        P.poll(); done = sum((out / f"frame_{f:04d}.png").exists() for f in todo)
        if done - mark >= 15: print(f"PROGRESS {done}/{len(todo)} {60 * done / (time.time() - t0):.1f} f/min vram={P.vram:.0f} ram={P.rss:.0f}", flush=True); mark = done
        if not A.no_sync and (syn is None or not syn.is_alive()) and done and done // A.sync_every > getattr(P, "sy", 0):
            P.sy = done // A.sync_every; syn = threading.Thread(target=lambda: subprocess.run([sys.executable, str(SK / "scripts/sync_hf.py"), "--skill-dir", str(SK), "--push-frames", "--frames-subdir", os.path.relpath(out.resolve(), SK), "--total-frames", str(len(frames))], stdout=open(logs / "sync.log", "a"), stderr=subprocess.STDOUT)); syn.start()
        for i, p in list(P.ps.items()):
            if p.poll() is None: continue
            del P.ps[i]
            if p.returncode:
                for j in jobs.glob(f"*.w{i}"): j.rename(j.with_suffix(".todo"))
                if p.returncode in (-9, 137): nw = max(1, nw // 2); print("OOM -> workers", nw, flush=True)
                else:
                    P.fail = getattr(P, "fail", 0) + 1; print("WORKER_FAIL", p.returncode, "see", logs / f"w{i}.log", flush=True)
                    if P.fail > 3: raise SystemExit("too many worker failures")
        left = list(jobs.glob("*.todo"))
        if not P.ps and not left: break
        while left and len(P.ps) < nw: P.spawn(); left.pop()
        time.sleep(.6)
    miss = [f for f in frames if not valid(out / f"frame_{f:04d}.png")]; el = time.time() - t0; ts = times(logs)
    run = dict(workers=nw, frames=len(todo), minutes=round(el / 60, 2), frames_per_min=round(60 * len(todo) / el, 1), sec_per_frame=round(el / len(todo), 2), peak_vram_mb=P.vram, peak_ram_mb=round(P.rss), gpu_util=round(sum(P.util) / len(P.util)), missing=miss)
    prof["last_run"] = run; prof_p.write_text(json.dumps(prof, indent=1)); print("RENDER_DONE", json.dumps(run), flush=True)
    if syn: syn.join()
    sys.exit(1 if miss else 0)


if __name__ == "__main__": main()
