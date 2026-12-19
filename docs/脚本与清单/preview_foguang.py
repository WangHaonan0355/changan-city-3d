import bpy
from mathutils import Vector

SRC = 'F:/WorkBuddy/2026-10-18-23-20-39/out/tang_hall.blend'
OUT = 'F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'
bpy.ops.wm.open_mainfile(filepath=SRC)

# 排除 ground 底板，算本体尺寸
hall = [o for o in bpy.data.objects if o.type == 'MESH' and o.name != 'ground']
xs, ys, zs = [], [], []
for o in hall:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        xs.append(w.x); ys.append(w.y); zs.append(w.z)
print('HALL dims W(x)=%.2f D(y)=%.2f H(z)=%.2f' % (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)), flush=True)
print('HALL x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]' % (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)), flush=True)
for o in hall:
    print('HALL obj', o.name, 'polys', len(o.data.polygons), 'loc', [round(v, 2) for v in o.location], flush=True)

# 预览：正立面 + 3/4 视角
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x = 1100
sc.render.resolution_y = 800
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
try:
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
w = bpy.data.worlds.new('PW')
w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.66, 0.86, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 1.4
sc.world = w
import math
L = bpy.data.lights.new('PS', 'SUN')
L.energy = 4.0
L.color = (1, 1, 1)
lo = bpy.data.objects.new('PS', L)
lo.rotation_euler = (math.radians(50), 0, math.radians(40))
sc.collection.objects.link(lo)

cd = bpy.data.cameras.new('PC')
cd.clip_end = 5000
cd.lens = 35
co = bpy.data.objects.new('PC', cd)
sc.collection.objects.link(co)
sc.camera = co

cx = (min(xs) + max(xs)) / 2
cy = (min(ys) + max(ys)) / 2
cz = (min(zs) + max(zs)) / 2
span = max(max(xs) - min(xs), max(ys) - min(ys))

VIEWS = [
    ('front', (cx, cy - span * 1.5, cz + 6), (cx, cy, cz)),
    ('iso', (cx + span * 1.2, cy - span * 1.2, cz + span * 0.7), (cx, cy, cz)),
]
for nm, pos, look in VIEWS:
    co.location = Vector(pos)
    co.rotation_euler = (Vector(look) - Vector(pos)).normalized().to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = OUT + 'fh_' + nm + '.png'
    bpy.ops.render.render(write_still=True)
    print('RENDER_OK', nm, flush=True)
print('DONE', flush=True)
