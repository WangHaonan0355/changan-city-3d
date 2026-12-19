import bpy, json, collections
from mathutils import Vector

SRC = 'F:/WorkBuddy/2026-10-18-23-20-39/out/tang_hall.blend'
bpy.ops.wm.open_mainfile(filepath=SRC)

meshes = [o for o in bpy.data.objects if o.type == 'MESH']
print('FH objects', len(bpy.data.objects), 'meshes', len(meshes), flush=True)
print('FH materials', len(bpy.data.materials), flush=True)

# 世界包围盒
xs, ys, zs = [], [], []
tot_poly = 0
for o in meshes:
    tot_poly += len(o.data.polygons)
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        xs.append(w.x); ys.append(w.y); zs.append(w.z)
print('FH bounds x [%.2f, %.2f] y [%.2f, %.2f] z [%.2f, %.2f]' % (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)), flush=True)
print('FH dims  W(x)=%.2f  D(y)=%.2f  H(z)=%.2f' % (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)), flush=True)
print('FH total_polygons', tot_poly, flush=True)

# 对象命名与集合
prefix = collections.Counter()
for o in meshes:
    p = o.name.split('_')[0]
    prefix[p] += 1
print('FH name_prefixes', prefix.most_common(15), flush=True)
print('FH collections', [c.name for c in bpy.data.collections][:20], flush=True)

# 材质
mats = collections.Counter()
for o in meshes:
    for s in o.material_slots:
        if s.material:
            mats[s.material.name] += 1
print('FH mat_usage', mats.most_common(20), flush=True)

# UV 覆盖
no_uv = [o.name for o in meshes if len(o.data.uv_layers) == 0]
print('FH mesh_without_uv', len(no_uv), no_uv[:8], flush=True)

# 材质是否用贴图
tex_mats = []
for m in bpy.data.materials:
    if m.use_nodes:
        imgs = [n.image.name for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
        if imgs:
            tex_mats.append((m.name, imgs))
print('FH textured_materials', len(tex_mats), flush=True)
for n, i in tex_mats[:10]:
    print('FH  tex', n, i[:3], flush=True)

# 抽样对象名
print('FH sample_objects', [o.name for o in meshes[:12]], flush=True)

json.dump({'objects': len(bpy.data.objects), 'meshes': len(meshes), 'polys': tot_poly,
           'bounds': [min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)],
           'dims': [max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)],
           'materials': mats.most_common(30),
           'textured': [(n, i) for n, i in tex_mats]},
          open('F:/WorkBuddy/2026-10-25-14-44-10/agent_room/foguang_probe.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
print('FH DONE', flush=True)
