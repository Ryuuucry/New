#!/usr/bin/env python3
"""
3DAnimation Reference Reverse-Engineering Script (Phase 1).
Supports one or more local .mp4 files or a YouTube URL (with clean bot-check abort).
Produces:
  - references/shot_map.json (merged/per-video shot boundaries, ASL, cut density, motion)
  - references/audio_dna.json (ebur128 LUFS/LRA/dBTP, >2kHz floor, stereo width, transient density, spectrum)
  - Visual inspection sheets in --out-tmp (camera_sheet*.jpg, hook_strip.jpg, style_crops.jpg)
  - Narrative timing telemetry in --out-tmp/narrative_metrics.json (via faster-whisper small CPU int8)
"""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import signal
from scipy.io import wavfile


def run_cmd(cmd, log_path=None):
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if log_path:
        Path(log_path).parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"\n$ {' '.join(cmd)}\n{proc.stdout}\n")
    return proc.returncode, proc.stdout


def ingest_input(src, dst_mp4, log_path):
    dst = Path(dst_mp4)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.startswith(("http://", "https://")):
        yt_dlp = shutil.which("yt-dlp")
        if not yt_dlp:
            raise RuntimeError("yt-dlp not found; cannot fetch URL.")
        cmd = [
            yt_dlp,
            "-f", "bestvideo[ext=mp4][vcodec^=avc1]+bestaudio[ext=m4a]/best[ext=mp4]/best",
            "--merge-output-format", "mp4",
            "-o", str(dst),
            src,
        ]
        rc, out = run_cmd(cmd, log_path)
        if rc != 0:
            low = out.lower()
            if any(k in low for k in ("sign in to confirm", "bot", "cookies", "login", "captcha", "403")):
                raise RuntimeError("YOUTUBE_BLOCKED: Bot/login wall detected. Please upload the local .mp4.")
            raise RuntimeError(f"yt-dlp failed (rc={rc}): {out[-400:]}")
        return dst
    p = Path(src).expanduser().resolve()
    if not p.exists():
        raise FileNotFoundError(f"Reference MP4 not found: {p}")
    if dst.is_symlink() or dst.exists():
        dst.unlink()
    dst.symlink_to(p)
    return dst


def ffprobe_video(mp4_path):
    cmd = [
        "ffprobe", "-v", "error",
        "-show_format", "-show_streams", "-of", "json",
        str(mp4_path),
    ]
    rc, out = run_cmd(cmd)
    if rc != 0:
        raise RuntimeError(f"ffprobe failed on {mp4_path}")
    data = json.loads(out)
    vstream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    astream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), {})
    r_fps = vstream.get("r_frame_rate", "24/1")
    num, den = (int(x) for x in r_fps.split("/")) if "/" in r_fps else (float(r_fps), 1)
    fps = num / max(den, 1)
    dur = float(data.get("format", {}).get("duration") or vstream.get("duration") or 0.0)
    return {
        "path": str(mp4_path),
        "width": int(vstream.get("width", 0)),
        "height": int(vstream.get("height", 0)),
        "fps": round(fps, 3),
        "duration": round(dur, 3),
        "vcodec": vstream.get("codec_name", ""),
        "pix_fmt": vstream.get("pix_fmt", ""),
        "acodec": astream.get("codec_name", ""),
        "sample_rate": int(astream.get("sample_rate", 0) or 0),
        "channels": int(astream.get("channels", 0) or 0),
        "bitrate_kbps": round(float(data.get("format", {}).get("bit_rate", 0)) / 1000.0, 1),
    }


def detect_shots_adaptive(mp4_path, meta, log_path):
    """
    Adaptive shot boundary detection combining:
      1) FFmpeg scdet (content cut score)
      2) OpenCV HSV histogram + downscaled luma-edge adaptive rolling-window z-score
         (catches soft dissolves & dark-on-dark cuts that static thresholds miss)
    """
    dur = meta["duration"]
    # 1. FFmpeg scdet pass (threshold 10 catches subtle cuts, filtered adaptively below)
    cmd = [
        "ffmpeg", "-hide_banner", "-i", str(mp4_path),
        "-vf", "scdet=threshold=10.0:sc_pass=0",
        "-f", "null", "-",
    ]
    _, out = run_cmd(cmd, log_path)
    scdet_events = []
    for m in re.finditer(r"lavfi\.scd\.score:\s*([0-9.]+),\s*lavfi\.scd\.time:\s*([0-9.]+)", out):
        score = float(m.group(1))
        ts = float(m.group(2))
        if ts > 0.35 and ts < dur - 0.35:
            scdet_events.append((ts, score))

    # 2. OpenCV frame-level histogram + structural delta at ~6 fps sampling
    cap = cv2.VideoCapture(str(mp4_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or meta["fps"] or 24.0
    step = max(1, int(round(fps / 6.0)))
    times, hdiffs, ldiffs, lumas, contrasts = [], [], [], [], []
    prev_hist = None
    prev_small = None
    idx = 0
    while True:
        ret = cap.grab()
        if not ret:
            break
        if idx % step == 0:
            ok, frame = cap.retrieve()
            if not ok:
                break
            t = idx / fps
            small = cv2.resize(frame, (160, 284), interpolation=cv2.INTER_AREA)
            hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
            gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.float32)
            hist = cv2.calcHist([hsv], [0, 1], None, [16, 8], [0, 180, 0, 256])
            cv2.normalize(hist, hist, 0, 1, cv2.NORM_MINMAX)
            if prev_hist is not None:
                hd = float(cv2.compareHist(prev_hist, hist, cv2.HISTCMP_BHATTACHARYYA))
                ld = float(np.mean(np.abs(gray - prev_small)) / 255.0)
            else:
                hd, ld = 0.0, 0.0
            times.append(t)
            hdiffs.append(hd)
            ldiffs.append(ld)
            lumas.append(float(np.mean(gray)))
            contrasts.append(float(np.percentile(gray, 95) - np.percentile(gray, 5)))
            prev_hist = hist
            prev_small = gray
        idx += 1
    cap.release()

    # Combine adaptive rolling window peak detection on OpenCV combined score + scdet
    combined = np.array(hdiffs) * 0.65 + np.array(ldiffs) * 1.35
    cut_candidates = []
    # High-confidence scdet cuts (score >= 16)
    for ts, sc in scdet_events:
        if sc >= 16.0:
            cut_candidates.append((ts, sc / 100.0, "scdet"))
    # Adaptive local-window spikes (catches dissolves & subtle dark cuts)
    win = 15  # ~2.5s window at 6Hz
    for i in range(2, len(combined) - 2):
        lo = max(0, i - win)
        hi = min(len(combined), i + win + 1)
        neigh = np.concatenate([combined[lo:i], combined[i + 1:hi]])
        med = float(np.median(neigh)) if len(neigh) else 0.05
        mad = float(np.median(np.abs(neigh - med))) + 1e-4
        z = (combined[i] - med) / (1.4826 * mad)
        if combined[i] >= 0.24 and z >= 4.2 and combined[i] >= combined[i - 1] and combined[i] >= combined[i + 1]:
            if 0.4 < times[i] < dur - 0.4:
                cut_candidates.append((times[i], float(combined[i]), "adaptive"))

    # Merge cuts within 0.55s of each other (keep strongest)
    cut_candidates.sort(key=lambda x: x[0])
    merged = []
    for ts, sc, src in cut_candidates:
        if merged and (ts - merged[-1][0]) < 0.55:
            if sc > merged[-1][1]:
                merged[-1] = (ts, sc, src)
        else:
            merged.append((ts, sc, src))

    boundaries = [0.0] + [round(c[0], 3) for c in merged] + [round(dur, 3)]
    # Enforce min shot duration 0.45s
    clean_b = [boundaries[0]]
    for b in boundaries[1:-1]:
        if b - clean_b[-1] >= 0.45 and (dur - b) >= 0.45:
            clean_b.append(b)
    clean_b.append(boundaries[-1])

    shots = []
    times_arr = np.array(times)
    lumas_arr = np.array(lumas)
    contr_arr = np.array(contrasts)
    ldiff_arr = np.array(ldiffs)
    for si in range(len(clean_b) - 1):
        s0, s1 = clean_b[si], clean_b[si + 1]
        mask = (times_arr >= s0) & (times_arr <= s1)
        m_luma = float(np.mean(lumas_arr[mask])) if np.any(mask) else 0.0
        m_con = float(np.mean(contr_arr[mask])) if np.any(mask) else 0.0
        # Exclude boundary frames when measuring intra-shot motion
        inner = (times_arr >= s0 + 0.2) & (times_arr <= max(s0 + 0.25, s1 - 0.2))
        m_mot = float(np.mean(ldiff_arr[inner])) if np.any(inner) else (float(np.mean(ldiff_arr[mask])) if np.any(mask) else 0.0)
        shots.append({
            "shot": si + 1,
            "start": round(s0, 3),
            "end": round(s1, 3),
            "duration": round(s1 - s0, 3),
            "mean_luma": round(m_luma, 1),
            "contrast_span": round(m_con, 1),
            "motion_delta": round(m_mot, 4),
        })

    durs = [s["duration"] for s in shots]
    # Cut density per 10s buckets
    n_bins = max(1, int(math.ceil(dur / 10.0)))
    cut_density = []
    for bi in range(n_bins):
        t0, t1 = bi * 10.0, min(dur, (bi + 1) * 10.0)
        cuts_in_bin = sum(1 for c in clean_b[1:-1] if t0 <= c < t1)
        cut_density.append({"window": f"{int(t0)}-{int(round(t1))}s", "cuts": cuts_in_bin})

    summary = {
        "shot_count": len(shots),
        "asl_sec": round(float(np.mean(durs)), 2) if durs else 0.0,
        "median_shot_sec": round(float(np.median(durs)), 2) if durs else 0.0,
        "min_shot_sec": round(float(np.min(durs)), 2) if durs else 0.0,
        "max_shot_sec": round(float(np.max(durs)), 2) if durs else 0.0,
        "cuts_per_min": round(max(0, len(shots) - 1) / max(dur / 60.0, 1e-3), 2),
        "cut_density_10s": cut_density,
    }
    return shots, summary


def grab_frame_at(cap, ts, fps):
    fnum = max(0, int(round(ts * fps)))
    cap.set(cv2.CAP_PROP_POS_FRAMES, fnum)
    ok, frame = cap.read()
    if not ok:
        return None
    return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)


def load_font(size=14):
    for fp in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def build_visual_sheets(mp4_path, meta, shots, out_dir, prefix=""):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(mp4_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or meta["fps"] or 24.0
    font = load_font(15)
    font_sm = load_font(13)

    # 1. camera_sheet*.jpg (START | MID | END per shot, max 16 shots per sheet so frames stay legible)
    cell_w, cell_h = 200, 355  # 9:16 readable tiles
    header_h = 28
    shots_per_sheet = 14
    sheet_paths = []
    # Pair 2 shots side-by-side per row -> 6 columns (S|M|E | S|M|E), 7 rows = 14 shots per sheet
    for page_idx in range(0, len(shots), shots_per_sheet):
        chunk = shots[page_idx:page_idx + shots_per_sheet]
        n_rows = math.ceil(len(chunk) / 2)
        gap_pair = 16
        canvas_w = (cell_w * 3) * 2 + gap_pair
        canvas_h = n_rows * (cell_h + header_h + 6)
        sheet = Image.new("RGB", (canvas_w, canvas_h), (14, 14, 18))
        draw = ImageDraw.Draw(sheet)

        for idx_in_chunk, s in enumerate(chunk):
            row = idx_in_chunk // 2
            col_pair = idx_in_chunk % 2
            x0 = col_pair * (cell_w * 3 + gap_pair)
            y0 = row * (cell_h + header_h + 6)
            t_start = s["start"] + min(0.12, s["duration"] * 0.12)
            t_mid = (s["start"] + s["end"]) * 0.5
            t_end = max(t_start, s["end"] - min(0.12, s["duration"] * 0.12))
            hdr = (
                f"S{s['shot']:02d} | {s['start']:.1f}-{s['end']:.1f}s ({s['duration']:.1f}s) "
                f"| L:{s['mean_luma']:.0f} C:{s['contrast_span']:.0f} M:{s['motion_delta']:.3f}"
            )
            draw.rectangle([x0, y0, x0 + cell_w * 3, y0 + header_h], fill=(28, 30, 38))
            draw.text((x0 + 6, y0 + 6), hdr, fill=(235, 240, 255), font=font_sm)
            for k, (lbl, ts) in enumerate([("START", t_start), ("MID", t_mid), ("END", t_end)]):
                rgb = grab_frame_at(cap, ts, fps)
                if rgb is None:
                    continue
                im = Image.fromarray(rgb).resize((cell_w, cell_h), Image.Resampling.LANCZOS)
                cx = x0 + k * cell_w
                cy = y0 + header_h
                sheet.paste(im, (cx, cy))
                draw.rectangle([cx + 4, cy + 4, cx + 62, cy + 22], fill=(0, 0, 0))
                draw.text((cx + 7, cy + 6), lbl, fill=(255, 220, 120), font=font_sm)

        suffix = "" if page_idx == 0 else f"_p{(page_idx // shots_per_sheet) + 1}"
        out_p = out_dir / f"{prefix}camera_sheet{suffix}.jpg"
        sheet.save(out_p, quality=88)
        sheet_paths.append(str(out_p))

    # 2. hook_strip.jpg (0.0, 0.4, 0.8, 1.4, 2.0, 3.0, 4.0, 5.0s)
    hook_ts = [0.0, 0.4, 0.8, 1.4, 2.0, 3.0, 4.0, 5.0]
    hw, hh = 240, 426
    hstrip = Image.new("RGB", (hw * 4, (hh + 26) * 2), (14, 14, 18))
    hdraw = ImageDraw.Draw(hstrip)
    for i, ts in enumerate(hook_ts):
        if ts >= meta["duration"]:
            continue
        rgb = grab_frame_at(cap, ts, fps)
        if rgb is None:
            continue
        r, c = i // 4, i % 4
        x, y = c * hw, r * (hh + 26)
        hdraw.rectangle([x, y, x + hw, y + 26], fill=(30, 32, 42))
        hdraw.text((x + 8, y + 5), f"t = {ts:.1f}s", fill=(245, 245, 255), font=font)
        hstrip.paste(Image.fromarray(rgb).resize((hw, hh), Image.Resampling.LANCZOS), (x, y + 26))
    hook_path = out_dir / f"{prefix}hook_strip.jpg"
    hstrip.save(hook_path, quality=90)

    # 3. style_crops.jpg (6 representative shots: full frame + 2x center/upper-subject + edge/rim crop)
    # Pick diverse shots across timeline with highest contrast / visual density
    ranked = sorted(shots, key=lambda s: s["contrast_span"] + s["mean_luma"] * 0.35, reverse=True)
    picked = []
    min_sep = max(5.0, meta["duration"] / 9.0)
    for s in ranked:
        if all(abs(s["start"] - p["start"]) >= min_sep for p in picked):
            picked.append(s)
        if len(picked) == 6:
            break
    picked.sort(key=lambda s: s["start"])

    cw, ch = 360, 360
    crops_img = Image.new("RGB", (cw * 3, len(picked) * (ch + 28)), (12, 12, 16))
    cdraw = ImageDraw.Draw(crops_img)
    palette_samples = []
    luma_vals, sat_vals, clip_hi_vals, clip_lo_vals = [], [], [], []

    for ri, s in enumerate(picked):
        ts = (s["start"] + s["end"]) * 0.5
        rgb = grab_frame_at(cap, ts, fps)
        if rgb is None:
            continue
        H, W, _ = rgb.shape
        y0 = ri * (ch + 28)
        cdraw.rectangle([0, y0, cw * 3, y0 + 28], fill=(28, 30, 40))
        cdraw.text(
            (8, y0 + 6),
            f"Shot S{s['shot']:02d} @ {ts:.1f}s | Full Context  |  2x Subject/Material Crop  |  2x Rim/Atmosphere/BG Crop",
            fill=(240, 244, 255), font=font,
        )
        # Col 0: letterboxed full frame
        full_im = Image.fromarray(rgb)
        full_im.thumbnail((cw, ch), Image.Resampling.LANCZOS)
        bg = Image.new("RGB", (cw, ch), (10, 10, 14))
        bg.paste(full_im, ((cw - full_im.width) // 2, (ch - full_im.height) // 2))
        crops_img.paste(bg, (0, y0 + 28))

        # Col 1: 2x center-upper crop (face/torso/material/speculars)
        box1 = rgb[int(H * 0.16):int(H * 0.58), int(W * 0.12):int(W * 0.88)]
        im1 = Image.fromarray(box1).resize((cw, ch), Image.Resampling.LANCZOS)
        crops_img.paste(im1, (cw, y0 + 28))

        # Col 2: 2x lower/rim/environment crop (shadows/VFX/background texture)
        box2 = rgb[int(H * 0.45):int(H * 0.88), int(W * 0.12):int(W * 0.88)]
        im2 = Image.fromarray(box2).resize((cw, ch), Image.Resampling.LANCZOS)
        crops_img.paste(im2, (cw * 2, y0 + 28))

    crops_path = out_dir / f"{prefix}style_crops.jpg"
    crops_img.save(crops_path, quality=92)

    # 4. Global Color & Luma Statistics across all shot midpoints
    for s in shots:
        rgb = grab_frame_at(cap, (s["start"] + s["end"]) * 0.5, fps)
        if rgb is None:
            continue
        small = cv2.resize(rgb, (90, 160), interpolation=cv2.INTER_AREA)
        palette_samples.append(small.reshape(-1, 3))
        hsv = cv2.cvtColor(small, cv2.COLOR_RGB2HSV)
        gray = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY)
        luma_vals.append(float(np.mean(gray)))
        sat_vals.append(float(np.mean(hsv[:, :, 1])))
        clip_hi_vals.append(float(np.mean(gray >= 250) * 100.0))
        clip_lo_vals.append(float(np.mean(gray <= 5) * 100.0))
    cap.release()

    # Dominant palette via OpenCV k-means (8 clusters)
    all_px = np.vstack(palette_samples).astype(np.float32) if palette_samples else np.zeros((10, 3), dtype=np.float32)
    if len(all_px) > 60000:
        idx = np.random.default_rng(42).choice(len(all_px), 60000, replace=False)
        all_px = all_px[idx]
    K = 8
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 25, 1.0)
    _, labels, centers = cv2.kmeans(all_px, K, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.flatten(), minlength=K)
    order = np.argsort(-counts)
    palette = []
    total_px = float(len(labels))
    for ci in order:
        r, g, b = [int(round(v)) for v in centers[ci]]
        palette.append({
            "hex": f"#{r:02X}{g:02X}{b:02X}",
            "rgb": [r, g, b],
            "pct": round(100.0 * counts[ci] / max(total_px, 1.0), 1),
        })

    visual_stats = {
        "mean_luma": round(float(np.mean(luma_vals)), 1) if luma_vals else 0.0,
        "luma_std": round(float(np.std(luma_vals)), 1) if luma_vals else 0.0,
        "mean_contrast_span": round(float(np.mean([s["contrast_span"] for s in shots])), 1) if shots else 0.0,
        "mean_saturation": round(float(np.mean(sat_vals)), 1) if sat_vals else 0.0,
        "highlight_clip_pct": round(float(np.mean(clip_hi_vals)), 2) if clip_hi_vals else 0.0,
        "shadow_clip_pct": round(float(np.mean(clip_lo_vals)), 2) if clip_lo_vals else 0.0,
        "dominant_palette": palette,
        "sheets": {
            "camera_sheets": sheet_paths,
            "hook_strip": str(hook_path),
            "style_crops": str(crops_path),
        },
    }
    return visual_stats


def analyze_audio(mp4_path, tmp_dir, log_path):
    wav_path = Path(tmp_dir) / f"{Path(mp4_path).stem}_audio.wav"
    cmd = ["ffmpeg", "-y", "-i", str(mp4_path), "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(wav_path)]
    rc, _ = run_cmd(cmd, log_path)
    if rc != 0 or not wav_path.exists():
        return {"present": False}

    # 1. FFmpeg ebur128 loudness
    cmd_eb = [
        "ffmpeg", "-hide_banner", "-i", str(wav_path),
        "-af", "ebur128=peak=true", "-f", "null", "-",
    ]
    _, eb_out = run_cmd(cmd_eb, log_path)
    def grab_re(pat, default=None):
        ms = re.findall(pat, eb_out)
        return float(ms[-1]) if ms else default

    lufs = grab_re(r"I:\s*(-?[0-9.]+)\s*LUFS")
    lra = grab_re(r"LRA:\s*([0-9.]+)\s*LU")
    dbtp = grab_re(r"Peak:\s*(-?[0-9.]+)\s*dBFS")

    sr, data = wavfile.read(str(wav_path))
    x = data.astype(np.float32) / 32768.0
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    L, R = x[:, 0], x[:, 1]
    mono = 0.5 * (L + R)
    side = 0.5 * (L - R)

    # Stereo width
    mid_rms = float(np.sqrt(np.mean(mono ** 2)) + 1e-12)
    side_rms = float(np.sqrt(np.mean(side ** 2)) + 1e-12)
    stereo_width = round(side_rms / mid_rms, 3)
    corr = float(np.corrcoef(L, R)[0, 1]) if np.std(L) > 1e-6 and np.std(R) > 1e-6 else 1.0

    # Quiet/pause floor (>2 kHz band dBFS in quietest 15% of 200ms frames)
    sos_hp = signal.butter(4, 2000.0, btype="highpass", fs=sr, output="sos")
    hf = signal.sosfilt(sos_hp, mono)
    hop = int(0.2 * sr)
    n_fr = len(mono) // hop
    full_rms = np.array([np.sqrt(np.mean(mono[i * hop:(i + 1) * hop] ** 2)) + 1e-12 for i in range(n_fr)])
    hf_rms = np.array([np.sqrt(np.mean(hf[i * hop:(i + 1) * hop] ** 2)) + 1e-12 for i in range(n_fr)])
    quiet_k = max(1, int(0.15 * n_fr))
    quiet_idx = np.argsort(full_rms)[:quiet_k]
    pause_hf_dbfs = round(float(20.0 * np.log10(np.median(hf_rms[quiet_idx]) + 1e-12)), 1)
    overall_hf_dbfs = round(float(20.0 * np.log10(np.median(hf_rms) + 1e-12)), 1)

    # Spectral bands (Welch PSD)
    freqs, psd = signal.welch(mono, fs=sr, nperseg=4096)
    total_p = float(np.sum(psd) + 1e-18)
    def band_pct(f0, f1):
        m = (freqs >= f0) & (freqs < f1)
        return round(100.0 * float(np.sum(psd[m])) / total_p, 1)

    bands = {
        "sub_20_100Hz_pct": band_pct(20, 100),
        "bass_100_300Hz_pct": band_pct(100, 300),
        "low_mid_300_1000Hz_pct": band_pct(300, 1000),
        "high_mid_1000_3500Hz_pct": band_pct(1000, 3500),
        "presence_3500_8000Hz_pct": band_pct(3500, 8000),
        "air_8000_20000Hz_pct": band_pct(8000, 20000),
    }

    # SFX / transient hit density per 10s (onset flux in sub+low+broadband)
    win_50 = int(0.05 * sr)
    env = np.array([np.sqrt(np.mean(mono[i * win_50:(i + 1) * win_50] ** 2)) for i in range(len(mono) // win_50)])
    d_env = np.maximum(0.0, np.diff(env, prepend=env[0]))
    thr = float(np.median(d_env) + 3.5 * (np.percentile(d_env, 75) - np.percentile(d_env, 25) + 1e-5))
    peaks, _ = signal.find_peaks(d_env, height=thr, distance=int(0.45 / 0.05))
    dur_sec = len(mono) / float(sr)
    sfx_per_10s = round(len(peaks) / max(dur_sec / 10.0, 1e-3), 2)

    # Music bed heuristic: check energy floor during pauses + harmonicity in 60-500 Hz
    pause_full_dbfs = round(float(20.0 * np.log10(np.median(full_rms[quiet_idx]) + 1e-12)), 1)
    music_likely = bool(pause_full_dbfs > -42.0 and (bands["sub_20_100Hz_pct"] + bands["bass_100_300Hz_pct"]) > 18.0)

    return {
        "present": True,
        "wav_path": str(wav_path),
        "duration_sec": round(dur_sec, 2),
        "lufs": lufs,
        "lra_lu": lra,
        "true_peak_dbtp": dbtp,
        "pause_floor_full_dbfs": pause_full_dbfs,
        "pause_floor_gt2khz_dbfs": pause_hf_dbfs,
        "median_gt2khz_dbfs": overall_hf_dbfs,
        "stereo_width_side_mid": stereo_width,
        "stereo_correlation": round(corr, 3),
        "transient_hits_per_10s": sfx_per_10s,
        "total_transients": int(len(peaks)),
        "spectral_bands": bands,
        "music_bed_detected": music_likely,
    }


def analyze_narrative_whisper(wav_path, shots, dur_sec):
    from faster_whisper import WhisperModel
    # Load WAV with scipy and resample 48kHz -> 16kHz float32 mono to bypass PyAV compatibility issues
    sr, data = wavfile.read(str(wav_path))
    x = data.astype(np.float32) / 32768.0
    if x.ndim == 2:
        x = x.mean(axis=1)
    if sr != 16000:
        g = math.gcd(sr, 16000)
        x = signal.resample_poly(x, 16000 // g, sr // g).astype(np.float32)
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segments_gen, info = model.transcribe(x, word_timestamps=True, vad_filter=True)
    segments = []
    words = []
    for seg in segments_gen:
        seg_words = []
        for w in (seg.words or []):
            wd = {"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)}
            seg_words.append(wd)
            words.append(wd)
        segments.append({
            "start": round(seg.start, 3),
            "end": round(seg.end, 3),
            "text": seg.text.strip(),
            "word_count": len(seg_words),
        })

    # Sentence splitting for length distribution
    full_text = " ".join(s["text"] for s in segments)
    sents = [x.strip() for x in re.split(r"[.!?]+", full_text) if x.strip()]
    sent_lens = [len(s.split()) for s in sents]

    # Inter-word pauses > 0.25s
    pauses = []
    for i in range(1, len(words)):
        gap = words[i]["start"] - words[i - 1]["end"]
        if gap >= 0.25:
            pauses.append({"at": words[i - 1]["end"], "gap_sec": round(gap, 3)})

    # Visual-to-word reveal alignment: distance from each shot cut to nearest word onset
    word_starts = np.array([w["start"] for w in words]) if words else np.array([])
    cut_deltas_ms = []
    for s in shots[1:]:
        if len(word_starts):
            d = float(np.min(np.abs(word_starts - s["start"]))) * 1000.0
            cut_deltas_ms.append(round(d, 1))

    # Pacing curve (WPM per 15s block)
    wpm_curve = []
    n_blk = max(1, int(math.ceil(dur_sec / 15.0)))
    for bi in range(n_blk):
        t0, t1 = bi * 15.0, min(dur_sec, (bi + 1) * 15.0)
        wc = sum(1 for w in words if t0 <= w["start"] < t1)
        wpm_curve.append({"window": f"{int(t0)}-{int(round(t1))}s", "wpm": round(wc / max((t1 - t0) / 60.0, 1e-3), 1)})

    return {
        "language": info.language,
        "total_words": len(words),
        "overall_wpm": round(len(words) / max(dur_sec / 60.0, 1e-3), 1),
        "sentence_count": len(sent_lens),
        "avg_sentence_words": round(float(np.mean(sent_lens)), 2) if sent_lens else 0.0,
        "median_sentence_words": round(float(np.median(sent_lens)), 1) if sent_lens else 0.0,
        "short_punch_pct_le6w": round(100.0 * sum(1 for n in sent_lens if n <= 6) / max(len(sent_lens), 1), 1),
        "pause_count_ge250ms": len(pauses),
        "median_cut_to_word_ms": round(float(np.median(cut_deltas_ms)), 1) if cut_deltas_ms else None,
        "pct_cuts_within_200ms": round(100.0 * sum(1 for d in cut_deltas_ms if d <= 200.0) / max(len(cut_deltas_ms), 1), 1),
        "wpm_curve_15s": wpm_curve,
        "segments_internal_only": segments,
    }


def main():
    p = argparse.ArgumentParser(description="Analyze reference video(s) for 3DAnimation workflow.")
    p.add_argument("--inputs", nargs="+", required=True, help="One or more local .mp4 paths or YouTube URLs")
    p.add_argument("--labels", nargs="*", default=[], help="Optional short labels matching --inputs")
    p.add_argument("--out-ref-dir", required=True, help="Skill references/ directory")
    p.add_argument("--out-tmp", required=True, help="Scratch directory (/tmp/wkflw_3DAnimation)")
    p.add_argument("--skip-whisper", action="store_true")
    args = p.parse_args()

    out_ref = Path(args.out_ref_dir)
    out_tmp = Path(args.out_tmp)
    out_ref.mkdir(parents=True, exist_ok=True)
    out_tmp.mkdir(parents=True, exist_ok=True)
    log_path = out_tmp / "analyze_ref.log"

    shot_map_all = {"videos": {}, "combined_targets": {}}
    audio_dna_all = {"videos": {}, "combined_targets": {}}
    narrative_all = {"videos": {}}

    for idx, src in enumerate(args.inputs):
        label = args.labels[idx] if idx < len(args.labels) else f"ref{idx + 1}"
        dst_mp4 = out_tmp / f"ref_{label}.mp4"
        mp4 = ingest_input(src, dst_mp4, log_path)
        if idx == 0:
            primary_link = out_tmp / "ref.mp4"
            if primary_link.is_symlink() or primary_link.exists():
                primary_link.unlink()
            primary_link.symlink_to(mp4.resolve())

        meta = ffprobe_video(mp4)
        shots, s_sum = detect_shots_adaptive(mp4, meta, log_path)
        prefix = "" if len(args.inputs) == 1 else f"{label}_"
        vis = build_visual_sheets(mp4, meta, shots, out_tmp, prefix=prefix)
        aud = analyze_audio(mp4, out_tmp, log_path)

        nar = None
        if not args.skip_whisper and aud.get("present"):
            nar = analyze_narrative_whisper(aud["wav_path"], shots, meta["duration"])
            narrative_all["videos"][label] = nar

        shot_map_all["videos"][label] = {
            "meta": meta,
            "summary": s_sum,
            "visual_stats": vis,
            "shots": shots,
        }
        aud_clean = {k: v for k, v in aud.items() if k != "wav_path"}
        audio_dna_all["videos"][label] = aud_clean

        print(
            f"[{label}] {meta['width']}x{meta['height']}@{meta['fps']}fps {meta['duration']}s | "
            f"shots={s_sum['shot_count']} ASL={s_sum['asl_sec']}s (min={s_sum['min_shot_sec']} max={s_sum['max_shot_sec']}) | "
            f"luma={vis['mean_luma']} contrast={vis['mean_contrast_span']} | "
            f"LUFS={aud_clean.get('lufs')} >2kHz={aud_clean.get('pause_floor_gt2khz_dbfs')}dBFS"
        )

    # Compute combined cross-video targets
    vids = list(shot_map_all["videos"].values())
    all_shots = [s for v in vids for s in v["shots"]]
    shot_map_all["combined_targets"] = {
        "resolution": f"{vids[0]['meta']['width']}x{vids[0]['meta']['height']}",
        "fps": vids[0]["meta"]["fps"],
        "total_ref_shots": len(all_shots),
        "asl_sec": round(float(np.mean([s["duration"] for s in all_shots])), 2),
        "median_shot_sec": round(float(np.median([s["duration"] for s in all_shots])), 2),
        "min_shot_sec": round(float(np.min([s["duration"] for s in all_shots])), 2),
        "max_shot_sec": round(float(np.max([s["duration"] for s in all_shots])), 2),
        "mean_luma": round(float(np.mean([v["visual_stats"]["mean_luma"] for v in vids])), 1),
        "mean_contrast_span": round(float(np.mean([v["visual_stats"]["mean_contrast_span"] for v in vids])), 1),
        "mean_saturation": round(float(np.mean([v["visual_stats"]["mean_saturation"] for v in vids])), 1),
    }
    auds = [v for v in audio_dna_all["videos"].values() if v.get("present")]
    if auds:
        audio_dna_all["combined_targets"] = {
            "lufs": round(float(np.mean([a["lufs"] for a in auds if a.get("lufs") is not None])), 1),
            "lra_lu": round(float(np.mean([a["lra_lu"] for a in auds if a.get("lra_lu") is not None])), 1),
            "true_peak_dbtp": round(float(np.max([a["true_peak_dbtp"] for a in auds if a.get("true_peak_dbtp") is not None])), 1),
            "pause_floor_gt2khz_dbfs": round(float(np.mean([a["pause_floor_gt2khz_dbfs"] for a in auds])), 1),
            "stereo_width_side_mid": round(float(np.mean([a["stereo_width_side_mid"] for a in auds])), 3),
            "transient_hits_per_10s": round(float(np.mean([a["transient_hits_per_10s"] for a in auds])), 2),
            "music_bed_detected": any(a["music_bed_detected"] for a in auds),
        }

    (out_ref / "shot_map.json").write_text(json.dumps(shot_map_all, indent=2), encoding="utf-8")
    (out_ref / "audio_dna.json").write_text(json.dumps(audio_dna_all, indent=2), encoding="utf-8")
    (out_tmp / "narrative_metrics.json").write_text(json.dumps(narrative_all, indent=2), encoding="utf-8")
    print(f"Wrote {out_ref / 'shot_map.json'}, {out_ref / 'audio_dna.json'}, and visual sheets in {out_tmp}")


if __name__ == "__main__":
    main()
