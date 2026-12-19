import bpy, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='F:/WorkBuddy/2026-10-18-23-20-39/out/tang_hall.blend')
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE_NEXT'; sc.render.resolution_x=800; sc.render.resolution_y=560
sc.render.resolution_percentage=100; sc.render.image_settings.file_format='PNG'
w=bpy.data.worlds.new('W'); w.use_nodes=True
w.node_tree.nodes['Background'].inputs[0].default_value=(0.6,0.7,0.88,1)
w.node_tree.nodes['Background'].inputs[1].default_value=1.6; sc.world=w
L=bpy.data.lights.new('S','SUN'); L.energy=3.5
lo=bpy.data.objects.new('S',L); lo.rotation_euler=(math.radians(55),0,math.radians(30))
sc.collection.objects.link(lo)
cd=bpy.data.cameras.new('C'); cd.clip_end=3000; cd.lens=50
co=bpy.data.objects.new('C',cd); sc.collection.objects.link(co); sc.camera=co
cz=8.0
# 相机放到各方向外侧，看向中心
VIEWS=[('from_negX',(-70,0,cz)),('from_posX',(70,0,cz)),('from_negY',(0,-70,cz)),('from_posY',(0,70,cz))]
for nm,pos in VIEWS:
    co.location=Vector(pos)
    co.rotation_euler=(Vector((0,0,cz))-Vector(pos)).normalized().to_track_quat('-Z','Y').to_euler()
    sc.render.filepath='F:/WorkBuddy/2026-10-25-14-44-10/agent_room/ori_'+nm+'.png'
    bpy.ops.render.render(write_still=True)
    print('ORI_OK',nm,flush=True)
