"""Molten Omega core: dark crust with bright veins + hot rim instead of one flat emission value."""
import bpy


def apply(name="Mat_OmegaCore"):
    m = bpy.data.materials[name]; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N("ShaderNodeOutputMaterial"); em = N("ShaderNodeEmission"); co = N("ShaderNodeTexCoord"); ns = N("ShaderNodeTexNoise"); v = N("ShaderNodeTexVoronoi"); v.feature = "DISTANCE_TO_EDGE"
    ns.inputs["Scale"].default_value = 26; ns.inputs["Detail"].default_value = 5; v.inputs["Scale"].default_value = 30
    w = N("ShaderNodeMix"); w.data_type = "VECTOR"; w.inputs[0].default_value = .035; L(co.outputs["Object"], w.inputs[4]); L(ns.outputs["Color"], w.inputs[5]); L(co.outputs["Object"], ns.inputs["Vector"]); L(w.outputs[1], v.inputs["Vector"])
    r = N("ShaderNodeMapRange"); r.inputs["From Min"].default_value = 0; r.inputs["From Max"].default_value = .16; r.inputs["To Min"].default_value = 1; r.inputs["To Max"].default_value = 0; L(v.outputs["Distance"], r.inputs["Value"])
    f = N("ShaderNodeLayerWeight"); f.inputs[0].default_value = .45; a = N("ShaderNodeMath"); a.operation = "MULTIPLY_ADD"; a.inputs[1].default_value = .55; L(f.outputs["Facing"], a.inputs[0]); L(r.outputs[0], a.inputs[2])
    c = N("ShaderNodeValToRGB"); e = c.color_ramp.elements; e[0].position = 0; e[0].color = (.10, .0015, .001, 1); e[1].position = 1; e[1].color = (1, .22, .03, 1); k = c.color_ramp.elements.new(.45); k.color = (.75, .012, .004, 1)
    L(a.outputs[0], c.inputs[0]); L(c.outputs[0], em.inputs["Color"]); em.inputs["Strength"].default_value = 5.5; L(em.outputs[0], out.inputs[0])
