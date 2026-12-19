import bpy
from mathutils import Vector
P='F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_57b_temple_full.blend'
W='F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'
bpy.ops.wm.open_mainfile(filepath=P)
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE_NEXT'; sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
cd=bpy.data.cameras.new('C'); cd.clip_end=20000; cd.clip_start=0.1
co=bpy.data.objects.new('C',cd); sc.collection.objects.link(co); sc.camera=co
V=[('s01_aerial',(1200,-2800,160),(1200,-2260,5),40,1200,900),
   ('s01_front',(1200,-2600,12),(1200,-2380,10),45,1200,750),
   ('s04_aerial',(3600,-2680,140),(3600,-2280,5),40,1100,850)]
for nm,pos,look,lens,rx,ry in V:
    sc.render.resolution_x=rx; sc.render.resolution_y=ry; cd.lens=lens
    co.location=Vector(pos)
    co.rotation_euler=(Vector(look)-Vector(pos)).normalized().to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=W+'v57_'+nm+'.png'
    bpy.ops.render.render(write_still=True); print('OK',nm,flush=True)
print('DONE',flush=True)
