import bpy
import math
import os
import random
from mathutils import Vector

# Tang Chang'an full-city game-map reconstruction.
# Working city footprint: 9,600 m east-west x 8,500 m north-south; 1 BU = 1 m.
# +Y is north, +X is east. Internal ward fill and many landmark locations are
# explicitly game-layout estimates, not archaeological survey coordinates.
ROOT = os.path.dirname(os.path.abspath(globals().get("__file__", "/workspace/changan_fullscale/build_fullscale_map.py")))
BLEND = os.path.join(ROOT, "tang_changan_fullscale_96x85km.blend")
GLB = os.path.join(ROOT, "tang_changan_fullscale_96x85km.glb")
TOP_PNG = os.path.join(ROOT, "tang_changan_fullscale_topdown.png")
ISO_PNG = os.path.join(ROOT, "tang_changan_fullscale_3d.png")
DAMING_PNG = os.path.join(ROOT, "tang_changan_damingpalace_closeup.png")
DAMING_AXIS_PNG = os.path.join(ROOT, "tang_changan_damingpalace_axis_player_scale.png")
HANYUAN_PNG = os.path.join(ROOT, "tang_changan_hanyuan_low_oblique.png")
WALL_PNG = os.path.join(ROOT, "tang_changan_outer_wall_gate_detail.png")

# --- Clean scene and create a semantic layer structure ---
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for c in list(bpy.data.collections):
    if c.name != "Collection":
        bpy.data.collections.remove(c)
root_collection = bpy.context.scene.collection
base_collection = bpy.data.collections.get("Collection")
if base_collection:
    base_collection.name = "00_地形与地图底板"
else:
    base_collection = bpy.data.collections.new("00_地形与地图底板")
    root_collection.children.link(base_collection)


def make_collection(name):
    c = bpy.data.collections.new(name)
    root_collection.children.link(c)
    return c

COL_GROUND = base_collection
COL_WALLS = make_collection("01_外郭城墙_门楼_护城水系")
COL_ROADS = make_collection("02_城市骨架_11南北街_14东西街_朱雀大街")
COL_CORE = make_collection("03_太极宫_宫城与皇城_推定殿宇")
COL_DAMING = make_collection("04_大明宫_东北宫苑推定布局")
COL_MARKETS = make_collection("05_东市与西市_游戏填充")
COL_WARDS = make_collection("06_108坊_院落巷道游戏填充")
COL_CIVIC = make_collection("07_园林寺院与公共用地_推定布局")
COL_PROPS = make_collection("08_街树桥梁与城市道具")
COL_LABELS = make_collection("90_地图标注_不导出至游戏")
COL_RIG = make_collection("91_相机与照明")

# --- Shared game-friendly material palette ---
def make_mat(name, color, roughness=0.82, metallic=0.0, emission=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1.0)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.22
    return m

MATS = [
    make_mat("地表_暖灰夯土", (0.48, 0.43, 0.35)),
    make_mat("地图底板_深陶土", (0.19, 0.14, 0.11)),
    make_mat("主街_浅夯土", (0.66, 0.59, 0.48)),
    make_mat("朱雀大街_御道砂石", (0.79, 0.71, 0.57)),
    make_mat("次级街巷_压实土", (0.55, 0.49, 0.40)),
    make_mat("坊墙_淡赭夯土", (0.58, 0.43, 0.31)),
    make_mat("外郭城墙_赭灰夯土", (0.43, 0.31, 0.24)),
    make_mat("宫墙_朱赭", (0.50, 0.22, 0.16)),
    make_mat("宫殿墙体_暖灰白", (0.73, 0.64, 0.50)),
    make_mat("坊宅墙体_浅灰土", (0.68, 0.60, 0.49)),
    make_mat("坊宅墙体_浅褐", (0.61, 0.52, 0.41)),
    make_mat("屋顶_灰陶瓦", (0.26, 0.24, 0.22)),
    make_mat("屋顶_暖棕陶瓦", (0.37, 0.29, 0.23)),
    make_mat("宫殿屋顶_暗朱红", (0.49, 0.15, 0.10)),
    make_mat("木构_深栗色", (0.26, 0.13, 0.08)),
    make_mat("脊饰_暖金土色", (0.68, 0.43, 0.18), metallic=0.12),
    make_mat("石基_灰米色", (0.67, 0.64, 0.56)),
    make_mat("水系_灰青", (0.18, 0.36, 0.36), roughness=0.28, metallic=0.06),
    make_mat("园林_松柏绿", (0.20, 0.31, 0.21)),
    make_mat("园林_浅叶绿", (0.34, 0.43, 0.26)),
    make_mat("市肆_布棚赭红", (0.54, 0.22, 0.13)),
    make_mat("地图文字_墨色", (0.08, 0.08, 0.07), emission=(0.08, 0.08, 0.07)),
    make_mat("地图文字_象牙色", (0.91, 0.84, 0.70), emission=(0.91, 0.84, 0.70)),
]
MID = {
    "ground":0, "base":1, "road":2, "zhuque":3, "lane":4, "ward_wall":5,
    "outer_wall":6, "palace_wall":7, "plaster":8, "house":9, "house2":10,
    "roof":11, "roof2":12, "pal_roof":13, "wood":14, "gold":15, "stone":16,
    "water":17, "green":18, "green2":19, "awning":20, "ink":21, "ivory":22,
}
MI = MID


class MeshBuilder:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.material_ids = []

    def box(self, cx, cy, cz, sx, sy, sz, mat_i):
        x0, x1 = cx - sx/2, cx + sx/2
        y0, y1 = cy - sy/2, cy + sy/2
        z0, z1 = cz - sz/2, cz + sz/2
        k = len(self.vertices)
        self.vertices.extend([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
                              (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)])
        self.faces.extend([(k,k+3,k+2,k+1),(k+4,k+5,k+6,k+7),
                           (k,k+1,k+5,k+4),(k+1,k+2,k+6,k+5),
                           (k+2,k+3,k+7,k+6),(k+3,k,k+4,k+7)])
        self.material_ids.extend([mat_i]*6)

    def gable(self, cx, cy, w, d, eave_z, rise, mat_i):
        k = len(self.vertices)
        self.vertices.extend([(cx-w/2,cy-d/2,eave_z),(cx+w/2,cy-d/2,eave_z),
                              (cx+w/2,cy+d/2,eave_z),(cx-w/2,cy+d/2,eave_z),
                              (cx-w/2,cy,eave_z+rise),(cx+w/2,cy,eave_z+rise)])
        self.faces.extend([(k,k+1,k+5,k+4),(k+4,k+5,k+2,k+3),
                           (k,k+4,k+3),(k+1,k+2,k+5)])
        self.material_ids.extend([mat_i]*4)

    def hipped(self, cx, cy, w, d, eave_z, rise, mat_i):
        # Low-poly hipped roof with a short east-west ridge.
        k = len(self.vertices)
        self.vertices.extend([(cx-w/2,cy-d/2,eave_z),(cx+w/2,cy-d/2,eave_z),
                              (cx+w/2,cy+d/2,eave_z),(cx-w/2,cy+d/2,eave_z),
                              (cx-w*0.22,cy,eave_z+rise),(cx+w*0.22,cy,eave_z+rise)])
        self.faces.extend([(k,k+1,k+5,k+4),(k+4,k+5,k+2,k+3),
                           (k,k+3,k+4),(k+1,k+5,k+2)])
        self.material_ids.extend([mat_i]*4)

    def cone(self, cx, cy, z0, radius, height, mat_i, sides=7):
        k = len(self.vertices)
        for i in range(sides):
            a = 2*math.pi*i/sides
            self.vertices.append((cx+radius*math.cos(a),cy+radius*math.sin(a),z0))
        self.vertices.append((cx,cy,z0+height))
        top = k+sides
        self.faces.append(tuple(k+i for i in range(sides-1,-1,-1)))
        self.material_ids.append(mat_i)
        for i in range(sides):
            self.faces.append((k+i,k+(i+1)%sides,top))
            self.material_ids.append(mat_i)

    def cylinder(self, cx, cy, z0, radius, height, mat_i, sides=9):
        k = len(self.vertices)
        for z in (z0, z0+height):
            for i in range(sides):
                a = 2*math.pi*i/sides
                self.vertices.append((cx+radius*math.cos(a),cy+radius*math.sin(a),z))
        self.faces.append(tuple(k+i for i in range(sides-1,-1,-1)))
        self.material_ids.append(mat_i)
        self.faces.append(tuple(k+sides+i for i in range(sides)))
        self.material_ids.append(mat_i)
        for i in range(sides):
            self.faces.append((k+i,k+(i+1)%sides,k+sides+(i+1)%sides,k+sides+i))
            self.material_ids.append(mat_i)

    def object(self, name, col, evidence=None, props=None):
        if not self.faces:
            return None
        mesh = bpy.data.meshes.new(name+"_Mesh")
        mesh.from_pydata(self.vertices, [], self.faces)
        used = sorted(set(self.material_ids))
        local = {}
        for gi in used:
            local[gi] = len(mesh.materials)
            mesh.materials.append(MATS[gi])
        for poly, gi in zip(mesh.polygons, self.material_ids):
            poly.material_index = local[gi]
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        col.objects.link(obj)
        if evidence:
            obj["证据等级"] = evidence
        if props:
            for k, v in props.items():
                obj[k] = v
        return obj


def line_box(builder, x1, y1, x2, y2, width, height, z0, mat_i):
    if abs(y2-y1) < 1e-6:
        builder.box((x1+x2)/2, y1, z0+height/2, abs(x2-x1), width, height, mat_i)
    else:
        builder.box(x1, (y1+y2)/2, z0+height/2, width, abs(y2-y1), height, mat_i)


def wall_with_gates(builder, x1, y1, x2, y2, thickness, height, z0, mat_i, openings=None,
                    crenels=False, merlon_step=16):
    """Wall as segments around centered openings; opening coordinate lies along its long axis."""
    openings = sorted(openings or [], key=lambda p: p[0])
    horizontal = abs(y2-y1) < 1e-6
    a0, a1 = (x1,x2) if horizontal else (y1,y2)
    lo, hi = min(a0,a1), max(a0,a1)
    cursor = lo
    for center, width in openings:
        left, right = max(lo,center-width/2), min(hi,center+width/2)
        if left > cursor+1:
            if horizontal:
                line_box(builder,cursor,y1,left,y1,thickness,height,z0,mat_i)
            else:
                line_box(builder,x1,cursor,x1,left,thickness,height,z0,mat_i)
        cursor = max(cursor,right)
    if cursor < hi-1:
        if horizontal:
            line_box(builder,cursor,y1,hi,y1,thickness,height,z0,mat_i)
        else:
            line_box(builder,x1,cursor,x1,hi,thickness,height,z0,mat_i)
    if crenels:
        count = max(1,int((hi-lo)/merlon_step))
        for i in range(count+1):
            p = lo+(hi-lo)*i/count
            if any(abs(p-c)<w/2+14 for c,w in openings):
                continue
            # Paired merlons sit on the inner and outer edges of the wall walk,
            # rather than spanning the entire wall thickness like isolated blocks.
            edge_offset=max(0.0,thickness/2-3.2)
            for side in (-1,1):
                if horizontal:
                    builder.box(p,y1+side*edge_offset,z0+height+3.2,9.0,6.0,3.6,mat_i)
                else:
                    builder.box(x1+side*edge_offset,p,z0+height+3.2,6.0,9.0,3.6,mat_i)


def add_gatehouse(builder, cx, cy, opening, wall_thickness, wall_h, along_x=True,
                  wall_mat=None, roof_mat=None, scale=1.0):
    wall_mat = wall_mat if wall_mat is not None else MI["outer_wall"]
    roof_mat = roof_mat if roof_mat is not None else MI["pal_roof"]
    pierw = max(8.0,opening*0.10)*scale
    if along_x:
        for dx in (-opening*0.29,-opening*0.095,opening*0.095,opening*0.29):
            builder.box(cx+dx,cy,wall_h/2,pierw,wall_thickness+12,wall_h,wall_mat)
        builder.box(cx,cy,wall_h+2,opening+22,wall_thickness+30,4,MI["wood"])
        builder.box(cx,cy,wall_h+5,opening+38,wall_thickness+48,3.4,roof_mat)
        builder.hipped(cx,cy,opening+44,wall_thickness+56,wall_h+7,wall_h*0.60,roof_mat)
    else:
        for dy in (-opening*0.29,-opening*0.095,opening*0.095,opening*0.29):
            builder.box(cx,cy+dy,wall_h/2,wall_thickness+12,pierw,wall_h,wall_mat)
        builder.box(cx,cy,wall_h+2,wall_thickness+30,opening+22,4,MI["wood"])
        builder.box(cx,cy,wall_h+5,wall_thickness+48,opening+38,3.4,roof_mat)
        builder.hipped(cx,cy,wall_thickness+56,opening+44,wall_h+7,wall_h*0.60,roof_mat)


def add_hall(builder, cx, cy, w, d, wall_h, roof_h, wall_mat=None, roof_mat=None, raised=7,
             hipped=True, columns=True):
    wall_mat = wall_mat if wall_mat is not None else MI["plaster"]
    roof_mat = roof_mat if roof_mat is not None else MI["pal_roof"]
    builder.box(cx,cy,raised/2,w+16,d+16,raised,MI["stone"])
    builder.box(cx,cy,raised+wall_h/2,w,d,wall_h,wall_mat)
    if hipped:
        builder.hipped(cx,cy,w+22,d+24,raised+wall_h,roof_h,roof_mat)
    else:
        builder.gable(cx,cy,w+22,d+24,raised+wall_h,roof_h,roof_mat)
    # A clear bracket/eave band and front pillars read well from both map and game camera.
    builder.box(cx,cy,raised+wall_h-1.0,w+5,d+4,2.0,MI["wood"])
    if columns and w > 46:
        n = max(3,min(8,int(w/28)))
        for side in (-1,1):
            yy = cy + side*(d/2-4)
            for j in range(n):
                xx = cx-w*0.40 + j*(w*0.80/(n-1))
                builder.box(xx,yy,raised+wall_h/2,3.2,3.2,wall_h,MI["wood"])


def add_small_house(builder, cx, cy, w, d, eave, roof_mat, wall_mat, seed):
    h = max(5.5,eave)
    builder.box(cx,cy,1.0,w+6,d+6,2.0,MI["stone"])
    builder.box(cx,cy,2+h/2,w,d,h,wall_mat)
    if seed % 4 == 0:
        builder.hipped(cx,cy,w+10,d+10,2+h,random.Random(seed).uniform(3.4,5.3),roof_mat)
    else:
        builder.gable(cx,cy,w+10,d+12,2+h,random.Random(seed).uniform(3.1,4.7),roof_mat)
    # Door lintel and two wooden posts add a repeatable, readable courtyard-facing front.
    builder.box(cx,cy-d*0.51,4.0,min(14,w*0.25),2.2,4.0,MI["wood"])


def add_tree(builder, x, y, scale=1.0, seed=0):
    rng = random.Random(seed)
    h = rng.uniform(8.5,13.0)*scale
    r = rng.uniform(4.0,6.5)*scale
    builder.cylinder(x,y,0,0.85*scale,h*0.42,MI["wood"],7)
    builder.cone(x,y,h*0.34,r,h*0.65,MI["green"],7)
    builder.cone(x+r*0.16,y-r*0.10,h*0.68,r*0.72,h*0.48,MI["green2"],7)


def add_pavilion(builder, cx, cy, w, d, z=0, roof_mat=None):
    roof_mat = roof_mat if roof_mat is not None else MI["roof2"]
    builder.box(cx,cy,z+1.2,w,d,2.4,MI["stone"])
    for x in (-w*0.40,w*0.40):
        for y in (-d*0.40,d*0.40):
            builder.box(cx+x,cy+y,z+8,3.6,3.6,13.0,MI["wood"])
    builder.box(cx,cy,z+14,w*1.12,d*1.12,2,MI["wood"])
    builder.hipped(cx,cy,w*1.22,d*1.22,z+15,8,roof_mat)


# --- Exact city frame and 12x15 street block grid ---
X0, X1 = -4800.0, 4800.0
Y0, Y1 = -4250.0, 4250.0
GRID_COLS, GRID_ROWS = 12, 15
CELL_W = (X1-X0)/GRID_COLS
CELL_H = (Y1-Y0)/GRID_ROWS
DMP_SOUTH_X0, DMP_SOUTH_X1 = 2363.0, 4037.0
DMP_NORTH_Y, DMP_WEST_BULGE_X, DMP_WEST_BULGE_Y = 6506.0, 2119.0, 5380.0

# Full-scale wall-core working envelopes (published ranges differ slightly by boundary definition).
PAL_X0, PAL_X1 = -1410.0, 1410.0
PAL_Y0, PAL_Y1 = 2620.0, 4110.0
IMP_X0, IMP_X1 = -1415.0, 1415.0
IMP_Y0, IMP_Y1 = 850.0, 2620.0
CORE_CELLS = {(c,r) for c in range(4,8) for r in range(9,15)}
DAMING_CELLS = set()  # Daming Palace is an external NE appendage, not a city-grid parcel.
WEST_MARKET_CELLS = {(c,r) for c in range(2,4) for r in range(5,7)}
EAST_MARKET_CELLS = {(c,r) for c in range(8,10) for r in range(5,7)}
RESERVED = CORE_CELLS | WEST_MARKET_CELLS | EAST_MARKET_CELLS
ALL_CELLS = {(c,r) for c in range(GRID_COLS) for r in range(GRID_ROWS)}
FREE_CELLS = ALL_CELLS - RESERVED
assert len(ALL_CELLS) == 180 and len(RESERVED) == 32 and len(FREE_CELLS) == 148

# 40 civic/temple/garden cells are kept outside the 108 ward count, leaving exactly 108 wards.
# Their internal organization and most exact positions are deliberately treated as game-layout estimates.
SPECIAL_NAMED = {
    (8,9): ("兴庆宫_概念布局", "palace"),
    (8,3): ("大慈恩寺与大雁塔_示意", "pagoda"),
    (10,2): ("曲江池与园林_示意", "garden"),
}
selected_special = set(SPECIAL_NAMED)
random_special = random.Random(2607)
while len(selected_special) < 40:
    candidates = list(FREE_CELLS - selected_special)
    def spread_score(cell):
        c,r = cell
        nearest = min(abs(c-sc)+abs(r-sr) for sc,sr in selected_special)
        return nearest + random_special.random()*0.55
    selected_special.add(max(candidates,key=spread_score))
SPECIAL_CELLS = selected_special
WARD_CELLS = FREE_CELLS - SPECIAL_CELLS
assert len(SPECIAL_CELLS) == 40 and len(WARD_CELLS) == 108


def cell_bounds(c, r, inset=0.0):
    return (X0+c*CELL_W+inset, X0+(c+1)*CELL_W-inset,
            Y0+r*CELL_H+inset, Y0+(r+1)*CELL_H-inset)


def cell_center(c, r):
    return (X0+(c+0.5)*CELL_W, Y0+(r+0.5)*CELL_H)

# Ground tile and small context apron; the city wall lines themselves remain exactly 9.6 x 8.5 km.
ground = MeshBuilder()
ground.box(0,0,-11,10000,8900,24,MI["base"])
ground.box(0,0,1.0,9920,8820,2,MI["ground"])
# A narrow plinth edge makes the footprint readable in the 3D preview.
for yy in (-4395,4395): line_box(ground,-4970,yy,4970,yy,18,8,2,MI["base"])
for xx in (-4970,4970): line_box(ground,xx,-4395,xx,4395,18,8,2,MI["base"])
ground.object("全城地台_外郭城工作范围_9600x8500m",COL_GROUND,
              "A｜全城地图工作边界；城墙高程为游戏表达",
              {"Footprint_EW_m":9600.0,"Footprint_NS_m":8500.0,"Scale":"1 BU = 1 m"})

# --- City wall circuit, 12 gateways, layered ramparts, battlements and bastions ---
outer = MeshBuilder()
wall_t, wall_h = 28.0, 18.0
south_gates = [-3200.0,0.0,3200.0]
north_gates = [-3200.0,0.0,3200.0]
east_gates = [-1983.33,0.0,1983.33]
west_gates = [-1983.33,0.0,1983.33]
wall_sides = [
    (X0,Y0,X1,Y0,[(x,82) for x in south_gates],True),
    (X0,Y1,X1,Y1,[(x,82) for x in north_gates],True),
    (X0,Y0,X0,Y1,[(y,82) for y in west_gates],False),
    (X1,Y0,X1,Y1,[(y,82) for y in east_gates],False),
]
# Broad stone foot, full-height rammed-earth core and a readable patrol-walk cap.
for x1,y1,x2,y2,openings,along_x in wall_sides:
    wall_with_gates(outer,x1,y1,x2,y2,42,3.0,2,MI["stone"],openings,False)
    wall_with_gates(outer,x1,y1,x2,y2,wall_t,wall_h,2,MI["outer_wall"],openings,True,16)
    wall_with_gates(outer,x1,y1,x2,y2,36,1.4,2+wall_h,MI["stone"],openings,False)

# Defensive towers at a steady 800 m rhythm; skip the gate approaches.
def add_wall_tower(cx,cy,along_x=True):
    if along_x:
        outer.box(cx,cy,13.0,58,48,22,MI["outer_wall"])
        outer.box(cx,cy,25.0,68,58,2,MI["stone"])
        outer.box(cx,cy,30.0,38,34,8,MI["outer_wall"])
        outer.hipped(cx,cy,56,50,34,11,MI["pal_roof"])
    else:
        outer.box(cx,cy,13.0,48,58,22,MI["outer_wall"])
        outer.box(cx,cy,25.0,58,68,2,MI["stone"])
        outer.box(cx,cy,30.0,34,38,8,MI["outer_wall"])
        outer.hipped(cx,cy,50,56,34,11,MI["pal_roof"])

for yy,gates in ((Y0,south_gates),(Y1,north_gates)):
    for xx in range(int(X0+480),int(X1-300),800):
        if all(abs(xx-g)>220 for g in gates):
            add_wall_tower(float(xx),yy,True)
for xx,gates in ((X0,west_gates),(X1,east_gates)):
    for yy in range(int(Y0+450),int(Y1-300),800):
        if all(abs(yy-g)>220 for g in gates):
            add_wall_tower(xx,float(yy),False)

# Four prominent corner towers retain the city silhouette.
for cx in (X0,X1):
    for cy in (Y0,Y1):
        outer.box(cx,cy,21,72,72,38,MI["outer_wall"])
        outer.box(cx,cy,42,90,90,5,MI["wood"])
        outer.hipped(cx,cy,100,100,45,30,MI["pal_roof"])
# A continuous, interrupted outer moat/drainage trace outside the wall; gates get bridge approaches.
for xx in (X0-58,X1+58):
    for ya,yb in [(Y0,Y0+900),(Y0+1080,Y1-1080),(Y1-900,Y1)]:
        if yb>ya:
            outer.box(xx,(ya+yb)/2,2.55,20,yb-ya,0.7,MI["water"])
for yy in (Y0-58,Y1+58):
    intervals=[(X0,X0+2700),(X0+3700,X1-3700),(X1-2700,X1)]
    if abs(yy-(Y1+58))<1:
        # Break the north moat where Daming Palace shares the north city wall.
        intervals=[(X0,X0+2700),(X0+3700,X1-3700),(X1-2700,DMP_SOUTH_X0),(DMP_SOUTH_X1,X1)]
    for xa,xb in intervals:
        if xb>xa:
            outer.box((xa+xb)/2,yy,2.55,xb-xa,20,0.7,MI["water"])
# One separate mesh per perimeter module for modular replacement in an engine.
outer.object("外郭城墙与十二门_赭灰夯土",COL_WALLS,
             "B｜城界与门位按城市骨架组织；基座、垛口、敌台高度为游戏表达",
             {"City_wall_EW_m":9600.0,"City_wall_NS_m":8500.0,"Gate_count":12,
              "Core_wall_thickness_m":wall_t,"Core_wall_height_m":wall_h,
              "Merlon_pitch_m":16.0,"Wall_tower_spacing_m":800.0})
for side, coords in [("南",south_gates),("北",north_gates),("西",west_gates),("东",east_gates)]:
    for idx,coord in enumerate(coords,1):
        b=MeshBuilder()
        if side in ("南","北"):
            gy=Y0 if side=="南" else Y1
            add_gatehouse(b,coord,gy,82,wall_t,wall_h,True,MI["outer_wall"],MI["pal_roof"],1.0)
        else:
            gx=X0 if side=="西" else X1
            add_gatehouse(b,gx,coord,82,wall_t,wall_h,False,MI["outer_wall"],MI["pal_roof"],1.0)
        b.object(f"外郭{side}门_{idx:02d}_门楼",COL_WALLS,
                 "B｜门楼为比例适配的游戏复原体量；非完整考古测绘",
                 {"GateSide":side,"GateIndex":idx,"GateWidth_m":82.0})

# --- Arterial grid: 11 north-south lines + 14 east-west lines ---
roads=MeshBuilder()
NS_AXES=[X0+i*CELL_W for i in range(1,GRID_COLS)]
EW_AXES=[Y0+j*CELL_H for j in range(1,GRID_ROWS)]
for idx,x in enumerate(NS_AXES):
    if abs(x) < 1:
        continue
    if IMP_X0 < x < IMP_X1:
        # Streets stop at the walled palace/civic core, keeping the sacred precinct uncut.
        for ya,yb in [(Y0,IMP_Y0-30),(PAL_Y1+30,Y1)]:
            if yb>ya:
                roads.box(x,(ya+yb)/2,0.18,42,yb-ya,0.28,MI["road"])
    else:
        roads.box(x,0,0.18,42,Y1-Y0,0.28,MI["road"])
for y in EW_AXES:
    if IMP_Y0 < y < PAL_Y1:
        # Urban avenues continue along both flanks; wall faces and the axial ceremonial court own the core.
        roads.box((X0+IMP_X0)/2,y,0.18,IMP_X0-X0,38,0.28,MI["road"])
        roads.box((IMP_X1+X1)/2,y,0.18,X1-IMP_X1,38,0.28,MI["road"])
    else:
        roads.box(0,y,0.18,X1-X0,38,0.28,MI["road"])
# Zhuque Avenue: documented working width retained through the southern city to the Imperial City south wall.
roads.box(0,(Y0+IMP_Y0)/2,0.24,127,IMP_Y0-Y0,0.42,MI["zhuque"])
# Axial continuation into the walled core, deliberately narrower and identified as a game circulation route.
roads.box(0,(IMP_Y0+PAL_Y1)/2,0.22,44,PAL_Y1-IMP_Y0,0.36,MI["road"])
# Short market approach spurs, with plazas at the market gates.
for mx in (-2400.0,2400.0):
    roads.box(mx,-850,0.21,28,460,0.30,MI["lane"])
    roads.box(mx,-850,0.28,110,90,0.45,MI["zhuque"])
roads.object("全城主路网_11南北街与14东西街",COL_ROADS,
             "A/B｜全城工作边界与朱雀大街宽度有公开资料锚点；主街网格其余部分为尺度化复原",
             {"NorthSouthStreetAlignments":11,"EastWestStreetAlignments":14,
              "ZhuqueAvenueWidth_m":127.0})
# Drainage channels along Zhuque Avenue, plus small bridges at selected cross streets.
drain=MeshBuilder()
for x in (-78,78):
    drain.box(x,(Y0+IMP_Y0)/2,0.48,3.6,IMP_Y0-Y0,0.50,MI["water"])
for y in (-3683.33,-1983.33,-850.0):
    for x in (-78,78):
        drain.box(x,y,1.65,16,44,2.2,MI["stone"])
drain.object("朱雀大街排水渠与桥板_位置示意",COL_ROADS,
             "B/C｜沟渠形态依据公开考古报道作游戏表现；具体延伸为示意")

# --- Outer city secondary lane wayfinding: courtyards will remain separate and replaceable ---
# A shared low-detail verge and gate-marker pass reinforces game-scale navigation without filling the axial view.
street_props=MeshBuilder()
rng_trees=random.Random(90210)
# tree rows follow major street edges, avoiding the open axial sightline, core and market interiors.
for x in NS_AXES:
    if abs(x) < 1:
        continue
    off=34.0
    for j in range(30):
        y=Y0+140+j*270
        if IMP_Y0 < y < PAL_Y1 and IMP_X0 < x < IMP_X1:
            continue
        if any(abs(y-q)<58 for q in EW_AXES):
            continue
        if any(abs(x-mx)<870 and -1450<y<-250 for mx in (-2400,2400)):
            continue
        add_tree(street_props,x+off,y,0.76,1000+j+int(x))
        if j%2==0:
            add_tree(street_props,x-off,y+36,0.70,2000+j+int(x))
for y in EW_AXES:
    if IMP_Y0 < y < PAL_Y1:
        segments=[(X0,IMP_X0-35),(IMP_X1+35,X1)]
    else:
        segments=[(X0,X1)]
    for xa,xb in segments:
        for j in range(max(0,int((xb-xa)/310))):
            x=xa+110+j*310
            if any(abs(x-v)<65 for v in NS_AXES):
                continue
            if any(abs(y-my)<660 and abs(x-mx)<950 for mx in (-2400,2400) for my in (-850,)):
                continue
            add_tree(street_props,x,y+30,0.72,3000+j+int(y))
street_props.object("主街树列_可替换低模",COL_PROPS,
                    "C｜街树作为玩法与识路点景，树种、间距、具体点位均为游戏推定")

# --- Palace City + Imperial City shared wall framework and explicit axial gates ---
corewalls=MeshBuilder()
wall_with_gates(corewalls,IMP_X0,IMP_Y0,IMP_X1,IMP_Y0,24,12,2,MI["outer_wall"],[(0,90)],True,100)
wall_with_gates(corewalls,IMP_X0,IMP_Y1,IMP_X1,IMP_Y1,24,12,2,MI["outer_wall"],[(0,76)],True,100)
wall_with_gates(corewalls,IMP_X0,IMP_Y0,IMP_X0,IMP_Y1,24,12,2,MI["outer_wall"],[((IMP_Y0+IMP_Y1)*0.5,72)],True,100)
wall_with_gates(corewalls,IMP_X1,IMP_Y0,IMP_X1,IMP_Y1,24,12,2,MI["outer_wall"],[((IMP_Y0+IMP_Y1)*0.5,72)],True,100)
wall_with_gates(corewalls,PAL_X0,PAL_Y0,PAL_X1,PAL_Y0,26,14,2,MI["palace_wall"],[(0,84)],True,95)
wall_with_gates(corewalls,PAL_X0,PAL_Y1,PAL_X1,PAL_Y1,26,14,2,MI["palace_wall"],[(0,70)],True,95)
wall_with_gates(corewalls,PAL_X0,PAL_Y0,PAL_X0,PAL_Y1,26,14,2,MI["palace_wall"],[((PAL_Y0+PAL_Y1)*0.5,72)],True,95)
wall_with_gates(corewalls,PAL_X1,PAL_Y0,PAL_X1,PAL_Y1,26,14,2,MI["palace_wall"],[((PAL_Y0+PAL_Y1)*0.5,72)],True,95)
corewalls.object("太极宫宫城与皇城墙体_尺度化复原",COL_CORE,
                 "A/B｜宫城与皇城近似外框锚定公开资料；墙高、厚度、垛口及门楼为游戏表达",
                 {"ImperialCityApprox_m":"2830 x 1770","PalaceCityApprox_m":"2820 x 1490"})
for label,cx,cy,width,depth,height,along_x,wall_mat in [
    ("朱雀门",0,IMP_Y0,90,36,12,True,MI["outer_wall"]),
    ("承天门",0,PAL_Y0,84,38,14,True,MI["palace_wall"]),
    ("宫城北门",0,PAL_Y1,70,36,14,True,MI["palace_wall"]),
    ("皇城西门",IMP_X0,(IMP_Y0+IMP_Y1)/2,72,36,12,False,MI["outer_wall"]),
    ("皇城东门",IMP_X1,(IMP_Y0+IMP_Y1)/2,72,36,12,False,MI["outer_wall"]),
    ("宫城西门",PAL_X0,(PAL_Y0+PAL_Y1)/2,72,38,14,False,MI["palace_wall"]),
    ("宫城东门",PAL_X1,(PAL_Y0+PAL_Y1)/2,72,38,14,False,MI["palace_wall"]),
]:
    b=MeshBuilder()
    add_gatehouse(b,cx,cy,width,depth,height,along_x,wall_mat,MI["pal_roof"],1.18)
    b.object(label+"_门楼体量",COL_CORE,
             "A/B｜主门轴线参考公开资料；门楼造型与高度为游戏适配",
             {"Landmark":label})

# Palace core: road/courts/halls form a legible approach, not exact archaeological foundations.
core=MeshBuilder()
# inner courts, tree courts, cross walls and ponds
for x in (-920,-460,460,920):
    line_box(core,x,IMP_Y1+70,x,PAL_Y1-55,5.5,4.5,2,MI["palace_wall"])
for y in (2980,3370,3750):
    line_box(core,PAL_X0+80,y,PAL_X1-80,y,5.5,4.5,2,MI["palace_wall"])
# Water courts and garden strips stay away from the main processional sightline.
for x in (-1120,1120):
    core.box(x,3260,0.45,118,360,0.7,MI["water"])
    core.box(x,3780,0.45,170,112,0.7,MI["water"])
    for yy in (3140,3430,3720,3920): add_tree(core,x+160,yy,0.82,int(x+yy))
# axial hall sequence inside Taiji Palace
add_hall(core,0,2840,170,100,19,12,MI["plaster"],MI["pal_roof"],raised=9,hipped=True)
add_hall(core,0,3230,215,135,23,15,MI["plaster"],MI["pal_roof"],raised=10,hipped=True)
add_hall(core,0,3650,195,126,21,14,MI["plaster"],MI["pal_roof"],raised=10,hipped=True)
add_hall(core,0,3950,145,88,17,10,MI["plaster"],MI["pal_roof"],raised=8,hipped=True)
for cx,cy,w,d in [(-600,3090,112,74),(600,3090,112,74),(-720,3510,125,82),(720,3510,125,82),
                  (-860,3830,108,72),(860,3830,108,72)]:
    add_hall(core,cx,cy,w,d,13,8,MI["plaster"],MI["roof2"],raised=6,hipped=False,columns=False)
# Imperial offices: distinct paired courtyards south of palace city.
admin_rng=random.Random(308)
for side in (-1,1):
    for row_y in (1080,1430,1790,2160,2440):
        for j in range(2):
            cx=side*admin_rng.uniform(360,1180)
            cy=row_y+admin_rng.uniform(-45,45)
            w=admin_rng.uniform(118,188); d=admin_rng.uniform(80,125)
            # court outline, leaving an entry on the south side
            line_box(core,cx-w/2,cy-d/2,cx+w/2,cy-d/2,4.0,4.0,2,MI["ward_wall"])
            line_box(core,cx-w/2,cy+d/2,cx+w/2,cy+d/2,4.0,4.0,2,MI["ward_wall"])
            line_box(core,cx-w/2,cy-d/2,cx-w/2,cy+d/2,4.0,4.0,2,MI["ward_wall"])
            line_box(core,cx+w/2,cy-d/2,cx+w/2,cy+d/2,4.0,4.0,2,MI["ward_wall"])
            add_hall(core,cx,cy+15,w*0.62,d*0.35,10,6,MI["plaster"],MI["roof"],raised=5,hipped=False,columns=False)
            add_hall(core,cx-w*0.30,cy-d*0.20,w*0.20,d*0.34,7,4,MI["house2"],MI["roof"],raised=3,hipped=False,columns=False)
            add_hall(core,cx+w*0.30,cy-d*0.20,w*0.20,d*0.34,7,4,MI["house"],MI["roof2"],raised=3,hipped=False,columns=False)
core.object("太极宫殿宇与皇城官署院落_推定游戏布局",COL_CORE,
            "C｜建筑内部位置、分区和具体基址为推定游戏填充；非逐座考古实测",
            {"Architecture":"Tang-inspired low-poly static environment"})

# --- Daming Palace: external NE appendage, sharing the city's north wall as its south wall ---
dm=MeshBuilder()
for old in list(COL_DAMING.objects):
    bpy.data.objects.remove(old,do_unlink=True)
D_POLY=[(DMP_SOUTH_X0,Y1),(DMP_SOUTH_X1,Y1),(DMP_SOUTH_X1,5367.0),
        (3498.0,DMP_NORTH_Y),(DMP_SOUTH_X0,DMP_NORTH_Y),(DMP_WEST_BULGE_X,DMP_WEST_BULGE_Y)]
# A green outer precinct makes the palace read as a separate block beyond the gridded city.
D_LAND=[(2100.0,Y1),(4300.0,Y1),(4240.0,5400.0),(3710.0,6760.0),
        (2180.0,6760.0),(1900.0,5380.0)]
for poly,z,mat_i in [(D_LAND,2.015,MI["green"]),(D_POLY,2.10,MI["ground"])]:
    k=len(dm.vertices)
    dm.vertices.extend([(x,y,z) for x,y in poly])
    dm.faces.append(tuple(k+i for i in range(len(poly))))
    dm.material_ids.append(mat_i)

def palace_wall_segment(builder,p1,p2,thickness=20.0,height=16.0,z0=2.0,mat_i=MI["palace_wall"]):
    dx,dy=p2[0]-p1[0],p2[1]-p1[1]
    length=math.hypot(dx,dy)
    nx,ny=-dy/length*thickness/2,dx/length*thickness/2
    k=len(builder.vertices)
    for z in (z0,z0+height):
        builder.vertices.extend([(p1[0]+nx,p1[1]+ny,z),(p2[0]+nx,p2[1]+ny,z),
                                 (p2[0]-nx,p2[1]-ny,z),(p1[0]-nx,p1[1]-ny,z)])
    builder.faces.extend([(k,k+3,k+2,k+1),(k+4,k+5,k+6,k+7),
                          (k,k+1,k+5,k+4),(k+1,k+2,k+6,k+5),
                          (k+2,k+3,k+7,k+6),(k+3,k,k+4,k+7)])
    builder.material_ids.extend([mat_i]*6)

# The first/southern edge is the existing north wall of Chang'an; build the other five edges.
for i in range(1,len(D_POLY)):
    palace_wall_segment(dm,D_POLY[i],D_POLY[(i+1)%len(D_POLY)])
for x,y in [D_POLY[i] for i in range(1,len(D_POLY))]:
    dm.box(x,y,22,36,36,24,MI["palace_wall"])
    dm.hipped(x,y,46,46,34,18,MI["pal_roof"])

# Danfeng Gate occupies the shared north-wall passage; label the existing gatehouse accordingly.
dmgate=bpy.data.objects.get("外郭北门_03_门楼")
if dmgate:
    dmgate.name="丹凤门_大明宫与北郭墙共址_门楼"
    dmgate["Landmark"]="Danfeng Gate; shared Daming Palace / city north wall"

# Imperial approach, broad terraces, and the Hanyuan-Xuanzheng-Zichen north-south axis.
dm.box(3200,5260,2.45,74,1840,0.65,MI["stone"])
dm.box(3200,4630,2.50,580,270,0.8,MI["stone"])
dm.box(3200,4830,2.55,440,310,1.0,MI["stone"])
add_hall(dm,3200,4830,320,220,26,22,MI["plaster"],MI["pal_roof"],raised=18,hipped=True)
dm.box(3200,5420,2.50,360,250,0.8,MI["stone"])
add_hall(dm,3200,5420,260,165,22,18,MI["plaster"],MI["pal_roof"],raised=14,hipped=True)
dm.box(3200,5890,2.50,330,220,0.8,MI["stone"])
add_hall(dm,3200,5890,230,145,20,16,MI["plaster"],MI["pal_roof"],raised=12,hipped=True)
# Secondary palace courts and halls keep the precinct from reading as three isolated symbols.
for cx,cy,w,d,roof in [(2700,5160,190,122,MI["roof2"]),(3700,5160,176,112,MI["roof"]),
                       (2725,5730,176,112,MI["roof2"]),(3680,5730,190,122,MI["roof"]),
                       (2860,6060,145,92,MI["roof2"]),(3510,6060,145,92,MI["roof2"])]:
    line_box(dm,cx-w/2,cy-d/2,cx+w/2,cy-d/2,5.5,4.2,2.0,MI["palace_wall"])
    line_box(dm,cx-w/2,cy+d/2,cx+w/2,cy+d/2,5.5,4.2,2.0,MI["palace_wall"])
    line_box(dm,cx-w/2,cy-d/2,cx-w/2,cy+d/2,5.5,4.2,2.0,MI["palace_wall"])
    line_box(dm,cx+w/2,cy-d/2,cx+w/2,cy+d/2,5.5,4.2,2.0,MI["palace_wall"])
    add_hall(dm,cx,cy,w*0.62,d*0.58,15,11,MI["plaster"],roof,raised=8,hipped=True)
    add_hall(dm,cx-w*0.27,cy-d*0.22,w*0.20,d*0.25,9,6,MI["house2"],roof,raised=4,hipped=False,columns=False)
    add_hall(dm,cx+w*0.27,cy-d*0.22,w*0.20,d*0.25,9,6,MI["house"],roof,raised=4,hipped=False,columns=False)
# Taiye Pond and wooded garden pavilions in the northern precinct.
dm.box(3200,6240,2.35,650,245,0.7,MI["water"])
dm.box(2850,6175,2.32,155,90,0.65,MI["water"])
add_pavilion(dm,2825,6360,46,36,0,MI["roof2"])
add_pavilion(dm,3560,6360,46,36,0,MI["roof2"])
add_pavilion(dm,3200,6500,40,32,0,MI["pal_roof"])
court_specs=[(2500,4780,MI["roof2"]),(3820,4780,MI["roof"]),
             (2460,5350,MI["roof"]),(3790,5350,MI["roof2"]),
             (2510,5850,MI["pal_roof"]),(3720,5830,MI["roof2"])]
for idx,(cx,cy,roofmat) in enumerate(court_specs):
    cw,ch=205.0,150.0
    # Enclosed service/official compounds, each with a gate opening and three buildings.
    line_box(dm,cx-cw/2,cy-ch/2,cx-20,cy-ch/2,5.5,4.5,2.0,MI["palace_wall"])
    line_box(dm,cx+20,cy-ch/2,cx+cw/2,cy-ch/2,5.5,4.5,2.0,MI["palace_wall"])
    line_box(dm,cx-cw/2,cy+ch/2,cx+cw/2,cy+ch/2,5.5,4.5,2.0,MI["palace_wall"])
    line_box(dm,cx-cw/2,cy-ch/2,cx-cw/2,cy+ch/2,5.5,4.5,2.0,MI["palace_wall"])
    line_box(dm,cx+cw/2,cy-ch/2,cx+cw/2,cy+ch/2,5.5,4.5,2.0,MI["palace_wall"])
    add_hall(dm,cx,cy+14,126,78,12,8,MI["plaster"],roofmat,raised=6,hipped=True)
    add_hall(dm,cx-57,cy-42,48,34,8,5,MI["house2"],MI["roof2"],raised=4,hipped=False,columns=False)
    add_hall(dm,cx+57,cy-42,48,34,8,5,MI["house"],MI["roof"],raised=4,hipped=False,columns=False)
# Roofed galleries connect the courts to the main ceremonial axis.
for cx,cy in [(2820,4930),(3580,4930),(2820,5480),(3580,5480),(2820,5980),(3580,5980)]:
    dm.box(cx,cy,6.0,16,210,8,MI["wood"])
    dm.hipped(cx,cy,34,220,10,5,MI["roof2"])
# Planted garden belts and small pavilions frame Taiye Pond and the outer courts.
for px,py in [(2310,4700),(2370,5100),(2320,5580),(2400,6100),
              (3880,4600),(3940,5050),(3890,5480),(3650,6250)]:
    add_pavilion(dm,px,py,34,28,0,MI["roof2"])
def point_in_daming(x,y,poly):
    inside=False; j=len(poly)-1
    for i in range(len(poly)):
        xi,yi=poly[i]; xj,yj=poly[j]
        if ((yi>y)!=(yj>y)) and x<(xj-xi)*(y-yi)/(yj-yi+1e-9)+xi:
            inside=not inside
        j=i
    return inside
garden_rng=random.Random(7401); planted=0
for i in range(180):
    tx=garden_rng.uniform(2180,4010); ty=garden_rng.uniform(4450,6500)
    if not point_in_daming(tx,ty,D_POLY): continue
    if abs(tx-3200)<500 and 4700<ty<6100: continue
    if any(abs(tx-cx)<128 and abs(ty-cy)<96 for cx,cy,_ in court_specs): continue
    add_tree(dm,tx,ty,garden_rng.uniform(1.0,1.45),i+7401); planted+=1
    if planted>=34: break
dm.object("大明宫_城外东北楔形宫苑_约3.74平方公里",COL_DAMING,
          "A/B｜城外东北、南墙与北郭墙共址及遗址范围参考公开资料；未发掘殿址与园林为游戏示意",
          {"Landmark":"Daming Palace","ApproxArea_km2":3.745,"ApproxPerimeter_m":7494,
           "Location":"Northeast outside city; shares southern wall with north city wall"})

# --- East/West Markets: dense, readable trade districts with gate plazas and shop lanes ---
def build_market(name, cells, seed):
    b=MeshBuilder(); rng=random.Random(seed)
    x0=min(X0+c*CELL_W for c,r in cells)+14
    x1=max(X0+(c+1)*CELL_W for c,r in cells)-14
    y0=min(Y0+r*CELL_H for c,r in cells)+14
    y1=max(Y0+(r+1)*CELL_H for c,r in cells)-14
    t,h=10,6.5
    wall_with_gates(b,x0,y0,x1,y0,t,h,2,MI["ward_wall"],[(x0+(x1-x0)*0.5,52)],False)
    wall_with_gates(b,x0,y1,x1,y1,t,h,2,MI["ward_wall"],[(x0+(x1-x0)*0.5,52)],False)
    wall_with_gates(b,x0,y0,x0,y1,t,h,2,MI["ward_wall"],[(y0+(y1-y0)*0.5,44)],False)
    wall_with_gates(b,x1,y0,x1,y1,t,h,2,MI["ward_wall"],[(y0+(y1-y0)*0.5,44)],False)
    cx,cy=(x0+x1)/2,(y0+y1)/2
    # Broad cross-market promenades and an open central gathering court.
    b.box(cx,cy,0.20,36,y1-y0-28,0.32,MI["road"])
    b.box(cx,cy,0.21,x1-x0-28,34,0.32,MI["road"])
    b.box(cx,cy,0.38,190,155,0.55,MI["stone"])
    b.cylinder(cx,cy,0.70,19,1.2,MI["water"],12)
    # A compact 16x9 row matrix of shops, arcades and cloth canopies; leave streets between rows.
    nx,ny=16,9
    sx=(x1-x0-170)/nx; sy=(y1-y0-150)/ny
    for ix in range(nx):
        for iy in range(ny):
            px=x0+85+(ix+0.5)*sx
            py=y0+75+(iy+0.5)*sy
            if abs(px-cx)<130 or abs(py-cy)<110:
                continue
            bw=min(43,sx*0.75)*rng.uniform(0.82,1.05)
            bd=min(27,sy*0.72)*rng.uniform(0.82,1.08)
            bh=rng.uniform(6.5,9.5)
            wallmat=rng.choice([MI["house"],MI["house2"],MI["plaster"]])
            roofmat=rng.choice([MI["roof"],MI["roof2"]])
            b.box(px,py,2+bh/2,bw,bd,bh,wallmat)
            if rng.random()<0.38:
                b.hipped(px,py,bw+7,bd+7,2+bh,3.8,roofmat)
            else:
                b.gable(px,py,bw+7,bd+8,2+bh,3.6,roofmat)
            # Red-brown market canopy on the street-facing edge, not a modern awning.
            b.box(px,py-bd*0.67,2+bh+0.5,bw*0.82,5.0,1.4,MI["awning"])
            b.box(px,py-bd*0.66,4.2,bw*0.78,1.8,2.2,MI["wood"])
            if (ix+iy)%13==0:
                b.box(px+bw*0.60,py,10,bw*0.16,bd*0.16,9,MI["wood"])
    # Gate pylons and market entry marker.
    for gx,gy in [(cx,y0),(cx,y1),(x0,cy),(x1,cy)]:
        if abs(gy-y0)<1 or abs(gy-y1)<1:
            b.box(gx,gy,13,32,18,22,MI["ward_wall"])
            b.hipped(gx,gy,47,35,25,13,MI["pal_roof"])
        else:
            b.box(gx,gy,13,18,32,22,MI["ward_wall"])
            b.hipped(gx,gy,35,47,25,13,MI["pal_roof"])
    b.object(name,COL_MARKETS,
             "C｜市坊内部商铺、摊棚和巷道为游戏密度设计；不声称逐店址复原",
             {"MarketFootprint_m":f"{x1-x0:.1f} x {y1-y0:.1f}","ShopRows":ny,"ShopColumns":nx})
    return (x0,x1,y0,y1)

WEST_MARKET_BOUNDS=build_market("西市_市门_交叉巷_密集店铺",WEST_MARKET_CELLS,7101)
EAST_MARKET_BOUNDS=build_market("东市_市门_交叉巷_密集店铺",EAST_MARKET_CELLS,7102)

# --- The 108 walled wards: unique deterministic parcels, courtyards, alleys and roof clusters ---
ward_list=sorted(WARD_CELLS,key=lambda cr:(cr[1],cr[0]))
ward_bounds_by_cell={}
for ward_id,(c,r) in enumerate(ward_list,1):
    # Streets remain open between every parcel and the public grid; buildings never eat into the avenues.
    x0,x1,y0,y1=cell_bounds(c,r,inset=29)
    ward_bounds_by_cell[(c,r)]=(x0,x1,y0,y1)
    b=MeshBuilder(); rng=random.Random(40000+ward_id*17+c*101+r*73)
    h=4.8; t=6.0
    gatew=22.0
    # The four ward gates vary slightly by block to avoid a copy-pasted silhouette.
    offsets=[rng.uniform(-0.18,0.18) for _ in range(4)]
    wall_with_gates(b,x0,y0,x1,y0,t,h,2,MI["ward_wall"],[(min(x1-gatew,max(x0+gatew,(x0+x1)/2+offsets[0]*(x1-x0))),gatew)],False)
    wall_with_gates(b,x0,y1,x1,y1,t,h,2,MI["ward_wall"],[(min(x1-gatew,max(x0+gatew,(x0+x1)/2+offsets[1]*(x1-x0))),gatew)],False)
    wall_with_gates(b,x0,y0,x0,y1,t,h,2,MI["ward_wall"],[(min(y1-gatew,max(y0+gatew,(y0+y1)/2+offsets[2]*(y1-y0))),gatew)],False)
    wall_with_gates(b,x1,y0,x1,y1,t,h,2,MI["ward_wall"],[(min(y1-gatew,max(y0+gatew,(y0+y1)/2+offsets[3]*(y1-y0))),gatew)],False)
    # Gate piers make openings legible from the elevated game camera.
    for gx,gy,vertical in [((x0+x1)/2,y0,False),((x0+x1)/2,y1,False),(x0,(y0+y1)/2,True),(x1,(y0+y1)/2,True)]:
        if vertical:
            b.box(gx,gy-15,5,8,5,6,MI["ward_wall"]); b.box(gx,gy+15,5,8,5,6,MI["ward_wall"])
        else:
            b.box(gx-15,gy,5,5,8,6,MI["ward_wall"]); b.box(gx+15,gy,5,5,8,6,MI["ward_wall"])
    # Intra-ward lanes: 10–16 m wide, deliberately below the 35–42 m arterial tier.
    usable_w=x1-x0-84; usable_h=y1-y0-84
    nc=3 if usable_w>540 else 2
    nr=max(3,min(7,int(usable_h/115)))
    plot_gap=18.0
    plot_w=(usable_w-(nc-1)*plot_gap)/nc
    plot_h=(usable_h-(nr-1)*plot_gap)/nr
    start_x=x0+42+plot_w/2
    start_y=y0+42+plot_h/2
    for ix in range(nc):
        for iy in range(nr):
            px=start_x+ix*(plot_w+plot_gap)
            py=start_y+iy*(plot_h+plot_gap)
            # courtyard perimeter with a south entry gap
            wt=2.1; wh=3.2
            wall_with_gates(b,px-plot_w*0.43,py-plot_h*0.42,px+plot_w*0.43,py-plot_h*0.42,wt,wh,2,MI["ward_wall"],[(px,18)],False)
            line_box(b,px-plot_w*0.43,py+plot_h*0.42,px+plot_w*0.43,py+plot_h*0.42,wt,wh,2,MI["ward_wall"])
            line_box(b,px-plot_w*0.43,py-plot_h*0.42,px-plot_w*0.43,py+plot_h*0.42,wt,wh,2,MI["ward_wall"])
            line_box(b,px+plot_w*0.43,py-plot_h*0.42,px+plot_w*0.43,py+plot_h*0.42,wt,wh,2,MI["ward_wall"])
            main_w=min(114,plot_w*0.60); main_d=min(45,plot_h*0.36)
            main_x=px+rng.uniform(-8,8); main_y=py+plot_h*0.13
            add_small_house(b,main_x,main_y,main_w,main_d,rng.uniform(8,10),
                            rng.choice([MI["roof"],MI["roof2"]]),rng.choice([MI["house"],MI["house2"]]),ward_id*991+ix*23+iy)
            wing_w=min(62,plot_w*0.30); wing_d=min(31,plot_h*0.25)
            for side in (-1,1):
                wx=px+side*plot_w*0.28
                wy=py-plot_h*0.14
                add_small_house(b,wx,wy,wing_w,wing_d,rng.uniform(6.5,8.2),
                                rng.choice([MI["roof"],MI["roof2"]]),rng.choice([MI["house"],MI["house2"]]),ward_id*1231+ix*29+iy+side)
            if rng.random()<0.66:
                bw=min(50,plot_w*0.28); bd=min(27,plot_h*0.22)
                add_small_house(b,px+rng.choice([-1,1])*plot_w*0.12,py-plot_h*0.31,bw,bd,6.2,
                                MI["roof"],MI["house2"],ward_id*1559+ix+iy)
            if (ix+iy+ward_id)%7==0:
                add_tree(b,px+plot_w*0.18,py+plot_h*0.08,0.46,ward_id*17+ix*3+iy)
            if (ix+iy+ward_id)%9==0:
                b.cylinder(px-plot_w*0.19,py-plot_h*0.04,2,2.6,1.6,MI["stone"],8)
    obj=b.object(f"坊_{ward_id:03d}_院落巷道低模_推定",COL_WARDS,
                 "C｜坊内街巷与院宅为游戏低模填充，不是宅院考古定位",
                 {"WardID":ward_id,"GridCell":f"{c},{r}","AreaRole":"ward","LodHint":"district proxy"})

# --- 34 civic, monastery, garden and palace-ground parcels ---
SPECIAL_PRESETS={
    "palace": ("兴庆宫_概念布局","兴庆宫", "palace"),
    "pagoda": ("大慈恩寺与大雁塔_示意","大慈恩寺·大雁塔", "pagoda"),
    "garden": ("曲江池与园林_示意","曲江池", "garden"),
}
site_rng=random.Random(3801)
site_types=["temple","garden","civic","temple","garden","open_court"]
for c,r in sorted(SPECIAL_CELLS,key=lambda cr:(cr[1],cr[0])):
    x0,x1,y0,y1=cell_bounds(c,r,inset=36)
    cx,cy=(x0+x1)/2,(y0+y1)/2
    if (c,r) in SPECIAL_NAMED:
        public_name,kind=SPECIAL_NAMED[(c,r)]
        display_name=SPECIAL_PRESETS[kind][1]
    else:
        kind=site_rng.choice(site_types)
        display_name={"temple":"寺院院落_推定","garden":"园林水院_推定","civic":"官署与仓院_推定","open_court":"公共广场与树院_推定"}[kind]
        public_name=f"公共用地_{c:02d}_{r:02d}_{display_name}"
    b=MeshBuilder(); rng=random.Random(6700+c*131+r*37)
    # Low site walls keep civic grounds distinct from dense ward roofs.
    wall_with_gates(b,x0,y0,x1,y0,5.0,3.8,2,MI["ward_wall"],[(cx,24)],False)
    wall_with_gates(b,x0,y1,x1,y1,5.0,3.8,2,MI["ward_wall"],[(cx,24)],False)
    wall_with_gates(b,x0,y0,x0,y1,5.0,3.8,2,MI["ward_wall"],[(cy,24)],False)
    wall_with_gates(b,x1,y0,x1,y1,5.0,3.8,2,MI["ward_wall"],[(cy,24)],False)
    if kind=="pagoda":
        # Seven-level landmark silhouette; footprint remains separate from the public research area.
        add_hall(b,cx,cy-60,150,85,17,13,MI["plaster"],MI["pal_roof"],raised=9,hipped=True)
        basew,based=62,62
        for level in range(7):
            ww=basew*(0.86**level); dd=based*(0.86**level)
            z=4+level*8.4
            b.box(cx,cy+105,z+2.8,ww,dd,5.6,MI["plaster"])
            b.box(cx,cy+105,z+5.0,ww+10,dd+10,1.5,MI["wood"])
            b.hipped(cx,cy+105,ww+18,dd+18,z+5.8,7.2*(0.91**level),MI["pal_roof"])
        b.cylinder(cx,cy+105,64,2.2,25,MI["gold"],8)
        add_tree(b,cx-190,cy+150,0.82,31); add_tree(b,cx+190,cy+150,0.82,32)
        add_tree(b,cx-180,cy-180,0.82,33); add_tree(b,cx+180,cy-180,0.82,34)
    elif kind=="garden":
        b.box(cx+85,cy+65,0.45,255,118,0.75,MI["water"])
        b.box(cx-105,cy-115,0.45,120,72,0.75,MI["water"])
        b.box(cx,cy,1.2,16,390,1.8,MI["stone"])
        b.box(cx,cy,1.2,440,16,1.8,MI["stone"])
        add_pavilion(b,cx-225,cy+185,45,35,0,MI["roof2"])
        add_pavilion(b,cx+230,cy-190,42,32,0,MI["roof2"])
        add_hall(b,cx-210,cy-190,86,56,10,7,MI["plaster"],MI["roof2"],raised=5,hipped=True,columns=False)
        for k in range(16):
            tx=cx+rng.uniform(-330,330); ty=cy+rng.uniform(-220,220)
            if abs(tx-cx)<125 and abs(ty-cy)<95: continue
            add_tree(b,tx,ty,rng.uniform(0.55,0.82),k+c*17+r*31)
    elif kind=="palace":
        b.box(cx+170,cy+110,0.45,250,110,0.7,MI["water"])
        add_hall(b,cx,cy+100,165,96,18,14,MI["plaster"],MI["pal_roof"],raised=8,hipped=True)
        add_hall(b,cx-180,cy-120,92,58,11,8,MI["plaster"],MI["roof2"],raised=5,hipped=True,columns=False)
        add_hall(b,cx+180,cy-120,92,58,11,8,MI["plaster"],MI["roof2"],raised=5,hipped=True,columns=False)
        for k in range(12): add_tree(b,cx+rng.uniform(-330,330),cy+rng.uniform(-230,230),0.66,k+c)
    elif kind=="temple":
        add_hall(b,cx,cy+70,145,90,16,11,MI["plaster"],MI["roof2"],raised=8,hipped=True)
        add_hall(b,cx-170,cy-125,72,50,10,7,MI["plaster"],MI["roof2"],raised=5,hipped=True,columns=False)
        add_hall(b,cx+170,cy-125,72,50,10,7,MI["plaster"],MI["roof2"],raised=5,hipped=True,columns=False)
        for k in range(8): add_tree(b,cx+rng.uniform(-300,300),cy+rng.uniform(-215,215),0.58,k+r)
    elif kind=="civic":
        for dx,dy,w,d in [(-170,95,145,78),(0,95,145,78),(170,95,145,78),(-95,-120,115,62),(95,-120,115,62)]:
            add_hall(b,cx+dx,cy+dy,w,d,12,7,MI["house"],MI["roof2"],raised=6,hipped=False,columns=False)
        b.box(cx,cy-215,2.5,410,4,5,MI["ward_wall"])
    else:
        b.box(cx,cy,0.42,330,175,0.7,MI["water"])
        add_pavilion(b,cx-210,cy+175,42,32,0,MI["roof2"])
        for k in range(9): add_tree(b,cx+rng.uniform(-330,330),cy+rng.uniform(-220,220),0.58,k+c*4)
    b.object(public_name,COL_CIVIC,
             "C｜公共用地类型与街区内坐标为概念填充；仅作游戏场景使用",
             {"GridCell":f"{c},{r}","AreaRole":kind,"Evidence":"C - inferred game layout"})

# --- Labels and cartographic notes (render only; excluded from GLB) ---
font=None
for path in ["/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
             "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
             "/usr/share/fonts/truetype/noto/NotoSansCJKsc-Regular.otf"]:
    if os.path.exists(path):
        try:
            font=bpy.data.fonts.load(path); break
        except Exception:
            pass
if font is None:
    try:
        import subprocess
        font_path=subprocess.check_output(["fc-match","-f","%{file}","Noto Sans CJK SC"],text=True).strip()
        font=bpy.data.fonts.load(font_path)
    except Exception:
        font=None


def add_text(name,body,loc,size,mat_index=MI["ink"],align='CENTER'):
    curve=bpy.data.curves.new(name,'FONT')
    curve.body=body; curve.size=size; curve.align_x=align; curve.align_y='CENTER'
    curve.extrude=0.0; curve.space_character=1.12
    if font: curve.font=font
    obj=bpy.data.objects.new(name,curve); COL_LABELS.objects.link(obj)
    obj.location=loc; curve.materials.append(MATS[mat_index]); obj["用途"]="总览图标注，不是游戏几何"
    return obj

label_z=155
add_text("地图标题","唐长安城｜全城尺度游戏地图",(-4400,4665,label_z),105,MI["ink"],align='LEFT')
add_text("地图副标题","9.6 × 8.5 km 郭城 + 东北城外大明宫（约 3.74 km²）· 108 坊 · 1 BU = 1 m",(-4380,4515,label_z),48,MI["ink"],align='LEFT')
add_text("太极宫标注","太极宫 / 宫城",(0,3910,label_z),82,MI["ivory"])
add_text("皇城标注","皇城 / 官署区",(0,1910,label_z),74,MI["ivory"])
add_text("大明宫标注","大明宫 · 郭城外东北",(3100,6665,label_z),76,MI["ink"])
add_text("丹凤门标注","丹凤门",(3200,4325,label_z),44,MI["ivory"])
add_text("东市标注","东市",(2400,-235,label_z),76,MI["ivory"])
add_text("西市标注","西市",(-2400,-235,label_z),76,MI["ivory"])
add_text("朱雀大街标注","朱雀大街 · 约127 m",(0,-1750,label_z),54,MI["ink"])
add_text("明德门标注","明德门",(0,-4050,label_z),63,MI["ivory"])
add_text("大雁塔标注","大雁塔",(2000,-1810,label_z),52,MI["ink"])
add_text("曲江池标注","曲江池与园林",(3600,-3020,label_z),48,MI["ink"])
add_text("北向标记","↑ 北",(4470,3920,label_z),80,MI["ink"])
# A true metric scale bar (1,000 m) and a compact evidence legend.
sc=MeshBuilder()
sc.box(-3890,-4630,127,1000,42,6,MI["ink"])
sc.box(-3890+250,-4630+25,131,500,20,2,MI["ivory"])
sc.object("比例尺_1000m_地图标注",COL_LABELS,"地图比例尺")
add_text("比例尺文字","0                         1 km",(-3890,-4562,label_z),36,MI["ivory"],align='LEFT')
add_text("证据说明","城郭骨架 A/B · 坊内宅院/巷道与部分地标为游戏推定 C",(2550,-4560,label_z),37,MI["ink"],align='CENTER')

# --- Camera, light and scene settings ---
scene=bpy.context.scene
try:
    scene.render.engine='BLENDER_EEVEE_NEXT'
except Exception:
    scene.render.engine='BLENDER_EEVEE'
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.film_transparent=False
scene.render.resolution_percentage=100
scene.view_settings.view_transform='Standard'
scene.view_settings.look='Medium High Contrast'
scene.render.resolution_x=3200
scene.render.resolution_y=2830
scene.render.resolution_percentage=100
scene.render.image_settings.color_depth='8'
try:
    scene.eevee.taa_render_samples=48
except Exception:
    pass
world=bpy.data.worlds.new("长安地图暖灰环境") if not bpy.data.worlds else bpy.data.worlds[0]
scene.world=world; world.use_nodes=True
world.node_tree.nodes["Background"].inputs["Color"].default_value=(0.24,0.28,0.22,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value=0.28
sun_data=bpy.data.lights.new("长安暖日光",'SUN'); sun_data.energy=1.35; sun_data.angle=math.radians(18)
sun=bpy.data.objects.new("长安暖日光",sun_data); COL_RIG.objects.link(sun)
sun.rotation_euler=(math.radians(24),math.radians(-15),math.radians(-32))


def make_camera(name,loc,target,ortho):
    data=bpy.data.cameras.new(name); data.type='ORTHO'; data.ortho_scale=ortho
    data.clip_start=0.1; data.clip_end=30000
    obj=bpy.data.objects.new(name,data); COL_RIG.objects.link(obj)
    obj.location=loc; obj.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return obj

cam_top=make_camera("Camera_全城正射带标注",(0,1200,19000),(0,1200,0),14000)
cam_iso=make_camera("Camera_郭城加城外大明宫斜俯瞰",(11200,-14500,17500),(0,1100,0),18000)
cam_daming=make_camera("Camera_大明宫游玩尺度近景",(7200,3000,5200),(3100,5450,0),3800)
cam_axis=make_camera("Camera_大明宫含元殿主轴游玩视角",(6100,3000,3100),(3200,5260,0),2400)
cam_hanyuan=make_camera("Camera_含元殿低空斜俯游戏近景",(5200,3500,2200),(3200,5200,0),1500)
cam_wall=make_camera("Camera_外郭城门与城墙防御近景",(700,-5100,360),(0,-4250,16),1450)
scene.camera=cam_top
scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=1.0
scene["Project"]="Tang Chang'an full-city game map"
scene["Footprint"]="9600 m x 8500 m outer city wall; Daming Palace is an external NE appendage"
scene["DamingPalace"]="Approx. 3.745 km2; external NE; shares south wall with city north wall"
scene["Scale"]="1 Blender Unit = 1 metre"
scene["Grid"]="11 north-south street alignments; 14 east-west street alignments"
scene["WardCount"]="108 walled ward parcels; two markets and 40 civic/special parcels kept separate"
scene["Evidence"]="A/B: city and archaeological anchors; C: inferred wards, courtyard fill and gameplay placements"
scene["Export"]="GLB static environment; labels, cameras and lights are excluded"
scene["DetailView"]="Low oblique game-map detail around Hanyuan Hall and inner courts"
scene["WallSystem"]="28 m rammed-earth core, 42 m stone foot, 36 m patrol-walk cap, paired 16 m merlons, 800 m defense-tower rhythm; illustrative game geometry"

# Render full-city and palace-detail views; the game export remains clean and label-free.
scene.camera=cam_top
scene.render.filepath=TOP_PNG
bpy.ops.render.render(write_still=True)
print("RENDERED_TOP",TOP_PNG,flush=True)
scene.camera=cam_iso
COL_LABELS.hide_render=True
scene.render.resolution_x=2800; scene.render.resolution_y=1750
scene.render.filepath=ISO_PNG
bpy.ops.render.render(write_still=True)
print("RENDERED_ISO",ISO_PNG,flush=True)
# A closer game-scale read of the corrected external Daming Palace precinct.
scene.camera=cam_daming
scene.render.resolution_x=2400; scene.render.resolution_y=1600
scene.render.filepath=DAMING_PNG
bpy.ops.render.render(write_still=True)
print("RENDERED_DAMING",DAMING_PNG,flush=True)
scene.camera=cam_axis
scene.render.resolution_x=2400; scene.render.resolution_y=1600
scene.render.filepath=DAMING_AXIS_PNG
bpy.ops.render.render(write_still=True)
print("RENDERED_DAMING_AXIS",DAMING_AXIS_PNG,flush=True)
scene.camera=cam_hanyuan
scene.render.resolution_x=1920; scene.render.resolution_y=1080
scene.render.filepath=HANYUAN_PNG
bpy.ops.render.render(write_still=True)
print("RENDERED_HANYUAN",HANYUAN_PNG,flush=True)
COL_LABELS.hide_render=False
scene.render.resolution_x=2800; scene.render.resolution_y=1750
scene.camera=cam_iso
scene.render.filepath=ISO_PNG
COL_LABELS.hide_render=True
scene.camera=cam_wall
scene.render.resolution_x=2600; scene.render.resolution_y=1500
scene.render.filepath=WALL_PNG
bpy.ops.render.render(write_still=True)
print("RENDERED_WALL",WALL_PNG,flush=True)
COL_LABELS.hide_render=False
scene.render.resolution_x=2800; scene.render.resolution_y=1750
scene.camera=cam_iso
scene.render.filepath=ISO_PNG

# Game-engine GLB: select all environment meshes, but never title typography, camera or lights.
bpy.ops.object.select_all(action='DESELECT')
exported=[]
for obj in list(scene.objects):
    if obj.type in {'CAMERA','LIGHT','FONT'} or obj.name.startswith("比例尺_"):
        continue
    if obj.name.startswith("地图标题") or obj.name.startswith("地图副标题") or obj.name.endswith("标注") or obj.name in {
        "地图标题","地图副标题","太极宫标注","皇城标注","大明宫标注","东市标注","西市标注",
        "朱雀大街标注","明德门标注","大雁塔标注","曲江池标注","北向标记","证据说明","比例尺文字"
    }:
        continue
    obj.select_set(True); exported.append(obj)
if exported:
    bpy.context.view_layer.objects.active=exported[0]
try:
    bpy.ops.export_scene.gltf(filepath=GLB,export_format='GLB',use_selection=True,
                              export_cameras=False,export_lights=False,export_yup=True)
    print("EXPORTED_GLB",GLB,"objects",len(exported),flush=True)
except Exception as exc:
    print("GLB_EXPORT_ERROR",repr(exc),flush=True)

# Save editable Blender project after both cameras and the engine export exist.
bpy.ops.object.select_all(action='DESELECT')
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("SAVED_BLEND",BLEND,flush=True)
print("WARD_COUNT",len(ward_list),"SPECIAL_CELLS",len(SPECIAL_CELLS),"MAIN_ROADS",len(NS_AXES),len(EW_AXES),flush=True)
