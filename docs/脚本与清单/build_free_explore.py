import bpy
import csv
import json
import math
import os
import random
import re
import time
from mathutils import Vector

ROOT = "/workspace/changan_fullscale"
SOURCE_BLEND = os.path.join(ROOT, "tang_changan_fullscale_96x85km.blend")
OUTPUT_BLEND = os.path.join(ROOT, "tang_changan_free_explore_v1.blend")
OUTPUT_GLB = os.path.join(ROOT, "tang_changan_free_explore_v1.glb")
ZONE_CSV = os.path.join(ROOT, "free_explore_108_wards.csv")
HOUSE_CSV = os.path.join(ROOT, "free_explore_house_registry.csv")
MANIFEST_JSON = os.path.join(ROOT, "free_explore_manifest.json")
OVERVIEW_PNG = os.path.join(ROOT, "tang_changan_free_explore_overview.png")
WARD_PREVIEW_PNG = os.path.join(ROOT, "tang_changan_free_explore_ward_detail.png")
WALK_PREVIEW_PNG = os.path.join(ROOT, "tang_changan_free_explore_walkthrough.png")

# Historical / inferred boundary: retain the existing full-city frame; all fine-grain
# residences, internal alleys, and parcel locations generated below are game reconstruction.
X0, X1 = -4800.0, 4800.0
Y0, Y1 = -4250.0, 4250.0
GRID_COLS, GRID_ROWS = 12, 15
CELL_W = (X1 - X0) / GRID_COLS
CELL_H = (Y1 - Y0) / GRID_ROWS
WEST_MARKET_CELLS = {(c, r) for c in range(2, 4) for r in range(5, 7)}
EAST_MARKET_CELLS = {(c, r) for c in range(8, 10) for r in range(5, 7)}
MARKET_CELLS = WEST_MARKET_CELLS | EAST_MARKET_CELLS
SPECIAL_KNOWN = {(8, 9): "兴庆宫", (8, 3): "大慈恩寺与大雁塔", (10, 2): "曲江池"}


def cell_bounds(c, r, inset=0.0):
    return (X0 + c * CELL_W + inset, X0 + (c + 1) * CELL_W - inset,
            Y0 + r * CELL_H + inset, Y0 + (r + 1) * CELL_H - inset)


def cell_center(c, r):
    return (X0 + (c + 0.5) * CELL_W, Y0 + (r + 0.5) * CELL_H)


def ensure_material(name, color, roughness=0.82):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1.0)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
    return m


MATS = [
    ensure_material("EX_坊宅_夯土灰米", (0.60, 0.52, 0.42)),        # 0 wall
    ensure_material("EX_瓦顶_石墨灰", (0.22, 0.23, 0.22)),            # 1 roof gray
    ensure_material("EX_瓦顶_暖陶褐", (0.34, 0.25, 0.19)),            # 2 roof brown
    ensure_material("EX_木构_深栗", (0.22, 0.105, 0.055)),           # 3 timber
    ensure_material("EX_门窗_暗木", (0.11, 0.07, 0.05)),             # 4 door
    ensure_material("EX_石基_浅灰", (0.53, 0.50, 0.43)),              # 5 stone
    ensure_material("EX_铺地_巷土", (0.42, 0.37, 0.30)),              # 6 alley
    ensure_material("EX_铺地_院土", (0.50, 0.43, 0.34)),              # 7 court
    ensure_material("EX_市肆_布棚赭红", (0.52, 0.20, 0.12)),           # 8 awning
    ensure_material("EX_窗格_暗影", (0.075, 0.09, 0.085)),            # 9 window dark
    ensure_material("EX_园林_松柏", (0.18, 0.30, 0.19)),              # 10 tree
    ensure_material("EX_水景_灰青", (0.12, 0.31, 0.33), 0.30),        # 11 water
    ensure_material("EX_灯具_青铜灰", (0.30, 0.27, 0.21)),             # 12 prop
]
MID = {"wall": 0, "roof_gray": 1, "roof_brown": 2, "wood": 3, "door": 4,
       "stone": 5, "alley": 6, "court": 7, "awning": 8, "window": 9,
       "tree": 10, "water": 11, "prop": 12}


class MeshBuilder:
    def __init__(self):
        self.vertices, self.faces, self.material_ids = [], [], []

    def box(self, cx, cy, cz, sx, sy, sz, mat_i):
        if sx <= 0 or sy <= 0 or sz <= 0:
            return
        x0, x1 = cx - sx / 2, cx + sx / 2
        y0, y1 = cy - sy / 2, cy + sy / 2
        z0, z1 = cz - sz / 2, cz + sz / 2
        k = len(self.vertices)
        self.vertices.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                              (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
        self.faces.extend([(k, k+3, k+2, k+1), (k+4, k+5, k+6, k+7),
                           (k, k+1, k+5, k+4), (k+1, k+2, k+6, k+5),
                           (k+2, k+3, k+7, k+6), (k+3, k, k+4, k+7)])
        self.material_ids.extend([mat_i] * 6)

    def gable(self, w, d, eave_z, rise, mat_i, overhang=0.55):
        w2, d2 = w / 2 + overhang, d / 2 + overhang
        k = len(self.vertices)
        self.vertices.extend([(-w2, -d2, eave_z), (w2, -d2, eave_z),
                              (w2, d2, eave_z), (-w2, d2, eave_z),
                              (-w2, 0, eave_z + rise), (w2, 0, eave_z + rise)])
        self.faces.extend([(k, k+1, k+5, k+4), (k+4, k+5, k+2, k+3),
                           (k, k+4, k+3), (k+1, k+2, k+5)])
        self.material_ids.extend([mat_i] * 4)

    def hipped(self, w, d, eave_z, rise, mat_i, overhang=0.55):
        w2, d2 = w / 2 + overhang, d / 2 + overhang
        k = len(self.vertices)
        self.vertices.extend([(-w2, -d2, eave_z), (w2, -d2, eave_z),
                              (w2, d2, eave_z), (-w2, d2, eave_z),
                              (-w2 * 0.23, 0, eave_z + rise), (w2 * 0.23, 0, eave_z + rise)])
        self.faces.extend([(k, k+1, k+5, k+4), (k+4, k+5, k+2, k+3),
                           (k, k+3, k+4), (k+1, k+5, k+2)])
        self.material_ids.extend([mat_i] * 4)

    def cylinder(self, cx, cy, z0, radius, height, mat_i, sides=10):
        k = len(self.vertices)
        for z in (z0, z0 + height):
            for i in range(sides):
                a = 2 * math.pi * i / sides
                self.vertices.append((cx + radius * math.cos(a), cy + radius * math.sin(a), z))
        self.faces.append(tuple(k + i for i in range(sides - 1, -1, -1)))
        self.material_ids.append(mat_i)
        self.faces.append(tuple(k + sides + i for i in range(sides)))
        self.material_ids.append(mat_i)
        for i in range(sides):
            self.faces.append((k+i, k+(i+1)%sides, k+sides+(i+1)%sides, k+sides+i))
            self.material_ids.append(mat_i)

    def cone(self, cx, cy, z0, radius, height, mat_i, sides=7):
        k = len(self.vertices)
        for i in range(sides):
            a = 2 * math.pi * i / sides
            self.vertices.append((cx + radius * math.cos(a), cy + radius * math.sin(a), z0))
        self.vertices.append((cx, cy, z0 + height))
        tip = k + sides
        self.faces.append(tuple(k + i for i in range(sides - 1, -1, -1)))
        self.material_ids.append(mat_i)
        for i in range(sides):
            self.faces.append((k+i, k+(i+1)%sides, tip))
            self.material_ids.append(mat_i)

    def mesh(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        used = sorted(set(self.material_ids))
        local = {}
        for gi in used:
            local[gi] = len(mesh.materials)
            mesh.materials.append(MATS[gi])
        for poly, gi in zip(mesh.polygons, self.material_ids):
            poly.material_index = local[gi]
        mesh.update()
        return mesh

    def object(self, name, collection, location=(0, 0, 0), props=None):
        if not self.faces:
            return None
        obj = bpy.data.objects.new(name, self.mesh(name + "_Mesh"))
        obj.location = location
        collection.objects.link(obj)
        if props:
            for k, v in props.items():
                obj[k] = v
        return obj


def link_collection(name, parent):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def line_box(builder, x1, y1, x2, y2, width, height, z0, mat_i):
    if abs(y2 - y1) < 1e-6:
        builder.box((x1 + x2) / 2, y1, z0 + height / 2, abs(x2 - x1), width, height, mat_i)
    else:
        builder.box(x1, (y1 + y2) / 2, z0 + height / 2, width, abs(y2 - y1), height, mat_i)


def wall_with_opening(builder, x1, y1, x2, y2, thickness, height, z0, mat_i, opening_center, opening_width):
    horizontal = abs(y2 - y1) < 1e-6
    lo, hi = (min(x1, x2), max(x1, x2)) if horizontal else (min(y1, y2), max(y1, y2))
    left, right = max(lo, opening_center - opening_width / 2), min(hi, opening_center + opening_width / 2)
    if horizontal:
        line_box(builder, lo, y1, left, y1, thickness, height, z0, mat_i)
        line_box(builder, right, y1, hi, y1, thickness, height, z0, mat_i)
    else:
        line_box(builder, x1, lo, x1, left, thickness, height, z0, mat_i)
        line_box(builder, x1, right, x1, hi, thickness, height, z0, mat_i)


def house_template(name, width, depth, wall_h, roof_h, role, roof_material, hipped=False):
    b = MeshBuilder()
    t = 0.42
    door_w = min(width * (0.32 if role == "shop" else 0.18), 4.4 if role == "shop" else 2.6)
    door_h = min(2.8, wall_h * 0.68)
    floor_z = 0.22
    # Raised stone/plaster plinth and open interior floor.
    b.box(0, 0, 0.16, width + 0.65, depth + 0.65, 0.32, MID["stone"])
    b.box(0, 0, 0.35, width - 0.7, depth - 0.7, 0.10, MID["court"])
    # Three solid walls; the south facade is split around an open doorway.
    b.box(-width/2+t/2, 0, floor_z + wall_h/2, t, depth, wall_h, MID["wall"])
    b.box(width/2-t/2, 0, floor_z + wall_h/2, t, depth, wall_h, MID["wall"])
    b.box(0, depth/2-t/2, floor_z + wall_h/2, width, t, wall_h, MID["wall"])
    front_y = -depth/2 + t/2
    side_span = max(0.25, (width - door_w) / 2)
    b.box(-door_w/2-side_span/2, front_y, floor_z+wall_h/2, side_span, t, wall_h, MID["wall"])
    b.box(door_w/2+side_span/2, front_y, floor_z+wall_h/2, side_span, t, wall_h, MID["wall"])
    b.box(0, front_y, floor_z + door_h + (wall_h-door_h)/2, door_w, t, wall_h-door_h, MID["wall"])
    # Timber lintels, door jambs and a clear open threshold.
    b.box(0, -depth/2-0.08, floor_z+door_h+0.12, door_w+0.34, 0.18, 0.20, MID["wood"])
    for sx in (-1, 1):
        b.box(sx*(door_w/2+0.08), -depth/2-0.08, floor_z+door_h/2, 0.16, 0.18, door_h, MID["wood"])
    b.box(0, -depth/2-0.30, 0.30, door_w+0.55, 0.80, 0.25, MID["stone"])
    # Paired lattice-like window panels on street-facing side bays.
    if role not in {"service", "workshop"} and width > 8.5:
        win_w = min(1.65, width * 0.16)
        win_h = min(1.35, wall_h * 0.30)
        for sx in (-1, 1):
            wx = sx * min(width * 0.31, door_w/2 + win_w*0.72)
            wz = floor_z + wall_h * 0.53
            b.box(wx, -depth/2-0.045, wz, win_w, 0.10, win_h, MID["window"])
            for dx in (-win_w/2, win_w/2):
                b.box(wx+dx, -depth/2-0.11, wz, 0.09, 0.12, win_h+0.16, MID["wood"])
            for zz in (-win_h/2, win_h/2):
                b.box(wx, -depth/2-0.11, wz+zz, win_w+0.10, 0.12, 0.09, MID["wood"])
            for j in (-1, 0, 1):
                b.box(wx+j*win_w/4, -depth/2-0.14, wz, 0.045, 0.07, win_h*0.82, MID["wood"])
    # Exposed timber belt / eave line and simple brackets; no high-cost tile-by-tile geometry.
    b.box(0, -depth/2-0.10, floor_z+wall_h*0.80, width+0.28, 0.18, 0.24, MID["wood"])
    b.box(0,  depth/2+0.10, floor_z+wall_h*0.80, width+0.28, 0.18, 0.24, MID["wood"])
    n_brackets = max(3, min(7, int(width/3.2)))
    for i in range(n_brackets):
        x = -width*0.40 + i*(width*0.80/max(1, n_brackets-1))
        b.box(x, -depth/2-0.22, floor_z+wall_h-0.24, 0.34, 0.46, 0.55, MID["wood"])
    # Light interior partition leaves the open entry traversable while making the shell read as rooms.
    if depth > 7.5:
        b.box(0, depth*0.10, floor_z + wall_h*0.22, width*0.68, 0.22, wall_h*0.44, MID["wall"])
    if role == "shop":
        b.box(0, -depth/2-1.10, floor_z+wall_h*0.55, width*0.90, 2.10, 0.20, MID["awning"])
        b.box(0, -depth/2-0.45, 1.05, width*0.48, 0.55, 1.25, MID["wood"])
        b.box(0, -depth/2-1.60, 0.22, width*0.92, 1.05, 0.18, MID["stone"])
    if role == "workshop":
        b.box(width*0.31, -depth/2-0.26, floor_z+wall_h*0.40, width*0.20, 0.55, 0.90, MID["wood"])
    eave = floor_z + wall_h + 0.35
    if hipped:
        b.hipped(width, depth, eave, roof_h, roof_material)
    else:
        b.gable(width, depth, eave, roof_h, roof_material)
    b.box(0, 0, eave+roof_h-0.04, width*0.55, 0.28, 0.28, MID["wood"])
    # Two simplified tile-course accents reinforce roof reading at player distance.
    for side in (-1, 1):
        b.box(0, side*depth*0.23, eave+roof_h*0.43, width*0.92, 0.08, 0.11, roof_material)
    return b.mesh(name)


def tree_template():
    b = MeshBuilder()
    b.cylinder(0, 0, 0, 0.32, 2.5, MID["wood"], 7)
    b.cone(0, 0, 1.7, 2.2, 3.8, MID["tree"], 7)
    b.cone(0, 0, 3.7, 1.65, 3.2, MID["tree"], 7)
    return b.mesh("EX_共享树木低模_Mesh")


def well_template():
    b = MeshBuilder()
    b.cylinder(0, 0, 0.05, 1.15, 0.9, MID["stone"], 10)
    b.cylinder(0, 0, 0.95, 0.72, 0.10, MID["water"], 10)
    b.box(-0.92, 0, 1.85, 0.18, 0.18, 1.8, MID["wood"])
    b.box(0.92, 0, 1.85, 0.18, 0.18, 1.8, MID["wood"])
    b.box(0, 0, 2.80, 1.98, 0.18, 0.18, MID["wood"])
    return b.mesh("EX_共享井台_Mesh")


def spawn_mesh(name, mesh, collection, loc, scale=(1, 1, 1), rotation=0.0, props=None):
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.location = loc
    obj.scale = scale
    obj.rotation_euler.z = rotation
    if props:
        for k, v in props.items():
            obj[k] = v
    return obj


def classification(c, r):
    market_distance = min(abs(c-mc) + abs(r-mr) for mc, mr in MARKET_CELLS)
    if market_distance <= 2:
        return {"key": "market_edge", "label": "市坊外缘住商混合", "density": "high", "nx": 4, "ny": 3, "extra": 0.62, "tree": 0.06}
    if r >= 10 or (4 <= c <= 7 and r >= 8):
        return {"key": "palace_res", "label": "近宫官宅与大院", "density": "medium", "nx": 3, "ny": 3, "extra": 0.34, "tree": 0.15}
    if (c >= 9 and r <= 5) or (c >= 8 and r <= 3):
        return {"key": "garden_edge", "label": "寺观园林邻里", "density": "low", "nx": 3, "ny": 3, "extra": 0.24, "tree": 0.28}
    if r <= 2 or c in (0, 11):
        return {"key": "craft_edge", "label": "工坊仓院混合区", "density": "high", "nx": 4, "ny": 3, "extra": 0.78, "tree": 0.07}
    if abs(c-5.5) <= 1.5:
        return {"key": "avenue_res", "label": "中轴临街住商坊", "density": "medium_high", "nx": 4, "ny": 3, "extra": 0.46, "tree": 0.10}
    return {"key": "residential", "label": "一般里坊居住区", "density": "medium", "nx": 3, "ny": 3, "extra": 0.40, "tree": 0.16}


def zone_info(c, r):
    xb = min(2, c // 4)
    yb = 2 if r >= 10 else (1 if r >= 5 else 0)
    xname = ["西", "中", "东"][xb]
    yname = ["南", "中", "北"][yb]
    if xb == 1:
        label = f"{yname}城中轴坊群"
    else:
        label = f"{yname}城{xname}坊群"
    return f"Z{yb+1}{xb+1}", label


def create_house_templates():
    # Six geometric archetypes; each placed house remains an independent editable object.
    specs = {
        "main_small": (13.0, 10.0, 4.0, 2.0, "main", False),
        "main_medium": (17.0, 12.0, 4.6, 2.6, "main", False),
        "main_large": (22.0, 15.0, 5.3, 3.1, "main", True),
        "wing": (11.0, 8.5, 3.6, 1.8, "wing", False),
        "service": (9.0, 7.0, 3.2, 1.5, "service", False),
        "shop": (15.0, 9.0, 4.4, 2.4, "shop", False),
        "workshop": (16.0, 12.0, 4.2, 2.2, "workshop", False),
        "public_hall": (24.0, 17.0, 6.2, 3.7, "main", True),
        "pavilion": (9.0, 8.0, 3.2, 2.3, "main", True),
    }
    meshes = {}
    for key, (w, d, h, roof_h, role, hipped) in specs.items():
        for roof_i, roof_mat in enumerate((MID["roof_gray"], MID["roof_brown"])):
            meshname = f"EX_原型_{key}_{'灰瓦' if roof_i == 0 else '陶褐瓦'}"
            meshes[(key, roof_i)] = house_template(meshname, w, d, h, roof_h, role, roof_mat, hipped)
    return meshes, specs


def object_props(asset_id, asset_type, ward_id=None, comp_id=None, zone_id=None, zone_name=None,
                 role=None, width=None, depth=None, height=None):
    p = {"GameID": asset_id, "AssetType": asset_type,
         "Evidence": "C_game_reconstruction", "Confidence": "low",
         "ArchaeologicalCoordinate": False,
         "SourceNote": "坊内位置与形制为自由探索游戏推定，不是逐户考古测绘"}
    if ward_id is not None: p["WardID"] = int(ward_id)
    if comp_id is not None: p["CompoundID"] = comp_id
    if zone_id is not None: p["ZoneID"] = zone_id
    if zone_name is not None: p["ZoneName"] = zone_name
    if role is not None: p["Role"] = role
    if width is not None: p["FootprintWidth_m"] = round(float(width), 2)
    if depth is not None: p["FootprintDepth_m"] = round(float(depth), 2)
    if height is not None: p["ApproxHeight_m"] = round(float(height), 2)
    return p


def build_ward_geometry(ward, ward_col, meshes, specs, tree_mesh, well_mesh, registry, summary):
    wid, c, r = ward["ward_id"], ward["c"], ward["r"]
    x0, x1, y0, y1 = cell_bounds(c, r, inset=32)
    cx, cy = (x0+x1)/2, (y0+y1)/2
    profile = classification(c, r)
    zone_id, zone_name = zone_info(c, r)
    rng = random.Random(800000 + wid*31 + c*113 + r*67)

    marker = bpy.data.objects.new(f"坊_{wid:03d}_导航锚点_{zone_name}", None)
    ward_col.objects.link(marker)
    marker.location = (cx, cy, 2.1)
    marker.empty_display_type = 'CIRCLE'
    marker.empty_display_size = 8.0
    for k, v in {"GameID": f"W-{wid:03d}", "WardID": wid, "GridCell": f"{c},{r}",
                 "ZoneID": zone_id, "ZoneName": zone_name, "LocalType": profile["label"],
                 "DensityPreset": profile["density"], "Evidence": "C_game_reconstruction"}.items():
        marker[k] = v

    # One ward wall object, four playable gates, and a readable three-tier alley network.
    walls = MeshBuilder()
    wall_z, wall_h, wall_t = 2.05, 6.2, 3.2
    gate_w = 6.0
    wall_with_opening(walls, x0, y0, x1, y0, wall_t, wall_h, wall_z, MID["wall"], cx, gate_w)
    wall_with_opening(walls, x0, y1, x1, y1, wall_t, wall_h, wall_z, MID["wall"], cx, gate_w)
    wall_with_opening(walls, x0, y0, x0, y1, wall_t, wall_h, wall_z, MID["wall"], cy, gate_w)
    wall_with_opening(walls, x1, y0, x1, y1, wall_t, wall_h, wall_z, MID["wall"], cy, gate_w)
    # Low roofed gate piers, shaped as game-readable entry markers.
    for gx, gy, horizontal in [(cx, y0, True), (cx, y1, True), (x0, cy, False), (x1, cy, False)]:
        if horizontal:
            for dx in (-gate_w/2-2.0, gate_w/2+2.0):
                walls.box(gx+dx, gy, wall_z+wall_h+1.0, 1.2, 4.4, 2.0, MID["wood"])
            # Keep the gate cap as a compact block at the actual gate coordinate.
            walls.box(gx, gy, wall_z+wall_h+2.0, gate_w+5, 5.2, 0.7, MID["roof_brown"])
        else:
            for dy in (-gate_w/2-2.0, gate_w/2+2.0):
                walls.box(gx, gy+dy, wall_z+wall_h+1.0, 4.4, 1.2, 2.0, MID["wood"])
            walls.box(gx, gy, wall_z+wall_h+2.0, 5.2, gate_w+5, 0.7, MID["roof_brown"])
    walls.object(f"W{wid:03d}_坊墙_四门_游戏推定", ward_col,
                 location=(0, 0, 0), props={"GameID": f"W-{wid:03d}-WALL", "WardID": wid,
                 "AssetType": "ward_wall_and_gate", "Evidence": "C_game_reconstruction",
                 "Confidence": "low", "GateCount": 4, "GateClearWidth_m": gate_w})

    lanes = MeshBuilder()
    lane_z = 2.075
    # Main north-south and east-west alleys link the four gates; finer loop lanes feed the courtyards.
    main_w = 10.0 if profile["density"] in ("high", "medium_high") else 8.5
    minor_w = 5.0 if profile["density"] in ("high", "medium_high") else 4.2
    lanes.box(cx, cy, lane_z, main_w, y1-y0-4, 0.08, MID["alley"])
    lanes.box(cx, cy, lane_z, x1-x0-4, minor_w+3.0, 0.08, MID["alley"])
    # Four quadrant parcel grids. Open gaps remain continuous and aligned with the ward gates.
    bounds = []
    split_x, split_y = cx, cy
    for sx in (-1, 1):
        for sy in (-1, 1):
            qx0 = x0+14 if sx < 0 else split_x+main_w/2+7
            qx1 = split_x-main_w/2-7 if sx < 0 else x1-14
            qy0 = y0+14 if sy < 0 else split_y+minor_w/2+7
            qy1 = split_y-minor_w/2-7 if sy < 0 else y1-14
            qx_min, qx_max = min(qx0,qx1), max(qx0,qx1)
            qy_min, qy_max = min(qy0,qy1), max(qy0,qy1)
            q_w, q_h = qx_max-qx_min, qy_max-qy_min
            nx, ny = profile["nx"], profile["ny"]
            gap_x = 8.5 if profile["density"] != "low" else 11.0
            gap_y = 7.0 if profile["density"] != "low" else 9.5
            slot_w = (q_w - gap_x*(nx-1))/nx
            slot_h = (q_h - gap_y*(ny-1))/ny
            lot_w = slot_w - 2.2
            lot_h = slot_h - 2.0
            for ix in range(nx):
                for iy in range(ny):
                    lx0 = qx_min + ix*(slot_w+gap_x) + 1.1
                    ly0 = qy_min + iy*(slot_h+gap_y) + 1.0
                    lot = (lx0, lx0+lot_w, ly0, ly0+lot_h)
                    bounds.append((lot, sx, sy, ix, iy))
                    # Main north-south/east-west minor alley strips between each compound row/column.
                    if ix > 0:
                        ax = qx_min + ix*slot_w + (ix-0.5)*gap_x
                        lanes.box(ax, (qy_min+qy_max)/2, lane_z, max(2.0, gap_x-1.0), q_h, 0.07, MID["alley"])
                    if iy > 0:
                        ay = qy_min + iy*slot_h + (iy-0.5)*gap_y
                        lanes.box((qx_min+qx_max)/2, ay, lane_z, q_w, max(2.0, gap_y-1.0), 0.07, MID["alley"])
    lanes.object(f"W{wid:03d}_可步行主巷与支巷", ward_col, props={"GameID": f"W-{wid:03d}-LANE",
                 "WardID": wid, "AssetType": "walkable_alley_network", "Evidence": "C_game_reconstruction",
                 "Confidence": "low", "MainAlleyWidth_m": main_w, "BranchAlleyWidth_m": minor_w})

    courtyard_builder = MeshBuilder()
    house_count = 0
    compound_count = 0
    local_house_seq = 0
    for lot_index, (lot, sx, sy, ix, iy) in enumerate(bounds, 1):
        lx0, lx1, ly0, ly1 = lot
        px, py = (lx0+lx1)/2, (ly0+ly1)/2
        pw, ph = lx1-lx0, ly1-ly0
        comp_id = f"W{wid:03d}-C{lot_index:03d}"
        compound_count += 1
        # Each courtyard opens to a 3.2 m south gate; the rest is enclosing earthen wall.
        front_y, back_y = ly0 + ph*0.10, ly1 - ph*0.10
        side_x0, side_x1 = lx0 + pw*0.08, lx1 - pw*0.08
        open_w = 3.2
        wall_h_c = 2.4 if profile["density"] != "low" else 2.0
        wall_t_c = 0.55
        gate_center = px
        wall_with_opening(courtyard_builder, side_x0, front_y, side_x1, front_y, wall_t_c, wall_h_c, 2.08, MID["wall"], gate_center, open_w)
        line_box(courtyard_builder, side_x0, back_y, side_x1, back_y, wall_t_c, wall_h_c, 2.08, MID["wall"])
        line_box(courtyard_builder, side_x0, front_y, side_x0, back_y, wall_t_c, wall_h_c, 2.08, MID["wall"])
        line_box(courtyard_builder, side_x1, front_y, side_x1, back_y, wall_t_c, wall_h_c, 2.08, MID["wall"])
        # Low gate piers and lintel, leaving a clear player opening.
        for gx in (gate_center-open_w/2-0.55, gate_center+open_w/2+0.55):
            courtyard_builder.box(gx, front_y, 2.08+wall_h_c/2, 0.70, 0.72, wall_h_c+0.25, MID["wood"])
        courtyard_builder.box(px, front_y, 2.08+wall_h_c+0.12, open_w+1.6, 0.85, 0.24, MID["wood"])
        # Doorstep path from the alley through the gate into the open court.
        lanes.box(px, (front_y+py-ph*0.16)/2, lane_z, 2.0, max(2.0, front_y-(py-ph*0.16)), 0.045, MID["court"])

        # Houses face into their own court, so each instance has an open traversable entry.
        sub_rng = random.Random(6000000 + wid*1009 + lot_index*71)
        style_key = profile["key"]
        is_shop_court = style_key in ("market_edge", "avenue_res") and sub_rng.random() < (0.42 if style_key == "market_edge" else 0.20)
        is_work_court = style_key == "craft_edge" and sub_rng.random() < 0.58
        wealth = "high" if style_key == "palace_res" and sub_rng.random() < 0.35 else "ordinary"
        house_specs = []
        main_key = "main_large" if wealth == "high" else sub_rng.choice(["main_small", "main_medium"])
        house_specs.append((main_key, "主屋", px, py+ph*0.25, 0.0,
                            min(pw*0.36, 20.5 if wealth == "high" else 16.5), min(ph*0.25, 13.0), "main_hall"))
        # Symmetric wing rooms, with occasional missing wing to avoid cookie-cutter compounds.
        for side in (-1, 1):
            if side > 0 and sub_rng.random() < (0.18 if profile["density"] != "low" else 0.35):
                continue
            rot = math.pi/2 if side < 0 else -math.pi/2
            house_specs.append(("wing", "厢房", px+side*pw*0.31, py-ph*0.07, rot,
                                min(pw*0.19, 12.5), min(ph*0.19, 9.0), "side_room"))
        if sub_rng.random() < 0.76:
            house_specs.append(("service", "灶屋或库房", px+sub_rng.choice([-1,1])*pw*0.27,
                                py-ph*0.31, 0.0, min(pw*0.15, 9.5), min(ph*0.15, 7.2), "service_room"))
        if sub_rng.random() < profile["extra"]:
            if is_shop_court:
                house_specs.append(("shop", "临巷小铺", px, py-ph*0.32, 0.0,
                                    min(pw*0.23, 14.5), min(ph*0.18, 9.0), "shop_front"))
            elif is_work_court:
                house_specs.append(("workshop", "作坊", px+sub_rng.uniform(-pw*0.20,pw*0.20), py-ph*0.28,
                                    0.0, min(pw*0.26, 16.0), min(ph*0.20, 11.0), "workshop"))
            else:
                house_specs.append(("service", "偏屋", px+sub_rng.uniform(-pw*0.20,pw*0.20), py-ph*0.30,
                                    0.0, min(pw*0.15, 9.5), min(ph*0.14, 6.8), "service_room"))
        if is_shop_court and sub_rng.random() < 0.35:
            house_specs.append(("shop", "前店后宅铺屋", px, py-ph*0.02, 0.0,
                                min(pw*0.25, 15.0), min(ph*0.20, 9.5), "shop_front"))
        for template_key, label, hx, hy, hrot, target_w, target_d, role in house_specs:
            local_house_seq += 1
            roof_i = (local_house_seq + wid + lot_index) % 2
            mesh = meshes[(template_key, roof_i)]
            base_w, base_d, base_h, base_roof, _, _ = specs[template_key]
            scale = (max(0.65, target_w/base_w), max(0.65, target_d/base_d), 1.0)
            hid = f"H-{wid:03d}-{lot_index:03d}-{local_house_seq:02d}"
            obj = spawn_mesh(f"{hid}_{label}", mesh, ward_col, (hx, hy, 2.18), scale, hrot,
                             object_props(hid, "house_building", wid, comp_id, zone_id, zone_name,
                                          role, target_w, target_d, base_h+base_roof))
            obj["WalkableEntry"] = True
            obj["RoofStyle"] = "hipped_game_variant" if template_key == "main_large" else "gable_game_variant"
            obj["OwnerClassPreset"] = wealth
            house_count += 1
            registry.append({"GameID": hid, "WardID": wid, "CompoundID": comp_id, "ZoneID": zone_id,
                             "ZoneName": zone_name, "GridCell": f"{c},{r}", "Type": role, "Name": label,
                             "X_m": round(hx,2), "Y_m": round(hy,2), "Width_m": round(target_w,2),
                             "Depth_m": round(target_d,2), "ApproxHeight_m": round(base_h+base_roof,2),
                             "RoofStyle": obj["RoofStyle"], "Evidence": "C_game_reconstruction",
                             "Confidence": "low", "WalkableEntry": "yes; add engine collision/navmesh"})
        # Small shared mesh instances add navigation clues without multiplying mesh datablocks.
        if sub_rng.random() < profile["tree"]:
            tid = f"T-{wid:03d}-{lot_index:03d}"
            spawn_mesh(f"{tid}_院树", tree_mesh, ward_col,
                       (px+sub_rng.uniform(-pw*0.2,pw*0.2), py+sub_rng.uniform(-ph*0.10,ph*0.10), 2.10),
                       (sub_rng.uniform(1.1,1.6),)*3, 0,
                       object_props(tid, "courtyard_tree", wid, comp_id, zone_id, zone_name, "tree"))
        if lot_index % (6 if profile["density"] in ("high", "medium_high") else 5) == 0:
            qid = f"Q-{wid:03d}-{lot_index:03d}"
            spawn_mesh(f"{qid}_井台", well_mesh, ward_col, (px, py+ph*0.02, 2.12),
                       (1,1,1), 0, object_props(qid, "courtyard_well", wid, comp_id, zone_id, zone_name, "well"))

    courtyard_builder.object(f"W{wid:03d}_独立院落围墙与院门", ward_col,
                             props={"GameID": f"W-{wid:03d}-COURTS", "WardID": wid,
                                    "AssetType": "courtyard_walls", "CompoundCount": compound_count,
                                    "Evidence": "C_game_reconstruction", "Confidence": "low"})
    summary.append({"WardID": wid, "GridCell": f"{c},{r}", "Column": c+1, "Row": r+1,
                    "ZoneID": zone_id, "Region": zone_name, "LocalType": profile["label"],
                    "DensityPreset": profile["density"], "Area_m2": round((x1-x0)*(y1-y0),2),
                    "CourtyardCount": compound_count, "HouseCount": house_count,
                    "X_center_m": round(cx,2), "Y_center_m": round(cy,2),
                    "Evidence": "C_game_reconstruction", "Confidence": "low"})


def build_market(cell_set, market_name, collection, meshes, specs, house_registry, seed):
    rng = random.Random(seed)
    x0 = min(X0+c*CELL_W for c,r in cell_set)+16
    x1 = max(X0+(c+1)*CELL_W for c,r in cell_set)-16
    y0 = min(Y0+r*CELL_H for c,r in cell_set)+16
    y1 = max(Y0+(r+1)*CELL_H for c,r in cell_set)-16
    cx, cy = (x0+x1)/2, (y0+y1)/2
    b = MeshBuilder()
    wall_with_opening(b, x0,y0,x1,y0,7,6.8,2.05,MID["wall"],cx,34)
    wall_with_opening(b, x0,y1,x1,y1,7,6.8,2.05,MID["wall"],cx,34)
    wall_with_opening(b, x0,y0,x0,y1,7,6.8,2.05,MID["wall"],cy,30)
    wall_with_opening(b, x1,y0,x1,y1,7,6.8,2.05,MID["wall"],cy,30)
    b.box(cx,cy,2.13,20,y1-y0-22,0.10,MID["alley"])
    b.box(cx,cy,2.13,x1-x0-22,18,0.10,MID["alley"])
    b.box(cx,cy,2.16,120,100,0.16,MID["stone"])
    b.cylinder(cx,cy,2.24,8,0.32,MID["water"],12)
    b.object(f"{market_name}_市界_门洞_十字巷", collection,
             props={"AssetType":"market_frame", "MarketName":market_name,
                    "Evidence":"C_game_reconstruction", "Confidence":"low"})
    nx, ny = 15, 8
    sx, sy = (x1-x0-120)/nx, (y1-y0-100)/ny
    count = 0
    for ix in range(nx):
        for iy in range(ny):
            px, py = x0+60+(ix+0.5)*sx, y0+50+(iy+0.5)*sy
            if abs(px-cx)<95 or abs(py-cy)<75:
                continue
            count += 1
            template_key = "shop" if rng.random() < 0.76 else "workshop"
            roof_i = (ix+iy+seed) % 2
            w, d, h, rh, _, _ = specs[template_key]
            target_w = min(19.5, sx*rng.uniform(0.28,0.43))
            target_d = min(14.0, sy*rng.uniform(0.30,0.52))
            hid = f"{market_name[:1]}S-{ix:02d}-{iy:02d}"
            mesh = meshes[(template_key, roof_i)]
            props = object_props(hid,"market_shop",zone_id="MARKET",zone_name=market_name,
                                 role="shopfront_open",width=target_w,depth=target_d,height=h+rh)
            props["MarketName"] = market_name
            props["WalkableEntry"] = True
            spawn_mesh(f"{hid}_{'临街铺' if template_key=='shop' else '作坊铺'}",mesh,collection,
                       (px,py,2.20),(target_w/w,target_d/d,1.0),0,props)
            house_registry.append({"GameID":hid,"WardID":"market","CompoundID":"market_row",
                                   "ZoneID":"MARKET","ZoneName":market_name,"GridCell":"market",
                                   "Type":"market_shop","Name":"沿街商铺","X_m":round(px,2),"Y_m":round(py,2),
                                   "Width_m":round(target_w,2),"Depth_m":round(target_d,2),
                                   "ApproxHeight_m":round(h+rh,2),"RoofStyle":"gable_game_variant",
                                   "Evidence":"C_game_reconstruction","Confidence":"low",
                                   "WalkableEntry":"yes; add engine collision/navmesh"})
    # Scattered awning stalls at the market lanes, as separate walkable game assets.
    stall_mesh = meshes[("shop", 0)]
    for i in range(28):
        px = rng.uniform(x0+45,x1-45); py = rng.uniform(y0+42,y1-42)
        if abs(px-cx)<120 or abs(py-cy)<100:
            continue
        sid = f"{market_name[:1]}T-{i+1:03d}"
        spawn_mesh(f"{sid}_市集临时棚",stall_mesh,collection,(px,py,2.20),(0.62,0.58,0.74),
                   rng.choice([0,math.pi/2]),object_props(sid,"market_stall",zone_id="MARKET",zone_name=market_name,role="stall"))
    return count


def build_special_sites(specs_in, parent, meshes, specs, tree_mesh, registry):
    site_buildings = 0
    used_cells = set()
    for index, site in enumerate(sorted(specs_in, key=lambda d:(d["r"],d["c"])), 1):
        c, r, role, old_name = site["c"], site["r"], site["role"], site["name"]
        cell = (c,r)
        if cell in used_cells: continue
        used_cells.add(cell)
        label = SPECIAL_KNOWN.get(cell, old_name.split("_Mesh")[0].replace("_示意", "").replace("_概念布局", ""))
        if not label or label.startswith("公共用地"):
            label = {"temple":"寺观院落","garden":"园林水院","civic":"官署与仓院","open_court":"公共广场","palace":"宫苑院落","pagoda":"寺院塔院"}.get(role,"公共地块")
        site_col = link_collection(f"地块_{c:02d}_{r:02d}_{label}_细化推定", parent)
        x0,x1,y0,y1 = cell_bounds(c,r,inset=34)
        cx,cy = (x0+x1)/2,(y0+y1)/2
        rng = random.Random(909000+c*313+r*197)
        b = MeshBuilder()
        # Interior path loop, court floor, and site edge with gates.
        b.box(cx,cy,2.09,x1-x0-18,y1-y0-18,0.08,MID["court"])
        b.box(cx,cy,2.16,6.5,y1-y0-24,0.08,MID["stone"])
        b.box(cx,cy,2.16,x1-x0-24,6.5,0.08,MID["stone"])
        for name, a, d, coord, center in [("south",x0,x1,y0,cx),("north",x0,x1,y1,cx),
                                          ("west",y0,y1,x0,cy),("east",y0,y1,x1,cy)]:
            if name in ("south","north"):
                wall_with_opening(b,a,coord,d,coord,4.0,3.7,2.08,MID["wall"],center,18)
            else:
                wall_with_opening(b,coord,a,coord,d,4.0,3.7,2.08,MID["wall"],center,18)
        b.object(f"S{c:02d}{r:02d}_地块围墙与路径",site_col,
                 props={"GameID":f"S-{c:02d}-{r:02d}","GridCell":f"{c},{r}","AreaRole":role,
                        "Evidence":"C_game_reconstruction","Confidence":"low"})
        placements = []
        if role == "garden":
            # Game-readable ponds and pavilions; positions are conceptual, not archaeological.
            b2 = MeshBuilder(); b2.box(cx+x0*0.0+65,cy+45,2.18,165,90,0.12,MID["water"])
            b2.box(cx-90,cy-90,2.18,85,58,0.12,MID["water"])
            b2.object(f"S{c:02d}{r:02d}_水池",site_col,props={"AssetType":"pond","Evidence":"C_game_reconstruction"})
            placements.extend([("pavilion",cx-180,cy+155,"亭榭"),("pavilion",cx+175,cy-145,"亭榭")])
            for i in range(18):
                tx=rng.uniform(x0+60,x1-60); ty=rng.uniform(y0+55,y1-55)
                spawn_mesh(f"S{c:02d}{r:02d}_园林树_{i+1:02d}",tree_mesh,site_col,(tx,ty,2.1),
                           (rng.uniform(1.3,2.0),)*3,0,object_props(f"ST-{c:02d}-{r:02d}-{i+1:02d}","garden_tree",zone_id="CIVIC",zone_name=label,role="tree"))
        elif role == "pagoda" or cell == (8,3):
            placements.extend([("public_hall",cx,cy-125,"寺院前殿"),("pavilion",cx-140,cy-45,"配殿"),("pavilion",cx+140,cy-45,"配殿")])
            # Seven stepped tiers, kept as independent objects to allow gameplay/visual edits.
            for level in range(7):
                size = 25.0*(0.80**level)
                base = MeshBuilder()
                base.box(0,0,0.30,size,size,0.60,MID["wall"])
                base.hipped(size+5,size+5,0.60,3.5*(0.88**level),MID["roof_brown"],0.5)
                base.box(0,0,4.2*(0.88**level),size*0.46,0.22,0.22,MID["wood"])
                obj = bpy.data.objects.new(f"S{c:02d}{r:02d}_塔身第{level+1}层",base.mesh(f"PagodaTier_{c}_{r}_{level}"))
                site_col.objects.link(obj); obj.location=(cx+115,cy+85,2.25+level*7.5)
                obj["GameID"]=f"PAGODA-{c:02d}-{r:02d}-L{level+1}"; obj["AssetType"]="pagoda_tier"
                obj["Evidence"]="C_game_reconstruction"; obj["Confidence"]="low"
            sp = MeshBuilder(); sp.cone(0,0,0,2.0,15.0,MID["prop"],8)
            obj=sp.object(f"S{c:02d}{r:02d}_塔刹",site_col,(cx+115,cy+85,55.0),{"AssetType":"pagoda_finial","Evidence":"C_game_reconstruction"})
        elif role == "palace":
            placements.extend([("public_hall",cx,cy+95,"宫苑正殿"),("main_large",cx-165,cy-55,"宫苑配殿"),
                               ("main_large",cx+165,cy-55,"宫苑配殿"),("service",cx,cy-175,"后勤偏屋")])
            b3=MeshBuilder(); b3.box(cx+125,cy+160,2.18,110,65,0.12,MID["water"])
            b3.object(f"S{c:02d}{r:02d}_宫苑水池",site_col,props={"AssetType":"pond","Evidence":"C_game_reconstruction"})
        elif role == "civic":
            placements.extend([("public_hall",cx-145,cy+95,"官署厅堂"),("main_medium",cx+10,cy+95,"官署偏厅"),
                               ("main_small",cx+160,cy+95,"官署廊屋"),("service",cx-65,cy-95,"档房"),
                               ("service",cx+80,cy-95,"库房")])
        elif role == "open_court":
            placements.extend([("pavilion",cx-165,cy+115,"亭榭"),("service",cx+140,cy-110,"守院小屋")])
        else:
            placements.extend([("public_hall",cx,cy+80,"寺观主殿"),("pavilion",cx-155,cy-95,"配殿"),
                               ("pavilion",cx+155,cy-95,"配殿"),("service",cx,cy-185,"僧房或库屋")])
        for j,(template_key,px,py,bname) in enumerate(placements,1):
            roof_i=(index+j)%2; mesh=meshes[(template_key,roof_i)]
            w,d,h,rh,_,_=specs[template_key]
            scale=(1.1 if template_key in ("public_hall","main_large") else 0.9,
                   0.95,1.0)
            bid=f"B-{c:02d}-{r:02d}-{j:02d}"
            obj=spawn_mesh(f"{bid}_{bname}",mesh,site_col,(px,py,2.2),scale,0,
                           object_props(bid,"civic_building",None,None,"CIVIC",label,bname,w*scale[0],d*scale[1],h+rh))
            registry.append({"GameID":bid,"WardID":"civic","CompoundID":f"S-{c:02d}-{r:02d}",
                             "ZoneID":"CIVIC","ZoneName":label,"GridCell":f"{c},{r}","Type":"civic_building",
                             "Name":bname,"X_m":round(px,2),"Y_m":round(py,2),"Width_m":round(w*scale[0],2),
                             "Depth_m":round(d*scale[1],2),"ApproxHeight_m":round(h+rh,2),
                             "RoofStyle":"hipped_or_gable_game_variant","Evidence":"C_game_reconstruction",
                             "Confidence":"low","WalkableEntry":"yes; add engine collision/navmesh"})
            site_buildings += 1
    return site_buildings


def create_camera(name, location, target, ortho=None, lens=52):
    cam_data=bpy.data.cameras.new(name)
    if ortho:
        cam_data.type='ORTHO'; cam_data.ortho_scale=ortho
    else:
        cam_data.type='PERSP'; cam_data.lens=lens
    cam_data.clip_start=0.1; cam_data.clip_end=30000
    obj=bpy.data.objects.new(name,cam_data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location=location
    obj.rotation_euler=(Vector(target)-Vector(location)).to_track_quat('-Z','Y').to_euler()
    return obj


start=time.time()
print("OPEN_SOURCE",SOURCE_BLEND,flush=True)
bpy.ops.wm.open_mainfile(filepath=SOURCE_BLEND)
scene=bpy.context.scene
root=scene.collection

# Opening a .blend replaces Blender's datablocks, so create the new palette only afterwards.
MATS = [
    ensure_material("EX_坊宅_夯土灰米", (0.60, 0.52, 0.42)),
    ensure_material("EX_瓦顶_石墨灰", (0.22, 0.23, 0.22)),
    ensure_material("EX_瓦顶_暖陶褐", (0.34, 0.25, 0.19)),
    ensure_material("EX_木构_深栗", (0.22, 0.105, 0.055)),
    ensure_material("EX_门窗_暗木", (0.11, 0.07, 0.05)),
    ensure_material("EX_石基_浅灰", (0.53, 0.50, 0.43)),
    ensure_material("EX_铺地_巷土", (0.42, 0.37, 0.30)),
    ensure_material("EX_铺地_院土", (0.50, 0.43, 0.34)),
    ensure_material("EX_市肆_布棚赭红", (0.52, 0.20, 0.12)),
    ensure_material("EX_窗格_暗影", (0.075, 0.09, 0.085)),
    ensure_material("EX_园林_松柏", (0.18, 0.30, 0.19)),
    ensure_material("EX_水景_灰青", (0.12, 0.31, 0.33), 0.30),
    ensure_material("EX_灯具_青铜灰", (0.30, 0.27, 0.21)),
]

# Capture all parcel metadata before replacing coarse, merged ward/market/civic proxies.
old_ward_col=bpy.data.collections.get("06_108坊_院落巷道游戏填充")
ward_specs=[]
if old_ward_col:
    for o in list(old_ward_col.objects):
        if o.type=='MESH' and "WardID" in o:
            try:
                cell=str(o.get("GridCell","0,0")).split(",")
                ward_specs.append({"ward_id":int(o["WardID"]),"c":int(cell[0]),"r":int(cell[1])})
            except Exception:
                pass
market_old=bpy.data.collections.get("05_东市与西市_游戏填充")
if market_old:
    for o in list(market_old.objects):
        bpy.data.objects.remove(o,do_unlink=True)
civic_old=bpy.data.collections.get("07_园林寺院与公共用地_推定布局")
site_specs=[]
if civic_old:
    for o in list(civic_old.objects):
        if o.type=='MESH' and "GridCell" in o:
            try:
                cell=str(o["GridCell"]).split(",")
                site_specs.append({"c":int(cell[0]),"r":int(cell[1]),"role":str(o.get("AreaRole","temple")),"name":o.name})
            except Exception:
                pass
    for o in list(civic_old.objects):
        bpy.data.objects.remove(o,do_unlink=True)
if len(ward_specs)!=108:
    raise RuntimeError(f"Expected 108 ward parcels from source, found {len(ward_specs)}")
if len(site_specs)!=40:
    raise RuntimeError(f"Expected 40 special/civic parcels from source, found {len(site_specs)}")
if old_ward_col:
    bpy.data.collections.remove(old_ward_col)

# Lift the existing arterial street mesh above the ground plane, without changing its footprint.
for colname in ("02_城市骨架_11南北街_14东西街_朱雀大街",):
    col=bpy.data.collections.get(colname)
    if col:
        for obj in col.objects:
            if obj.type=='MESH' and "主路网" in obj.name:
                obj.location.z += 1.88

explore=link_collection("10_自由探索细化_逐坊逐屋_游戏推定",root)
ward_root=link_collection("108坊_每坊独立院落与房屋ID",explore)
market_root=link_collection("东市西市_逐铺与街巷",explore)
civic_root=link_collection("寺观园林官署_分件地块",explore)
mesh_templates, template_specs=create_house_templates()
tree_mesh=tree_template(); well_mesh=well_template()

ward_specs=sorted(ward_specs,key=lambda d:d["ward_id"])
ward_summary=[]; house_registry=[]
zone_cols={}
for ward in ward_specs:
    zone_id,zone_name=zone_info(ward["c"],ward["r"])
    if zone_id not in zone_cols:
        region=link_collection(f"{zone_id}_{zone_name}",ward_root)
        region["ZoneID"]=zone_id; region["RegionName"]=zone_name
        region["Evidence"]="C_game_reconstruction"
        zone_cols[zone_id]=region
    ward_col=link_collection(f"坊_{ward['ward_id']:03d}_网格{ward['c']+1:02d}-{ward['r']+1:02d}",zone_cols[zone_id])
    ward_col["WardID"]=ward["ward_id"]; ward_col["GridCell"]=f"{ward['c']},{ward['r']}"
    ward_col["Evidence"]="C_game_reconstruction"; ward_col["Confidence"]="low"
    build_ward_geometry(ward,ward_col,mesh_templates,template_specs,tree_mesh,well_mesh,house_registry,ward_summary)
    if ward["ward_id"] % 12 == 0:
        print("WARD_PROGRESS",ward["ward_id"],"/108","houses",sum(x["HouseCount"] for x in ward_summary),flush=True)

market_shops=0
west_col=link_collection("西市_逐铺住宅与市集棚",market_root)
east_col=link_collection("东市_逐铺住宅与市集棚",market_root)
market_shops+=build_market(WEST_MARKET_CELLS,"西市",west_col,mesh_templates,template_specs,house_registry,7101)
market_shops+=build_market(EAST_MARKET_CELLS,"东市",east_col,mesh_templates,template_specs,house_registry,7102)
site_buildings=build_special_sites(site_specs,civic_root,mesh_templates,template_specs,tree_mesh,house_registry)

# Added eye-level and ward-scale cameras for inspection; keep the full-city camera as the default.
ward_focus=next((w for w in ward_specs if classification(w["c"],w["r"])["key"]=="market_edge"),ward_specs[len(ward_specs)//2])
fx0,fx1,fy0,fy1=cell_bounds(ward_focus["c"],ward_focus["r"],inset=32)
fcx,fcy=(fx0+fx1)/2,(fy0+fy1)/2
ward_cam=create_camera("Camera_自由探索坊区细化鸟瞰",(fcx-390,fcy-520,570),(fcx,fcy,2.2),ortho=920)
walk_cam=create_camera("Camera_坊内步行高度巷道视角",(fcx-14,fcy-110,8),(fcx+12,fcy+60,5),ortho=None,lens=47)
iso_cam=bpy.data.objects.get("Camera_郭城加城外大明宫斜俯瞰") or bpy.data.objects.get("Camera_全城正射带标注")
if iso_cam:
    scene.camera=iso_cam

# Project audit metadata and road hierarchy.
scene["DetailTier"]="Free-roam district / courtyard / individual-house instances"
scene["FineGrainEvidence"]="All ward-interior lanes, courtyard parcels, house positions and many site interiors are game reconstruction, not surveyed coordinates"
scene["WardCount"]="108 unique editable ward collections"
scene["HouseIdentity"]="Each generated building object has unique GameID, WardID, CompoundID, ZoneID, Evidence and Confidence properties"
scene["Walkability"]="Open door thresholds and continuous ward alleys are modeled; game-engine collisions/navmesh must be generated after import"
scene["PrimaryRouteHierarchy"]="City avenues > ward gates > 8.5–10m ward main alley > 4.2–5m branch lanes > courtyard gates > open building thresholds"

# Write auditable per-ward and per-building registries.
with open(ZONE_CSV,"w",newline="",encoding="utf-8-sig") as f:
    fields=list(ward_summary[0].keys())
    w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(ward_summary)
with open(HOUSE_CSV,"w",newline="",encoding="utf-8-sig") as f:
    fields=list(house_registry[0].keys())
    w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(house_registry)

# Save a complete editable scene before expensive export and image rendering.
bpy.ops.object.select_all(action='DESELECT')
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_floor=False
            area.spaces.active.overlay.show_axis_x=False
            area.spaces.active.overlay.show_axis_y=False
scene.camera=iso_cam if iso_cam else ward_cam
bpy.ops.wm.save_as_mainfile(filepath=OUTPUT_BLEND)
print("SAVED_BLEND_PRE_EXPORT",OUTPUT_BLEND,flush=True)

# Blender static scene export: shared mesh archetypes plus individually named/identified nodes.
bpy.ops.object.select_all(action='DESELECT')
mesh_objects=[]
for obj in scene.objects:
    if obj.type=='MESH' and not obj.name.startswith("比例尺_"):
        obj.select_set(True); mesh_objects.append(obj)
if mesh_objects:
    bpy.context.view_layer.objects.active=mesh_objects[0]
    print("EXPORT_START",len(mesh_objects),"MESH_OBJECTS",flush=True)
    bpy.ops.export_scene.gltf(filepath=OUTPUT_GLB,export_format='GLB',use_selection=True,
                              export_cameras=False,export_lights=False,export_yup=True,
                              export_extras=True)
    print("EXPORTED_GLB",OUTPUT_GLB,flush=True)

# Render the updated global overview and two human-scale inspection frames.
try:
    scene.render.engine='BLENDER_EEVEE_NEXT'
except TypeError:
    scene.render.engine='BLENDER_EEVEE'
scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGBA'
scene.render.resolution_percentage=100
scene.view_settings.view_transform='Standard'
scene.view_settings.look='Medium High Contrast'
scene.camera=iso_cam if iso_cam else ward_cam
scene.render.resolution_x=2200; scene.render.resolution_y=1375
scene.render.filepath=OVERVIEW_PNG
bpy.ops.render.render(write_still=True)
print("RENDERED_OVERVIEW",OVERVIEW_PNG,flush=True)
scene.camera=ward_cam
scene.render.resolution_x=1700; scene.render.resolution_y=1450
scene.render.filepath=WARD_PREVIEW_PNG
bpy.ops.render.render(write_still=True)
print("RENDERED_WARD",WARD_PREVIEW_PNG,flush=True)
scene.camera=walk_cam
scene.render.resolution_x=1600; scene.render.resolution_y=900
scene.render.filepath=WALK_PREVIEW_PNG
bpy.ops.render.render(write_still=True)
print("RENDERED_WALK",WALK_PREVIEW_PNG,flush=True)
scene.camera=iso_cam if iso_cam else ward_cam
scene.render.resolution_x=2200; scene.render.resolution_y=1375

# Full machine-readable manifest.
manifest={"project":"唐长安城全尺度自由探索地图 v1",
          "scale":"1 Blender Unit = 1 m", "city_footprint_m":[9600,8500],
          "wards":len(ward_summary), "macro_regions":len(zone_cols),
          "house_objects":len(house_registry), "market_shop_objects":market_shops,
          "special_site_buildings":site_buildings, "house_archetype_meshes":len(mesh_templates),
          "per_ward":ward_summary,
          "evidence_policy":"City-scale framework retains source project's A/B anchors. All intra-ward lanes, individual house positions, compound walls, and most non-excavated site interiors are C-level game reconstruction; no individual house coordinate is presented as surveyed fact.",
          "walkability":"Continuous entry gates and alleys plus open house thresholds are modeled. Collision mesh and navmesh remain engine-side integration work.",
          "files":{"blend":OUTPUT_BLEND,"glb":OUTPUT_GLB,"ward_csv":ZONE_CSV,"house_csv":HOUSE_CSV}}
with open(MANIFEST_JSON,"w",encoding="utf-8") as f:
    json.dump(manifest,f,ensure_ascii=False,indent=2)

# Open the full-city camera in the saved project and leave detail collections expanded/collapsible.
bpy.ops.object.select_all(action='DESELECT')
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_floor=False
            area.spaces.active.overlay.show_axis_x=False
            area.spaces.active.overlay.show_axis_y=False
scene.render.filepath=OVERVIEW_PNG
bpy.ops.wm.save_as_mainfile(filepath=OUTPUT_BLEND)
print("SAVED_BLEND",OUTPUT_BLEND,flush=True)
print("SUMMARY wards",len(ward_summary),"houses",len(house_registry),"market_shops",market_shops,
      "special_buildings",site_buildings,"mesh_objects",len(mesh_objects),"elapsed_s",round(time.time()-start,1),flush=True)
