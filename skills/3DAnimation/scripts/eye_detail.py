"""Molten-coal micro detail (roughness + bump) for the Omega eyes. blender -b X.blend --python eye_detail.py  (saves in place)"""
import bpy


def apply(name="Mat_Darkseid_OmegaEyes"):
    m = bpy.data.materials[name]; nt = m.node_tree; L = nt.links
    if nt.nodes.get("EyeNoise"): return
    b = nt.nodes["Principled BSDF"]; co = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise"); n.name = "EyeNoise"; n.inputs["Scale"].default_value = 140; n.inputs["Detail"].default_value = 4
    r = nt.nodes.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value = .12; r.inputs["To Max"].default_value = .5
    u = nt.nodes.new("ShaderNodeBump"); u.inputs["Strength"].default_value = .35; u.inputs["Distance"].default_value = .002
    L.new(co.outputs["Object"], n.inputs["Vector"]); L.new(n.outputs[0], r.inputs["Value"]); L.new(r.outputs[0], b.inputs["Roughness"])
    L.new(n.outputs[0], u.inputs["Height"]); L.new(u.outputs[0], b.inputs["Normal"])


if __name__ == "__main__":
    apply(); bpy.ops.wm.save_mainfile(compress=True); print("EYE_OK", bpy.data.filepath)
