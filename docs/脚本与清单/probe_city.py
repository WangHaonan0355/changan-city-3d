import bpy, collections
from mathutils import Vector

BLEND = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_48_gray.blend'
bpy.ops.wm.open_mainfile(filepath=BLEND)
sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()

# 在坊网格范围内均匀采样，统计每次向下射线命中的对象/材质
hits_obj = collections.Counter()
hits_mat = collections.Counter()
samples = []
for ix in range(-5, 6):
    for iy in range(-4, 5):
        x = ix * 790.0
        y = iy * 560.0 - 500.0
        ok, loc, nrm, idx, obj, mat = sc.ray_cast(dg, Vector((x, y, 800.0)), Vector((0, 0, -1)))
        if not ok:
            continue
        mats = [s.material.name for s in obj.material_slots if s.material]
        # 取该面实际使用的材质
        real = None
        try:
            if obj.data.polygons and idx < len(obj.data.polygons):
                mi = obj.data.polygons[idx].material_index
                if mi < len(mats):
                    real = mats[mi]
        except Exception:
            pass
        hits_obj[obj.name] += 1
        hits_mat[real or (mats[0] if mats else 'NONE')] += 1
        samples.append((round(x), round(y), round(loc.z, 2), obj.name, real))

print('PROBE2 total_samples', len(samples), flush=True)
print('PROBE2 top_objects', hits_obj.most_common(12), flush=True)
print('PROBE2 top_materials', hits_mat.most_common(12), flush=True)
for s in samples[:25]:
    print('PROBE2_S', s, flush=True)
