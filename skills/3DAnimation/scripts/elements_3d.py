#!/usr/bin/env python3
"""
Phase 4 Reusable 3D Elements Engine ("The 3D Thing") for `3DAnimation` (Blender 5.2+).

Implements all 5 focal non-background 3D elements documented in `references/elements_3d_dna.json`
and upgraded in `references/UPGRADE_PLAN.md` (3D-U1 .. 3D-U4):
  - E1: True 3D Lit Intro Fake-Out Roulette Card Carousel (`build_intro_roulette_carousel`)
  - E2: Deeply Extruded & Beveled Metallic Cinzel 3D Hero Title Card (`build_hero_3d_title_card`)
  - E3: World-Anchored Floating Mother Box / Hero Energy Artifact (`build_mother_box_artifact`)
  - E4: Monumental Sacred-Geometry / Omega Portal Ring (`build_omega_portal_ring`)
  - E5: World-Anchored Zigzag 3D Omega Energy Beams + NASA Asteroid Debris (`build_omega_beams_and_debris`)

Also provides crisp PIL texture generators for Roulette cards so the script runs cleanly both
inside Blender and standalone via `python3 scripts/elements_3d.py --gen-roulette-cards`.
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent

try:
    import bmesh
    import bpy
    from mathutils import Euler, Matrix, Vector
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False

if IN_BLENDER:
    sys.path.insert(0, str(SKILL_DIR / "scripts"))
    import scene_helpers as sh


# ---------------------------------------------------------------------------
# 0. Keyframe Easing & Overshoot Helpers (Blender 5.2 Slotted Actions Safe)
# ---------------------------------------------------------------------------
def set_interpolation_mode(id_block, mode="BEZIER", f_min=None, f_max=None):
    for fc in sh.get_object_fcurves(id_block):
        for kp in fc.keyframe_points:
            x = kp.co.x
            if (f_min is None or x >= f_min - 0.1) and (f_max is None or x <= f_max + 0.1):
                kp.interpolation = mode
                if mode == "BEZIER":
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"


def keyframe_visibility(obj, f_show: int, f_hide: int):
    """Toggle render & viewport visibility cleanly at exact shot boundaries."""
    for prop in ("hide_render", "hide_viewport"):
        setattr(obj, prop, True)
        obj.keyframe_insert(prop, frame=max(1, f_show - 1))
        setattr(obj, prop, False)
        obj.keyframe_insert(prop, frame=f_show)
        setattr(obj, prop, True)
        obj.keyframe_insert(prop, frame=f_hide)
    set_interpolation_mode(obj, "CONSTANT")


def keyframe_visibility_hierarchy(root_obj, f_show: int, f_hide: int):
    for o in [root_obj] + list(root_obj.children_recursive):
        keyframe_visibility(o, f_show, f_hide)


def keyframe_overshoot_scale(obj, f_enter: int, f_peak: int, f_settle: int, s_start=0.76, s_over=1.06, s_final=1.0):
    """Back-Out overshoot scale slam (3D-U2): s_start -> s_over -> s_final."""
    obj.scale = (s_start, s_start, s_start)
    obj.keyframe_insert("scale", frame=f_enter)
    obj.scale = (s_over, s_over, s_over)
    obj.keyframe_insert("scale", frame=f_peak)
    obj.scale = (s_final, s_final, s_final)
    obj.keyframe_insert("scale", frame=f_settle)
    set_interpolation_mode(obj, "BEZIER", f_enter, f_settle)


# ---------------------------------------------------------------------------
# 1. High-Res Roulette Card Texture Generator (Pure Python PIL)
# ---------------------------------------------------------------------------
def generate_roulette_card_textures(out_dir: Path, hero_portrait_path: Path = None) -> list[dict]:
    """
    Generate crisp 512x720 PNG card faces for the E1 Intro Roulette Carousel:
      0: SATURN  | 1: A COMET | 2: A PEBBLE (Fake-out!) | 3: DARKSEID (Hero Twist!)
      4: A TITAN | 5: NEBULA  | 6: APOKOLIPS
    """
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    out_dir.mkdir(parents=True, exist_ok=True)
    W, H = 512, 720
    font_path = SKILL_DIR / "fonts" / "Montserrat-Black.ttf"
    try:
        f_title = ImageFont.truetype(str(font_path), 52)
        f_sub = ImageFont.truetype(str(SKILL_DIR / "fonts" / "Montserrat-ExtraBold.ttf"), 24)
    except Exception:
        f_title = ImageFont.load_default()
        f_sub = f_title

    cards_spec = [
        ("SATURN", "GAS GIANT", (24, 18, 42), (186, 138, 86), "saturn"),
        ("A COMET", "ICE SHARD", (14, 24, 48), (110, 195, 255), "comet"),
        ("A PEBBLE", "COLD GRANITE", (38, 34, 32), (168, 152, 134), "pebble"),
        ("DARKSEID", "NEW GOD", (42, 10, 14), (255, 86, 36), "hero"),
        ("A STAR", "SOLAR CORE", (48, 22, 8), (255, 206, 78), "star"),
        ("A SHADOW", "VOID ECHO", (18, 14, 36), (132, 92, 220), "shadow"),
        ("APOKOLIPS", "FIRE WORLD", (44, 12, 10), (242, 112, 42), "apokolips"),
    ]

    results = []
    for idx, (label, sub, bg_rgb, acc_rgb, motif) in enumerate(cards_spec):
        im = Image.new("RGB", (W, H), bg_rgb)
        d = ImageDraw.Draw(im)

        # Radial luminous backdrop gradient
        cx, cy = W // 2, int(H * 0.43)
        for r in range(280, 10, -8):
            t = 1.0 - (r / 280.0)
            col = tuple(min(255, int(bg_rgb[k] * (1.0 - 0.65 * t) + acc_rgb[k] * (0.65 * t))) for k in range(3))
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)

        # Subtle star specks
        for k in range(42):
            sx = (k * 97 + idx * 53) % (W - 40) + 20
            sy = (k * 61 + idx * 37) % (H - 180) + 20
            d.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=(235, 240, 255))

        if motif == "hero" and hero_portrait_path and Path(hero_portrait_path).exists():
            # Paste actual rendered Darkseid Face ECU portrait cleanly!
            port = Image.open(hero_portrait_path).convert("RGB")
            pw, ph = port.size
            # Crop centered square/portrait onto card window
            target_w, target_h = W - 44, int(H * 0.72)
            scale = max(target_w / pw, target_h / ph)
            nw, nh = int(pw * scale), int(ph * scale)
            port_r = port.resize((nw, nh), Image.Resampling.LANCZOS)
            x0 = (nw - target_w) // 2
            y0 = max(0, (nh - target_h) // 3)
            crop = port_r.crop((x0, y0, x0 + target_w, y0 + target_h))
            im.paste(crop, (22, 22))
        elif motif == "saturn":
            d.ellipse([cx - 120, cy - 120, cx + 120, cy + 120], fill=(192, 146, 94), outline=(240, 206, 152), width=4)
            for band in range(-70, 80, 22):
                d.line([(cx - 108, cy + band), (cx + 108, cy + band)], fill=(142, 98, 56), width=8)
            d.arc([cx - 210, cy - 45, cx + 210, cy + 45], start=350, end=190, fill=(238, 202, 142), width=16)
        elif motif == "pebble":
            # Humble grey granite rock (classic fake-out decoy!)
            pts = [(cx - 125, cy + 55), (cx - 100, cy - 60), (cx - 15, cy - 105),
                   (cx + 95, cy - 70), (cx + 130, cy + 25), (cx + 60, cy + 95), (cx - 65, cy + 98)]
            d.polygon(pts, fill=(116, 118, 124), outline=(176, 178, 184), width=5)
            d.polygon([(cx - 15, cy - 105), (cx + 95, cy - 70), (cx + 25, cy + 10), (cx - 55, cy - 15)], fill=(148, 150, 156))
            d.polygon([(cx - 55, cy - 15), (cx + 25, cy + 10), (cx + 60, cy + 95), (cx - 65, cy + 98)], fill=(80, 84, 92))
        elif motif == "star":
            for rr, cc in [(155, (255, 162, 32)), (118, (255, 220, 88)), (75, (255, 248, 210))]:
                d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=cc)
        elif motif == "comet":
            d.polygon([(cx + 180, cy - 180), (cx - 20, cy + 40), (cx + 45, cy + 80)], fill=(130, 210, 255))
            d.ellipse([cx - 65, cy + 10, cx + 45, cy + 120], fill=(225, 245, 255))
        elif motif == "apokolips":
            d.ellipse([cx - 135, cy - 135, cx + 135, cy + 135], fill=(56, 20, 16), outline=(255, 92, 28), width=6)
            for k in range(6):
                a = math.radians(k * 60 + 18)
                d.line([(cx, cy), (cx + int(125 * math.cos(a)), cy + int(125 * math.sin(a)))], fill=(255, 110, 32), width=10)
        else:
            d.ellipse([cx - 115, cy - 115, cx + 115, cy + 115], fill=(32, 24, 64), outline=(160, 118, 255), width=8)

        # Bottom nameplate bar + metallic border frame
        is_hero = (motif == "hero")
        border_col = (255, 198, 76) if is_hero else (196, 174, 128)
        d.rectangle([0, H - 158, W, H], fill=(12, 13, 20))
        d.line([(16, H - 158), (W - 16, H - 158)], fill=border_col, width=6)
        d.rectangle([10, 10, W - 10, H - 10], outline=border_col, width=12 if is_hero else 8)

        # Centered crisp title & subtitle
        tb = d.textbbox((0, 0), label, font=f_title)
        tw = tb[2] - tb[0]
        d.text(((W - tw) // 2, H - 138), label, fill=(255, 224, 118) if is_hero else (246, 248, 255), font=f_title)
        sb = d.textbbox((0, 0), sub, font=f_sub)
        sw = sb[2] - sb[0]
        d.text(((W - sw) // 2, H - 68), sub, fill=(255, 112, 68) if is_hero else (164, 178, 204), font=f_sub)

        fp = out_dir / f"card_{idx:02d}_{motif}.png"
        im.save(fp)
        results.append({"index": idx, "label": label, "motif": motif, "path": str(fp)})

    return results


# ---------------------------------------------------------------------------
# 2. E1 — True 3D Lit Intro Roulette Card Carousel (Camera-Locked 3D HUD)
# ---------------------------------------------------------------------------
def build_intro_roulette_carousel(
    cam_obj,
    card_textures: list[dict],
    armor_manifest: dict,
    gold_manifest: dict,
    f_start: int = 1,
    f_fakeout_stop: int = 44,
    f_twist_start: int = 62,
    f_twist_lock: int = 74,
    f_exit: int = 86,
):
    """
    Build a real lit 3D Blender card carousel parented cleanly in front of `cam_obj` (3D-U1):
      - Positioned in camera local space at Z = -2.25m, Y = +0.06m (screen Y ~42-62%)
      - Top & bottom dark-obsidian metallic track rails with golden tick notches
      - 7 beveled 3D metallic card frames sliding horizontally along X
      - Glowing central laser selector needle
      - Rapid Cubic-Out spin -> fake-out hold on Card #2 ('A PEBBLE') -> Back-Out snap onto Card #3 ('DARKSEID') -> scale-pop exit!
    """
    col = bpy.data.collections.new("Elem3D_E1_Roulette")
    bpy.context.scene.collection.children.link(col)

    hud_root = bpy.data.objects.new("E1_Roulette_Root", None)
    hud_root["element_3d_id"] = "E1_intro_roulette_carousel"
    hud_root["hold_frames"] = f_exit - f_start
    col.objects.link(hud_root)
    hud_root.parent = cam_obj
    # In Blender camera local space: +X right, +Y up, -Z forward!
    hud_root.location = Vector((0.0, 0.08, -2.35))
    hud_root.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")

    mat_rail = sh.build_pbr_material(
        "Mat_E1_ObsidianRail", armor_manifest,
        tint=(0.03, 0.04, 0.07, 1.0), tint_factor=0.78, uv_scale=4.0,
        metallic_override=0.92, roughness_scale=0.45, roughness_bias=0.05,
        normal_strength=0.45, coat_weight=0.3,
    )
    mat_gold_frame = sh.build_pbr_material(
        "Mat_E1_GoldFrame", gold_manifest,
        tint=(0.82, 0.56, 0.18, 1.0), tint_factor=0.55, uv_scale=4.0,
        metallic_override=0.96, roughness_scale=0.35, roughness_bias=0.04,
        normal_strength=0.35, coat_weight=0.3,
    )
    mat_needle = sh.build_emissive_material("Mat_E1_LaserNeedle", (1.0, 0.36, 0.08, 1.0), strength=14.0)
    mat_tick = sh.build_emissive_material("Mat_E1_RailTick", (1.0, 0.72, 0.28, 1.0), strength=5.0)

    # Top & bottom metallic rails spanning full camera width
    card_w, card_h, card_gap = 0.44, 0.62, 0.50
    for sgn, rname in [(1.0, "E1_Rail_Top"), (-1.0, "E1_Rail_Bot")]:
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        rail = bpy.context.active_object
        rail.name = rname
        rail.scale = (2.4, 0.045, 0.045)
        bpy.ops.object.transform_apply(scale=True)
        sh.apply_smooth_bevel(rail, 0.008, 2)
        rail.data.materials.append(mat_rail)
        rail.parent = hud_root
        rail.location = (0.0, sgn * (card_h * 0.5 + 0.042), -0.02)
        for c in list(rail.users_collection):
            c.objects.unlink(rail)
        col.objects.link(rail)

    # Golden tick marks along rails
    me_t = bpy.data.meshes.new("E1_Ticks_Mesh")
    bm = bmesh.new()
    for i in range(-10, 11):
        for sgn in (-1.0, 1.0):
            m = Matrix.Translation((i * 0.11, sgn * (card_h * 0.5 + 0.042), 0.006))
            bmesh.ops.create_cube(bm, size=0.016, matrix=m)
    bm.to_mesh(me_t)
    bm.free()
    ticks = bpy.data.objects.new("E1_RailTicks", me_t)
    ticks.data.materials.append(mat_tick)
    ticks.parent = hud_root
    col.objects.link(ticks)

    # Central glowing selector needle (Z=+0.055 clearly in front of sliding cards)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.009, depth=card_h + 0.16)
    needle = bpy.context.active_object
    needle.name = "E1_SelectorNeedle"
    needle.data.materials.append(mat_needle)
    needle.parent = hud_root
    needle.location = (0.0, 0.0, 0.065)
    for c in list(needle.users_collection):
        c.objects.unlink(needle)
    col.objects.link(needle)

    # Sliding track parent
    track = bpy.data.objects.new("E1_CardTrack", None)
    col.objects.link(track)
    track.parent = hud_root

    # Repeat cards slightly so spinning carousel stays full left-to-right at all times
    strip_order = [0, 1, 4, 5, 6, 0, 1, 2, 3, 4, 5]  # Index 7 = card 2 ('A PEBBLE'), Index 8 = card 3 ('DARKSEID')!
    fakeout_slot = 7
    hero_slot = 8

    for slot_i, card_idx in enumerate(strip_order):
        ctex = card_textures[card_idx % len(card_textures)]
        is_hero = (slot_i == hero_slot)

        # Beveled 3D metallic frame box
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        frame = bpy.context.active_object
        frame.name = f"E1_CardFrame_{slot_i:02d}"
        frame.scale = (card_w, card_h, 0.026)
        bpy.ops.object.transform_apply(scale=True)
        sh.apply_smooth_bevel(frame, 0.009, 2)
        frame.data.materials.append(mat_gold_frame if is_hero else mat_rail)
        frame.parent = track
        frame.location = (slot_i * card_gap, 0.0, 0.0)
        for c in list(frame.users_collection):
            c.objects.unlink(frame)
        col.objects.link(frame)

        # Recessed high-res glowing card face plane (offset Z=+0.017, zero Z-fighting!)
        me_p = bpy.data.meshes.new(f"E1_CardFace_{slot_i:02d}_Mesh")
        bm_p = bmesh.new()
        hw, hh = card_w * 0.46, card_h * 0.465
        v0 = bm_p.verts.new((-hw, -hh, 0.018))
        v1 = bm_p.verts.new((hw, -hh, 0.018))
        v2 = bm_p.verts.new((hw, hh, 0.018))
        v3 = bm_p.verts.new((-hw, hh, 0.018))
        f = bm_p.faces.new((v0, v1, v2, v3))
        uv_l = bm_p.loops.layers.uv.new("UVMap")
        for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            lp[uv_l].uv = uv
        bm_p.to_mesh(me_p)
        bm_p.free()

        face_obj = bpy.data.objects.new(f"E1_CardFace_{slot_i:02d}", me_p)
        face_obj.parent = frame
        col.objects.link(face_obj)

        cmat = bpy.data.materials.new(f"Mat_E1_Card_{slot_i:02d}")
        cmat.use_nodes = True
        nt = cmat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.22
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.45
        bsdf.inputs["Emission Strength"].default_value = 0.85 if is_hero else 0.55
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = sh._load_img(ctex["path"], "sRGB")
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.08
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        face_obj.data.materials.append(cmat)

        # Pop hero card forward slightly on twist lock!
        if is_hero:
            frame.location.z = 0.0
            frame.keyframe_insert("location", frame=f_twist_start)
            frame.location.z = 0.065
            frame.keyframe_insert("location", frame=f_twist_lock)
            set_interpolation_mode(frame, "BEZIER", f_twist_start, f_twist_lock)

    # Animate track sliding: fast spin -> decelerate onto fake-out ('A PEBBLE') -> hold -> Back-Out snap to 'DARKSEID'!
    x_start = -1.0 * card_gap
    x_mid = -(fakeout_slot - 1.4) * card_gap
    x_fake = -fakeout_slot * card_gap
    x_over = -(hero_slot + 0.14) * card_gap  # Back-Out overshoot!
    x_hero = -hero_slot * card_gap

    keys = [
        (f_start, x_start),
        (int(f_start + (f_fakeout_stop - f_start) * 0.55), x_mid),
        (f_fakeout_stop, x_fake),
        (f_twist_start, x_fake),
        (f_twist_lock - 3, x_over),
        (f_twist_lock, x_hero),
        (f_exit - 4, x_hero),
    ]
    for fr, xv in keys:
        track.location = (xv, 0.0, 0.0)
        track.keyframe_insert("location", frame=fr)
    set_interpolation_mode(track, "BEZIER", f_start, f_exit)

    # Crisp fly-past / scale-out exit of the HUD root
    hud_root.location = Vector((0.0, 0.08, -2.35))
    hud_root.scale = (1.0, 1.0, 1.0)
    hud_root.keyframe_insert("location", frame=f_start)
    hud_root.keyframe_insert("scale", frame=f_start)
    hud_root.location = Vector((0.0, 0.08, -2.35))
    hud_root.scale = (1.0, 1.0, 1.0)
    hud_root.keyframe_insert("location", frame=f_exit - 6)
    hud_root.keyframe_insert("scale", frame=f_exit - 6)
    hud_root.location = Vector((0.0, 0.08, -0.95))
    hud_root.scale = (1.35, 1.35, 1.35)
    hud_root.keyframe_insert("location", frame=f_exit)
    hud_root.keyframe_insert("scale", frame=f_exit)
    set_interpolation_mode(hud_root, "BEZIER", f_exit - 6, f_exit)

    # Dedicated subtle HUD key light parented to hud_root so metallic frames gleam cleanly!
    ld = bpy.data.lights.new("E1_HUD_Light", "AREA")
    ld.energy = 18.0
    ld.color = (1.0, 0.86, 0.65)
    ld.size = 1.4
    hl = bpy.data.objects.new("E1_HUD_Light", ld)
    hl.parent = hud_root
    hl.location = (0.0, 0.45, 0.85)
    hl.rotation_euler = Euler((math.radians(24.0), 0.0, 0.0), "XYZ")
    col.objects.link(hl)

    keyframe_visibility_hierarchy(hud_root, f_start, f_exit)
    return hud_root


# ---------------------------------------------------------------------------
# 3. E2 — Deeply Beveled Metallic Cinzel 3D Hero Title Card
# ---------------------------------------------------------------------------
def build_hero_3d_title_card(
    cam_obj,
    main_title: str,
    subtitle: str,
    gold_manifest: dict,
    f_enter: int = 78,
    f_exit: int = 128,
):
    """
    Deeply extruded & beveled Cinzel-Bold 3D metallic hero title card (3D-U2):
      - Camera-locked in lower-mid frame (screen Y ~60-74%), clears Darkseid's face & 2D captions!
      - Back-Out overshoot scale slam (0.76 -> 1.06 -> 1.00) + sweeping metallic rim glint light.
    """
    col = bpy.data.collections.new("Elem3D_E2_HeroTitle")
    bpy.context.scene.collection.children.link(col)

    root = bpy.data.objects.new("E2_HeroTitle_Root", None)
    root["element_3d_id"] = "E2_hero_3d_title_card"
    root["hold_frames"] = f_exit - f_enter
    col.objects.link(root)
    root.parent = cam_obj
    root.location = Vector((0.0, -0.28, -2.25))

    font_path = SKILL_DIR / "fonts" / "Cinzel-Bold.ttf"
    bfont = bpy.data.fonts.load(str(font_path), check_existing=True)

    # Polished molten-gold metallic PBR + subtle self-illumination for unmistakable legibility
    mat_gold = sh.build_pbr_material(
        "Mat_E2_TitleGold", gold_manifest,
        tint=(0.94, 0.64, 0.18, 1.0), tint_factor=0.68, uv_scale=3.0,
        metallic_override=0.95, roughness_scale=0.32, roughness_bias=0.04,
        normal_strength=0.25, coat_weight=0.45, cavity_darkening=0.15,
    )
    bsdf = next(n for n in mat_gold.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.56, 0.14, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.65

    mat_sub = sh.build_pbr_material(
        "Mat_E2_TitleSub", gold_manifest,
        tint=(0.82, 0.88, 0.96, 1.0), tint_factor=0.80, uv_scale=3.0,
        metallic_override=0.88, roughness_scale=0.35, roughness_bias=0.05,
        normal_strength=0.20, coat_weight=0.30, cavity_darkening=0.10,
    )
    bsdf_s = next(n for n in mat_sub.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_s.inputs["Emission Color"].default_value = (0.85, 0.90, 1.0, 1.0)
    bsdf_s.inputs["Emission Strength"].default_value = 0.55

    # Main 3D extruded metallic title
    t_curve = bpy.data.curves.new("E2_MainTitle_Curve", "FONT")
    t_curve.body = main_title
    t_curve.font = bfont
    t_curve.align_x = "CENTER"
    t_curve.align_y = "CENTER"
    t_curve.size = 0.245
    t_curve.space_character = 1.08
    t_curve.extrude = 0.032
    t_curve.bevel_depth = 0.007
    t_curve.bevel_resolution = 3
    t_obj = bpy.data.objects.new("E2_MainTitle_3D", t_curve)
    t_obj.data.materials.append(mat_gold)
    t_obj.parent = root
    t_obj.location = (0.0, 0.02, 0.0)
    col.objects.link(t_obj)

    # Tracked uppercase subtitle beneath
    s_curve = bpy.data.curves.new("E2_SubTitle_Curve", "FONT")
    s_curve.body = subtitle
    s_curve.font = bfont
    s_curve.align_x = "CENTER"
    s_curve.align_y = "CENTER"
    s_curve.size = 0.088
    s_curve.space_character = 1.32
    s_curve.extrude = 0.016
    s_curve.bevel_depth = 0.003
    s_curve.bevel_resolution = 2
    s_obj = bpy.data.objects.new("E2_SubTitle_3D", s_curve)
    s_obj.data.materials.append(mat_sub)
    s_obj.parent = root
    s_obj.location = (0.0, -0.175, 0.0)
    col.objects.link(s_obj)

    # Dedicated sweeping specular glint light across the 3D title bevels
    ld = bpy.data.lights.new("E2_GlintLight", "POINT")
    ld.energy = 26.0
    ld.color = (1.0, 0.85, 0.58)
    ld.shadow_soft_size = 0.18
    glint = bpy.data.objects.new("E2_GlintLight", ld)
    glint.parent = root
    col.objects.link(glint)
    glint.location = (-0.95, 0.25, 0.45)
    glint.keyframe_insert("location", frame=f_enter)
    glint.location = (0.95, 0.18, 0.45)
    glint.keyframe_insert("location", frame=f_exit - 4)
    set_interpolation_mode(glint, "BEZIER", f_enter, f_exit)

    # Back-Out overshoot scale slam + slow majestic Z drift toward camera + clean exit
    keyframe_overshoot_scale(root, f_enter, f_enter + 5, f_enter + 10, s_start=0.72, s_over=1.07, s_final=1.0)
    root.location = Vector((0.0, -0.28, -2.42))
    root.keyframe_insert("location", frame=f_enter)
    root.location = Vector((0.0, -0.28, -2.18))
    root.keyframe_insert("location", frame=f_exit - 6)
    root.location = Vector((0.0, -0.28, -1.10))
    root.keyframe_insert("location", frame=f_exit)
    set_interpolation_mode(root, "BEZIER", f_enter, f_exit)

    keyframe_visibility_hierarchy(root, f_enter, f_exit)
    return root


# ---------------------------------------------------------------------------
# 4. E3 — World-Anchored Floating Mother Box Artifact (Casts Real Cycles Light!)
# ---------------------------------------------------------------------------
def build_mother_box_artifact(
    location: Vector,
    armor_manifest: dict,
    gold_manifest: dict,
    f_start: int = 1,
    f_end: int = 720,
):
    """
    World-anchored Apokoliptian Mother Box (3D-U3):
      - Beveled hammered-metal obsidian cube + glowing crimson-gold circuit core inlays
      - Dual counter-rotating beveled orbit rings + floating geometric energy shards
      - Real Cycles point light inside casting warm molten bounce onto Darkseid's palm & face!
    """
    col = bpy.data.collections.new("Elem3D_E3_MotherBox")
    bpy.context.scene.collection.children.link(col)

    root = bpy.data.objects.new("E3_MotherBox_Root", None)
    root["element_3d_id"] = "E3_floating_palm_artifact"
    root["hold_frames"] = 96
    root.location = Vector(location)
    col.objects.link(root)

    mat_shell = sh.build_pbr_material(
        "Mat_E3_BoxShell", armor_manifest,
        tint=(0.06, 0.08, 0.12, 1.0), tint_factor=0.72, uv_scale=4.0,
        metallic_override=0.92, roughness_scale=0.45, roughness_bias=0.06,
        normal_strength=0.60, coat_weight=0.35,
    )
    mat_gold = sh.build_pbr_material(
        "Mat_E3_BoxGold", gold_manifest,
        tint=(0.90, 0.62, 0.22, 1.0), tint_factor=0.52, uv_scale=4.0,
        metallic_override=0.96, roughness_scale=0.32, roughness_bias=0.04,
        normal_strength=0.35,
    )
    mat_glow = sh.build_emissive_material("Mat_E3_BoxCoreGlow", (1.0, 0.34, 0.06, 1.0), strength=16.0)

    # Inner incandescent core cube
    bpy.ops.mesh.primitive_cube_add(size=0.148)
    core = bpy.context.active_object
    core.name = "E3_MotherBox_Core"
    core.data.materials.append(mat_glow)
    core.parent = root
    for c in list(core.users_collection):
        c.objects.unlink(core)
    col.objects.link(core)

    # 8 corner armored shell brackets framing glowing circuit gaps
    me_sh = bpy.data.meshes.new("E3_BoxShell_Mesh")
    bm = bmesh.new()
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                m = Matrix.Translation((sx * 0.046, sy * 0.046, sz * 0.046))
                bmesh.ops.create_cube(bm, size=0.078, matrix=m)
    bm.to_mesh(me_sh)
    bm.free()
    shell = bpy.data.objects.new("E3_MotherBox_Shell", me_sh)
    sh.apply_smooth_bevel(shell, 0.006, 2)
    shell.data.materials.append(mat_shell)
    shell.parent = root
    col.objects.link(shell)

    # Dual counter-rotating beveled metallic orbit rings
    rings = []
    for idx, (r_maj, r_min, tilt) in enumerate([(0.165, 0.008, (0.55, 0.25, 0.0)), (0.205, 0.006, (-0.62, 0.48, 0.3))]):
        bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=16, major_radius=r_maj, minor_radius=r_min)
        ring = bpy.context.active_object
        ring.name = f"E3_OrbitRing_{idx}"
        for p in ring.data.polygons:
            p.use_smooth = True
        ring.data.materials.append(mat_gold if idx == 0 else mat_glow)
        ring.parent = root
        ring.rotation_euler = Euler(tilt, "XYZ")
        for c in list(ring.users_collection):
            c.objects.unlink(ring)
        col.objects.link(ring)
        rings.append(ring)

    # Floating octahedral energy shards around the box
    me_shards = bpy.data.meshes.new("E3_EnergyShards_Mesh")
    bm_s = bmesh.new()
    for k in range(8):
        ang = k * (2.0 * math.pi / 8.0)
        rad = 0.24 + (k % 2) * 0.045
        z_off = ((k % 3) - 1) * 0.055
        m = Matrix.Translation((rad * math.cos(ang), rad * math.sin(ang), z_off))
        bmesh.ops.create_icosphere(bm_s, subdivisions=1, radius=0.015, matrix=m)
    bm_s.to_mesh(me_shards)
    bm_s.free()
    shards = bpy.data.objects.new("E3_EnergyShards", me_shards)
    shards.data.materials.append(mat_glow)
    shards.parent = root
    col.objects.link(shards)

    # Real Cycles bounce point light casting molten light onto Darkseid's stone palm & jaw!
    ld = bpy.data.lights.new("E3_MotherBox_BounceLight", "POINT")
    ld.color = (1.0, 0.42, 0.12)
    ld.energy = 65.0
    ld.shadow_soft_size = 0.12
    pl = bpy.data.objects.new("E3_MotherBox_BounceLight", ld)
    pl.parent = root
    col.objects.link(pl)

    # Animate continuous sinusoidal levitation + multi-axis spin + ring counter-rotation
    base_z = root.location.z
    for fr in range(f_start, f_end + 1, 12):
        t = (fr - f_start) / 24.0
        root.location.z = base_z + 0.032 * math.sin(t * 2.4)
        root.keyframe_insert("location", frame=fr)
        core.rotation_euler = Euler((t * 0.65, t * 0.95, t * 0.45), "XYZ")
        core.keyframe_insert("rotation_euler", frame=fr)
        shell.rotation_euler = core.rotation_euler
        shell.keyframe_insert("rotation_euler", frame=fr)
        rings[0].rotation_euler = Euler((0.55 + t * 1.4, 0.25 - t * 0.9, t * 1.1), "XYZ")
        rings[0].keyframe_insert("rotation_euler", frame=fr)
        rings[1].rotation_euler = Euler((-0.62 - t * 1.2, 0.48 + t * 1.3, -t * 0.8), "XYZ")
        rings[1].keyframe_insert("rotation_euler", frame=fr)
        shards.rotation_euler = Euler((0.0, 0.0, -t * 1.1), "XYZ")
        shards.keyframe_insert("rotation_euler", frame=fr)
    for o in [root, core, shell, rings[0], rings[1], shards]:
        set_interpolation_mode(o, "BEZIER")
    return root


# ---------------------------------------------------------------------------
# 5. E4 — Monumental Sacred-Geometry / Omega Portal Ring (GeoNodes + PBR)
# ---------------------------------------------------------------------------
def build_omega_portal_ring(
    location: Vector,
    armor_manifest: dict,
    gold_manifest: dict,
    f_start: int = 1,
    f_end: int = 720,
    radius: float = 3.25,
):
    """
    Monumental Sacred-Geometry / Apokolips Halo Ring framing the hero silhouette (E4):
      - Concentric beveled obsidian-gold torus rings + Geometry Nodes radial sunburst spike array
      - Incandescent inner molten core casting warm golden-crimson rim glow
      - Continuous slow counter-rotation across all shots.
    """
    col = bpy.data.collections.new("Elem3D_E4_PortalRing")
    bpy.context.scene.collection.children.link(col)

    root = bpy.data.objects.new("E4_PortalRing_Root", None)
    root["element_3d_id"] = "E4_sacred_portal_ring"
    root["hold_frames"] = f_end - f_start
    root.location = Vector(location)
    col.objects.link(root)

    mat_dark = sh.build_pbr_material(
        "Mat_E4_RingObsidian", armor_manifest,
        tint=(0.04, 0.05, 0.08, 1.0), tint_factor=0.75, uv_scale=2.0,
        metallic_override=0.90, roughness_scale=0.50, roughness_bias=0.06,
        normal_strength=0.65,
    )
    mat_gold = sh.build_pbr_material(
        "Mat_E4_RingGold", gold_manifest,
        tint=(0.86, 0.56, 0.16, 1.0), tint_factor=0.55, uv_scale=2.2,
        metallic_override=0.95, roughness_scale=0.38, roughness_bias=0.05,
        normal_strength=0.45,
    )
    mat_glow = sh.build_emissive_material("Mat_E4_RingGlow", (1.0, 0.28, 0.06, 1.0), strength=14.0)

    # Outer & inner monumental rings oriented upright facing -Y (XZ plane)
    specs = [
        ("E4_OuterRing", radius * 1.12, 0.11, mat_dark),
        ("E4_GoldRing", radius * 1.00, 0.075, mat_gold),
        ("E4_GlowRing", radius * 0.92, 0.042, mat_glow),
    ]
    ring_objs = []
    for name, r_maj, r_min, mat in specs:
        bpy.ops.mesh.primitive_torus_add(major_segments=72, minor_segments=18, major_radius=r_maj, minor_radius=r_min)
        o = bpy.context.active_object
        o.name = name
        o.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
        bpy.ops.object.transform_apply(rotation=True)
        for p in o.data.polygons:
            p.use_smooth = True
        o.data.materials.append(mat)
        o.parent = root
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
        ring_objs.append(o)

    # Radial sunburst sacred-geometry fins around the outer ring (clean bmesh radial array)
    me_rays = bpy.data.meshes.new("E4_SunburstRays_Mesh")
    bm = bmesh.new()
    n_rays = 36
    for i in range(n_rays):
        ang = i * (2.0 * math.pi / n_rays)
        ray_len = 0.65 if (i % 3 == 0) else 0.34
        ray_w = 0.055 if (i % 3 == 0) else 0.032
        r_mid = radius * 1.15 + ray_len * 0.5
        mat_rot = Matrix.Rotation(ang, 4, "Y")
        mat_pos = Matrix.Translation((r_mid * math.cos(ang), 0.0, r_mid * math.sin(ang)))
        # Create tapered spoke along radial direction
        m = mat_pos @ Matrix.Rotation(-ang, 4, "Y") @ Matrix.Diagonal((ray_len, 0.045, ray_w, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    bm.to_mesh(me_rays)
    bm.free()
    rays = bpy.data.objects.new("E4_SunburstRays", me_rays)
    sh.apply_smooth_bevel(rays, 0.008, 1)
    rays.data.materials.append(mat_gold)
    rays.parent = root
    col.objects.link(rays)

    # Slow hypnotic counter-rotation around Y axis (ring normal!)
    ring_objs[0].rotation_euler = (0, 0, 0)
    ring_objs[0].keyframe_insert("rotation_euler", frame=f_start)
    ring_objs[0].rotation_euler = (0, math.radians(55.0), 0)
    ring_objs[0].keyframe_insert("rotation_euler", frame=f_end)

    rays.rotation_euler = (0, 0, 0)
    rays.keyframe_insert("rotation_euler", frame=f_start)
    rays.rotation_euler = (0, math.radians(-70.0), 0)
    rays.keyframe_insert("rotation_euler", frame=f_end)

    for o in [ring_objs[0], rays]:
        set_interpolation_mode(o, "LINEAR")
    return root


# ---------------------------------------------------------------------------
# 6. E5 — World-Anchored Zigzag 3D Omega Beams + NASA 3D Asteroid Debris
# ---------------------------------------------------------------------------
def build_omega_beams_and_debris(
    eye_left_world: Vector,
    eye_right_world: Vector,
    target_asteroid_loc: Vector,
    nasa_glb_path: Path,
    rock_manifest: dict,
    f_fire_start: int = 440,
    f_impact: int = 468,
    f_end: int = 580,
):
    """
    Signature Darkseid Zigzag 3D Omega Beams striking a real NASA 3D Asteroid (E5):
      - Dual jagged right-angled 3D curve tubes (inner bright incandescent core + outer plasma sheath)
      - Animated `bevel_factor_end` traveling progressively from eyes -> sharp 3D turns -> target asteroid!
      - Real NASA 3D `1999_RQ36_asteroid.glb` + tumbling beveled stone debris shards + dynamic impact flash!
    """
    col = bpy.data.collections.new("Elem3D_E5_OmegaBeams")
    bpy.context.scene.collection.children.link(col)

    root = bpy.data.objects.new("E5_OmegaBeams_Root", None)
    root["element_3d_id"] = "E5_energy_beams_and_debris"
    root["hold_frames"] = f_end - f_fire_start
    col.objects.link(root)

    mat_core = sh.build_emissive_material("Mat_E5_BeamCore", (1.0, 0.025, 0.005, 1.0), strength=15.0)
    mat_sheath = sh.build_emissive_material("Mat_E5_BeamSheath", (1.0, 0.012, 0.002, 1.0), strength=4.8)

    # Sharp signature zigzag waypoints for Left and Right Omega Beams
    tgt = Vector(target_asteroid_loc)
    el = Vector(eye_left_world)
    er = Vector(eye_right_world)
    paths = [
        ("L", [
            el,
            el + Vector((0.35, -1.25, 0.12)),
            el + Vector((-0.65, -2.05, 0.52)),
            el + Vector((0.75, -3.10, -0.15)),
            tgt + Vector((0.18, 0.25, 0.12)),
        ]),
        ("R", [
            er,
            er + Vector((-0.42, -1.15, -0.18)),
            er + Vector((0.68, -2.20, 0.35)),
            er + Vector((-0.60, -3.20, 0.22)),
            tgt + Vector((-0.18, 0.25, -0.10)),
        ]),
    ]

    beam_objs = []
    for side, pts in paths:
        for layer, rad, mat in [("Core", 0.036, mat_core), ("Sheath", 0.068, mat_sheath)]:
            cd = bpy.data.curves.new(f"E5_Beam_{side}_{layer}", "CURVE")
            cd.dimensions = "3D"
            cd.bevel_depth = rad
            cd.bevel_resolution = 4
            sp = cd.splines.new("POLY")
            sp.points.add(len(pts) - 1)
            for idx, pt in enumerate(pts):
                sp.points[idx].co = (pt.x, pt.y, pt.z, 1.0)
            bo = bpy.data.objects.new(f"E5_Beam_{side}_{layer}", cd)
            bo.data.materials.append(mat)
            bo.parent = root
            col.objects.link(bo)

            # Progressive zigzag beam extension along path (already erupting at cut frame!)
            cd.bevel_factor_end = 0.14
            cd.keyframe_insert("bevel_factor_end", frame=f_fire_start)
            cd.bevel_factor_end = 1.0
            cd.keyframe_insert("bevel_factor_end", frame=f_impact)
            cd.bevel_factor_end = 1.0
            cd.keyframe_insert("bevel_factor_end", frame=f_end - 8)
            set_interpolation_mode(cd, "BEZIER", f_fire_start, f_impact)
            beam_objs.append(bo)

    # Import real Public Domain NASA 3D Asteroid at target impact coordinates
    ast_root = bpy.data.objects.new("E5_NASA_Asteroid_Root", None)
    ast_root.location = tgt
    ast_root.parent = root
    col.objects.link(ast_root)

    if nasa_glb_path and Path(nasa_glb_path).exists():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(nasa_glb_path))
        new_objs = [o for o in bpy.data.objects if o not in before]
        mat_ast = sh.build_pbr_material(
            "Mat_E5_AsteroidRock", rock_manifest,
            tint=(0.085, 0.082, 0.098, 1.0), tint_factor=0.68, uv_scale=1.6,
            metallic_override=0.08, roughness_scale=0.84, roughness_bias=0.06,
            normal_strength=1.25, ao_strength=0.62, cavity_darkening=0.40,
        )
        # Bake normalized scale (~1.25m diameter) into mesh vertices AND fix inward LWO normals!
        max_dim = 0.01
        for o in new_objs:
            if o.type == "MESH":
                max_dim = max(max_dim, max(o.dimensions))
        sf = 1.25 / max_dim
        for o in new_objs:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            col.objects.link(o)
            if o.type == "MESH":
                o.data.transform(Matrix.Diagonal((sf * o.scale.x, sf * o.scale.y, sf * o.scale.z, 1.0)))
                o.scale = (1.0, 1.0, 1.0)
                o.location = o.location * sf
                # Fix NASA LWO->GLB broken custom split normals + missing UV map (prevents black Tangent-space NormalMap!)
                for aname in list(o.data.attributes.keys()):
                    if "normal" in aname.lower():
                        try:
                            o.data.attributes.remove(o.data.attributes[aname])
                        except Exception:
                            pass
                bm_a = bmesh.new()
                bm_a.from_mesh(o.data)
                bmesh.ops.recalc_face_normals(bm_a, faces=bm_a.faces)
                bm_a.faces.ensure_lookup_table()
                ctr = sum((v.co for v in bm_a.verts), Vector()) / max(1, len(bm_a.verts))
                outward_dots = [f.normal.dot(f.calc_center_median() - ctr) for f in bm_a.faces]
                if outward_dots and (sum(1 for d in outward_dots if d < 0.0) > len(outward_dots) * 0.5):
                    bmesh.ops.reverse_faces(bm_a, faces=bm_a.faces)
                # Ensure valid UVMap so Tangent-space NormalMap never collapses to black!
                uv_layer = bm_a.loops.layers.uv.active or bm_a.loops.layers.uv.new("UVMap")
                for f in bm_a.faces:
                    for lp in f.loops:
                        dv = lp.vert.co - ctr
                        rr = max(dv.length, 1e-6)
                        u = 0.5 + math.atan2(dv.y, dv.x) / (2.0 * math.pi)
                        v = 0.5 + math.asin(max(-1.0, min(1.0, dv.z / rr))) / math.pi
                        lp[uv_layer].uv = (u, v)
                bm_a.to_mesh(o.data)
                bm_a.free()
                o.data.update()
                for poly in o.data.polygons:
                    poly.use_smooth = True
                o.data.materials.clear()
                o.data.materials.append(mat_ast)
            elif o.parent is None:
                o.scale = (1.0, 1.0, 1.0)
            if o.parent is None:
                o.parent = ast_root

    # Craggy angular volcanic rock shards exploding outward on impact (matching asteroid albedo!)
    mat_shard = sh.build_pbr_material(
        "Mat_E5_DebrisShard", rock_manifest,
        tint=(0.065, 0.062, 0.075, 1.0), tint_factor=0.76, uv_scale=2.4,
        metallic_override=0.08, roughness_scale=0.88, roughness_bias=0.06,
        normal_strength=1.10, cavity_darkening=0.42,
    )
    for k in range(12):
        ang = k * (2.0 * math.pi / 12.0)
        elev = ((k % 3) - 1) * 0.48
        dir_v = Vector((math.cos(ang), math.sin(ang) * 0.65, elev)).normalized()
        rad = 0.085 + (k % 3) * 0.032
        me_sh = bpy.data.meshes.new(f"E5_Shard_{k:02d}_Mesh")
        bm_sh = bmesh.new()
        bmesh.ops.create_icosphere(bm_sh, subdivisions=1, radius=rad)
        # Deform vertices deterministically into jagged angular volcanic rock chunks + add spherical UVMap!
        for vi, v in enumerate(bm_sh.verts):
            s_x = 0.65 + 0.70 * abs(math.sin(k * 2.1 + vi * 1.7))
            s_y = 0.55 + 0.65 * abs(math.cos(k * 1.3 + vi * 2.3))
            s_z = 0.60 + 0.60 * abs(math.sin(k * 3.1 - vi * 1.1))
            v.co = Vector((v.co.x * s_x, v.co.y * s_y, v.co.z * s_z))
        uv_sh = bm_sh.loops.layers.uv.new("UVMap")
        for f in bm_sh.faces:
            for lp in f.loops:
                dv = lp.vert.co
                rr = max(dv.length, 1e-6)
                lp[uv_sh].uv = (0.5 + math.atan2(dv.y, dv.x) / (2.0 * math.pi), 0.5 + math.asin(max(-1.0, min(1.0, dv.z / rr))) / math.pi)
        bm_sh.to_mesh(me_sh)
        bm_sh.free()
        sh_o = bpy.data.objects.new(f"E5_Shard_{k:02d}", me_sh)
        sh_o.data.materials.append(mat_shard)
        sh_o.parent = ast_root
        col.objects.link(sh_o)

        # Hover tightly near asteroid before impact, then shatter radially outward!
        p0 = dir_v * (0.72 + (k % 2) * 0.22)
        p1 = dir_v * (1.75 + (k % 3) * 0.40)
        sh_o.location = p0
        sh_o.rotation_euler = Euler((k * 0.4, k * 0.7, 0.0), "XYZ")
        sh_o.keyframe_insert("location", frame=f_fire_start)
        sh_o.keyframe_insert("rotation_euler", frame=f_fire_start)
        sh_o.location = p0 + dir_v * 0.08
        sh_o.keyframe_insert("location", frame=f_impact)
        sh_o.location = p1
        sh_o.rotation_euler = Euler((k * 0.4 + 3.6, k * 0.7 + 4.2, 2.8), "XYZ")
        sh_o.keyframe_insert("location", frame=f_end)
        sh_o.keyframe_insert("rotation_euler", frame=f_end)
        set_interpolation_mode(sh_o, "BEZIER", f_fire_start, f_end)

    # Rotate main asteroid continuously + jolt at impact
    ast_root.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    ast_root.keyframe_insert("rotation_euler", frame=f_fire_start)
    ast_root.rotation_euler = Euler((0.8, 1.4, 1.1), "XYZ")
    ast_root.keyframe_insert("rotation_euler", frame=f_end)
    set_interpolation_mode(ast_root, "BEZIER", f_fire_start, f_end)

    # Calibrated dynamic crimson impact flash light (ignites on f_impact without blowing shards white!)
    ld = bpy.data.lights.new("E5_ImpactFlash", "POINT")
    ld.color = (1.0, 0.16, 0.03)
    ld.shadow_soft_size = 0.55
    fl = bpy.data.objects.new("E5_ImpactFlash", ld)
    fl.parent = ast_root
    fl.location = (-0.55, 0.85, 0.18)
    col.objects.link(fl)
    ld.energy = 0.0
    ld.keyframe_insert("energy", frame=f_fire_start)
    ld.energy = 0.0
    ld.keyframe_insert("energy", frame=f_impact - 2)
    ld.energy = 420.0
    ld.keyframe_insert("energy", frame=f_impact + 2)
    ld.energy = 160.0
    ld.keyframe_insert("energy", frame=f_end)

    keyframe_visibility_hierarchy(root, f_fire_start, f_end)
    return root


def main():
    p = argparse.ArgumentParser(description="3DAnimation 3D Elements Utility")
    p.add_argument("--gen-roulette-cards", action="store_true")
    p.add_argument("--out-dir", default=str(SKILL_DIR / "assets" / "decals" / "roulette_cards"))
    p.add_argument("--hero-portrait", default="/tmp/wkflw_3DAnimation/turnaround/turn_3.png")
    args = p.parse_args()
    if args.gen_roulette_cards:
        hp = Path(args.hero_portrait) if args.hero_portrait else None
        res = generate_roulette_card_textures(Path(args.out_dir), hp)
        print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
