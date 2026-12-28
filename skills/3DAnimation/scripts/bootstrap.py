#!/usr/bin/env python3
"""bootstrap.py - one-shot session start: env check, secrets presence (never values), HW profile, HF pull.
  bootstrap.py [--no-pull]   -> prints a compact report, writes checkpoints/hw_profile.json (keeps an existing benchmark for the same GPU)"""
import argparse, json, os, re, shutil, subprocess, sys
from pathlib import Path
SK = Path(__file__).resolve().parent.parent; PROF = SK / "checkpoints/hw_profile.json"
def out(c): return subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()


def hw():
    g = out("nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader,nounits")
    if not g: raise SystemExit("No NVIDIA GPU: refusing CPU render")
    name, drv, vram = [x.strip() for x in g.splitlines()[0].split(",")]
    ram = next(int(l.split()[1]) // 1024 for l in open("/proc/meminfo") if l.startswith("MemAvailable"))
    nv = subprocess.run("ffmpeg -v error -f lavfi -i color=s=256x256:d=0.2 -c:v h264_nvenc -f null -", shell=True, stderr=subprocess.DEVNULL).returncode == 0
    old = json.loads(PROF.read_text()) if PROF.exists() else {}
    p = old if old.get("gpu") == name else {}
    p.update(gpu=name, driver=drv, vram_mb=float(vram), ram_avail_mb=ram, cores=os.cpu_count(), nvenc=nv, backend="CUDA" if re.search(r"T4|V100|P100", name) else "OPTIX")
    # CPU-bound boxes (<=2 cores at 1080p) get nothing from more workers: drop internal scale instead
    p.setdefault("scale", 67 if os.cpu_count() <= 2 else 100); PROF.parent.mkdir(exist_ok=True); PROF.write_text(json.dumps(p, indent=1)); return p


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--no-pull", action="store_true"); A = a.parse_args()
    for t in ("blender", "ffmpeg", "yt-dlp"): print(f"{t:<10}", "OK" if shutil.which(t) else "MISSING")
    print("blender   ", out("blender --version | head -1"))
    for k in ("HF_TOKEN", "FISH_API_KEY"): print(f"{k:<13}", "present" if os.environ.get(k) else "MISSING")
    if not A.no_pull and os.environ.get("HF_TOKEN"): print("hf pull rc", subprocess.run([sys.executable, str(SK / "scripts/sync_hf.py"), "--skill-dir", str(SK), "--pull"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode)
    p = hw(); print("HW", {k: p[k] for k in ("gpu", "backend", "vram_mb", "ram_avail_mb", "cores", "nvenc", "scale")}, "workers", p.get("workers", "unbenchmarked"))
