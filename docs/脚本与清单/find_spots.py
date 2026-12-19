import bpy
from mathutils import Vector

CITY = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_52_shadow.blend'
bpy.ops.wm.open_mainfile(filepath=CITY)
sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()

# 候选：5 座寺塔坊中心（来自交接说明）
CENTERS = {
    '大雁塔': (2000, -2267),
    '大兴善寺': (1200, -2267),
    '小雁塔': (1200, -1133),
    '青龙寺': (3600, -2267),
    '西明寺': (-2800, 567),
}

HALL_W, HALL_D = 27.0, 41.0
NEED_R = 34.0   # 需要的净空半径

def occupied(x, y, r=NEED_R, samples=16):
    """在 (x,y) 周围 r 半径上取点向下打射线，只有打到地面层才算空。地面层 z<2.6"""
    import math
    hits = 0
    for i in range(samples):
        a = 2 * math.pi * i / samples
        for rr in (r * 0.5, r):
            px, py = x + rr * math.cos(a), y + rr * math.sin(a)
            ok, loc, nrm, idx, obj, mat = sc.ray_cast(dg, Vector((px, py, 400.0)), Vector((0, 0, -1)))
            if ok and loc.z > 2.6:   # 打到建筑而非地面
                hits += 1
    # 中心点
    ok, loc, nrm, idx, obj, mat = sc.ray_cast(dg, Vector((x, y, 400.0)), Vector((0, 0, -1)))
    if ok and loc.z > 2.6:
        hits += 3
    return hits

for name, (cx, cy) in CENTERS.items():
    print('--- %s (%d, %d) ---' % (name, cx, cy), flush=True)
    best = None
    for dx in range(-260, 261, 40):
        for dy in range(-200, 201, 40):
            x, y = cx + dx, cy + dy
            h = occupied(x, y, NEED_R, 12)
            if h == 0:
                d = (dx * dx + dy * dy) ** 0.5
                if best is None or d < best[0]:
                    best = (d, x, y)
    if best:
        print('FREE %s -> (%d, %d) dist %.0f' % (name, best[1], best[2], best[0]), flush=True)
    else:
        print('FREE %s -> none' % name, flush=True)
print('DONE', flush=True)
