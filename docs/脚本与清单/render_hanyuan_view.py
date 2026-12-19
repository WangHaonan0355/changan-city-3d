import bpy
import os
from mathutils import Vector

ROOT = "/workspace/changan_fullscale"
BLEND = os.path.join(ROOT, "tang_changan_fullscale_96x85km.blend")
HANYUAN_PNG = os.path.join(ROOT, "tang_changan_hanyuan_low_oblique.png")
ISO_PNG = os.path.join(ROOT, "tang_changan_fullscale_3d.png")
scene = bpy.context.scene
rig = globals().get("COL_RIG")
if rig is None:
    rig = next((c for c in bpy.data.collections if "相机" in c.name or "灯光" in c.name), None)
if rig is None:
    raise RuntimeError("找不到地图相机/灯光集合")

# Remove the failed ground-level test camera and any stale copy of this camera.
for name in ("Camera_丹凤门至含元殿玩家高度", "Camera_含元殿低空斜俯游戏近景"):
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
name = "Camera_含元殿低空斜俯游戏近景"
data = bpy.data.cameras.new(name + "_Data")
data.type = 'ORTHO'
data.ortho_scale = 1500
data.clip_start = 0.1
data.clip_end = 30000
cam = bpy.data.objects.new(name, data)
rig.objects.link(cam)
cam.location = (5200, 3500, 2200)
cam.rotation_euler = (Vector((3200, 5200, 0)) - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()

main_cam = bpy.data.objects.get("Camera_郭城加城外大明宫斜俯瞰")
if main_cam is None:
    raise RuntimeError("找不到全城斜俯瞰相机")
labels = globals().get("COL_LABELS")
if labels:
    labels.hide_render = True
scene.camera = cam
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.filepath = HANYUAN_PNG
bpy.ops.render.render(write_still=True)
print("RENDERED_HANYUAN", HANYUAN_PNG, flush=True)

if labels:
    labels.hide_render = False
scene.camera = main_cam
scene.render.resolution_x = 2800
scene.render.resolution_y = 1750
scene.render.resolution_percentage = 100
scene.render.filepath = ISO_PNG
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("SAVED_BLEND", BLEND, flush=True)
