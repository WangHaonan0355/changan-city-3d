import bpy, os, json
from mathutils import Vector, Matrix
ROOT="/workspace/changan_fullscale"
BLEND=os.path.join(ROOT,"tang_changan_free_explore_v7_ultra_world.blend")
bpy.ops.wm.open_mainfile(filepath=BLEND)
scene=bpy.context.scene
count=0
for obj in scene.objects:
    if obj.type!="MESH" or not obj.name.endswith("_瓦面"):
        continue
    gid=str(obj.get("GameID",""))
    if not (gid.startswith("TJ_") or gid.startswith("DM_")):
        continue
    coords=[v.co for v in obj.data.vertices]
    if len(coords)<4: continue
    minx,maxx=min(v.x for v in coords),max(v.x for v in coords)
    miny,maxy=min(v.y for v in coords),max(v.y for v in coords)
    cx,cy=(minx+maxx)/2,(miny+maxy)/2
    hx,hy=max((maxx-minx)/2,1e-4),max((maxy-miny)/2,1e-4)
    modified=False
    for v in obj.data.vertices:
        dx=min(1.,abs(v.co.x-cx)/hx); dy=min(1.,abs(v.co.y-cy)/hy)
        if dx>.90 and dy>.90:
            v.co.z += 1.25*dx*dx*dy*dy; modified=True
    if modified:
        obj.data.update(); obj["V7_EaveTreatment"]="Slightly raised/upturned eave tips; low-confidence game reconstruction"; count+=1
print("EAVES_PATCHED",count,flush=True)
if count==0: raise RuntimeError("No palace roof meshes were patched")
scene["V7_CurvedEaveRoofMeshes"]=count
blend_path=BLEND
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
# Re-render the final output set after the last geometry adjustment.
render_map=[
    ("V7_Camera_长安城全景_斜俯",2200,1375,os.path.join(ROOT,"tang_changan_v7_city_cinematic_raw.png")),
    ("V6_Camera_Taiji_承天门望太极殿",2560,1440,os.path.join(ROOT,"tang_changan_v7_taiji_cinematic_raw.png")),
    ("V6_Camera_Daming_含元殿大朝会",2560,1440,os.path.join(ROOT,"tang_changan_v7_daming_cinematic_raw.png")),
]
scene.render.engine="BLENDER_EEVEE"
try: scene.eevee.taa_render_samples=64
except Exception: pass
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"; scene.render.image_settings.color_mode="RGB"; scene.render.image_settings.color_depth="16"
for cam_name,rx,ry,path in render_map:
    scene.camera=bpy.data.objects[cam_name]; scene.render.resolution_x=rx; scene.render.resolution_y=ry; scene.render.filepath=path
    print("PATCH_RENDER",cam_name,path,flush=True); bpy.ops.render.render(write_still=True)
# Save the full static world GLB with corrected eaves and V7 assets.
for ob in bpy.context.selected_objects: ob.select_set(False)
mesh_objects=[]
for ob in scene.objects:
    if ob.type!="MESH" or ob.hide_render: continue
    if any("00_V5_旧宫殿低模代理" in c.name for c in ob.users_collection): continue
    ob.select_set(True); mesh_objects.append(ob)
bpy.context.view_layer.objects.active=mesh_objects[0]
tmp=os.path.join(ROOT,"tang_changan_free_explore_v7_tmp.glb")
out=os.path.join(ROOT,"tang_changan_free_explore_v7_ultra_world.glb")
print("PATCH_GLB_EXPORT",len(mesh_objects),flush=True)
bpy.ops.export_scene.gltf(filepath=tmp,export_format="GLB",use_selection=True,export_cameras=False,export_lights=False,export_extras=True,
    export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,export_draco_position_quantization=16,
    export_draco_normal_quantization=10,export_draco_texcoord_quantization=12,export_draco_color_quantization=8,export_draco_generic_quantization=12)
if not os.path.exists(tmp) or os.path.getsize(tmp)<1024*1024: raise RuntimeError("Patched GLB failed")
os.replace(tmp,out)
mp=os.path.join(ROOT,"game_world_manifest_v7.json")
if os.path.exists(mp):
    m=json.load(open(mp,encoding="utf-8")); m.setdefault("content_additions",{})["curved_eave_roof_meshes"]=count
    m["project_files"]["combined_glb"]=out
    json.dump(m,open(mp,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("PATCH_DONE",count,os.path.getsize(out),flush=True)
