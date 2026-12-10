"""Sets step 2 (Video 5): PBR pass, environments-sets-assets style.
Swaps the procedural placeholder materials of sets.blend for Poly Haven (CC0) PBR sets, box-mapped in world metres
(41_env_lib.pbr_world), and keeps the story glow: hardened lava and the volcano slope get emissive cracks on top of
the PBR rock. Lava, embers, fog, flames, creatures and glowing eyes stay procedural. Credits -> assets/CREDITS.md.
Run on sets.blend (exec'd at the end of 10_v5_build_sets.py, or on its own).
"""
# BUILD_TAG = v5pbr-11-b
import bpy

S = r"D:\Nexe\Roblox Video 5\08_short\scripts" + "\\"
exec(open(S + "00_config.py", encoding="utf-8").read())
exec(open(S + "10_assets_lib.py", encoding="utf-8").read())
exec(open(S + "41_env_lib.py", encoding="utf-8").read())
RES = "1k"


def add_cracks(m, scale, width, es, mask=0.0):
    """Emissive lava cracks (Voronoi edges in world space) on top of a PBR material."""
    nt = m.node_tree; N, L = nt.nodes, nt.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    geo = N.new("ShaderNodeNewGeometry")
    v = N.new("ShaderNodeTexVoronoi"); v.feature = "DISTANCE_TO_EDGE"; v.inputs["Scale"].default_value = scale
    L.new(geo.outputs["Position"], v.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = width
    mr.inputs["To Min"].default_value = 1.0; mr.inputs["To Max"].default_value = 0.0
    L.new(v.outputs["Distance"], mr.inputs["Value"])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = es
    if mask:
        mn = N.new("ShaderNodeTexNoise"); mn.inputs["Scale"].default_value = mask; mn.inputs["Detail"].default_value = 2
        L.new(geo.outputs["Position"], mn.inputs["Vector"])
        mm = N.new("ShaderNodeMapRange"); mm.inputs["From Min"].default_value = 0.48; mm.inputs["From Max"].default_value = 0.62
        L.new(mn.outputs["Fac"], mm.inputs["Value"])
        mx = N.new("ShaderNodeMath"); mx.operation = "MULTIPLY"
        L.new(mr.outputs["Result"], mx.inputs[0]); L.new(mm.outputs["Result"], mx.inputs[1]); L.new(mx.outputs[0], mul.inputs[0])
    else:
        L.new(mr.outputs["Result"], mul.inputs[0])
    L.new(mul.outputs[0], b.inputs["Emission Strength"])
    b.inputs["Emission Color"].default_value = (1.0, 0.3, 0.02, 1)
    m["v5_cracks"] = True
    return m


# placeholder material -> PBR material (asset, metres per repeat, tint, normal strength, cracks)
PLAN = {
    "V5_Rock":         ("V5P_Rock", "dark_rock", 3.0, (0.75, 0.62, 0.55), 0.8, None),
    "V5_RockDark":     ("V5P_RockDark", "dark_rock_02", 3.0, (0.45, 0.38, 0.34), 0.8, None),
    "V5_StoneFace":    ("V5P_StoneFace", "cliff_side", 4.0, (0.85, 0.72, 0.6), 0.7, None),
    "V5_Ash":          ("V5P_Ash", "aerial_ground_rock", 8.0, (0.55, 0.5, 0.48), 0.6, None),
    "V5_VolcanoCrust": ("V5P_VolcanoRock", "dark_rock", 7.0, (0.95, 0.78, 0.66), 0.8, (0.18, 0.018, 3.0, 0.06)),
    "V5_Crust":        ("V5P_LavaCrust", "dark_rock_02", 2.5, (0.35, 0.3, 0.28), 0.9, (0.5, 0.025, 2.0, 0.15)),
    "V5_Grass":        ("V5P_Grass", "leafy_grass", 2.5, (0.8, 1.0, 0.75), 0.5, None),
    "V5_HouseWall":    ("V5P_Plaster", "painted_plaster_wall", 2.0, (1.0, 0.92, 0.8), 0.4, None),
    "V5_Roof":         ("V5P_RoofTiles", "clay_roof_tiles", 2.0, None, 0.7, None),
    "V5_FenceWood":    ("V5P_Planks", "brown_planks_05", 2.0, None, 0.6, None),
    "V5_Road":         ("V5P_Asphalt", "asphalt_02", 4.0, None, 0.5, None),
}


def apply_pbr():
    done, failed = [], []
    for old, (new, asset, size, tint, nor, cracks) in PLAN.items():
        om = bpy.data.materials.get(old)
        if om is None:
            continue
        try:
            nm = pbr_world(new, asset, size_m=size, tint=tint, nor=nor, res=RES)
        except Exception as e:  # offline or asset missing: keep the placeholder
            failed.append((old, asset, str(e)[:80])); continue
        if cracks:
            add_cracks(nm, *cracks)
        nm.diffuse_color = om.diffuse_color
        om.user_remap(nm)
        done.append((old, asset))
    return done, failed


if __name__ == "__main__":
    _done, _failed = apply_pbr()
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    result = {"done": _done, "failed": _failed}
