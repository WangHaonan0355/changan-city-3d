import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
scene=bpy.context.scene
cam=bpy.data.objects['V9_Camera_大雁塔_寺院入口仰视']
print('CAMERA',tuple(cam.location),tuple(cam.rotation_euler),'LENS',cam.data.lens)
items=[];near=[]
for ob in scene.objects:
    if ob.type!='MESH' or not ob.data:continue
    pts=[ob.matrix_world@Vector(c) for c in ob.bound_box]
    c=sum(pts,Vector())/8;uv=world_to_camera_view(scene,cam,c)
    if .52<uv.x<.82 and .18<uv.y<.82 and 0<uv.z<1500:
        dist=(c-cam.location).length
        items.append((dist,tuple(round(x,3) for x in uv),ob.name,str(ob.get('GameID','')),tuple(round(x,1) for x in ob.dimensions),tuple(round(x,1) for x in c)))
    if abs(c.x-2115)<150 and abs(c.y+2181.7)<150 and c.z>8:
        near.append(((c.x-2115)**2+(c.y+2181.7)**2, c.z,ob.name,str(ob.get('GameID','')),tuple(round(x,1) for x in ob.dimensions),tuple(round(x,1) for x in c)))
for it in sorted(items,key=lambda x:x[0])[:130]:print('SCREEN',it)
for it in sorted(near,key=lambda x:x[0])[:180]:print('NEAR_TOWER',it)
