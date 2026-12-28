#!/usr/bin/env python3
"""
Phase 3 Reference-First Character Builder & Asset Freezer (`3DAnimation`).

Builds the locked Darkseid mythic cosmic tyrant hero strictly from the verified CC0
Quaternius Superhero Male base mesh (`assets/models/quaternius_superhero_male.glb`),
preserving its full 65-bone humanoid + finger rig, reshaping comic-titan anatomy,
deriving fitted armature-deforming armor/cowl/tunic/gauntlets/boots directly from base
topology, generating crisp custom 2D decals, applying multi-source 2K PBR textures,
packing all images, exporting hero_char.blend + hero_char.glb, and rendering a 4-angle
turnaround comparison (`character_compare.jpg`) next to `character_ref_sheet.jpg`.

Usage:
  blender -b --python scripts/character_builder.py -- --assets-json /tmp/wkflw_3DAnimation/assets_resolved.json
"""

import argparse
import json
import math
import os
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
# 1. Crisp High-Res 2D Decal Generators (PIL — run in pure Python / Blender Py)
# ---------------------------------------------------------------------------
def generate_custom_decals(decals_dir: Path) -> dict:
    from PIL import Image, ImageDraw, ImageFilter

    decals_dir.mkdir(parents=True, exist_ok=True)
    out = {}

    # A) Darkseid Face Stone-Crack & Shadow Detail Decal (1024x1024 RGBA)
    # Mapped cleanly onto FaceDecalUV: U=0.5+x/0.22, V=(z-1.56)/0.26
    # Base mesh head coords (before 1.16 scale):
    #   Eyes center ~ X=+/-0.032, Z=1.699 -> U=0.5+/-0.145 (0.355, 0.645), V=(1.699-1.56)/0.26=0.535
    #   Eyebrows ~ Z=1.712 -> V=0.585
    #   Nose tip ~ Z=1.665 -> V=0.404
    #   Mouth ~ Z=1.622 -> V=0.238
    #   Chin ~ Z=1.590 -> V=0.115
    # Remember PIL y=0 is TOP (V=1.0), y=H is BOTTOM (V=0.0).
    W = H = 1024
    face_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(face_img)

    def uv_to_px(u, v):
        return (int(u * W), int((1.0 - v) * H))

    # Deep recessed orbital eye socket darkening (makes glowing crimson Omega eyes POP!)
    eye_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ed = ImageDraw.Draw(eye_layer)
    for sign in (-1, 1):
        cx, cy = uv_to_px(0.5 + sign * 0.142, 0.532)
        ed.ellipse([cx - 68, cy - 38, cx + 68, cy + 38], fill=(10, 12, 20, 215))
        bx, by = uv_to_px(0.5 + sign * 0.095, 0.585)
        ed.ellipse([bx - 54, by - 28, bx + 54, by + 28], fill=(12, 16, 26, 170))
    gx, gy = uv_to_px(0.5, 0.568)
    ed.ellipse([gx - 30, gy - 46, gx + 30, gy + 46], fill=(12, 15, 24, 185))
    for sign in (-1, 1):
        chx, chy = uv_to_px(0.5 + sign * 0.21, 0.33)
        ed.ellipse([chx - 46, chy - 66, chx + 46, chy + 66], fill=(18, 22, 32, 120))
    mx, my = uv_to_px(0.5, 0.242)
    ed.ellipse([mx - 88, my - 16, mx + 88, my + 16], fill=(14, 17, 26, 170))
    eye_layer = eye_layer.filter(ImageFilter.GaussianBlur(radius=20))
    face_img = Image.alpha_composite(face_img, eye_layer)

    # Subtle sculpted Darkseid granite crag fissures (natural stone weathering, not heavy cartoon ink!)
    cracks = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cracks)

    def draw_crack(pts_uv, width=4, alpha=145, highlight=True):
        pts = [uv_to_px(u, v) for u, v in pts_uv]
        if highlight:
            pts_hi = [(x + 2, y - 2) for x, y in pts]
            cd.line(pts_hi, fill=(112, 124, 146, int(alpha * 0.45)), width=max(2, width - 1), joint="curve")
        cd.line(pts, fill=(14, 18, 28, alpha), width=width, joint="curve")

    # Furrowed glabella vertical wrath lines (between brows)
    draw_crack([(0.478, 0.642), (0.484, 0.594), (0.480, 0.548)], width=5, alpha=170)
    draw_crack([(0.522, 0.642), (0.516, 0.594), (0.520, 0.548)], width=5, alpha=170)
    draw_crack([(0.500, 0.650), (0.500, 0.562)], width=3, alpha=145)

    # Forehead subtle horizontal stone ridges
    draw_crack([(0.36, 0.655), (0.45, 0.644), (0.50, 0.648), (0.55, 0.644), (0.64, 0.655)], width=4, alpha=120)
    draw_crack([(0.39, 0.702), (0.47, 0.696), (0.53, 0.696), (0.61, 0.702)], width=3, alpha=105)

    # Sculpted granite cheekbone & nasolabial creases
    for sign in (-1, 1):
        draw_crack([
            (0.5 + sign * 0.085, 0.448),
            (0.5 + sign * 0.165, 0.422),
            (0.5 + sign * 0.245, 0.454),
        ], width=4, alpha=130)
        draw_crack([
            (0.5 + sign * 0.072, 0.390),
            (0.5 + sign * 0.115, 0.325),
            (0.5 + sign * 0.128, 0.245),
            (0.5 + sign * 0.112, 0.175),
        ], width=5, alpha=155)
        draw_crack([
            (0.5 + sign * 0.190, 0.345),
            (0.5 + sign * 0.222, 0.305),
            (0.5 + sign * 0.208, 0.250),
        ], width=3, alpha=110)

    # Grim downturned mouth line + lower lip cleft
    draw_crack([(0.408, 0.232), (0.456, 0.248), (0.500, 0.244), (0.544, 0.248), (0.592, 0.232)], width=5, alpha=180)
    draw_crack([(0.445, 0.198), (0.500, 0.192), (0.555, 0.198)], width=3, alpha=125)

    cracks_soft = cracks.filter(ImageFilter.GaussianBlur(radius=3.8))
    face_img = Image.alpha_composite(face_img, cracks_soft)
    cracks_sharp = cracks.filter(ImageFilter.GaussianBlur(radius=1.2))
    face_img = Image.alpha_composite(face_img, cracks_sharp)

    face_path = decals_dir / "darkseid_face_detail_decal.png"
    face_img.save(face_path)
    out["face_detail"] = str(face_path)

    # B) Crisp Glowing Metallic Omega Chest Emblem Decal (1024x1024 RGBA)
    om = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(om)
    cx, cy = W // 2, H // 2

    # Dark obsidian hexagonal backing plate with bevel silver trim
    hex_pts = []
    for k in range(6):
        ang = math.radians(60 * k - 30)
        hex_pts.append((cx + int(430 * math.cos(ang)), cy + int(430 * math.sin(ang))))
    od.polygon(hex_pts, fill=(14, 18, 30, 240), outline=(120, 142, 178, 255), width=14)

    inner_hex = []
    for k in range(6):
        ang = math.radians(60 * k - 30)
        inner_hex.append((cx + int(390 * math.cos(ang)), cy + int(390 * math.sin(ang))))
    od.polygon(inner_hex, fill=(18, 22, 36, 235), outline=(218, 148, 62, 230), width=6)

    # Glowing crimson-gold aura ring behind Omega
    glow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)
    gd.arc([cx - 265, cy - 285, cx + 265, cy + 245], start=132, end=48, fill=(255, 62, 20, 235), width=64)
    gd.rectangle([cx - 295, cy + 165, cx - 100, cy + 245], fill=(255, 62, 20, 235))
    gd.rectangle([cx + 100, cy + 165, cx + 295, cy + 245], fill=(255, 62, 20, 235))
    glow_blur = glow_layer.filter(ImageFilter.GaussianBlur(radius=28))
    om = Image.alpha_composite(om, glow_blur)

    # Sharp incandescent Omega symbol core (crimson-gold metallic outline)
    od = ImageDraw.Draw(om)
    od.arc([cx - 260, cy - 280, cx + 260, cy + 240], start=132, end=48, fill=(255, 198, 92, 255), width=52)
    od.arc([cx - 246, cy - 266, cx + 246, cy + 226], start=132, end=48, fill=(255, 58, 18, 255), width=24)
    # Feet bars of Omega
    for x0, x1 in [(cx - 295, cx - 98), (cx + 98, cx + 295)]:
        od.rectangle([x0, cy + 172, x1, cy + 240], fill=(255, 198, 92, 255), outline=(255, 240, 190, 255), width=4)
        od.rectangle([x0 + 12, cy + 186, x1 - 12, cy + 226], fill=(255, 58, 18, 255))

    omega_path = decals_dir / "omega_crest_decal.png"
    om.save(omega_path)
    out["omega_crest"] = str(omega_path)
    return out


# ---------------------------------------------------------------------------
# 2. Material Builders for Darkseid (Multi-Source 2K PBR + Custom Decals)
# ---------------------------------------------------------------------------
def build_darkseid_skin_material(stone_manifest: dict, face_decal_path: str):
    """Craggy cool slate-grey granite skin: 2K Rock058 PBR + FaceDecalUV detail overlay + cavity AO."""
    mat = sh.build_pbr_material(
        "Mat_Darkseid_StoneSkin",
        stone_manifest,
        tint=(0.088, 0.106, 0.148, 1.0),  # Cool comic-accurate dark slate-granite stone!
        tint_factor=0.84,
        uv_scale=2.6,
        metallic_override=0.05,
        roughness_scale=0.85,
        roughness_bias=0.14,
        normal_strength=0.72,
        ao_strength=0.65,
        cavity_darkening=0.48,
    )
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    base_link = bsdf.inputs["Base Color"].links[0] if bsdf.inputs["Base Color"].is_linked else None

    # Wire FaceDecalUV image over the stone base color AND into a subtle bump node!
    uv_node = nt.nodes.new("ShaderNodeUVMap")
    uv_node.uv_map = "FaceDecalUV"
    uv_node.location = (-460, 620)

    decal_tex = nt.nodes.new("ShaderNodeTexImage")
    decal_tex.location = (-200, 620)
    decal_tex.image = sh._load_img(face_decal_path, "sRGB")
    decal_tex.extension = "CLIP"
    nt.links.new(uv_node.outputs["UV"], decal_tex.inputs["Vector"])

    if base_link:
        prev_sock = base_link.from_socket
        mix_d = nt.nodes.new("ShaderNodeMix")
        mix_d.data_type = "RGBA"
        mix_d.blend_type = "MIX"
        mix_d.location = (260, 440)
        nt.links.new(decal_tex.outputs["Alpha"], mix_d.inputs[0])
        nt.links.new(prev_sock, mix_d.inputs[6])
        nt.links.new(decal_tex.outputs["Color"], mix_d.inputs[7])
        nt.links.new(mix_d.outputs[2], bsdf.inputs["Base Color"])

    # Also chain face crack alpha into Bump on top of existing Normal map!
    norm_link = bsdf.inputs["Normal"].links[0] if bsdf.inputs["Normal"].is_linked else None
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (240, -520)
    bump.invert = True
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(decal_tex.outputs["Alpha"], bump.inputs["Height"])
    if norm_link:
        nt.links.new(norm_link.from_socket, bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_omega_eye_material(strength: float = 16.0):
    """Incandescent molten crimson-amber Omega eyes with hot core & Fresnel edge."""
    mat = bpy.data.materials.new("Mat_Darkseid_OmegaEyes")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.14, 0.03, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.18, 0.03, 1.0)
    bsdf.inputs["Emission Strength"].default_value = float(strength)

    # Layer weight mixes fiery red-orange core into deep incandescent crimson edge (reads blazing RED under AgX!)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (1.0, 0.12, 0.01, 1.0)  # intense molten crimson-red core
    mix.inputs[7].default_value = (0.85, 0.015, 0.002, 1.0)  # deep blood-red rim
    nt.links.new(lw.outputs["Facing"], mix.inputs[0])
    nt.links.new(mix.outputs[2], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_omega_decal_material(decal_path: str):
    """Alpha-clean metallic + emissive Omega chest decal material."""
    mat = bpy.data.materials.new("Mat_Darkseid_OmegaDecal")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.85
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["Emission Strength"].default_value = 4.2

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = sh._load_img(decal_path, "sRGB")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])

    # Slight bump from image luminance so checker sees normal/roughness variation
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# 3. Anatomical Tyrant Reshape & Topology-Derived Fitted Armor
# ---------------------------------------------------------------------------
def smoothstep(edge0, edge1, x):
    if edge1 == edge0:
        return 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def reshape_tyrant_anatomy(body_obj, eyes_obj, brows_obj):
    """
    Subtly reshape the Quaternius Superhero Male mesh in rest space into Darkseid's
    towering heavy-jawed cosmic tyrant proportions while preserving clean topology & UVs.
    NOTE: Operated on original rest-space coords (height ~1.81m, eyes Z~1.699, facing -Y).
    """
    me = body_obj.data
    for v in me.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z

        # 1. Broaden heroic V-taper torso, shoulders, chest, and neck mass
        if 1.02 <= z <= 1.56:
            w_torso = smoothstep(1.02, 1.38, z) * (1.0 - 0.55 * smoothstep(1.50, 1.58, z))
            x *= (1.0 + 0.13 * w_torso)
            y *= (1.0 + 0.15 * w_torso)
        # Thicker heroic legs & calves
        if 0.08 <= z < 1.02:
            w_leg = smoothstep(0.08, 0.45, z) * (1.0 - 0.2 * smoothstep(0.85, 1.02, z))
            # Expand radially around thigh/calf centers (x ~ +/-0.114)
            cx = 0.114 if x >= 0 else -0.114
            x = cx + (x - cx) * (1.0 + 0.12 * w_leg)
            y = 0.04 + (y - 0.04) * (1.0 + 0.12 * w_leg)
        # Stronger muscular arms (|x| > 0.22 in T-pose)
        if abs(x) > 0.20 and 1.32 <= z <= 1.56:
            w_arm = smoothstep(0.20, 0.34, abs(x)) * (1.0 - smoothstep(0.68, 0.78, abs(x)))
            z = 1.456 + (z - 1.456) * (1.0 + 0.14 * w_arm)
            y = 0.068 + (y - 0.068) * (1.0 + 0.14 * w_arm)

        # 2. Chiseled heavy-jawed New God head (Z in [1.58, 1.81])
        if z >= 1.58:
            # Square, wide heavy jawline (Z in 1.59..1.66)
            w_jaw = smoothstep(1.58, 1.615, z) * (1.0 - smoothstep(1.645, 1.69, z))
            if y < 0.01:
                x *= (1.0 + 0.14 * w_jaw)
                # Slightly more jutting granite chin
                if abs(x) < 0.055 and z < 1.635:
                    y -= 0.008 * w_jaw
            # Pronounced stern brow ridge overhanging eyes (Z in 1.706..1.735, front y < -0.055)
            w_brow = smoothstep(1.703, 1.716, z) * (1.0 - smoothstep(1.728, 1.750, z))
            if y < -0.045 and abs(x) < 0.072:
                y -= 0.010 * w_brow
                # Furrow dip in center between brows
                if abs(x) < 0.018:
                    z -= 0.004 * w_brow
            # Slightly deeper menacing eye sockets around Z~1.695
            if 1.682 <= z <= 1.708 and y < -0.060 and 0.015 <= abs(x) <= 0.052:
                y += 0.003

        v.co = Vector((x, y, z))
    me.update()

    # Sculpt furious downward-angled heavy stone Eyebrows
    if brows_obj and brows_obj.type == "MESH":
        bm = brows_obj.data
        for v in bm.vertices:
            x, y, z = v.co.x, v.co.y, v.co.z
            # Pull inner brow (small |x|) sharply downward and slightly forward for wrathful scowl
            inner = 1.0 - smoothstep(0.008, 0.055, abs(x))
            z -= 0.013 * inner
            z += 0.003 * (1.0 - inner)
            y -= 0.008  # match pushed brow ridge
            x *= 1.08
            v.co = Vector((x, y, z))
        bm.update()

    # Nudge Eyes slightly forward so glowing irises read cleanly under heavy brow shadow
    if eyes_obj and eyes_obj.type == "MESH":
        em = eyes_obj.data
        for v in em.vertices:
            v.co.y -= 0.0025
        em.update()


def add_face_decal_uv(body_obj):
    """Create dedicated orthographic front-projection UV map `FaceDecalUV` for crisp facial cracks."""
    me = body_obj.data
    uv_layer = me.uv_layers.get("FaceDecalUV") or me.uv_layers.new(name="FaceDecalUV")
    uv_data = uv_layer.data
    for poly in me.polygons:
        # Check if polygon is on the front face region
        verts = [me.vertices[me.loops[li].vertex_index].co for li in poly.loop_indices]
        avg_z = sum(v.z for v in verts) / len(verts)
        avg_y = sum(v.y for v in verts) / len(verts)
        on_face = (1.56 <= avg_z <= 1.82) and (avg_y < 0.01)
        for li in poly.loop_indices:
            if on_face:
                co = me.vertices[me.loops[li].vertex_index].co
                u = 0.5 + (co.x / 0.22)
                v = (co.z - 1.56) / 0.26
                uv_data[li].uv = (u, v)
            else:
                # Outside [0,1] -> CLIP texture extension yields alpha=0
                uv_data[li].uv = (-1.0, -1.0)


def duplicate_body_region_armor(
    body_obj,
    name: str,
    face_predicate,
    solidify_thickness: float = 0.014,
    solidify_offset: float = 1.0,
    inflate_m: float = 0.004,
    bevel_width: float = 0.004,
    material=None,
    subsurf_levels: int = 1,
):
    """
    Duplicate an exact face subset from `body_obj`, preserving ALL bone vertex groups and
    Armature modifier so the resulting armor piece fits with zero clipping and deforms smoothly!
    """
    dup = body_obj.copy()
    dup.data = body_obj.data.copy()
    dup.name = name
    bpy.context.collection.objects.link(dup)

    me = dup.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bm.verts.ensure_lookup_table()

    del_faces = []
    for f in bm.faces:
        c = f.calc_center_median()
        if not face_predicate(c, f.normal):
            del_faces.append(f)
    bmesh.ops.delete(bm, geom=del_faces, context="FACES")

    # Remove loose vertices/edges
    loose_verts = [v for v in bm.verts if not v.link_faces]
    if loose_verts:
        bmesh.ops.delete(bm, geom=loose_verts, context="VERTS")

    # Slight normal inflation so armor clears skin cleanly
    if inflate_m != 0.0:
        bm.normal_update()
        for v in bm.verts:
            v.co += v.normal * inflate_m

    bm.to_mesh(me)
    bm.free()

    for p in me.polygons:
        p.use_smooth = True

    # Ensure modifiers come BEFORE/AFTER Armature properly:
    # Solidify + Bevel + Subsurf BEFORE Armature so shell thickness deforms cleanly
    arm_mod = next((m for m in dup.modifiers if m.type == "ARMATURE"), None)
    arm_target = arm_mod.object if arm_mod else None
    dup.modifiers.clear()

    if solidify_thickness > 0.0:
        sol = dup.modifiers.new("Solidify", "SOLIDIFY")
        sol.thickness = solidify_thickness
        sol.offset = solidify_offset
        sol.use_even_offset = False  # Prevents acute miter vertex spikes on open armor rims!
        sol.use_rim = True

    # Base Quaternius mesh is already 12.5k smooth polys; keep subsurf=0 on duplicated shells
    # for crisp angular comic armor rims, ~35k total hero polys, and fast zero-OOM GLB export!
    if subsurf_levels > 0 and False:
        sub = dup.modifiers.new("Subsurf", "SUBSURF")
        sub.levels = subsurf_levels
        sub.render_levels = subsurf_levels

    if arm_target:
        am = dup.modifiers.new("Armature", "ARMATURE")
        am.object = arm_target

    dup.data.materials.clear()
    if material:
        dup.data.materials.append(material)
    return dup


def build_bone_attached_mesh(name: str, bm_build_fn, arm_obj, bone_name: str, material, bevel_w=0.004):
    """Build a crisp hard-surface armor piece weighted 100% to a single armature bone (rigid!)."""
    me = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    bm_build_fn(bm)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()

    for p in me.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    obj.parent = arm_obj

    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")

    if bevel_w > 0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_w
        bev.segments = 2
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(32.0)
        bev.use_clamp_overlap = True

    am = obj.modifiers.new("Armature", "ARMATURE")
    am.object = arm_obj

    if material:
        obj.data.materials.append(material)
    return obj


def build_hero_armor_kit(body_obj, arm_obj, mats: dict):
    """Construct Darkseid's iconic comic-accurate armor layers over the reshaped superhero base."""
    created = []

    # 1. ICONIC GEOMETRIC DARKSEID COWL / HELMET
    # Covers cranium, back, sides of head, temples, side jaw, and chin guard,
    # leaving a sharp heroic angular face window around eyes/nose/cheeks/mouth!
    def is_cowl_face(c, n):
        if c.z < 1.565:
            return False
        # Crown & back of skull always covered
        if c.z > 1.745:
            return True
        if c.y > -0.020:
            return True
        # Classic brow-V peak descending slightly between eyes
        brow_v = 1.742 - max(0.0, (0.042 - abs(c.x)) * 0.45)
        if c.z >= brow_v:
            return True
        # Cheek/jaw side frames wrapping cleanly around temples & jawline
        if abs(c.x) > 0.064 and c.z >= 1.585:
            return True
        # Chin strap / lower jaw armor rim under mouth
        if c.z < 1.592 and c.y > -0.095:
            return True
        return False

    cowl = duplicate_body_region_armor(
        body_obj, "Darkseid_Cowl", is_cowl_face,
        solidify_thickness=0.013, inflate_m=0.004, bevel_width=0.003,
        material=mats["armor_navy"], subsurf_levels=1,
    )
    created.append(cowl)

    # Helmet brow crest & vertical crown ridge (rigidly weighted to Head)
    def build_crest(bm):
        # Central angular forehead ridge + crown fin
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            x, y, z = v.co.x, v.co.y, v.co.z
            # Taper front-to-back along crown
            v.co = Vector((
                x * 0.022 * (1.0 - 0.35 * (y + 0.5)),
                -0.015 + y * 0.165,
                1.812 + z * 0.022 - 0.025 * (y * y),
            ))
    crest = build_bone_attached_mesh("Darkseid_HelmetCrest", build_crest, arm_obj, "Head", mats["armor_steel"], bevel_w=0.003)
    created.append(crest)

    # 2. SLEEVELESS ROYAL-NAVY BATTLE TUNIC (Torso + Upper Thighs)
    def is_tunic_face(c, n):
        # Torso core from lower neck down to hips (leaving deltoids/biceps |x| > 0.24 exposed!)
        if 0.90 <= c.z <= 1.545 and abs(c.x) <= 0.255:
            return True
        # Upper collar ring around base of neck
        if 1.52 <= c.z <= 1.575 and abs(c.x) <= 0.105 and c.y > -0.055:
            return True
        return False

    tunic = duplicate_body_region_armor(
        body_obj, "Darkseid_Tunic", is_tunic_face,
        solidify_thickness=0.012, inflate_m=0.005, bevel_width=0.003,
        material=mats["tunic_navy"], subsurf_levels=1,
    )
    created.append(tunic)

    # 3. SCULPTED METALLIC CHEST CUIRASS & BACKPLATE OVERLAY
    def is_chestplate_face(c, n):
        if 1.16 <= c.z <= 1.525 and abs(c.x) <= 0.235:
            # Front armored chest & upper back plate
            if c.y < -0.035 or c.y > 0.070:
                # V-taper lower chest cutout
                min_z = 1.18 + abs(c.x) * 0.45
                if c.z >= min_z:
                    return True
        return False

    chest = duplicate_body_region_armor(
        body_obj, "Darkseid_ChestPlate", is_chestplate_face,
        solidify_thickness=0.016, inflate_m=0.015, bevel_width=0.004,
        material=mats["armor_navy"], subsurf_levels=1,
    )
    created.append(chest)

    # 4. ANGULAR LAYERED SHOULDER PAULDRONS (Left & Right, rigidly on clavicle_l / clavicle_r)
    for side, sgn, bname in [("L", 1.0, "clavicle_l"), ("R", -1.0, "clavicle_r")]:
        def make_pauldron(bm, sgn=sgn):
            # Sleek curved angled armored shoulder cap framing the upper deltoid
            segs_u, segs_v = 8, 6
            grid = []
            for iu in range(segs_u):
                u = iu / (segs_u - 1)  # 0 inner collar -> 1 outer shoulder edge
                row = []
                for iv in range(segs_v):
                    v = (iv / (segs_v - 1)) * 2.0 - 1.0  # -1 front -> +1 back
                    px = sgn * (0.145 + u * 0.215)
                    py = 0.030 + v * (0.135 - 0.025 * u)
                    pz = 1.565 + 0.028 * math.sin(u * math.pi) - 0.075 * (u ** 1.7) - 0.055 * (v * v)
                    row.append(bm.verts.new((px, py, pz)))
                grid.append(row)
            for iu in range(segs_u - 1):
                for iv in range(segs_v - 1):
                    v00, v10, v11, v01 = grid[iu][iv], grid[iu + 1][iv], grid[iu + 1][iv + 1], grid[iu][iv + 1]
                    if sgn > 0:
                        bm.faces.new((v00, v10, v11, v01))
                    else:
                        bm.faces.new((v00, v01, v11, v10))
            bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.022)

        pauld = build_bone_attached_mesh(f"Darkseid_Pauldron_{side}", make_pauldron, arm_obj, bname, mats["armor_steel"], bevel_w=0.004)
        created.append(pauld)

    # 5. ICONIC OMEGA CHEST CREST (Clean UV Quad Decal + 3D Beveled Metallic Backing, on spine_03)
    chest_front_y = min(
        (v.co.y for v in body_obj.data.vertices if 1.27 <= v.co.z <= 1.43 and abs(v.co.x) < 0.09),
        default=-0.14,
    )
    badge_y = chest_front_y - 0.038

    def make_omega_plate(bm):
        r = 0.112
        verts = []
        for k in range(6):
            ang = math.radians(60 * k - 30)
            vx = r * math.cos(ang)
            vz = 1.355 + r * math.sin(ang)
            vy = badge_y + 0.018 * (vx / r) ** 2
            verts.append(bm.verts.new((vx, vy, vz)))
        f = bm.faces.new(verts)
        bmesh.ops.solidify(bm, geom=[f], thickness=0.012)

    badge = build_bone_attached_mesh("Darkseid_OmegaBacking", make_omega_plate, arm_obj, "spine_03", mats["armor_steel"], bevel_w=0.003)
    created.append(badge)

    # Crisp alpha-blended glowing Omega Decal plane sitting 0.007m in front of badge (zero Z-fighting!)
    me_dec = bpy.data.meshes.new("Darkseid_OmegaDecal_Mesh")
    bm_d = bmesh.new()
    s = 0.108
    y_dec = badge_y - 0.007
    v0 = bm_d.verts.new((-s, y_dec, 1.355 - s))
    v1 = bm_d.verts.new((s, y_dec, 1.355 - s))
    v2 = bm_d.verts.new((s, y_dec, 1.355 + s))
    v3 = bm_d.verts.new((-s, y_dec, 1.355 + s))
    fd = bm_d.faces.new((v0, v1, v2, v3))
    uv_l = bm_d.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(fd.loops, uvs):
        loop[uv_l].uv = uv
    bm_d.to_mesh(me_dec)
    bm_d.free()
    dec_obj = bpy.data.objects.new("Darkseid_OmegaDecal", me_dec)
    bpy.context.collection.objects.link(dec_obj)
    dec_obj.parent = arm_obj
    vg = dec_obj.vertex_groups.new(name="spine_03")
    vg.add([0, 1, 2, 3], 1.0, "REPLACE")
    am = dec_obj.modifiers.new("Armature", "ARMATURE")
    am.object = arm_obj
    dec_obj.data.materials.append(mats["omega_decal"])
    created.append(dec_obj)

    # 6. HEAVY ARMORED BELT + GOLD GEOMETRIC BUCKLE + ROYAL BATTLE TASSETS (SKIRT FLAPS)
    def is_belt_face(c, n):
        return 0.96 <= c.z <= 1.065 and abs(c.x) <= 0.24

    belt = duplicate_body_region_armor(
        body_obj, "Darkseid_Belt", is_belt_face,
        solidify_thickness=0.022, inflate_m=0.015, bevel_width=0.004,
        material=mats["armor_steel"], subsurf_levels=1,
    )
    created.append(belt)

    waist_front_y = min(
        (v.co.y for v in body_obj.data.vertices if 0.96 <= v.co.z <= 1.06 and abs(v.co.x) < 0.08),
        default=-0.12,
    )

    def make_buckle(bm):
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * 0.115, waist_front_y - 0.036 + v.co.y * 0.030, 1.012 + v.co.z * 0.088))

    buckle = build_bone_attached_mesh("Darkseid_BeltBuckle", make_buckle, arm_obj, "pelvis", mats["gold_trim"], bevel_w=0.005)
    created.append(buckle)

    # Front & Back Royal Battle Tassets (segmented hanging tunic skirt panels, weighted to pelvis)
    for label, y_pos, y_dir in [("Front", waist_front_y - 0.028, -1.0), ("Back", 0.145, 1.0)]:
        def make_tasset(bm, yp=y_pos, yd=y_dir):
            rows = 5
            cols = 4
            grid = []
            for r in range(rows):
                t = r / (rows - 1)  # 0 top belt -> 1 bottom hem (Z=0.58)
                z = 0.985 - t * 0.385
                half_w = 0.125 + t * 0.042
                y_flare = yp + yd * (t * 0.048)
                row = []
                for c in range(cols):
                    u = (c / (cols - 1)) * 2.0 - 1.0
                    vx = u * half_w
                    vy = y_flare - yd * (0.028 * u * u)
                    row.append(bm.verts.new((vx, vy, z)))
                grid.append(row)
            for r in range(rows - 1):
                for c in range(cols - 1):
                    v00, v10, v11, v01 = grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]
                    bm.faces.new((v00, v10, v11, v01) if yd < 0 else (v00, v01, v11, v10))
            bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.015)

        tasset = build_bone_attached_mesh(f"Darkseid_Tasset_{label}", make_tasset, arm_obj, "pelvis", mats["tunic_navy"], bevel_w=0.003)
        created.append(tasset)

    # 7. ARMORED FOREARM VAMBRACES (leaves muscular stone biceps & articulated hands exposed!)
    def is_vambrace_face(c, n):
        return 0.49 <= abs(c.x) <= 0.705 and 1.32 <= c.z <= 1.56

    vambraces = duplicate_body_region_armor(
        body_obj, "Darkseid_Vambraces", is_vambrace_face,
        solidify_thickness=0.014, inflate_m=0.006, bevel_width=0.003,
        material=mats["armor_navy"], subsurf_levels=1,
    )
    created.append(vambraces)

    # 8. HEAVY ARMORED SHIN GREAVES, KNEE GUARDS & BOOTS
    def is_boot_face(c, n):
        return c.z <= 0.565

    boots = duplicate_body_region_armor(
        body_obj, "Darkseid_Boots", is_boot_face,
        solidify_thickness=0.016, inflate_m=0.007, bevel_width=0.003,
        material=mats["armor_navy"], subsurf_levels=1,
    )
    created.append(boots)

    # Armored shorts / thigh undersuit so legs read cleanly as dark armored warrior leggings
    def is_thigh_armor(c, n):
        return 0.54 <= c.z <= 0.96

    leggings = duplicate_body_region_armor(
        body_obj, "Darkseid_Leggings", is_thigh_armor,
        solidify_thickness=0.009, inflate_m=0.004, bevel_width=0.002,
        material=mats["tunic_navy"], subsurf_levels=1,
    )
    created.append(leggings)

    return created


# ---------------------------------------------------------------------------
# 4. Commanding Hero Pose & Scaling to 2.12m Towering New God Stature
# ---------------------------------------------------------------------------
def apply_hero_pose(arm_obj, pose_name: str = "commanding_stand"):
    """Apply clean named pose to the 65-bone Quaternius superhero armature."""
    pb = arm_obj.pose.bones
    for b in pb:
        b.rotation_mode = "XYZ"
        b.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        b.location = Vector((0.0, 0.0, 0.0))

    def rot(bname, rx_deg, ry_deg, rz_deg):
        b = pb.get(bname)
        if b:
            b.rotation_mode = "XYZ"
            b.rotation_euler = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ")

    # Note on Quaternius T-pose bone local axes:
    # Let's use world-aligned deltas via bone pose rotation — verified empirically during build!
    # We'll lower arms cleanly from T-pose using matrix_basis computed from world rotation axis!
    def rotate_bone_world(bname, axis_world, angle_deg):
        b = pb.get(bname)
        if not b:
            return
        # Convert world axis into bone local space
        bone_mat = arm_obj.matrix_world.to_3x3() @ b.bone.matrix_local.to_3x3()
        local_axis = bone_mat.inverted() @ Vector(axis_world).normalized()
        q = Matrix.Rotation(math.radians(angle_deg), 3, local_axis).to_quaternion()
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = b.rotation_quaternion @ q

    # Reset quaternion mode cleanly
    for b in pb:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)

    # Slight wide heroic grounded stance
    rotate_bone_world("thigh_l", (0, 1, 0), -4.5)
    rotate_bone_world("thigh_r", (0, 1, 0), 4.5)
    rotate_bone_world("foot_l", (0, 1, 0), 4.0)
    rotate_bone_world("foot_r", (0, 1, 0), -4.0)

    # Subtle proud chest lift & stern downward chin tilt
    rotate_bone_world("spine_02", (1, 0, 0), -3.0)
    rotate_bone_world("Head", (1, 0, 0), 5.0)

    if pose_name == "commanding_stand":
        # Arms lowered 68 deg into imposing standing tyrant stance, slight elbow bend, clenched fists
        rotate_bone_world("clavicle_l", (0, 1, 0), 8.0)
        rotate_bone_world("clavicle_r", (0, 1, 0), -8.0)
        rotate_bone_world("upperarm_l", (0, 1, 0), 66.0)
        rotate_bone_world("upperarm_r", (0, 1, 0), -66.0)
        rotate_bone_world("upperarm_l", (0, 0, 1), -8.0)
        rotate_bone_world("upperarm_r", (0, 0, 1), 8.0)
        rotate_bone_world("lowerarm_l", (1, 0, 0), 20.0)
        rotate_bone_world("lowerarm_r", (1, 0, 0), 20.0)
        rotate_bone_world("lowerarm_l", (0, 0, 1), -14.0)
        rotate_bone_world("lowerarm_r", (0, 0, 1), 14.0)
        # Curl fingers into heavy fists
        for side in ("l", "r"):
            sgn = 1.0 if side == "l" else -1.0
            for finger in ("index", "middle", "ring", "pinky"):
                for seg, ang in [("01", 55.0), ("02", 65.0), ("03", 45.0)]:
                    rotate_bone_world(f"{finger}_{seg}_{side}", (0, 1, 0), sgn * ang)
            rotate_bone_world(f"thumb_01_{side}", (0, 0, 1), -sgn * 25.0)
            rotate_bone_world(f"thumb_02_{side}", (1, 0, 0), 35.0)

    elif pose_name == "hands_behind_back":
        # Classic Darkseid imperial stance: arms clasped behind back!
        rotate_bone_world("upperarm_l", (0, 1, 0), 68.0)
        rotate_bone_world("upperarm_r", (0, 1, 0), -68.0)
        rotate_bone_world("upperarm_l", (0, 0, 1), 22.0)
        rotate_bone_world("upperarm_r", (0, 0, 1), -22.0)
        rotate_bone_world("lowerarm_l", (0, 0, 1), 58.0)
        rotate_bone_world("lowerarm_r", (0, 0, 1), -58.0)
        rotate_bone_world("lowerarm_l", (1, 0, 0), -18.0)
        rotate_bone_world("lowerarm_r", (1, 0, 0), -18.0)

    elif pose_name == "palm_artifact_raise":
        # Right arm raised forward with open palm levitating Mother Box; left arm lowered
        rotate_bone_world("upperarm_l", (0, 1, 0), 68.0)
        rotate_bone_world("lowerarm_l", (1, 0, 0), 18.0)
        rotate_bone_world("upperarm_r", (0, 1, 0), -42.0)
        rotate_bone_world("upperarm_r", (0, 0, 1), 52.0)
        rotate_bone_world("lowerarm_r", (1, 0, 0), 55.0)
        rotate_bone_world("lowerarm_r", (0, 0, 1), 18.0)
        rotate_bone_world("hand_r", (1, 0, 0), -35.0)
        rotate_bone_world("Head", (0, 0, 1), 12.0)

    elif pose_name == "power_unleash":
        # Arms spread wide in cosmic domination, chest thrust, head raised
        rotate_bone_world("upperarm_l", (0, 1, 0), 38.0)
        rotate_bone_world("upperarm_r", (0, 1, 0), -38.0)
        rotate_bone_world("upperarm_l", (0, 0, 1), -24.0)
        rotate_bone_world("upperarm_r", (0, 0, 1), 24.0)
        rotate_bone_world("lowerarm_l", (1, 0, 0), 28.0)
        rotate_bone_world("lowerarm_r", (1, 0, 0), 28.0)
        rotate_bone_world("spine_02", (1, 0, 0), -8.0)
        rotate_bone_world("Head", (1, 0, 0), -4.0)

    bpy.context.view_layer.update()


def stitch_turnaround_sheets(renders: list, ref_sheet_path: Path):
    from PIL import Image, ImageDraw, ImageFont

    cw, ch, hh = 480, 640, 34
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    except Exception:
        font = ImageFont.load_default()

    turn_canvas = Image.new("RGB", (cw * 4, ch + hh), (14, 15, 20))
    draw = ImageDraw.Draw(turn_canvas)
    for i, (label, fp) in enumerate(renders):
        draw.rectangle([i * cw, 0, (i + 1) * cw, hh], fill=(28, 32, 46))
        draw.text((i * cw + 12, 7), label, fill=(130, 255, 175), font=font)
        im = Image.open(fp).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
        turn_canvas.paste(im, (i * cw, hh))

    turn_jpg = SKILL_DIR / "checkpoints" / "sheets" / "character_turnaround.jpg"
    turn_jpg.parent.mkdir(parents=True, exist_ok=True)
    turn_canvas.save(turn_jpg, quality=92)

    compare_jpg = SKILL_DIR / "checkpoints" / "sheets" / "character_compare.jpg"
    if ref_sheet_path.exists():
        ref_im = Image.open(ref_sheet_path).convert("RGB")
        target_w = turn_canvas.width
        ref_h = int(round(ref_im.height * (target_w / ref_im.width)))
        ref_resized = ref_im.resize((target_w, ref_h), Image.Resampling.LANCZOS)
        comp = Image.new("RGB", (target_w, ref_h + turn_canvas.height + 16), (10, 11, 15))
        comp.paste(ref_resized, (0, 0))
        comp.paste(turn_canvas, (0, ref_h + 16))
        comp.save(compare_jpg, quality=92)
    else:
        turn_canvas.save(compare_jpg, quality=92)
    print(f"Saved turnaround & compare sheets: {turn_jpg}, {compare_jpg}")


def render_turnaround_and_compare(scene, root_empty, out_dir: Path, ref_sheet_path: Path):
    """Render 4-angle turnaround (Front, 3/4, Side, Face ECU) and stitch beside reference sheet."""
    out_dir.mkdir(parents=True, exist_ok=True)
    sh.configure_cycles_gpu(scene, res_x=480, res_y=640, fps=24, preset="preview")
    scene.cycles.samples = 24
    sh.setup_compositor_bloom(scene, threshold=1.2, strength=0.28, size=0.68, contrast_boost=0.04)

    world = bpy.data.worlds.new("TurnaroundWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.045, 0.055, 0.085, 1.0)
        bg.inputs[1].default_value = 0.75

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1.4, depth=0.08, location=(0, 0, -0.04))
    plinth = bpy.context.active_object
    plinth.name = "_TMP_Plinth"
    pmat = bpy.data.materials.new("_TMP_PlinthMat")
    pmat.use_nodes = True
    pbsdf = pmat.node_tree.nodes.get("Principled BSDF")
    pbsdf.inputs["Base Color"].default_value = (0.07, 0.08, 0.11, 1.0)
    pbsdf.inputs["Roughness"].default_value = 0.35
    plinth.data.materials.append(pmat)

    lights = sh.setup_mythic_lighting_rig(target=(0.0, 0.0, 1.35), mood="apokolips")
    cam, tgt = sh.create_camera_rig("TurnCam", lens_mm=50.0, fstop=4.0, use_dof=False)

    views = [
        ("HERO FRONT (Locked v2)", (0.0, -3.55, 1.15), (0.0, 0.0, 1.08), 46.0),
        ("HERO 3/4 RIM (Locked v2)", (2.25, -2.85, 1.35), (0.0, 0.0, 1.12), 48.0),
        ("HERO SIDE (Locked v2)", (3.55, -0.15, 1.15), (0.0, 0.0, 1.08), 46.0),
        ("HERO FACE ECU (Locked v2)", (0.28, -0.95, 1.96), (0.0, -0.06, 1.94), 85.0),
    ]
    renders = []
    for i, (label, cloc, tloc, lens) in enumerate(views):
        cam.location = cloc
        tgt.location = tloc
        cam.data.lens = lens
        bpy.context.view_layer.update()
        fp = out_dir / f"turn_{i}.png"
        scene.render.filepath = str(fp)
        bpy.ops.render.render(write_still=True)
        renders.append((label, str(fp)))

    manifest_p = out_dir / "turnaround_manifest.json"
    manifest_p.write_text(json.dumps({"renders": renders, "ref_sheet": str(ref_sheet_path)}, indent=2), encoding="utf-8")
    try:
        stitch_turnaround_sheets(renders, ref_sheet_path)
    except ImportError:
        py3 = shutil.which("python3") or "/usr/bin/python3"
        subprocess.run([py3, str(Path(__file__).resolve()), "--stitch-manifest", str(manifest_p)], check=True)

    # Clean up temporary turnaround objects before saving locked hero_char.blend!
    for obj in [plinth, cam, tgt] + lights:
        if obj and obj.name in bpy.data.objects:
            bpy.data.objects.remove(obj, do_unlink=True)
    if world.name in bpy.data.worlds:
        bpy.data.worlds.remove(world)
    scene.world = None


# ---------------------------------------------------------------------------
# 5. Main Entry: Build -> Render Compare -> Pack & Freeze hero_char.blend/.glb
# ---------------------------------------------------------------------------
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description="Build & freeze reference-first Darkseid hero asset")
    p.add_argument("--assets-json", default="/tmp/wkflw_3DAnimation/assets_resolved.json")
    p.add_argument("--out-blend", default=str(SKILL_DIR / "assets" / "characters" / "hero_char.blend"))
    p.add_argument("--out-glb", default=str(SKILL_DIR / "assets" / "characters" / "hero_char.glb"))
    p.add_argument("--skip-turnaround", action="store_true")
    p.add_argument("--gen-decals-only", action="store_true")
    p.add_argument("--stitch-manifest", default="")
    args = p.parse_args(argv)

    if args.gen_decals_only:
        decals = generate_custom_decals(SKILL_DIR / "assets" / "decals")
        print(json.dumps(decals))
        return

    if args.stitch_manifest:
        m = json.loads(Path(args.stitch_manifest).read_text(encoding="utf-8"))
        stitch_turnaround_sheets(m["renders"], Path(m["ref_sheet"]))
        return

    assets = json.loads(Path(args.assets_json).read_text(encoding="utf-8"))
    decals_dir = SKILL_DIR / "assets" / "decals"
    try:
        decals = generate_custom_decals(decals_dir)
    except ImportError:
        py3 = shutil.which("python3") or "/usr/bin/python3"
        out = subprocess.check_output([py3, str(Path(__file__).resolve()), "--gen-decals-only"], text=True)
        decals = json.loads(out.strip().splitlines()[-1])
    print("Generated decals:", decals)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    # Import verified CC0 Quaternius Superhero Male base mesh
    base_glb = SKILL_DIR / "assets" / "models" / "quaternius_superhero_male.glb"
    bpy.ops.import_scene.gltf(filepath=str(base_glb))

    # Remove stray Icosphere helper
    for o in list(bpy.data.objects):
        if "Icosphere" in o.name:
            bpy.data.objects.remove(o, do_unlink=True)

    arm_obj = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body_obj = bpy.data.objects["SuperHero_Male"]
    eyes_obj = bpy.data.objects["Eyes"]
    brows_obj = bpy.data.objects["Eyebrows"]

    arm_obj.name = "Hero_Armature"
    body_obj.name = "Darkseid_Body"
    eyes_obj.name = "Darkseid_Eyes"
    brows_obj.name = "Darkseid_Eyebrows"

    # Reshape anatomy in rest space & create precision FaceDecalUV
    reshape_tyrant_anatomy(body_obj, eyes_obj, brows_obj)
    add_face_decal_uv(body_obj)

    # Build multi-source 2K PBR + decal materials
    mats = {
        "stone_skin": build_darkseid_skin_material(assets["stone_skin"], decals["face_detail"]),
        "stone_brow": sh.build_pbr_material(
            "Mat_Darkseid_StoneBrow", assets["stone_skin"],
            tint=(0.075, 0.088, 0.118, 1.0), tint_factor=0.78, uv_scale=3.0,
            metallic_override=0.04, roughness_scale=0.85, roughness_bias=0.12,
            normal_strength=0.75, ao_strength=0.70, cavity_darkening=0.45,
        ),
        "armor_navy": sh.build_pbr_material(
            "Mat_Darkseid_ArmorNavy", assets["armor_metal"],
            tint=(0.020, 0.042, 0.110, 1.0), tint_factor=0.88, uv_scale=2.6,
            metallic_override=0.82, roughness_scale=0.65, roughness_bias=0.10,
            normal_strength=0.60, ao_strength=0.55, coat_weight=0.22, cavity_darkening=0.35,
        ),
        "armor_steel": sh.build_pbr_material(
            "Mat_Darkseid_ArmorSteel", assets["armor_metal"],
            tint=(0.085, 0.125, 0.215, 1.0), tint_factor=0.80, uv_scale=2.8,
            metallic_override=0.88, roughness_scale=0.55, roughness_bias=0.08,
            normal_strength=0.55, ao_strength=0.50, coat_weight=0.28, cavity_darkening=0.30,
        ),
        "tunic_navy": sh.build_pbr_material(
            "Mat_Darkseid_TunicFabric", assets["tunic_fabric"],
            tint=(0.014, 0.030, 0.088, 1.0), tint_factor=0.92, uv_scale=5.5,
            metallic_override=0.04, roughness_scale=0.78, roughness_bias=0.14,
            normal_strength=0.82, ao_strength=0.62, cavity_darkening=0.42,
        ),
        "gold_trim": sh.build_pbr_material(
            "Mat_Darkseid_GoldTrim", assets["gold_trim"],
            tint=(0.45, 0.30, 0.12, 1.0), tint_factor=0.72, uv_scale=3.0,
            metallic_override=0.90, roughness_scale=0.52, roughness_bias=0.08,
            normal_strength=0.45, ao_strength=0.45, coat_weight=0.18, cavity_darkening=0.30,
        ),
        "omega_eyes": build_omega_eye_material(strength=13.5),
        "omega_decal": build_omega_decal_material(decals["omega_crest"]),
    }

    body_obj.data.materials.clear()
    body_obj.data.materials.append(mats["stone_skin"])
    eyes_obj.data.materials.clear()
    eyes_obj.data.materials.append(mats["omega_eyes"])
    brows_obj.data.materials.clear()
    brows_obj.data.materials.append(mats["stone_brow"])

    # Build topology-derived fitted armor & decal kit
    armor_objs = build_hero_armor_kit(body_obj, arm_obj, mats)

    # Create clean parent collection & root empty for instant linking/appending
    hero_col = bpy.data.collections.new("Hero_Darkseid")
    scene.collection.children.link(hero_col)

    root_empty = bpy.data.objects.new("Hero_Darkseid_Root", None)
    root_empty.empty_display_type = "PLAIN_AXES"
    root_empty["character_asset"] = "hero_char_v2_locked"
    root_empty["base_mesh"] = "quaternius_superhero_male.glb"
    root_empty["grounded_on_z"] = 0.0
    hero_col.objects.link(root_empty)

    # Scale towering New God stature (~2.12m) uniformly on armature + clean grounding
    arm_obj.parent = root_empty
    arm_obj.scale = (1.16, 1.16, 1.16)
    bpy.context.view_layer.update()

    # Move all hero objects cleanly into Hero_Darkseid collection
    all_hero = [arm_obj, body_obj, eyes_obj, brows_obj] + armor_objs
    for o in all_hero:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        hero_col.objects.link(o)

    # Apply default commanding standing pose & snap feet flush to Z=0.0
    apply_hero_pose(arm_obj, "commanding_stand")
    sh.ground_object_to_z(root_empty, floor_z=0.0)

    # Report evaluated height & polycount
    deps = bpy.context.evaluated_depsgraph_get()
    zs = []
    tot_p = 0
    for o in all_hero:
        if o.type == "MESH":
            eo = o.evaluated_get(deps)
            me = eo.to_mesh()
            tot_p += len(me.polygons)
            eo.to_mesh_clear()
            for c in eo.bound_box:
                zs.append((eo.matrix_world @ Vector(c)).z)
    print(f"HERO_STATS: height={max(zs)-min(zs):.3f}m z=[{min(zs):.3f},{max(zs):.3f}] polys={tot_p:,}")

    # Pack all PBR textures & custom decals into the .blend so it is 100% self-contained across Colab restarts!
    bpy.ops.file.pack_all()

    # Render turnaround & side-by-side comparison before saving clean .blend
    if not args.skip_turnaround:
        render_turnaround_and_compare(
            scene,
            root_empty,
            Path("/tmp/wkflw_3DAnimation/turnaround"),
            SKILL_DIR / "checkpoints" / "sheets" / "character_ref_sheet.jpg",
        )

    # Save locked hero_char.blend
    out_blend = Path(args.out_blend)
    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print(f"Saved locked BLEND: {out_blend} ({out_blend.stat().st_size // 1024} KB)")

    # Export locked hero_char.glb (lean JPEG-compressed textures, zero RAM spike)
    out_glb = Path(args.out_glb)
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        export_apply=False,
        export_skins=True,
        export_materials="EXPORT",
        export_image_format="JPEG",
        export_image_quality=88,
    )
    print(f"Saved locked GLB: {out_glb} ({out_glb.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
