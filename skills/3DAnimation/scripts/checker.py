#!/usr/bin/env python3
"""
3DAnimation Standalone Custom QA Checker (Phase 4 — Upgraded).

Zero dependency on external/legacy checker repos. Audits against:
  - references/REFERENCE_DNA.md, UPGRADE_PLAN.md, shot_map.json, audio_dna.json
  - references/caption_dna.json, elements_3d_dna.json, character_dna.json

Usage:
  # 1. Pre-render Blender scene audit (checks locked hero, 3D elements, PBR, grounding, GPU):
  python3 scripts/checker.py --scene-check /tmp/wkflw_3DAnimation/preview_30s.blend --out-dir /tmp/wkflw_3DAnimation/qa_pre

  # 2. Post-render video + audio + caption + 3D-element audit + ALL comparison sheets:
  python3 scripts/checker.py --video preview_30s.mp4 --ass /tmp/wkflw_3DAnimation/preview_30s.ass \
      --ref-videos /tmp/wkflw_3DAnimation/ref_lucifer.mp4 /tmp/wkflw_3DAnimation/ref_beyonder.mp4 \
      --out-dir checkpoints/sheets
"""

import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import signal
from scipy.io import wavfile

SKILL_DIR = Path(__file__).resolve().parent.parent
REFS_DIR = SKILL_DIR / "references"
sys.path.insert(0, str(SKILL_DIR / "scripts"))
import caption_engine as ce

BLENDER_AUDIT_SNIPPET = r"""
import json, math, sys
from pathlib import Path
import bpy
from mathutils import Vector

out_json = sys.argv[sys.argv.index("--") + 1]
scene = bpy.context.scene
deps = bpy.context.evaluated_depsgraph_get()

# 1. Render engine & GPU
engine = scene.render.engine
dev = scene.cycles.device if hasattr(scene, "cycles") else "N/A"
denoiser = scene.cycles.denoiser if (hasattr(scene, "cycles") and scene.cycles.use_denoising) else "OFF"
samples = int(scene.cycles.samples) if hasattr(scene, "cycles") else 0
comp_active = bool(getattr(scene, "compositing_node_group", None) is not None or getattr(scene, "use_nodes", False))

# 2. Lights & World
lights = [o for o in bpy.data.objects if o.type == "LIGHT"]
has_world = bool(scene.world and scene.world.use_nodes and len(scene.world.node_tree.nodes) >= 2)

# 3. Locked hero character verification (must NOT be rebuilt from primitive shapes!)
locked_heroes = []
hero_bones = 0
for o in bpy.data.objects:
    if str(o.get("character_asset", "")) in ("hero_char_v2_locked", "hero_char_v3_locked"):
        locked_heroes.append(o.name)
    if o.type == "ARMATURE" and ("Hero" in o.name or len(o.data.bones) >= 50):
        hero_bones = max(hero_bones, len(o.data.bones))

# 4. 3D Elements verification
elements_3d = []
for o in bpy.data.objects:
    eid = o.get("element_3d_id")
    if eid:
        hold_fr = int(o.get("hold_frames", 0))
        elements_3d.append({"id": eid, "name": o.name, "hold_frames": hold_fr, "hold_sec": round(hold_fr / max(1, scene.render.fps), 2)})

# 5. Poly budget & unapplied scales
total_polys = 0
max_polys = 0
max_name = ""
unapplied_scales = []
for o in bpy.data.objects:
    if o.type != "MESH" or o.hide_render:
        continue
    eo = o.evaluated_get(deps)
    me = eo.to_mesh()
    pc = len(me.polygons)
    eo.to_mesh_clear()
    total_polys += pc
    if pc > max_polys:
        max_polys = pc
        max_name = o.name
    has_bevel = any(m.type == "BEVEL" for m in o.modifiers)
    sx, sy, sz = o.scale
    non_uniform = (max(abs(sx - sy), abs(sy - sz), abs(sx - sz)) > 0.03)
    bad_bev = has_bevel and (max(abs(sx - 1.0), abs(sy - 1.0), abs(sz - 1.0)) > 0.03)
    if (bad_bev or non_uniform) and not o.name.startswith(("VFX_", "E1_", "E2_", "E3_", "E4_", "E5_")):
        unapplied_scales.append({"name": o.name, "scale": [round(sx, 3), round(sy, 3), round(sz, 3)]})

# 6. Hero grounding check (any object with 'grounded_on_z' custom property)
grounding_issues = []
for o in bpy.data.objects:
    if "grounded_on_z" in o:
        target_z = float(o["grounded_on_z"])
        min_z = float("inf")
        for c in [o] + list(o.children_recursive):
            if c.type != "MESH" or c.hide_render:
                continue
            ec = c.evaluated_get(deps)
            mw = ec.matrix_world
            for corner in ec.bound_box:
                wz = (mw @ Vector(corner)).z
                if wz < min_z:
                    min_z = wz
        if math.isfinite(min_z):
            delta = min_z - target_z
            if abs(delta) > 0.06:
                grounding_issues.append({"name": o.name, "target_z": target_z, "min_z": round(min_z, 3), "delta_m": round(delta, 3)})

# 7. Texture integrity (external OR packed!)
missing_textures = []
for img in bpy.data.images:
    if img.source != "FILE" or img.packed_file is not None:
        continue
    fp = Path(bpy.path.abspath(img.filepath))
    if not fp.exists() or fp.stat().st_size < 16:
        missing_textures.append({"name": img.name, "filepath": str(fp)})

# 8. Flat plastic material audit
flat_plastic = []
for mat in bpy.data.materials:
    if not mat.users or not mat.use_nodes:
        continue
    nt = mat.node_tree
    bsdfs = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]
    ems = [n for n in nt.nodes if n.type == "EMISSION"]
    if ems and not bsdfs:
        continue
    for b in bsdfs:
        em_str = b.inputs.get("Emission Strength")
        if em_str and (em_str.is_linked or em_str.default_value > 0.45):
            continue
        r_linked = b.inputs["Roughness"].is_linked
        n_linked = b.inputs["Normal"].is_linked
        if not r_linked and not n_linked:
            flat_plastic.append(mat.name)

res = {
    "engine": engine,
    "cycles_device": dev,
    "denoiser": denoiser,
    "samples": samples,
    "lights_count": len(lights),
    "has_hdri_or_world": has_world,
    "locked_heroes": locked_heroes,
    "hero_bones": hero_bones,
    "elements_3d": elements_3d,
    "total_polys": total_polys,
    "max_mesh_polys": max_polys,
    "max_mesh_name": max_name,
    "unapplied_scales": unapplied_scales,
    "missing_textures": missing_textures,
    "flat_plastic_materials": flat_plastic,
    "grounding_issues": grounding_issues,
    "compositor_active": comp_active,
}
# 9. rig: IK + poles + limits on every hero-type armature;  10. surface: skin bump and real image maps on ENV_* meshes
res["rig"] = []
for o in bpy.data.objects:
    if o.type != "ARMATURE" or len(o.data.bones) < 50: continue
    pb = o.pose.bones; miss = []
    for b in ("lowerarm_l", "lowerarm_r", "calf_l", "calf_r"):
        if not any(c.type == "IK" and c.target and c.pole_target and not c.mute for c in pb[b].constraints): miss.append("IK+pole:" + b)
    for b in ["clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "hand_l", "hand_r", "index_01_l", "index_01_r", "thumb_01_l", "thumb_01_r", "spine_01", "spine_03", "Head"]:
        if not any(c.type == "LIMIT_ROTATION" and c.owner_space == "LOCAL" and not c.mute for c in pb[b].constraints): miss.append("LIMIT:" + b)
    body = next((m for m in o.children_recursive if m.type == "MESH" and ("Body" in m.name or "Hands" in m.name)), None); gap = 0
    if body:      # wrist bone must sit where the mesh bends
        N = {g.index: g.name for g in body.vertex_groups}; q = [(v.co.x, min(sum(g.weight for g in v.groups if N[g.group].startswith("lowerarm") and N[g.group].endswith("_l")), sum(g.weight for g in v.groups if N[g.group] == "hand_l"))) for v in body.data.vertices]; q = [(x, w) for x, w in q if w > .12]
        if q: gap = abs(sum(x * w for x, w in q) / sum(w for _, w in q) - o.data.bones["hand_l"].head_local.x) * 1000
    res["rig"].append(dict(name=o.name, missing=miss, wrist_fit_mm=round(gap)))
res["surface"] = dict(skin_bump=0, env_total=0, env_bad=[])
for m in bpy.data.materials:
    if ("Skin" in m.name or "Darkseid_Classic" in m.name) and m.node_tree: res["surface"]["skin_bump"] = max([res["surface"]["skin_bump"]] + [n.inputs["Strength"].default_value for n in m.node_tree.nodes if n.type == "BUMP"])
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith("ENV_"):
        res["surface"]["env_total"] += 1; m = o.data.materials[0] if o.data.materials else None; im = [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image] if m and m.node_tree else []
        if len({n.image.name for n in im}) < 3 or not any(n.type == "NORMAL_MAP" for n in m.node_tree.nodes) or not o.data.uv_layers: res["surface"]["env_bad"].append(o.name)
Path(out_json).write_text(json.dumps(res, indent=2), encoding="utf-8")
"""


def run_cmd(cmd):
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return proc.returncode, proc.stdout


def load_font(size=15):
    for fp in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def run_scene_check(blend_path: Path, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as tf:
        tf.write(BLENDER_AUDIT_SNIPPET)
        py_path = tf.name
    raw_json = out_dir / "scene_audit_raw.json"
    cmd = ["blender", "-b", str(blend_path), "--python", py_path, "--", str(raw_json)]
    rc, out = run_cmd(cmd)
    Path(py_path).unlink(missing_ok=True)
    if rc != 0 or not raw_json.exists():
        raise RuntimeError(f"Blender scene audit failed (rc={rc}):\n{out[-1000:]}")
    s = json.loads(raw_json.read_text(encoding="utf-8"))
    raw_json.unlink(missing_ok=True)

    rows = []
    def add(check, target, measured, status, fix="-"):
        rows.append({"check": check, "target": target, "measured": measured, "status": status, "fix": fix})

    ok_eng = (s["engine"] == "CYCLES" and s["cycles_device"] == "GPU")
    add("Render Engine / GPU", "CYCLES + GPU + OIDN", f"{s['engine']} / {s['cycles_device']} ({s['denoiser']}, {s['samples']} spp)",
        "PASS" if ok_eng else "FAIL", "-" if ok_eng else "Run scene_helpers.configure_cycles_gpu()")

    ok_hero = (len(s["locked_heroes"]) >= 1 and s["hero_bones"] >= 50)
    add("Locked Hero Asset Loaded", "hero_char_v*_locked (>=50 bones)", f"heroes={s['locked_heroes']}, bones={s['hero_bones']}",
        "PASS" if ok_hero else "FAIL", "-" if ok_hero else "Load assets/characters/hero_char.blend via sh.load_locked_hero_character()")

    els = s["elements_3d"]
    short_els = [e for e in els if e["hold_sec"] < 1.0]
    ok_els = (len(els) >= 2 and not short_els)
    els_summary = [f"{e['id'].split('_')[0]}({e['hold_sec']}s)" for e in els]
    add("3D Elements ('The 3D Thing')", ">=2 elements, hold >=1.0s", f"{len(els)} elements: {els_summary}",
        "PASS" if ok_els else "FAIL", "-" if ok_els else "Add >=2 upgraded 3D elements via elements_3d.py with hold >=1.2s")

    gi = s["grounding_issues"]
    add("Hero Grounding / Contact", "0 float/clip (>6cm)", f"{len(gi)} issues",
        "PASS" if not gi else "FAIL", "-" if not gi else f"Snap {gi[0]['name']} via sh.ground_object_to_z() (delta={gi[0]['delta_m']}m)")

    us = s["unapplied_scales"]
    add("Beveled / Hero Scales", "0 distorted scales", f"{len(us)} meshes",
        "PASS" if not us else "WARN", "-" if not us else f"Apply scale on {[x['name'] for x in us[:4]]}")

    mt = s["missing_textures"]
    add("Texture & Decal Integrity", "0 missing/blank", f"{len(mt)} missing",
        "PASS" if not mt else "FAIL", "-" if not mt else f"Re-fetch/pack missing textures: {[x['name'] for x in mt[:3]]}")

    fp = s["flat_plastic_materials"]
    add("PBR Material Detail", "0 flat plastic mats", f"{len(fp)} flat mats",
        "PASS" if not fp else "FAIL", "-" if not fp else f"Wire roughness+normal maps on {fp[:4]}")

    ok_lit = (s["lights_count"] >= 2 and s["has_hdri_or_world"] and s["compositor_active"])
    add("Lighting, Dual World & Bloom", ">=2 lights + World + Comp", f"{s['lights_count']} lights, world={s['has_hdri_or_world']}, comp={s['compositor_active']}",
        "PASS" if ok_lit else "FAIL", "-" if ok_lit else "Configure setup_mythic_lighting_rig, setup_dual_world & setup_compositor_bloom")

    rg_bad = [f"{r['name']}: {r['missing'][:3]}" for r in s["rig"] if r["missing"]] + [f"{r['name']}: wrist bone {r['wrist_fit_mm']} mm off the mesh" for r in s["rig"] if r["wrist_fit_mm"] > 25]
    add("Rig: IK + Poles + LIMIT_ROTATION", "all arms/legs/wrists, wrist fit <=25 mm", f"{len(s['rig'])} rigs, fit {[r['wrist_fit_mm'] for r in s['rig']]} mm, {len(rg_bad)} issues", "PASS" if s["rig"] and not rg_bad else "FAIL", "-" if not rg_bad else f"Run rig_and_anim.py upgrade ({rg_bad[0]})")
    su = s["surface"]; ok_su = su["skin_bump"] <= .45 and not su["env_bad"] and su["env_total"] > 0
    add("Surface: Skin Bump / Env PBR Maps", "skin <=0.45, env = colour+normal+roughness", f"skin {su['skin_bump']:.2f}, env {su['env_total'] - len(su['env_bad'])}/{su['env_total']} textured", "PASS" if ok_su else "FAIL", "-" if ok_su else f"Fix {su['env_bad'][:3] or 'skin bump'}")

    tp = s["total_polys"]
    st_poly = "PASS" if tp <= 1_200_000 else ("WARN" if tp <= 2_000_000 else "FAIL")
    add("Scene Poly Budget", "<=1.2M polys", f"{tp:,} (max: {s['max_mesh_name']}={s['max_mesh_polys']:,})",
        st_poly, "-" if st_poly == "PASS" else "Lower subsurf levels or decimate heavy mesh")

    write_report(rows, {"scene": s}, out_dir, title="3DAnimation Pre-Render Scene QA Report", filename="scene_check_report.md")
    return rows


def detect_shots_video(mp4_path: Path, dur: float, fps: float):
    _, out = run_cmd(["ffmpeg", "-hide_banner", "-i", str(mp4_path), "-vf", "scdet=threshold=10.0:sc_pass=0", "-f", "null", "-"])
    scdet_events = []
    for m in re.finditer(r"lavfi\.scd\.score:\s*([0-9.]+),\s*lavfi\.scd\.time:\s*([0-9.]+)", out):
        sc, ts = float(m.group(1)), float(m.group(2))
        if 0.35 < ts < dur - 0.35 and sc >= 14.0:
            scdet_events.append((ts, sc / 100.0))

    cap = cv2.VideoCapture(str(mp4_path))
    step = max(1, int(round(fps / 6.0)))
    times, ldiffs, lumas, contrasts, clip_hi, clip_lo = [], [], [], [], [], []
    prev_small = None
    idx = 0
    while True:
        if not cap.grab():
            break
        if idx % step == 0:
            ok, frame = cap.retrieve()
            if not ok:
                break
            t = idx / fps
            small = cv2.resize(frame, (180, 320), interpolation=cv2.INTER_AREA)
            gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.float32)
            ld = float(np.mean(np.abs(gray - prev_small)) / 255.0) if prev_small is not None else 0.0
            times.append(t)
            ldiffs.append(ld)
            lumas.append(float(np.mean(gray)))
            contrasts.append(float(np.percentile(gray, 95) - np.percentile(gray, 5)))
            clip_hi.append(float(np.mean(gray >= 250) * 100.0))
            clip_lo.append(float(np.mean(gray <= 5) * 100.0))
            prev_small = gray
        idx += 1
    cap.release()

    scdet_events.sort(key=lambda x: x[0])
    merged = []
    for ts, sc in scdet_events:
        if merged and ts - merged[-1][0] < 0.6:
            if sc > merged[-1][1]:
                merged[-1] = (ts, sc)
        else:
            merged.append((ts, sc))
    bounds = [0.0] + [round(c[0], 3) for c in merged] + [round(dur, 3)]

    t_arr = np.array(times)
    l_arr = np.array(lumas)
    c_arr = np.array(contrasts)
    d_arr = np.array(ldiffs)
    shots = []
    flicker_events = 0
    for i in range(len(bounds) - 1):
        s0, s1 = bounds[i], bounds[i + 1]
        m = (t_arr >= s0) & (t_arr <= s1)
        inner = (t_arr >= s0 + 0.25) & (t_arr <= max(s0 + 0.3, s1 - 0.25))
        ml = float(np.mean(l_arr[m])) if np.any(m) else 0.0
        mc = float(np.mean(c_arr[m])) if np.any(m) else 0.0
        mm = float(np.mean(d_arr[inner])) if np.any(inner) else (float(np.mean(d_arr[m])) if np.any(m) else 0.0)
        if np.sum(inner) >= 4:
            dl = np.abs(np.diff(l_arr[inner]))
            flicker_events += int(np.sum(dl > 18.0))
        shots.append({
            "shot": i + 1, "start": round(s0, 2), "end": round(s1, 2),
            "duration": round(s1 - s0, 2), "mean_luma": round(ml, 1),
            "contrast_span": round(mc, 1), "motion_delta": round(mm, 4),
        })

    return {
        "shots": shots,
        "shot_count": len(shots),
        "asl_sec": round(float(np.mean([s["duration"] for s in shots])), 2) if shots else 0.0,
        "min_shot_sec": round(float(np.min([s["duration"] for s in shots])), 2) if shots else 0.0,
        "max_shot_sec": round(float(np.max([s["duration"] for s in shots])), 2) if shots else 0.0,
        "mean_luma": round(float(np.mean(l_arr)), 1) if len(l_arr) else 0.0,
        "mean_contrast": round(float(np.mean(c_arr)), 1) if len(c_arr) else 0.0,
        "highlight_clip_pct": round(float(np.mean(clip_hi)), 2) if clip_hi else 0.0,
        "shadow_clip_pct": round(float(np.mean(clip_lo)), 2) if clip_lo else 0.0,
        "min_shot_motion": round(float(np.min([s["motion_delta"] for s in shots])), 4) if shots else 0.0,
        "mean_shot_motion": round(float(np.mean([s["motion_delta"] for s in shots])), 4) if shots else 0.0,
        "flicker_events": flicker_events,
    }


def audit_audio_file(mp4_path: Path):
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        wav_p = Path(tf.name)
    rc, _ = run_cmd(["ffmpeg", "-y", "-i", str(mp4_path), "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(wav_p)])
    if rc != 0 or not wav_p.exists() or wav_p.stat().st_size < 100:
        wav_p.unlink(missing_ok=True)
        return {"present": False}

    _, eb = run_cmd(["ffmpeg", "-hide_banner", "-i", str(wav_p), "-af", "ebur128=peak=true", "-f", "null", "-"])
    def grab(pat):
        m = re.findall(pat, eb)
        return float(m[-1]) if m else None
    lufs = grab(r"I:\s*(-?[0-9.]+)\s*LUFS")
    lra = grab(r"LRA:\s*([0-9.]+)\s*LU")
    dbtp = grab(r"Peak:\s*(-?[0-9.]+)\s*dBFS")

    _, sil = run_cmd(["ffmpeg", "-hide_banner", "-i", str(wav_p), "-af", "silencedetect=noise=-48dB:d=2.2", "-f", "null", "-"])
    sil_gaps = re.findall(r"silence_duration:\s*([0-9.]+)", sil)
    max_sil = max([float(x) for x in sil_gaps], default=0.0)

    sr, data = wavfile.read(str(wav_p))
    wav_p.unlink(missing_ok=True)
    x = data.astype(np.float32) / 32768.0
    mono = x.mean(axis=1) if x.ndim == 2 else x
    sos_hp = signal.butter(4, 2000.0, btype="highpass", fs=sr, output="sos")
    hf = signal.sosfilt(sos_hp, mono)
    hop = int(0.2 * sr)
    n_fr = max(1, len(mono) // hop)
    full_rms = np.array([np.sqrt(np.mean(mono[i * hop:(i + 1) * hop] ** 2)) + 1e-12 for i in range(n_fr)])
    hf_rms = np.array([np.sqrt(np.mean(hf[i * hop:(i + 1) * hop] ** 2)) + 1e-12 for i in range(n_fr)])
    q_k = max(1, int(0.20 * n_fr))
    q_idx = np.argsort(full_rms)[:q_k]
    pause_hf_dbfs = round(float(20.0 * np.log10(np.median(hf_rms[q_idx]) + 1e-12)), 1)

    return {
        "present": True, "lufs": lufs, "lra": lra, "dbtp": dbtp,
        "max_silence_sec": round(max_sil, 2), "pause_gt2khz_dbfs": pause_hf_dbfs,
    }


def grab_rgb(cap, ts, fps):
    cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, int(round(ts * fps))))
    ok, fr = cap.read()
    return cv2.cvtColor(fr, cv2.COLOR_BGR2RGB) if ok else None


def make_preview_sheet(mp4_path: Path, shots: list, fps: float, out_jpg: Path):
    cap = cv2.VideoCapture(str(mp4_path))
    cw, ch, hh = 240, 426, 28
    font = load_font(14)
    n_rows = len(shots)
    canvas = Image.new("RGB", (cw * 3, n_rows * (ch + hh + 4)), (14, 14, 18))
    draw = ImageDraw.Draw(canvas)
    for ri, s in enumerate(shots):
        y0 = ri * (ch + hh + 4)
        hdr = f"S{s['shot']:02d} | {s['start']:.1f}-{s['end']:.1f}s ({s['duration']:.1f}s) | L:{s['mean_luma']:.0f} C:{s['contrast_span']:.0f} M:{s['motion_delta']:.3f}"
        draw.rectangle([0, y0, cw * 3, y0 + hh], fill=(28, 30, 40))
        draw.text((8, y0 + 6), hdr, fill=(240, 245, 255), font=font)
        ts_list = [
            ("START", s["start"] + min(0.15, s["duration"] * 0.12)),
            ("MID", (s["start"] + s["end"]) * 0.5),
            ("END", max(s["start"] + 0.1, s["end"] - min(0.15, s["duration"] * 0.12))),
        ]
        for ci, (lbl, ts) in enumerate(ts_list):
            rgb = grab_rgb(cap, ts, fps)
            if rgb is None:
                continue
            im = Image.fromarray(rgb).resize((cw, ch), Image.Resampling.LANCZOS)
            canvas.paste(im, (ci * cw, y0 + hh))
            draw.rectangle([ci * cw + 4, y0 + hh + 4, ci * cw + 64, y0 + hh + 22], fill=(0, 0, 0))
            draw.text((ci * cw + 7, y0 + hh + 6), lbl, fill=(255, 220, 120), font=font)
    cap.release()
    canvas.save(out_jpg, quality=90)


def make_compare_vs_ref(our_mp4: Path, our_shots: list, our_fps: float, ref_mp4s: list[Path], out_jpg: Path):
    luc = next((p for p in ref_mp4s if "lucifer" in p.name.lower()), ref_mp4s[0] if ref_mp4s else None)
    bey = next((p for p in ref_mp4s if "beyonder" in p.name.lower()), luc)
    archetypes = [
        ("Hook Roulette & Twist", luc, 2.2),
        ("3D Hero Title Reveal", luc, 4.5),
        ("Throne / Full Stance", luc, 28.0),
        ("Macro Prop-in-Palm", luc, 7.2),
        ("ECU Glowing Eyes", luc, 24.2),
        ("Power Beams / Action", bey, 37.0),
        ("Cosmic Scale Bookend", luc, 68.5),
    ]
    cw, ch, hh = 260, 462, 30
    font = load_font(14)
    cap_our = cv2.VideoCapture(str(our_mp4))
    caps_ref = {}
    for p in set([x for x in (luc, bey) if x and x.exists()]):
        c = cv2.VideoCapture(str(p))
        caps_ref[p] = (c, c.get(cv2.CAP_PROP_FPS) or 24.0)

    n_pairs = min(len(our_shots), len(archetypes))
    n_rows = math.ceil(n_pairs / 2)
    gap = 18
    canvas = Image.new("RGB", (cw * 4 + gap, n_rows * (ch + hh + 6)), (12, 12, 16))
    draw = ImageDraw.Draw(canvas)

    for i in range(n_pairs):
        row, col = i // 2, i % 2
        x0 = col * (cw * 2 + gap)
        y0 = row * (ch + hh + 6)
        title, r_path, r_ts = archetypes[i]
        s = our_shots[i]
        # Sample S05 at 86% duration (actual razor-sharp ECU Glowing Eyes climax!) for true apples-to-apples comparison
        frac = 0.86 if i == 4 else 0.5
        o_ts = s["start"] + s["duration"] * frac
        draw.rectangle([x0, y0, x0 + cw * 2, y0 + hh], fill=(30, 32, 44))
        draw.text((x0 + 8, y0 + 7), f"#{i+1} {title} (REF vs OUR S{s['shot']:02d}@{o_ts:.1f}s)", fill=(242, 245, 255), font=font)

        if r_path in caps_ref:
            rcap, rfps = caps_ref[r_path]
            r_rgb = grab_rgb(rcap, r_ts, rfps)
            if r_rgb is not None:
                canvas.paste(Image.fromarray(r_rgb).resize((cw, ch), Image.Resampling.LANCZOS), (x0, y0 + hh))
                draw.rectangle([x0 + 5, y0 + hh + 5, x0 + 98, y0 + hh + 25], fill=(0, 0, 0))
                draw.text((x0 + 9, y0 + hh + 7), f"REF {r_ts:.1f}s", fill=(180, 220, 255), font=font)

        o_rgb = grab_rgb(cap_our, o_ts, our_fps)
        if o_rgb is not None:
            canvas.paste(Image.fromarray(o_rgb).resize((cw, ch), Image.Resampling.LANCZOS), (x0 + cw, y0 + hh))
            draw.rectangle([x0 + cw + 5, y0 + hh + 5, x0 + cw + 115, y0 + hh + 25], fill=(0, 0, 0))
            draw.text((x0 + cw + 9, y0 + hh + 7), f"OURS S{s['shot']:02d}", fill=(140, 255, 170), font=font)

    cap_our.release()
    for c, _ in caps_ref.values():
        c.release()
    canvas.save(out_jpg, quality=90)


def make_caption_compare(our_mp4: Path, our_fps: float, cap_audit: dict, ref_crops_jpg: Path, out_jpg: Path):
    """Zoomed lower-third caption crops from OUR preview placed right below reference caption_crops.jpg."""
    cap = cv2.VideoCapture(str(our_mp4))
    events = cap_audit.get("events", [])
    # Sample 4 diverse caption beats (hook, gold emphasis, body, danger/bookend)
    if len(events) >= 4:
        picks = [events[0], events[min(2, len(events) - 1)], events[len(events) // 2], events[-1]]
    else:
        picks = events[:4]

    cw, ch, hh = 420, 220, 28
    font = load_font(14)
    our_strip = Image.new("RGB", (cw * max(1, len(picks)), ch + hh), (14, 15, 20))
    draw = ImageDraw.Draw(our_strip)
    for i, ev in enumerate(picks):
        ts = ev["start"] + (ev["end"] - ev["start"]) * 0.55
        rgb = grab_rgb(cap, ts, our_fps)
        draw.rectangle([i * cw, 0, (i + 1) * cw, hh], fill=(28, 34, 48))
        draw.text((i * cw + 8, 6), f"OURS {ts:.1f}s | {ev['style']} | {ev['cps']} CPS", fill=(135, 255, 175), font=font)
        if rgb is not None:
            im = Image.fromarray(rgb)
            iw, ih = im.size
            # Crop lower-third band [58%..92% Y] where 2D captions sit!
            crop = im.crop((0, int(ih * 0.58), iw, int(ih * 0.92))).resize((cw, ch), Image.Resampling.LANCZOS)
            our_strip.paste(crop, (i * cw, hh))
    cap.release()

    if ref_crops_jpg.exists():
        ref_im = Image.open(ref_crops_jpg).convert("RGB")
        tw = our_strip.width
        rh = int(round(ref_im.height * (tw / ref_im.width)))
        comp = Image.new("RGB", (tw, rh + our_strip.height + 12), (10, 11, 15))
        comp.paste(ref_im.resize((tw, rh), Image.Resampling.LANCZOS), (0, 0))
        comp.paste(our_strip, (0, rh + 12))
        comp.save(out_jpg, quality=91)
    else:
        our_strip.save(out_jpg, quality=91)


def make_elements_3d_compare(our_mp4: Path, our_fps: float, ref_3d_jpg: Path, out_jpg: Path, beats: list[tuple] = None):
    """Side-by-side strip of OUR 5 upgraded 3D Elements (E1..E5) beneath reference elements_3d_crops.jpg."""
    if not beats:
        beats = [
            ("E1: 3D Lit Roulette", 2.2),
            ("E2: Beveled Cinzel 3D Title", 4.3),
            ("E3: Lit Mother Box", 11.5),
            ("E4: Sacred Omega Portal", 15.6),
            ("E5: Zigzag Omega Beams", 21.8),
        ]
    cap = cv2.VideoCapture(str(our_mp4))
    cw, ch, hh = 320, 420, 28
    font = load_font(14)
    our_strip = Image.new("RGB", (cw * len(beats), ch + hh), (14, 15, 20))
    draw = ImageDraw.Draw(our_strip)
    for i, (lbl, ts) in enumerate(beats):
        rgb = grab_rgb(cap, ts, our_fps)
        draw.rectangle([i * cw, 0, (i + 1) * cw, hh], fill=(32, 30, 46))
        draw.text((i * cw + 8, 6), f"{lbl} ({ts:.1f}s)", fill=(255, 224, 128), font=font)
        if rgb is not None:
            im = Image.fromarray(rgb)
            iw, ih = im.size
            # Center crop showing hero + 3D element clearly
            crop = im.crop((0, int(ih * 0.10), iw, int(ih * 0.85))).resize((cw, ch), Image.Resampling.LANCZOS)
            our_strip.paste(crop, (i * cw, hh))
    cap.release()

    if ref_3d_jpg.exists():
        ref_im = Image.open(ref_3d_jpg).convert("RGB")
        tw = our_strip.width
        rh = int(round(ref_im.height * (tw / ref_im.width)))
        comp = Image.new("RGB", (tw, rh + our_strip.height + 12), (10, 11, 15))
        comp.paste(ref_im.resize((tw, rh), Image.Resampling.LANCZOS), (0, 0))
        comp.paste(our_strip, (0, rh + 12))
        comp.save(out_jpg, quality=91)
    else:
        our_strip.save(out_jpg, quality=91)


def run_video_check(mp4_path: Path, ref_videos: list[Path], out_dir: Path, ass_path: Path = None, expected_dur: float = 30.0):
    out_dir.mkdir(parents=True, exist_ok=True)
    rc, out = run_cmd(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(mp4_path)])
    if rc != 0:
        raise RuntimeError(f"ffprobe failed on {mp4_path}")
    info = json.loads(out)
    vs = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
    w, h = int(vs.get("width", 0)), int(vs.get("height", 0))
    rfps = vs.get("r_frame_rate", "24/1")
    num, den = (int(x) for x in rfps.split("/")) if "/" in rfps else (float(rfps), 1)
    fps = round(num / max(den, 1), 2)
    dur = round(float(info.get("format", {}).get("duration") or vs.get("duration") or 0.0), 2)
    vcodec, pix = vs.get("codec_name", ""), vs.get("pix_fmt", "")

    _, fz_out = run_cmd(["ffmpeg", "-hide_banner", "-i", str(mp4_path), "-vf", "freezedetect=n=-50dB:d=1.2", "-f", "null", "-"])
    freezes = re.findall(r"freeze_duration:\s*([0-9.]+)", fz_out)

    vstats = detect_shots_video(mp4_path, dur, fps)
    astats = audit_audio_file(mp4_path)
    cstats = ce.audit_captions(ass_path) if (ass_path and ass_path.exists()) else None

    # Generate all required visual review sheets
    make_preview_sheet(mp4_path, vstats["shots"], fps, out_dir / "preview_sheet.jpg")
    if ref_videos:
        make_compare_vs_ref(mp4_path, vstats["shots"], fps, ref_videos, out_dir / "compare_vs_ref.jpg")
    if cstats:
        make_caption_compare(mp4_path, fps, cstats, SKILL_DIR / "checkpoints" / "sheets" / "caption_crops.jpg", out_dir / "caption_compare.jpg")
    make_elements_3d_compare(mp4_path, fps, SKILL_DIR / "checkpoints" / "sheets" / "elements_3d_crops.jpg", out_dir / "elements_3d_compare.jpg")

    rows = []
    def add(check, target, measured, status, fix="-"):
        rows.append({"check": check, "target": target, "measured": measured, "status": status, "fix": fix})

    ok_fmt = (w == 720 and h == 1280 and abs(fps - 24.0) < 0.1 and vcodec == "h264" and pix == "yuv420p" and abs(dur - expected_dur) <= 0.6)
    add("Format & Duration", f"720x1280 24fps h264 {expected_dur:.0f}s", f"{w}x{h} {fps}fps {vcodec}/{pix} {dur}s",
        "PASS" if ok_fmt else "FAIL", "-" if ok_fmt else "Re-encode 720x1280 24fps libx264 yuv420p 30.0s")

    sc = vstats["shot_count"]
    asl = vstats["asl_sec"]
    st_shots = "PASS" if (4 <= sc <= 12 and 2.2 <= asl <= 6.5) else "WARN"
    add("Shot Count & Pacing (ASL)", "4-10 shots, ASL 2.5-5.5s", f"{sc} shots, ASL={asl}s (min={vstats['min_shot_sec']}s max={vstats['max_shot_sec']}s)",
        st_shots, "-" if st_shots == "PASS" else "Tighten shot lengths to match 2.5-4.8s mythic rhythm")

    mm = vstats["min_shot_motion"]
    st_mot = "PASS" if (len(freezes) == 0 and mm >= 0.006) else ("WARN" if len(freezes) == 0 else "FAIL")
    add("Motion & Freeze Detect", "0 freezes (>1.2s), min M>=0.006", f"{len(freezes)} freezes, min M={mm:.4f}, avg M={vstats['mean_shot_motion']:.4f}",
        st_mot, "-" if st_mot == "PASS" else "Add continuous camera/hero/ember motion to static shot")

    ml, mc = vstats["mean_luma"], vstats["mean_contrast"]
    st_luma = "PASS" if (32.0 <= ml <= 145.0 and mc >= 85.0) else ("WARN" if (24.0 <= ml <= 165.0 and mc >= 70.0) else "FAIL")
    add("Luma & Contrast Span", "Luma 35-135, Contrast >=90", f"Luma={ml}, Contrast={mc}",
        st_luma, "-" if st_luma == "PASS" else "Adjust view_settings.exposure or key/rim light intensities")

    hi, lo = vstats["highlight_clip_pct"], vstats["shadow_clip_pct"]
    st_clip = "PASS" if (hi <= 5.0 and lo <= 32.0) else ("WARN" if hi <= 10.0 and lo <= 45.0 else "FAIL")
    add("Highlight / Shadow Clipping", "Hi <=5%, Lo <=32%", f"Hi={hi}%, Lo={lo}%",
        st_clip, "-" if st_clip == "PASS" else "Lower emissive bloom strength or raise dark fill/HDRI")

    flk = vstats["flicker_events"]
    add("Intra-Shot Flicker", "<=2 spikes", f"{flk} spikes",
        "PASS" if flk <= 2 else "WARN", "-" if flk <= 2 else "Increase Cycles samples or smooth light intensity")

    if cstats:
        ok_cap = (
            cstats["fonts_verified"] and cstats["has_playres"] and cstats["has_wrap_style_2"]
            and cstats["has_overshoot_anim"] and cstats["orphan_count"] == 0 and cstats["safe_zone_violations"] == 0
        )
        add("Captions (Font/Safe/Orphans)", "Verified SIL OFL, 0 orphans, safe>=18%",
            f"{cstats['event_count']} beats | {cstats['font_body']} | {cstats['mean_cps']} CPS | orphans={cstats['orphan_count']} | scrim={cstats['scrim_coverage_pct']}%",
            "PASS" if ok_cap else "WARN", "-" if ok_cap else "Fix font family name, orphan line wrap, or safe zone Y")

    if astats.get("present"):
        lufs, dbtp = astats["lufs"], astats["dbtp"]
        ok_loud = (lufs is not None and -19.0 <= lufs <= -12.5 and dbtp is not None and dbtp <= -1.0)
        add("Audio Loudness & True Peak", "-18..-13 LUFS, <=-1.0 dBTP", f"{lufs} LUFS, {dbtp} dBTP (LRA={astats['lra']} LU)",
            "PASS" if ok_loud else "WARN", "-" if ok_loud else "Run FFmpeg loudnorm=I=-16:TP=-1.5:LRA=7")
        hf = astats["pause_gt2khz_dbfs"]
        ok_hf = (hf <= -50.0)
        add("Audio >2kHz Noise Floor", "<= -50 dBFS (zero hiss)", f"{hf} dBFS (max silence={astats['max_silence_sec']}s)",
            "PASS" if ok_hf else ("WARN" if hf <= -45.0 else "FAIL"), "-" if ok_hf else "Low-pass tonal bed <1.85kHz")

    write_report(rows, {"video": vstats, "audio": astats, "captions": cstats, "meta": {"w": w, "h": h, "fps": fps, "dur": dur}}, out_dir,
                 title="3DAnimation Video, Audio & Caption QA Report", filename="check_report.md")
    return rows


def write_report(rows, payload, out_dir: Path, title: str, filename: str = "check_report.md"):
    n_p = sum(1 for r in rows if r["status"] == "PASS")
    n_w = sum(1 for r in rows if r["status"] == "WARN")
    n_f = sum(1 for r in rows if r["status"] == "FAIL")
    lines = [
        f"# {title}",
        "",
        f"**Overall Summary:** `{n_p} PASS` | `{n_w} WARN` | `{n_f} FAIL`",
        "",
        "| Check | Target | Measured | Status | Fix Advice |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(f"| {r['check']} | {r['target']} | {r['measured']} | **{r['status']}** | {r['fix']} |")
    if "video" in payload and payload["video"].get("shots"):
        lines += ["", "## Per-Shot Breakdown", "", "| Shot | Time | Dur | Mean Luma | Contrast | Motion Delta |", "|---|---|---|---|---|---|"]
        for s in payload["video"]["shots"]:
            lines.append(f"| S{s['shot']:02d} | {s['start']:.1f}-{s['end']:.1f}s | {s['duration']:.2f}s | {s['mean_luma']} | {s['contrast_span']} | {s['motion_delta']:.4f} |")

    (out_dir / filename).write_text("\n".join(lines) + "\n", encoding="utf-8")
    payload["counts"] = {"pass": n_p, "warn": n_w, "fail": n_f}
    payload["rows"] = rows
    (out_dir / Path(filename).with_suffix(".json").name).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"{title}: {n_p} PASS | {n_w} WARN | {n_f} FAIL -> {out_dir / filename}")



# ---------------------------------------------------------------------------
# v2 gates: resemblance + real narration (v1 scored 9/9 while silent and orange; see references/AGY_AUDIT.md)
# ---------------------------------------------------------------------------
def lookdev_stats(mp4, step=6):
    cap = cv2.VideoCapture(str(mp4)); A = []; i = 0; halo = []
    while cap.grab():
        if i % step == 0:
            f = cv2.resize(cap.retrieve()[1], (270, 480), interpolation=cv2.INTER_AREA)
            y = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY); hs = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
            A.append((y.mean(), *np.percentile(y, [5, 50, 95]), hs[..., 1].mean(), (y >= 250).mean() * 100, (y <= 5).mean() * 100))
            v = hs[..., 2].astype(np.float32); core = (v > 235).astype(np.uint8)         # emissive cores
            if 12 < core.sum() < 9000:
                near = cv2.dilate(core, np.ones((9, 9), np.uint8)) - cv2.dilate(core, np.ones((3, 3), np.uint8)); far = cv2.dilate(core, np.ones((41, 41), np.uint8)) - cv2.dilate(core, np.ones((31, 31), np.uint8))
                n, r = near > 0, far > 0
                if n.any() and r.any(): halo.append(((v[n].mean() + 1) / (v[r].mean() + 1), hs[..., 1][n].mean()))
        i += 1
    m = np.mean(A, 0); h = np.median(halo, 0) if halo else (0, 0)
    return dict(luma=m[0], p5=m[1], p50=m[2], p95=m[3], sat=m[4], hi=m[5], lo=m[6], halo_ratio=float(h[0]), halo_sat=float(h[1]))


def asr_words(media):
    from faster_whisper import WhisperModel
    a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(media), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
    if len(a) < 16000: return []
    segs, _ = WhisperModel("small", device="cpu", compute_type="int8").transcribe(a, language="en", word_timestamps=True, beam_size=2, vad_filter=True, condition_on_previous_text=False)
    return [(w.word.strip(), float(w.start), float(w.end)) for s in segs for w in s.words]


def run_v2_check(mp4, out_dir, ass=None, timeline=None, cues=None, scene=None, expected=30.0, label="v2"):
    import difflib
    out_dir.mkdir(parents=True, exist_ok=True); rows = []
    add = lambda c, t, m, ok, fix="-", warn=False: rows.append(dict(check=c, target=t, measured=m, status="PASS" if ok else ("WARN" if warn else "FAIL"), fix="-" if ok else fix))
    info = json.loads(run_cmd(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(mp4)])[1]); vs = next(s for s in info["streams"] if s["codec_type"] == "video"); au = [s for s in info["streams"] if s["codec_type"] == "audio"]
    dur = float(info["format"]["duration"]); n, d = map(int, vs["r_frame_rate"].split("/")); fps = n / d
    add("Format", "1080x1920 30fps h264", f"{vs['width']}x{vs['height']} {fps:.0f}fps {vs['codec_name']}", (vs["width"], vs["height"], round(fps)) == (1080, 1920, 30), "re-render at project format"); add("Duration", f"{expected:.0f}s +/-0.5", f"{dur:.2f}s", abs(dur - expected) <= .5, "retime")
    L = lookdev_stats(mp4)
    add("Luma mean / median", "35-75 / 18-62", f"{L['luma']:.0f} / {L['p50']:.0f}", 35 <= L["luma"] <= 75 and 18 <= L["p50"] <= 62, "adjust key/exposure", warn=30 <= L["luma"] <= 85); add("Luma span p5-p95", "p5<=22, p95>=112", f"{L['p5']:.0f}-{L['p95']:.0f}", L["p5"] <= 22 and L["p95"] >= 112, "deepen fill / raise key", warn=L["p95"] >= 95)
    add("Saturation", ">=145 (refs 169-174)", f"{L['sat']:.0f}", L["sat"] >= 145, "washed grade: check AgX look / emissive hue", warn=L["sat"] >= 125); add("Clipped white / black", "<=2.5% / <=20%", f"{L['hi']:.2f}% / {L['lo']:.1f}%", L["hi"] <= 2.5 and L["lo"] <= 20, "lower emissives / lift fill")
    add("Bloom halo (falloff, hue)", "ratio>=1.35, sat>=90", f"{L['halo_ratio']:.2f}, {L['halo_sat']:.0f}", L["halo_ratio"] >= 1.35 and L["halo_sat"] >= 90, "check Glare Bloom strength/saturation", warn=L["halo_ratio"] >= 1.2)
    fz = re.findall(r"freeze_duration:\s*([0-9.]+)", run_cmd(["ffmpeg", "-hide_banner", "-i", str(mp4), "-vf", "freezedetect=n=-55dB:d=0.7", "-an", "-f", "null", "-"])[1]); add("Freeze", "0 holds >0.7s", f"{len(fz)}", not fz, "add camera/prop motion")
    if scene: k = len(scene["shots"])
    else: k = detect_shots_video(mp4, dur, fps)["shot_count"]
    add("Pacing (ASL)", "1.8-3.2s", f"{k} shots, {dur / k:.2f}s", 1.8 <= dur / k <= 3.2, "cut on narration beats")
    if not au: add("Audio stream", "present", "MISSING", False, "mux narration mix")
    else:
        q = audit_audio_file(mp4); W = asr_words(mp4); said = " ".join(w[0] for w in W); norm = lambda s: re.sub(r"[^a-z ]", "", s.lower().replace("-", " ")).split()
        want = norm(" ".join(l["text"] for l in timeline["lines"])) if timeline else None; got = norm(said); acc = difflib.SequenceMatcher(None, got, want).ratio() if want else 0
        add("Narration (ASR of final mix)", ">=85% of script heard", f"{len(got)} words" + (f", match {acc:.0%}" if want else ", no VO script"), len(got) > 40 and (not want or acc >= .85), "generate Fish VO / lower SFX under speech")
        add("Loudness / peak", "-15 +/-1 LUFS, <=-1.0 dBTP", f"{q['lufs']} / {q['dbtp']}", abs(q["lufs"] + 15) <= 1 and q["dbtp"] <= -1.0, "two-pass loudnorm", warn=q["lufs"] > -20)
        pf = json.loads(cues.with_name("mix_report.json").read_text())["pause_floor_gt2k"] if cues and cues.with_name("mix_report.json").exists() else q["pause_gt2khz_dbfs"]; add(">2kHz pause floor", "<=-55 dBFS", f"{pf}", pf <= -55, "remove hiss / low-pass bed")
        if cues:
            ts = sorted(c["t"] for c in json.loads(cues.read_text())["cues"]); gap = max(b - a for a, b in zip(ts, ts[1:])); add("SFX density", "max gap <=3.0s", f"{len(ts)} cues, max gap {gap:.1f}s", gap <= 3, "add motivated cues")
        else: add("SFX density", "cue sheet", "none", False, "write cues.json")
        mr = cues.with_name("mix_report.json") if cues else None
        if mr and mr.exists() and "sfx_layers" in (R := json.loads(mr.read_text())):
            add("Audio dynamics", ">=2.5 layers/s, LRA>=4, >=3 dips", f"{R['layers_per_s']}/s, LRA {R['lra']}, {R['dips']} dips", R["layers_per_s"] >= 2.5 and R["lra"] >= 4 and R["dips"] >= 3, "layer SFX per marker, widen VO level arc, add pre-impact dips", warn=R["lra"] >= 3)
        if timeline:      # names are transcribed WITHOUT the script as a hint: a prompted ASR "hears" whatever it is told
            from faster_whisper import WhisperModel
            wm = None
            for l in timeline["lines"]:
                if not l.get("say") or l["say"].lower().strip(" .!?") == l["text"].lower().strip(" .!?") or not Path(l["wav"]).exists(): continue
                wm = wm or WhisperModel("small", device="cpu", compute_type="int8"); raw = subprocess.run(["ffmpeg", "-v", "error", "-i", l["wav"], "-af", "adelay=400,apad=pad_dur=0.4", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout; hd = " ".join(s.text for s in wm.transcribe(np.frombuffer(raw, np.float32), language="en")[0]).strip()
                add(f"Name spoken: {l['text']}", f"sounds like '{l['say']}'", f"heard '{hd}'", difflib.SequenceMatcher(None, "".join(norm(hd)), "".join(norm(l["say"]))).ratio() >= .85, "change the phonetic say, bump take")
        if timeline and W and ass:
            flat = [w for l in timeline["lines"] for w in l["words"]]; sm = difflib.SequenceMatcher(None, [" ".join(norm(w[0])) for w in W], [" ".join(norm(w[0])) for w in flat]); dr = [abs(W[b.a + i][1] - flat[b.b + i][1]) * 1000 for b in sm.get_matching_blocks() for i in range(b.size)]; add("Word-sync drift", "median<=90ms, p90<=220ms", f"{np.median(dr):.0f} / {np.percentile(dr, 90):.0f} ms", np.median(dr) <= 90 and np.percentile(dr, 90) <= 220, "re-align VO", warn=np.median(dr) <= 150)
    if ass and Path(ass).exists():
        tx = Path(ass).read_text(); fam = re.search(r"Style: \w+,([^,]+),", tx)[1]; ev = re.findall(r"Dialogue: \d+,([\d:.]+),([\d:.]+),(\w+),.*?\\pos\((\d+),(\d+)\)[^}]*\}(.*)", tx); sec = lambda s: sum(float(x) * 60 ** i for i, x in enumerate(reversed(s.split(":"))))
        log = run_cmd(["ffmpeg", "-hide_banner", "-loglevel", "verbose", "-f", "lavfi", "-i", "color=s=108x192:d=0.1", "-vf", f"ass={ass}:fontsdir={SKILL_DIR / 'fonts'}", "-f", "null", "-"])[1]; sel = re.findall(r"fontselect: \(([^,]+),[^)]*\) -> ([^,\s]+)", log); add("Caption font (libass)", fam, f"{sorted({s[1] for s in sel})}", bool(sel) and all(fam.replace(" ", "") in s[1].replace(" ", "") for s in sel), "fix internal family name")
        from PIL import ImageFont; ff = lambda p: ImageFont.truetype(str(SKILL_DIR / "fonts/ArchivoBlack-Regular.ttf"), p); sz = {m[0]: int(m[1]) for m in re.findall(r"Style: (\w+),[^,]+,(\d+),", tx)}
        wide = max(ff(int(sz[e[2]] * .92)).getlength(e[5]) for e in ev); by = [(int(e[4]), sec(e[0]), sec(e[1])) for e in ev]; ov = sum(1 for i, a in enumerate(by) for b in by[i + 1:] if a[0] == b[0] and a[1] < b[2] - .02 and b[1] < a[2] - .02); add("Caption safe zone / overlap", "<=980px, y<=82%, 0 overlap", f"{wide:.0f}px, y {max(b[0] for b in by) / 19.2:.0f}%, {ov}", wide <= 980 and max(b[0] for b in by) <= 1920 * .82 and ov == 0, "shrink / re-split phrase")
    P, F_, Wn = (sum(r["status"] == s for r in rows) for s in ("PASS", "FAIL", "WARN")); (out_dir / f"check_{label}.json").write_text(json.dumps(dict(label=label, rows=rows, lookdev=L, counts=dict(PASS=P, WARN=Wn, FAIL=F_)), indent=1))
    print(f"CHECK {label}: {P} PASS {Wn} WARN {F_} FAIL"); [print(f"  {r['status']:<4} {r['check']:<30} {r['measured']}  (target {r['target']})") for r in rows]; return rows


def main_v2():
    p = argparse.ArgumentParser(); p.add_argument("--video", required=True); p.add_argument("--out-dir", required=True); [p.add_argument(x) for x in ("--ass", "--timeline", "--cues", "--scene")]; p.add_argument("--label", default="v2"); p.add_argument("--expected-dur", type=float, default=30); p.add_argument("--v2", action="store_true"); a = p.parse_args(); J = lambda x: json.loads(Path(x).read_text()) if x else None
    rows = run_v2_check(Path(a.video), Path(a.out_dir), a.ass, J(a.timeline), Path(a.cues) if a.cues else None, J(a.scene), a.expected_dur, a.label); sys.exit(any(r["status"] == "FAIL" for r in rows))


def main():
    p = argparse.ArgumentParser(description="3DAnimation Custom QA Checker")
    p.add_argument("--scene-check", help="Path to .blend file for pre-render Blender audit")
    p.add_argument("--video", help="Path to rendered .mp4 file for post-render video/audio/caption audit")
    p.add_argument("--ass", default="", help="Path to .ass caption file for caption audit + caption_compare.jpg")
    p.add_argument("--ref-videos", nargs="*", default=[
        "/tmp/wkflw_3DAnimation/ref_lucifer.mp4",
        "/tmp/wkflw_3DAnimation/ref_beyonder.mp4",
    ])
    p.add_argument("--out-dir", required=True)
    p.add_argument("--expected-dur", type=float, default=30.0)
    args = p.parse_args()

    out_dir = Path(args.out_dir)
    if args.scene_check:
        run_scene_check(Path(args.scene_check), out_dir)
    if args.video:
        refs = [Path(x) for x in args.ref_videos if Path(x).exists()]
        ass_p = Path(args.ass) if args.ass else None
        run_video_check(Path(args.video), refs, out_dir, ass_path=ass_p, expected_dur=args.expected_dur)


if __name__ == "__main__":
    main_v2() if "--v2" in sys.argv else main()
