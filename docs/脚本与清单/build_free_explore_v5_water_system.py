import bpy
import csv
import json
import math
import os
import random
from mathutils import Vector

ROOT = "/workspace/changan_fullscale"
BASE = os.path.join(ROOT, "tang_changan_free_explore_v4_streetscape.blend")
OUT_BLEND = os.path.join(ROOT, "tang_changan_free_explore_v5_water_system.blend")
OUT_GLB = os.path.join(ROOT, "tang_changan_free_explore_v5_water_system.glb")
OUT_PLAIN = os.path.join(ROOT, "tang_changan_free_explore_v5_water_system_plain.glb")
TMP_GLB = os.path.join(ROOT, "tang_changan_free_explore_v5_water_system_draco_tmp.glb")
OVERVIEW = os.path.join(ROOT, "tang_changan_free_explore_v5_water_overview.png")
QUJIANG = os.path.join(ROOT, "tang_changan_free_explore_v5_qujiang_detail.png")
MANIFEST = os.path.join(ROOT, "free_explore_manifest_v5_water.json")
REGISTRY = os.path.join(ROOT, "free_explore_v5_water_registry.csv")
README = os.path.join(ROOT, "README_自由探索v5水系与宫墙修订.md")
print("V5_WATER_START", BASE, flush=True)
bpy.ops.wm.open_mainfile(filepath=BASE)
scene = bpy.context.scene

# Separate, toggleable visual-only additions; v4 remains untouched.
root = bpy.data.collections.new("15_V5_城内水系与墙体校准_C_game_reconstruction")
canal_col = bpy.data.collections.new("15A_V5_主要引水渠_路线示意低置信")
water_col = bpy.data.collections.new("15B_V5_曲江池与岸线_游戏重建")
label_col = bpy.data.collections.new("15C_V5_水系地图注记_不导出")
scene.collection.children.link(root)
root.children.link(canal_col)
root.children.link(water_col)
root.children.link(label_col)

WATER_COLOR = (0.035, 0.205, 0.285, 1.0)
for material in bpy.data.materials:
    if "水" in material.name:
        material.diffuse_color = WATER_COLOR
        material.use_nodes = True
        bsdf = material.node_tree.nodes.get("Principled BSDF") if material.node_tree else None
        if bsdf:
            bsdf.inputs["Base Color"].default_value = WATER_COLOR
            bsdf.inputs["Roughness"].default_value = 0.28
            bsdf.inputs["Metallic"].default_value = 0.02
        material["V5_VisualNote"] = "提高总览辨识度；无水文测绘含义"

shore = bpy.data.materials.get("V5_河岸湿土边缘") or bpy.data.materials.new("V5_河岸湿土边缘")
shore.diffuse_color = (0.32, 0.30, 0.25, 1.0)
shore.use_nodes = True
shore_bsdf = shore.node_tree.nodes.get("Principled BSDF")
if shore_bsdf:
    shore_bsdf.inputs["Base Color"].default_value = (0.32, 0.30, 0.25, 1.0)
    shore_bsdf.inputs["Roughness"].default_value = 0.92

# Archaeology describes rammed earth, not a distinctive red-brick palace wall.
outer_wall_mat = bpy.data.materials.get("外郭城墙_赭灰夯土")
palace_wall_mat = bpy.data.materials.get("宫墙_朱赭")
if palace_wall_mat:
    color = tuple(outer_wall_mat.diffuse_color) if outer_wall_mat else (0.43, 0.31, 0.24, 1.0)
    palace_wall_mat.diffuse_color = color
    palace_wall_mat.use_nodes = True
    bsdf = palace_wall_mat.node_tree.nodes.get("Principled BSDF") if palace_wall_mat.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = 0.88
    palace_wall_mat["V5_EvidenceNote"] = "大明宫宫墙为夯土；色调与外郭夯土统一，避免无来源的鲜红区分"
    palace_wall_mat["Source"] = "华商网/腾讯新闻 2021-05-08 大明宫考古访谈"

# Preserve the common south wall: it is already the north wall of the outer city.
daming = bpy.data.objects.get("大明宫_城外东北楔形宫苑_约3.74平方公里")
wall_vertices_adjusted = 0
if daming and daming.type == "MESH" and palace_wall_mat:
    # Published wall-foot widths: shared south segment ~9.8 m; E/N/W palace walls ~10.5 m.
    # The legacy game wall display used 20 m elsewhere vs 28 m for the city wall.
    # Expand only the five non-shared perimeter segments to 30 m (a subtle +7% vs 28 m),
    # and align their illustrative height to the city's 18 m game wall. Internal walls stay put.
    D_POLY = [(2363.0, 4250.0), (4037.0, 4250.0), (4037.0, 5367.0),
              (3498.0, 6506.0), (2363.0, 6506.0), (2119.0, 5380.0)]
    segments = [(Vector(D_POLY[i]), Vector(D_POLY[(i + 1) % len(D_POLY)]))
                for i in range(1, len(D_POLY))]
    wall_slot = next((i for i, m in enumerate(daming.data.materials) if m == palace_wall_mat), None)
    if wall_slot is not None:
        targets = set()
        for poly in daming.data.polygons:
            if poly.material_index != wall_slot:
                continue
            for vi in poly.vertices:
                if vi in targets:
                    continue
                v = daming.data.vertices[vi].co
                if v.z < 1.8 or v.z > 18.2:
                    continue
                p = Vector((v.x, v.y))
                candidates = []
                for a, b in segments:
                    d = b - a
                    length2 = d.length_squared
                    if length2 == 0:
                        continue
                    t = (p - a).dot(d) / length2
                    if -0.002 <= t <= 1.002:
                        q = a + max(0.0, min(1.0, t)) * d
                        delta = p - q
                        candidates.append((delta.length, delta, d.normalized()))
                if candidates:
                    dist, delta, tangent = min(candidates, key=lambda item: item[0])
                    if dist <= 10.15:
                        normal = Vector((-tangent.y, tangent.x))
                        side = 1.0 if delta.dot(normal) >= 0 else -1.0
                        v.x += normal.x * side * 5.0
                        v.y += normal.y * side * 5.0
                        if 17.98 <= v.z <= 18.02:
                            v.z += 2.0
                        targets.add(vi)
        wall_vertices_adjusted = len(targets)
        daming.data.update()
    daming["V5_WallMaterialNote"] = "夯土墙体；宫墙材质色与外郭城夯土统一"
    daming["V5_WallFootwidthSource_m"] = "shared south ~9.8; east/north/west ~10.5 (published report)"
    daming["V5_WallGameDisplayWidth_m"] = "north city wall 28; other Daming perimeter 30; illustrative, not surveyed"
    daming["V5_Evidence"] = "B_documented_rammed_earth_and_reported_wall_base_widths"
    daming["V5_Confidence"] = "medium for material/basis; game-scaled size remains illustrative"
print("V5_WALLS_ADJUSTED_VERTICES", wall_vertices_adjusted, flush=True)

EVIDENCE = "C_game_reconstruction"
CONFIDENCE = "low"
SOURCE_WATER = (
    "Route names/destinations summarized from Shi Nianhai, 'Chang'an Eight Waters' (UNESCO-HIST, 2022); "
    "the drawn centerline is a gameplay reconstruction, not archaeological georeferencing or a surveyed alignment. "
    "Do not interpret the Eight Waters as intracity rivers."
)

def add_mesh_object(name, vertices, faces, material, collection):
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj

def offset_edges(points, half_width):
    pts = [Vector((float(x), float(y))) for x, y in points]
    left, right = [], []
    for i, p in enumerate(pts):
        if i == 0:
            tangent = (pts[1] - p).normalized()
            normal = Vector((-tangent.y, tangent.x))
            miter = normal * half_width
        elif i == len(pts) - 1:
            tangent = (p - pts[i - 1]).normalized()
            normal = Vector((-tangent.y, tangent.x))
            miter = normal * half_width
        else:
            t0 = (p - pts[i - 1]).normalized()
            t1 = (pts[i + 1] - p).normalized()
            n0 = Vector((-t0.y, t0.x))
            n1 = Vector((-t1.y, t1.x))
            nsum = n0 + n1
            if nsum.length < 1e-5:
                miter = n1 * half_width
            else:
                miter_dir = nsum.normalized()
                denom = max(0.45, abs(miter_dir.dot(n1)))
                miter = miter_dir * min(half_width / denom, half_width * 2.0)
        left.append(p + miter)
        right.append(p - miter)
    return left, right

def add_channel(name, code, points, width_m, source_note=SOURCE_WATER):
    half = width_m / 2.0
    left, right = offset_edges(points, half)
    verts = [(p.x, p.y, 2.235) for p in left] + [(p.x, p.y, 2.235) for p in right]
    n = len(points)
    faces = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    water_obj = add_mesh_object(name + "_水面_示意", verts, faces,
                                bpy.data.materials.get("EX_水景_灰青") or shore, canal_col)
    water_obj["GameID"] = "WATER-CANAL-V5-" + code
    water_obj["AssetType"] = "major_canal_visual_surface"
    water_obj["Evidence"] = EVIDENCE
    water_obj["Confidence"] = CONFIDENCE
    water_obj["SourceNote"] = source_note
    water_obj["WaterWidth_m"] = width_m
    water_obj["Collision"] = "none_visual_only"
    water_obj["WalkabilityImpact"] = "0 m; visual mesh only; configure water/crossing in game engine"
    water_obj["FlowDirection"] = "schematic; not georeferenced"

    outer_l, outer_r = offset_edges(points, half + 2.5)
    bank_verts, bank_faces = [], []
    for i in range(n - 1):
        for inner_a, outer_a, outer_b, inner_b in [
            (left[i], outer_l[i], outer_l[i + 1], left[i + 1]),
            (right[i], outer_r[i], outer_r[i + 1], right[i + 1]),
        ]:
            start = len(bank_verts)
            bank_verts.extend([(inner_a.x, inner_a.y, 2.205), (outer_a.x, outer_a.y, 2.205),
                               (outer_b.x, outer_b.y, 2.205), (inner_b.x, inner_b.y, 2.205)])
            bank_faces.append((start, start + 1, start + 2, start + 3))
    bank_obj = add_mesh_object(name + "_窄岸缘_示意", bank_verts, bank_faces, shore, canal_col)
    bank_obj["GameID"] = "WATER-BANK-V5-" + code
    bank_obj["AssetType"] = "canal_bank_visual_ribbon"
    bank_obj["Evidence"] = EVIDENCE
    bank_obj["Confidence"] = CONFIDENCE
    bank_obj["SourceNote"] = "岸缘宽度与位置为游戏美术示意，不是考古岸线"
    bank_obj["Collision"] = "none_visual_only"
    length = sum((Vector(points[i + 1]) - Vector(points[i])).length for i in range(n - 1))
    return {"id": code, "name": name, "type": "canal", "path_length_m": round(length, 1),
            "water_width_m": width_m, "bank_width_each_side_m": 2.5,
            "evidence": EVIDENCE, "confidence": CONFIDENCE,
            "GameID": water_obj["GameID"]}

canals = [
    ("永安渠", "YONGAN", [(-3200,-4250),(-3650,-3700),(-4000,-3100),(-4000,-2200),(-4000,-1200),(-4000,-200),(-4000,800),(-4000,1800),(-4000,2800),(-4000,4100)], 20.0),
    ("清明渠", "QINGMING", [(-3200,-4250),(-3000,-3700),(-2700,-3116),(-2400,-2550),(-2400,-1700),(-2400,-850),(-2400,0),(-1800,700),(-1200,1250),(-600,1600),(0,1800)], 18.0),
    ("龙首渠", "LONGSHOU", [(4800,1983),(4200,1983),(3600,2050),(3000,2300),(2400,2550),(1600,2550),(800,2300),(0,2200)], 20.0),
    ("龙首渠_入大明宫东内苑支线", "LONGSHOU_DAMING_BRANCH", [(4037,4250),(4120,4450),(4160,4670),(4070,4900),(3950,5150),(3800,5400)], 16.0),
    ("黄渠_入曲江水系", "HUANGQU_INLET", [(4200,-4250),(4020,-3900),(3910,-3550),(3750,-3290),(3600,-3070)], 18.0),
    ("曲江溢流_西北方向范围示意", "QUJIANG_OVERFLOW", [(3410,-2600),(3260,-2450),(3040,-2280),(2820,-2110),(2550,-1910)], 14.0),
    ("漕渠_西市至大明宫太液池路线示意", "WEST_MARKET_TO_TAIYE", [(-4800,0),(-4000,0),(-3200,0),(-2400,0),(-2400,-850),(-1600,-1416),(0,-1416),(1600,-1416),(2400,-850),(2400,0),(2400,850),(2400,1700),(2800,2500),(3200,4227),(3600,4380),(3980,4500),(4100,5200),(3900,6000),(3500,6200)], 22.0),
]
registry = []
for name, code, points, width in canals:
    row = add_channel(name, code, points, width)
    registry.append(row)
    print("V5_CHANNEL", code, row["path_length_m"], "m", flush=True)

# Replace the tiny rectilinear game pond inside the already dedicated Qujiang garden parcel.
# The full reported historic site estimate spans occupied wards in the current 108-ward build,
# so this is a larger, irregular, within-parcel game proxy—not a claimed Tang shoreline.
pool = bpy.data.objects.get("S1002_水池")
if not pool or pool.type != "MESH":
    raise RuntimeError("Qujiang proxy S1002_水池 was not found")
old_mesh = pool.data
rng = random.Random(20261011)
pond_cx, pond_cy = 3600.0, -2833.333333
rx, ry = 320.0, 216.0
pond_points = []
for i in range(32):
    t = 2 * math.pi * i / 32
    variation = 1.0 + 0.045 * math.sin(3*t + 0.25) + 0.032 * math.cos(5*t - 0.4) + rng.uniform(-0.012,0.012)
    pond_points.append((pond_cx + rx*variation*math.cos(t), pond_cy + ry*variation*math.sin(t)))
pond_mesh = bpy.data.meshes.new("V5_曲江池不规则水面_游戏重建_mesh")
pond_mesh.from_pydata([(x,y,2.235) for x,y in pond_points], [], [tuple(range(len(pond_points)))])
for material in old_mesh.materials:
    pond_mesh.materials.append(material)
if not pond_mesh.materials:
    pond_mesh.materials.append(bpy.data.materials.get("EX_水景_灰青"))
pond_mesh.update()
pool.data = pond_mesh
if old_mesh.users == 0:
    bpy.data.meshes.remove(old_mesh)
pool.name = "S1002_曲江池水面_不规则扩充_游戏重建"
pool["GameID"] = "WATER-POND-V5-QUJIANG"
pool["AssetType"] = "large_pond_visual_proxy"
pool["Evidence"] = EVIDENCE
pool["Confidence"] = CONFIDENCE
pool["SourceNote"] = (
    "史念海文支持曲江位于郭城东南、黄渠注入并向西北附近坊溢流；大众文章报告的约1.7km×0.6km仅作背景参考。"
    "本图水面限定在既有曲江园林单元内以保留108坊，不代表唐代实测岸线或完整历史范围。"
)
pool["Collision"] = "none_visual_only"
pool["ModelProxyDimensions_m"] = "about 700 x 470; within current garden parcel"

# Draw a narrow earth-colored edge around the irregular pond; it is visual only.
shore_points = []
for x,y in pond_points:
    shore_points.append((pond_cx + (x-pond_cx)*1.025, pond_cy + (y-pond_cy)*1.025))
shore_verts = []
shore_faces = []
for i in range(len(pond_points)):
    j = (i + 1) % len(pond_points)
    start = len(shore_verts)
    shore_verts.extend([(pond_points[i][0],pond_points[i][1],2.205),
                        (shore_points[i][0],shore_points[i][1],2.205),
                        (shore_points[j][0],shore_points[j][1],2.205),
                        (pond_points[j][0],pond_points[j][1],2.205)])
    shore_faces.append((start,start+1,start+2,start+3))
pond_shore = add_mesh_object("V5_曲江池岸缘湿土带_游戏重建", shore_verts, shore_faces, shore, water_col)
pond_shore["GameID"] = "WATER-BANK-V5-QUJIANG"
pond_shore["AssetType"] = "pond_bank_visual_ribbon"
pond_shore["Evidence"] = EVIDENCE
pond_shore["Confidence"] = CONFIDENCE
pond_shore["SourceNote"] = "用地内示意岸缘；不表示考古岸线"
pond_shore["Collision"] = "none_visual_only"

# Keep the old garden pavilions at the shore; redistribute eight game trees around the edge,
# and remove only those small tree props whose origins still overlap the new water surface.
for obj_name, location in [("B-10-02-01_亭榭", (3250.0,-2690.0,2.2)),
                           ("B-10-02-02_亭榭", (3950.0,-2960.0,2.2))]:
    obj = bpy.data.objects.get(obj_name)
    if obj:
        obj.location = location

tree_objects = sorted([o for o in bpy.data.objects if o.name.startswith("S1002_园林树_")], key=lambda o:o.name)
ring_angles = [0,45,90,135,180,225,270,315]
for obj, degrees in zip(tree_objects[:8], ring_angles):
    t = math.radians(degrees)
    obj.location = (pond_cx + 361.0*math.cos(t), pond_cy + 244.0*math.sin(t), obj.location.z)
    obj["V5PlacementNote"] = "relocated to Qujiang proxy shoreline; gameplay reconstruction"
removed_trees = 0
def point_in_polygon(px, py, polygon):
    inside = False
    j = len(polygon) - 1
    for i in range(len(polygon)):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if (yi > py) != (yj > py):
            if px < (xj - xi) * (py - yi) / ((yj - yi) or 1e-9) + xi:
                inside = not inside
        j = i
    return inside
for obj in tree_objects[8:]:
    if point_in_polygon(obj.location.x, obj.location.y, pond_points):
        bpy.data.objects.remove(obj, do_unlink=True)
        removed_trees += 1
print("V5_QUJIANG", len(pond_points), "vertices; removed overlapping trees", removed_trees, flush=True)
registry.append({"id":"QUJIANG","name":"曲江池","type":"pond_proxy","path_length_m":"",
                 "water_width_m":"about 700 x 470 footprint","bank_width_each_side_m":"approx 5-8m visual rim",
                 "evidence":EVIDENCE,"confidence":CONFIDENCE,"GameID":pool["GameID"]})

# Map-only labels; these do not go into the gameplay GLBs.
label_mat = bpy.data.materials.get("V5_水系图注_墨蓝灰") or bpy.data.materials.new("V5_水系图注_墨蓝灰")
label_mat.diffuse_color = (0.055,0.085,0.10,1)
label_mat.use_nodes = True
label_bsdf = label_mat.node_tree.nodes.get("Principled BSDF")
if label_bsdf:
    label_bsdf.inputs["Base Color"].default_value = (0.055,0.085,0.10,1)
    label_bsdf.inputs["Roughness"].default_value = 0.9
for name, body, loc, size in [
    ("永安渠", "永安渠 · 线路示意", (-4280,650,145), 46),
    ("清明渠", "清明渠 · 线路示意", (-2850,420,145), 46),
    ("龙首渠", "龙首渠 · 线路示意", (2050,2150,145), 46),
    ("漕渠", "漕渠 · 西市—太液池示意", (-1750,-310,145), 42),
    ("黄渠", "黄渠—曲江水系", (3380,-2900,145), 44),
    ("太液池", "太液池", (3230,6510,145), 50),
    ("水系说明", "渠线为游戏推定，非考古测绘", (2440,4390,145), 36),
]:
    curve = bpy.data.curves.new("V5_MapLabel_"+name, "FONT")
    curve.body = body
    curve.size = size
    curve.align_x = "LEFT"
    curve.extrude = 0.0
    obj = bpy.data.objects.new("V5_地图注记_"+name, curve)
    label_col.objects.link(obj)
    obj.location = loc
    obj.data.materials.append(label_mat)
    obj["MapOnly"] = True
    obj["Evidence"] = EVIDENCE

# Move the existing Qujiang title to the center of the enlarged proxy.
qujiang_label = bpy.data.objects.get("曲江池标注")
if qujiang_label:
    qujiang_label.location.y = pond_cy - 35.0

# Overview view opens on the full map; the second image checks the southeast water landmark.
iso = bpy.data.objects.get("Camera_郭城加城外大明宫斜俯瞰")
if not iso or iso.type != "CAMERA":
    raise RuntimeError("Full city + Daming Palace overview camera missing")
scene.camera = iso
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"
scene.view_settings.exposure = 0.35
scene.render.resolution_x = 2200
scene.render.resolution_y = 1375
scene.render.filepath = OVERVIEW
bpy.ops.render.render(write_still=True)
print("V5_OVERVIEW_RENDERED", OVERVIEW, os.path.getsize(OVERVIEW), flush=True)

cam_data = bpy.data.cameras.new("Camera_V5_曲江池与黄渠复核")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 1280
cam_data.clip_start = 0.1
cam_data.clip_end = 5000
cam = bpy.data.objects.new("Camera_V5_曲江池与黄渠复核", cam_data)
label_col.objects.link(cam)
cam.location = (pond_cx, pond_cy, 1800)
cam.rotation_euler = (0.0, 0.0, 0.0)
cam.rotation_euler[0] = 0.0
cam.rotation_euler[1] = 0.0
cam.rotation_euler[2] = 0.0
# A downward-facing orthographic camera uses -Z as forward.
from mathutils import Quaternion
cam.rotation_euler = Vector((0,0,-1)).to_track_quat("-Z","Y").to_euler()
scene.camera = cam
scene.render.resolution_x = 1600
scene.render.resolution_y = 1100
scene.render.filepath = QUJIANG
bpy.ops.render.render(write_still=True)
print("V5_QUJIANG_RENDERED", QUJIANG, os.path.getsize(QUJIANG), flush=True)

scene.camera = iso
scene.render.resolution_x = 2200
scene.render.resolution_y = 1375
scene.render.filepath = OVERVIEW
scene["Version"] = "v5_water_system_incremental"
scene["WaterSystemV5"] = "Named Tang canal systems are shown as low-confidence gameplay route ribbons; the Eight Waters remain outside-city regional rivers."
scene["EvidenceNoteV5"] = "Hydrological names/destinations from Shi Nianhai; drawn centerlines are not archaeological georeferencing."
scene["DamingWallV5"] = "Rammed-earth tone harmonized; outer walls subtly scaled to 30m illustrative display thickness vs 28m north shared wall, following reported near-equal bases; heights remain game geometry."
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.overlay.show_floor = False
            area.spaces.active.overlay.show_axis_x = False
            area.spaces.active.overlay.show_axis_y = False
bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("V5_BLEND_SAVED", OUT_BLEND, os.path.getsize(OUT_BLEND), flush=True)

# Export static gameplay mesh only; camera, lights and map-only FONT labels are excluded.
bpy.ops.object.select_all(action="DESELECT")
mesh_objects = []
for obj in scene.objects:
    if obj.type == "MESH" and not obj.name.startswith("比例尺_"):
        obj.select_set(True)
        mesh_objects.append(obj)
if not mesh_objects:
    raise RuntimeError("No meshes selected for GLB export")
bpy.context.view_layer.objects.active = mesh_objects[0]
bpy.ops.export_scene.gltf(filepath=TMP_GLB, export_format="GLB", use_selection=True,
    export_cameras=False, export_lights=False, export_extras=True,
    export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
    export_draco_position_quantization=16, export_draco_normal_quantization=10,
    export_draco_texcoord_quantization=12, export_draco_color_quantization=8,
    export_draco_generic_quantization=12)
if not os.path.exists(TMP_GLB) or os.path.getsize(TMP_GLB) < 1024*1024:
    raise RuntimeError("Compressed v5 GLB is missing or unexpectedly small")
os.replace(TMP_GLB, OUT_GLB)
print("V5_DRACO_EXPORTED", os.path.getsize(OUT_GLB), flush=True)
bpy.ops.export_scene.gltf(filepath=OUT_PLAIN, export_format="GLB", use_selection=True,
    export_cameras=False, export_lights=False, export_extras=True,
    export_draco_mesh_compression_enable=False)
if not os.path.exists(OUT_PLAIN) or os.path.getsize(OUT_PLAIN) < 1024*1024:
    raise RuntimeError("Plain v5 GLB is missing or unexpectedly small")
print("V5_PLAIN_EXPORTED", os.path.getsize(OUT_PLAIN), flush=True)

registry_path = REGISTRY
with open(registry_path, "w", encoding="utf-8-sig", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=list(registry[0].keys()), extrasaction="ignore")
    writer.writeheader()
    writer.writerows(registry)

with open(os.path.join(ROOT, "free_explore_manifest_v4.json"), encoding="utf-8") as handle:
    manifest = json.load(handle)
manifest["project"] = "唐长安城自由探索地图 v5（水系补足与大明宫宫墙校准；v4保持可回退）"
manifest["version"] = "v5_water_system_incremental"
manifest.setdefault("files", {}).update({
    "blend": OUT_BLEND, "glb": OUT_GLB, "glb_plain_compatibility": OUT_PLAIN,
    "water_overview": OVERVIEW, "qujiang_detail": QUJIANG,
    "water_registry": REGISTRY,
})
manifest["water_system_v5"] = {
    "channels": [row["name"] for row in registry if row["type"] == "canal"],
    "waterway_basis": "Shi Nianhai, Chang'an Eight Waters — Han/Tang Chang'an and the Ecological Environment (UNESCO-HIST, 2022); source details are route names/destinations, not precise in-city lines.",
    "route_evidence": EVIDENCE, "route_confidence": CONFIDENCE,
    "regional_eight_waters": "not drawn inside the city",
    "qujiang_proxy": "irregular, enlarged game proxy within the existing designated Qujiang garden cell; does not represent full Tang-period shoreline or reported overall historic extent; 108 wards retained",
    "visual_collision": "All added channels, banks, and pond edges are visual-only; game collision/NavMesh and bridges require separate engine setup.",
    "removed_overlapping_qujiang_trees": removed_trees,
    "features": registry,
}
manifest["daming_wall_v5"] = {
    "basis": "Published archaeology interview reports rammed-earth walls, ~9.8 m shared south wall base and ~10.5 m E/N/W palace wall bases; brick cladding mainly at gates.",
    "visual_change": "Removed unsupported red wall color; harmonized with outer-city rammed-earth palette. Non-shared perimeter wall display thickness subtly raised from 20 to 30 m in the existing exaggerated game scale; shared north/south wall is preserved.",
    "confidence": "medium for material/build basis; model wall height and display size remain illustrative",
    "source": "https://news.qq.com/rain/a/20210508A09UZL00",
}
with open(MANIFEST, "w", encoding="utf-8") as handle:
    json.dump(manifest, handle, ensure_ascii=False, indent=2)

readme = f'''# 唐长安自由探索地图 v5｜水系补足与大明宫宫墙校准

本版以 v4 街巷深化场景为基础新增，不覆盖 v4；比例仍为 **1 Blender 单位 = 1 米**，保留原外郭城、108 坊和大明宫城外东北位置。

## 本轮修订

- 新增永安渠、清明渠、龙首渠（含大明宫东内苑支线）、黄渠—曲江水系、曲江向西北溢流示意，以及西市至太液池的漕渠路线示意。
- 曲江池水面改为不规则、较易识读的约 **700 × 470 m 游戏代理形状**，置于原有东南曲江园林单元内；池边亭榭保留并移到岸边，池内重叠树木移至岸缘或移除。
- 所有新增渠线、池岸和池面均有 `Evidence={EVIDENCE}`、`Confidence={CONFIDENCE}`、`Collision=none_visual_only` 属性，路线与岸线是游戏推定，不是考古测绘定位。
- 水渠和池塘统一采用更清楚的灰蓝色；新增水岸为独立、可关闭的 V5 集合。
- 大明宫宫墙由突兀红色改为与外郭城夯土墙协调的灰褐土色；非共用宫墙的游戏表现宽度由20m调整为30m，接近外郭北墙28m的比例，南墙共用段仍为原外郭北墙。考古访谈报告露地墙根约9.8m（共用南段）与10.5m（东、北、西段）；模型高度与显示尺寸仍是游戏表达，不是实测复原。

## 证据边界

史念海文章记述永安渠、清明渠、龙首渠、黄渠及西市至太液池漕渠的名称和大体来向/去向；并说明“八水绕长安”的河流属于城外区域水系，不是贯穿城内的八条河。新增路线中心线为了避开坊宅并让游戏总览可读而作了示意，**不能解读为逐坊、逐街道的考古精确线位**。

一篇大众历史文章给出曲江池约1.7km南北、0.6km东西的背景尺寸，但当前108坊场景的专属水院只有约0.8×0.57km；若直接铺满该尺寸会压住相邻坊宅。因此 v5 采用单元内水面代理以保留原城市布局，不声称表现完整历史岸线。若要按全历史范围复原，需要后续重排受影响坊区并另做版图版本。

## 文件

- `tang_changan_free_explore_v5_water_system.blend`：可编辑工程，打开后显示全城与东北城外大明宫斜俯视图。
- `tang_changan_free_explore_v5_water_system.glb`：Draco 压缩游戏网格。
- `tang_changan_free_explore_v5_water_system_plain.glb`：无 Draco 的兼容导入网格。
- `tang_changan_free_explore_v5_water_overview.png`：全城水系总览。
- `tang_changan_free_explore_v5_qujiang_detail.png`：曲江池与黄渠近景核对图。
- `free_explore_manifest_v5_water.json`、`free_explore_v5_water_registry.csv`：对象、证据、范围和导出清单。

## 来源

- 史念海，《长安八水——汉唐长安城与生态环境》，[中国社会科学院历史研究所相关平台](https://www.unesco-hist.org/index.php?r=article/info&id=2252)，2022-03-17。
- 《陕西文物探探探丨大明宫考古63年有哪些重要发现？》，[华商网/腾讯新闻](https://news.qq.com/rain/a/20210508A09UZL00)，2021-05-08。
- 曲江池历史尺寸背景：[曲江史话](https://www.sohu.com/a/364377836_662487)，2020-01-02（大众历史文章，仅作总体范围参考，不作为考古测绘依据）。
'''
with open(README, "w", encoding="utf-8") as handle:
    handle.write(readme)

print("V5_COMPLETE", json.dumps({
    "blend": OUT_BLEND, "glb": OUT_GLB, "plain": OUT_PLAIN,
    "overview": OVERVIEW, "qujiang_detail": QUJIANG,
    "channels": len([r for r in registry if r["type"] == "canal"]),
    "removed_overlapping_qujiang_trees": removed_trees,
    "wall_vertices_adjusted": wall_vertices_adjusted,
    "exported_mesh_objects": len(mesh_objects),
}, ensure_ascii=False), flush=True)
