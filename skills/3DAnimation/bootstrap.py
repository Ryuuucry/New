#!/usr/bin/env python3
"""
One-Command Environment Bootstrap & HF Auto-Resume for `3DAnimation` Skill.
Designed for fresh / rotated Google Colab or Linux GPU sessions (ZERO secrets stored!).

Usage:
    python3 bootstrap.py [--hf-repo Ryuuxxz/colab-mcp-storage] [--cache-dir /content/agy_workspace/assets/3DAnimation_cache]
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

SKILL_NAME = "3DAnimation"


def run(cmd, check=False):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if check and p.returncode != 0:
        raise RuntimeError(f"Command failed ({p.returncode}): {' '.join(cmd)}\n{p.stdout[-600:]}")
    return p.returncode, p.stdout


def audit_environment():
    print("=== 1. ENVIRONMENT AUDIT ===")
    _, gpu = run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"])
    print("GPU:", gpu.strip() or "CPU-only")
    bl = shutil.which("blender")
    if bl:
        _, bv = run([bl, "--version"])
        print("Blender:", bv.splitlines()[0] if bv else "unknown")
    else:
        print("Blender: MISSING (install Blender 5.2+ LTS)")
    ff = shutil.which("ffmpeg")
    if ff:
        _, fv = run([ff, "-version"])
        _, flt = run([ff, "-hide_banner", "-filters"])
        has_ass = " ass " in flt
        print(f"FFmpeg: {fv.splitlines()[0] if fv else 'unknown'} | libass={'OK' if has_ass else 'MISSING'}")
    else:
        print("FFmpeg: MISSING")
    print("HF_TOKEN:", "SET" if os.environ.get("HF_TOKEN") else "MISSING")


def ensure_python_deps():
    print("=== 2. PYTHON DEPENDENCIES ===")
    import_map = {
        "opencv-python-headless": "cv2",
        "pillow": "PIL",
        "numpy": "numpy",
        "scipy": "scipy",
        "requests": "requests",
        "faster-whisper": "faster_whisper",
        "huggingface_hub": "huggingface_hub",
    }
    missing = []
    for pkg, mod in import_map.items():
        try:
            __import__(mod)
        except Exception:
            missing.append(pkg)
    if missing:
        print("Installing missing packages:", ", ".join(missing))
        run([sys.executable, "-m", "pip", "install", "-q", *missing], check=True)
    else:
        print("All Python packages OK.")


def restore_hf_and_cache(hf_repo: str, cache_dir: Path, skill_root: Path):
    print("=== 3. HF AUTO-RESUME & ASSET CACHE ===")
    cache_dir.mkdir(parents=True, exist_ok=True)
    tmp_cache = Path("/tmp/asset_cache")
    if tmp_cache.is_symlink():
        tmp_cache.unlink()
    if not tmp_cache.exists():
        tmp_cache.symlink_to(cache_dir.resolve())
    print(f"Cache linked: {tmp_cache} -> {cache_dir.resolve()}")

    sync_py = skill_root / "scripts" / "sync_hf.py"
    if hf_repo and os.environ.get("HF_TOKEN") and sync_py.exists():
        rc, out = run([sys.executable, str(sync_py), "--skill-dir", str(skill_root), "--repo", hf_repo, "--pull"])
        print(out.strip())
    elif sync_py.exists():
        rc, out = run([sys.executable, str(sync_py), "--skill-dir", str(skill_root), "--status"])
        print(out.strip())


def main():
    p = argparse.ArgumentParser(description="Bootstrap 3DAnimation workflow in a fresh Colab/Linux session.")
    p.add_argument("--hf-repo", default=os.environ.get("HF_REPO_ID", "Ryuuxxz/colab-mcp-storage"))
    p.add_argument("--cache-dir", default="/content/agy_workspace/assets/3DAnimation_cache")
    args = p.parse_args()

    skill_root = Path(__file__).resolve().parent
    audit_environment()
    ensure_python_deps()
    restore_hf_and_cache(args.hf_repo, Path(args.cache_dir), skill_root)
    print(f"\nBOOTSTRAP COMPLETE | SKILL_DIR={skill_root}")


if __name__ == "__main__":
    main()
