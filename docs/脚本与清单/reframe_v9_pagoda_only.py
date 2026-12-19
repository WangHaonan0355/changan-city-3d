import bpy,os
from mathutils import Vector
R='/workspace/changan_fullscale';P=R+'/tang_changan_free_explore_v9_explorable_cinematic.blend'
bpy.ops.wm.open_mainfile(filepath=P);scene=bpy.context.scene
cam=bpy.data.objects['V9_Camera_大雁塔_寺院入口仰视'];cam.location=(1930,-2380,29);target=Vector((2000,-2266.67,41));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=32;cam.data.dof.focus_object=None;cam.data.dof.focus_distance=(target-cam.location).length;cam.data.dof.aperture_fstop=6.3
scene.render.engine='CYCLES';scene.cycles.use_denoising=True;scene.render.use_persistent_data=True;scene.render.threads_mode='FIXED';scene.render.threads=8
scene.camera=cam;scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100;scene.cycles.samples=64;scene.render.filepath=R+'/tang_changan_v9_pagoda_cinematic_raw.png'
print('V9_PAGODA_WIDE_RENDER_START',flush=True);bpy.ops.render.render(write_still=True);print('V9_PAGODA_WIDE_RENDER_DONE',os.path.getsize(scene.render.filepath),flush=True)
scene.camera=bpy.data.objects['V9_Camera_长安全城_斜俯建立镜头'];scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=2200;scene.render.resolution_y=1375;scene.render.filepath=R+'/tang_changan_v9_city_cinematic_raw.png';bpy.ops.wm.save_as_mainfile(filepath=P)
print('V9_PAGODA_CAMERA_SAVED',os.path.getsize(P),flush=True)
