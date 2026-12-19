import bpy, json
from mathutils import Vector

PROJ = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/'
SRC = PROJ + 'tang_changan_free_explore_v10_57b_temple_full.blend'
DST = PROJ + 'tang_changan_free_explore_v10_58_market.blend'
WORK = 'F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'
GZ = 2.13

bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene

# 史料实测尺寸（东市 924×1000，西市 927×1031），中心落在朱雀街东/西第四纵列
MARKETS = {
    'E': {'name': '东市', 'cx': 2800.0, 'cy': -850.0, 'w': 924.0, 'd': 1000.0},
    'W': {'name': '西市', 'cx': -2800.0, 'cy': -850.0, 'w': 927.0, 'd': 1031.0},
}
KEEP_WATER = ['渠', '漕', '清明', '永安', '龙首', '水']
OLD_E = (1600.0, 3200.0, -1417.0, -283.0)
OLD_W = (-3200.0, -1600.0, -1417.0, -283.0)

def ctr(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (sum(p.x for p in bb) / 8, sum(p.y for p in bb) / 8)

def inr(x, y, r):
    return r[0] <= x <= r[1] and r[2] <= y <= r[3]

# ---------- 1) 删除旧市场资产（保住水系/地面/路网） ----------
del_list = []
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    if any(k in o.name for k in KEEP_WATER):
        continue
    if any(k in o.name for k in ['地面', '地台', '路网', '坊墙']):
        continue
    mx, my = ctr(o)
    if inr(mx, my, OLD_E) or inr(mx, my, OLD_W):
        del_list.append(o)

names = [o.name for o in del_list]
print('DELETE_TOTAL', len(names), flush=True)
for kw in ['东市市楼', 'V9_东市', 'V9_西市', 'V3D_东市', 'V3D_西市', 'JL_东市', 'EXT-PH-TEATABLE', '东S-', '西S-']:
    print('DELETE_KIND', kw, sum(1 for n in names if kw in n), flush=True)
for o in del_list:
    bpy.data.objects.remove(o, do_unlink=True)

# ---------- 2) 建市墙（四面各二门 = 八门） ----------
coll = bpy.data.collections.new('MK_东西两市_市制结构')
sc.collection.children.link(coll)
M_WALL = bpy.data.materials.get('EX_坊宅_夯土灰米')
M_STONE = bpy.data.materials.get('MINJU_STD_石_亮')
M_ROOF = bpy.data.materials.get('MINJU_STD_瓦灰_亮')
M_COL = bpy.data.materials.get('MINJU_STD_朱_亮')

def box(name, xa, xb, ya, yb, za, zb, mat):
    if xb - xa <= 0.01 or yb - ya <= 0.01 or zb - za <= 0.01:
        return None
    me = bpy.data.meshes.new(name)
    v = [(xa, ya, za), (xb, ya, za), (xb, yb, za), (xa, yb, za),
         (xa, ya, zb), (xb, ya, zb), (xb, yb, zb), (xa, yb, zb)]
    f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    me.from_pydata(v, [], f)
    me.validate(); me.update()
    if mat:
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob

WALL_T = 4.0       # 史料：市墙墙基宽 4 米余
WALL_H = 3.6
STREET_W = 16.0    # 史料：井字街宽约 16m
GATE_W = 20.0

walls = 0
for code, m in MARKETS.items():
    cx, cy, w, d = m['cx'], m['cy'], m['w'], m['d']
    x0, x1 = cx - w / 2, cx + w / 2
    y0, y1 = cy - d / 2, cy + d / 2
    za, zb = GZ, GZ + WALL_H
    # 南北两面（沿 X 方向，各开二门）
    for side, yy in (('S', y0), ('N', y1 - WALL_T)):
        for i, frac in enumerate((1 / 3, 2 / 3)):
            g = cx - w / 2 + w * frac
            pass
        segs = []
        g1 = x0 + w / 3
        g2 = x0 + w * 2 / 3
        segs = [(x0, g1 - GATE_W / 2), (g1 + GATE_W / 2, g2 - GATE_W / 2), (g2 + GATE_W / 2, x1)]
        for i, (ax, bx) in enumerate(segs):
            box('MK_市墙_%s_%s%d' % (code, side, i), ax, bx, yy, yy + WALL_T, za, zb, M_WALL)
            walls += 1
    # 东西两面（沿 Y 方向，各开二门）
    for side, xx in (('W', x0), ('E', x1 - WALL_T)):
        g1 = y0 + d / 3
        g2 = y0 + d * 2 / 3
        segs = [(y0, g1 - GATE_W / 2), (g1 + GATE_W / 2, g2 - GATE_W / 2), (g2 + GATE_W / 2, y1)]
        for i, (ay, by) in enumerate(segs):
            box('MK_市墙_%s_%s%d' % (code, side, i), xx, xx + WALL_T, ay, by, za, zb, M_WALL)
            walls += 1
print('WALLS', walls, flush=True)

# ---------- 3) 井字四街（二南北 + 二东西，街宽 16m） ----------
sts = 0
for code, m in MARKETS.items():
    cx, cy, w, d = m['cx'], m['cy'], m['w'], m['d']
    x0, x1 = cx - w / 2 + WALL_T, cx + w / 2 - WALL_T
    y0, y1 = cy - d / 2 + WALL_T, cy + d / 2 - WALL_T
    # 史料：南北二街相距 309m，东西二街相距 327m
    for dx in (-309.0 / 2, 309.0 / 2):
        box('MK_井字_%s_NS%.0f' % (code, dx), cx + dx - STREET_W / 2, cx + dx + STREET_W / 2,
            y0, y1, GZ, GZ + 0.09, M_STONE)
        sts += 1
    for dy in (-327.0 / 2, 327.0 / 2):
        box('MK_井字_%s_EW%.0f' % (code, dy), x0, x1,
            cy + dy - STREET_W / 2, cy + dy + STREET_W / 2, GZ, GZ + 0.09, M_STONE)
        sts += 1
print('STREETS', sts, flush=True)

# ---------- 4) 市署 + 平准局（市中心，井字街交叉形成的中区） ----------
def small_hall(name, cx, cy, w, d):
    box(name + '_台', cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, GZ, GZ + 0.55, M_STONE)
    box(name + '_身', cx - w / 2 + 2, cx + w / 2 - 2, cy - d / 2 + 2, cy + d / 2 - 2,
        GZ + 0.55, GZ + 4.6, M_WALL)
    box(name + '_顶', cx - w / 2 - 1.6, cx + w / 2 + 1.6, cy - d / 2 - 1.6, cy + d / 2 + 1.6,
        GZ + 4.6, GZ + 5.6, M_ROOF)
    # 四角柱
    for sx in (-1, 1):
        for sy in (-1, 1):
            box('%s_柱%d%d' % (name, sx, sy),
                cx + sx * (w / 2 - 1) - 0.3, cx + sx * (w / 2 - 1) + 0.3,
                cy + sy * (d / 2 - 1) - 0.3, cy + sy * (d / 2 - 1) + 0.3,
                GZ + 0.55, GZ + 4.6, M_COL)

for code, m in MARKETS.items():
    cx, cy = m['cx'], m['cy']
    small_hall('MK_市署_%s' % code, cx - 46, cy + 6, 44, 30)
    small_hall('MK_平准局_%s' % code, cx + 46, cy + 6, 30, 24)
print('OFFICES 2x2', flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST, compress=False)
print('SAVED', DST, flush=True)

# ---------- 5) 校验 ----------
for code, m in MARKETS.items():
    cx, cy, w, d = m['cx'], m['cy'], m['w'], m['d']
    x0, x1 = cx - w / 2, cx + w / 2
    y0, y1 = cy - d / 2, cy + d / 2
    mk = [o for o in bpy.data.objects if o.name.startswith('MK_')]
    inside = [o.name for o in mk if x0 <= ctr(o)[0] <= x1 and y0 <= ctr(o)[1] <= y1]
    print('VERIFY %s 面积 %.3f km2 | MK对象 %d | 保留水系 %d'
          % (m['name'], w * d / 1e6, len(inside),
             sum(1 for o in bpy.data.objects if any(k in o.name for k in KEEP_WATER)
                 and x0 <= ctr(o)[0] <= x1 and y0 <= ctr(o)[1] <= y1)), flush=True)

json.dump({'deleted': len(names), 'walls': walls, 'streets': sts,
           'markets': {k: {kk: vv for kk, vv in v.items()} for k, v in MARKETS.items()}},
          open(WORK + 'market_rebuild.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('DONE', flush=True)
