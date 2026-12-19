import bpy, csv, math
from mathutils import Vector

ROOT="/workspace/changan_fullscale"
BLEND=ROOT+"/tang_changan_free_explore_v1.blend"
CSV=ROOT+"/free_explore_108_wards.csv"
WALK_PNG=ROOT+"/tang_changan_free_explore_walkthrough.png"

bpy.ops.wm.open_mainfile(filepath=BLEND)
scene=bpy.context.scene
ward_rows=[]
with open(CSV,encoding="utf-8-sig") as f:
    ward_rows=list(csv.DictReader(f))
focus=next((r for r in ward_rows if r["LocalType"]=="市坊外缘住商混合"),ward_rows[0])
ward_id=int(focus["WardID"])
main_houses=[o for o in scene.objects if o.type=="MESH" and o.get("WardID")==ward_id and o.get("Role")=="main_hall"]
if not main_houses:
    raise RuntimeError(f"No main hall found for focus ward {ward_id}")
ward_center_x=float(focus["X_center_m"])
ward_center_y=float(focus["Y_center_m"])
# Pick a house on the east side nearest the southern approach so the lens sees an open courtyard gate.
house=min((o for o in main_houses if o.location.x>ward_center_x),
          key=lambda o: (o.location.x-(ward_center_x+45))**2+(o.location.y-(ward_center_y-70))**2,
          default=min(main_houses,key=lambda o: (o.location.x-(ward_center_x+45))**2+(o.location.y-(ward_center_y-70))**2))
walk=bpy.data.objects.get("Camera_坊内步行高度巷道视角")
ward_cam=bpy.data.objects.get("Camera_自由探索坊区细化鸟瞰")
if walk is None or ward_cam is None:
    raise RuntimeError("Expected inspection cameras missing")
# A designer's street-corner oblique view keeps the courtyard wall, entry and roof all legible.
cam_loc=Vector((house.location.x-54.0,house.location.y-70.0,30.0))
target=Vector((house.location.x,house.location.y-2.0,5.0))
walk.name="Camera_坊内街角院落斜俯视角"
walk.data.name="Camera_坊内街角院落斜俯视角_Data"
walk.location=cam_loc
walk.rotation_euler=(target-cam_loc).to_track_quat('-Z','Y').to_euler()
walk.data.lens=35
walk.data.clip_start=0.1
walk.data.clip_end=2500
scene.render.engine='BLENDER_EEVEE'
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.resolution_x=1600
scene.render.resolution_y=900
scene.render.resolution_percentage=100
scene.camera=walk
scene.render.filepath=WALK_PNG
bpy.ops.render.render(write_still=True)
print("WALK_PREVIEW",WALK_PNG,"WARD",ward_id,"HOUSE",house.name,flush=True)
# Make the saved project open on the editable ward detail camera; full-city camera remains available.
scene.camera=ward_cam
scene.render.filepath=ROOT+"/tang_changan_free_explore_ward_detail.png"
bpy.ops.object.select_all(action='DESELECT')
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_floor=False
            area.spaces.active.overlay.show_axis_x=False
            area.spaces.active.overlay.show_axis_y=False
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("SAVED",BLEND,"DEFAULT_CAMERA",scene.camera.name,flush=True)
