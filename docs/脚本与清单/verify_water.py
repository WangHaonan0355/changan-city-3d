import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_58_market.blend')
w=[o for o in bpy.data.objects if o.type=='MESH' and any(k in o.name for k in ['渠','漕','清明','永安'])]
print('WATER_COUNT',len(w),flush=True)
for o in w[:12]:
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    print('W %-52s c=(%6d,%6d) x[%d,%d] y[%d,%d]'%(o.name[:52],
        sum(p.x for p in bb)/8,sum(p.y for p in bb)/8,
        min(p.x for p in bb),max(p.x for p in bb),min(p.y for p in bb),max(p.y for p in bb)),flush=True)
