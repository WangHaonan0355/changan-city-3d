import bpy
import csv
import json
import math
import os
import random
import time
import zlib
from collections import defaultdict, Counter
from mathutils import Vector

ROOT = "/workspace/changan_fullscale"
BASE = os.path.join(ROOT, "tang_changan_free_explore_v2_open_assets.blend")
OUT_BLEND = os.path.join(ROOT, "tang_changan_free_explore_v3_detail.blend")
OUT_GLB = os.path.join(ROOT, "tang_changan_free_explore_v3_detail.glb")
PREVIEW_COURT = os.path.join(ROOT, "tang_changan_free_explore_v3_courtyard_detail.png")
PREVIEW_MARKET = os.path.join(ROOT, "tang_changan_free_explore_v3_market_detail.png")
REGISTRY = os.path.join(ROOT, "free_explore_v3_detail_registry.csv")
MANIFEST = os.path.join(ROOT, "free_explore_manifest_v3.json")
REPORT = os.path.join(ROOT, "README_自由探索v3细节深化.md")

print("V3_DETAIL_START", BASE, flush=True)
bpy.ops.wm.open_mainfile(filepath=BASE)
scene = bpy.context.scene

# Every added house/courtyard placement remains a game reconstruction, not an archaeological coordinate.
EVIDENCE = "C_game_reconstruction"
CONFIDENCE = "low"
SOURCE_NOTE = "该构件为自由探索地图美术细节推定，不是逐户考古测绘或断代实证"

SPECS = {
    "main_small": (13.0, 10.0, 4.0, 2.0, "main", False),
    "main_medium": (17.0, 12.0, 4.6, 2.6, "main", False),
    "main_large": (22.0, 15.0, 5.3, 3.1, "main", True),
    "wing": (11.0, 8.5, 3.6, 1.8, "wing", False),
    "service": (9.0, 7.0, 3.2, 1.5, "service", False),
    "shop": (15.0, 9.0, 4.4, 2.4, "shop", False),
    "workshop": (16.0, 12.0, 4.2, 2.2, "workshop", False),
}


def material(name, color, roughness=0.82, metallic=0.0):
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
    "roof_shadow": material("V3_瓦垄与瓦缝_阴影", (0.115, 0.13, 0.13)),
    "roof_warm": material("V3_瓦当脊筒_陶褐", (0.25, 0.16, 0.105)),
    "roof_gray": material("V3_瓦当脊筒_灰陶", (0.16, 0.17, 0.165)),
    "wood": material("V3_檐椽与门板_深栗木", (0.145, 0.065, 0.032)),
    "wood_light": material("V3_木构磨亮边", (0.27, 0.13, 0.065)),
    "metal": material("V3_门环与铺首_青铜", (0.27, 0.22, 0.13), 0.44, 0.38),
    "stone": material("V3_院落踏石_砂岩", (0.43, 0.40, 0.34)),
    "stone_light": material("V3_院墙压顶_浅石", (0.54, 0.50, 0.42)),
    "clay_dark": material("V3_院落陶器_灰青陶", (0.18, 0.28, 0.28)),
    "clay_warm": material("V3_院落陶器_赭褐陶", (0.31, 0.18, 0.105)),
    "clay_lip": material("V3_陶器口沿_深色", (0.105, 0.12, 0.11)),
    "basket": material("V3_竹筐与货篮_麻黄", (0.48, 0.34, 0.18)),
    "awning_light": material("V3_市肆棚布_浅麻", (0.72, 0.58, 0.37)),
    "awning_dark": material("V3_市肆棚布_赭红", (0.48, 0.15, 0.08)),
    "wood_box": material("V3_市肆货箱_旧木", (0.31, 0.19, 0.10)),
    "iron": material("V3_炉具与门钉_铁灰", (0.16, 0.17, 0.15), 0.56, 0.23),
}


class Geo:
    """Small polygon builder; detail props are combined by ward/market to limit object count."""
    def __init__(self):
        self.verts, self.faces, self.mats = [], [], []

    def box(self, cx, cy, cz, sx, sy, sz, mat):
        if min(sx, sy, sz) <= 0:
            return
        x0, x1 = cx - sx/2, cx + sx/2
        y0, y1 = cy - sy/2, cy + sy/2
        z0, z1 = cz - sz/2, cz + sz/2
        k = len(self.verts)
        self.verts.extend([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
                           (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)])
        self.faces.extend([(k,k+3,k+2,k+1),(k+4,k+5,k+6,k+7),(k,k+1,k+5,k+4),
                           (k+1,k+2,k+6,k+5),(k+2,k+3,k+7,k+6),(k+3,k,k+4,k+7)])
        self.mats.extend([mat]*6)

    def beam(self, p0, p1, width, depth, mat):
        a, b = Vector(p0), Vector(p1)
        axis = b - a
        if axis.length < 1e-6:
            return
        axis.normalize()
        ref = Vector((1,0,0)) if abs(axis.x) < 0.88 else Vector((0,1,0))
        u = (ref - axis * ref.dot(axis)).normalized()
        v = axis.cross(u).normalized()
        k = len(self.verts)
        for p in (a, b):
            for su, sv in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                q = p + u*(su*width/2) + v*(sv*depth/2)
                self.verts.append(tuple(q))
        self.faces.extend([(k,k+3,k+2,k+1),(k+4,k+5,k+6,k+7),
                           (k,k+1,k+5,k+4),(k+1,k+2,k+6,k+5),
                           (k+2,k+3,k+7,k+6),(k+3,k,k+4,k+7)])
        self.mats.extend([mat]*6)

    def cylinder(self, cx, cy, z0, radius, height, mat, sides=8):
        if radius <= 0 or height <= 0:
            return
        k = len(self.verts)
        for z in (z0, z0+height):
            for i in range(sides):
                a = 2*math.pi*i/sides
                self.verts.append((cx+radius*math.cos(a), cy+radius*math.sin(a), z))
        self.faces.append(tuple(k+i for i in range(sides-1,-1,-1))); self.mats.append(mat)
        self.faces.append(tuple(k+sides+i for i in range(sides))); self.mats.append(mat)
        for i in range(sides):
            self.faces.append((k+i,k+(i+1)%sides,k+sides+(i+1)%sides,k+sides+i))
            self.mats.append(mat)

    def jar(self, cx, cy, z0, scale, body_mat, sides=8):
        # Open-mouth, shouldered low-poly storage jar with a visible rim and dark interior.
        profile = [(0.16,0.00),(0.24,0.06),(0.31,0.22),(0.34,0.39),
                   (0.29,0.57),(0.20,0.69),(0.19,0.77),(0.23,0.80)]
        k = len(self.verts)
        for radius, z in profile:
            for i in range(sides):
                a = 2*math.pi*i/sides
                self.verts.append((cx+radius*scale*math.cos(a), cy+radius*scale*math.sin(a), z0+z*scale))
        for ring in range(len(profile)-1):
            for i in range(sides):
                self.faces.append((k+ring*sides+i,k+ring*sides+(i+1)%sides,
                                   k+(ring+1)*sides+(i+1)%sides,k+(ring+1)*sides+i))
                self.mats.append(body_mat)
        self.faces.append(tuple(k+i for i in range(sides-1,-1,-1))); self.mats.append(body_mat)
        # Dark mouth inset makes the opening read even at low poly counts.
        top = k+(len(profile)-1)*sides
        self.faces.append(tuple(top+i for i in range(sides))); self.mats.append("clay_lip")
        # A distinct rim ring.
        self.cylinder(cx, cy, z0+0.76*scale, 0.23*scale, 0.045*scale, "clay_lip", sides)

    def pottery_bowl(self, cx, cy, z0, scale, body_mat):
        self.cylinder(cx, cy, z0, 0.20*scale, 0.07*scale, body_mat, 8)
        self.cylinder(cx, cy, z0+0.065*scale, 0.15*scale, 0.025*scale, "clay_lip", 8)


def mesh_from_geo(name, geo, materials_in_order=None):
    mesh = bpy.data.meshes.new(name)
    material_list = list(materials_in_order or [])
    for mat in MATS.values():
        if mat.name not in [m.name for m in material_list]:
            material_list.append(mat)
    for mat in material_list:
        mesh.materials.append(mat)
    mesh.from_pydata(geo.verts, [], geo.faces)
    mesh.update()
    mat_ids = {m.name:i for i,m in enumerate(material_list)}
    mat_ids.update({key:mat_ids[mat.name] for key,mat in MATS.items()})
    for poly, key in zip(mesh.polygons, geo.mats):
        poly.material_index = mat_ids[key] if isinstance(key, str) else key
    mesh.update()
    return mesh


def detailed_house_mesh(base, archetype, roof_material_index, variation):
    w, d, wall_h, roof_h, role, hipped = SPECS[archetype]
    geo = Geo()
    # Keep every addition in the shared prototype mesh. Three procedural pattern variants
    # create visible non-identical roof rhythms without multiplying every building's geometry.
    t = 0.42
    floor_z = 0.22
    eave = floor_z + wall_h + 0.35
    d2 = d/2 + 0.55
    w2 = w/2 + 0.55
    roof_key = "roof_gray" if roof_material_index == 0 else "roof_warm"
    shadow_key = "roof_shadow"

    # Dense but cost-controlled tiled roof: continuous raised tile courses plus structural ribs,
    # rather than individual loose tiles. Rhythm differs by mesh variant.
    course_counts = (4, 5, 6)
    courses = course_counts[variation]
    for side in (-1, 1):
        for row in range(1, courses+1):
            frac = row/(courses+1) + (variation-1)*0.012
            y = side*d2*frac
            z = eave + roof_h*(1-frac) + 0.048
            geo.box(0, y, z, w+1.18, 0.072, 0.075, shadow_key if row % 2 else roof_key)
        # Ribs follow the slope and read as tile ridges at player distance.
        rib_count = max(7, min(19, int(w/(0.78 + 0.08*variation))))
        step = (w+0.84)/(rib_count-1)
        phase = (variation-1)*step*0.14
        for j in range(rib_count):
            x = -w/2-0.42 + j*step + phase
            if x > w/2+0.48:
                continue
            geo.beam((x, side*d2, eave+0.01), (x, 0, eave+roof_h+0.015), 0.075, 0.07, shadow_key)
        # Eave fascia and barge boards clarify roof edge construction.
        geo.box(0, side*d2, eave-0.015, w+1.22, 0.18, 0.15, roof_key)
        for edge_x in (-w2, w2):
            geo.beam((edge_x,side*d2,eave-0.02),(edge_x,0,eave+roof_h),0.16,0.13,"wood")

    # Segmented ridge tiles, restrained end caps and slightly different cap lengths.
    cap_count = max(5, int((w+1.0)/(1.15 + 0.08*variation)))
    cap_len = (w+1.0)/cap_count
    for i in range(cap_count):
        x = -w/2-0.5 + (i+0.5)*cap_len
        geo.box(x, 0, eave+roof_h+0.05, cap_len*0.93, 0.24, 0.18, roof_key)
    finial_scale = (0.75, 1.0, 1.18)[variation]
    for x in (-w2, w2):
        geo.cylinder(x, 0, eave+roof_h-0.02, 0.13*finial_scale, 0.16*finial_scale, roof_key, 6)
        geo.beam((x-0.22*finial_scale,0,eave+roof_h+0.04),
                 (x+0.22*finial_scale,0,eave+roof_h+0.04),0.11,0.10,"wood_light")

    # Fine timber frame on the wall corners and front elevation.
    front_y = -d/2 - 0.045
    for x in (-w/2+0.16, w/2-0.16):
        for y in (-d/2+0.16, d/2-0.16):
            geo.box(x,y,floor_z+wall_h/2,0.18,0.18,wall_h-0.08,"wood")
    # Vertical bay divisions and a continuous lintel stay shallow so windows remain visible.
    bay_count = max(3, min(7, int(w/3.0)))
    for i in range(bay_count+1):
        x = -w/2 + i*w/bay_count
        geo.box(x,front_y,floor_z+wall_h*0.53,0.105,0.10,wall_h*0.86,"wood")
    geo.box(0,front_y,floor_z+wall_h*0.91,w+0.12,0.14,0.12,"wood_light")
    geo.box(0,front_y,floor_z+0.18,w+0.10,0.14,0.13,"wood")

    # Door remains open: leaves are swung outward along the jambs and do not block navigation.
    door_w = min(w*(0.32 if role == "shop" else 0.18), 4.4 if role == "shop" else 2.6)
    door_h = min(2.8, wall_h*0.68)
    fy = -d/2 - 0.12
    if role != "service":
        leaf = min(door_w*0.38, 1.05)
        for sign in (-1,1):
            hinge_x = sign*(door_w/2-0.05)
            geo.box(hinge_x, fy-leaf/2, floor_z+door_h*0.42, 0.09, leaf, door_h*0.76, "wood")
            geo.box(hinge_x, fy-leaf/2, floor_z+door_h*0.20, 0.13, leaf+0.06, 0.10, "wood_light")
            geo.box(hinge_x, fy-leaf/2, floor_z+door_h*0.66, 0.13, leaf+0.06, 0.10, "wood_light")
            geo.cylinder(hinge_x, fy-leaf*0.5, floor_z+door_h*0.48, 0.035, 0.055, "metal", 6)
        geo.box(0, -d/2-0.33, 0.30, door_w+0.72, 0.82, 0.20, "stone_light")

    # Deepen the existing lattice windows with crossbars, sills, and open outer shutters.
    if role not in {"service", "workshop"} and w > 8.5:
        win_w = min(1.65, w*0.16)
        win_h = min(1.35, wall_h*0.30)
        door_w_for_window = min(w*(0.32 if role == "shop" else 0.18), 4.4 if role == "shop" else 2.6)
        for sx in (-1,1):
            wx = sx*min(w*0.31, door_w_for_window/2+win_w*0.72)
            wz = floor_z+wall_h*0.53
            gy = -d/2-0.12
            for frac in (-0.24,0.24):
                geo.box(wx,gy,wz+win_h*frac,win_w+0.08,0.12,0.075,"wood_light")
            geo.box(wx,gy-0.025,wz-win_h*0.54,win_w+0.26,0.24,0.12,"wood")
            # Two hinged shutters turned open toward the wall edge.
            for side in (-1,1):
                geo.box(wx+side*(win_w/2+0.09),gy-0.04,wz,0.10,0.24,win_h*0.84,"wood")

    # Shops get striped cloth valance, support posts, a blank wood signboard and counter goods.
    if role == "shop":
        canopy_y = -d/2-1.10
        canopy_z = floor_z+wall_h*0.55
        strip_n = 7
        strip_w = (w*0.88)/strip_n
        for i in range(strip_n):
            x = -w*0.44+(i+0.5)*strip_w
            geo.box(x,-d/2-2.13,canopy_z-0.12,strip_w*0.87,0.065,0.42,
                    "awning_dark" if (i+variation)%2==0 else "awning_light")
        for x in (-w*0.42,w*0.42):
            geo.box(x,-d/2-1.92,canopy_z-0.62,0.13,0.15,1.35,"wood")
            geo.box(x,-d/2-1.92,canopy_z+0.12,0.20,0.20,0.18,"metal")
        # A nameless sign keeps the street legible without inventing a historical shop name.
        geo.box(-w*0.40,-d/2-1.56,wall_h*0.91,w*0.30,0.16,0.47,"wood_light")
        geo.box(-w*0.40,-d/2-1.66,wall_h*0.91,w*0.25,0.035,0.28,"awning_light")
        # Small bowls and jars stay on the shop counter rather than in the doorway.
        counter_top = 1.72
        for sx in (-1,0,1):
            px = sx*w*0.28
            geo.jar(px,-d/2-0.48, counter_top, 0.55 if sx else 0.45,
                    "clay_warm" if (sx+variation)%2 else "clay_dark", 7)
            geo.pottery_bowl(px+0.52,-d/2-0.48,counter_top+0.02,0.62,"basket")
    elif role == "workshop":
        # A compact tool rack and hanging wooden implements are outside the work path.
        x = w*0.33
        y = -d/2-0.12
        for z in (1.25,2.05,2.85):
            geo.box(x,y,z,1.55,0.12,0.10,"wood_light")
        for j in range(3):
            geo.box(x-0.47+j*0.47,y-0.10,1.68,0.09,0.16,0.72,"metal")

    # Low timber brackets beneath the eaves, spaced as a repeated architectural rhythm.
    bracket_n = max(4,min(12,int(w/1.8)))
    for side in (-1,1):
        for i in range(bracket_n):
            x = -w*0.43+i*(w*0.86/max(1,bracket_n-1))
            geo.beam((x,side*(d/2+0.10),floor_z+wall_h*0.78),
                     (x,side*(d/2+0.42),floor_z+wall_h+0.03),0.13,0.11,"wood")

    original_materials = list(base.materials)
    original_verts = [tuple(v.co) for v in base.vertices]
    original_faces = [tuple(p.vertices) for p in base.polygons]
    original_indices = [p.material_index for p in base.polygons]
    newmesh = bpy.data.meshes.new(f"{base.name}_V3_Detail{variation}")
    for m in original_materials:
        newmesh.materials.append(m)
    for m in MATS.values():
        if m.name not in [x.name for x in newmesh.materials]:
            newmesh.materials.append(m)
    mat_idx = {m.name:i for i,m in enumerate(newmesh.materials)}
    offset = len(original_verts)
    faces = original_faces + [tuple(offset+i for i in face) for face in geo.faces]
    verts = original_verts + geo.verts
    newmesh.from_pydata(verts, [], faces)
    newmesh.update()
    detail_mat_idx = {key:mat_idx[m.name] for key,m in MATS.items()}
    for idx, poly in enumerate(newmesh.polygons):
        poly.material_index = original_indices[idx] if idx < len(original_indices) else detail_mat_idx[geo.mats[idx-len(original_indices)]]
    newmesh.update()
    return newmesh


def rot_xy(x, y, angle):
    c, s = math.cos(angle), math.sin(angle)
    return c*x-s*y, s*x+c*y


def add_world_box(geo, x, y, z, sx, sy, sz, angle, mat):
    # Rotate an axis-aligned local prop footprint while keeping vertical upright.
    corners = [(-sx/2,-sy/2),(sx/2,-sy/2),(sx/2,sy/2),(-sx/2,sy/2)]
    bottom=[]; top=[]
    for lx,ly in corners:
        rx,ry=rot_xy(lx,ly,angle)
        bottom.append((x+rx,y+ry,z-sz/2)); top.append((x+rx,y+ry,z+sz/2))
    k=len(geo.verts); geo.verts.extend(bottom+top)
    geo.faces.extend([(k,k+3,k+2,k+1),(k+4,k+5,k+6,k+7),(k,k+1,k+5,k+4),
                      (k+1,k+2,k+6,k+5),(k+2,k+3,k+7,k+6),(k+3,k,k+4,k+7)])
    geo.mats.extend([mat]*6)


def transformed_xy(obj, lx, ly):
    x,y=rot_xy(lx,ly,obj.rotation_euler.z)
    return obj.location.x+x,obj.location.y+y


def stable_int(text):
    return zlib.crc32(str(text).encode("utf-8")) & 0xffffffff


# Root detail collections stay separate from the source collections, except the shared house mesh assignments.
root_col = bpy.data.collections.new("13_V3_细节深化_游戏重建")
scene.collection.children.link(root_col)
yard_root = bpy.data.collections.new("13A_院落压顶踏石与生活器物_合批")
market_root = bpy.data.collections.new("13B_东市西市货品陈设_合批")
preview_root = bpy.data.collections.new("13C_细节检查相机与补光")
root_col.children.link(yard_root); root_col.children.link(market_root); root_col.children.link(preview_root)

# 1. Upgrade 14 shared house prototypes to 42 mesh variants and keep every object GameID intact.
house_objects = [o for o in scene.objects if o.type=="MESH" and (o.get("AssetType")=="house_building" or o.get("AssetType")=="market_shop")]
prototypes = {}
for obj in house_objects:
    if obj.data.name.startswith("EX_原型_"):
        prototypes[obj.data.name] = obj.data
print("HOUSE_INSTANCES",len(house_objects),"SHARED_PROTOTYPES",len(prototypes),flush=True)
variant_meshes = {}
for mesh_name, base in sorted(prototypes.items()):
    parts=mesh_name.split("_")
    archetype="_".join(parts[2:-1])
    roof_material_index=0 if parts[-1]=="灰瓦" else 1
    if archetype not in SPECS:
        print("SKIP_UNKNOWN_ARCHETYPE",mesh_name,flush=True); continue
    for variation in range(3):
        variant_meshes[(mesh_name,variation)] = detailed_house_mesh(base,archetype,roof_material_index,variation)

for obj in house_objects:
    base_name=obj.data.name
    if base_name not in prototypes:
        continue
    v=stable_int(obj.get("GameID",obj.name)) % 3
    obj.data=variant_meshes[(base_name,v)]
    obj["DetailVariantID"]=f"{base_name}_V3_{v+1:02d}"
    obj["DetailPack"]="V3_roof_ribs_course_ridge_fascia_timber_joinery"
    obj["DetailEvidence"]=EVIDENCE
    obj["DetailConfidence"]=CONFIDENCE
    obj["DetailSourceNote"]=SOURCE_NOTE
print("DETAIL_VARIANT_MESHES",len(variant_meshes),"ASSIGNED",len(house_objects),flush=True)

# 2. Courtyard coping, thresholds, step stones, earthenware, and occasional work/home props.
# Reproduce original procedural lot rules only for the display details; base layout is not moved.
X0,X1,Y0,Y1=-4800.0,4800.0,-4250.0,4250.0
GRID_COLS,GRID_ROWS=12,15
CELL_W=(X1-X0)/GRID_COLS; CELL_H=(Y1-Y0)/GRID_ROWS
MARKET_CELLS={(c,r) for c in range(2,4) for r in range(5,7)} | {(c,r) for c in range(8,10) for r in range(5,7)}

def cell_bounds(c,r,inset=32.0):
    return X0+c*CELL_W+inset, X0+(c+1)*CELL_W-inset, Y0+r*CELL_H+inset, Y0+(r+1)*CELL_H-inset

def profile(c,r):
    md=min(abs(c-mc)+abs(r-mr) for mc,mr in MARKET_CELLS)
    if md<=2: return {"density":"high","nx":4,"ny":3}
    if r>=10 or (4<=c<=7 and r>=8): return {"density":"medium","nx":3,"ny":3}
    if (c>=9 and r<=5) or (c>=8 and r<=3): return {"density":"low","nx":3,"ny":3}
    if r<=2 or c in (0,11): return {"density":"high","nx":4,"ny":3}
    if abs(c-5.5)<=1.5: return {"density":"medium_high","nx":4,"ny":3}
    return {"density":"medium","nx":3,"ny":3}

def make_lots(c,r):
    x0,x1,y0,y1=cell_bounds(c,r)
    cx,cy=(x0+x1)/2,(y0+y1)/2
    prof=profile(c,r); main_w=10.0 if prof["density"] in ("high","medium_high") else 8.5
    minor_w=5.0 if prof["density"] in ("high","medium_high") else 4.2
    lots=[]; idx=0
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
            slot_w=(qw-gap_x*(nx-1))/nx; slot_h=(qh-gap_y*(ny-1))/ny
            lot_w=slot_w-2.2; lot_h=slot_h-2.0
            for ix in range(nx):
                for iy in range(ny):
                    idx+=1
                    lx0=qxmin+ix*(slot_w+gap_x)+1.1
                    ly0=qymin+iy*(slot_h+gap_y)+1.0
                    lots.append((idx,lx0,lx0+lot_w,ly0,ly0+lot_h))
    return lots

ward_rows=[]
with open(os.path.join(ROOT,"free_explore_108_wards.csv"),encoding="utf-8-sig",newline="") as f:
    ward_rows=list(csv.DictReader(f))
ward_by_id={int(row["WardID"]):row for row in ward_rows}
houses_by_comp=defaultdict(list)
for obj in scene.objects:
    comp=obj.get("CompoundID")
    if comp:
        houses_by_comp[str(comp)].append(obj)

registry_rows=[]
ward_detail_counts={}
for wid,row in sorted(ward_by_id.items()):
    c,r=map(int,row["GridCell"].split(","))
    geo=Geo(); court_n=0; detail_n=0
    main_collection=bpy.data.collections.new(f"13A_V3_坊{wid:03d}_院落细节")
    yard_root.children.link(main_collection)
    for lot_no,lx0,lx1,ly0,ly1 in make_lots(c,r):
        comp=f"W{wid:03d}-C{lot_no:03d}"
        objs=houses_by_comp.get(comp,[])
        main=next((o for o in objs if o.get("Role")=="main_hall"),None)
        if main is None:
            continue
        court_n+=1
        width=float(main.get("FootprintWidth_m",15.0)); depth=float(main.get("FootprintDepth_m",10.0))
        yaw=main.rotation_euler.z
        front=-depth/2
        base_z=2.10
        seed=stable_int(comp); rng=random.Random(seed)
        protected=[]
        for o in objs:
            if o.get("AssetType") in ("courtyard_well","courtyard_tree","garden_tree"):
                protected.append((o.location.x,o.location.y,1.7 if o.get("AssetType")=="courtyard_well" else 2.5))
        # Wall caps follow the exact generated compound footprint and stay clear of its south gate.
        side_x0=lx0+(lx1-lx0)*0.08; side_x1=lx1-(lx1-lx0)*0.08
        gate_y=ly0+(ly1-ly0)*0.10; back_y=ly1-(ly1-ly0)*0.10
        wall_h=2.4 if profile(c,r)["density"]!="low" else 2.0
        cap_z=2.08+wall_h+0.08
        cap_h=0.13; cap_w=0.68
        gate_c=(lx0+lx1)/2; gate_w=3.2
        for a,b in ((side_x0,gate_c-gate_w/2),(gate_c+gate_w/2,side_x1)):
            if b>a+0.2:
                geo.box((a+b)/2,gate_y,cap_z,b-a,cap_w,cap_h,"stone_light")
        geo.box((side_x0+side_x1)/2,back_y,cap_z,side_x1-side_x0,cap_w,cap_h,"stone_light")
        geo.box(side_x0,(gate_y+back_y)/2,cap_z,cap_w,back_y-gate_y,cap_h,"stone_light")
        geo.box(side_x1,(gate_y+back_y)/2,cap_z,cap_w,back_y-gate_y,cap_h,"stone_light")
        # Gateway pier caps and a flush threshold stone articulate each courtyard entry.
        for gx in (gate_c-gate_w/2-0.55,gate_c+gate_w/2+0.55):
            geo.box(gx,gate_y,2.08+wall_h+0.14,0.94,1.02,0.18,"stone_light")
        add_world_box(geo,gate_c,gate_y,2.16,gate_w-0.20,0.62,0.12,0.0,"stone")
        detail_n += 7

        # A narrow sequence of flush stepping slabs leads from the open yard toward the front door.
        candidates=[0.0,-1.7,1.7,-2.5,2.5]
        def world_at(local_x,local_y):
            dx,dy=rot_xy(local_x,local_y,yaw)
            return main.location.x+dx, main.location.y+dy
        scores=[]
        for px in candidates:
            wx,wy=world_at(px,front-2.3)
            clearance=min([math.hypot(wx-ox,wy-oy)-rad for ox,oy,rad in protected] or [999.0])
            scores.append((clearance,px))
        path_x=max(scores,key=lambda item:(item[0],-abs(item[1])))[1]
        for i in range(4):
            ly=front-(0.95+i*1.32)
            wx,wy=world_at(path_x+rng.uniform(-0.08,0.08),ly)
            add_world_box(geo,wx,wy,base_z+0.055,1.18+rng.uniform(-0.12,0.12),0.78+rng.uniform(-0.08,0.08),0.11,yaw+rng.uniform(-0.045,0.045),"stone")
        detail_n += 4

        # One full-size storage jar and one small vessel cling to the front corners, never the doorway.
        jar_side=rng.choice((-1,1))
        for j,sign in enumerate((jar_side,-jar_side)):
            local_x=sign*(width/2+0.48+(0.12 if j else 0.0))
            local_y=front-(0.56+(0.18 if j else 0.0))
            wx,wy=world_at(local_x,local_y)
            body="clay_dark" if (seed+j)%2 else "clay_warm"
            geo.jar(wx,wy,base_z,0.94 if j==0 else 0.70,body,8)
        detail_n += 2
        # Occasional wicker basket or firewood stack adds low-frequency domestic variation.
        extra=rng.random()
        sign=-jar_side
        bx,by=world_at(sign*(width/2+0.52),front-1.62)
        if extra<0.22:
            add_world_box(geo,bx,by,base_z+0.30,0.68,0.55,0.56,yaw,"basket")
            add_world_box(geo,bx,by,base_z+0.59,0.72,0.60,0.08,yaw,"wood_box")
            detail_n+=1
        elif extra<0.43:
            for layer in range(2):
                for log_i in range(3):
                    lx=bx+(log_i-1)*0.32*math.cos(yaw)-(layer-0.5)*0.13*math.sin(yaw)
                    ly=by+(log_i-1)*0.32*math.sin(yaw)+(layer-0.5)*0.13*math.cos(yaw)
                    geo.beam((lx,ly,base_z+0.14+layer*0.15),
                             (lx+0.62*math.cos(yaw),ly+0.62*math.sin(yaw),base_z+0.14+layer*0.15),
                             0.105,0.105,"wood_light")
            detail_n+=1
        elif extra<0.55:
            geo.cylinder(bx,by,base_z,0.42,0.20,"stone_light",10)
            geo.cylinder(bx,by,base_z+0.20,0.30,0.035,"clay_lip",10)
            detail_n+=1
        registry_rows.append({"GameID":comp,"WardID":wid,"X_m":round(main.location.x,2),"Y_m":round(main.location.y,2),
                              "Evidence":EVIDENCE,"Confidence":CONFIDENCE,"WallCapSegments":4,
                              "GatewayThreshold":1,"SteppingStones":4,"StorageVessels":2,
                              "DomesticVariation":"basket/firewood/mortar" if extra<0.55 else "none",
                              "DetailPass":"V3_visual_batch_mesh"})
    mesh=mesh_from_geo(f"V3_W{wid:03d}_courtyard_microdetails_mesh",geo)
    obj=bpy.data.objects.new(f"V3D_W{wid:03d}_院墙压顶门槛踏石与生活器物",mesh)
    main_collection.objects.link(obj)
    obj["GameID"]=f"V3D-W-{wid:03d}"; obj["WardID"]=wid
    obj["AssetType"]="courtyard_detail_batch"; obj["CompoundCount"]=court_n
    obj["DetailPieceCountApprox"]=detail_n; obj["Evidence"]=EVIDENCE; obj["Confidence"]=CONFIDENCE
    obj["SourceNote"]=SOURCE_NOTE; obj["WalkabilityPolicy"]="props at wall edges; stones flush; entrances remain open"
    ward_detail_counts[wid]={"courtyards":court_n,"detail_pieces":detail_n,"faces":len(mesh.polygons)}
    print("COURTYARD_DETAIL",wid,court_n,detail_n,len(mesh.polygons),flush=True)

# 3. Carefully placed goods and fabric detail at both central markets; retain a clear shopfront path.
market_detail_counts=defaultdict(Counter)
shops_by_market={name:[o for o in scene.objects if o.type=="MESH" and o.get("AssetType")=="market_shop" and o.get("MarketName")==name] for name in ("东市","西市")}
market_centers={name:(sum(o.location.x for o in group)/len(group),sum(o.location.y for o in group)/len(group)) for name,group in shops_by_market.items()}
for market_name in ("东市","西市"):
    shops=sorted(shops_by_market[market_name],key=lambda o:str(o.get("GameID","")))
    geo=Geo(); rng=random.Random(33000+(0 if market_name=="东市" else 1))
    for shop in shops:
        w=float(shop.get("FootprintWidth_m",15.0)); d=float(shop.get("FootprintDepth_m",9.0)); yaw=shop.rotation_euler.z
        # Merchandise stays under the eave at either side, leaving the central entrance lane clear.
        for sign in (-1,1):
            local_x=sign*(w*0.42+0.15)
            local_y=-d/2-1.75
            dx,dy=rot_xy(local_x,local_y,yaw)
            x,y=shop.location.x+dx,shop.location.y+dy
            z=2.12
            body="clay_warm" if rng.random()<0.56 else "clay_dark"
            geo.jar(x,y,z,rng.uniform(0.66,0.90),body,8)
            # One shallow basket/crate beside selected vessels suggests varied stock, not a solid barricade.
            if rng.random()<0.62:
                offx,offy=rot_xy(sign*0.78,-d/2-2.08,yaw)
                bx,by=shop.location.x+offx,shop.location.y+offy
                add_world_box(geo,bx,by,z+0.24,rng.uniform(0.55,0.76),0.48,0.46,yaw,"basket" if rng.random()<0.55 else "wood_box")
        market_detail_counts[market_name]["shops"]+=1
        market_detail_counts[market_name]["vessels"]+=2
    # Existing market stalls receive only a few extra baskets at the perimeter, not in the aisle.
    stalls=[o for o in scene.objects if o.type=="MESH" and o.get("AssetType")=="market_stall" and min(market_centers,key=lambda name:(o.location.x-market_centers[name][0])**2+(o.location.y-market_centers[name][1])**2)==market_name]
    for stall in stalls:
        yaw=stall.rotation_euler.z
        sx,sy=stall.location.x,stall.location.y
        for sign in (-1,1):
            dx,dy=rot_xy(sign*1.6,-1.4,yaw)
            add_world_box(geo,sx+dx,sy+dy,2.38,0.62,0.52,0.46,yaw,"basket")
        market_detail_counts[market_name]["stalls"]+=1
    col=bpy.data.collections.new(f"13B_{market_name}_货品陈设")
    market_root.children.link(col)
    mesh=mesh_from_geo(f"V3_{market_name}_wares_mesh",geo)
    obj=bpy.data.objects.new(f"V3D_{market_name}_货坛货篮与摊位小件",mesh)
    col.objects.link(obj)
    obj["GameID"]=f"V3D-MARKET-{market_name}"; obj["MarketName"]=market_name
    obj["AssetType"]="market_detail_batch"; obj["ShopCount"]=market_detail_counts[market_name]["shops"]
    obj["StallCount"]=market_detail_counts[market_name]["stalls"]
    obj["Evidence"]=EVIDENCE; obj["Confidence"]=CONFIDENCE; obj["SourceNote"]=SOURCE_NOTE
    obj["WalkabilityPolicy"]="goods at shop eaves and stall perimeter; central market aisle clear"
    print("MARKET_DETAIL",market_name,len(shops),len(stalls),len(mesh.polygons),flush=True)

# 4. Registry and machine-readable manifest for every added courtyard detail batch.
with open(REGISTRY,"w",encoding="utf-8-sig",newline="") as f:
    fields=["GameID","WardID","X_m","Y_m","Evidence","Confidence","WallCapSegments","GatewayThreshold","SteppingStones","StorageVessels","DomesticVariation","DetailPass"]
    w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(registry_rows)
print("REGISTRY_ROWS",len(registry_rows),flush=True)

# 5. Create localized light/camera rig for useful open-on-launch inspection and two close renders.
def point_at(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

def add_camera(name,loc,target,lens=42):
    data=bpy.data.cameras.new(name+"_Data"); data.lens=lens; data.clip_end=700
    obj=bpy.data.objects.new(name,data); preview_root.objects.link(obj); obj.location=loc; point_at(obj,target)
    return obj

def add_area(name,loc,target,energy,size):
    data=bpy.data.lights.new(name,"AREA"); data.energy=energy; data.shape="DISK"; data.size=size
    obj=bpy.data.objects.new(name,data); preview_root.objects.link(obj); obj.location=loc; point_at(obj,target)
    return obj

cam_court=add_camera("Camera_V3_院落生活细节检查",(0,0,0),(0,0,0),45)
cam_market=add_camera("Camera_V3_市肆铺面细节检查",(0,0,0),(0,0,0),48)
# Place a studio rig around the expected detail target; it also gives the saved Blender view a readable camera.
lights=[]
lights.append(add_area("V3_Detail_Key",(0,0,0),(0,0,0),2100,18))
lights.append(add_area("V3_Detail_Fill",(0,0,0),(0,0,0),950,15))
lights.append(add_area("V3_Detail_Rim",(0,0,0),(0,0,0),1250,12))

# Find a representative ward courtyard with an intact home+yard prop; maximize nearby architectural variety.
courts=[o for o in scene.objects if o.type=="MESH" and o.get("AssetType")=="house_building" and o.get("Role")=="main_hall"]
center=Vector((0,0,0))
court_house=min(courts,key=lambda o:(o.location.x-center.x)**2+(o.location.y-center.y)**2)
court_target=(court_house.location.x,court_house.location.y+0.4,court_house.location.z+2.25)
cam_court.location=(court_house.location.x,court_house.location.y-float(court_house.get("FootprintDepth_m",12))*1.25,7.0)
point_at(cam_court,court_target)
lights[0].location=(court_house.location.x-12,court_house.location.y-14,20); point_at(lights[0],court_target)
lights[1].location=(court_house.location.x+15,court_house.location.y-5,11); point_at(lights[1],court_target)
lights[2].location=(court_house.location.x,court_house.location.y+16,16); point_at(lights[2],court_target)

# Market preview targets an accessible shop and a compact sample of its block.
market_shops=[o for o in scene.objects if o.type=="MESH" and o.get("AssetType")=="market_shop"]
market_shop=min(market_shops,key=lambda o:(o.location.x-1700)**2+(o.location.y+1000)**2)
market_target=(market_shop.location.x,market_shop.location.y+0.2,market_shop.location.z+2.2)
cam_market.location=(market_shop.location.x,market_shop.location.y-float(market_shop.get("FootprintDepth_m",9))*1.6,8.0)
point_at(cam_market,market_target)

scene.render.engine="BLENDER_EEVEE"
scene.render.resolution_x=1600; scene.render.resolution_y=900; scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.view_settings.view_transform="Standard"
scene.view_settings.look="Medium High Contrast"
scene.view_settings.exposure=0.15
scene.view_settings.gamma=1.0
scene.render.image_settings.color_mode="RGBA"
# A calm warm-neutral studio world for detail previews; the production scene keeps its environment.
old_world=scene.world
if old_world and old_world.use_nodes:
    old_bg=old_world.node_tree.nodes.get("Background")
    saved_world_color=tuple(old_bg.inputs["Color"].default_value) if old_bg else None
    saved_world_strength=old_bg.inputs["Strength"].default_value if old_bg else None
    if old_bg:
        old_bg.inputs["Color"].default_value=(0.14,0.17,0.20,1)
        old_bg.inputs["Strength"].default_value=0.38
else:
    saved_world_color=None; saved_world_strength=None

# Hide distant repeated buildings during close preview render, then restore exact visibility state.
def render_close_preview(camera, focal, ward_id=None, market_name=None, out_path=""):
    old_camera=scene.camera; scene.camera=camera
    old_states={}
    for o in scene.objects:
        old_states[o.name]=o.hide_render
        typ=o.get("AssetType")
        if typ=="house_building" and ward_id is not None and int(o.get("WardID",-1))!=ward_id:
            o.hide_render=True
        elif typ in ("house_building","market_shop","market_stall") and market_name is not None and o.get("MarketName")!=market_name:
            o.hide_render=True
        elif typ in ("courtyard_well","courtyard_tree","garden_tree") and ward_id is not None and int(o.get("WardID",-1))!=ward_id:
            o.hide_render=True
        elif typ=="market_shop" and ward_id is not None:
            o.hide_render=True
        elif typ=="market_detail_batch" and market_name is not None and o.get("MarketName")!=market_name:
            o.hide_render=True
        elif typ=="courtyard_detail_batch" and ward_id is not None and int(o.get("WardID",-1))!=ward_id:
            o.hide_render=True
        elif typ=="courtyard_detail_batch" and market_name is not None:
            o.hide_render=True
    scene.render.filepath=out_path
    bpy.ops.render.render(write_still=True)
    for o in scene.objects:
        if o.name in old_states:
            o.hide_render=old_states[o.name]
    scene.camera=old_camera
    print("PREVIEW_RENDERED",out_path,os.path.getsize(out_path) if os.path.exists(out_path) else 0,flush=True)

court_wid=int(court_house.get("WardID",1))
render_close_preview(cam_court,court_house,ward_id=court_wid,out_path=PREVIEW_COURT)
render_close_preview(cam_market,market_shop,market_name=str(market_shop.get("MarketName","东市")),out_path=PREVIEW_MARKET)
if old_world and old_world.use_nodes:
    bg=old_world.node_tree.nodes.get("Background")
    if bg and saved_world_color is not None:
        bg.inputs["Color"].default_value=saved_world_color; bg.inputs["Strength"].default_value=saved_world_strength

# Save a useful opening state: select no objects, display the courtyard close camera, but retain all city content.
scene.camera=cam_court
bpy.ops.object.select_all(action="DESELECT")
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_perspective="CAMERA"
            area.spaces.active.overlay.show_floor=False
            area.spaces.active.overlay.show_axis_x=False
            area.spaces.active.overlay.show_axis_y=False
            area.spaces.active.shading.type="MATERIAL"

# Persist manifest/report before exporting.
manifest_path=os.path.join(ROOT,"free_explore_manifest_v2.json")
with open(manifest_path,encoding="utf-8") as f:
    manifest=json.load(f)
manifest["project"]="唐长安城自由探索地图 v3（共享原型建筑细节、院落生活物件与市肆陈设）"
manifest["version"]="v3_detail"
manifest["detail_upgrade"]={
    "source_version":"v2_open_assets",
    "house_source_prototypes":len(prototypes),
    "house_detail_variants":len(variant_meshes),
    "house_instances_updated":len(house_objects),
    "courtyard_count_detailed":len(registry_rows),
    "courtyard_detail_batches":len(ward_detail_counts),
    "market_shops_detailed":sum(v["shops"] for v in market_detail_counts.values()),
    "market_stalls_detailed":sum(v["stalls"] for v in market_detail_counts.values()),
    "features":["raised roof tile courses and ribs","segmented ridge caps and finials","eave fascia and timber brackets","corner posts and timber bay framing","open-swing door leaves and bronze studs","window crossbars and shutters","striped shop valance and blank signboard","courtyard wall caps and gateway threshold stones","flush courtyard step stones","low-poly storage jars and occasional basket/firewood/mortar props","market-front jars and stall baskets"],
    "historical_boundary":"All detailed house-level placements and decorative components are game reconstruction/inference; not archaeological findings.",
    "navigation_boundary":"Entrances are kept open; props are placed at edges and step stones are flush visual slabs. Engine collision/navmesh still required."
}
manifest["files"]["blend"]=OUT_BLEND; manifest["files"]["glb"]=OUT_GLB
manifest["files"]["detail_registry"]=REGISTRY
manifest["files"]["courtyard_preview"]=PREVIEW_COURT
manifest["files"]["market_preview"]=PREVIEW_MARKET
with open(MANIFEST,"w",encoding="utf-8") as f: json.dump(manifest,f,ensure_ascii=False,indent=2)

report=f'''# 唐长安自由探索地图 v3｜细节深化版\n\n本版由 v2 开放资产版另存生成，未覆盖 v2。场景仍按 1 Blender 单位 = 1 米，保留 108 坊、4,620 院落、逐屋 GameID、东市/西市与既有 CC0 资产。\n\n## 本轮新增\n\n- **共享屋型精雕**：将 {len(prototypes)} 个原始共享屋型升级为 {len(variant_meshes)} 个共享细节网格变体；每栋仍保留原 GameID，按稳定哈希分配不同屋瓦节奏。增加瓦垄/瓦缝、分段正脊、脊端饰、檐口板、椽木/檐下斜撑、木柱分间、窗棂横档与开启窗板、门板外开、门钉/铺首感金属件。\n- **院落细节**：逐院新增墙头压顶、门柱盖石、门槛、4块低起伏踏石、1大1小陶器；约四成院落额外得到竹筐、柴堆或石臼之一。全部合批为每坊一个细节对象，保留路径与门洞。\n- **东市/西市**：铺面新增条纹棚布、支柱、无文字招牌、柜台小陶器/货碗；沿铺檐加货坛与货篮，摊位货篮贴边放置，保留中央通道。\n- **可追溯与性能**：新增对象和注册表标注 `C_game_reconstruction` / `low`；不把逐户坐标或装饰说成考古事实。屋面细节在共享 mesh 上，院落与市肆小物按坊/市场合批，减少独立节点膨胀。\n\n## 验收边界\n\n新文件为 Blender 可编辑工程与静态 GLB；入口保持敞开，路径上的踏石与地面齐平。GLB 仍需在游戏引擎内配置碰撞、NavMesh、LOD/遮挡、室内屋顶隐藏与交互逻辑。本轮并未虚构建筑铭文或未经核实的唐代商号。\n\n### 文件\n\n- `{os.path.basename(OUT_BLEND)}` / `{os.path.basename(OUT_GLB)}`：v3 细节版工程 / 引擎导入。\n- `{os.path.basename(REGISTRY)}`：逐院新增细节、坐标、证据级别清单。\n- `{os.path.basename(PREVIEW_COURT)}` / `{os.path.basename(PREVIEW_MARKET)}`：院落近景 / 市肆近景检查图。\n- `{os.path.basename(MANIFEST)}`：更新版机器可读清单。\n'''
with open(REPORT,"w",encoding="utf-8") as f: f.write(report)

# Export all mesh nodes with custom properties while excluding cameras/lights.
bpy.ops.object.select_all(action="DESELECT")
mesh_objects=[]
for obj in scene.objects:
    if obj.type=="MESH" and not obj.name.startswith("比例尺_"):
        obj.select_set(True); mesh_objects.append(obj)
if mesh_objects:
    bpy.context.view_layer.objects.active=mesh_objects[0]
    bpy.ops.export_scene.gltf(filepath=OUT_GLB,export_format="GLB",use_selection=True,
                              export_cameras=False,export_lights=False,export_extras=True)
print("EXPORTED_GLB",OUT_GLB,"MESH_OBJECTS",len(mesh_objects),flush=True)

bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("SAVED_BLEND",OUT_BLEND,"SIZE",os.path.getsize(OUT_BLEND),flush=True)
print("V3_DETAIL_DONE",json.dumps({"house_instances":len(house_objects),"prototype_variants":len(variant_meshes),"courtyard_registry":len(registry_rows),"blend":OUT_BLEND,"glb":OUT_GLB},ensure_ascii=False),flush=True)
