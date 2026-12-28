#!/usr/bin/env python3
"""
Blender 5.2+ Scene Helpers for 3DAnimation Workflow (Phase 2).
Tailored to high-contrast vertical (9:16) mythic/cosmic 3D storytelling:
  - GPU Cycles OptiX/CUDA + OpenImageDenoise + AgX color management + persistent data
  - Blender 5.2 native Compositor NodeGroup (Bloom + subtle contrast grade, CPU compositor safe)
  - Real multi-source PBR material builder (triplanar BOX projection + sRGB/Non-Color verified + AO cavity)
  - Dramatic warm-vs-cool mythic lighting rigs (Apokolips, Cosmic, Neutral)
  - Camera rig + multi-axis curved easing + Blender 5.2 Slotted Action F-curve helper
  - Grounding / contact snap + smooth bevel utilities
"""

import math
import os
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

PERSIST_CACHE = Path("/content/agy_workspace/assets/3DAnimation_cache")
SKILL_DIR = Path(__file__).resolve().parent.parent


def _resolve_path(path_str: str) -> Path:
    p = Path(path_str)
    if p.exists():
        return p
    # Rebind /tmp/asset_cache/... to persistent cache automatically
    s = str(path_str)
    if "/tmp/asset_cache/" in s:
        rel = s.split("/tmp/asset_cache/", 1)[1]
        cand = PERSIST_CACHE / rel
        if cand.exists():
            return cand
    return p


def _load_img(path_str: str, colorspace: str = "sRGB"):
    p = _resolve_path(path_str)
    if not p.exists():
        raise FileNotFoundError(f"Texture/HDRI file not found: {path_str} (resolved: {p})")
    img = bpy.data.images.load(str(p), check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        # Fallback if Linear Rec.709 not available under exact name
        for alt in ("Linear", "Non-Color", "sRGB"):
            try:
                img.colorspace_settings.name = alt
                break
            except Exception:
                pass
    return img


def configure_cycles_gpu(scene, res_x=720, res_y=1280, fps=24, preset="preview"):
    """
    Configure Cycles GPU on NVIDIA Tesla T4 (Blender 5.2 LTS):
      - Prefers OPTIX, automatically falls back to CUDA if OPTIX unavailable.
      - OpenImageDenoise on GPU with RGB_ALBEDO_NORMAL passes.
      - Compositor device set to CPU to prevent headless OpenGL/Vulkan crashes.
      - AgX view transform with punchy comic-cinematic contrast.
    """
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.use_persistent_data = True
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    prefs = bpy.context.preferences.addons["cycles"].preferences
    chosen_backend = "CPU"
    # Empirical Tesla T4 (Turing CC 7.5, no RT cores) optimization:
    # CUDA avoids 150s+ OptiX PTX JIT stalls on 2-vCPU Colab instances and renders immediately.
    # On RTX GPUs with hardware RT cores, OPTIX is preferred.
    order = ("OPTIX", "CUDA")
    try:
        prefs.compute_device_type = "CUDA"
        prefs.refresh_devices()
        names = " ".join(d.name for d in prefs.devices if d.type == "CUDA")
        if "T4" in names or "Tesla" in names:
            order = ("CUDA", "OPTIX")
    except Exception:
        pass

    for candidate in order:
        try:
            prefs.compute_device_type = candidate
            prefs.refresh_devices()
            matching = [d for d in prefs.devices if d.type == candidate]
            if matching:
                for d in prefs.devices:
                    d.use = (d.type == candidate)
                chosen_backend = candidate
                break
        except Exception:
            continue

    scene.cycles.device = "GPU" if chosen_backend in ("OPTIX", "CUDA") else "CPU"
    preset_map = {
        "ultra_fast": (12, 0.08, 3, 2, 2),
        "preview": (24, 0.05, 4, 2, 2),
        "hero": (48, 0.025, 6, 3, 3),
    }
    samples, adapt, max_b, diff_b, gloss_b = preset_map.get(preset, preset_map["preview"])
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = adapt
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = (chosen_backend in ("OPTIX", "CUDA"))

    scene.cycles.max_bounces = max_b
    scene.cycles.diffuse_bounces = diff_b
    scene.cycles.glossy_bounces = gloss_b
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.volume_bounces = 0
    scene.cycles.sample_clamp_indirect = 8.0

    # VRAM guard for 16GB Tesla T4
    scene.render.use_simplify = True
    scene.render.simplify_subdivision_render = 2
    if hasattr(scene.render, "simplify_texture_limit"):
        scene.render.simplify_texture_limit = "2048"

    # AgX Cinematic Color Management
    scene.view_settings.view_transform = "AgX"
    for look in ("AgX - Medium High Contrast", "AgX - High Contrast", "None"):
        try:
            scene.view_settings.look = look
            break
        except Exception:
            continue
    scene.view_settings.exposure = 0.15
    scene.view_settings.gamma = 1.0
    return chosen_backend


def setup_compositor_bloom(
    scene,
    threshold=1.15,
    strength=0.30,
    size=0.72,
    glare_type="Bloom",
    contrast_boost=0.06,
):
    """Blender 5.2+ CompositorNodeTree with Glare (Bloom) + subtle contrast lift."""
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"
    scene.use_nodes = True

    ng = bpy.data.node_groups.new("3DAnimation_Compositor", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = ng

    rl = ng.nodes.new("CompositorNodeRLayers")
    rl.location = (-400, 0)

    glare = ng.nodes.new("CompositorNodeGlare")
    glare.location = (-100, 0)
    glare.inputs["Type"].default_value = glare_type
    glare.inputs["Quality"].default_value = "Medium"
    glare.inputs["Threshold"].default_value = float(threshold)
    glare.inputs["Strength"].default_value = float(strength)
    glare.inputs["Size"].default_value = float(size)

    bc = ng.nodes.new("CompositorNodeBrightContrast")
    bc.location = (180, 0)
    bc.inputs["Brightness"].default_value = 0.0
    bc.inputs["Contrast"].default_value = float(contrast_boost)

    out = ng.nodes.new("NodeGroupOutput")
    out.location = (440, 0)

    ng.links.new(rl.outputs["Image"], glare.inputs["Image"])
    ng.links.new(glare.outputs["Image"], bc.inputs["Image"])
    ng.links.new(bc.outputs["Image"], out.inputs["Image"])
    return ng


def build_pbr_material(
    name: str,
    manifest: dict,
    tint=(1.0, 1.0, 1.0, 1.0),
    tint_factor=0.0,
    uv_scale=1.0,
    metallic_override=None,
    roughness_scale=1.0,
    roughness_bias=0.0,
    normal_strength=1.0,
    ao_strength=0.5,
    coat_weight=0.0,
    cavity_darkening=0.25,
):
    """
    Build a high-craft Principled BSDF PBR material from an asset_fetcher manifest:
      - Uses Object coordinates + BOX triplanar projection (blend=0.25) so procedural
        and sculpted meshes without manual UV unwraps get zero texture stretching!
      - Enforces strict sRGB for Albedo and Non-Color for Normal/Roughness/Metallic/AO.
      - Mixes ambient occlusion + procedural Ambient Occlusion cavity shader for deep crevices.
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (700, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (380, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-700, 0)
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    maps = (manifest or {}).get("maps", {})

    def add_tex(key, cs, loc_xy):
        info = maps.get(key)
        if not info:
            return None
        p = _resolve_path(info["path"])
        if not p.exists():
            return None
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.location = loc_xy
        tex.image = _load_img(str(p), cs)
        tex.projection = "BOX"
        tex.projection_blend = 0.25
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        return tex

    # 1. Albedo + Tint + Map AO + Zero-Ray Geometric Pointiness Cavity Darkening
    # NOTE (Blender 5.2): ShaderNodeMix (data_type='RGBA') uses socket indices:
    #   inputs[0]=Factor, inputs[6]=A_Color, inputs[7]=B_Color, outputs[2]=Result_Color!
    tex_alb = add_tex("albedo", "sRGB", (-440, 320))
    color_sock = None
    if tex_alb:
        color_sock = tex_alb.outputs["Color"]
        if tint_factor > 0.0:
            mix_t = nt.nodes.new("ShaderNodeMix")
            mix_t.data_type = "RGBA"
            mix_t.blend_type = "MIX"
            mix_t.location = (-160, 320)
            mix_t.inputs[0].default_value = float(tint_factor)
            mix_t.inputs[7].default_value = tint
            nt.links.new(color_sock, mix_t.inputs[6])
            color_sock = mix_t.outputs[2]
    else:
        bsdf.inputs["Base Color"].default_value = tint

    tex_ao = add_tex("ao", "Non-Color", (-440, 80))
    if color_sock and tex_ao and ao_strength > 0.0:
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.location = (20, 260)
        mix_ao.inputs[0].default_value = float(ao_strength)
        nt.links.new(color_sock, mix_ao.inputs[6])
        nt.links.new(tex_ao.outputs["Color"], mix_ao.inputs[7])
        color_sock = mix_ao.outputs[2]

    if color_sock and cavity_darkening > 0.0:
        # Zero-extra-ray crevice darkening via Geometry Pointiness (2x faster than 8-ray AO node!)
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        geo.location = (-360, 120)
        ramp_c = nt.nodes.new("ShaderNodeValToRGB")
        ramp_c.location = (-160, 120)
        ramp_c.color_ramp.elements[0].position = 0.44
        ramp_c.color_ramp.elements[0].color = (0.35, 0.35, 0.38, 1.0)
        ramp_c.color_ramp.elements[1].position = 0.56
        ramp_c.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(geo.outputs["Pointiness"], ramp_c.inputs["Fac"])
        mix_cav = nt.nodes.new("ShaderNodeMix")
        mix_cav.data_type = "RGBA"
        mix_cav.blend_type = "MULTIPLY"
        mix_cav.location = (180, 240)
        mix_cav.inputs[0].default_value = float(cavity_darkening)
        nt.links.new(color_sock, mix_cav.inputs[6])
        nt.links.new(ramp_c.outputs["Color"], mix_cav.inputs[7])
        color_sock = mix_cav.outputs[2]

    if color_sock:
        nt.links.new(color_sock, bsdf.inputs["Base Color"])

    # 2. Roughness (scaled + biased + clamped cleanly)
    tex_rough = add_tex("roughness", "Non-Color", (-440, -160))
    if tex_rough:
        m_mul = nt.nodes.new("ShaderNodeMath")
        m_mul.operation = "MULTIPLY_ADD"
        m_mul.use_clamp = True
        m_mul.location = (40, -140)
        m_mul.inputs[1].default_value = float(roughness_scale)
        m_mul.inputs[2].default_value = float(roughness_bias)
        nt.links.new(tex_rough.outputs["Color"], m_mul.inputs[0])
        nt.links.new(m_mul.outputs["Value"], bsdf.inputs["Roughness"])
    else:
        # Procedural micro-roughness variation so never flat plastic
        n_r = nt.nodes.new("ShaderNodeTexNoise")
        n_r.inputs["Scale"].default_value = 18.0
        n_r.inputs["Detail"].default_value = 6.0
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = max(0.08, 0.35 * roughness_scale + roughness_bias)
        mr.inputs["To Max"].default_value = min(0.95, 0.65 * roughness_scale + roughness_bias)
        nt.links.new(mp.outputs["Vector"], n_r.inputs["Vector"])
        nt.links.new(n_r.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    # 3. Metallic
    if metallic_override is not None:
        bsdf.inputs["Metallic"].default_value = float(metallic_override)
    else:
        tex_met = add_tex("metallic", "Non-Color", (-440, -400))
        if tex_met:
            nt.links.new(tex_met.outputs["Color"], bsdf.inputs["Metallic"])

    # 4. Normal / Bump
    tex_nor = add_tex("normal", "Non-Color", (-440, -640))
    if tex_nor:
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (60, -560)
        nmap.inputs["Strength"].default_value = float(normal_strength)
        nt.links.new(tex_nor.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        # Procedural micro-bump fallback
        n_b = nt.nodes.new("ShaderNodeTexNoise")
        n_b.inputs["Scale"].default_value = 24.0
        n_b.inputs["Detail"].default_value = 8.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.25 * normal_strength
        nt.links.new(mp.outputs["Vector"], n_b.inputs["Vector"])
        nt.links.new(n_b.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if coat_weight > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = float(coat_weight)
        bsdf.inputs["Coat Roughness"].default_value = 0.18

    return mat


def build_emissive_material(name: str, color=(1.0, 0.2, 0.05, 1.0), strength=10.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = color
    em.inputs["Strength"].default_value = float(strength)
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _point_at(obj, target_vec):
    direction = Vector(target_vec) - obj.location
    rot_quat = direction.to_track_quat("-Z", "Y")
    obj.rotation_euler = rot_quat.to_euler()


def setup_mythic_lighting_rig(target=(0.0, 0.0, 1.5), mood="apokolips"):
    """
    Dramatic 4-light high-contrast mythic rig matching Reference DNA + U2 (cool-vs-warm color contrast):
      - Key: Sculpted 3/4 warm crimson/amber or cool key
      - Rim L/R: Crisp steel-cyan / ice-blue edge separation rim (breaks monochrome mud!)
      - Under-fill / Fire-pit bounce: Subtle low molten bounce lighting chiseled brow & armor
    """
    tx, ty, tz = target
    lights_cfg = {
        "apokolips": [
            ("Key_MoltenWarm", "AREA", (tx - 3.6, ty - 4.2, tz + 3.4), (1.0, 0.56, 0.30), 620.0, 2.2),
            ("Rim_SteelCyan", "AREA", (tx + 3.8, ty + 2.8, tz + 2.8), (0.38, 0.72, 1.0), 540.0, 1.6),
            ("Rim_BackAmber", "AREA", (tx - 2.6, ty + 3.4, tz + 2.4), (1.0, 0.32, 0.08), 420.0, 1.8),
            ("Fill_FireBounce", "AREA", (tx + 0.5, ty - 3.2, tz - 1.1), (1.0, 0.26, 0.06), 175.0, 2.8),
            ("Top_CrownKick", "SPOT", (tx + 0.2, ty - 1.8, tz + 5.2), (0.78, 0.86, 1.0), 340.0, 1.2),
        ],
        "cosmic": [
            ("Cosmic_KeyCold", "AREA", (tx - 4.2, ty - 4.8, tz + 3.2), (0.72, 0.85, 1.0), 680.0, 2.4),
            ("Cosmic_RimCrimson", "AREA", (tx + 4.0, ty + 2.6, tz + 2.2), (1.0, 0.20, 0.12), 620.0, 1.8),
            ("Cosmic_RimCyan", "AREA", (tx - 3.8, ty + 3.0, tz + 2.6), (0.28, 0.68, 1.0), 480.0, 1.8),
            ("Cosmic_EarthBounce", "AREA", (tx - 0.8, ty - 2.4, tz - 2.0), (0.20, 0.52, 1.0), 220.0, 3.0),
        ],
    }
    created = []
    for lname, ltype, loc, col, energy, size in lights_cfg.get(mood, lights_cfg["apokolips"]):
        ld = bpy.data.lights.new(lname, type=ltype)
        ld.color = col
        ld.energy = energy
        if ltype == "AREA":
            ld.size = size
            ld.spread = math.radians(85.0)
        elif ltype == "SPOT":
            ld.spot_size = math.radians(52.0)
            ld.spot_blend = 0.45
            ld.shadow_soft_size = 0.35
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        _point_at(lo, target)
        bpy.context.collection.objects.link(lo)
        created.append(lo)
    return created


def apply_smooth_bevel(obj, bevel_width=0.02, segments=2):
    if obj.type != "MESH":
        return obj
    for poly in obj.data.polygons:
        poly.use_smooth = True
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = bevel_width
    bev.segments = segments
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(30.0)
    bev.harden_normals = False
    return obj


def ground_object_to_z(root_obj, floor_z=0.0):
    """Snap root_obj so the lowest evaluated mesh vertex across its hierarchy sits flush at floor_z."""
    deps = bpy.context.evaluated_depsgraph_get()
    min_z = float("inf")
    objs = [root_obj] + list(root_obj.children_recursive)
    for o in objs:
        if o.type != "MESH":
            continue
        eo = o.evaluated_get(deps)
        mw = eo.matrix_world
        for corner in eo.bound_box:
            wz = (mw @ Vector(corner)).z
            if wz < min_z:
                min_z = wz
    if math.isfinite(min_z):
        root_obj.location.z += (floor_z - min_z)
        bpy.context.view_layer.update()
    return root_obj


def create_camera_rig(name="MainCam", lens_mm=36.0, fstop=2.8, use_dof=True):
    cam_data = bpy.data.cameras.new(name + "_Data")
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.05
    cam_data.clip_end = 500.0
    cam_data.dof.use_dof = use_dof
    cam_data.dof.aperture_fstop = fstop

    cam = bpy.data.objects.new(name, cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    tgt = bpy.data.objects.new(name + "_Target", None)
    bpy.context.collection.objects.link(tgt)

    trk = cam.constraints.new("TRACK_TO")
    trk.target = tgt
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"
    cam_data.dof.focus_object = tgt
    return cam, tgt


def get_object_fcurves(id_block):
    """Blender 5.2 Slotted Action + legacy F-curve iterator."""
    ad = getattr(id_block, "animation_data", None)
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "layers"):
        fcs = []
        slot = getattr(ad, "action_slot", None)
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    if slot is None or cb.slot == slot:
                        fcs.extend(list(cb.fcurves))
        return fcs
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    return []


def set_smooth_easing(id_block):
    for fc in get_object_fcurves(id_block):
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"


def keyframe_camera_shot(
    cam, tgt,
    f_start, f_end,
    cam_start, cam_end,
    tgt_start, tgt_end,
    lens_start=36.0, lens_end=None,
    fstop=2.8,
    cam_mid=None, tgt_mid=None,
):
    if lens_end is None:
        lens_end = lens_start
    cam.location = cam_start
    cam.keyframe_insert("location", frame=f_start)
    tgt.location = tgt_start
    tgt.keyframe_insert("location", frame=f_start)
    cam.data.lens = lens_start
    cam.data.keyframe_insert("lens", frame=f_start)
    cam.data.dof.aperture_fstop = fstop
    cam.data.dof.keyframe_insert("aperture_fstop", frame=f_start)

    if cam_mid is not None:
        f_mid = int(round((f_start + f_end) * 0.5))
        cam.location = cam_mid
        cam.keyframe_insert("location", frame=f_mid)
        if tgt_mid is not None:
            tgt.location = tgt_mid
            tgt.keyframe_insert("location", frame=f_mid)

    cam.location = cam_end
    cam.keyframe_insert("location", frame=f_end)
    tgt.location = tgt_end
    tgt.keyframe_insert("location", frame=f_end)
    cam.data.lens = lens_end
    cam.data.keyframe_insert("lens", frame=f_end)
    cam.data.dof.aperture_fstop = fstop
    cam.data.dof.keyframe_insert("aperture_fstop", frame=f_end)


def save_blend_clean(path_str: str):
    p = Path(path_str)
    p.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(p))
    return p


def load_locked_hero_character(
    blend_path: str = None,
    location=(0.0, 0.0, 0.0),
    floor_z: float = 0.0,
):
    """
    Load the LOCKED reference-first hero character collection (`Hero_Darkseid`) directly
    from `assets/characters/hero_char.blend` (NEVER rebuild from primitive shapes!).
    Returns (hero_root, hero_armature, eye_emission_socket_or_mat).
    """
    bp = Path(blend_path) if blend_path else (SKILL_DIR / "assets" / "characters" / "hero_char.blend")
    if not bp.exists():
        raise FileNotFoundError(f"Locked hero character not found: {bp}. Run character_builder.py first!")

    with bpy.data.libraries.load(str(bp), link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c == "Hero_Darkseid"]

    hero_col = next((c for c in dst.collections if c is not None), None)
    if hero_col is None:
        raise RuntimeError(f"Collection 'Hero_Darkseid' missing inside {bp}")

    if hero_col.name not in [c.name for c in bpy.context.scene.collection.children]:
        bpy.context.scene.collection.children.link(hero_col)

    hero_root = next((o for o in hero_col.objects if o.name.startswith("Hero_Darkseid_Root")), None)
    hero_arm = next((o for o in hero_col.objects if o.type == "ARMATURE"), None)
    if hero_root is None or hero_arm is None:
        raise RuntimeError("Locked Hero_Darkseid collection missing root empty or armature!")

    hero_root["character_asset"] = "hero_char_v2_locked"
    hero_root["character_source_blend"] = str(bp)
    hero_root["grounded_on_z"] = float(floor_z)
    hero_root.location = Vector(location)
    bpy.context.view_layer.update()
    ground_object_to_z(hero_root, floor_z=floor_z)

    eye_mat = bpy.data.materials.get("Mat_Darkseid_OmegaEyes")
    return hero_root, hero_arm, eye_mat


def _rotate_bone_world(arm_obj, pb, bname, axis_world, angle_deg):
    b = pb.get(bname)
    if not b:
        return
    bone_mat = arm_obj.matrix_world.to_3x3() @ b.bone.matrix_local.to_3x3()
    local_axis = bone_mat.inverted() @ Vector(axis_world).normalized()
    q = Matrix.Rotation(math.radians(angle_deg), 3, local_axis).to_quaternion()
    b.rotation_mode = "QUATERNION"
    b.rotation_quaternion = b.rotation_quaternion @ q


def keyframe_hero_pose(
    arm_obj,
    pose_name: str,
    frame: int,
    head_yaw_deg: float = 0.0,
    head_pitch_deg: float = 0.0,
    torso_yaw_deg: float = 0.0,
    breathe_deg: float = 0.0,
):
    """Apply & keyframe a commanding named pose on the 65-bone locked hero armature."""
    pb = arm_obj.pose.bones
    for b in pb:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)

    rot = lambda bn, ax, deg: _rotate_bone_world(arm_obj, pb, bn, ax, deg)

    # Wide grounded tyrant base stance
    rot("thigh_l", (0, 1, 0), -4.5)
    rot("thigh_r", (0, 1, 0), 4.5)
    rot("foot_l", (0, 1, 0), 4.0)
    rot("foot_r", (0, 1, 0), -4.0)
    rot("spine_01", (0, 0, 1), torso_yaw_deg * 0.4)
    rot("spine_02", (0, 0, 1), torso_yaw_deg * 0.6)
    rot("spine_02", (1, 0, 0), -3.0 + breathe_deg)
    rot("Head", (1, 0, 0), 5.0 + head_pitch_deg)
    rot("Head", (0, 0, 1), head_yaw_deg)

    if pose_name == "commanding_stand":
        rot("clavicle_l", (0, 1, 0), 8.0)
        rot("clavicle_r", (0, 1, 0), -8.0)
        rot("upperarm_l", (0, 1, 0), 66.0)
        rot("upperarm_r", (0, 1, 0), -66.0)
        rot("upperarm_l", (0, 0, 1), -8.0)
        rot("upperarm_r", (0, 0, 1), 8.0)
        rot("lowerarm_l", (1, 0, 0), 20.0)
        rot("lowerarm_r", (1, 0, 0), 20.0)
        rot("lowerarm_l", (0, 0, 1), -14.0)
        rot("lowerarm_r", (0, 0, 1), 14.0)
        for side, sgn in [("l", 1.0), ("r", -1.0)]:
            for finger in ("index", "middle", "ring", "pinky"):
                for seg, ang in [("01", 55.0), ("02", 65.0), ("03", 45.0)]:
                    rot(f"{finger}_{seg}_{side}", (0, 1, 0), sgn * ang)

    elif pose_name == "hands_behind_back":
        rot("clavicle_l", (0, 1, 0), 8.0)
        rot("clavicle_r", (0, 1, 0), -8.0)
        rot("upperarm_l", (0, 1, 0), 72.0)
        rot("upperarm_r", (0, 1, 0), -72.0)
        rot("upperarm_l", (1, 0, 0), -18.0)
        rot("upperarm_r", (1, 0, 0), -18.0)
        rot("lowerarm_l", (1, 0, 0), -22.0)
        rot("lowerarm_r", (1, 0, 0), -22.0)
        rot("lowerarm_l", (0, 0, 1), -42.0)
        rot("lowerarm_r", (0, 0, 1), 42.0)

    elif pose_name == "palm_artifact_raise":
        # Right hand held out forward with open upturned palm beneath levitating Mother Box!
        rot("clavicle_l", (0, 1, 0), 8.0)
        rot("upperarm_l", (0, 1, 0), 68.0)
        rot("lowerarm_l", (1, 0, 0), 18.0)
        rot("clavicle_r", (0, 1, 0), -4.0)
        rot("upperarm_r", (0, 1, 0), -42.0)
        rot("upperarm_r", (0, 0, 1), 54.0)
        rot("lowerarm_r", (1, 0, 0), 48.0)
        rot("lowerarm_r", (0, 0, 1), 20.0)
        rot("hand_r", (1, 0, 0), -32.0)
        rot("hand_r", (0, 1, 0), -45.0)
        # Gentle heroic open fingers on right hand
        for finger in ("index", "middle", "ring", "pinky"):
            rot(f"{finger}_01_r", (0, 1, 0), -18.0)
            rot(f"{finger}_02_r", (0, 1, 0), -22.0)

    elif pose_name == "power_unleash":
        rot("clavicle_l", (0, 1, 0), 2.0)
        rot("clavicle_r", (0, 1, 0), -2.0)
        rot("upperarm_l", (0, 1, 0), 42.0)
        rot("upperarm_r", (0, 1, 0), -42.0)
        rot("upperarm_l", (0, 0, 1), -22.0)
        rot("upperarm_r", (0, 0, 1), 22.0)
        rot("lowerarm_l", (1, 0, 0), 28.0)
        rot("lowerarm_r", (1, 0, 0), 28.0)
        rot("spine_02", (1, 0, 0), -7.0 + breathe_deg)
        for side, sgn in [("l", 1.0), ("r", -1.0)]:
            for finger in ("index", "middle", "ring", "pinky"):
                for seg, ang in [("01", 62.0), ("02", 68.0), ("03", 50.0)]:
                    rot(f"{finger}_{seg}_{side}", (0, 1, 0), sgn * ang)

    elif pose_name == "ecu_glare":
        rot("upperarm_l", (0, 1, 0), 66.0)
        rot("upperarm_r", (0, 1, 0), -66.0)
        rot("spine_03", (1, 0, 0), 4.0)

    for b in pb:
        b.keyframe_insert("rotation_quaternion", frame=frame)
    bpy.context.view_layer.update()


def setup_dual_world(scene, hdri_path: str, mood: str = "apokolips", hdri_strength: float = 0.85):
    """
    Light-Path Separated Dual World (U2):
      - Non-camera rays use real CC0 2K EXR HDRI for metallic/roughness reflections.
      - Camera rays see clean custom apocalyptic volcanic sky or deep starfield cosmic nebula
        (ZERO stray HDRI buildings/trees in space!).
    """
    world = bpy.data.worlds.new(f"DualWorld_{mood}")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (650, 0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (180, 260)

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (440, 0)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    # Branch 1 (Reflections / Lighting): Real 2K EXR HDRI
    bg_hdri = nt.nodes.new("ShaderNodeBackground")
    bg_hdri.location = (180, -140)
    bg_hdri.inputs["Strength"].default_value = float(hdri_strength)
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.location = (-160, -140)
    env.image = _load_img(hdri_path, "Linear Rec.709")
    nt.links.new(env.outputs["Color"], bg_hdri.inputs["Color"])
    nt.links.new(bg_hdri.outputs["Background"], mix_sh.inputs[1])

    # Branch 2 (Camera Backdrop): Procedural Mythic Apokolips / Cosmic Starfield Nebula
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-740, 180)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-520, 240)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-520, 40)
    noise.inputs["Scale"].default_value = 3.8 if mood == "apokolips" else 5.5
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])

    # Vertical sky horizon + turbulent storm nebula
    m_add = nt.nodes.new("ShaderNodeMath")
    m_add.operation = "MULTIPLY_ADD"
    m_add.location = (-280, 180)
    m_add.inputs[1].default_value = 0.42
    nt.links.new(noise.outputs["Fac"], m_add.inputs[0])
    nt.links.new(sep.outputs["Z"], m_add.inputs[2])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-60, 180)
    cr = ramp.color_ramp
    if mood == "apokolips":
        # Fiery volcanic horizon (#4E130B) -> deep smoky indigo storm zenith (#060816)
        cr.elements[0].position = 0.10
        cr.elements[0].color = (0.34, 0.055, 0.015, 1.0)
        e_mid = cr.elements.new(0.42)
        e_mid.color = (0.095, 0.025, 0.045, 1.0)
        cr.elements[1].position = 0.82
        cr.elements[1].color = (0.014, 0.020, 0.055, 1.0)
    else:
        cr.elements[0].position = 0.12
        cr.elements[0].color = (0.012, 0.018, 0.065, 1.0)
        e_mid = cr.elements.new(0.55)
        e_mid.color = (0.045, 0.022, 0.11, 1.0)
        cr.elements[1].position = 0.90
        cr.elements[1].color = (0.008, 0.009, 0.028, 1.0)
    nt.links.new(m_add.outputs["Value"], ramp.inputs["Fac"])

    # Subtle pinpoint cosmic starfield overlay
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-520, -240)
    vor.inputs["Scale"].default_value = 140.0
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    star_ramp = nt.nodes.new("ShaderNodeValToRGB")
    star_ramp.location = (-260, -240)
    star_ramp.color_ramp.elements[0].position = 0.0
    star_ramp.color_ramp.elements[0].color = (0.85, 0.90, 1.0, 1.0)
    star_ramp.color_ramp.elements[1].position = 0.055
    star_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor.outputs["Distance"], star_ramp.inputs["Fac"])

    mix_sky = nt.nodes.new("ShaderNodeMix")
    mix_sky.data_type = "RGBA"
    mix_sky.blend_type = "ADD"
    mix_sky.location = (120, 140)
    mix_sky.inputs[0].default_value = 0.45
    nt.links.new(ramp.outputs["Color"], mix_sky.inputs[6])
    nt.links.new(star_ramp.outputs["Color"], mix_sky.inputs[7])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.location = (260, 140)
    bg_cam.inputs["Strength"].default_value = 1.05
    nt.links.new(mix_sky.outputs[2], bg_cam.inputs["Color"])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    return world


# ---------------------------------------------------------------------------
# v2 lookdev (2-reference match). Root causes fixed: AgX pushed red emissives to peach, bloom had no colour,
# threshold/exposure were tuned for an orange-lit set.
# ---------------------------------------------------------------------------
def apply_ref_look(scene, transform="AgX", looks=("AgX - Punchy", "Punchy", "AgX - High Contrast"), exposure=0.25,
                   bloom=(0.85, 0.85, 0.60, 1.45)):
    """Colour management + verified 5.2 compositor bloom. bloom=(threshold, strength, size, saturation).
    Returns a dict of what was ACTUALLY applied, so a silent fallback is visible in logs/checker."""
    vs = scene.view_settings
    vs.view_transform = transform
    for lk in looks:
        try:
            vs.look = lk
            break
        except TypeError:
            continue
    vs.exposure, vs.gamma = exposure, 1.0
    ng = setup_compositor_bloom(scene, threshold=bloom[0], strength=bloom[1], size=bloom[2], glare_type="Bloom", contrast_boost=0.0)
    gl = next(n for n in ng.nodes if n.bl_idname == "CompositorNodeGlare")
    gl.inputs["Saturation"].default_value = bloom[3]
    gl.inputs["Smoothness"].default_value = 0.25
    gl.inputs["Clamp"].default_value = True
    gl.inputs["Maximum"].default_value = 14.0
    return dict(transform=vs.view_transform, look=vs.look, exposure=vs.exposure, glare=gl.inputs["Type"].default_value, bloom=list(bloom))
