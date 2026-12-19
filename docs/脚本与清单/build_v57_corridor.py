import bpy, random, math
from mathutils import Vector

PROJ = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/'
SRC = PROJ + 'tang_changan_free_explore_v10_56_precinct.blend'
DST = PROJ + 'tang_changan_free_explore_v10_57_temple_full.blend'
WORK = 'F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'

GZ = 2.13
WALL_T = 2.4
GATE_W = 12.0

bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene

SITES = {
    'S01': ('大兴善寺', 1200.0, -2266.67, 620, 430, 0.0, 95),
    'S03': ('荐福寺', 1200.0, -1133.33, 620, 300, -80.0, 70),
    'S04': ('青龙寺', 3600.0, -2266.67, 460, 310, 0.0, 60),
    'S05': ('西明寺', -2800.0, 566.67, 440, 300, 0.0, 60),
}

M_COL = bpy.data.materials.get('MINJU_STD_朱_亮')
M_ROOF = bpy.data.materials.get('MINJU_STD_瓦灰_亮')
M_STONE = bpy.data.materials.get('MINJU_STD_石_亮')
TREE_MESH = bpy.data.meshes.get('EX_共享树木低模_Mesh')
print('MATS', bool(M_COL), bool(M_ROOF), bool(M_STONE), 'TREE', TREE_MESH is not None, flush=True)

coll = bpy.data.collections.get('TH_唐殿_寺院大殿原型')
if coll is None:
    coll = bpy.data.collections.new('TH_唐殿_寺院大殿原型')
    sc.collection.children.link(coll)

_uid = [0]
def add_box(name, xa, xb, ya, yb, za, zb, mat):
    if xb - xa <= 0 or yb - ya <= 0 or zb - za <= 0:
        return None
    _uid[0] += 1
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

# ---------- 1) 主殿后移，与塔拉开 ----------
for code, (nm, cx, cy, w, d, dy, hall_off) in SITES.items():
    deck = bpy.data.objects.get('TH_%s_MAIN_deck' % code)
    if deck is None:
        print('NO_DECK', code, flush=True)
        continue
    y0 = cy + dy - d / 2
    target = y0 + hall_off
    delta = target - deck.location.y
    for o in bpy.data.objects:
        if o.name.startswith('TH_%s_' % code) and '_院墙_' not in o.name:
            o.location.y += delta
    print('MOVE', code, nm, 'hall_y -> %.1f (delta %.1f)' % (target, delta), flush=True)

# ---------- 2) 廊庑 + 轴线铺地 + 乔木 ----------
CORR_D = 6.0      # 廊庑进深
PLAT_H = 0.6
COL_H = 4.0
ROOF_T = 0.5
INSET = 3.0       # 距墙内表面

total_boxes = 0
total_trees = 0
for code, (nm, cx, cy, w, d, dy, hall_off) in SITES.items():
    x0, x1 = cx - w / 2, cx + w / 2
    y0, y1 = cy + dy - d / 2, cy + dy + d / 2
    ix0, ix1 = x0 + WALL_T + INSET, x1 - WALL_T - INSET
    iy0, iy1 = y0 + WALL_T + INSET, y1 - WALL_T - INSET
    z_plat = GZ + PLAT_H
    z_col = z_plat + COL_H
    z_roof = z_col + ROOF_T

    # 北、东、西三面廊庑
    segs = [
        ('N', ix0, ix1, iy1 - CORR_D, iy1),
        ('E', ix1 - CORR_D, ix1, iy0, iy1),
        ('W', ix0, ix0 + CORR_D, iy0, iy1),
    ]
    # 南面（门洞两侧）
    gx0 = cx - GATE_W / 2 - 3
    gx1 = cx + GATE_W / 2 + 3
    segs.append(('S1', ix0, gx0, iy0, iy0 + CORR_D))
    segs.append(('S2', gx1, ix1, iy0, iy0 + CORR_D))

    for tag, ax0, ax1, ay0, ay1 in segs:
        if ax1 - ax0 <= 0.5 or ay1 - ay0 <= 0.5:
            continue
        add_box('TH_廊_%s_%s_台' % (code, tag), ax0, ax1, ay0, ay1, GZ, z_plat, M_STONE)
        add_box('TH_廊_%s_%s_顶' % (code, tag), ax0 - 0.6, ax1 + 0.6, ay0 - 0.6, ay1 + 0.6,
                z_col, z_roof, M_ROOF)
        total_boxes += 2
        # 柱列：沿长边每 6m 一根
        if ax1 - ax0 >= ay1 - ay0:
            n = max(1, int((ax1 - ax0) / 6.0))
            for i in range(n + 1):
                px = ax0 + (ax1 - ax0) * i / n
                add_box('TH_柱_%s_%s_%d' % (code, tag, i),
                        px - 0.23, px + 0.23, (ay0 + 0.5) - 0.23, (ay0 + 0.5) + 0.23,
                        z_plat, z_col, M_COL)
                total_boxes += 1
        else:
            n = max(1, int((ay1 - ay0) / 6.0))
            for i in range(n + 1):
                py = ay0 + (ay1 - ay0) * i / n
                add_box('TH_柱_%s_%s_%d' % (code, tag, i),
                        (ax0 + 0.5) - 0.23, (ax0 + 0.5) + 0.23, py - 0.23, py + 0.23,
                        z_plat, z_col, M_COL)
                total_boxes += 1

    # 轴线铺地：南门 -> 主殿
    deck = bpy.data.objects.get('TH_%s_MAIN_deck' % code)
    hall_y = deck.location.y if deck else (y0 + hall_off)
    add_box('TH_轴线_%s' % code, cx - 5.0, cx + 5.0, iy0, hall_y - 18.0,
            GZ, GZ + 0.07, M_STONE)
    total_boxes += 1

    # 乔木：沿廊庑内侧两列散植，避开门轴与殿宇
    if TREE_MESH:
        rng = random.Random(4200 + int(cx))
        placed = 0
        for yy in [iy0 + 16 + i * 26 for i in range(int((iy1 - iy0 - 20) / 26) + 1)]:
            for sx in (-1, 1):
                tx = cx + sx * (w * 0.30)
                if yy > hall_y - 26 and yy < hall_y + 26:
                    continue
                ob = bpy.data.objects.new('TH_树_%s_%d' % (code, placed), TREE_MESH)
                ob.location = (tx + rng.uniform(-6, 6), yy + rng.uniform(-5, 5), GZ)
                s = rng.uniform(0.85, 1.15)
                ob.scale = (s, s, s * rng.uniform(0.9, 1.2))
                ob.rotation_euler = (0, 0, rng.uniform(0, 6.28))
                coll.objects.link(ob)
                placed += 1
        total_trees += placed
        print('TREES', code, placed, flush=True)

print('BOXES', total_boxes, 'TREES', total_trees, flush=True)

# ---------- 3) 校验 ----------
for code, (nm, cx, cy, w, d, dy, hall_off) in SITES.items():
    deck = bpy.data.objects.get('TH_%s_MAIN_deck' % code)
    pg = None
    for o in bpy.data.objects:
        if o.type == 'MESH' and ('雁塔' in o.name or '寺_塔' in o.name or o.name.endswith('_塔')):
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            mx = sum(p.x for p in bb) / 8; my = sum(p.y for p in bb) / 8
            if abs(mx - cx) < 40 and abs(my - (cy + dy)) < 60:
                pg = my
                break
    gap = (pg - deck.location.y) if (pg and deck) else None
    print('VERIFY %s %-6s hall_y=%.1f pagoda_y=%s 间距=%s' %
          (code, nm, deck.location.y if deck else 0,
           ('%.1f' % pg) if pg else 'n/a', ('%.1f' % gap) if gap else 'n/a'), flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST, compress=False)
print('SAVED', DST, flush=True)
print('DONE', flush=True)
