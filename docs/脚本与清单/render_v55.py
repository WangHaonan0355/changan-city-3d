import bpy
from mathutils import Vector
P='F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_55_temple_axis.blend'
W='F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'
bpy.ops.wm.open_mainfile(filepath=P)
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE_NEXT'; sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
cd=bpy.data.cameras.new('C'); cd.clip_end=20000; cd.clip_start=0.1
co=bpy.data.objects.new('C',cd); sc.collection.objects.link(co); sc.camera=co
V=[('hero',(1250,-2440,18),(1195,-2335,9),42,1200,750),
   ('front',(1200,-2440,10),(1200,-2337,9),50,1200,750),
   ('axis_up',(1200,-2560,120),(1200,-2260,6),40,1200,900)]
for nm,pos,look,lens,rx,ry in V:
    sc.render.resolution_x=rx; sc.render.resolution_y=ry; cd.lens=lens
    co.location=Vector(pos)
    co.rotation_euler=(Vector(look)-Vector(pos)).normalized().to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=W+'v55_'+nm+'.png'
    bpy.ops.render.render(write_still=True); print('OK',nm,flush=True)
print('DONE',flush=True)
