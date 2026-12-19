import bpy
import json
import math
import os
from mathutils import Vector

ROOT="/workspace/changan_fullscale"
BLEND=os.path.join(ROOT,"tang_changan_free_explore_v3_detail.blend")
GLB=os.path.join(ROOT,"tang_changan_free_explore_v3_detail.glb")
DRACO_TMP=os.path.join(ROOT,"tang_changan_free_explore_v3_detail_draco_tmp.glb")
PLAIN=os.path.join(ROOT,"tang_changan_free_explore_v3_detail_plain.glb")
COURT_PNG=os.path.join(ROOT,"tang_changan_free_explore_v3_courtyard_detail.png")
MARKET_PNG=os.path.join(ROOT,"tang_changan_free_explore_v3_market_detail.png")
MANIFEST=os.path.join(ROOT,"free_explore_manifest_v3.json")
README=os.path.join(ROOT,"README_自由探索v3细节深化.md")

bpy.ops.wm.open_mainfile(filepath=BLEND)
scene=bpy.context.scene

def point_at(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

def get_obj(name):
    obj=bpy.data.objects.get(name)
    if obj is None: raise RuntimeError("Missing preview rig object: "+name)
    return obj

cam_court=get_obj("Camera_V3_院落生活细节检查")
cam_market=get_obj("Camera_V3_市肆铺面细节检查")
lkey=get_obj("V3_Detail_Key"); lfill=get_obj("V3_Detail_Fill"); lrim=get_obj("V3_Detail_Rim")
cam_court.data.lens=36
cam_market.data.lens=35
lkey.data.energy=6200; lkey.data.size=22
lfill.data.energy=3600; lfill.data.size=18
lrim.data.energy=4200; lrim.data.size=16

courts=[o for o in scene.objects if o.type=="MESH" and o.get("AssetType")=="house_building" and o.get("Role")=="main_hall"]
court_house=min(courts,key=lambda o:o.location.x*o.location.x+o.location.y*o.location.y)
cx,cy,cz=court_house.location
court_target=(cx,cy-2.5,cz+1.75)
cam_court.location=(cx,cy-33.0,cz+9.5)
point_at(cam_court,court_target)
lkey.location=(cx-18,cy-22,cz+22); point_at(lkey,court_target)
lfill.location=(cx+20,cy-13,cz+13); point_at(lfill,court_target)
lrim.location=(cx,cy+18,cz+18); point_at(lrim,court_target)

shops=[o for o in scene.objects if o.type=="MESH" and o.get("AssetType")=="market_shop"]
market_shop=min(shops,key=lambda o:(o.location.x-1700)**2+(o.location.y+1000)**2)
mx,my,mz=market_shop.location
market_target=(mx,my-2.7,mz+1.55)
cam_market.location=(mx,my-36.0,mz+9.8)
point_at(cam_market,market_target)

scene.render.engine="BLENDER_EEVEE"
scene.render.resolution_x=1600; scene.render.resolution_y=900; scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"; scene.render.image_settings.color_mode="RGBA"
scene.view_settings.view_transform="Standard"; scene.view_settings.look="Medium High Contrast"
scene.view_settings.exposure=0.45; scene.view_settings.gamma=1.0
old_world=scene.world; old_bg=None; old_color=None; old_strength=None
if old_world and old_world.use_nodes:
    old_bg=old_world.node_tree.nodes.get("Background")
    if old_bg:
        old_color=tuple(old_bg.inputs["Color"].default_value); old_strength=old_bg.inputs["Strength"].default_value
        old_bg.inputs["Color"].default_value=(0.14,0.17,0.20,1); old_bg.inputs["Strength"].default_value=0.52

def render_preview(camera,ward_id=None,market_name=None,out=""):
    old_camera=scene.camera; scene.camera=camera
    old_states={o.name:o.hide_render for o in scene.objects}
    for o in scene.objects:
        typ=o.get("AssetType")
        if typ in ("house_building","market_shop","market_stall"):
            if ward_id is not None and typ!="market_shop" and int(o.get("WardID",-1))!=ward_id:
                o.hide_render=True
            if ward_id is not None and typ=="market_shop":
                o.hide_render=True
            if market_name is not None and o.get("MarketName")!=market_name:
                o.hide_render=True
        if typ in ("courtyard_well","courtyard_tree","garden_tree") and ward_id is not None and int(o.get("WardID",-1))!=ward_id:
            o.hide_render=True
        if typ=="courtyard_detail_batch":
            if ward_id is not None and int(o.get("WardID",-1))!=ward_id: o.hide_render=True
            if market_name is not None: o.hide_render=True
        if typ=="market_detail_batch" and market_name is not None and o.get("MarketName")!=market_name:
            o.hide_render=True
    scene.render.filepath=out
    bpy.ops.render.render(write_still=True)
    for o in scene.objects:
        if o.name in old_states: o.hide_render=old_states[o.name]
    scene.camera=old_camera
    print("FINAL_PREVIEW",out,os.path.getsize(out) if os.path.exists(out) else 0,flush=True)

render_preview(cam_court,ward_id=int(court_house.get("WardID",1)),out=COURT_PNG)
render_preview(cam_market,market_name=str(market_shop.get("MarketName","东市")),out=MARKET_PNG)
if old_bg and old_color is not None:
    old_bg.inputs["Color"].default_value=old_color; old_bg.inputs["Strength"].default_value=old_strength

# Export full scene with stable node extras and Draco compression. 16-bit positions keep fine props legible.
bpy.ops.object.select_all(action="DESELECT")
meshes=[]
for o in scene.objects:
    if o.type=="MESH" and not o.name.startswith("比例尺_"):
        o.select_set(True); meshes.append(o)
if not meshes: raise RuntimeError("No mesh objects selected for export")
bpy.context.view_layer.objects.active=meshes[0]
bpy.ops.export_scene.gltf(filepath=DRACO_TMP,export_format="GLB",use_selection=True,
    export_cameras=False,export_lights=False,export_extras=True,
    export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,
    export_draco_position_quantization=16,export_draco_normal_quantization=10,
    export_draco_texcoord_quantization=12,export_draco_color_quantization=8,
    export_draco_generic_quantization=12)
if not os.path.exists(DRACO_TMP) or os.path.getsize(DRACO_TMP)<1024*1024:
    raise RuntimeError("Compressed GLB is missing or unexpectedly small")
old_size=os.path.getsize(GLB) if os.path.exists(GLB) else 0
new_size=os.path.getsize(DRACO_TMP)
if new_size<old_size:
    if os.path.exists(PLAIN): os.remove(PLAIN)
    if os.path.exists(GLB): os.replace(GLB,PLAIN)
    os.replace(DRACO_TMP,GLB)
    print("DRACO_PRIMARY",new_size,"PLAIN_BACKUP",old_size,flush=True)
else:
    os.replace(DRACO_TMP,GLB+".draco.glb")
    print("DRACO_NOT_SMALLER",new_size,"PLAIN_PRIMARY",old_size,flush=True)

# Update machine-readable file references after the compressed-vs-plain choice.
with open(MANIFEST,encoding="utf-8") as f: manifest=json.load(f)
manifest.setdefault("files",{})["blend"]=BLEND
manifest["files"]["glb"]=GLB
manifest["files"]["glb_compression"]="KHR_draco_mesh_compression; 16-bit position quantization"
if os.path.exists(PLAIN): manifest["files"]["glb_plain_compatibility"]=PLAIN
manifest["files"]["courtyard_preview"]=COURT_PNG; manifest["files"]["market_preview"]=MARKET_PNG
manifest.setdefault("detail_upgrade",{})["glb_export"]="Draco compression with high position precision; plain GLB retained as optional compatibility file when smaller compression succeeds."
with open(MANIFEST,"w",encoding="utf-8") as f: json.dump(manifest,f,ensure_ascii=False,indent=2)

with open(README,encoding="utf-8") as f: text=f.read()
text=text.replace("`tang_changan_free_explore_v3_detail.blend` / `tang_changan_free_explore_v3_detail.glb`：v3 细节版工程 / 引擎导入。",
"`tang_changan_free_explore_v3_detail.blend` / `tang_changan_free_explore_v3_detail.glb`：v3 细节版工程 / Draco 压缩引擎导入；`tang_changan_free_explore_v3_detail_plain.glb`：不压缩兼容版（若已生成）。")
text=text.replace("## 验收边界", "## 导出体积与导入\n\n主 GLB 使用 `KHR_draco_mesh_compression` 和 16 位位置量化以控制全城细节体积；请确认目标引擎/查看器支持该扩展。需要无扩展兼容时使用 `tang_changan_free_explore_v3_detail_plain.glb`。\n\n## 验收边界")
with open(README,"w",encoding="utf-8") as f: f.write(text)

# Open-on-launch state points to the courtyard closeup camera; all original render visibility is restored.
scene.camera=cam_court
bpy.ops.object.select_all(action="DESELECT")
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_perspective="CAMERA"
            area.spaces.active.overlay.show_floor=False
            area.spaces.active.overlay.show_axis_x=False
            area.spaces.active.overlay.show_axis_y=False
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("V3_FINALIZED",json.dumps({"blend":BLEND,"glb":GLB,"glb_bytes":os.path.getsize(GLB),"plain_exists":os.path.exists(PLAIN),"plain_bytes":os.path.getsize(PLAIN) if os.path.exists(PLAIN) else None,"mesh_objects":len(meshes)},ensure_ascii=False),flush=True)
