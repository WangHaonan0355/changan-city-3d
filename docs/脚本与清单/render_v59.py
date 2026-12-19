import bpy
from mathutils import Vector
P='F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_59_market_shops.blend'
W='F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'
bpy.ops.wm.open_mainfile(filepath=P)
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE_NEXT'; sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
cd=bpy.data.cameras.new('C'); cd.clip_end=20000; cd.clip_start=0.1
co=bpy.data.objects.new('C',cd); sc.collection.objects.link(co); sc.camera=co
V=[('e_mkt_top',(2800,-1750,700),(2800,-850,0),40,1200,1000),
   ('e_mkt_gate',(2800,-1600,45),(2800,-1100,6),38,1200,800),
   ('w_mkt_top',(-2800,-1800,700),(-2800,-850,0),40,1200,1000)]
for nm,pos,look,lens,rx,ry in V:
    sc.render.resolution_x=rx; sc.render.resolution_y=ry; cd.lens=lens
    co.location=Vector(pos)
    co.rotation_euler=(Vector(look)-Vector(pos)).normalized().to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=W+'v59_'+nm+'.png'
    bpy.ops.render.render(write_still=True); print('OK',nm,flush=True)
print('DONE',flush=True)
