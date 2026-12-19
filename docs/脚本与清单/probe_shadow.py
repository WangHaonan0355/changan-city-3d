import bpy, collections
bpy.ops.wm.open_mainfile(filepath='F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_50_contrast.blend')
sc=bpy.context.scene; ee=sc.eevee
for attr in ['use_shadows','use_raytracing','use_gtao','use_volumetric_lights','shadow_ray_count','shadow_step_count','taa_render_samples']:
    print('SH', attr, getattr(ee, attr, 'N/A'), flush=True)
for o in bpy.data.objects:
    if o.type=='LIGHT':
        d=o.data
        print('SH light', o.name, '| shadow', getattr(d,'use_shadow','N/A'), '| energy', d.energy, flush=True)
print('SH scene_samples', sc.eevee.taa_render_samples, flush=True)
# 坊墙材质
walls=[o for o in bpy.data.objects if o.type=='MESH' and '坊墙' in o.name]
print('SH wall_count', len(walls), flush=True)
cnt=collections.Counter()
for o in walls:
    for s in o.material_slots:
        if s.material: cnt[s.material.name]+=1
print('SH wall_mats', cnt.most_common(8), flush=True)
m=bpy.data.materials.get('MINJU_STD_陶褐_亮')
if m and m.use_nodes:
    b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if b: print('SH taobase', [round(v,3) for v in b.inputs['Base Color'].default_value], 'linked', b.inputs['Base Color'].is_linked, flush=True)
    tex=[n.image.name for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
    print('SH taotex', tex, flush=True)
# 陶褐_亮 被多少对象用
mo=bpy.data.materials.get('MINJU_STD_陶褐_亮')
if mo:
    users=[o for o in bpy.data.objects if o.type=='MESH' and any(s.material==mo for s in o.material_slots)]
    print('SH tao_users_objs', len(users), 'datablock_users', mo.users, flush=True)
    print('SH tao_sample', [o.name for o in users[:6]], flush=True)
