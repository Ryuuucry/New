"""npc_check.py - blender -b assets/npcs/npc_pack.blend --python scripts/npc_check.py : limits, presets, outfit swap, grounding, gaze and timeline rules"""
import bpy, sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import npc_factory as nf, rig_and_anim as rg
from mathutils import Vector as V
N = {o["npc"]: o for o in bpy.data.objects if o.type == "ARMATURE" and "npc" in o}; bad = []
for n, a in N.items():
    for b in nf.LIMITS:
        for s in ([""] if b in a.pose.bones else [".l", ".r"]):
            if not any(c.type == "LIMIT_ROTATION" and c.owner_space == "LOCAL" for c in a.pose.bones[b + s].constraints): bad.append(f"{n} {b}{s}: no limit")
    r = [m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value for o in a.children_recursive if o.type in ("MESH", "CURVE") for m in o.data.materials]
    if min(r) < .449 or max(r) > .601: bad.append(f"{n} roughness {min(r):.2f}-{max(r):.2f}")
    for p in nf.PRESETS:
        a.animation_data_clear(); nf.play(a, p, 1, at=20, end=64); worst = 0; low = 9; high = -9
        for f in range(1, 65, 3):
            bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
            for b, L in nf.LIMITS.items():
                for s in ([""] if b in a.pose.bones else [".l", ".r"]):
                    for x, (lo, hi) in zip(a.pose.bones[b + s].rotation_euler, L): worst = max(worst, math.degrees(x) - hi, lo - math.degrees(x))
            z = min((o.evaluated_get(dg).matrix_world @ V(c)).z for o in a.children if o.type == "MESH" and "_Leg" in o.name for c in o.evaluated_get(dg).bound_box); low = min(low, z); high = max(high, z)
        print("PRESET", n, p, f"past limit {worst:.1f} deg, feet {low * 1000:.0f}..{high * 1000:.0f} mm")
        if worst > .5: bad.append(f"{n} {p}: {worst:.1f} deg past a limit")
        if low < -.03 or high > .03: bad.append(f"{n} {p}: feet {low:.3f}..{high:.3f}")
    c0 = [tuple(m.node_tree.nodes["COL_top"].outputs[0].default_value) for o in a.children if o.type == "MESH" for m in o.data.materials if m.get("npc_slot") == "top"][0]; nf.outfit(a, top="#123456")
    c1 = [tuple(m.node_tree.nodes["COL_top"].outputs[0].default_value) for o in a.children if o.type == "MESH" for m in o.data.materials if m.get("npc_slot") == "top"][0]; bad += [f"{n}: outfit swap did nothing"] * (c0 == c1)
a = N["NPC_Mom"]; a.rotation_euler = (0, 0, 0); bpy.context.view_layer.update(); w = a.matrix_world; h = w @ a.data.bones["head"].tail_local; y, p = rg.gaze_angles(a, "head", h + V((1, -1, 1))); print("GAZE", round(y), round(p)); bad += ["gaze sign"] * (not (40 < y < 50 and p < -30))
T = json.load(open(os.path.join(nf.SKILL, "checkpoints/audio_final/timeline.json"))); L = T["lines"]; P = rg.plan_from_audio(T, [("s_" + l["id"], l["id"]) for l in L], [("b_" + l["id"], "s_" + l["id"], l["id"], None, dict(action="act", look="camera")) for l in L]); e = rg.check_plan(P); print("PLAN", len(P["shots"]), "shots", len(P["beats"]), "beats", e); bad += e
Q = json.loads(json.dumps(P)); Q["beats"][3]["start"] += 5; del Q["beats"][4]["look"]; e = rg.check_plan(Q); print("PLAN_BROKEN_ON_PURPOSE", e); bad += ["plan check misses errors"] * (len(e) < 2)
print("NPC_CHECK", "PASS" if not bad else f"FAIL {bad}")
