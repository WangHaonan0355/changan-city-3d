#!/usr/bin/env python3
import bpy, math, os, json
from mathutils import Vector
ROOT='/workspace/changan_fullscale'
SRC=os.path.join(ROOT,'tang_changan_free_explore_v7_ultra_world.blend')
OUT=os.path.join(ROOT,'tang_changan_free_explore_v8_cinematic.blend')
TAIJI=os.path.join(ROOT,'tang_changan_v8_taiji_cinematic_raw.png')
DAMING=os.path.join(ROOT,'tang_changan_v8_daming_cinematic_raw.png')
CITY=os.path.join(ROOT,'tang_changan_v7_city_cinematic_raw.png')
bpy.ops.wm.open_mainfile(filepath=SRC)
scene=bpy.context.scene
scene['Version']='v8_palace_cinematic_camera_refinement'
scene['V8_Baseline']='Camera, lighting and presentation refinement from V7; v5/v6/v7 source projects remain unchanged.'
scene['V8_EvidencePolicy']='Documented palace names, broad sequence, city/compound relation and archaeological anchors are distinguished from low-confidence reconstructed architecture, colors, garden, and cinematic lighting.'

def aim(obj,target): obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
cam_t=bpy.data.objects['V6_Camera_Taiji_承天门望太极殿']
cam_t.location=(-300,2775,110); aim(cam_t,(0,3230,48)); cam_t.data.lens=50
cam_t.data.clip_end=30000; cam_t['V8_Composition']='Wider south-to-north 3/4 ceremonial axis; composition is not archaeological evidence.'
if cam_t.data.dof.focus_object: cam_t.data.dof.focus_object.location=(0,3230,50)
cam_t.data.dof.aperture_fstop=11
cam_d=bpy.data.objects['V6_Camera_Daming_含元殿大朝会']
cam_d.location=(2750,4500,165); aim(cam_d,(3200,4835,54)); cam_d.data.lens=60
cam_d.data.clip_end=30000; cam_d['V8_Composition']='Elevated 3/4 view framing Hanyuan Hall and paired court pavilions; composition is not archaeological evidence.'
if cam_d.data.dof.focus_object: cam_d.data.dof.focus_object.location=(3200,4835,48)
cam_d.data.dof.aperture_fstop=11
# Refined warm key/cool fill, retaining the established geometry/materials.
for light in bpy.data.objects:
    if light.type!='LIGHT': continue
    if light.name=='V6_电影主光_低角暖阳':
        light.data.energy=3.25; light.data.angle=math.radians(5); light.data.color=(1.0,.69,.43)
    elif '太极宫_暖色轮廓' in light.name: light.data.energy=1_250_000
    elif '太极宫_冷色环境' in light.name: light.data.energy=320_000
    elif '大明宫_夕照' in light.name: light.data.energy=1_550_000
    elif '大明宫_水面冷色' in light.name: light.data.energy=400_000
scene.view_settings.exposure=-0.05
scene.render.engine='BLENDER_EEVEE'
try: scene.eevee.taa_render_samples=64
except Exception: pass
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGB'; scene.render.image_settings.color_depth='16'
scene.view_settings.view_transform='AgX'
try: scene.view_settings.look='AgX - High Contrast'
except Exception: scene.view_settings.look='AgX - Medium High Contrast'
scene['V8_RenderNote']='2560x1072 (2.39:1), Eevee 64 TAA; camera/light changes are cinematic interpretation, not historical evidence.'
# Save the editable V8 scene with the city overview as the opening camera.
citycam=bpy.data.objects.get('V7_Camera_长安城全景_斜俯')
scene.camera=citycam
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.region_3d.view_perspective='CAMERA'
            space.overlay.show_floor=False; space.overlay.show_axis_x=False; space.overlay.show_axis_y=False
            try: space.shading.type='MATERIAL'
            except: space.shading.type='SOLID'
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('V8_BLEND_SAVED',OUT,os.path.getsize(OUT),flush=True)
scene.render.resolution_x=2560; scene.render.resolution_y=1072
scene.camera=cam_t; scene.render.filepath=TAIJI
print('V8_RENDER_TAIJI',TAIJI,flush=True); bpy.ops.render.render(write_still=True)
scene.camera=cam_d; scene.render.filepath=DAMING
print('V8_RENDER_DAMING',DAMING,flush=True); bpy.ops.render.render(write_still=True)
# Re-save current project camera to the city overview and preserve the cinematic image settings.
scene.camera=citycam; scene.render.resolution_x=2200; scene.render.resolution_y=1375; scene.render.filepath=CITY
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('V8_DONE',OUT,TAIJI,DAMING,flush=True)
