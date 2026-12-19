import bpy, json
from mathutils import Vector, Euler

PROJ = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/'
SRC = PROJ + 'tang_changan_free_explore_v10_55_temple_axis.blend'
DST = PROJ + 'tang_changan_free_explore_v10_56_precinct.blend'
WORK = 'F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'
GROUND_Z = 2.13
WALL_H = 3.6
WALL_T = 2.4
GATE_W = 12.0

bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene

AI_KEYS = ['DanfengAI', '大雁塔', '雁塔', '市楼', 'JL_东市', '酒楼', '荐福寺', '大兴善寺', '青龙寺',
           '西明寺', '含元殿', '太极宫', 'V9_', 'V10_', 'V7_', 'V6_', 'MAT_DY_', 'EXT_CC0', 'IL_', 'DM_']
KEEP_KEYS = ['坊墙', '地台', '路网', '地面', '巷', '树', '渠', '水']
is_ai = lambda n: any(k in n for k in AI_KEYS)
is_keep = lambda n: n.startswith('TH_') or any(k in n for k in KEEP_KEYS)

SITES = [
    ('S01', '大兴善寺', 1200.0, -2266.67, 620, 430, 0.0),
    ('S02', '大慈恩寺', 2000.0, -2266.67, 600, 450, 0.0),
    ('S03', '荐福寺',   1200.0, -1133.33, 620, 300, -80.0),
    ('S04', '青龙寺',   3600.0, -2266.67, 460, 310, 0.0),
    ('S05', '西明寺',  -2800.0,   566.67, 440, 300, 0.0),
]

def bounds(cx, cy, w, d, dy=0.0):
    y = cy + dy
    return (cx - w / 2, cx + w / 2, y - d / 2, y + d / 2)

def center_of(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (sum(p.x for p in bb) / 8, sum(p.y for p in bb) / 8)

# ---------- 1) 大慈恩寺：删掉我上一版多塞的 TH_ 构件（与 AI 配殿冲突） ----------
x0, x1, y0, y1 = bounds(2000.0, -2266.67, 600, 450)
removed_th = 0
for o in [o for o in bpy.data.objects if o.name.startswith('TH_')]:
    mx, my = center_of(o)
    if x0 <= mx <= x1 and y0 <= my <= y1:
        bpy.data.objects.remove(o, do_unlink=True)
        removed_th += 1
print('CIENSI_REMOVED_TH', removed_th, flush=True)

# ---------- 2) 清空各寺院用地内的民居 ----------
log = []
for code, name, cx, cy, w, d, dy in SITES:
    bx0, bx1, by0, by1 = bounds(cx, cy, w, d, dy)
    victims = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or is_ai(o.name) or is_keep(o.name):
            continue
        if len(o.data.polygons) > 60000:
            continue
        mx, my = center_of(o)
        if bx0 <= mx <= bx1 and by0 <= my <= by1:
            victims.append(o)
    for o in victims:
        bpy.data.objects.remove(o, do_unlink=True)
    print('CLEAR', code, name, len(victims), flush=True)
    log.append({'code': code, 'name': name, 'cleared': len(victims)})

# ---------- 3) 建院墙（南墙留门洞） ----------
mat = bpy.data.materials.get('EX_坊宅_夯土灰米')
coll = bpy.data.collections.get('TH_唐殿_寺院大殿原型')
if coll is None:
    coll = bpy.data.collections.new('TH_唐殿_寺院大殿原型')
    sc.collection.children.link(coll)

def add_box(name, xa, xb, ya, yb, za, zb):
    me = bpy.data.meshes.new(name)
    v = [(xa, ya, za), (xb, ya, za), (xb, yb, za), (xa, yb, za),
         (xa, ya, zb), (xb, ya, zb), (xb, yb, zb), (xa, yb, zb)]
    f = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f)
    me.validate()
    me.update()
    if mat:
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob

walls = 0
for code, name, cx, cy, w, d, dy in SITES:
    bx0, bx1, by0, by1 = bounds(cx, cy, w, d, dy)
    za, zb = GROUND_Z, GROUND_Z + WALL_H
    # 北
    add_box('TH_院墙_%s_N' % code, bx0, bx1, by1 - WALL_T, by1, za, zb); walls += 1
    # 东 / 西
    add_box('TH_院墙_%s_E' % code, bx1 - WALL_T, bx1, by0, by1, za, zb); walls += 1
    add_box('TH_院墙_%s_W' % code, bx0, bx0 + WALL_T, by0, by1, za, zb); walls += 1
    # 南墙留门洞
    gx0 = (bx0 + bx1) / 2 - GATE_W / 2
    gx1 = (bx0 + bx1) / 2 + GATE_W / 2
    add_box('TH_院墙_%s_S1' % code, bx0, gx0, by0, by0 + WALL_T, za, zb); walls += 1
    add_box('TH_院墙_%s_S2' % code, gx1, bx1, by0, by0 + WALL_T, za, zb); walls += 1
print('WALLS', walls, flush=True)

# ---------- 4) 校验 ----------
for code, name, cx, cy, w, d, dy in SITES:
    bx0, bx1, by0, by1 = bounds(cx, cy, w, d, dy)
    resid = 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or is_ai(o.name) or is_keep(o.name):
            continue
        if len(o.data.polygons) > 60000:
            continue
        mx, my = center_of(o)
        if bx0 <= mx <= bx1 and by0 <= my <= by1:
            resid += 1
    inside_ai = sum(1 for o in bpy.data.objects
                    if o.type == 'MESH' and is_ai(o.name)
                    and bx0 <= center_of(o)[0] <= bx1 and by0 <= center_of(o)[1] <= by1)
    inside_th = sum(1 for o in bpy.data.objects
                    if o.type == 'MESH' and o.name.startswith('TH_') and '_院墙_' not in o.name
                    and bx0 <= center_of(o)[0] <= bx1 and by0 <= center_of(o)[1] <= by1)
    print('VERIFY %s %-6s 残余民居 %d | AI资产 %d | TH构件 %d' % (code, name, resid, inside_ai, inside_th), flush=True)

json.dump(log, open(WORK + 'precinct_result.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
bpy.ops.wm.save_as_mainfile(filepath=DST, compress=False)
print('SAVED', DST, flush=True)
print('DONE', flush=True)
