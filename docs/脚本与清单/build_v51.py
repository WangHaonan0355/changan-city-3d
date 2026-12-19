import bpy, json
from mathutils import Vector

PROJ = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/'
SRC = PROJ + 'tang_changan_free_explore_v10_50_contrast.blend'
DST = PROJ + 'tang_changan_free_explore_v10_51_wallshadow.blend'
WORK = 'F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'

bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene

# ---------- 1) 坊墙背面陶褐 -> 白壁 ----------
PLASTER = bpy.data.materials.get('EX_坊宅_夯土灰米')   # 抹灰白壁（自带勒脚/檐影/水渍层）
TAO = 'MINJU_STD_陶褐_亮'
walls = [o for o in bpy.data.objects if o.type == 'MESH' and '坊墙' in o.name]
changed = 0
for o in walls:
    for slot in o.material_slots:
        if slot.material and slot.material.name == TAO:
            slot.material = PLASTER
            changed += 1
print('WALL_REPLACED', changed, 'of', len(walls), flush=True)

# ---------- 2) 开启光线追踪 / 高质量阴影，找回明暗层次 ----------
ee = sc.eevee
ee.use_shadows = True
try:
    ee.use_raytracing = True
    print('EEVEE raytracing ON', flush=True)
except Exception as e:
    print('EEVEE raytracing fail', e, flush=True)
try:
    ee.shadow_ray_count = 2
    ee.shadow_step_count = 8
    print('EEVEE shadow quality 2/8', flush=True)
except Exception as e:
    print('EEVEE shadow quality fail', e, flush=True)
# 环境光遮蔽（4.2+ 若暴露 use_gtao 则开）
for attr in ['use_gtao', 'use_fast_gi']:
    if hasattr(ee, attr):
        try:
            setattr(ee, attr, True)
            print('EEVEE', attr, 'ON', flush=True)
        except Exception as e:
            print('EEVEE', attr, 'fail', e, flush=True)

# 光照：略降太阳强度，配合 AO 得到更扎实的明暗
for o in bpy.data.objects:
    if o.type == 'LIGHT' and o.name == '长安暖日光':
        o.data.energy = 5.4
        print('SUN energy 5.4', flush=True)
if sc.world and sc.world.use_nodes:
    for n in sc.world.node_tree.nodes:
        if n.type == 'BACKGROUND':
            n.inputs[1].default_value = 1.05
            print('WORLD 1.05', flush=True)

sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'

# ---------- 3) 断言 ----------
AI_KEYS = ['DanfengAI', '大雁塔', '雁塔', '市楼', 'JL_东市', '酒楼', '荐福寺', '大兴善寺', '青龙寺',
           '西明寺', '含元殿', '太极宫', 'V9_', 'V10_', 'V7_', 'V6_', 'MAT_DY_', 'EXT_CC0', 'IL_', 'DM_']
is_ai = lambda n: any(k in n for k in AI_KEYS)
bad = [(o.name, s.material.name) for o in bpy.data.objects
       if o.type == 'MESH' and is_ai(o.name)
       for s in o.material_slots if s.material and s.material.name.startswith('G48_')]
print('ASSERT1 ai_using_g48', len(bad), flush=True)
for mn in ['Material.001', 'Material.008']:
    mm = bpy.data.materials.get(mn)
    got = [n.projection for n in mm.node_tree.nodes if n.type == 'TEX_IMAGE'] if mm and mm.use_nodes else []
    print('ASSERT2 proj', mn, got, flush=True)
ms = bpy.data.materials.get('MINJU_STD_地面_亮')
print('ASSERT3 minju_users', ms.users if ms else None, flush=True)
mt = bpy.data.materials.get(TAO)
print('ASSERT5 tao_users', mt.users if mt else None, flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST, compress=False)
print('SAVED', DST, flush=True)

# ---------- 4) 渲染 ----------
sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
cd = bpy.data.cameras.new('C51')
cd.clip_end = 20000
cd.clip_start = 0.1
co = bpy.data.objects.new('C51', cd)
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
    sc.render.filepath = WORK + 'v51_' + name + '.png'
    bpy.ops.render.render(write_still=True)
    print('RENDER_OK', name, flush=True)

# ---------- 5) 统计 ----------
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
    res[name] = stats(WORK + 'v51_' + name + '.png')
    print('STAT51', name, res[name], flush=True)
json.dump(res, open(WORK + 'v51_stats.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('DONE', flush=True)
