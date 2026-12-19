import bpy, math, os
from mathutils import Vector
ROOT='/workspace/changan_fullscale'
SRC=os.path.join(ROOT,'tang_changan_free_explore_v7_ultra_world.blend')
OUT=os.path.join(ROOT,'tang_changan_free_explore_v8_cinematic.blend')
TAIJI_TEST=os.path.join(ROOT,'testv8_taiji.png')
DAMING_TEST=os.path.join(ROOT,'testv8_daming.png')
bpy.ops.wm.open_mainfile(filepath=SRC)
scene=bpy.context.scene

def aim(obj,target): obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
cam_t=bpy.data.objects['V6_Camera_Taiji_承天门望太极殿']
cam_t.location=(-300,2775,110); aim(cam_t,(0,3230,48)); cam_t.data.lens=50
if cam_t.data.dof.focus_object: cam_t.data.dof.focus_object.location=(0,3230,50)
cam_d=bpy.data.objects['V6_Camera_Daming_含元殿大朝会']
cam_d.location=(2750,4500,165); aim(cam_d,(3200,4835,54)); cam_d.data.lens=60
if cam_d.data.dof.focus_object: cam_d.data.dof.focus_object.location=(3200,4835,48)
# Bring out wood/stone contrast and give the sun more definition without changing geometry.
for light in bpy.data.objects:
 if light.type=='LIGHT':
  if light.name=='V6_电影主光_低角暖阳':
   light.data.energy=3.25; light.data.angle=math.radians(5); light.data.color=(1,.69,.43)
  elif '太极宫_暖色轮廓' in light.name: light.data.energy=1_250_000
  elif '太极宫_冷色环境' in light.name: light.data.energy=320_000
  elif '大明宫_夕照' in light.name: light.data.energy=1_550_000
  elif '大明宫_水面冷色' in light.name: light.data.energy=400_000
scene.view_settings.exposure=-.05
scene.render.engine='BLENDER_EEVEE'
try: scene.eevee.taa_render_samples=48
except: pass
scene.render.resolution_percentage=100
scene.render.resolution_x=1600; scene.render.resolution_y=900
scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGB'; scene.render.image_settings.color_depth='8'
scene.camera=cam_t; scene.render.filepath=TAIJI_TEST; bpy.ops.render.render(write_still=True)
scene.camera=cam_d; scene.render.filepath=DAMING_TEST; bpy.ops.render.render(write_still=True)
print('TEST_V8_DONE',TAIJI_TEST,DAMING_TEST,flush=True)
