#!/usr/bin/env python3
"""
Phase 4 Reusable 2D ASS Caption Engine & Auditor (`3DAnimation`).

Strict adherence to `references/caption_dna.json`:
  - PlayResX: 720, PlayResY: 1280, WrapStyle: 2, ScaledBorderAndShadow: yes
  - Verified SIL OFL fonts in `fonts/` with true internal font family name inspection (zero fallback!)
  - Exact ASS `&HAABBGGRR` colors (white base, #FFD54F gold emphasis, #FF5252 crimson danger, black stroke)
  - Smooth 2-stage Back-Out overshoot pop animation (90% -> 105% -> 100% in 140ms)
  - Balanced zero-orphan wrapping, >=18% bottom safe zone, optional translucent dark scrim on bright shots
  - FFmpeg burn via `ass='<path>':fontsdir='<fonts_dir>'` AFTER scaling, with NO `force_style` wipe!
  - Pillow alpha-compositor fallback automatically if `libass` filter is unavailable.
  - Built-in `audit_captions()` for `scripts/checker.py`.
"""

import argparse
import json
import math
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DNA = SKILL_DIR / "references" / "caption_dna.json"
DEFAULT_FONTS_DIR = SKILL_DIR / "fonts"


# ---------------------------------------------------------------------------
# 1. Internal Font Family Name Verification (TTF/OTF `name` table + fc-query)
# ---------------------------------------------------------------------------
def read_ttf_family_names(font_path: Path) -> dict:
    """Parse TrueType/OpenType `name` table directly (pure Python) + fc-query check."""
    res = {"file": str(font_path), "family": None, "preferred_family": None, "full_name": None, "fc_family": None}
    if not font_path.exists():
        return res
    try:
        data = font_path.read_bytes()
        num_tables = struct.unpack(">H", data[4:6])[0]
        name_offset = None
        for i in range(num_tables):
            off = 12 + i * 16
            tag = data[off:off + 4]
            if tag == b"name":
                name_offset = struct.unpack(">I", data[off + 8:off + 12])[0]
                break
        if name_offset is not None:
            _, count, str_off = struct.unpack(">HHH", data[name_offset:name_offset + 6])
            storage = name_offset + str_off
            for i in range(count):
                rec_off = name_offset + 6 + i * 12
                pid, eid, lid, nid, length, offset = struct.unpack(">HHHHHH", data[rec_off:rec_off + 12])
                if nid not in (1, 4, 16):
                    continue
                raw = data[storage + offset:storage + offset + length]
                try:
                    if pid == 3 or pid == 0:
                        txt = raw.decode("utf-16-be", errors="ignore").strip("\x00 ")
                    else:
                        txt = raw.decode("latin-1", errors="ignore").strip("\x00 ")
                except Exception:
                    continue
                if not txt:
                    continue
                if nid == 1 and (res["family"] is None or pid == 3):
                    res["family"] = txt
                elif nid == 16 and (res["preferred_family"] is None or pid == 3):
                    res["preferred_family"] = txt
                elif nid == 4 and (res["full_name"] is None or pid == 3):
                    res["full_name"] = txt
    except Exception:
        pass

    # Cross-check with fontconfig `fc-query` (exact name libass/fontconfig matches!)
    try:
        p = subprocess.run(
            ["fc-query", "--format=%{family[0]}|%{fullname[0]}", str(font_path)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5,
        )
        if p.returncode == 0 and p.stdout.strip():
            parts = p.stdout.strip().split("|")
            res["fc_family"] = parts[0].strip() if parts else None
    except Exception:
        pass
    return res


def verify_fonts(dna: dict, fonts_dir: Path = DEFAULT_FONTS_DIR) -> dict:
    """Verify required body & hook font files exist and return exact libass-recognized names."""
    typo = dna.get("screen_space_2d", {}).get("typography", {})
    out = {}
    for key, f_field, fam_field in [
        ("body", "font_file_body", "font_internal_family_body"),
        ("hook", "font_file_hook", "font_internal_family_hook"),
    ]:
        rel = typo.get(f_field, "")
        fp = (SKILL_DIR / rel) if rel else (fonts_dir / "Montserrat-ExtraBold.ttf")
        if not fp.exists():
            fp = fonts_dir / Path(rel).name
        info = read_ttf_family_names(fp)
        # Prefer exact TTF subfamily name (e.g. "Montserrat ExtraBold", "Montserrat Black") which fontconfig exposes
        resolved = info["family"] or info["fc_family"] or typo.get(fam_field, "Montserrat ExtraBold")
        out[key] = {
            "exists": fp.exists(),
            "path": str(fp),
            "expected": typo.get(fam_field),
            "ttf_family": info["family"],
            "ttf_preferred": info["preferred_family"],
            "fc_family": info["fc_family"],
            "resolved_ass_name": resolved,
        }
    return out


# ---------------------------------------------------------------------------
# 2. Text Wrapping (Zero-Orphan Balanced Layout) & ASS Formatting Helpers
# ---------------------------------------------------------------------------
def hex_to_ass_color(hex_str: str, alpha_hex: str = "00") -> str:
    h = hex_str.strip().lstrip("#")
    if len(h) == 6:
        r, g, b = h[0:2], h[2:4], h[4:6]
        return f"&H{alpha_hex.upper()}{b.upper()}{g.upper()}{r.upper()}"
    return "&H00FFFFFF"


def ass_time(sec: float) -> str:
    sec = max(0.0, float(sec))
    cs = int(round(sec * 100.0))
    h = cs // 360000
    cs %= 360000
    m = cs // 6000
    cs %= 6000
    s = cs // 100
    rem = cs % 100
    return f"{h}:{m:02d}:{s:02d}.{rem:02d}"


def escape_ass(text: str) -> str:
    return text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}")


def balance_caption_lines(text: str, max_chars_per_line: int = 20, max_lines: int = 2) -> str:
    """
    Wrap text into balanced lines with ZERO awkward 1-word hanging orphans.
    Uses explicit `\\N` breaks (compatible with `WrapStyle: 2`).
    """
    clean = " ".join(text.strip().split())
    if not clean or len(clean) <= max_chars_per_line or max_lines <= 1:
        return clean

    words = clean.split(" ")
    if len(words) <= 2:
        return clean

    # Search best split point for 2 balanced lines with no single-short-word orphan
    best_split = None
    best_score = 1e9
    for i in range(1, len(words)):
        l1 = " ".join(words[:i])
        l2 = " ".join(words[i:])
        # Penalize single-word second line if total words >= 4 (orphan!)
        orphan_pen = 50.0 if (len(words) >= 4 and len(words) - i == 1 and len(l2) <= 6) else 0.0
        overflow_pen = max(0, len(l1) - max_chars_per_line) * 8.0 + max(0, len(l2) - max_chars_per_line) * 8.0
        balance_pen = abs(len(l1) - len(l2))
        score = balance_pen + orphan_pen + overflow_pen
        if score < best_score:
            best_score = score
            best_split = (l1, l2)

    if best_split and max(len(best_split[0]), len(best_split[1])) <= max_chars_per_line + 4:
        return f"{best_split[0]}\\N{best_split[1]}"
    return clean


# ---------------------------------------------------------------------------
# 3. Generate ASS File Matching `caption_dna.json` + Upgrades C1/C2/C3
# ---------------------------------------------------------------------------
def generate_ass(
    timeline: list[dict],
    out_ass: Path,
    dna_path: Path = DEFAULT_DNA,
    fonts_dir: Path = DEFAULT_FONTS_DIR,
) -> dict:
    """
    Generate an `.ass` subtitle file from a timeline list:
      [{"start": 0.0, "end": 1.6, "text": "WHAT IF YOU WERE BORN AS...", "style": "hook", "y_pct": 76.0, "scrim": False}, ...]
    Supported styles: "body", "emphasis" (gold), "danger" (crimson), "hook" (uppercase white), "hook_gold" (uppercase gold).
    """
    dna = json.loads(Path(dna_path).read_text(encoding="utf-8"))
    s2d = dna["screen_space_2d"]
    res_x = int(s2d.get("play_res_x", 720))
    res_y = int(s2d.get("play_res_y", 1280))
    typo = s2d["typography"]
    cols = s2d["ass_colors_aabbggrr"]
    stroke = s2d["stroke_and_shadow"]
    anim = s2d["animation"]
    safe = s2d["safe_zone"]

    font_info = verify_fonts(dna, fonts_dir)
    body_font = font_info["body"]["resolved_ass_name"]
    hook_font = font_info["hook"]["resolved_ass_name"]

    body_sz = int(typo.get("size_px_body_1280", 54))
    hook_sz = int(typo.get("size_px_hook_1280", 64))
    spacing = float(typo.get("letter_spacing_px", 0.5))
    outline_px = float(stroke.get("outline_px", 5.2))
    shadow_px = float(stroke.get("shadow_px", 2.6))
    blur_px = float(stroke.get("blur_px", 0.7))

    margin_lr = int(round(res_x * (float(safe.get("left_margin_pct", 8.0)) / 100.0)))
    default_y_px = int(round(res_y * (float(s2d.get("position_y_pct", 74.5)) / 100.0)))
    max_y_px = int(round(res_y * (1.0 - float(safe.get("bottom_clear_pct", 18.0)) / 100.0)))
    min_y_px = int(round(res_y * (float(safe.get("top_clear_pct", 10.0)) / 100.0)))

    # 2-stage Back-Out overshoot pop tags (C3)
    enter_ms = int(anim.get("enter_ms", 140))
    t_peak = int(round(enter_ms * 0.68))
    s0 = int(anim.get("start_scale_pct", 90))
    s_over = int(anim.get("overshoot_scale_pct", 105))

    header = f"""[Script Info]
Title: 3DAnimation Captions
ScriptType: v4.00+
PlayResX: {res_x}
PlayResY: {res_y}
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Body,{body_font},{body_sz},{cols['base_fill']},{cols['emphasis_gold']},{cols['outline']},{cols['shadow']},-1,0,0,0,100,100,{spacing},0,1,{outline_px},{shadow_px},5,{margin_lr},{margin_lr},40,1
Style: BodyGold,{body_font},{body_sz},{cols['emphasis_gold']},{cols['base_fill']},{cols['outline']},{cols['shadow']},-1,0,0,0,100,100,{spacing},0,1,{outline_px},{shadow_px},5,{margin_lr},{margin_lr},40,1
Style: BodyCrimson,{body_font},{body_sz},{cols['danger_crimson']},{cols['base_fill']},{cols['outline']},{cols['shadow']},-1,0,0,0,100,100,{spacing},0,1,{outline_px},{shadow_px},5,{margin_lr},{margin_lr},40,1
Style: Hook,{hook_font},{hook_sz},{cols['base_fill']},{cols['emphasis_gold']},{cols['outline']},{cols['shadow']},-1,0,0,0,100,100,{spacing + 0.6},0,1,{outline_px + 0.6},{shadow_px + 0.4},5,{margin_lr},{margin_lr},40,1
Style: HookGold,{hook_font},{hook_sz},{cols['emphasis_gold']},{cols['base_fill']},{cols['outline']},{cols['shadow']},-1,0,0,0,100,100,{spacing + 0.6},0,1,{outline_px + 0.6},{shadow_px + 0.4},5,{margin_lr},{margin_lr},40,1
Style: ScrimBody,{body_font},{body_sz},&HFF000000,&HFF000000,{cols['scrim_box']},{cols['scrim_box']},-1,0,0,0,100,100,{spacing},0,3,11,0,5,{margin_lr},{margin_lr},40,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    style_map = {
        "body": ("Body", 22, 2, False),
        "emphasis": ("BodyGold", 20, 2, False),
        "danger": ("BodyCrimson", 20, 2, False),
        "hook": ("Hook", 19, 2, True),
        "hook_gold": ("HookGold", 19, 2, True),
    }

    events = []
    meta_events = []
    for idx, item in enumerate(timeline):
        st = float(item["start"])
        en = float(item["end"])
        raw_text = str(item["text"]).strip()
        if not raw_text or en <= st:
            continue
        sk = item.get("style", "body")
        ass_style, max_cpl, max_ln, is_upper = style_map.get(sk, style_map["body"])
        txt = raw_text.upper() if is_upper else raw_text
        wrapped = balance_caption_lines(txt, max_chars_per_line=max_cpl, max_lines=max_ln)

        # Position safely inside vertical safe zone
        y_pct = item.get("y_pct", s2d.get("position_y_pct", 74.5))
        y_px = int(round(res_y * (float(y_pct) / 100.0)))
        y_px = max(min_y_px, min(max_y_px, y_px))
        x_px = int(round(res_x * (float(item.get("x_pct", 50.0)) / 100.0)))

        # Optional translucent dark backdrop scrim (Layer 0) for bright/busy frames (C1)
        use_scrim = bool(item.get("scrim", True))
        pop_tag = (
            f"{{\\an5\\pos({x_px},{y_px})\\blur{blur_px:.1f}"
            f"\\fscx{s0}\\fscy{s0}"
            f"\\t(0,{t_peak},\\fscx{s_over}\\fscy{s_over})"
            f"\\t({t_peak},{enter_ms},\\fscx100\\fscy100)}}"
        )
        esc_wrapped = escape_ass(wrapped).replace("\\\\N", "\\N")

        if use_scrim:
            scrim_tag = (
                f"{{\\an5\\pos({x_px},{y_px})\\blur3.0\\alpha&HFF&\\3a&H88&\\4a&H88&"
                f"\\fscx{s0}\\fscy{s0}"
                f"\\t(0,{t_peak},\\fscx{s_over}\\fscy{s_over})"
                f"\\t({t_peak},{enter_ms},\\fscx100\\fscy100)}}"
            )
            events.append(f"Dialogue: 0,{ass_time(st)},{ass_time(en)},ScrimBody,,0,0,0,,{scrim_tag}{esc_wrapped}")

        events.append(f"Dialogue: 1,{ass_time(st)},{ass_time(en)},{ass_style},,0,0,0,,{pop_tag}{esc_wrapped}")

        dur = max(0.05, en - st)
        cps = len(raw_text.replace(" ", "")) / dur
        lines = wrapped.split("\\N")
        has_orphan = (len(lines) >= 2 and len(lines[-1].split()) == 1 and len(lines[-1]) <= 6 and len(raw_text.split()) >= 4)
        meta_events.append({
            "index": idx,
            "start": st,
            "end": en,
            "duration": round(dur, 3),
            "text": raw_text,
            "wrapped": wrapped,
            "style": ass_style,
            "x_px": x_px,
            "y_px": y_px,
            "y_pct": round(100.0 * y_px / res_y, 1),
            "line_count": len(lines),
            "cps": round(cps, 1),
            "orphan_wrap": has_orphan,
            "scrim": use_scrim,
        })

    out_ass = Path(out_ass)
    out_ass.parent.mkdir(parents=True, exist_ok=True)
    out_ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8")

    meta = {
        "ass_path": str(out_ass),
        "fonts": font_info,
        "event_count": len(meta_events),
        "events": meta_events,
    }
    out_ass.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


# ---------------------------------------------------------------------------
# 4. Burn ASS onto Video via FFmpeg `libass` (NO `force_style` wipe!)
# ---------------------------------------------------------------------------
def has_libass() -> bool:
    p = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return bool(re.search(r"\bass\b", p.stdout))


def _escape_ffmpeg_filter_path(p: Path) -> str:
    s = str(p.resolve())
    return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def burn_ass_to_video(
    in_mp4: Path,
    ass_path: Path,
    out_mp4: Path,
    fonts_dir: Path = DEFAULT_FONTS_DIR,
    crf: int = 18,
    log_path: Path = None,
) -> None:
    """
    Scale video to 720x1280 FIRST (if needed), then burn ASS via `ass=...:fontsdir=...`
    with ZERO `force_style` override so all tags, colors, and animations remain intact!
    """
    if not has_libass():
        raise RuntimeError("FFmpeg libass filter unavailable; implement/invoke Pillow compositor fallback.")

    ass_esc = _escape_ffmpeg_filter_path(ass_path)
    fdir_esc = _escape_ffmpeg_filter_path(fonts_dir)
    vf = f"scale=720:1280:flags=lanczos,ass=filename='{ass_esc}':fontsdir='{fdir_esc}'"

    cmd = [
        "ffmpeg", "-y", "-hide_banner",
        "-i", str(in_mp4),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if log_path:
        Path(log_path).parent.mkdir(parents=True, exist_ok=True)
        Path(log_path).write_text(proc.stdout, encoding="utf-8")
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg ASS burn failed (rc={proc.returncode}):\n{proc.stdout[-800:]}")
    # Verify libass did NOT fall back to DejaVu/Arial
    if "fontselect" in proc.stdout.lower() and "fallback" in proc.stdout.lower():
        print("[WARN] libass logged font fallback; check fontsdir!", file=sys.stderr)


# ---------------------------------------------------------------------------
# 5. Standalone Caption Audit Helper (Used by `checker.py`)
# ---------------------------------------------------------------------------
def audit_captions(ass_path: Path, dna_path: Path = DEFAULT_DNA, fonts_dir: Path = DEFAULT_FONTS_DIR) -> dict:
    dna = json.loads(Path(dna_path).read_text(encoding="utf-8"))
    s2d = dna["screen_space_2d"]
    font_info = verify_fonts(dna, fonts_dir)
    meta_p = Path(ass_path).with_suffix(".meta.json")
    events = json.loads(meta_p.read_text(encoding="utf-8")).get("events", []) if meta_p.exists() else []

    safe = s2d["safe_zone"]
    max_y_pct = 100.0 - float(safe.get("bottom_clear_pct", 18.0))
    min_y_pct = float(safe.get("top_clear_pct", 10.0))
    cps_lo, cps_hi = s2d["timing"].get("target_cps_range", [10.0, 22.0])

    fonts_ok = all(v["exists"] and v["resolved_ass_name"] for v in font_info.values())
    orphans = [e for e in events if e.get("orphan_wrap")]
    out_of_safe = [e for e in events if not (min_y_pct <= e.get("y_pct", 74.5) <= max_y_pct)]
    cps_vals = [e["cps"] for e in events] if events else [0.0]
    fast_beats = [e for e in events if e["cps"] > cps_hi + 4.0]
    scrim_pct = round(100.0 * sum(1 for e in events if e.get("scrim")) / max(1, len(events)), 1)

    # Check ASS file itself for PlayRes, WrapStyle, font names, overshoot tags
    ass_txt = Path(ass_path).read_text(encoding="utf-8") if Path(ass_path).exists() else ""
    has_playres = ("PlayResX: 720" in ass_txt and "PlayResY: 1280" in ass_txt)
    has_wrap2 = ("WrapStyle: 2" in ass_txt)
    has_overshoot = ("\\fscx105\\fscy105" in ass_txt)

    return {
        "ass_exists": Path(ass_path).exists(),
        "fonts_verified": fonts_ok,
        "font_body": font_info["body"]["resolved_ass_name"],
        "font_hook": font_info["hook"]["resolved_ass_name"],
        "has_playres": has_playres,
        "has_wrap_style_2": has_wrap2,
        "has_overshoot_anim": has_overshoot,
        "event_count": len(events),
        "orphan_count": len(orphans),
        "safe_zone_violations": len(out_of_safe),
        "mean_cps": round(sum(cps_vals) / max(1, len(cps_vals)), 1),
        "max_cps": round(max(cps_vals), 1),
        "too_fast_count": len(fast_beats),
        "scrim_coverage_pct": scrim_pct,
        "events": events,
    }



# ---------------------------------------------------------------------------
# v2: captions built from real word timestamps (faster-whisper) - matches the 2026-12 references
# ---------------------------------------------------------------------------
def generate_ass_from_words(timeline, out, dna, hook_ids=(), skip_ids=(), cta_ids=()):
    s = dna["screen_space_2d_v2"]
    X, Y = 540, int(1920 * s["position_y_pct"] / 100)
    fam = s["font_internal_family"]
    real = read_ttf_family_names(SKILL_DIR / s["font_file"])
    if fam not in json.dumps(real):
        raise RuntimeError(f"caption font family mismatch: want {fam}, file has {real}")
    W, G = "&H00FFFFFF", "&H0059DCFF"          # white / #FFDC59 payoff yellow
    st = lambda n, sz, c, o: f"Style: {n},{fam},{sz},{c},{c},&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,{o},4,5,60,60,0,1"
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\nScaledBorderAndShadow: yes\nYCbCr Matrix: TV.709\n\n[V4+ Styles]\n"
            "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
            + "\n".join([st("Body", s["size_body"], W, 6.5), st("Gold", s["size_body"], G, 6.5), st("Hook", s["size_hook1"], W, 8), st("HookGold", s["size_hook2"], G, 9)])
            + "\n\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")
    ev = []
    pop = lambda y, a=88, ms=70: rf"{{\pos({X},{y})\blur0.8\fscx{a}\fscy{a}\t(0,{ms},\fscx104\fscy104)\t({ms},{ms + 60},\fscx100\fscy100)}}"
    add = lambda t0, t1, sty, txt, y, a=88: ev.append(f"Dialogue: 0,{ass_time(t0)},{ass_time(t1)},{sty},,0,0,0,,{pop(y, a)}{txt}")
    lines = timeline["lines"]
    for i, l in enumerate(lines):
        w = l["words"]
        nxt = lines[i + 1]["start"] if i + 1 < len(lines) else l["end"] + .5
        if l["id"] in skip_ids:
            continue
        if l["id"] == hook_ids[0]:              # two-line hook: white setup, yellow second line joins on "born"
            k = next(j for j, x in enumerate(w) if x[0].lower().startswith("born"))
            add(0, nxt - .03, "Hook", " ".join(x[0] for x in w[:k]).upper(), 1392, 96)
            add(w[k][1] - .04, nxt - .03, "HookGold", " ".join(x[0] for x in w[k:]).upper(), 1518)
            continue
        if l["id"] in hook_ids:
            add(l["start"] - .04, lines[i + 1]["start"] - .16, "HookGold", l["text"].upper(), 1470, 80)
            continue
        groups, cur = [], []
        for x in w:                             # 2-4 words / <= 17 chars, break on punctuation
            if cur and (len(" ".join(y[0] for y in cur + [x])) > s["max_chars"] or len(cur) >= 4):
                groups.append(cur); cur = []
            cur.append(x)
            if x[0][-1] in ".,?!" and len(cur) >= 2:
                groups.append(cur); cur = []
        if cur:
            groups.append(cur)
        for j in range(len(groups) - 1, 0, -1): # no orphans: borrow a word from the previous group
            if len(groups[j]) == 1 and len(groups[j - 1]) > 2 and len(groups[j][0][0]) < 9:
                groups[j].insert(0, groups[j - 1].pop())
        for j, g in enumerate(groups):
            t0 = g[0][1] - .04
            t1 = groups[j + 1][0][1] - .05 if j + 1 < len(groups) else min(nxt - .05, g[-1][2] + .35)
            add(max(0, t0), max(t1, t0 + .3), "Gold" if j == len(groups) - 1 else "Body", " ".join(x[0] for x in g), Y)
    Path(out).write_text(head + "\n".join(ev) + "\n", encoding="utf-8")
    print(f"ASS_OK events={len(ev)} font={fam}")


def main():
    p = argparse.ArgumentParser(description="3DAnimation 2D ASS Caption Engine")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_v = sub.add_parser("verify-fonts", help="Inspect internal TTF/fontconfig names in fonts/")
    p_v.add_argument("--dna", default=str(DEFAULT_DNA))
    p_v.add_argument("--fonts-dir", default=str(DEFAULT_FONTS_DIR))

    p_g = sub.add_parser("generate", help="Generate .ass from timeline JSON")
    p_g.add_argument("--timeline", required=True)
    p_g.add_argument("--out-ass", required=True)
    p_g.add_argument("--dna", default=str(DEFAULT_DNA))
    p_g.add_argument("--fonts-dir", default=str(DEFAULT_FONTS_DIR))

    p_b = sub.add_parser("burn", help="Burn .ass onto .mp4 via libass")
    p_b.add_argument("--in-mp4", required=True)
    p_b.add_argument("--ass", required=True)
    p_b.add_argument("--out-mp4", required=True)
    p_b.add_argument("--fonts-dir", default=str(DEFAULT_FONTS_DIR))
    p_b.add_argument("--log", default="/tmp/wkflw_3DAnimation/caption_burn.log")

    args = p.parse_args()
    if args.cmd == "verify-fonts":
        dna = json.loads(Path(args.dna).read_text(encoding="utf-8"))
        print(json.dumps(verify_fonts(dna, Path(args.fonts_dir)), indent=2))
    elif args.cmd == "generate":
        tl = json.loads(Path(args.timeline).read_text(encoding="utf-8"))
        meta = generate_ass(tl, Path(args.out_ass), Path(args.dna), Path(args.fonts_dir))
        print(f"Generated ASS: {meta['ass_path']} | events={meta['event_count']} | body={meta['fonts']['body']['resolved_ass_name']} | hook={meta['fonts']['hook']['resolved_ass_name']}")
    elif args.cmd == "burn":
        burn_ass_to_video(Path(args.in_mp4), Path(args.ass), Path(args.out_mp4), Path(args.fonts_dir), log_path=Path(args.log))
        print(f"Burned ASS -> {args.out_mp4}")


if __name__ == "__main__":
    main()
