import bpy, json
from mathutils import Vector

PROJ = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/'
SRC = PROJ + 'tang_changan_free_explore_v10_51_wallshadow.blend'
DST = PROJ + 'tang_changan_free_explore_v10_52_shadow.blend'
WORK = 'F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'

bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene

# 压掉填充光，让太阳成为唯一主光 -> 出来影子
FILL = ['V3_Detail_Fill', 'V3_Detail_Key', 'V3_Detail_Rim',
        'V4_Street_Fill', 'V4_Street_Key', 'V4_Street_Rim']
for o in bpy.data.objects:
    if o.type != 'LIGHT':
        continue
    if o.name in FILL:
        before = o.data.energy
        o.data.energy = before * 0.18
        print('DIM', o.name, round(before, 1), '->', round(o.data.energy, 1), flush=True)

# 太阳作为主光，稍微提一点，补偿被压掉的填充
for o in bpy.data.objects:
    if o.type == 'LIGHT' and o.name == '长安暖日光':
        o.data.energy = 7.0
        print('SUN 7.0', flush=True)

sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'

bpy.ops.wm.save_as_mainfile(filepath=DST, compress=False)
print('SAVED', DST, flush=True)

sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
cd = bpy.data.cameras.new('C52')
cd.clip_end = 20000
cd.clip_start = 0.1
co = bpy.data.objects.new('C52', cd)
sc.collection.objects.link(co)
sc.camera = co

VIEWS = [
    ('1_avenue', (6.0, -1400.0, 3.2), (6.0, 600.0, 7.0), 38),
    ('2_lane', (-1180.0, -1520.0, 2.6), (-1180.0, -1320.0, 4.0), 30),
    ('3_aerial', (-1400.0, -1720.0, 200.0), (-900.0, -1100.0, 4.0), 50),
]
for name, pos, look, lens in VIEWS:
    sc.render.resolution_x = 1200
    sc.render.resolution_y = 700
    cd.lens = lens
    co.location = Vector(pos)
    co.rotation_euler = (Vector(look) - Vector(pos)).normalized().to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = WORK + 'v52_' + name + '.png'
    bpy.ops.render.render(write_still=True)
    print('RENDER_OK', name, flush=True)

def stats(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = list(img.pixels)
    ch = img.channels
    luma = []
    sr = sg = sb = 0.0
    n = 0
    for y in range(35, 175):
        row = y * w
        for x in range(360, 840):
            i = (row + x) * ch
            r, g, b = px[i], px[i + 1], px[i + 2]
            sr += r; sg += g; sb += b
            luma.append(0.2126 * r + 0.7152 * g + 0.0722 * b)
            n += 1
    mr, mg, mb = sr / n, sg / n, sb / n
    ca = max(mr, mg, mb) - min(mr, mg, mb)
    luma.sort()
    q = lambda p: luma[min(len(luma) - 1, int(len(luma) * p))]
    ml = sum(luma) / len(luma)
    var = sum((v - ml) ** 2 for v in luma) / len(luma)
    bpy.data.images.remove(img)
    return {'mean': [round(mr, 4), round(mg, 4), round(mb, 4)], 'luma': round(ml, 4),
            'ca': round(ca, 4), 'cr': round(ca / max(mr, mg, mb), 4),
            'std': round(var ** 0.5, 4), 'p90_p10': round(q(0.90) - q(0.10), 4)}

res = {}
for name, _, _, _ in VIEWS:
    res[name] = stats(WORK + 'v52_' + name + '.png')
    print('STAT52', name, res[name], flush=True)
json.dump(res, open(WORK + 'v52_stats.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('DONE', flush=True)
