import bpy, json, os
from mathutils import Vector

PROJ = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/'
SRC = PROJ + 'tang_changan_free_explore_v10_49_daylight.blend'
DST = PROJ + 'tang_changan_free_explore_v10_50_contrast.blend'
WORK = 'F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'
os.makedirs(WORK, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene

# ---------- 1) 修两条被 W062_ 误拦的巷道（按全名精确匹配） ----------
MAP = {
    'V4_巷道夯土磨耗_游戏重建': 'G48_巷_磨耗',
    'V4_浅排水线暗土_游戏重建': 'G48_巷_排水',
    'V4_巷边沉积土_游戏重建': 'G48_巷_沉积',
    'V4_局部补石_游戏重建': 'G48_巷_补石',
    'EX_铺地_巷土': 'G48_巷土',
}
TARGETS = ['V4_W062_坊巷浅沟车辙与补石_视觉层', 'W062_可步行主巷与支巷']

fixed = 0
for nm in TARGETS:
    o = bpy.data.objects.get(nm)
    if o is None:
        print('TARGET_MISSING', nm, flush=True)
        continue
    before = [s.material.name if s.material else None for s in o.material_slots]
    for slot in o.material_slots:
        mm = slot.material
        if mm is not None and mm.name in MAP:
            tgt = bpy.data.materials.get(MAP[mm.name])
            if tgt is None:
                print('MAT_MISSING', MAP[mm.name], flush=True)
                continue
            slot.material = tgt
            fixed += 1
    after = [s.material.name if s.material else None for s in o.material_slots]
    print('FIXED', nm, '| before', before, '| after', after, flush=True)
print('FIXED_SLOTS', fixed, flush=True)

# ---------- 2) 提升对比度（保持地面中性，不加暖色） ----------
for o in bpy.data.objects:
    if o.type != 'LIGHT':
        continue
    if o.name == '长安暖日光':
        o.data.energy = 6.2
        o.data.color = (1.0, 1.0, 1.0)
        # 降低太阳高度角 -> 影子更长 -> 形体分离更强
        o.rotation_euler = (0.62, 0.0, 2.5)
        print('SUN', o.name, 'energy 6.2 ele 35.5deg', flush=True)
    elif o.name == 'V6_太极宫_冷色环境补光':
        o.data.energy = 60000.0
        print('COLD_FILL', o.name, '->', o.data.energy, flush=True)

if sc.world and sc.world.use_nodes:
    for n in sc.world.node_tree.nodes:
        if n.type == 'BACKGROUND':
            # 降环境光强度：更多遮蔽渐变 = 更强对比
            n.inputs[1].default_value = 1.15
            print('WORLD strength 1.15', flush=True)

sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'

# ---------- 3) 断言：改动前检查 ----------
AI_KEYS = ['DanfengAI', '大雁塔', '雁塔', '市楼', 'JL_东市', '酒楼', '荐福寺', '大兴善寺', '青龙寺',
           '西明寺', '含元殿', '太极宫', 'V9_', 'V10_', 'V7_', 'V6_', 'MAT_DY_', 'EXT_CC0', 'IL_', 'DM_']
def is_ai(n):
    return any(k in n for k in AI_KEYS)

bad = []
for o in bpy.data.objects:
    if o.type != 'MESH' or not is_ai(o.name):
        continue
    for s in o.material_slots:
        if s.material and s.material.name.startswith('G48_'):
            bad.append((o.name, s.material.name))
print('ASSERT1 ai_using_g48', len(bad), bad[:5], flush=True)

for mn in ['Material.001', 'Material.008']:
    mm = bpy.data.materials.get(mn)
    got = []
    if mm and mm.use_nodes:
        for n in mm.node_tree.nodes:
            if n.type == 'TEX_IMAGE':
                got.append(n.projection)
    print('ASSERT2 proj', mn, got, flush=True)

ms = bpy.data.materials.get('MINJU_STD_地面_亮')
print('ASSERT3 minju_users', ms.users if ms else None, flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST, compress=False)
print('SAVED', DST, flush=True)

# ---------- 4) 渲染四机位 ----------
sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
cd = bpy.data.cameras.new('C50')
cd.clip_end = 20000
cd.clip_start = 0.1
co = bpy.data.objects.new('C50', cd)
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
    sc.render.filepath = WORK + 'v50_' + name + '.png'
    bpy.ops.render.render(write_still=True)
    print('RENDER_OK', name, flush=True)

# ---------- 5) 统计与断言 ----------
def stats(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = list(img.pixels)
    ch = img.channels
    x0, x1, y0, y1 = 360, 840, 35, 175
    n = 0
    sr = sg = sb = 0.0
    luma = []
    clip_hi = clip_lo = 0
    for y in range(y0, y1):
        row = y * w
        for x in range(x0, x1):
            i = (row + x) * ch
            r, g, b = px[i], px[i + 1], px[i + 2]
            sr += r; sg += g; sb += b
            l = 0.2126 * r + 0.7152 * g + 0.0722 * b
            luma.append(l)
            if r >= 0.999 and g >= 0.999 and b >= 0.999:
                clip_hi += 1
            if r <= 0.002 and g <= 0.002 and b <= 0.002:
                clip_lo += 1
            n += 1
    mr, mg, mb = sr / n, sg / n, sb / n
    chroma_abs = (max(mr, mg, mb) - min(mr, mg, mb))
    chroma_rel = chroma_abs / max(mr, mg, mb) if max(mr, mg, mb) > 0 else 0
    luma.sort()
    def q(p):
        return luma[min(len(luma) - 1, int(len(luma) * p))]
    mean_l = sum(luma) / len(luma)
    var = sum((v - mean_l) ** 2 for v in luma) / len(luma)
    bpy.data.images.remove(img)
    return {
        'mean': [round(mr, 4), round(mg, 4), round(mb, 4)],
        'luma': round(mean_l, 4),
        'chroma_abs': round(chroma_abs, 4),
        'chroma_rel': round(chroma_rel, 4),
        'std': round(var ** 0.5, 4),
        'p10': round(q(0.10), 4), 'p50': round(q(0.50), 4), 'p90': round(q(0.90), 4),
        'p90_p10': round(q(0.90) - q(0.10), 4),
        'clip_hi_pct': round(100.0 * clip_hi / len(luma), 3),
        'clip_lo_pct': round(100.0 * clip_lo / len(luma), 3),
    }

res = {}
for name, _, _, _ in VIEWS:
    res[name] = stats(WORK + 'v50_' + name + '.png')
    print('STAT50', name, res[name], flush=True)

a = res['1_avenue']
print('ASSERT4 chroma_abs', a['chroma_abs'], '<0.15 ->', a['chroma_abs'] < 0.15, flush=True)
print('ASSERT4 chroma_rel', a['chroma_rel'], '<0.15 ->', a['chroma_rel'] < 0.15, flush=True)

json.dump(res, open(WORK + 'v50_stats.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('DONE', flush=True)
