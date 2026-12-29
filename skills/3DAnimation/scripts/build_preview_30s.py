#!/usr/bin/env python3
"""
Phase 5 Blender 5.2+ Scene Builder for the 30-Second Preview Gate (`preview_30s.blend`).

Strictly enforces `3DAnimation` rules:
  - Loads LOCKED `assets/characters/hero_char.blend` via `scene_helpers.load_locked_hero_character()` (NEVER rebuilds!)
  - Multi-source CC0/PD PBR & HDRI & NASA 3D Asteroid (`resolved_assets.json`)
  - All 5 upgraded focal 3D elements (`elements_3d.py`: E1 Roulette, E2 Cinzel 3D Title,
    E3 Lit Mother Box, E4 Sacred Omega Portal Ring, E5 Zigzag Omega Beams + NASA Asteroid)
  - 7 distinct curved camera shots (720 frames @ 24fps = 30.00s) with 1-frame crisp hard cuts
  - Cycles GPU (CUDA on Tesla T4) + OIDN GPU + AgX Medium High Contrast + Blender 5.2 Bloom
"""

import argparse
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR / "scripts"))
import elements_3d as e3d
import scene_helpers as sh


# ---------------------------------------------------------------------------
# 1. Apokolips Obsidian Citadel Environment (Rich Dark Basalt + Hammered Steel + Embers)
# ---------------------------------------------------------------------------
def build_apokolips_citadel(assets: dict, f_start: int = 1, f_end: int = 720):
    col = bpy.data.collections.new("Env_Apokolips_Citadel")
    bpy.context.scene.collection.children.link(col)

    # Deep volcanic obsidian basalt (rich mythic dark tone so crimson/gold & Darkseid pop!)
    mat_basalt = sh.build_pbr_material(
        "Mat_Env_ObsidianBasalt", assets["rock_basalt"],
        tint=(0.025, 0.028, 0.042, 1.0), tint_factor=0.80, uv_scale=0.65,
        metallic_override=0.18, roughness_scale=0.65, roughness_bias=0.05,
        normal_strength=0.95, ao_strength=0.68, coat_weight=0.22, cavity_darkening=0.38,
    )
    mat_dark_stone = sh.build_pbr_material(
        "Mat_Env_DarkRock", assets["dark_rock"],
        tint=(0.032, 0.030, 0.044, 1.0), tint_factor=0.72, uv_scale=0.55,
        metallic_override=0.10, roughness_scale=0.78, roughness_bias=0.06,
        normal_strength=0.92, ao_strength=0.65, cavity_darkening=0.35,
    )
    # Hammered dark gunmetal steel (ambientCG Metal064) for throne crown/arms (replaces corrugated stripes!)
    mat_steel = sh.build_pbr_material(
        "Mat_Env_ThroneSteel", assets["metal_armor"],
        tint=(0.045, 0.055, 0.085, 1.0), tint_factor=0.76, uv_scale=1.6,
        metallic_override=0.90, roughness_scale=0.42, roughness_bias=0.05,
        normal_strength=0.60, coat_weight=0.25,
    )
    mat_iron = sh.build_pbr_material(
        "Mat_Env_CitadelIron", assets["iron_worn"],
        tint=(0.035, 0.042, 0.060, 1.0), tint_factor=0.78, uv_scale=1.1,
        metallic_override=0.86, roughness_scale=0.48, roughness_bias=0.06,
        normal_strength=0.65, coat_weight=0.20,
    )
    mat_gold = sh.build_pbr_material(
        "Mat_Env_ThroneGold", assets["metal_gold"],
        tint=(0.82, 0.54, 0.18, 1.0), tint_factor=0.55, uv_scale=1.8,
        metallic_override=0.94, roughness_scale=0.34, roughness_bias=0.04,
        normal_strength=0.38,
    )
    mat_magma = sh.build_emissive_material("Mat_Env_MagmaFissure", (1.0, 0.24, 0.03, 1.0), strength=6.5)
    mat_ember = sh.build_emissive_material("Mat_Env_EmberGlow", (1.0, 0.42, 0.08, 1.0), strength=11.0)

    def link_only(obj):
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        col.objects.link(obj)
        return obj

    # Stepped Octagonal Obsidian Dais (top flush at Z = 0.000m!)
    dais_tiers = [
        ("Env_Dais_Top", 4.6, 0.42, -0.21, mat_basalt),
        ("Env_Dais_Mid", 6.2, 0.55, -0.695, mat_dark_stone),
        ("Env_Dais_Base", 9.5, 0.90, -1.42, mat_dark_stone),
    ]
    for name, rad, depth, zc, mat in dais_tiers:
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=rad, depth=depth, location=(0.0, 0.0, zc))
        o = link_only(bpy.context.active_object)
        o.name = name
        o.rotation_euler = (0.0, 0.0, math.radians(22.5))
        bpy.ops.object.transform_apply(rotation=True, scale=True)
        sh.apply_smooth_bevel(o, 0.035, 2)
        o.data.materials.append(mat)

    # Metallic golden-obsidian inlay ring flush on dais top
    bpy.ops.mesh.primitive_torus_add(
        major_segments=64, minor_segments=16, major_radius=3.55, minor_radius=0.045, location=(0.0, 0.0, 0.005)
    )
    inlay = link_only(bpy.context.active_object)
    inlay.name = "Env_Dais_GoldRing"
    for p in inlay.data.polygons:
        p.use_smooth = True
    inlay.data.materials.append(mat_gold)

    # Volcanic chasm floor below dais
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=42.0, depth=0.2, location=(0.0, 0.0, -3.4))
    chasm = link_only(bpy.context.active_object)
    chasm.name = "Env_VolcanicFloor"
    chasm.data.materials.append(mat_dark_stone)

    # Glowing magma channels radiating beneath the dais rim
    me_mag = bpy.data.meshes.new("Env_MagmaChannels_Mesh")
    bm_m = bmesh.new()
    for k in range(8):
        ang = k * (math.pi / 4.0) + math.radians(22.5)
        dist = 7.4
        m = Matrix.Translation((dist * math.cos(ang), dist * math.sin(ang), -1.85)) @ Matrix.Rotation(ang, 4, "Z")
        bmesh.ops.create_cube(bm_m, size=1.0, matrix=m @ Matrix.Diagonal((5.5, 0.42, 0.08, 1.0)))
    for k in range(24):
        ang = k * (2.0 * math.pi / 24.0)
        m = Matrix.Translation((5.35 * math.cos(ang), 5.35 * math.sin(ang), -0.45)) @ Matrix.Rotation(ang, 4, "Z")
        bmesh.ops.create_cube(bm_m, size=1.0, matrix=m @ Matrix.Diagonal((0.18, 1.25, 0.05, 1.0)))
    bm_m.to_mesh(me_mag)
    bm_m.free()
    mag_obj = bpy.data.objects.new("Env_MagmaChannels", me_mag)
    mag_obj.data.materials.append(mat_magma)
    col.objects.link(mag_obj)

    # Monumental Carved Obsidian Throne behind Darkseid (hammered steel crown + obsidian monolith!)
    throne_root = bpy.data.objects.new("Env_ObsidianThrone_Root", None)
    throne_root.location = (0.0, 2.55, 0.0)
    col.objects.link(throne_root)

    throne_parts = [
        ("Env_Throne_Plinth", (2.4, 1.45, 0.44), (0.0, 0.0, 0.22), mat_basalt),
        ("Env_Throne_Seat", (1.65, 1.05, 0.62), (0.0, 0.06, 0.75), mat_basalt),
        ("Env_Throne_BackSlab", (1.85, 0.42, 3.85), (0.0, 0.56, 2.35), mat_basalt),
        ("Env_Throne_Crown", (1.35, 0.46, 0.65), (0.0, 0.56, 4.42), mat_steel),
        ("Env_Throne_ArmL", (0.36, 1.15, 1.25), (0.95, 0.04, 1.05), mat_steel),
        ("Env_Throne_ArmR", (0.36, 1.15, 1.25), (-0.95, 0.04, 1.05), mat_steel),
        ("Env_Throne_TrimL", (0.08, 0.14, 3.45), (0.86, 0.34, 2.30), mat_gold),
        ("Env_Throne_TrimR", (0.08, 0.14, 3.45), (-0.86, 0.34, 2.30), mat_gold),
    ]
    for pname, dims, loc, mat in throne_parts:
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        o = link_only(bpy.context.active_object)
        o.name = pname
        o.scale = dims
        bpy.ops.object.transform_apply(scale=True)
        sh.apply_smooth_bevel(o, 0.025, 2)
        o.data.materials.append(mat)
        o.parent = throne_root
        o.location = loc

    # Flanked Monumental Citadel Monolith Pillars + Distant Apokolips Fire-Tower Spires
    pillar_coords = [
        (-4.6, 3.6, 8.8, 0.85), (4.6, 3.6, 8.8, 0.85),
        (-6.8, -1.0, 7.2, 0.78), (6.8, -1.0, 7.2, 0.78),
        (-9.5, 8.5, 15.0, 1.35), (9.5, 8.5, 15.0, 1.35),
        (-13.0, 15.5, 22.0, 1.90), (13.0, 15.5, 22.0, 1.90),
        (0.0, 19.0, 26.0, 2.20),
    ]
    for idx, (px, py, ph, pr) in enumerate(pillar_coords):
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=pr, depth=ph, location=(px, py, ph * 0.5 - 1.5))
        p = link_only(bpy.context.active_object)
        p.name = f"Env_CitadelPillar_{idx:02d}"
        bpy.ops.object.transform_apply(scale=True)
        sh.apply_smooth_bevel(p, 0.04, 2)
        p.data.materials.append(mat_iron if idx % 2 == 0 else mat_dark_stone)

        if idx >= 4:
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py - pr * 0.88, ph * 0.45))
            slit = link_only(bpy.context.active_object)
            slit.name = f"Env_TowerFurnace_{idx:02d}"
            slit.scale = (pr * 0.18, 0.12, ph * 0.55)
            bpy.ops.object.transform_apply(scale=True)
            slit.data.materials.append(mat_magma)

    # Living Rising Volcanic Embers — placed cleanly on mid-back perimeter (y > 0.6 or |x| > 2.0)
    # so ZERO giant out-of-focus bokeh blobs ever drift across the camera lens!
    ember_root = bpy.data.objects.new("VFX_RisingEmbers_Root", None)
    col.objects.link(ember_root)
    for k in range(26):
        ang = (k / 26.0) * math.pi * 1.45 - math.pi * 0.22  # Arc behind & flanking the hero (y >= -0.6, |x| >= 1.8)
        rad = 2.6 + (k % 6) * 0.72
        x0 = rad * math.cos(ang)
        y0 = 0.8 + rad * math.sin(ang)
        z0 = -0.2 + (k % 5) * 0.78
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.015 + (k % 3) * 0.006)
        em = link_only(bpy.context.active_object)
        em.name = f"VFX_Ember_{k:02d}"
        em.data.materials.append(mat_ember)
        em.parent = ember_root

        for fr in range(f_start, f_end + 1, 36):
            t = (fr - f_start) / 24.0
            drift_z = ((z0 + t * (0.28 + (k % 4) * 0.06)) % 4.6) - 0.2
            swirl_x = x0 + 0.24 * math.sin(t * 1.1 + k)
            swirl_y = y0 + 0.20 * math.cos(t * 0.9 + k * 0.7)
            em.location = (swirl_x, swirl_y, drift_z)
            em.keyframe_insert("location", frame=fr)
        e3d.set_interpolation_mode(em, "BEZIER")

    return col


# ---------------------------------------------------------------------------
# 2. Eye Emission Strength & Dynamic Evaluation Helpers
# ---------------------------------------------------------------------------
def keyframe_eye_emission(eye_mat, keyframes: list[tuple[int, float]]):
    if not eye_mat or not eye_mat.use_nodes:
        return
    bsdf = next((n for n in eye_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    sock = bsdf.inputs.get("Emission Strength")
    if not sock:
        return
    for fr, val in keyframes:
        sock.default_value = float(val)
        sock.keyframe_insert("default_value", frame=fr)


def eval_bone_world(arm_obj, bone_name: str, frame: int, use_tail: bool = False) -> Vector:
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    arm_e = arm_obj.evaluated_get(deps)
    pb = arm_e.pose.bones.get(bone_name)
    pt = pb.tail if use_tail else pb.head
    return arm_e.matrix_world @ pt


def eval_eye_centers(frame: int) -> tuple[Vector, Vector]:
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    eye_obj = bpy.data.objects.get("Darkseid_Eyes")
    if eye_obj is None:
        return Vector((0.036, -0.075, 1.995)), Vector((-0.036, -0.075, 1.995))
    eo = eye_obj.evaluated_get(deps)
    me = eo.to_mesh()
    mw = eo.matrix_world
    left_pts, right_pts = [], []
    for v in me.vertices:
        w = mw @ v.co
        if w.x >= 0.0:
            left_pts.append(w)
        else:
            right_pts.append(w)
    eo.to_mesh_clear()
    el = sum(left_pts, Vector()) / max(1, len(left_pts))
    er = sum(right_pts, Vector()) / max(1, len(right_pts))
    return el + Vector((0.0, -0.025, 0.0)), er + Vector((0.0, -0.025, 0.0))


# ---------------------------------------------------------------------------
# 3. Crisp 1-Frame Hard-Cut Camera Shot Keyframing
# ---------------------------------------------------------------------------
def add_hard_cut_shots(cam, tgt, shots_spec: list[dict]):
    for s in shots_spec:
        sh.keyframe_camera_shot(
            cam, tgt,
            f_start=s["f0"], f_end=s["f1"],
            cam_start=s["cam0"], cam_end=s["cam1"],
            tgt_start=s["tgt0"], tgt_end=s["tgt1"],
            lens_start=s["lens0"], lens_end=s["lens1"],
            fstop=s["fstop"],
            cam_mid=s.get("cam_mid"), tgt_mid=s.get("tgt_mid"),
        )
    for block in (cam, tgt, cam.data, cam.data.dof):
        for fc in sh.get_object_fcurves(block):
            kps = fc.keyframe_points
            for kp in kps:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"
            for i in range(len(kps) - 1):
                if abs((kps[i + 1].co.x - kps[i].co.x) - 1.0) < 0.05:
                    kps[i].interpolation = "LINEAR"
                    kps[i].handle_right_type = "VECTOR"
                    kps[i + 1].handle_left_type = "VECTOR"


# ---------------------------------------------------------------------------
# 4. Master Scene Assembly
# ---------------------------------------------------------------------------
def build_scene(resolved_assets_json: Path, out_blend: Path, preset: str = "preview"):
    assets = json.loads(resolved_assets_json.read_text(encoding="utf-8"))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 720
    scene.frame_current = 1

    # 1. Cycles GPU (CUDA on Tesla T4) + OIDN + AgX + Blender 5.2 Compositor Bloom
    backend = sh.configure_cycles_gpu(scene, res_x=720, res_y=1280, fps=24, preset=preset)
    # 20 spp + adaptive 0.055 + OIDN RGB_ALBEDO_NORMAL: crisp denoised Cycles in ~1.6s/f!
    if preset == "preview":
        scene.cycles.samples = 20
        scene.cycles.adaptive_threshold = 0.055
    scene.view_settings.exposure = 0.02
    sh.setup_compositor_bloom(scene, threshold=1.28, strength=0.26, size=0.68, glare_type="Bloom", contrast_boost=0.06)

    # 2. Light-Path Dual World (2K EXR HDRI for reflections + deep Apokolips storm sky)
    sh.setup_dual_world(scene, assets["hdri_night"]["local_path"], mood="apokolips", hdri_strength=0.72)

    # 3. High-Contrast Cool-vs-Warm Mythic Lighting Rig (U2)
    sh.setup_mythic_lighting_rig(target=(0.0, 0.0, 1.45), mood="apokolips")
    # Balance key energy slightly for rich moody contrast on dark obsidian basalt
    if "Key_MoltenWarm" in bpy.data.lights:
        bpy.data.lights["Key_MoltenWarm"].energy = 500.0
    if "Rim_SteelCyan" in bpy.data.lights:
        bpy.data.lights["Rim_SteelCyan"].energy = 620.0

    # 4. Apokolips Citadel Environment + Obsidian Throne + Embers
    build_apokolips_citadel(assets, f_start=1, f_end=720)

    # 5. Load LOCKED Hero Character (`assets/characters/hero_char.blend` — NEVER rebuild!)
    hero_root, hero_arm, eye_mat = sh.load_locked_hero_character(location=(0.0, 0.0, 0.0), floor_z=0.0)

    # 6. Keyframe Expressive 65-Bone Hero Poses Across All 7 Shots (CH-U3)
    pose_schedule = [
        # S01 (1-84): Imposing commanding silhouette behind Roulette
        (1,   "commanding_stand",    -4.0,  2.0,  0.0,  0.0),
        (84,  "commanding_stand",     0.0,  0.0,  0.0,  1.2),
        # S02 (85-168): Monumental Hero Title Reveal — head rises as eyes ignite!
        (85,  "commanding_stand",    -4.0, -7.0, -2.0,  0.0),
        (126, "commanding_stand",     0.0,  1.0,  0.0,  1.5),
        (168, "commanding_stand",     2.0,  2.5,  2.0,  0.5),
        # S03 (169-246): Full-body Throne Stance — commanding clenched-fist warlord stance!
        (169, "commanding_stand",    -8.0,  2.0, -7.0,  0.0),
        (246, "commanding_stand",     8.0,  1.0,  7.0,  1.5),
        # S04 (247-336): Macro Prop-in-Palm — raised open right hand holding Mother Box!
        (247, "palm_artifact_raise", -14.0, -6.0, -4.0,  0.0),
        (292, "palm_artifact_raise", -12.0, -4.0, -3.0,  1.2),
        (336, "palm_artifact_raise", -10.0, -2.0, -2.0,  0.2),
        # S05 (337-438): Sacred Omega Portal Halo -> Razor ECU Glowing Eyes (clenched-fist commanding stance!)
        (337, "commanding_stand",    -14.0, -3.0, -5.0,  0.0),
        (388, "commanding_stand",     -4.0,  0.0, -1.0,  1.0),
        (438, "commanding_stand",      1.0,  2.0,  0.0,  0.4),
        # S06 (439-576): Power Unleash — arms flared firing Omega Beams!
        (439, "power_unleash",        -3.0,  1.0, -2.0,  0.0),
        (492, "power_unleash",         2.0,  3.5,  3.0,  1.8),
        (576, "power_unleash",         4.0,  2.5,  5.0,  0.8),
        # S07 (577-720): Cosmic Scale Bookend Finale
        (577, "commanding_stand",     -2.0, -1.0,  0.0,  0.0),
        (650, "commanding_stand",      0.0,  2.0,  0.0,  1.4),
        (720, "commanding_stand",      1.5,  3.0,  1.0,  0.3),
    ]
    for fr, pname, hy, hp, ty, br in pose_schedule:
        sh.keyframe_hero_pose(hero_arm, pname, frame=fr, head_yaw_deg=hy, head_pitch_deg=hp, torso_yaw_deg=ty, breathe_deg=br)

    for fc in sh.get_object_fcurves(hero_arm):
        kps = fc.keyframe_points
        for kp in kps:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"
        for i in range(len(kps) - 1):
            if abs((kps[i + 1].co.x - kps[i].co.x) - 1.0) < 0.05:
                kps[i].interpolation = "LINEAR"

    # Re-snap hero flush to floor_z = 0.0 in frame 1 pose!
    scene.frame_set(1)
    bpy.context.view_layer.update()
    sh.ground_object_to_z(hero_root, floor_z=0.0)

    # Animate Incandescent Omega Eye Ignition across beats
    keyframe_eye_emission(eye_mat, [
        (1, 7.0), (84, 8.0),
        (85, 7.0), (108, 20.0), (168, 17.0),
        (169, 15.0), (246, 16.0),
        (247, 16.0), (336, 18.0),
        (337, 16.0), (392, 22.0), (438, 30.0),
        (439, 28.0), (492, 34.0), (576, 24.0),
        (577, 20.0), (720, 22.0),
    ])

    # 7. Main Camera Rig + 7 Distinct Curved Multi-Axis Shots (U4)
    cam, tgt = sh.create_camera_rig("MainCam", lens_mm=34.0, fstop=3.2, use_dof=True)

    # Dynamically query exact evaluated raised right palm (S04) & eye positions (S06)!
    hand_r_tail = eval_bone_world(hero_arm, "hand_r", frame=276, use_tail=True)
    mother_box_loc = hand_r_tail + Vector((0.02, -0.10, 0.30))
    eye_l_s6, eye_r_s6 = eval_eye_centers(frame=465)
    asteroid_loc = Vector((0.36, -3.55, 1.90))

    shots_spec = [
        # S01 (1-84, 0.0-3.5s): Roulette Hook — razor-sharp Roulette cards (focus 2.35m, f/4.8)
        {
            "f0": 1, "f1": 84,
            "cam0": (0.0, -4.15, 1.55), "cam_mid": (0.12, -3.98, 1.58), "cam1": (0.0, -3.78, 1.62),
            "tgt0": (0.0, -1.80, 1.55), "tgt_mid": (0.0, -1.63, 1.58), "tgt1": (0.0, -1.43, 1.62),
            "lens0": 34.0, "lens1": 36.0, "fstop": 4.8,
        },
        # S02 (85-168, 3.5-7.0s): Low-Angle Monumental Hero + 3D Cinzel Title Reveal (f/5.6)
        {
            "f0": 85, "f1": 168,
            "cam0": (-0.28, -3.25, 1.15), "cam_mid": (0.0, -3.02, 1.24), "cam1": (0.18, -2.72, 1.36),
            "tgt0": (0.0, 0.0, 1.58), "tgt_mid": (0.0, 0.0, 1.66), "tgt1": (0.0, 0.0, 1.72),
            "lens0": 32.0, "lens1": 35.0, "fstop": 5.6,
        },
        # S03 (169-246, 7.0-10.25s): Curved 3/4 Heroic Orbit around Full Grounded Throne Stance
        {
            "f0": 169, "f1": 246,
            "cam0": (-2.55, -3.75, 1.18), "cam_mid": (-0.45, -4.45, 1.44), "cam1": (2.25, -3.80, 1.68),
            "tgt0": (0.0, 0.15, 1.18), "tgt_mid": (0.0, 0.25, 1.24), "tgt1": (0.0, 0.20, 1.30),
            "lens0": 35.0, "lens1": 37.0, "fstop": 2.8,
        },
        # S04 (247-336, 10.25-14.0s): Macro Prop-in-Palm — Mother Box cradling cleanly above open stone palm!
        {
            "f0": 247, "f1": 336,
            "cam0": (mother_box_loc.x - 0.58, mother_box_loc.y - 1.58, mother_box_loc.z - 0.10),
            "cam_mid": (mother_box_loc.x - 0.24, mother_box_loc.y - 1.46, mother_box_loc.z - 0.02),
            "cam1": (mother_box_loc.x + 0.16, mother_box_loc.y - 1.34, mother_box_loc.z + 0.06),
            "tgt0": (mother_box_loc.x + 0.08, mother_box_loc.y + 0.08, mother_box_loc.z - 0.04),
            "tgt_mid": (mother_box_loc.x + 0.10, mother_box_loc.y + 0.12, mother_box_loc.z - 0.01),
            "tgt1": (mother_box_loc.x + 0.14, mother_box_loc.y + 0.16, mother_box_loc.z + 0.04),
            "lens0": 48.0, "lens1": 56.0, "fstop": 2.4,
        },
        # S05 (337-438, 14.0-18.25s): Sacred Omega Portal Halo boldly visible at 15.6s (f374) -> sweeps into Razor ECU Eyes (f425)!
        {
            "f0": 337, "f1": 438,
            "cam0": (0.75, -5.20, 1.55), "cam_mid": (0.30, -4.15, 1.80), "cam1": (-0.06, -1.12, 1.98),
            "tgt0": (0.0, 0.35, 2.05), "tgt_mid": (0.0, 0.15, 2.02), "tgt1": (0.0, -0.05, 1.99),
            "lens0": 26.0, "lens1": 66.0, "fstop": 2.8,
        },
        # S06 (439-576, 18.25-24.0s): Wide Dynamic Action Sweep — Full Darkseid Left + Zigzag Crimson Omega Beams Center + Lit NASA Asteroid Right!
        {
            "f0": 439, "f1": 576,
            "cam0": (-3.85, -1.95, 1.72),
            "cam_mid": (-5.75, -1.85, 2.18),
            "cam1": (-5.35, -2.05, 2.38),
            "tgt0": (0.12, -1.10, 1.78),
            "tgt_mid": (0.20, -1.78, 1.85),
            "tgt1": (0.24, -2.05, 1.88),
            "lens0": 26.0, "lens1": 22.0, "fstop": 4.5,
        },
        # S07 (577-720, 24.0-30.0s): Monumental Cosmic Bookend Pull-Back Crane
        {
            "f0": 577, "f1": 720,
            "cam0": (0.0, -3.55, 1.38), "cam_mid": (0.22, -5.65, 2.05), "cam1": (0.0, -8.10, 2.85),
            "tgt0": (0.0, 0.10, 1.62), "tgt_mid": (0.0, 0.45, 1.90), "tgt1": (0.0, 0.80, 2.20),
            "lens0": 34.0, "lens1": 24.0, "fstop": 4.2,
        },
    ]
    add_hard_cut_shots(cam, tgt, shots_spec)

    # 8. Build ALL 5 Upgraded Focal 3D Elements ("The 3D Thing", `scripts/elements_3d.py`)
    # 8A. E1 — True 3D Lit Intro Fake-Out Roulette Card Carousel
    rc_dir = SKILL_DIR / "assets" / "decals" / "roulette_cards"
    card_textures = [
        {"index": i, "path": str(p)}
        for i, p in enumerate(sorted(rc_dir.glob("card_*.png")))
    ]
    if len(card_textures) < 7:
        card_textures = e3d.generate_roulette_card_textures(rc_dir)
    e3d.build_intro_roulette_carousel(
        cam_obj=cam,
        card_textures=card_textures,
        armor_manifest=assets["metal_armor"],
        gold_manifest=assets["metal_gold"],
        f_start=1, f_fakeout_stop=42, f_twist_start=60, f_twist_lock=72, f_exit=85,
    )
    if "E1_HUD_Light" in bpy.data.lights:
        bpy.data.lights["E1_HUD_Light"].energy = 8.5

    # 8B. E2 — Deeply Extruded & Beveled Metallic Cinzel 3D Hero Title Card
    e3d.build_hero_3d_title_card(
        cam_obj=cam,
        main_title="DARKSEID",
        subtitle="LORD OF APOKOLIPS",
        gold_manifest=assets["metal_gold"],
        f_enter=86, f_exit=142,
    )
    # Richer metallic gold specular read on E2 title (less white emission blow-out)
    if "Mat_E2_TitleGold" in bpy.data.materials:
        bsdf_g = next((n for n in bpy.data.materials["Mat_E2_TitleGold"].node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf_g:
            bsdf_g.inputs["Emission Strength"].default_value = 0.28
    if "Mat_E2_TitleSub" in bpy.data.materials:
        bsdf_s = next((n for n in bpy.data.materials["Mat_E2_TitleSub"].node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf_s:
            bsdf_s.inputs["Emission Strength"].default_value = 0.35

    # 8C. E3 — World-Anchored Lit Floating Mother Box cleanly scaled above open stone palm (S04)
    e3_root = e3d.build_mother_box_artifact(
        location=mother_box_loc,
        armor_manifest=assets["metal_armor"],
        gold_manifest=assets["metal_gold"],
        f_start=247, f_end=337,
    )
    e3_root.scale = (0.72, 0.72, 0.72)
    e3d.keyframe_visibility_hierarchy(e3_root, 247, 337)

    # 8D. E4 — Monumental Sacred-Geometry / Omega Portal Ring
    e3d.build_omega_portal_ring(
        location=Vector((0.0, 4.45, 2.95)),
        armor_manifest=assets["metal_armor"],
        gold_manifest=assets["metal_gold"],
        f_start=1, f_end=720,
        radius=3.35,
    )

    # 8E. E5 — World-Anchored Zigzag 3D Omega Beams + Real NASA 3D Asteroid (`1999_RQ36`, S06)
    e5_root = e3d.build_omega_beams_and_debris(
        eye_left_world=eye_l_s6,
        eye_right_world=eye_r_s6,
        target_asteroid_loc=asteroid_loc,
        nasa_glb_path=Path(assets["nasa_asteroid"]["local_path"]),
        rock_manifest=assets["rock_crag"],
        f_fire_start=439, f_impact=482, f_end=577,
    )
    # Calibrated camera-side cool rim + subtle molten fill so NASA Bennu craters read crisply without blowing out shards!
    ld_ast = bpy.data.lights.new("E5_AsteroidRimLight", "AREA")
    ld_ast.color = (0.68, 0.84, 1.0)
    ld_ast.energy = 380.0
    ld_ast.size = 2.6
    lo_ast = bpy.data.objects.new("E5_AsteroidRimLight", ld_ast)
    lo_ast.location = asteroid_loc + Vector((-3.2, -0.4, 1.45))
    sh._point_at(lo_ast, asteroid_loc)
    lo_ast.parent = e5_root
    bpy.data.collections["Elem3D_E5_OmegaBeams"].objects.link(lo_ast)
    e3d.keyframe_visibility(lo_ast, 439, 577)

    ld_ast_w = bpy.data.lights.new("E5_AsteroidWarmImpactFill", "AREA")
    ld_ast_w.color = (1.0, 0.24, 0.06)
    ld_ast_w.energy = 240.0
    ld_ast_w.size = 1.8
    lo_ast_w = bpy.data.objects.new("E5_AsteroidWarmImpactFill", ld_ast_w)
    lo_ast_w.location = asteroid_loc + Vector((-2.2, 1.5, -0.55))
    sh._point_at(lo_ast_w, asteroid_loc)
    lo_ast_w.parent = e5_root
    bpy.data.collections["Elem3D_E5_OmegaBeams"].objects.link(lo_ast_w)
    e3d.keyframe_visibility(lo_ast_w, 439, 577)

    # 9. Reset to Frame 1 & Save Clean .blend
    scene.frame_set(1)
    bpy.context.view_layer.update()
    sh.save_blend_clean(str(out_blend))
    print(f"SCENE_BUILT_OK | backend={backend} | preset={preset} | spp={scene.cycles.samples} | out={out_blend}")
    print(f"  MotherBox={tuple(round(x,3) for x in mother_box_loc)} | EyesS6 L={tuple(round(x,3) for x in eye_l_s6)} R={tuple(round(x,3) for x in eye_r_s6)}")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Build 30s Preview .blend for 3DAnimation")
    p.add_argument("--assets-json", default="/tmp/wkflw_3DAnimation/resolved_assets.json")
    p.add_argument("--out-blend", default="/tmp/wkflw_3DAnimation/preview_30s.blend")
    p.add_argument("--preset", default="preview", choices=["ultra_fast", "preview", "hero"])
    args = p.parse_args(argv)
    build_scene(Path(args.assets_json), Path(args.out_blend), args.preset)


if __name__ == "__main__":
    main()
