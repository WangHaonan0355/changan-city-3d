import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_57b_temple_full.blend')
def near(x,y,r):
    out=[]
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        bb=[o.matrix_world@Vector(c) for c in o.bound_box]
        mx=sum(p.x for p in bb)/8; my=sum(p.y for p in bb)/8
        if (mx-x)**2+(my-y)**2 <= r*r:
            zmin=min(p.z for p in bb); zmax=max(p.z for p in bb)
            out.append((o.name,len(o.data.polygons),round(mx),round(my),round(zmin,1),round(zmax,1)))
    return out
print('=== 大兴善寺南门 (1200,-2479) 半径25m ===',flush=True)
for t in sorted(near(1200,-2479,25)): print('G %-42s p=%-6d c=(%d,%d) z[%.1f,%.1f]'%t,flush=True)
print('=== 主殿 (1200,-2387) 半径30m ===',flush=True)
for t in sorted(near(1200,-2387,30)): print('H %-42s p=%-6d c=(%d,%d) z[%.1f,%.1f]'%t,flush=True)
