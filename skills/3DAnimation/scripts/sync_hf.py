#!/usr/bin/env python3
"""
Hugging Face Private Dataset Auto-Resume & Live Checkpointing for `3DAnimation`.
Repo: Ryuuxxz/colab-mcp-storage (private dataset)
Prefix: skills/3DAnimation/

Features:
  --pull         Pull skills/3DAnimation/ from HF, unpack frame chunks, verify sizes/hashes.
  --push         Atomically stamp STATE.json and upload skill files (strictly excluding secrets/logs).
  --push-frames  Pack newly completed PNG frames in checkpoints/frames/ into chunk tars (~60 frames)
                 and upload incrementally + update STATE.json rendered_frame_range.
  --status       Print compact Resume Status Table from local STATE.json & disk verification.

Security: NEVER reads, logs, prints, or uploads HF_TOKEN, API keys, or .env files.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tarfile
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from huggingface_hub import HfApi, snapshot_download

SKILL_NAME = "3DAnimation"
DEFAULT_REPO = "Ryuuxxz/colab-mcp-storage"
DEFAULT_PREFIX = f"skills/{SKILL_NAME}"
FRAMES_SUBDIR = "checkpoints/frames"  # overridden by --frames-subdir (v2 uses checkpoints/frames_v2)
DEFAULT_SKILL_DIR = Path.home() / "skills" / SKILL_NAME

# Strictly exclude secrets, logs, scratch, caches, and loose frame PNGs (frames sync via chunk tars)
PUSH_IGNORE_PATTERNS = [
    ".git/**",
    "**/.git/**",
    "__pycache__/**",
    "**/__pycache__/**",
    "*.pyc",
    "*.tmp",
    "*.part",
    "*.log",
    "*.blend1",
    ".DS_Store",
    ".env",
    ".env*",
    "**/.env*",
    "*token*",
    "**/*token*",
    "*secret*",
    "**/*secret*",
    "*api_key*",
    "**/*api_key*",
    "*_key.txt",
    "**/*_key.txt",
    "checkpoints/frames*/*.png",
    "checkpoints/frames*/*.tmp*",
    "archive_agy_v1/scripts/__pycache__/**",
    "checkpoints/frames/f_*.png",
    "checkpoints/frames/frame_*.png",
]

SECRET_NAME_RE = re.compile(r"(^|/)\.env|(token|secret|api_key|private_key)", re.IGNORECASE)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get_api(repo_id: str) -> HfApi:
    token = (os.environ.get("HF_TOKEN") or "").strip()
    if not token:
        tok_file = Path.home() / ".cache" / "huggingface" / "token"
        if tok_file.exists():
            token = tok_file.read_text(encoding="utf-8").strip()
    if not token:
        raise RuntimeError("HF_TOKEN environment variable is not set. Stop and export HF_TOKEN.")
    return HfApi(token=token)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(131072), b""):
            h.update(chunk)
    return h.hexdigest()


def is_valid_png(path: Path) -> bool:
    if not path.exists() or path.stat().st_size < 1024:
        return False
    try:
        with open(path, "rb") as f:
            head = f.read(8)
            f.seek(-12, os.SEEK_END)
            tail = f.read(12)
        return head == b"\x89PNG\r\n\x1a\n" and b"IEND" in tail
    except Exception:
        return False


def atomic_write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".state_", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def load_state(skill_dir: Path) -> dict:
    sp = skill_dir / "STATE.json"
    if sp.exists():
        return json.loads(sp.read_text(encoding="utf-8"))
    return {
        "skill_name": SKILL_NAME,
        "hf_repo": DEFAULT_REPO,
        "hf_prefix": DEFAULT_PREFIX,
        "updated_utc": utc_now(),
        "last_hf_sync_utc": None,
        "phase_status": {
            "phase_0_env_sync": "PENDING",
            "phase_1_ref_dna": "PENDING",
            "phase_2_captions_3d": "PENDING",
            "phase_3_character_lock": "PENDING",
            "phase_4_engines_checker": "PENDING",
            "phase_5_preview_30s": "PENDING",
        },
        "character_status": "PENDING",
        "rendered_frame_range": {"done": 0, "total": 720, "frames_present": []},
        "completed_artifacts": {},
        "last_error": None,
    }


def scan_valid_frames(frames_dir: Path) -> list[int]:
    if not frames_dir.exists():
        return []
    nums = []
    for p in frames_dir.iterdir():
        if not p.is_file() or p.suffix.lower() != ".png":
            continue
        m = re.match(r"^(?:frame_|f_)(\d+)\.png$", p.name)
        if m and is_valid_png(p):
            nums.append(int(m.group(1)))
    return sorted(nums)


def newest_frames(real_dir: Path) -> list:
    """Frames of the current video: the first frame folder that has any, newest version first."""
    for name in ("frames_final", "frames_v3", "frames_v2", "frames"):
        found = scan_valid_frames(real_dir / "checkpoints" / name)
        if found:
            return found
    return []


def verify_no_secrets(skill_dir: Path) -> None:
    for p in skill_dir.rglob("*"):
        if p.is_file():
            rel = str(p.relative_to(skill_dir))
            if SECRET_NAME_RE.search(rel):
                raise RuntimeError(f"Refusing to push potential secret file: {rel}")


def unpack_frame_chunks(frames_dir: Path) -> int:
    extracted = 0
    if not frames_dir.exists():
        return 0
    for tar_p in sorted(frames_dir.glob("chunk_*.tar")):
        try:
            with tarfile.open(tar_p, "r") as tf:
                for member in tf.getmembers():
                    if not member.isfile() or not member.name.endswith(".png"):
                        continue
                    fname = Path(member.name).name
                    dst = frames_dir / fname
                    if is_valid_png(dst):
                        continue
                    f_obj = tf.extractfile(member)
                    if f_obj is None:
                        continue
                    tmp = dst.with_suffix(".png.part")
                    with open(tmp, "wb") as out:
                        shutil.copyfileobj(f_obj, out)
                    os.replace(tmp, dst)
                    if is_valid_png(dst):
                        extracted += 1
                    else:
                        dst.unlink(missing_ok=True)
        except Exception as e:
            print(f"[WARN] Could not unpack {tar_p.name}: {e}", file=sys.stderr)
    return extracted


def cmd_pull(skill_dir: Path, repo_id: str, prefix: str) -> None:
    api = get_api(repo_id)
    skill_dir.mkdir(parents=True, exist_ok=True)
    all_files = api.list_repo_files(repo_id=repo_id, repo_type="dataset")
    matched = [f for f in all_files if f.startswith(prefix.rstrip("/") + "/")]
    print(f"[HF PULL] Found {len(matched)} file(s) under hf://datasets/{repo_id}/{prefix}/")

    pulled = 0
    if matched:
        with tempfile.TemporaryDirectory(prefix="hf_pull_skill_") as td:
            snapshot_download(
                repo_id=repo_id,
                repo_type="dataset",
                token=api.token,
                allow_patterns=[f"{prefix.rstrip('/')}/**"],
                local_dir=td,
            )
            src_root = Path(td) / prefix
            if src_root.exists():
                for item in src_root.rglob("*"):
                    if not item.is_file():
                        continue
                    rel = item.relative_to(src_root)
                    dst = skill_dir / rel
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    if not dst.exists() or dst.stat().st_size != item.stat().st_size or sha256_file(dst) != sha256_file(item):
                        shutil.copy2(item, dst)
                        pulled += 1

    unpacked = sum(unpack_frame_chunks(d) for d in (skill_dir / "checkpoints").glob("frames*") if d.is_dir())
    print(f"[HF PULL] Synced {pulled} updated file(s), unpacked {unpacked} frame(s).")
    print_status_table(skill_dir)


def cmd_push(skill_dir: Path, repo_id: str, prefix: str, message: str = "") -> None:
    api = get_api(repo_id)
    real_dir = skill_dir.resolve()
    verify_no_secrets(real_dir)

    state = load_state(real_dir)
    now = utc_now()
    state["updated_utc"] = now
    state["last_hf_sync_utc"] = now

    # Refresh frame count in STATE.json
    frames = newest_frames(real_dir)
    rfr = state.get("rendered_frame_range", {"done": 0, "total": 720})
    rfr["done"] = len(frames)
    if frames:
        rfr["min_frame"] = frames[0]
        rfr["max_frame"] = frames[-1]
    state["rendered_frame_range"] = rfr
    atomic_write_json(real_dir / "STATE.json", state)

    commit_msg = message or f"sync {prefix} ({now})"
    api.upload_folder(
        folder_path=str(real_dir),
        path_in_repo=prefix,
        repo_id=repo_id,
        repo_type="dataset",
        ignore_patterns=PUSH_IGNORE_PATTERNS,
        commit_message=commit_msg,
    )
    print(f"[HF PUSH] OK -> hf://datasets/{repo_id}/{prefix} @ {now}")


def cmd_push_frames(skill_dir: Path, repo_id: str, prefix: str, chunk_size: int = 60, total_frames: int = 720) -> None:
    api = get_api(repo_id)
    real_dir = skill_dir.resolve()
    frames_dir = real_dir / FRAMES_SUBDIR
    frames_dir.mkdir(parents=True, exist_ok=True)

    valid_nums = scan_valid_frames(frames_dir)
    if not valid_nums:
        print("[HF PUSH-FRAMES] No valid PNG frames found yet.")
        return

    # Group frames into deterministic buckets: 1..60, 61..120, ...
    buckets: dict[tuple[int, int], list[Path]] = {}
    for n in valid_nums:
        b0 = ((n - 1) // chunk_size) * chunk_size + 1
        b1 = b0 + chunk_size - 1
        p = frames_dir / f"frame_{n:04d}.png"
        if not p.exists():
            p = frames_dir / f"f_{n:04d}.png"
        buckets.setdefault((b0, b1), []).append(p)

    manifest_path = frames_dir / ".chunk_manifest.json"
    chunk_manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}

    uploaded = 0
    for (b0, b1), paths in sorted(buckets.items()):
        sig = f"{len(paths)}:" + ",".join(f"{p.name}:{p.stat().st_size}" for p in sorted(paths))
        cname = f"chunk_{b0:04d}_{b1:04d}.tar"
        tar_path = frames_dir / cname
        if chunk_manifest.get(cname) == sig and tar_path.exists():
            continue

        tmp_tar = frames_dir / f".{cname}.tmp"
        with tarfile.open(tmp_tar, "w") as tf:
            for p in sorted(paths):
                tf.add(p, arcname=p.name)
        os.replace(tmp_tar, tar_path)

        api.upload_file(
            path_or_fileobj=str(tar_path),
            path_in_repo=f"{prefix}/{FRAMES_SUBDIR}/{cname}",
            repo_id=repo_id,
            repo_type="dataset",
            commit_message=f"sync frame chunk {cname} ({len(paths)} frames)",
        )
        chunk_manifest[cname] = sig
        uploaded += 1

    atomic_write_json(manifest_path, chunk_manifest)

    # Atomically update STATE.json and push STATE.json
    state = load_state(real_dir)
    now = utc_now()
    state["updated_utc"] = now
    state["last_hf_sync_utc"] = now
    state["rendered_frame_range"] = {
        "done": len(valid_nums),
        "total": total_frames,
        "min_frame": valid_nums[0],
        "max_frame": valid_nums[-1],
        "chunks_synced": len(chunk_manifest),
    }
    atomic_write_json(real_dir / "STATE.json", state)
    api.upload_file(
        path_or_fileobj=str(real_dir / "STATE.json"),
        path_in_repo=f"{prefix}/STATE.json",
        repo_id=repo_id,
        repo_type="dataset",
        commit_message=f"update STATE.json frames={len(valid_nums)}/{total_frames}",
    )
    print(f"[HF PUSH-FRAMES] OK | frames={len(valid_nums)}/{total_frames} | new_chunks={uploaded} | sync={now}")


def print_status_table(skill_dir: Path) -> None:
    real_dir = skill_dir.resolve()
    state = load_state(real_dir)
    frames = newest_frames(real_dir)

    checks = [
        ("STATE.json", (real_dir / "STATE.json").exists()),
        ("references/REFERENCE_DNA.md", (real_dir / "references/REFERENCE_DNA.md").exists()),
        ("references/shot_map.json", (real_dir / "references/shot_map.json").exists()),
        ("references/audio_dna.json", (real_dir / "references/audio_dna.json").exists()),
        ("references/story_examples.md", (real_dir / "references/story_examples.md").exists()),
        ("references/caption_dna.json", (real_dir / "references/caption_dna.json").exists()),
        ("references/elements_3d_dna.json", (real_dir / "references/elements_3d_dna.json").exists()),
        ("references/character_dna.json", (real_dir / "references/character_dna.json").exists()),
        ("assets/characters/hero_char.blend", (real_dir / "assets/characters/hero_char.blend").exists()),
        ("assets/characters/hero_char.glb", (real_dir / "assets/characters/hero_char.glb").exists()),
        ("scripts/caption_engine.py", (real_dir / "scripts/caption_engine.py").exists()),
        ("scripts/elements_3d.py", (real_dir / "scripts/elements_3d.py").exists()),
        ("scripts/character_builder.py", (real_dir / "scripts/character_builder.py").exists()),
        ("checkpoints/sheets/camera_sheet.jpg", (real_dir / "checkpoints/sheets/camera_sheet.jpg").exists()),
        ("checkpoints/sheets/caption_crops.jpg", (real_dir / "checkpoints/sheets/caption_crops.jpg").exists()),
        ("checkpoints/sheets/elements_3d_crops.jpg", (real_dir / "checkpoints/sheets/elements_3d_crops.jpg").exists()),
        ("checkpoints/sheets/character_compare.jpg", (real_dir / "checkpoints/sheets/character_compare.jpg").exists()),
        ("preview_30s.mp4", (real_dir / "preview_30s.mp4").exists()),
    ]
    print("\n=== RESUME STATUS TABLE ===")
    print(f"Skill Dir: {skill_dir} -> {real_dir}")
    print(f"Character Status: {state.get('character_status')} | Frames: {len(frames)}/{state.get('rendered_frame_range', {}).get('total', 720)} | Last HF Sync: {state.get('last_hf_sync_utc')}")
    print(f"{'Artifact':<42} | {'Disk Status'}")
    print("-" * 58)
    for name, ok in checks:
        print(f"{name:<42} | {'VERIFIED' if ok else 'MISSING'}")
    print("\nPhases:", json.dumps(state.get("phase_status", {}), indent=2))


def main():
    p = argparse.ArgumentParser(description="HF Auto-Resume & Checkpointing for 3DAnimation")
    p.add_argument("--skill-dir", default=str(DEFAULT_SKILL_DIR))
    p.add_argument("--repo", default=DEFAULT_REPO)
    p.add_argument("--prefix", default=DEFAULT_PREFIX)
    p.add_argument("--pull", action="store_true")
    p.add_argument("--push", action="store_true")
    p.add_argument("--push-frames", action="store_true")
    p.add_argument("--status", action="store_true")
    p.add_argument("--chunk-size", type=int, default=60)
    p.add_argument("--total-frames", type=int, default=720)
    p.add_argument("--message", default="")
    p.add_argument("--frames-subdir", default=FRAMES_SUBDIR)
    args = p.parse_args()
    globals()["FRAMES_SUBDIR"] = args.frames_subdir

    skill_dir = Path(args.skill_dir).expanduser()
    if args.pull:
        cmd_pull(skill_dir, args.repo, args.prefix)
    elif args.push:
        cmd_push(skill_dir, args.repo, args.prefix, args.message)
    elif args.push_frames:
        cmd_push_frames(skill_dir, args.repo, args.prefix, args.chunk_size, args.total_frames)
    else:
        print_status_table(skill_dir)


if __name__ == "__main__":
    main()
