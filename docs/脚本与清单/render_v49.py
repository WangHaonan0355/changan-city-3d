import bpy, os
from mathutils import Vector

TAG = 'v49'
BLEND = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_49_daylight.blend'
OUT = 'F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'

bpy.ops.wm.open_mainfile(filepath=BLEND)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'

# 用场景自带灯光，不新增（避免改变照明导致对比失真）
print('LIGHTS', [(o.name, o.data.energy, o.hide_render) for o in bpy.data.objects if o.type == 'LIGHT'][:10], flush=True)

cd = bpy.data.cameras.new('C48')
cd.clip_end = 20000
cd.clip_start = 0.1
co = bpy.data.objects.new('C48', cd)
sc.collection.objects.link(co)
sc.camera = co

VIEWS = [
    ('1_avenue', (6.0, -1400.0, 3.2), (6.0, 600.0, 7.0), 38),
    ('2_lane', (-1180.0, -1520.0, 2.6), (-1180.0, -1320.0, 4.0), 30),
    ('3_aerial', (-1400.0, -1720.0, 200.0), (-900.0, -1100.0, 4.0), 50),
    ('4_hanyuan', (3200.0, 4600.0, 60.0), (3200.0, 4835.0, 25.0), 55),
]

for name, pos, look, lens in VIEWS:
    sc.render.resolution_x = 1200
    sc.render.resolution_y = 700
    cd.lens = lens
    co.location = Vector(pos)
    co.rotation_euler = (Vector(look) - Vector(pos)).normalized().to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = OUT + TAG + '_' + name + '.png'
    bpy.ops.render.render(write_still=True)
    print('OK', name, flush=True)

# 地面区域统计（与基线同法：画面下部中间 30%-70% x 5%-25%）
print('--- stats ---', flush=True)
for f in ['1_avenue', '3_aerial', '2_lane']:
    p = OUT + TAG + '_' + f + '.png'
    img = bpy.data.images.load(p)
    w, h = img.size
    px = list(img.pixels)
    ch = img.channels
    x0, x1 = int(w * 0.3), int(w * 0.7)
    y0, y1 = int(h * 0.05), int(h * 0.25)
    r = g = b = 0.0
    n = 0
    dsum = 0.0
    for y in range(y0, y1):
        for x in range(x0, x1):
            i = (y * w + x) * ch
            pr, pg, pb = px[i], px[i + 1], px[i + 2]
            r += pr; g += pg; b += pb
            mx, mn = max(pr, pg, pb), min(pr, pg, pb)
            dsum += (mx - mn)
            n += 1
    print('STAT %s mean=(%.4f,%.4f,%.4f) chroma_spread=%.4f n=%d'
          % (f, r / n, g / n, b / n, dsum / n, n), flush=True)
    bpy.data.images.remove(img)
print('DONE', flush=True)
