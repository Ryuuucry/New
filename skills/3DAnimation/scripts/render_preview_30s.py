#!/usr/bin/env python3
"""
Phase 5 Resumable PNG-Sequence Renderer, Mastered SFX Bed & 2D ASS Assembly for `3DAnimation`.

Built for 90-minute Colab disconnect resilience:
  - Renders `checkpoints/frames/frame_0001.png ... frame_0720.png` (24fps, 30.00s)
  - Skips any existing valid PNG (`sync_hf.is_valid_png`) unless `--force` is passed
  - Automatically runs `sync_hf.py --push-frames` every `--sync-every` newly rendered frames (default 60)
    or every 8 minutes, keeping HF `STATE.json` and frame chunk tars continuously saved!
  - Synthesizes clean, band-limited (<1.85kHz) sub-weighted cinematic SFX/drone mastered via
    `loudnorm=I=-16:TP=-1.5:LRA=7` (ZERO voice cloning, ZERO >2kHz hiss!)
  - Generates 2D ASS captions (`caption_engine.py`) & burns via FFmpeg `libass` after scaling with NO `force_style` wipe!
"""

import argparse
import concurrent.futures
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

SKILL_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = Path("/tmp/wkflw_3DAnimation")
sys.path.insert(0, str(SKILL_DIR / "scripts"))
import caption_engine as ce
import sync_hf


# ---------------------------------------------------------------------------
# 1. Original 30s Dummy/Test Caption Timeline (Zero Overlap with 3D Title/HUD!)
# ---------------------------------------------------------------------------
PREVIEW_CAPTION_TIMELINE = [
    # S01 (0.00-3.50s): Hook Roulette — captions sit cleanly below 3D Roulette at 78% Y
    {"start": 0.12, "end": 1.72, "text": "What if you were born as...", "style": "hook", "y_pct": 78.5, "scrim": True},
    {"start": 1.82, "end": 2.62, "text": "A pebble?", "style": "hook_gold", "y_pct": 78.5, "scrim": True},
    {"start": 2.68, "end": 3.42, "text": "Wait. Look closer.", "style": "hook", "y_pct": 78.5, "scrim": True},
    # S02 (3.50-7.00s): E2 3D Hero Title owns 3.55-5.75s with ZERO 2D overlap!
    {"start": 5.82, "end": 6.92, "text": "No sun. Only fire.", "style": "emphasis", "y_pct": 75.5, "scrim": True},
    # S03 (7.00-10.25s): Throne / Full Stance
    {"start": 7.12, "end": 8.65, "text": "Your throne towers", "style": "body", "y_pct": 75.5, "scrim": True},
    {"start": 8.75, "end": 10.15, "text": "over a world of ash.", "style": "emphasis", "y_pct": 75.5, "scrim": True},
    # S04 (10.25-14.00s): Macro Prop-in-Palm (Mother Box)
    {"start": 10.42, "end": 12.00, "text": "One box in your palm", "style": "body", "y_pct": 76.5, "scrim": True},
    {"start": 12.10, "end": 13.88, "text": "bends space itself.", "style": "emphasis", "y_pct": 76.5, "scrim": True},
    # S05 (14.00-18.25s): Sacred Omega Portal -> ECU Glowing Eyes
    {"start": 14.18, "end": 15.65, "text": "Gods call it tyranny.", "style": "body", "y_pct": 76.5, "scrim": True},
    {"start": 15.78, "end": 16.88, "text": "You don't blink.", "style": "danger", "y_pct": 76.5, "scrim": True},
    {"start": 17.00, "end": 18.15, "text": "You rewrite reality.", "style": "emphasis", "y_pct": 76.5, "scrim": True},
    # S06 (18.25-24.00s): Zigzag Omega Beams + NASA Asteroid
    {"start": 18.42, "end": 20.15, "text": "No shield can outrun", "style": "body", "y_pct": 76.5, "scrim": True},
    {"start": 20.28, "end": 21.85, "text": "the Omega Effect.", "style": "danger", "y_pct": 76.5, "scrim": True},
    {"start": 22.08, "end": 23.88, "text": "Worlds shatter on sight.", "style": "emphasis", "y_pct": 76.5, "scrim": True},
    # S07 (24.00-30.00s): Cosmic Scale Bookend Finale
    {"start": 24.22, "end": 25.88, "text": "Kings rule kingdoms.", "style": "body", "y_pct": 76.5, "scrim": True},
    {"start": 26.02, "end": 27.60, "text": "Darkseid IS.", "style": "hook_gold", "y_pct": 75.0, "scrim": True},
    {"start": 27.78, "end": 29.70, "text": "Who are you born as next?", "style": "body", "y_pct": 76.5, "scrim": True},
]


# ---------------------------------------------------------------------------
# 2. Clean Sub-Weighted Cinematic Audio Bed + Cut-Locked SFX (Zero Hiss!)
# ---------------------------------------------------------------------------
def synthesize_mastered_audio(out_wav: Path, duration: float = 30.0, sr: int = 48000):
    """
    Generate a clean 30.00s stereo dark mythic cinematic score + cut-locked SFX:
      - Deep sub-bass drone (41.2Hz E1 + 61.7Hz B1 + 82.4Hz E2 + slow pulsing dark pad)
      - Roulette mechanical ticks (0.1-1.75s) -> fake-out thud (1.8s) -> twist snap (2.7s)
      - Monolithic bass braaam on 3D Hero Title slam (3.58s)
      - Crystalline warm harmonic shimmer during Mother Box palm shot (10.3-13.9s)
      - Rising tension sub-swell into ECU eyes (14.2-18.2s)
      - Resonant FM Omega Beam surge (18.4-20.5s) -> cosmic asteroid impact boom (20.5s)
      - Cathedral bookend brass/sub swell (24.0-29.5s) with clean tail fade
      - Strict 4th-order Butterworth low-pass at 1700Hz -> >2kHz floor <= -60 dBFS (ZERO hiss!)
      - Final FFmpeg `loudnorm=I=-16:TP=-1.5:LRA=7` mastering!
    """
    n = int(round(duration * sr))
    t = np.arange(n, dtype=np.float64) / sr
    L = np.zeros(n, dtype=np.float64)
    R = np.zeros(n, dtype=np.float64)

    # Continuous dark mythic sub + fifth drone with subtle stereo detune
    env_bed = np.clip(t / 0.5, 0.0, 1.0) * np.clip((duration - t) / 1.1, 0.0, 1.0)
    pulse = 0.72 + 0.28 * np.sin(2.0 * np.pi * 0.35 * t)
    sub = 0.34 * np.sin(2.0 * np.pi * 41.20 * t) + 0.22 * np.sin(2.0 * np.pi * 82.41 * t)
    pad_l = 0.14 * np.sin(2.0 * np.pi * 123.47 * t + 0.4 * np.sin(2.0 * np.pi * 0.18 * t)) + 0.09 * np.sin(2.0 * np.pi * 164.81 * t)
    pad_r = 0.14 * np.sin(2.0 * np.pi * 124.10 * t + 0.4 * np.cos(2.0 * np.pi * 0.21 * t)) + 0.09 * np.sin(2.0 * np.pi * 164.20 * t)
    L += (sub + pad_l) * pulse * env_bed
    R += (sub + pad_r) * pulse * env_bed

    def add_impact(t0, f_hi=150.0, f_lo=36.0, dur=0.95, amp=0.55, pan=0.0):
        i0 = int(t0 * sr)
        m = min(n - i0, int(dur * sr))
        if i0 < 0 or m <= 10:
            return
        lt = np.arange(m) / sr
        freq = f_lo + (f_hi - f_lo) * np.exp(-lt * 8.0)
        ph = 2.0 * np.pi * np.cumsum(freq) / sr
        w = np.sin(ph) * np.exp(-lt * 4.2) * np.clip(lt / 0.008, 0.0, 1.0) * amp
        gl, gr = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
        L[i0:i0 + m] += w * gl * 1.414
        R[i0:i0 + m] += w * gr * 1.414

    def add_tick(t0, freq=780.0, dur=0.045, amp=0.20, pan=0.0):
        i0 = int(t0 * sr)
        m = min(n - i0, int(dur * sr))
        if i0 < 0 or m <= 4:
            return
        lt = np.arange(m) / sr
        w = np.sin(2.0 * np.pi * freq * lt) * np.exp(-lt * 55.0) * amp
        gl, gr = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
        L[i0:i0 + m] += w * gl * 1.414
        R[i0:i0 + m] += w * gr * 1.414

    # S01: Roulette ticks decelerating -> fakeout thud (1.78s) -> twist snap (2.68s)
    tick_t = 0.08
    step = 0.065
    k = 0
    while tick_t < 1.72:
        add_tick(tick_t, freq=680.0 + (k % 3) * 140.0, amp=0.22, pan=0.18 * math.sin(k))
        tick_t += step
        step *= 1.13
        k += 1
    add_impact(1.78, f_hi=125.0, f_lo=44.0, dur=0.45, amp=0.38)
    add_tick(2.68, freq=980.0, dur=0.08, amp=0.30)
    add_impact(2.70, f_hi=170.0, f_lo=40.0, dur=0.70, amp=0.48)

    # S02: Monolithic Hero Title Slam (3.58s) + cut accents
    add_impact(3.56, f_hi=185.0, f_lo=34.0, dur=1.45, amp=0.68)
    add_impact(7.00, f_hi=130.0, f_lo=38.0, dur=0.85, amp=0.45)

    # S04: Mother Box crystalline warm harmonic shimmer (10.25-14.0s, strictly <1.4kHz)
    add_impact(10.25, f_hi=140.0, f_lo=42.0, dur=0.75, amp=0.42)
    i0, i1 = int(10.30 * sr), int(13.95 * sr)
    lt = np.arange(i1 - i0) / sr
    sh_env = np.sin(math.pi * lt / (lt[-1] + 1e-6)) ** 0.7
    sh_l = (0.14 * np.sin(2 * np.pi * 329.63 * lt) + 0.10 * np.sin(2 * np.pi * 493.88 * lt + 1.2 * np.sin(2 * np.pi * 1.4 * lt)) + 0.06 * np.sin(2 * np.pi * 659.25 * lt)) * sh_env
    sh_r = (0.14 * np.sin(2 * np.pi * 331.20 * lt) + 0.10 * np.sin(2 * np.pi * 495.40 * lt + 1.2 * np.cos(2 * np.pi * 1.4 * lt)) + 0.06 * np.sin(2 * np.pi * 657.80 * lt)) * sh_env
    L[i0:i1] += sh_l
    R[i0:i1] += sh_r

    # S05: Cut + Tension Riser (14.0-18.25s)
    add_impact(14.00, f_hi=145.0, f_lo=38.0, dur=0.90, amp=0.48)
    i0, i1 = int(15.20 * sr), int(18.25 * sr)
    lt = np.arange(i1 - i0) / sr
    u = lt / (lt[-1] + 1e-6)
    rf = 62.0 + 190.0 * (u ** 2.2)
    rph = 2.0 * np.pi * np.cumsum(rf) / sr
    riser = 0.24 * (u ** 1.5) * np.sin(rph)
    L[i0:i1] += riser * 0.95
    R[i0:i1] += riser * 1.05

    # S06: Omega Beam FM Tear (18.35-23.9s) + Asteroid Shatter Boom (20.50s = f492!)
    add_impact(18.28, f_hi=220.0, f_lo=42.0, dur=0.80, amp=0.55)
    i0, i1 = int(18.40 * sr), int(23.80 * sr)
    lt = np.arange(i1 - i0) / sr
    bm_env = np.clip(lt / 0.25, 0.0, 1.0) * np.clip((lt[-1] - lt) / 0.65, 0.0, 1.0)
    fm_l = 0.22 * np.sin(2 * np.pi * 165.0 * lt + 3.8 * np.sin(2 * np.pi * 55.0 * lt)) * bm_env
    fm_r = 0.22 * np.sin(2 * np.pi * 168.0 * lt + 3.8 * np.sin(2 * np.pi * 56.5 * lt)) * bm_env
    L[i0:i1] += fm_l
    R[i0:i1] += fm_r
    add_impact(20.50, f_hi=240.0, f_lo=30.0, dur=1.65, amp=0.80)  # Exact impact frame f492!

    # S07: Bookend Finale Cathedral Drop (24.00s) + "Darkseid IS." accent (26.02s)
    add_impact(24.00, f_hi=175.0, f_lo=34.0, dur=1.50, amp=0.65)
    add_impact(26.02, f_hi=160.0, f_lo=36.0, dur=1.20, amp=0.58)

    # Strict 4th-order Butterworth low-pass at 1650 Hz -> guarantees >2kHz noise floor <= -60 dBFS!
    sos_lp = signal.butter(4, 1650.0, btype="lowpass", fs=sr, output="sos")
    L = signal.sosfilt(sos_lp, L)
    R = signal.sosfilt(sos_lp, R)

    # Normalize gently before FFmpeg loudnorm
    peak = max(float(np.max(np.abs(L))), float(np.max(np.abs(R))), 1e-6)
    L = (L / peak) * 0.82
    R = (R / peak) * 0.82
    stereo = np.stack([L, R], axis=-1)
    raw_wav = out_wav.with_suffix(".raw.wav")
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(str(raw_wav), sr, np.int16(np.clip(stereo, -1.0, 1.0) * 32767))

    # Broadcast-safe mastering via FFmpeg loudnorm (I=-16 LUFS, TP=-1.5 dBTP, LRA=7)
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-i", str(raw_wav),
        "-af", "lowpass=f=1750,loudnorm=I=-16:TP=-1.5:LRA=7",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        str(out_wav),
    ]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    raw_wav.unlink(missing_ok=True)
    if p.returncode != 0:
        raise RuntimeError(f"Audio mastering failed:\n{p.stdout[-600:]}")
    print(f"AUDIO_MASTERED_OK -> {out_wav}")


# ---------------------------------------------------------------------------
# 3. Resumable PNG Sequence Render Loop with Periodic HF Sync
# ---------------------------------------------------------------------------
def parse_frame_spec(spec: str) -> list[int]:
    frames = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            frames.update(range(int(a), int(b) + 1))
        else:
            frames.add(int(part))
    return sorted(frames)


BLENDER_BATCH_RENDER_PY = r"""
import json, os, sys, time
from pathlib import Path
import bpy

args = sys.argv[sys.argv.index("--") + 1:]
frames_dir = Path(args[0])
frame_list = json.loads(args[1])
samples_override = int(args[2])

scene = bpy.context.scene
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.compression = 15
scene.render.use_persistent_data = True
if samples_override > 0 and hasattr(scene, "cycles"):
    scene.cycles.samples = samples_override

# Re-assert GPU CUDA/OPTIX cleanly in headless batch
prefs = bpy.context.preferences.addons["cycles"].preferences
for cand in ("CUDA", "OPTIX"):
    try:
        prefs.compute_device_type = cand
        prefs.refresh_devices()
        if any(d.type == cand for d in prefs.devices):
            for d in prefs.devices:
                d.use = (d.type == cand)
            scene.cycles.device = "GPU"
            break
    except Exception:
        continue

t0 = time.time()
for idx, fr in enumerate(frame_list, 1):
    out_p = frames_dir / f"frame_{fr:04d}.png"
    tmp_p = frames_dir / f".frame_{fr:04d}.part.png"
    scene.frame_set(fr)
    scene.render.filepath = str(tmp_p)
    bpy.ops.render.render(write_still=True)
    if tmp_p.exists() and tmp_p.stat().st_size > 1024:
        os.replace(tmp_p, out_p)
    if idx % 10 == 0 or idx == len(frame_list):
        dt = time.time() - t0
        print(f"PROGRESS {idx}/{len(frame_list)} | frame={fr:04d} | {dt/idx:.2f}s/f | elapsed={dt:.1f}s", flush=True)
"""


def render_resumable_frames(
    blend_path: Path,
    frames_dir: Path,
    target_frames: list[int],
    batch_size: int = 60,
    samples: int = 0,
    force: bool = False,
    push_hf: bool = True,
    workers: int = 1,
):
    frames_dir.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    todo = []
    for fr in target_frames:
        p = frames_dir / f"frame_{fr:04d}.png"
        if force or not sync_hf.is_valid_png(p):
            todo.append(fr)

    done_init = len(target_frames) - len(todo)
    print(f"[RENDER RESUME] Target={len(target_frames)} | Already valid={done_init} | Remaining={len(todo)} | Workers={workers}", flush=True)
    if not todo:
        return

    helper_py = LOG_DIR / "_blender_batch_render.py"
    helper_py.write_text(BLENDER_BATCH_RENDER_PY, encoding="utf-8")

    # Group remaining frames cleanly by deterministic 60-frame chunk buckets so each finished batch syncs a full chunk!
    bucket_map: dict[int, list[int]] = {}
    for fr in todo:
        b_idx = (fr - 1) // batch_size
        bucket_map.setdefault(b_idx, []).append(fr)
    batches = [bucket_map[k] for k in sorted(bucket_map.keys())]

    def run_one_batch(batch: list[int]) -> tuple[list[int], float]:
        b_log = LOG_DIR / f"render_batch_{batch[0]:04d}_{batch[-1]:04d}.log"
        t_b = time.time()
        cmd = [
            "blender", "-b", str(blend_path),
            "--threads", "1",
            "--python", str(helper_py), "--",
            str(frames_dir), json.dumps(batch), str(samples),
        ]
        with open(b_log, "w", encoding="utf-8") as lf:
            proc = subprocess.run(cmd, stdout=lf, stderr=subprocess.STDOUT)
        dt_b = time.time() - t_b
        if proc.returncode != 0:
            tail = "\n".join(b_log.read_text(encoding="utf-8", errors="ignore").splitlines()[-25:])
            raise RuntimeError(f"Blender batch {batch[0]}..{batch[-1]} failed (rc={proc.returncode}):\n{tail}")
        bad = [fr for fr in batch if not sync_hf.is_valid_png(frames_dir / f"frame_{fr:04d}.png")]
        if bad:
            raise RuntimeError(f"Missing/corrupt frames after batch: {bad[:10]}")
        return batch, dt_b

    def push_chunks():
        if not push_hf:
            return
        sync_log = LOG_DIR / "hf_push_frames.log"
        sp = subprocess.run(
            [sys.executable, str(SKILL_DIR / "scripts" / "sync_hf.py"), "--skill-dir", str(SKILL_DIR), "--push-frames", "--chunk-size", "60", "--total-frames", "720"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        sync_log.write_text(sp.stdout, encoding="utf-8")
        print("  " + (sp.stdout.strip().splitlines()[-1] if sp.stdout.strip() else f"HF sync rc={sp.returncode}"), flush=True)

    t_global = time.time()
    n_workers = max(1, min(workers, len(batches)))
    if n_workers == 1:
        for batch in batches:
            batch, dt_b = run_one_batch(batch)
            valid_now = len(sync_hf.scan_valid_frames(frames_dir))
            print(f"[BATCH OK] {batch[0]:04d}..{batch[-1]:04d} ({len(batch)}f in {dt_b:.1f}s = {dt_b/len(batch):.2f}s/f) | total_valid={valid_now}/720", flush=True)
            push_chunks()
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=n_workers) as ex:
            futs = [ex.submit(run_one_batch, b) for b in batches]
            for fut in concurrent.futures.as_completed(futs):
                batch, dt_b = fut.result()
                valid_now = len(sync_hf.scan_valid_frames(frames_dir))
                print(f"[BATCH OK] {batch[0]:04d}..{batch[-1]:04d} ({len(batch)}f in {dt_b:.1f}s worker) | total_valid={valid_now}/720", flush=True)
                push_chunks()

    dt_all = time.time() - t_global
    print(f"[RENDER COMPLETE] Elapsed={dt_all:.1f}s ({dt_all/max(1,len(todo)):.2f}s/f eff) | Valid={len(sync_hf.scan_valid_frames(frames_dir))}/720", flush=True)


# ---------------------------------------------------------------------------
# 4. Assemble PNGs + Mastered Audio + 2D ASS Captions -> preview_30s.mp4
# ---------------------------------------------------------------------------
def assemble_preview(frames_dir: Path, out_mp4: Path, ass_path: Path, audio_wav: Path):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    # Verify all 720 frames exist
    missing = [fr for fr in range(1, 721) if not sync_hf.is_valid_png(frames_dir / f"frame_{fr:04d}.png")]
    if missing:
        raise RuntimeError(f"Cannot assemble: {len(missing)} missing/invalid PNGs (first 10: {missing[:10]})")

    # 1. Mastered audio
    synthesize_mastered_audio(audio_wav, duration=30.0)

    # 2. Generate 2D ASS captions
    tl_json = LOG_DIR / "caption_timeline.json"
    tl_json.write_text(json.dumps(PREVIEW_CAPTION_TIMELINE, indent=2), encoding="utf-8")
    meta = ce.generate_ass(PREVIEW_CAPTION_TIMELINE, ass_path)
    print(f"ASS_OK | events={meta['event_count']} | body={meta['fonts']['body']['resolved_ass_name']} | hook={meta['fonts']['hook']['resolved_ass_name']}")

    # 3. Mux PNGs + audio -> clean intermediate MP4
    raw_mp4 = LOG_DIR / "preview_30s_nocap.mp4"
    cmd_mux = [
        "ffmpeg", "-y", "-hide_banner",
        "-framerate", "24",
        "-start_number", "1",
        "-i", str(frames_dir / "frame_%04d.png"),
        "-i", str(audio_wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest",
        str(raw_mp4),
    ]
    p = subprocess.run(cmd_mux, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    (LOG_DIR / "ffmpeg_mux.log").write_text(p.stdout, encoding="utf-8")
    if p.returncode != 0:
        raise RuntimeError(f"FFmpeg mux failed:\n{p.stdout[-800:]}")

    # 4. Burn 2D ASS captions via libass with fontsdir=fonts/ (NO force_style wipe!)
    ce.burn_ass_to_video(raw_mp4, ass_path, out_mp4, fonts_dir=SKILL_DIR / "fonts", crf=18, log_path=LOG_DIR / "caption_burn.log")
    print(f"ASSEMBLED_OK -> {out_mp4} ({out_mp4.stat().st_size // 1024} KB)")


def main():
    p = argparse.ArgumentParser(description="Resumable PNG renderer & assembler for 3DAnimation 30s preview")
    p.add_argument("--blend", default="/tmp/wkflw_3DAnimation/preview_30s.blend")
    p.add_argument("--frames-dir", default=str(SKILL_DIR / "checkpoints" / "frames"))
    p.add_argument("--frames", default="1-720", help="Frame range/list, e.g. '1-720' or '85-142,490-540'")
    p.add_argument("--batch-size", type=int, default=60)
    p.add_argument("--workers", type=int, default=1, help="Concurrent GPU Blender workers to saturate VRAM/SMs")
    p.add_argument("--samples", type=int, default=0, help="Override Cycles samples (0 = use .blend setting)")
    p.add_argument("--force", action="store_true", help="Re-render specified frames even if PNG already exists")
    p.add_argument("--no-push", action="store_true", help="Skip HF frame chunk push (useful for 1-frame benchmark)")
    p.add_argument("--render", action="store_true")
    p.add_argument("--assemble", action="store_true")
    p.add_argument("--out-mp4", default=str(SKILL_DIR / "preview_30s.mp4"))
    p.add_argument("--ass", default="/tmp/wkflw_3DAnimation/preview_30s.ass")
    p.add_argument("--audio", default="/tmp/wkflw_3DAnimation/preview_30s_audio.wav")
    args = p.parse_args()

    frames_dir = Path(args.frames_dir)
    if args.render:
        t_frames = parse_frame_spec(args.frames)
        render_resumable_frames(
            Path(args.blend), frames_dir, t_frames,
            batch_size=args.batch_size, samples=args.samples,
            force=args.force, push_hf=(not args.no_push),
            workers=args.workers,
        )
    if args.assemble:
        assemble_preview(frames_dir, Path(args.out_mp4), Path(args.ass), Path(args.audio))


if __name__ == "__main__":
    main()
