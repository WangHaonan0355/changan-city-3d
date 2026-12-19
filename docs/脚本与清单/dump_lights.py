import bpy
bpy.ops.wm.open_mainfile(filepath='F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_48_gray.blend')
sc = bpy.context.scene
print('LIT world', flush=True)
if sc.world and sc.world.use_nodes:
    for n in sc.world.node_tree.nodes:
        if n.type == 'BACKGROUND':
            print('LIT world_bg color', [round(v,3) for v in n.inputs[0].default_value], 'strength', round(n.inputs[1].default_value,3), flush=True)
        if n.type == 'TEX_SKY':
            print('LIT sky_tex', n.sky_type, getattr(n,'sun_elevation',None), getattr(n,'sun_rotation',None), flush=True)
for o in bpy.data.objects:
    if o.type != 'LIGHT':
        continue
    d = o.data
    c = list(d.color)
    warm = c[0] - c[2]
    print('LIT', o.name, '| type', d.type, '| energy', d.energy, '| color', [round(v,3) for v in c], '| warm', round(warm,3), '| hide', o.hide_render, flush=True)
