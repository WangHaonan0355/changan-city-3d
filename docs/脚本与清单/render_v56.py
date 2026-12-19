import bpy
from mathutils import Vector
P='F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_56_precinct.blend'
W='F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'
bpy.ops.wm.open_mainfile(filepath=P)
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE_NEXT'; sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
cd=bpy.data.cameras.new('C'); cd.clip_end=20000; cd.clip_start=0.1
co=bpy.data.objects.new('C',cd); sc.collection.objects.link(co); sc.camera=co
V=[('daxingshan',(1200,-2760,150),(1200,-2270,5),40,1200,900),
   ('ciensi',(2000,-2760,120),(2000,-2300,8),42,1200,900),
   ('qinlong',(3600,-2680,120),(3600,-2270,5),40,1100,850)]
for nm,pos,look,lens,rx,ry in V:
    sc.render.resolution_x=rx; sc.render.resolution_y=ry; cd.lens=lens
    co.location=Vector(pos)
    co.rotation_euler=(Vector(look)-Vector(pos)).normalized().to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=W+'v56_'+nm+'.png'
    bpy.ops.render.render(write_still=True); print('OK',nm,flush=True)
print('DONE',flush=True)
