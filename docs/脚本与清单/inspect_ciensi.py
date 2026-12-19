import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_55_temple_axis.blend')
cx,cy,w,d=2000.0,-2266.67,600,450
x0,x1,y0,y1=cx-w/2,cx+w/2,cy-d/2,cy+d/2
items=[]
for o in bpy.data.objects:
    if o.type!='MESH': continue
    if not o.name.startswith(('V9_','V10_')): continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    mx=sum(p.x for p in bb)/8; my=sum(p.y for p in bb)/8; mz=sum(p.z for p in bb)/8
    if x0<=mx<=x1 and y0<=my<=y1:
        items.append((o.name,len(o.data.polygons),round(mx),round(my),round(mz),o.hide_render))
items.sort(key=lambda t:t[0])
print('CIENSI_COUNT',len(items),flush=True)
for n,p,mx,my,mz,hr in items:
    print('CI %-58s polys=%-7d c=(%5d,%5d,%5.1f) hidden=%s'%(n[:58],p,mx,my,mz,hr),flush=True)
