import bpy, json
from mathutils import Vector

PROJ = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/'
SRC = PROJ + 'tang_changan_free_explore_v10_58_market.blend'
DST = PROJ + 'tang_changan_free_explore_v10_59_market_shops.blend'
GZ = 2.13

bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene

MARKETS = {
    'E': {'name': '东市', 'cx': 2800.0, 'cy': -850.0, 'w': 924.0, 'd': 1000.0},
    'W': {'name': '西市', 'cx': -2800.0, 'cy': -850.0, 'w': 927.0, 'd': 1031.0},
}
WALL_T, STREET_W, GATE_W = 4.0, 16.0, 20.0
SHOP_W, SHOP_D, SHOP_H = 7.0, 3.5, 3.2     # 史料：面阔 4-10m，进深 3m 余

M_WALL = bpy.data.materials.get('EX_坊宅_夯土灰米')
M_ROOF = bpy.data.materials.get('MINJU_STD_瓦灰_亮')
M_ROOF2 = bpy.data.materials.get('MINJU_STD_瓦灰_暗')
M_WOOD = bpy.data.materials.get('MINJU_STD_木_亮')

coll = bpy.data.collections.new('MK_市肆_临街店铺')
sc.collection.children.link(coll)

# 合并网格构建器：每个 (市, 街, 侧) 一个对象
class MB:
    def __init__(self):
        self.v = []
        self.f = []
        self.mi = []
        self.mats = []

    def mat_idx(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def box(self, xa, xb, ya, yb, za, zb, mat):
        b = len(self.v)
        self.v += [(xa, ya, za), (xb, ya, za), (xb, yb, za), (xa, yb, za),
                   (xa, ya, zb), (xb, ya, zb), (xb, yb, zb), (xa, yb, zb)]
        self.f += [(b, b + 1, b + 2, b + 3), (b + 4, b + 7, b + 6, b + 5),
                   (b, b + 4, b + 5, b + 1), (b + 1, b + 5, b + 6, b + 2),
                   (b + 2, b + 6, b + 7, b + 3), (b + 3, b + 7, b + 4, b)]
        idx = self.mat_idx(mat)
        self.mi += [idx] * 6

    def build(self, name):
        if not self.v:
            return None
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        me.validate()
        for m in self.mats:
            me.materials.append(m)
        me.update()
        me.polygons.foreach_set('material_index', self.mi)
        me.update()
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        return ob

# 店铺带：沿街一侧铺满，留出门洞与市署位置
def shop_row(mb, x0, x1, y0, y1, horizontal, skip_ranges):
    if horizontal:
        length = x1 - x0
        n = int(length // SHOP_W)
        for i in range(n):
            ax = x0 + i * SHOP_W
            bx = ax + SHOP_W - 0.15
            mid = (ax + bx) / 2
            if any(s0 <= mid <= s1 for s0, s1 in skip_ranges):
                continue
            # 店面朝街：y0 侧为临街面
            mb.box(ax, bx, y0, y1, GZ, GZ + SHOP_H, M_WOOD)
            # 坡顶
            mb.box(ax - 0.35, bx + 0.35, y0 - 0.35, y1 + 0.35, GZ + SHOP_H, GZ + SHOP_H + 0.5, M_ROOF)
            mb.box(ax - 0.15, bx + 0.15, y0 - 0.15, y1 + 0.15, GZ + SHOP_H + 0.5, GZ + SHOP_H + 0.9, M_ROOF2)
    else:
        length = y1 - y0
        n = int(length // SHOP_W)
        for i in range(n):
            ay = y0 + i * SHOP_W
            by = ay + SHOP_W - 0.15
            mid = (ay + by) / 2
            if any(s0 <= mid <= s1 for s0, s1 in skip_ranges):
                continue
            mb.box(x0, x1, ay, by, GZ, GZ + SHOP_H, M_WOOD)
            mb.box(x0 - 0.35, x1 + 0.35, ay - 0.35, by + 0.35, GZ + SHOP_H, GZ + SHOP_H + 0.5, M_ROOF)
            mb.box(x0 - 0.15, x1 + 0.15, ay - 0.15, by + 0.15, GZ + SHOP_H + 0.5, GZ + SHOP_H + 0.9, M_ROOF2)

total_shops = 0
for code, m in MARKETS.items():
    cx, cy, w, d = m['cx'], m['cy'], m['w'], m['d']
    ix0, ix1 = cx - w / 2 + WALL_T, cx + w / 2 - WALL_T
    iy0, iy1 = cy - d / 2 + WALL_T, cy + d / 2 - WALL_T
    ns_x = [cx - 309.0 / 2, cx + 309.0 / 2]
    ew_y = [cy - 327.0 / 2, cy + 327.0 / 2]

    # 井字街两侧店铺
    for k, sx in enumerate(ns_x):
        for side, off in (('L', -1), ('R', 1)):
            xa = sx + off * (STREET_W / 2 + SHOP_D)
            xb = sx + off * (STREET_W / 2)
            lo, hi = (xa, xb) if xa < xb else (xb, xa)
            mb = MB()
            shop_row(mb, lo, hi, iy0, iy1, False,
                     [(cy - 20, cy + 26)])   # 让开市署/平准局
            if mb.build('MK_铺_%s_NS%d%s' % (code, k, side)):
                total_shops += sum(1 for _ in range(1))
    for k, sy in enumerate(ew_y):
        for side, off in (('L', -1), ('R', 1)):
            ya = sy + off * (STREET_W / 2 + SHOP_D)
            yb = sy + off * (STREET_W / 2)
            lo, hi = (ya, yb) if ya < yb else (yb, ya)
            mb = MB()
            shop_row(mb, ix0, ix1, lo, hi, True,
                     [(cx - 30, cx - 20), (cx + 30, cx + 62)])
            mb.build('MK_铺_%s_EW%d%s' % (code, k, side))

# 沿市墙内侧一圈店铺（史料「四面立邸」）
for code, m in MARKETS.items():
    cx, cy, w, d = m['cx'], m['cy'], m['w'], m['d']
    ix0, ix1 = cx - w / 2 + WALL_T, cx + w / 2 - WALL_T
    iy0, iy1 = cy - d / 2 + WALL_T, cy + d / 2 - WALL_T
    mb = MB()
    # 南墙内、北墙内
    shop_row(mb, ix0, ix1, iy0, iy0 + SHOP_D, True, [(cx - 14, cx + 14)])
    shop_row(mb, ix0, ix1, iy1 - SHOP_D, iy1, True, [(cx - 14, cx + 14)])
    # 东墙内、西墙内
    shop_row(mb, ix0, ix0 + SHOP_D, iy0, iy1, False, [(cy - 14, cy + 14)])
    shop_row(mb, ix1 - SHOP_D, ix1, iy0, iy1, False, [(cy - 14, cy + 14)])
    mb.build('MK_邸_%s_沿墙' % code)

bpy.ops.wm.save_as_mainfile(filepath=DST, compress=False)
print('SAVED', DST, flush=True)

# 统计
mk = [o for o in bpy.data.objects if o.name.startswith('MK_铺') or o.name.startswith('MK_邸')]
quads = sum(len(o.data.polygons) for o in mk)
print('SHOP_OBJS', len(mk), 'shop_boxes~', quads // 18, flush=True)
print('DONE', flush=True)
