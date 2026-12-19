import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='F:/WorkBuddy/2026-10-18-23-20-39/out/tang_hall.blend')
print('PB --- per part world bounds ---', flush=True)
for o in bpy.data.objects:
    if o.type!='MESH' or o.name=='ground': continue
    xs=[];ys=[];zs=[]
    for c in o.bound_box:
        w=o.matrix_world@Vector(c); xs.append(w.x);ys.append(w.y);zs.append(w.z)
    print('PB %-18s x[%7.2f,%7.2f] w=%6.2f | y[%7.2f,%7.2f] d=%6.2f | z[%6.2f,%6.2f] h=%5.2f'
          %(o.name,min(xs),max(xs),max(xs)-min(xs),min(ys),max(ys),max(ys)-min(ys),min(zs),max(zs),max(zs)-min(zs)), flush=True)
