import bpy, collections
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_57b_temple_full.blend')
def inv(x0,x1,y0,y1,label):
    rows=[]
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        bb=[o.matrix_world@Vector(c) for c in o.bound_box]
        mx=sum(p.x for p in bb)/8; my=sum(p.y for p in bb)/8
        if x0<=mx<=x1 and y0<=my<=y1:
            rows.append((o.name,len(o.data.polygons),round(mx),round(my)))
    c=collections.Counter(r[0].split('_')[0] for r in rows)
    print('INV %s 对象 %d'%(label,len(rows)),flush=True)
    print('INV %s 前缀 %s'%(label,c.most_common(14)),flush=True)
    print('INV %s 最大'%label,sorted(rows,key=lambda t:-t[1])[:6],flush=True)
    return rows
e=inv(1600,3200,-1417,-283,'东市')
w=inv(-3200,-1600,-1417,-283,'西市')
# 名称含东市/西市但不在范围内的
outside=[o.name for o in bpy.data.objects if o.type=='MESH' and ('东市' in o.name or '西市' in o.name)
         and not (1600<=(sum((o.matrix_world@Vector(c)).x for c in o.bound_box)/8)<=3200
                  and -1417<=(sum((o.matrix_world@Vector(c)).y for c in o.bound_box)/8)<=-283)
         and not (-3200<=(sum((o.matrix_world@Vector(c)).x for c in o.bound_box)/8)<=-1600
                  and -1417<=(sum((o.matrix_world@Vector(c)).y for c in o.bound_box)/8)<=-283)]
print('OUTSIDE_NAMED',len(outside),outside[:8],flush=True)
