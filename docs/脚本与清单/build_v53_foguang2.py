import bpy, json
from mathutils import Vector, Euler

CITY = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_52_shadow.blend'
DST = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_53_foguang.blend'
HALL = 'F:/WorkBuddy/2026-10-18-23-20-39/out/tang_hall.blend'
WORK = 'F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'
DECIMATE = 0.12
GROUND_Z = 2.13

# ---------- 1) 先打开城市 ----------
bpy.ops.wm.open_mainfile(filepath=CITY)
sc = bpy.context.scene
print('CITY_OBJS', len(bpy.data.objects), flush=True)

# ---------- 2) 再追加佛光寺资产 ----------
before = set(bpy.data.objects.keys())
with bpy.data.libraries.load(HALL, link=False) as (src, dst):
    want = [n for n in src.objects]
    dst.objects = want
added = [o for o in bpy.data.objects if o.name not in before and o is not None]
parts = [o for o in added if o.type == 'MESH' and not o.name.startswith('ground')]
print('APPENDED', len(added), 'PARTS', [(o.name, len(o.data.polygons)) for o in parts], flush=True)

# 记录原始变换，然后删除场景里的原件（保留 mesh 数据）
base = []
for o in parts:
    base.append({'name': o.name, 'mesh': o.data, 'loc': o.location.copy(),
                 'rot': tuple(o.rotation_euler), 'scale': tuple(o.scale),
                 'polys': len(o.data.polygons)})
for o in list(added):
    bpy.data.objects.remove(o, do_unlink=True)
print('CLEANED_ORIGINALS', flush=True)

# ---------- 3) 配殿减面副本 ----------
low_map = {}
for b in base:
    me = b['mesh'].copy()
    tmp = bpy.data.objects.new('_tmp_low', me)
    sc.collection.objects.link(tmp)
    mod = tmp.modifiers.new('dec', 'DECIMATE')
    mod.ratio = DECIMATE
    dg = bpy.context.evaluated_depsgraph_get()
    ev = tmp.evaluated_get(dg)
    nm = bpy.data.meshes.new_from_object(ev)
    nm.name = 'FH_low_' + b['mesh'].name
    low_map[b['name']] = nm
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.meshes.remove(me)
    print('DECIMATE', b['name'], b['polys'], '->', len(nm.polygons), flush=True)

# ---------- 4) 布局 ----------
coll = bpy.data.collections.new('FH_佛光寺_寺观殿宇')
sc.collection.children.link(coll)

def place(tag, x, y, rot_deg, scale, use_low):
    rad = rot_deg * 3.141592653589793 / 180.0
    for b in base:
        me = low_map[b['name']] if use_low else b['mesh']
        ob = bpy.data.objects.new('FH_%s_%s' % (tag, b['name'].replace('foguang_', '')), me)
        off = Vector(b['loc']) * scale
        off.rotate(Euler((0, 0, rad), 'XYZ'))
        ob.location = Vector((x, y, GROUND_Z)) + off
        ob.rotation_euler = Euler((0, 0, rad), 'XYZ')
        ob.scale = (scale, scale, scale)
        coll.objects.link(ob)

SITES = [
    ('大兴善寺', 1180, -2347),
    ('大雁塔', 1980, -2347),
    ('小雁塔', 1180, -1213),
    ('青龙寺', 3540, -2347),
    ('西明寺', -2900, 647),
]
HERO = '大兴善寺'
log = []
for name, x, y in SITES:
    is_hero = (name == HERO)
    s_main = 1.0 if is_hero else 0.92
    place('佛光寺_%s_主殿' % name, x, y, 0, s_main, False)
    log.append({'site': name, 'kind': '主殿', 'x': x, 'y': y, 'rot': 0, 'scale': s_main})
    for side, dx, rot in (('东配殿', 38, 90), ('西配殿', -38, -90)):
        place('佛光寺_%s_%s' % (name, side), x + dx, y + 4, rot, 0.52, True)
        log.append({'site': name, 'kind': side, 'x': x + dx, 'y': y + 4, 'rot': rot, 'scale': 0.52})

print('PLACED', len(log), flush=True)

# ---------- 5) 校验 ----------
fh = [o for o in coll.objects if o.type == 'MESH']
uniq = set(o.data.name for o in fh)
tot = sum(len(o.data.polygons) for o in fh)
print('ASSERT_fh_objects', len(fh), 'unique_meshes', len(uniq), flush=True)
print('ASSERT_rendered_faces', tot, flush=True)
print('ASSERT_scene_objects', len(bpy.data.objects), flush=True)

# 不能碰到 AI 对象
AI_KEYS = ['DanfengAI', '大雁塔', '雁塔', '市楼', 'JL_东市', '酒楼', '荐福寺', '大兴善寺', '青龙寺',
           '西明寺', '含元殿', '太极宫', 'V9_', 'V10_', 'V7_', 'V6_', 'MAT_DY_', 'EXT_CC0', 'IL_', 'DM_']
bad = [o.name for o in fh if any(k in o.name for k in AI_KEYS)]
print('ASSERT_fh_naming_conflict', len(bad), bad[:5], flush=True)

json.dump(log, open(WORK + 'foguang_placement.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
bpy.ops.wm.save_as_mainfile(filepath=DST, compress=False)
print('SAVED', DST, flush=True)
print('DONE', flush=True)
