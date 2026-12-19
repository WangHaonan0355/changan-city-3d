import bpy
import csv
import json
import math
import os
import random
import zlib
from collections import Counter
from mathutils import Vector

ROOT = "/workspace/changan_fullscale"
BASE = os.path.join(ROOT, "tang_changan_free_explore_v3_detail.blend")
OUT_BLEND = os.path.join(ROOT, "tang_changan_free_explore_v4_streetscape.blend")
OUT_GLB = os.path.join(ROOT, "tang_changan_free_explore_v4_streetscape.glb")
OUT_PLAIN = os.path.join(ROOT, "tang_changan_free_explore_v4_streetscape_plain.glb")
TMP_GLB = os.path.join(ROOT, "tang_changan_free_explore_v4_streetscape_draco_tmp.glb")
PREVIEW = os.path.join(ROOT, "tang_changan_free_explore_v4_street_preview.png")
REGISTRY = os.path.join(ROOT, "free_explore_v4_streetscape_registry.csv")
MANIFEST = os.path.join(ROOT, "free_explore_manifest_v4.json")
README = os.path.join(ROOT, "README_自由探索v4街巷深化.md")

print("V4_STREETSCAPE_START", BASE, flush=True)
bpy.ops.wm.open_mainfile(filepath=BASE)
scene = bpy.context.scene

# All added work is a speculative game reconstruction, not archaeological mapping.
EVIDENCE = "C_game_reconstruction"
CONFIDENCE = "low"
SOURCE_NOTE = "坊内巷道地表与街角细节为自由探索游戏美术推定，不是考古测绘、遗址实测或断代实证"

X0, X1, Y0, Y1 = -4800.0, 4800.0, -4250.0, 4250.0
GRID_COLS, GRID_ROWS = 12, 15
CELL_W, CELL_H = (X1-X0)/GRID_COLS, (Y1-Y0)/GRID_ROWS
MARKET_CELLS = {(c,r) for c in range(2,4) for r in range(5,7)} | {(c,r) for c in range(8,10) for r in range(5,7)}
ROAD_TOP_Z = 2.119  # Existing alley mesh top is 2.115 m; the added visual sheets stay nearly flush.


def mat(name, color, roughness=0.9, metallic=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1.0)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
    return m


MATS = {
    "wear": mat("V4_巷道夯土磨耗_游戏重建", (0.335, 0.295, 0.245)),
    "drain": mat("V4_浅排水线暗土_游戏重建", (0.235, 0.245, 0.235)),
    "stone": mat("V4_局部补石_游戏重建", (0.48, 0.445, 0.385)),
    "silt": mat("V4_巷边沉积土_游戏重建", (0.39, 0.345, 0.28)),
}
MAT_ORDER = list(MATS.keys())


class SurfaceGeo:
    """Flat, batched visual sheets. No solid props or collision geometry are added."""
    def __init__(self):
        self.verts, self.faces, self.materials = [], [], []
        self.counts = Counter()

    def polygon(self, points, material_key, count_key):
        if len(points) < 3:
            return
        i = len(self.verts)
        self.verts.extend(points)
        self.faces.append(tuple(range(i, i+len(points))))
        self.materials.append(material_key)
        self.counts[count_key] += 1

    def strip_y(self, x, y0, y1, width, material_key, rng, count_key):
        # Small irregular offsets keep repeated road marks from reading as CAD-perfect rails.
        j0, j1 = rng.uniform(-0.035,0.035), rng.uniform(-0.035,0.035)
        w0, w1 = width*rng.uniform(0.91,1.08), width*rng.uniform(0.91,1.08)
        self.polygon([(x-w0/2,y0+j0,ROAD_TOP_Z),(x+w0/2,y0+j0,ROAD_TOP_Z),
                      (x+w1/2,y1+j1,ROAD_TOP_Z),(x-w1/2,y1+j1,ROAD_TOP_Z)], material_key, count_key)

    def strip_x(self, y, x0, x1, width, material_key, rng, count_key):
        j0, j1 = rng.uniform(-0.035,0.035), rng.uniform(-0.035,0.035)
        w0, w1 = width*rng.uniform(0.91,1.08), width*rng.uniform(0.91,1.08)
        self.polygon([(x0+j0,y-w0/2,ROAD_TOP_Z),(x1+j1,y-w1/2,ROAD_TOP_Z),
                      (x1+j1,y+w1/2,ROAD_TOP_Z),(x0+j0,y+w0/2,ROAD_TOP_Z)], material_key, count_key)

    def patch(self, cx, cy, sx, sy, angle, material_key, rng, count_key):
        # A flat irregular polygon, never a raised stone block.
        pts=[]
        for x,y in [(-0.50,-0.34),(0.34,-0.50),(0.52,0.16),(0.18,0.48),(-0.42,0.40)]:
            x *= sx*rng.uniform(0.88,1.12); y *= sy*rng.uniform(0.88,1.12)
            rx=x*math.cos(angle)-y*math.sin(angle)
            ry=x*math.sin(angle)+y*math.cos(angle)
            pts.append((cx+rx,cy+ry,ROAD_TOP_Z))
        self.polygon(pts,material_key,count_key)


def profile(c,r):
    md=min(abs(c-mc)+abs(r-mr) for mc,mr in MARKET_CELLS)
    if md<=2: return {"density":"high","nx":4,"ny":3}
    if r>=10 or (4<=c<=7 and r>=8): return {"density":"medium","nx":3,"ny":3}
    if (c>=9 and r<=5) or (c>=8 and r<=3): return {"density":"low","nx":3,"ny":3}
    if r<=2 or c in (0,11): return {"density":"high","nx":4,"ny":3}
    if abs(c-5.5)<=1.5: return {"density":"medium_high","nx":4,"ny":3}
    return {"density":"medium","nx":3,"ny":3}


def cell_bounds(c,r,inset=32.0):
    return X0+c*CELL_W+inset, X0+(c+1)*CELL_W-inset, Y0+r*CELL_H+inset, Y0+(r+1)*CELL_H-inset


def stable_int(text):
    return zlib.crc32(str(text).encode("utf-8")) & 0xffffffff


def paint_segments(geo, axis, fixed, start, end, width, length, period, material_key, rng, count_key, phase=None):
    if phase is None:
        phase=rng.uniform(0.0,period)
    p=start+phase
    while p<start+length if False else p<end:
        seg_len=min(rng.uniform(length*0.72,length*1.18),end-p)
        if seg_len>0.65:
            a=p; b=p+seg_len
            if axis=="y": geo.strip_y(fixed,a,b,width,material_key,rng,count_key)
            else: geo.strip_x(fixed,a,b,width,material_key,rng,count_key)
        p += period


def build_ward_geo(wid,c,r):
    x0,x1,y0,y1=cell_bounds(c,r)
    cx,cy=(x0+x1)/2,(y0+y1)/2
    prof=profile(c,r)
    main_w=10.0 if prof["density"] in ("high","medium_high") else 8.5
    minor_w=5.0 if prof["density"] in ("high","medium_high") else 4.2
    cross_w=minor_w+3.0
    rng=random.Random(0xC4A000 + wid*7919)
    geo=SurfaceGeo()

    # Main N-S and E-W streets: edge drains sit in the outer visual verge, not in the walk band.
    main_y0,main_y1=y0+2.0,y1-2.0
    main_x0,main_x1=x0+2.0,x1-2.0
    for sign in (-1,1):
        gx=cx+sign*(main_w/2+0.34)
        paint_segments(geo,"y",gx,main_y0,main_y1,0.18,3.3,10.5,"drain",rng,"main_gutter_segments")
        gy=cy+sign*(cross_w/2+0.34)
        paint_segments(geo,"x",gy,main_x0,main_x1,0.18,3.3,10.5,"drain",rng,"main_gutter_segments")

    # Soft cart/walking wear on the central axes; these are flush surface marks, not ruts in collision geometry.
    for sign in (-1,1):
        paint_segments(geo,"y",cx+sign*0.72,cy-(y1-y0-4)/2,cy+(y1-y0-4)/2,
                      0.24,4.3,15.0,"wear",rng,"main_wear_segments")
        paint_segments(geo,"x",cy+sign*0.72,cx-(x1-x0-4)/2,cx+(x1-x0-4)/2,
                      0.24,4.3,15.0,"wear",rng,"main_wear_segments")

    # Recreate the v3 lot-grid rhythm for branch lanes. Their edge marks are placed in the
    # 0.5 m shoulder outside each walkable strip; no entrance or gate mesh is moved.
    for sx in (-1,1):
        for sy in (-1,1):
            qx0=x0+14 if sx<0 else cx+main_w/2+7
            qx1=cx-main_w/2-7 if sx<0 else x1-14
            qy0=y0+14 if sy<0 else cy+minor_w/2+7
            qy1=cy-minor_w/2-7 if sy<0 else y1-14
            qxmin,qxmax=min(qx0,qx1),max(qx0,qx1)
            qymin,qymax=min(qy0,qy1),max(qy0,qy1)
            qw,qh=qxmax-qxmin,qymax-qymin
            nx,ny=prof["nx"],prof["ny"]
            gap_x=8.5 if prof["density"]!="low" else 11.0
            gap_y=7.0 if prof["density"]!="low" else 9.5
            slot_w=(qw-gap_x*(nx-1))/nx
            slot_h=(qh-gap_y*(ny-1))/ny
            for ix in range(1,nx):
                ax=qxmin+ix*slot_w+(ix-0.5)*gap_x
                lane_w=max(2.0,gap_x-1.0)
                side=-1 if stable_int(f"{wid}-vx-{sx}-{sy}-{ix}")%2 else 1
                edge=ax+side*(lane_w/2+0.31)
                paint_segments(geo,"y",edge,qymin+1.0,qymax-1.0,0.14,2.6,14.0,
                               "drain",rng,"branch_gutter_segments")
            for iy in range(1,ny):
                ay=qymin+iy*slot_h+(iy-0.5)*gap_y
                lane_h=max(2.0,gap_y-1.0)
                side=-1 if stable_int(f"{wid}-hy-{sx}-{sy}-{iy}")%2 else 1
                edge=ay+side*(lane_h/2+0.31)
                paint_segments(geo,"x",edge,qxmin+1.0,qxmax-1.0,0.14,2.6,14.0,
                               "drain",rng,"branch_gutter_segments")

            # Select scattered flush patch-stones and compacted earth islands from lane interiors.
            for _ in range(7):
                if rng.random()<0.58 and nx>1:
                    ix=rng.randint(1,nx-1)
                    ax=qxmin+ix*slot_w+(ix-0.5)*gap_x
                    lane_w=max(2.0,gap_x-1.0)
                    px=ax+rng.uniform(-lane_w*0.24,lane_w*0.24)
                    py=rng.uniform(qymin+12.0,qymax-12.0)
                    orientation=math.pi/2
                elif ny>1:
                    iy=rng.randint(1,ny-1)
                    ay=qymin+iy*slot_h+(iy-0.5)*gap_y
                    lane_h=max(2.0,gap_y-1.0)
                    px=rng.uniform(qxmin+12.0,qxmax-12.0)
                    py=ay+rng.uniform(-lane_h*0.24,lane_h*0.24)
                    orientation=0.0
                else:
                    continue
                is_stone=rng.random()<0.28
                geo.patch(px,py,rng.uniform(0.55,1.15),rng.uniform(0.35,0.72),orientation,
                          "stone" if is_stone else "silt",rng,"flush_patch_stones" if is_stone else "earth_wear_patches")

    # A few muted repair stones sit in the broad axial street margins, away from gate openings.
    for _ in range(8):
        axis=rng.choice(("x","y"))
        if axis=="x":
            px=rng.uniform(cx-main_w*0.32,cx+main_w*0.32)
            py=rng.choice((cy-cross_w/2-1.2,cy+cross_w/2+1.2))+rng.uniform(-1.4,1.4)
        else:
            py=rng.uniform(cy-cross_w*0.28,cy+cross_w*0.28)
            px=rng.choice((cx-main_w/2-1.2,cx+main_w/2+1.2))+rng.uniform(-1.4,1.4)
        geo.patch(px,py,rng.uniform(0.65,1.25),rng.uniform(0.36,0.75),rng.uniform(-0.35,0.35),
                  "stone" if rng.random()<0.45 else "silt",rng,
                  "flush_patch_stones" if rng.random()<0.45 else "earth_wear_patches")

    return geo,{"cx":cx,"cy":cy,"main_w":main_w,"minor_w":minor_w,"cross_w":cross_w}


def mesh_from_geo(name,geo):
    mesh=bpy.data.meshes.new(name)
    for key in MAT_ORDER:
        mesh.materials.append(MATS[key])
    mesh.from_pydata(geo.verts,[],geo.faces)
    mesh.update()
    mat_index={key:i for i,key in enumerate(MAT_ORDER)}
    for poly,key in zip(mesh.polygons,geo.materials):
        poly.material_index=mat_index[key]
    mesh.update()
    return mesh


# Keep v3 frozen. The v4 visual layer is independently toggleable and grouped by ward.
root=bpy.data.collections.new("14_V4_街巷地表深化_C_game_reconstruction")
scene.collection.children.link(root)
ward_col=bpy.data.collections.new("14A_V4_108坊巷道表层合批_视觉层")
preview_col=bpy.data.collections.new("14B_V4_街景预览相机与灯光")
root.children.link(ward_col)
root.children.link(preview_col)

ward_rows=[]
with open(os.path.join(ROOT,"free_explore_108_wards.csv"),encoding="utf-8-sig",newline="") as f:
    ward_rows=list(csv.DictReader(f))
registry=[]
aggregate=Counter()
for row in sorted(ward_rows,key=lambda rr:int(rr["WardID"])):
    wid=int(row["WardID"])
    c,r=map(int,row["GridCell"].split(","))
    geo,info=build_ward_geo(wid,c,r)
    mesh=mesh_from_geo(f"V4_W{wid:03d}_street_surface_mesh",geo)
    obj=bpy.data.objects.new(f"V4_W{wid:03d}_坊巷浅沟车辙与补石_视觉层",mesh)
    ward_col.objects.link(obj)
    obj["GameID"]=f"V4D-W-{wid:03d}-STREET"
    obj["WardID"]=wid
    obj["AssetType"]="street_surface_detail_batch"
    obj["DetailTier"]="flush_visual_surface"
    obj["Collision"]="none_visual_only"
    obj["WalkabilityImpact"]="0 m reduction; all additions are near-flush visual sheets"
    obj["PreservedWalkMeshGameID"]=f"W-{wid:03d}-LANE"
    obj["Evidence"]=EVIDENCE
    obj["Confidence"]=CONFIDENCE
    obj["SourceNote"]=SOURCE_NOTE
    obj["Contents"]="segmented verge drain lines; flush wear marks; scattered flat silt/repair-stone patches"
    obj["PatchCountsJSON"]=json.dumps(dict(geo.counts),ensure_ascii=False,sort_keys=True)
    for k,v in geo.counts.items(): aggregate[k]+=v
    registry.append({"GameID":obj["GameID"],"WardID":wid,"GridCell":row["GridCell"],
                     "CenterX_m":round(info["cx"],2),"CenterY_m":round(info["cy"],2),
                     "MainAlleyWidth_m":info["main_w"],"BranchAlleyNominalWidth_m":info["minor_w"],
                     "MainGutterSegments":geo.counts["main_gutter_segments"],
                     "BranchGutterSegments":geo.counts["branch_gutter_segments"],
                     "MainWearSegments":geo.counts["main_wear_segments"],
                     "FlushStonePatches":geo.counts["flush_patch_stones"],
                     "EarthWearPatches":geo.counts["earth_wear_patches"],
                     "FaceCount":len(mesh.polygons),"Evidence":EVIDENCE,"Confidence":CONFIDENCE,
                     "Collision":"none_visual_only","WalkabilityImpact":"0 m; flush visual surface only"})
    print("V4_WARD",wid,len(mesh.polygons),json.dumps(dict(geo.counts),ensure_ascii=False),flush=True)

# A low, diagonal close-up inspection camera makes the new materials visible in Blender on open.
row55=next(row for row in ward_rows if int(row["WardID"])==55)
c55,r55=map(int,row55["GridCell"].split(","))
_,info55=build_ward_geo(55,c55,r55)
cx,cy=info55["cx"],info55["cy"]
def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
cam_data=bpy.data.cameras.new("V4_街巷路面细节检查_camera")
cam=bpy.data.objects.new("Camera_V4_街巷交叉口细节检查",cam_data)
preview_col.objects.link(cam)
cam.location=(cx-22.0,cy-22.0,7.2)
cam_data.lens=32
cam_data.clip_start=0.1
cam_data.clip_end=10000
scene.camera=cam
aim(cam,(cx+22.0,cy+19.0,2.4))
for name,location,energy,size in [
    ("V4_Street_Key",(cx-18,cy-15,24),7200,24),
    ("V4_Street_Fill",(cx+26,cy+10,19),4200,20),
    ("V4_Street_Rim",(cx+8,cy+30,21),3600,18),
]:
    ld=bpy.data.lights.new(name,"AREA")
    ld.energy=energy; ld.shape="DISK"; ld.size=size
    lo=bpy.data.objects.new(name,ld)
    preview_col.objects.link(lo)
    lo.location=location
    aim(lo,(cx,cy,2.3))

scene.render.engine="BLENDER_EEVEE"
scene.render.resolution_x=1600
scene.render.resolution_y=900
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGBA"
scene.view_settings.view_transform="Standard"
scene.view_settings.look="Medium High Contrast"
scene.view_settings.exposure=0.35
scene.view_settings.gamma=1.0
scene.render.filepath=PREVIEW
bpy.ops.render.render(write_still=True)
print("V4_PREVIEW",PREVIEW,os.path.getsize(PREVIEW),flush=True)

# Save the editable project with the close-up camera active. Existing v3 objects/IDs stay intact.
bpy.ops.object.select_all(action="DESELECT")
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_perspective="CAMERA"
            area.spaces.active.overlay.show_floor=False
            area.spaces.active.overlay.show_axis_x=False
            area.spaces.active.overlay.show_axis_y=False
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("V4_BLEND_SAVED",OUT_BLEND,os.path.getsize(OUT_BLEND),flush=True)

# Export all meshes, including the independently toggleable visual layer. No cameras/lights in GLB.
bpy.ops.object.select_all(action="DESELECT")
mesh_objects=[]
for o in scene.objects:
    if o.type=="MESH" and not o.name.startswith("比例尺_"):
        o.select_set(True)
        mesh_objects.append(o)
if not mesh_objects:
    raise RuntimeError("No mesh objects selected for export")
bpy.context.view_layer.objects.active=mesh_objects[0]
bpy.ops.export_scene.gltf(filepath=TMP_GLB,export_format="GLB",use_selection=True,
    export_cameras=False,export_lights=False,export_extras=True,
    export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,
    export_draco_position_quantization=16,export_draco_normal_quantization=10,
    export_draco_texcoord_quantization=12,export_draco_color_quantization=8,
    export_draco_generic_quantization=12)
if not os.path.exists(TMP_GLB) or os.path.getsize(TMP_GLB)<1024*1024:
    raise RuntimeError("Compressed GLB is missing or unexpectedly small")
os.replace(TMP_GLB,OUT_GLB)
print("V4_DRACO_EXPORTED",os.path.getsize(OUT_GLB),flush=True)
bpy.ops.export_scene.gltf(filepath=OUT_PLAIN,export_format="GLB",use_selection=True,
    export_cameras=False,export_lights=False,export_extras=True,
    export_draco_mesh_compression_enable=False)
if not os.path.exists(OUT_PLAIN) or os.path.getsize(OUT_PLAIN)<1024*1024:
    raise RuntimeError("Plain compatibility GLB is missing or unexpectedly small")
print("V4_PLAIN_EXPORTED",os.path.getsize(OUT_PLAIN),flush=True)

with open(REGISTRY,"w",encoding="utf-8-sig",newline="") as f:
    writer=csv.DictWriter(f,fieldnames=list(registry[0].keys()))
    writer.writeheader(); writer.writerows(registry)

with open(os.path.join(ROOT,"free_explore_manifest_v3.json"),encoding="utf-8") as f:
    manifest=json.load(f)
manifest["project"]="唐长安城自由探索地图 v4（坊巷地表深化；v3保持可回退）"
manifest["version"]="v4_streetscape_incremental"
manifest["files"]=manifest.get("files",{})
manifest["files"].update({"blend":OUT_BLEND,"glb":OUT_GLB,"glb_plain_compatibility":OUT_PLAIN,
                          "street_preview":PREVIEW,"street_detail_registry":REGISTRY})
manifest["street_surface_upgrade"]={
    "scope":"108 ward-level batched visual meshes; no changes to house geometry, courtyard layout, gates, or original walkable lane meshes",
    "ward_batches":len(registry),
    "face_count":sum(int(row["FaceCount"]) for row in registry),
    "detail_counts":dict(aggregate),
    "walkability":"All additions are near-flush visual sheets with Collision=none_visual_only; the underlying v3 walkable alley mesh and its clear width remain unchanged.",
    "evidence":"C_game_reconstruction",
    "confidence":"low",
    "note":SOURCE_NOTE,
    "export":"Draco-compressed GLB plus uncompressed compatibility GLB"
}
with open(MANIFEST,"w",encoding="utf-8") as f:
    json.dump(manifest,f,ensure_ascii=False,indent=2)

readme=f'''# 唐长安自由探索地图 v4｜坊巷地表深化\n\n本版从 v3 细节版另存生成；v3 文件保持不变，仍可回退。场景继续使用 **1 Blender 单位 = 1 米**，保留 108 坊、4,620 院落、19,183 栋坊内房屋及其 GameID。\n\n## 本轮新增\n\n- 每坊 1 个合批视觉层，共 **{len(registry)} 个坊级批次**；不逐段创建大量独立对象。\n- 主巷、十字横巷外侧的间断浅排水/沉积线；支巷外沿少量视觉线段。\n- 主巷局部双辙磨耗、支巷零星夯土磨耗和贴地补石面片。\n- 所有细节均为贴地视觉面片（约 4 mm 高差），`Collision=none_visual_only`；不移动或替换 v3 步行网格、院门、院墙、房屋或巷道净宽。Unity 内仍需单独生成碰撞、NavMesh 与 LOD。\n- 新增细节统一标注 `Evidence=C_game_reconstruction`、`Confidence=low`；它们是游戏美术推定，不是考古实测、考古复原或史实定位。\n\n## 文件\n\n- `tang_changan_free_explore_v4_streetscape.blend`：可编辑工程，打开时聚焦街巷检查视角。\n- `tang_changan_free_explore_v4_streetscape.glb`：Draco 压缩版（使用 `KHR_draco_mesh_compression`）。\n- `tang_changan_free_explore_v4_streetscape_plain.glb`：无 Draco 的兼容导入版。\n- `free_explore_manifest_v4.json`：继承 v3 清单并记录 v4 新增范围、计数、证据标签和路径。\n- `free_explore_v4_streetscape_registry.csv`：逐坊新增地表批次、面数和组件计数。\n- `tang_changan_free_explore_v4_street_preview.png`：街巷交叉口近景检查图。\n- `build_free_explore_v4_streetscape.py`：可重复运行的 Blender 构建脚本。\n\n## 边界与下一步\n\n本版没有声称每条巷沟、车辙或铺补石的位置来自考古材料。当前是可编辑的静态游戏场景；引擎中的导航网格、碰撞层、遮挡/LOD、屋顶隐藏与交互仍需在 Unity 等引擎中单独配置。\n'''
with open(README,"w",encoding="utf-8") as f:
    f.write(readme)

print("V4_COMPLETE",json.dumps({"blend":OUT_BLEND,"glb":OUT_GLB,"plain":OUT_PLAIN,
      "preview":PREVIEW,"registry":REGISTRY,"wards":len(registry),
      "detail_counts":dict(aggregate),"faces":sum(int(row["FaceCount"]) for row in registry),
      "mesh_objects_exported":len(mesh_objects)},ensure_ascii=False),flush=True)
