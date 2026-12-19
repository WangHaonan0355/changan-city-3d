import bpy
import math
from mathutils import Vector

ROOT = "/workspace/changan_fullscale"
BLEND = ROOT + "/tang_changan_fullscale_96x85km.blend"
GLB = ROOT + "/tang_changan_fullscale_96x85km.glb"
TOP_PNG = ROOT + "/tang_changan_fullscale_topdown.png"
ISO_PNG = ROOT + "/tang_changan_fullscale_3d.png"
WALL_PNG = ROOT + "/tang_changan_outer_wall_gate_detail.png"

# Preserve the city-wall centerline footprint at 9.6 x 8.5 km, 1 BU = 1 m.
X0, X1 = -4800.0, 4800.0
Y0, Y1 = -4250.0, 4250.0
WALL_T, WALL_H, WALL_Z0 = 28.0, 18.0, 2.0
SOUTH_GATES = [-3200.0, 0.0, 3200.0]
NORTH_GATES = [-3200.0, 0.0, 3200.0]
EAST_GATES = [-1983.33, 0.0, 1983.33]
WEST_GATES = [-1983.33, 0.0, 1983.33]

wall_col = bpy.data.collections.get("01_外郭城墙_门楼_护城水系")
rig_col = bpy.data.collections.get("91_相机与照明")
labels_col = bpy.data.collections.get("90_地图标注_不导出至游戏")
if not wall_col or not rig_col:
    raise RuntimeError("Expected project collections are missing; refusing to change the scene")

MATERIAL_NAMES = {
    "earth": "外郭城墙_赭灰夯土",
    "stone": "石基_灰米色",
    "wood": "木构_深栗色",
    "roof": "宫殿屋顶_暗朱红",
    "water": "水系_灰青",
}
MATS = {key: bpy.data.materials.get(name) for key, name in MATERIAL_NAMES.items()}
missing = [name for key, name in MATERIAL_NAMES.items() if MATS[key] is None]
if missing:
    raise RuntimeError("Missing project materials: " + ", ".join(missing))

class Builder:
    def __init__(self):
        self.vertices, self.faces, self.mat_ids = [], [], []
    def box(self, cx, cy, cz, sx, sy, sz, mat):
        x0, x1 = cx-sx/2, cx+sx/2
        y0, y1 = cy-sy/2, cy+sy/2
        z0, z1 = cz-sz/2, cz+sz/2
        k = len(self.vertices)
        self.vertices.extend([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
                              (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)])
        self.faces.extend([(k,k+3,k+2,k+1),(k+4,k+5,k+6,k+7),
                           (k,k+1,k+5,k+4),(k+1,k+2,k+6,k+5),
                           (k+2,k+3,k+7,k+6),(k+3,k,k+4,k+7)])
        self.mat_ids.extend([mat]*6)
    def hipped(self, cx, cy, w, d, eave_z, rise, mat):
        k = len(self.vertices)
        self.vertices.extend([(cx-w/2,cy-d/2,eave_z),(cx+w/2,cy-d/2,eave_z),
                              (cx+w/2,cy+d/2,eave_z),(cx-w/2,cy+d/2,eave_z),
                              (cx-w*.22,cy,eave_z+rise),(cx+w*.22,cy,eave_z+rise)])
        self.faces.extend([(k,k+1,k+5,k+4),(k+4,k+5,k+2,k+3),
                           (k,k+3,k+4),(k+1,k+5,k+2)])
        self.mat_ids.extend([mat]*4)
    def object(self, name, collection, props=None):
        mesh = bpy.data.meshes.new(name+"_Mesh")
        mesh.from_pydata(self.vertices, [], self.faces)
        material_order = []
        for key in self.mat_ids:
            if key not in material_order:
                material_order.append(key)
        for key in material_order:
            mesh.materials.append(MATS[key])
        slots = {key:i for i,key in enumerate(material_order)}
        for poly, key in zip(mesh.polygons, self.mat_ids):
            poly.material_index = slots[key]
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        if props:
            for key, value in props.items():
                obj[key] = value
        return obj

def add_wall_side(builder, x1, y1, x2, y2, thickness, height, z0, material, openings=None, crenels=False, pitch=16.0):
    openings = sorted(openings or [], key=lambda pair: pair[0])
    horizontal = abs(y2-y1) < 1e-6
    lo, hi = (min(x1,x2), max(x1,x2)) if horizontal else (min(y1,y2), max(y1,y2))
    axis_fixed = y1 if horizontal else x1
    cursor = lo
    for center, width in openings:
        left, right = max(lo, center-width/2), min(hi, center+width/2)
        if left > cursor+1:
            if horizontal:
                builder.box((cursor+left)/2, axis_fixed, z0+height/2, left-cursor, thickness, height, material)
            else:
                builder.box(axis_fixed, (cursor+left)/2, z0+height/2, thickness, left-cursor, height, material)
        cursor = max(cursor, right)
    if cursor < hi-1:
        if horizontal:
            builder.box((cursor+hi)/2, axis_fixed, z0+height/2, hi-cursor, thickness, height, material)
        else:
            builder.box(axis_fixed, (cursor+hi)/2, z0+height/2, thickness, hi-cursor, height, material)
    if crenels:
        count = max(1, int((hi-lo)/pitch))
        edge_offset = max(0.0, thickness/2-3.2)
        for i in range(count+1):
            p = lo+(hi-lo)*i/count
            if any(abs(p-c) < w/2+14 for c,w in openings):
                continue
            for side in (-1,1):
                if horizontal:
                    builder.box(p, axis_fixed+side*edge_offset, z0+height+3.2, 9.0, 6.0, 3.6, material)
                else:
                    builder.box(axis_fixed+side*edge_offset, p, z0+height+3.2, 6.0, 9.0, 3.6, material)

def add_gatehouse(builder, cx, cy, opening, wall_thickness, wall_h, along_x=True):
    pierw = max(8.0, opening*0.10)
    base_z = WALL_Z0
    if along_x:
        for dx in (-opening*.29,-opening*.095,opening*.095,opening*.29):
            builder.box(cx+dx,cy,base_z+wall_h/2,pierw,wall_thickness+12,wall_h,"earth")
        builder.box(cx,cy,wall_h+2,opening+22,wall_thickness+30,4,"wood")
        builder.box(cx,cy,wall_h+5,opening+38,wall_thickness+48,3.4,"roof")
        builder.hipped(cx,cy,opening+44,wall_thickness+56,wall_h+7,wall_h*.60,"roof")
    else:
        for dy in (-opening*.29,-opening*.095,opening*.095,opening*.29):
            builder.box(cx,cy+dy,base_z+wall_h/2,wall_thickness+12,pierw,wall_h,"earth")
        builder.box(cx,cy,wall_h+2,wall_thickness+30,opening+22,4,"wood")
        builder.box(cx,cy,wall_h+5,wall_thickness+48,opening+38,3.4,"roof")
        builder.hipped(cx,cy,wall_thickness+56,opening+44,wall_h+7,wall_h*.60,"roof")

# Remove just the old outer perimeter mesh and its 12 replaceable gatehouses.
for obj in list(wall_col.objects):
    if obj.name == "外郭城墙与十二门_赭灰夯土" or (obj.name.startswith("外郭") and obj.name.endswith("_门楼")):
        bpy.data.objects.remove(obj, do_unlink=True)

wall = Builder()
sides = [
    (X0,Y0,X1,Y0,[(x,82) for x in SOUTH_GATES],True),
    (X0,Y1,X1,Y1,[(x,82) for x in NORTH_GATES],True),
    (X0,Y0,X0,Y1,[(y,82) for y in WEST_GATES],False),
    (X1,Y0,X1,Y1,[(y,82) for y in EAST_GATES],False),
]
for x1,y1,x2,y2,openings,along_x in sides:
    add_wall_side(wall,x1,y1,x2,y2,42,3.0,2,"stone",openings)
    add_wall_side(wall,x1,y1,x2,y2,WALL_T,WALL_H,WALL_Z0,"earth",openings,True,16.0)
    add_wall_side(wall,x1,y1,x2,y2,36,1.4,WALL_Z0+WALL_H,"stone",openings)

# A measured defensive-tower rhythm gives the perimeter depth without changing its centerline.
wall_tower_count = 0
def add_wall_tower(cx, cy, along_x=True):
    global wall_tower_count
    if along_x:
        wall.box(cx,cy,13.0,58,48,22,"earth")
        wall.box(cx,cy,25.0,68,58,2,"stone")
        wall.box(cx,cy,30.0,38,34,8,"earth")
        wall.hipped(cx,cy,56,50,34,11,"roof")
    else:
        wall.box(cx,cy,13.0,48,58,22,"earth")
        wall.box(cx,cy,25.0,58,68,2,"stone")
        wall.box(cx,cy,30.0,34,38,8,"earth")
        wall.hipped(cx,cy,50,56,34,11,"roof")
    wall_tower_count += 1
for yy,gates in ((Y0,SOUTH_GATES),(Y1,NORTH_GATES)):
    for xx in range(int(X0+480),int(X1-300),800):
        if all(abs(xx-g)>220 for g in gates):
            add_wall_tower(float(xx),yy,True)
for xx,gates in ((X0,WEST_GATES),(X1,EAST_GATES)):
    for yy in range(int(Y0+450),int(Y1-300),800):
        if all(abs(yy-g)>220 for g in gates):
            add_wall_tower(xx,float(yy),False)

# Four corner towers and the interrupted drainage/moat traces.
for cx in (X0,X1):
    for cy in (Y0,Y1):
        wall.box(cx,cy,21,72,72,38,"earth")
        wall.box(cx,cy,42,90,90,5,"wood")
        wall.hipped(cx,cy,100,100,45,30,"roof")
for xx in (X0-58,X1+58):
    for ya,yb in [(Y0,Y0+900),(Y0+1080,Y1-1080),(Y1-900,Y1)]:
        if yb>ya:
            wall.box(xx,(ya+yb)/2,2.55,20,yb-ya,0.7,"water")
DMP_SOUTH_X0,DMP_SOUTH_X1 = 2363.0,4037.0
for yy in (Y0-58,Y1+58):
    intervals=[(X0,X0+2700),(X0+3700,X1-3700),(X1-2700,X1)]
    if abs(yy-(Y1+58))<1:
        intervals=[(X0,X0+2700),(X0+3700,X1-3700),(X1-2700,DMP_SOUTH_X0),(DMP_SOUTH_X1,X1)]
    for xa,xb in intervals:
        if xb>xa:
            wall.box((xa+xb)/2,yy,2.55,xb-xa,20,0.7,"water")
wall_obj = wall.object("外郭城墙与十二门_赭灰夯土",wall_col,{
    "City_wall_EW_m":9600.0,"City_wall_NS_m":8500.0,"Gate_count":12,
    "Core_wall_thickness_m":WALL_T,"Core_wall_height_m":WALL_H,
    "Stone_foot_width_m":42.0,"Patrol_walk_width_m":36.0,
    "Merlon_pitch_m":16.0,"Wall_tower_spacing_m":800.0,
    "Wall_tower_count":wall_tower_count,
})

for side_name,coords in (("南",SOUTH_GATES),("北",NORTH_GATES),("西",WEST_GATES),("东",EAST_GATES)):
    for idx,coord in enumerate(coords,1):
        gate=Builder()
        if side_name in ("南","北"):
            gatehouse_y=Y0 if side_name=="南" else Y1
            add_gatehouse(gate,coord,gatehouse_y,82,WALL_T,WALL_H,True)
        else:
            gatehouse_x=X0 if side_name=="西" else X1
            add_gatehouse(gate,gatehouse_x,coord,82,WALL_T,WALL_H,False)
        gate.object(f"外郭{side_name}门_{idx:02d}_门楼",wall_col,{
            "GateSide":side_name,"GateIndex":idx,"GateWidth_m":82.0,
            "Evidence":"Illustrative game geometry, not a measured reconstruction",
        })

# Dedicated oblique camera: the central south gate and a long wall run fill the frame.
cam_name = "Camera_外郭城门与城墙防御近景"
cam_old = bpy.data.objects.get(cam_name)
if cam_old:
    bpy.data.objects.remove(cam_old, do_unlink=True)
cam_data = bpy.data.cameras.new(cam_name)
cam_data.type = "ORTHO"
cam_data.ortho_scale = 1450
cam_data.clip_start, cam_data.clip_end = 0.1, 30000
wall_cam = bpy.data.objects.new(cam_name,cam_data)
rig_col.objects.link(wall_cam)
wall_cam.location=(700,-5100,360)
wall_cam.rotation_euler=(Vector((0,-4250,16))-Vector(wall_cam.location)).to_track_quat("-Z","Y").to_euler()

scene=bpy.context.scene
scene["WallSystem"]="28 m rammed-earth core; 42 m stone foot; 36 m patrol walk; paired merlons every 16 m; 800 m defensive tower rhythm. Illustrative game geometry."

# Full map reads the new wall at city scale; the close-up verifies its physical hierarchy.
if labels_col:
    labels_col.hide_render=False
scene.camera=bpy.data.objects.get("Camera_全城正射带标注")
scene.render.resolution_x,scene.render.resolution_y=3200,2830
scene.render.resolution_percentage=100
scene.render.filepath=TOP_PNG
bpy.ops.render.render(write_still=True)
print("RENDERED_TOP",TOP_PNG,flush=True)
if labels_col:
    labels_col.hide_render=True
scene.camera=bpy.data.objects.get("Camera_郭城加城外大明宫斜俯瞰")
scene.render.resolution_x,scene.render.resolution_y=2800,1750
scene.render.filepath=ISO_PNG
bpy.ops.render.render(write_still=True)
print("RENDERED_ISO",ISO_PNG,flush=True)
scene.camera=wall_cam
scene.render.resolution_x,scene.render.resolution_y=2600,1500
scene.render.filepath=WALL_PNG
bpy.ops.render.render(write_still=True)
print("RENDERED_WALL",WALL_PNG,flush=True)
if labels_col:
    labels_col.hide_render=False

# Re-export the static environment; omit labels, cameras, lights, and scale decoration.
bpy.ops.object.select_all(action="DESELECT")
exported=[]
for obj in list(scene.objects):
    if obj.type in {"CAMERA","LIGHT","FONT"} or obj.name.startswith("比例尺_"):
        continue
    if obj.name.startswith("地图标题") or obj.name.startswith("地图副标题") or obj.name.endswith("标注") or obj.name in {
        "地图标题","地图副标题","太极宫标注","皇城标注","大明宫标注","东市标注","西市标注",
        "朱雀大街标注","明德门标注","大雁塔标注","曲江池标注","北向标记","证据说明","比例尺文字"
    }:
        continue
    obj.select_set(True)
    exported.append(obj)
if exported:
    bpy.context.view_layer.objects.active=exported[0]
bpy.ops.export_scene.gltf(filepath=GLB,export_format="GLB",use_selection=True,
                          export_cameras=False,export_lights=False,export_yup=True)
print("EXPORTED_GLB",GLB,"objects",len(exported),flush=True)

scene.camera=bpy.data.objects.get("Camera_郭城加城外大明宫斜俯瞰")
scene.render.resolution_x,scene.render.resolution_y=2800,1750
scene.render.filepath=ISO_PNG
bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("SAVED_BLEND",BLEND,"tower_count",wall_tower_count,flush=True)
