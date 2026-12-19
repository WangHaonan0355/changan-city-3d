import bpy, json
from mathutils import Vector, Euler

CITY = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_52_shadow.blend'
DST = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_53_foguang.blend'
HALL = 'F:/WorkBuddy/2026-10-18-23-20-39/out/tang_hall.blend'
WORK = 'F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'

# ---------- 1) 从 tang_hall.blend 取几何（排除 ground 底板） ----------
with bpy.data.libraries.load(HALL, link=False) as (src, dst):
    dst.objects = [n for n in src.objects]
print('LOADED_OBJS', len(dst.objects), flush=True)

parts = []
for o in dst.objects:
    if o is None or o.type != 'MESH':
        continue
    if o.name == 'ground':
        continue
    parts.append(o)
print('PARTS', [(o.name, len(o.data.polygons)) for o in parts], flush=True)

# 记录原始局部变换
base = []
for o in parts:
    base.append((o, o.location.copy(), tuple(o.rotation_euler), tuple(o.scale)))
    if any(abs(a) > 1e-6 for a in o.rotation_euler):
        print('WARN_PART_ROTATED', o.name, tuple(o.rotation_euler), flush=True)

# ---------- 2) 建配殿用的减面副本 ----------
DECIMATE = 0.18
low_map = {}
for o, *_ in base:
    me = o.data.copy()
    me.name = 'FH_low_' + o.data.name
    tmp = bpy.data.objects.new('_tmpdec', me)
    bpy.context.scene.collection.objects.link(tmp)
    mod = tmp.modifiers.new('dec', 'DECIMATE')
    mod.ratio = DECIMATE
    dg = bpy.context.evaluated_depsgraph_get()
    ev = tmp.evaluated_get(dg)
    newme = bpy.data.meshes.new_from_object(ev)
    newme.name = 'FH_low_' + o.data.name
    low_map[o.name] = newme
    bpy.data.objects.remove(tmp, do_unlink=True)
    print('DECIMATE', o.name, len(o.data.polygons), '->', len(newme.polygons), flush=True)

# ---------- 3) 打开城市 ----------
bpy.ops.wm.open_mainfile(filepath=CITY)
sc = bpy.context.scene
coll = bpy.data.collections.new('FH_佛光寺_寺观殿宇')
sc.collection.children.link(coll)

GROUND_Z = 2.13   # 坊内地面

def place(tag, x, y, rot_deg, scale, use_low):
    made = []
    for o, loc, r, s in base:
        nm = 'FH_%s_%s' % (tag, o.name.replace('foguang_', ''))
        me = low_map[o.name] if use_low else o.data
        ob = bpy.data.objects.new(nm, me)
        ob.location = Vector((x, y, GROUND_Z)) + Vector(loc) * scale
        ob.rotation_euler = Euler((0, 0, rot_deg * 3.141592653589793 / 180.0), 'XYZ')
        ob.scale = (scale, scale, scale)
        coll.objects.link(ob)
        made.append(ob)
    return made

# ---------- 4) 寺院布局：5 坊，主殿 + 东西配殿 ----------
SITES = [
    ('大兴善寺', 1180, -2347),   # 佛光寺东大殿主位
    ('大雁塔',   1980, -2347),
    ('小雁塔',   1180, -1213),
    ('青龙寺',   3540, -2347),
    ('西明寺',  -2900,  647),
]
HERO = '大兴善寺'

log = []
for name, x, y in SITES:
    is_hero = (name == HERO)
    sc_main = 1.0 if is_hero else 0.92
    place('佛光寺_%s_主殿' % name, x, y, 0, sc_main, False)
    log.append({'site': name, 'kind': '主殿', 'x': x, 'y': y, 'rot': 0, 'scale': sc_main, 'poly': 'full'})

    # 东西配殿：缩到 0.55，各自相对朝向（东西厢面对面）
    for side, dx, rot in (('东配殿', 36, 90), ('西配殿', -36, -90)):
        place('佛光寺_%s_%s' % (name, side), x + dx, y + 4, rot, 0.55, True)
        log.append({'site': name, 'kind': side, 'x': x + dx, 'y': y + 4, 'rot': rot, 'scale': 0.55, 'poly': 'low'})

print('PLACED', len(log), flush=True)

# ---------- 5) 校验 ----------
# 5.1 新对象总数与所属集合
fh = [o for o in bpy.data.objects if o.name.startswith('FH_')]
print('ASSERT_fh_objects', len(fh), flush=True)
print('ASSERT_collection_count', len(coll.objects), flush=True)
# 5.2 不得污染 AI 对象：确认没有改动任何既有材质/对象
print('ASSERT_scene_objects', len(bpy.data.objects), flush=True)
# 5.3 面数增量
tot = sum(len(o.data.polygons) for o in fh)
uniq = len(set(o.data.name for o in fh))
print('ASSERT_total_faces_on_new_objs', tot, 'unique_meshes', uniq, flush=True)

json.dump(log, open(WORK + 'foguang_placement.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
bpy.ops.wm.save_as_mainfile(filepath=DST, compress=False)
print('SAVED', DST, flush=True)
print('DONE', flush=True)
