import bpy
import math
import os
import json
import random
from mathutils import Vector

ROOT = "/workspace/changan_fullscale"
BASE = os.path.join(ROOT, "tang_changan_free_explore_v5_water_system.blend")
OUT_BLEND = os.path.join(ROOT, "tang_changan_free_explore_v6_palaces.blend")
OUT_GLB = os.path.join(ROOT, "tang_changan_free_explore_v6_palaces.glb")
TMP_GLB = os.path.join(ROOT, "tang_changan_free_explore_v6_palaces_tmp.glb")
TAIJI_RENDER = os.path.join(ROOT, "tang_changan_v6_taiji_cinematic.png")
DAMING_RENDER = os.path.join(ROOT, "tang_changan_v6_daming_cinematic.png")
MANIFEST = os.path.join(ROOT, "palace_expansion_v6_manifest.json")
README = os.path.join(ROOT, "README_宫殿深化v6.md")

print("V6_PALACE_START", BASE, flush=True)
bpy.ops.wm.open_mainfile(filepath=BASE)
scene = bpy.context.scene
scene["Version"] = "v6_palace_expansion_incremental"
scene["V6_Baseline"] = "Derived from v5; v5 files are unchanged. City footprint, 108 wards, water system and palace locations retained."
scene["V6_EvidencePolicy"] = "Documented place/function/sequence is separated from low-confidence reconstructed building form, dimensions, roof ornament and garden details."

# ---------- Collections / archival treatment ----------
def ensure_collection(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
    parent = parent or scene.collection
    if c.name not in [child.name for child in parent.children]:
        parent.children.link(c)
    return c

root_col = ensure_collection("V6_太极宫与大明宫_电影级深化")
taiji_col = ensure_collection("V6A_太极宫_宫城内轴线深化", root_col)
taiji_anchor = ensure_collection("01_太极宫_史料锚点与可切换骨架", taiji_col)
taiji_recon = ensure_collection("02_太极宫_木构与院落游戏复原", taiji_col)
daming_col = ensure_collection("V6B_大明宫_城外东北独立宫苑深化", root_col)
daming_anchor = ensure_collection("01_大明宫_边界轴线与考古锚点", daming_col)
daming_recon = ensure_collection("02_大明宫_殿宇台基园林游戏复原", daming_col)
cin_col = ensure_collection("90_V6_电影机位与灯光_不导出", root_col)
archive_col = ensure_collection("00_V5_旧宫殿低模代理_保留可回退_不导出", root_col)
archive_col.hide_render = True
archive_col.hide_viewport = True

EVIDENCE_TAIJI = "B_documented_hall_names_and_court_sequence"
EVIDENCE_DAMING = "B_documented_palace_boundary_and_axial_sequence"
EVIDENCE_RECON = "C_game_reconstruction"
SRC_TAIJI = "中国文化研究院《美轮美奂的唐三宫》(2020)：https://chiculture.org.hk/sc/china-five-thousand-years/3442；仅支持空间序列/功能，不提供本模型逐殿实测坐标。"
SRC_DAMING = "中国文化研究院《美轮美奂的唐三宫》(2020)：https://chiculture.org.hk/sc/china-five-thousand-years/3442；文化和旅游部含元殿遗址报道：https://www.mct.gov.cn/whzx/whyw/201112/t20111201_707767.htm；墙址/尺度参见项目研究摘记。"


def set_meta(obj, game_id, evidence=EVIDENCE_RECON, confidence="low", note="具体造型、尺寸与位置为游戏重建，不是逐座考古测绘。", source=""):
    obj["GameID"] = game_id
    obj["Evidence"] = evidence
    obj["Confidence"] = confidence
    obj["EvidenceNote"] = note
    if source:
        obj["SourceRef"] = source
    obj["Version"] = "V6_PalaceExpansion"


def archive_object(obj):
    if not obj:
        return
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    archive_col.objects.link(obj)
    obj.hide_render = True
    obj.hide_set(True)
    obj["V6_Status"] = "Archived v5 low-detail proxy; retained in blend but omitted from V6 render/export."


# Preserve the low-density Imperial City offices south of the Taiji Palace palace-city wall;
# only remove the old northern palace massing, which is replaced by the V6 axial scene.
taiji_proxy = bpy.data.objects.get("太极宫殿宇与皇城官署院落_推定游戏布局")
if taiji_proxy and taiji_proxy.type == "MESH":
    srcmesh = taiji_proxy.data
    keep_faces = []
    for p in srcmesh.polygons:
        cy = sum((taiji_proxy.matrix_world @ srcmesh.vertices[vi].co).y for vi in p.vertices) / len(p.vertices)
        if cy < 2600.0:
            keep_faces.append((tuple(p.vertices), p.material_index))
    verts_out = []
    remap = {}
    faces_out = []
    mats_out = []
    for face, mi in keep_faces:
        f = []
        for vi in face:
            if vi not in remap:
                remap[vi] = len(verts_out)
                verts_out.append(tuple(taiji_proxy.matrix_world @ srcmesh.vertices[vi].co))
            f.append(remap[vi])
        faces_out.append(tuple(f))
        mats_out.append(mi)
    if faces_out:
        m = bpy.data.meshes.new("V6_太极宫以南皇城官署院落_v5保留_mesh")
        m.from_pydata(verts_out, [], faces_out)
        for oldmat in srcmesh.materials:
            m.materials.append(oldmat)
        m.update()
        for poly, mi in zip(m.polygons, mats_out):
            poly.material_index = mi
        retained = bpy.data.objects.new("V6_皇城南部官署院落_v5基线保留", m)
        taiji_recon.objects.link(retained)
        set_meta(retained, "TJ_IMPERIAL_CITY_SOUTH_V5_KEEP", "B_project_v5_existing_geometry", "medium",
                 "保留 v5 原南部皇城官署网格；仅宫城北部低模代理被替换。", SRC_TAIJI)
    archive_object(taiji_proxy)

# Daming Palace was a single compound proxy. Keep it archived, then reconstruct its interior;
# preserve the shared city north wall and replace overlapping gatehouse proxies with one designed gate.
for nm in ["大明宫_城外东北楔形宫苑_约3.74平方公里", "承天门_门楼体量",
           "丹凤门_大明宫与北郭墙共址_门楼", "外郭北门_03_门楼"]:
    archive_object(bpy.data.objects.get(nm))

# ---------- Materials and reusable primitives ----------
def mat(name, color, rough=0.75, metal=0.0, noise=False):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1.0)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = (*color, 1.0)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    if noise:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 6.0
        tex.inputs["Detail"].default_value = 3.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.14
        bump.inputs["Distance"].default_value = 0.16
        nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bs.inputs["Normal"])
    return m

M = {
    "earth": mat("V6_夯土墙_暖灰赭_重建", (0.40, 0.32, 0.23), 0.92, 0.0, True),
    "wallcap": mat("V6_墙顶夯土与石压顶", (0.47, 0.39, 0.28), 0.86),
    "ground": mat("V6_宫苑夯土场地", (0.40, 0.36, 0.29), 0.94, 0.0, True),
    "grass": mat("V6_宫苑草地", (0.16, 0.22, 0.14), 0.98),
    "stone": mat("V6_石台基灰米色", (0.57, 0.53, 0.45), 0.83, 0.0, True),
    "paving": mat("V6_宫庭青灰石铺地", (0.34, 0.39, 0.39), 0.72, 0.02, True),
    "plaster": mat("V6_宫殿粉墙暖灰白", (0.72, 0.64, 0.52), 0.87),
    "wood": mat("V6_深朱栗木构", (0.27, 0.075, 0.045), 0.62),
    "woodlight": mat("V6_木构朱褐彩饰_重建", (0.48, 0.16, 0.085), 0.58),
    "dark": mat("V6_门窗与阴影木", (0.105, 0.065, 0.045), 0.74),
    "roof": mat("V6_深青灰陶瓦_电影化重建", (0.115, 0.17, 0.17), 0.43, 0.08, True),
    "roof2": mat("V6_暖灰陶瓦_从属殿宇", (0.23, 0.22, 0.19), 0.56, 0.03, True),
    "gold": mat("V6_鎏金构件_仅作电影化点缀", (0.62, 0.36, 0.105), 0.3, 0.68),
    "water": mat("V6_太液池深青水面_游戏重建", (0.025, 0.15, 0.19), 0.19, 0.18),
    "foliage": mat("V6_宫苑常绿树冠", (0.10, 0.19, 0.13), 0.91),
    "foliage2": mat("V6_树冠受光面", (0.21, 0.30, 0.18), 0.9),
    "trunk": mat("V6_树干", (0.25, 0.16, 0.09), 0.9),
}
for material in M.values():
    material["ReconstructionNote"] = "V6电影化渲染材质；色彩与装饰不是考古结论。"

# Single shared low-poly meshes keep repetition compact in Blender and GLB.
def make_unit_mesh(name, vertices, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    return mesh

cube_mesh = make_unit_mesh("V6_UnitCube_Linked", [(-.5,-.5,-.5),(.5,-.5,-.5),(.5,.5,-.5),(-.5,.5,-.5),(-.5,-.5,.5),(.5,-.5,.5),(.5,.5,.5),(-.5,.5,.5)],
                           [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])

def radial_mesh(name, n=16, cone=False):
    verts=[]
    faces=[]
    if cone:
        verts.append((0,0,.5))
        for i in range(n):
            a=2*math.pi*i/n
            verts.append((.5*math.cos(a),.5*math.sin(a),-.5))
        verts.append((0,0,-.5)); bottom=len(verts)-1
        for i in range(n):
            faces.append((0,1+i,1+(i+1)%n))
            faces.append((bottom,1+(i+1)%n,1+i))
    else:
        for z in (-.5,.5):
            for i in range(n):
                a=2*math.pi*i/n
                verts.append((.5*math.cos(a),.5*math.sin(a),z))
        faces.append(tuple(reversed(range(n))))
        faces.append(tuple(range(n,2*n)))
        for i in range(n):
            j=(i+1)%n
            faces.append((i,j,n+j,n+i))
    return make_unit_mesh(name, verts, faces)

cyl_mesh = radial_mesh("V6_UnitCylinder_Linked", 16, False)
cone_mesh = radial_mesh("V6_UnitCone_Linked", 10, True)


def new_obj(name, mesh, collection, loc=(0,0,0), scale=(1,1,1), matl=None, rotation=0.0,
            game_id=None, evidence=EVIDENCE_RECON, confidence="low", note=None, source=""):
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.location = loc
    obj.scale = scale
    if rotation:
        obj.rotation_euler[2] = rotation
    if matl:
        obj.data.materials.clear()
        obj.data.materials.append(matl)
    if game_id:
        set_meta(obj, game_id, evidence, confidence, note or "具体造型、尺寸与位置为游戏重建，不是逐座考古测绘。", source)
    return obj


def box(name, loc, dims, material, collection, game_id, rotation=0.0,
        evidence=EVIDENCE_RECON, confidence="low", note=None, source=""):
    return new_obj(name, cube_mesh, collection, loc, dims, material, rotation,
                   game_id, evidence, confidence, note, source)


def cylinder(name, loc, radius, depth, material, collection, game_id, sides=16,
             evidence=EVIDENCE_RECON, confidence="low", note=None, source=""):
    mesh = cyl_mesh if sides == 16 else radial_mesh("V6_cyl_%s" % game_id, sides, False)
    return new_obj(name, mesh, collection, loc, (radius*2, radius*2, depth), material,
                   0.0, game_id, evidence, confidence, note, source)


def cone(name, loc, radius, height, material, collection, game_id):
    return new_obj(name, cone_mesh, collection, loc, (radius*2, radius*2, height), material,
                   0.0, game_id)


def mesh_obj(name, verts, faces, material, collection, game_id, evidence=EVIDENCE_RECON,
             confidence="low", note=None, source="", material_slots=None, indices=None):
    me = bpy.data.meshes.new(name + "_mesh")
    me.from_pydata(verts, [], faces)
    slots = material_slots if material_slots else [material]
    for ma in slots:
        me.materials.append(ma)
    me.update()
    if indices:
        for p, mi in zip(me.polygons, indices):
            p.material_index = mi
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    set_meta(ob, game_id, evidence, confidence, note or "具体造型、尺寸与位置为游戏重建，不是逐座考古测绘。", source)
    return ob


def empty_anchor(name, loc, game_id, source, note, evidence="B_documented_spatial_anchor", confidence="medium"):
    ob = bpy.data.objects.new(name, None)
    taiji_anchor.objects.link(ob) if game_id.startswith("TJ_") else daming_anchor.objects.link(ob)
    ob.location = loc
    ob.empty_display_type = "SPHERE"
    ob.empty_display_size = 18
    ob.hide_render = True
    set_meta(ob, game_id, evidence, confidence, note, source)
    return ob


def rect_ground(name, poly, z, material, collection, game_id, evidence=EVIDENCE_RECON, source=""):
    verts=[(x,y,z) for x,y in poly]
    return mesh_obj(name, verts, [tuple(range(len(poly)))], material, collection, game_id,
                    evidence, "medium" if evidence != EVIDENCE_RECON else "low",
                    "范围、色彩与表面处理为游戏地图表达；不得视为考古地表测绘。", source)


def oriented_box(name, p1, p2, width, height, zbase, material, collection, game_id, evidence=EVIDENCE_RECON, source=""):
    dx,dy=p2[0]-p1[0],p2[1]-p1[1]
    length=math.hypot(dx,dy)
    angle=math.atan2(dy,dx)
    cx=(p1[0]+p2[0])/2; cy=(p1[1]+p2[1])/2
    return box(name,(cx,cy,zbase+height/2),(length,width,height),material,collection,game_id,
               angle,evidence,"medium" if evidence != EVIDENCE_RECON else "low",
               "大明宫非共用宫墙为夯土表达；可见高度/墙顶构件均为游戏化尺度。",source)


def add_roof(name, x, y, eave_z, width, depth, rise, material, collection, game_id):
    hw=width/2; hd=depth/2
    crown=0.45
    v=[(-hw,-hd,eave_z+crown),(hw,-hd,eave_z+crown),(hw,hd,eave_z+crown),(-hw,hd,eave_z+crown),
       (-width*.32,0,eave_z+rise),(width*.32,0,eave_z+rise)]
    v=[(a+x,b+y,c) for a,b,c in v]
    f=[(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)]
    obj=mesh_obj(name+"_瓦面",v,f,material,collection,game_id)
    # Subtle longitudinal tile ribs, emitted as one mesh per roof.
    ribv=[]; ribf=[]
    count=max(7,min(27,int(width/5)))
    for i in range(count+1):
        xx=-width*.46+width*.92*i/count
        for sign in (-1,1):
            y0=0.0; y1=sign*depth*.49
            z0=eave_z+rise+0.22
            z1=eave_z+0.48
            half=.14
            k=len(ribv)
            ribv.extend([(x+xx-half,y0+y,z0+(z1-z0)*(abs(y)/max(abs(y1),1e-6))) for y in (0, y1)] +
                        [(x+xx+half,y0+y,z0+(z1-z0)*(abs(y)/max(abs(y1),1e-6))) for y in (y1,0)])
            ribf.append((k,k+1,k+2,k+3))
    if ribf:
        mesh_obj(name+"_瓦垄细节",ribv,ribf,M["roof2"],collection,game_id)
    # Ridge cap and raised end ornaments create readable Tang-inspired silhouettes.
    ridge_len=width*.64
    box(name+"_正脊",(x,y,eave_z+rise+.45),(ridge_len,2.0,1.2),M["roof2"],collection,game_id)
    for sx in (-1,1):
        cylinder(name+"_鸱尾基座",(x+sx*ridge_len*.49,y,eave_z+rise+1.0),1.15,2.0,M["gold"],collection,game_id)
        cone(name+"_脊端饰",(x+sx*ridge_len*.49,y,eave_z+rise+2.0),1.5,3.0,M["gold"],collection,game_id)
    return obj


def build_hall(code, title, x, y, width, depth, ground_z=2.2, podium_h=5.0,
              post_h=10.0, bays=7, roof_tiers=1, roof_mat=None, collection=None,
              wall_mat=None, doors=1, status=EVIDENCE_RECON):
    collection=collection or taiji_recon
    roof_mat=roof_mat or M["roof"]
    wall_mat=wall_mat or M["plaster"]
    src=SRC_TAIJI if collection==taiji_recon else SRC_DAMING
    props_note="殿名/空间序列可由文献支持；本模型的具体位置、开间、柱网、台阶、木构和彩饰为低置信游戏重建。"
    empty_anchor(code+"_轴位锚点",(x,y,ground_z),code+"_AXIS_ANCHOR",src,
                 "此为空间序列/标志性殿名锚点；三维外形和精确坐标不是考古实测。",status,"medium")
    # Monumental stacked stone platform and restrained perimeter paving.
    box(title+"_台基下层",(x,y,ground_z+podium_h*.38),(width*1.20,depth*1.23,podium_h*.76),M["stone"],collection,code+"_PODIUM_L0",
        evidence=status,confidence="low",note=props_note,source=src)
    box(title+"_台基上层",(x,y,ground_z+podium_h*.86),(width*1.12,depth*1.14,podium_h*.28),M["wallcap"],collection,code+"_PODIUM_L1",
        evidence=status,confidence="low",note=props_note,source=src)
    floor_z=ground_z+podium_h
    box(title+"_殿内地面",(x,y,floor_z+.45),(width*.91,depth*.84,.9),M["stone"],collection,code+"_FLOOR")
    # Wide front approach steps. Their number and geometry are artistic reconstruction.
    steps=max(4,min(12,int(podium_h/1.1)))
    stepw=width*.48
    for i in range(steps):
        rise=(podium_h/steps)
        step_depth=depth*.32/steps
        yy=y-depth*.70+(i+.5)*step_depth
        zz=ground_z+rise*(i+.5)
        box(title+"_南向踏步_%02d"%i,(x,yy,zz),(stepw,step_depth+1.0,rise),M["stone"],collection,code+"_STAIR_%02d"%i)
    # Body plinth and column grid.
    front_y=y-depth*.34; back_y=y+depth*.34
    row_x=[x-width*.41 + i*(width*.82/bays) for i in range(bays+1)]
    rows=[front_y,back_y]
    if depth>95:
        rows.insert(1,y)
    col_h=post_h
    col_r=max(.7,min(1.5,width/(bays*23.0)))
    for r,yy in enumerate(rows):
        for j,xx in enumerate(row_x):
            # Stone column base, timber shaft, and compact bracket capital.
            cylinder(title+"_柱础_r%02d_c%02d"%(r,j),(xx,yy,floor_z+0.65),col_r*1.42,1.3,M["stone"],collection,code+"_BASE")
            cylinder(title+"_檐柱_r%02d_c%02d"%(r,j),(xx,yy,floor_z+1.2+col_h/2),col_r,col_h,M["wood"],collection,code+"_COLUMN")
            box(title+"_斗栱座_r%02d_c%02d"%(r,j),(xx,yy,floor_z+col_h+1.15),(col_r*3.6,col_r*3.6,1.4),M["woodlight"],collection,code+"_DOUGONG")
            box(title+"_斗栱挑臂X_r%02d_c%02d"%(r,j),(xx,yy,floor_z+col_h+1.8),(col_r*5.1,col_r*.82,.72),M["wood"],collection,code+"_BRACKET_X")
            box(title+"_斗栱挑臂Y_r%02d_c%02d"%(r,j),(xx,yy,floor_z+col_h+2.1),(col_r*.82,col_r*4.5,.70),M["woodlight"],collection,code+"_BRACKET_Y")
    beamz=floor_z+col_h+2.5
    box(title+"_南檐额枋",(x,front_y,beamz),(width*.90,2.4,2.0),M["woodlight"],collection,code+"_BEAM_S")
    box(title+"_北檐额枋",(x,back_y,beamz),(width*.90,2.4,2.0),M["woodlight"],collection,code+"_BEAM_N")
    box(title+"_东檐额枋",(x+width*.41,y,beamz),(2.4,depth*.70,2.0),M["woodlight"],collection,code+"_BEAM_E")
    box(title+"_西檐额枋",(x-width*.41,y,beamz),(2.4,depth*.70,2.0),M["woodlight"],collection,code+"_BEAM_W")
    wall_h=post_h*.53
    # Pale interior panels, separated into bays; front central bays stay open as ceremonial doors.
    for side,yy in [("南",front_y+1.8),("北",back_y-1.8)]:
        for j in range(bays):
            xx=(row_x[j]+row_x[j+1])/2
            bay_w=row_x[j+1]-row_x[j]
            center_open=(side=="南" and abs(xx-x)<width*.13)
            if center_open:
                continue
            box(title+"_%s间粉墙_%02d"%(side,j),(xx,yy,floor_z+wall_h*.42),(bay_w*.78,2.2,wall_h*.84),wall_mat,collection,code+"_WALL")
            # Lattice/slit window muntins make facade readable at close range.
            if j%2==1:
                for k in (-1,0,1):
                    box(title+"_%s间窗棂V_%02d_%s"%(side,j,k),(xx+k*bay_w*.12,yy-1.25,floor_z+wall_h*.61),(.48,.35,wall_h*.35),M["wood"],collection,code+"_LATTICE")
                box(title+"_%s间窗棂H_%02d"%(side,j),(xx,yy-1.27,floor_z+wall_h*.64),(bay_w*.54,.38,.48),M["woodlight"],collection,code+"_LATTICE_H")
    side_bays=max(3,int(depth/18))
    for side,xx in [("西",x-width*.40),("东",x+width*.40)]:
        for j in range(side_bays):
            yy=y-depth*.30+(j+.5)*(depth*.60/side_bays)
            box(title+"_%s侧墙间_%02d"%(side,j),(xx,y+0,floor_z+wall_h*.42),(2.0,depth*.60/side_bays*.78,wall_h*.84),wall_mat,collection,code+"_SIDEWALL")
    # Central double doors and a raised threshold on the south face.
    doorw=max(7,width*.15)
    if doors>=3:
        doorw=max(7,width*.095)
        door_centers=[x-width*.23,x,x+width*.23]
    elif doors==2:
        door_centers=[x-width*.11,x+width*.11]
    else:
        door_centers=[x]
    for di,dx in enumerate(door_centers):
        for leaf in (-1,1):
            box(title+"_朱木门扇_%02d_%s"%(di,leaf),(dx+leaf*doorw*.23,front_y-1.0,floor_z+wall_h*.35),(doorw*.42,1.0,wall_h*.70),M["wood"],collection,code+"_DOOR")
        for stud in range(4):
            box(title+"_门扇铜钉_%02d_%02d"%(di,stud),(dx-doorw*.28+stud*doorw*.18,front_y-1.56,floor_z+wall_h*.4),(0.32,.18,.32),M["gold"],collection,code+"_DOOR_DETAIL")
    # Tiered roofs, curved eave silhouette, tile ribs, ridge cap and gold finials.
    lower_eave=beamz+1.8
    if roof_tiers>=2:
        add_roof(title+"_重檐下层",x,y,lower_eave,width*1.13,depth*1.10,max(5,depth*.18),roof_mat,collection,code+"_ROOF_LOWER")
        add_roof(title+"_重檐上层",x,y,lower_eave+depth*.19,width*.82,depth*.76,max(4,depth*.16),roof_mat,collection,code+"_ROOF_UPPER")
    else:
        add_roof(title+"_单檐屋顶",x,y,lower_eave,width*1.12,depth*1.08,max(4,depth*.22),roof_mat,collection,code+"_ROOF")
    # Small ridge decorations and corner bells.
    roof_top=lower_eave+(depth*.19 if roof_tiers>=2 else 0)+max(4,depth*.20)+2
    for sx in (-1,1):
        for sy in (-1,1):
            cone(title+"_檐角饰_%s_%s"%(sx,sy),(x+sx*width*.53,y+sy*depth*.51,lower_eave+2),1.0,2.7,M["gold"],collection,code+"_EAVE_FINIAL")
    return floor_z, roof_top


def add_axis_court(name,x,y,w,d,z=2.35, material=None, collection=None, game_id="COURT"):
    collection=collection or taiji_recon
    box(name,(x,y,z),(w,d,.55),material or M["paving"],collection,game_id)
    # Narrow perimeter border strips emulate stone edging without claiming measured paving.
    for s in (-1,1):
        box(name+"_边框横_%s"%s,(x,y+s*(d/2-2),z+.32),(w,3.0,.38),M["wallcap"],collection,game_id+"_EDGE")
        box(name+"_边框纵_%s"%s,(x+s*(w/2-2),y,z+.32),(3.0,d,.38),M["wallcap"],collection,game_id+"_EDGE")


def add_tree(name,x,y,z,size,collection,game_id):
    cylinder(name+"_树干",(x,y,z+size*.46),size*.10,size*.92,M["trunk"],collection,game_id)
    cone(name+"_冠下层",(x,y,z+size*.88),size*.55,size*.96,M["foliage"],collection,game_id)
    cone(name+"_冠中层",(x,y,z+size*1.26),size*.43,size*.76,M["foliage2"],collection,game_id)
    cone(name+"_冠顶",(x,y,z+size*1.57),size*.30,size*.62,M["foliage"],collection,game_id)


def add_poly_water(name,cx,cy,rx,ry,z,material,collection,game_id,seed=16,n=32):
    rng=random.Random(seed)
    pts=[]
    for i in range(n):
        a=2*math.pi*i/n
        q=1+.055*math.sin(3*a+.2)+.035*math.cos(5*a-.4)+rng.uniform(-.012,.012)
        pts.append((cx+rx*q*math.cos(a),cy+ry*q*math.sin(a)))
    verts=[(x,y,z) for x,y in pts]
    water=mesh_obj(name,verts,[tuple(range(len(verts)))],material,collection,game_id,
                   EVIDENCE_RECON,"low","池岸形态、岛形和具体点位是游戏园林重建，不是考古测绘。",SRC_DAMING)
    # A separate shallow rim visually separates dark water from earth.
    outer=[(cx+(rx+9)*(x-cx)/rx,cy+(ry+9)*(y-cy)/ry,z-.12) for x,y in pts]
    rv=[]; rf=[]
    for i in range(n):
        j=(i+1)%n; k=len(rv)
        rv.extend([outer[i],outer[j],verts[j],verts[i]])
        rf.append((k,k+1,k+2,k+3))
    mesh_obj(name+"_驳岸色带",rv,rf,M["stone"],collection,game_id+"_BANK")
    return pts

# ---------- Taiji Palace ----------
# Palace-city limits follow the existing v5 framework. No exterior boundary is moved.
TJ_POLY=[(-1428,2573),(1428,2573),(1428,4124),(-1428,4124)]
rect_ground("V6_太极宫宫城内地表_仅作渲染底景",TJ_POLY,2.06,M["ground"],taiji_anchor,
            "TJ_PALACE_ENCLOSURE_GROUND",EVIDENCE_TAIJI,SRC_TAIJI)
empty_anchor("太极宫_承天门—太极殿—两仪殿轴线",(0,3200,2),"TJ_PRIMARY_AXIS",SRC_TAIJI,
             "承天门、太极殿、两仪殿的功能/序列有文献记载；精确坐标与屋宇尺度为本游戏版本假设。")
add_axis_court("太极宫_南北礼仪御道",0,3330,64,1370,2.36,M["paving"],taiji_recon,"TJ_PROCESSIONAL_AXIS")
for yy in (2820,3075,3450,3785):
    add_axis_court("太极宫_殿前庭院_%d"%yy,0,yy,650 if yy==3075 else 560,170,2.48,M["stone"],taiji_recon,"TJ_COURT_%d"%yy)
# Ceremonial gateway replaces the old block proxy; internal palace courts tighten in scale northward.
build_hall("TJ_CHENGTIAN_GATE","承天门_门阙复原",0,2620,144,52,2.2,5.5,10.0,7,2,M["roof"],taiji_recon,M["plaster"],3,EVIDENCE_TAIJI)
build_hall("TJ_FRONT_COURT_HALL","前朝仪门与朝庭门楼_游戏复原",0,2840,154,90,2.3,5.0,8.8,7,2,M["roof2"],taiji_recon,M["plaster"],3,EVIDENCE_RECON)
build_hall("TJ_TAIJI_HALL","太极殿_中朝大殿复原",0,3230,215,135,2.4,9.0,13.5,9,2,M["roof"],taiji_recon,M["plaster"],3,EVIDENCE_TAIJI)
build_hall("TJ_LIANGYI_HALL","两仪殿_内朝大殿复原",0,3650,195,126,2.35,8.0,12.0,9,2,M["roof"],taiji_recon,M["plaster"],3,EVIDENCE_TAIJI)
build_hall("TJ_GANLU_HALL","甘露殿_内廷复原",0,3950,145,88,2.3,6.0,9.2,7,1,M["roof2"],taiji_recon,M["plaster"],2,EVIDENCE_TAIJI)
for sx,yy,w,d,nm in [(-610,3090,112,74,"东朝房"),(610,3090,112,74,"西朝房"),(-720,3510,125,82,"东配殿"),(720,3510,125,82,"西配殿"),(-850,3830,108,72,"东内廷院"),(850,3830,108,72,"西内廷院")]:
    build_hall("TJ_SIDE_"+nm,nm+"_复原",sx,yy,w,d,2.3,3.6,7.2,5,1,M["roof2"],taiji_recon,M["plaster"],1,EVIDENCE_RECON)
# Water courts and restrained inner-garden planting; not claimed as surveyed shores.
for sx in (-1120,1120):
    box("太极宫_内廷池庭_水面_%s"%sx,(sx,3260,2.62),(118,360,.30),M["water"],taiji_recon,"TJ_GARDEN_POND_"+str(sx),evidence=EVIDENCE_RECON,confidence="low",note="水池位置、形态和尺寸为游戏园林重建。",source=SRC_TAIJI)
    box("太极宫_北内廷水院_%s"%sx,(sx,3780,2.61),(170,112,.28),M["water"],taiji_recon,"TJ_INNER_POND_"+str(sx))
    for idx,yy in enumerate((3140,3430,3720,3920)):
        add_tree("太极宫_内廷树木_%s_%s"%(sx,idx),sx+160,yy,2.25,11+idx%3,taiji_recon,"TJ_GARDEN_TREE")
# Paired covered galleries frame the ceremonial court without obscuring the main axis.
for sx in (-930,930):
    for yy in (2980,3350,3720):
        box("太极宫_廊庑_%s_%s_墙"%(sx,yy),(sx,yy,5.3),(8,240,6.2),M["plaster"],taiji_recon,"TJ_GALLERY_WALL")
        box("太极宫_廊庑_%s_%s_额枋"%(sx,yy),(sx,yy,9.0),(13,245,1.4),M["wood"],taiji_recon,"TJ_GALLERY_BEAM")
        # Shed-like small hip roof.
        add_roof("太极宫_廊庑屋面_%s_%s"%(sx,yy),sx,yy,9.7,17,248,4.5,M["roof2"],taiji_recon,"TJ_GALLERY_ROOF")
        for j in range(9):
            ypost=yy-110+j*27.5
            cylinder("太极宫_廊柱_%s_%s_%s"%(sx,yy,j),(sx,ypost,5.7),.58,6.5,M["wood"],taiji_recon,"TJ_GALLERY_COLUMN")

# ---------- Daming Palace ----------
# Re-use v5 boundary coordinates: its south edge is the unchanged north wall of the Outer City.
D_POLY=[(2363.0,4250.0),(4037.0,4250.0),(4037.0,5367.0),(3498.0,6506.0),(2363.0,6506.0),(2119.0,5380.0)]
D_LAND=[(2100.0,4250.0),(4300.0,4250.0),(4240.0,5400.0),(3710.0,6760.0),(2180.0,6760.0),(1900.0,5380.0)]
rect_ground("V6_大明宫外围绿地_沿用v5范围",D_LAND,2.015,M["grass"],daming_anchor,
            "DM_OUTER_LAND_V5_BOUNDARY",EVIDENCE_DAMING,SRC_DAMING)
rect_ground("V6_大明宫宫苑地面_沿用v5折线",D_POLY,2.10,M["ground"],daming_anchor,
            "DM_ENCLOSURE_V5_BOUNDARY",EVIDENCE_DAMING,SRC_DAMING)
empty_anchor("大明宫_丹凤门—含元殿—宣政殿—紫宸殿—太液池轴线",(3200,5400,2),"DM_PRIMARY_AXIS",SRC_DAMING,
             "南北序列可由文献/遗址信息支持；各殿具体尺度、园林岸线与局部轴线距离采用本项目游戏重建。")
# Rebuilt earth perimeter for the north/east/west walls only. The common southern city wall remains the v5 mesh.
for i in range(1,len(D_POLY)):
    p1=D_POLY[i]; p2=D_POLY[(i+1)%len(D_POLY)]
    oriented_box("大明宫_夯土外墙段_%02d"%i,p1,p2,30.0,17.5,2.0,M["earth"],daming_anchor,
                 "DM_PERIMETER_WALL_%02d"%i,EVIDENCE_DAMING,SRC_DAMING)
    dx,dy=p2[0]-p1[0],p2[1]-p1[1]
    length=math.hypot(dx,dy); angle=math.atan2(dy,dx)
    # Subtle continuous cap course and repeated low parapet blocks; height is illustrative.
    box("大明宫_墙顶压顶_%02d"%i,((p1[0]+p2[0])/2,(p1[1]+p2[1])/2,20.2),(length,34,1.8),M["wallcap"],daming_anchor,"DM_WALL_COPING_%02d"%i,angle,EVIDENCE_DAMING,"low","公开资料支持夯土墙与墙基范围；此处高度、顶宽及垛口为游戏表现。",SRC_DAMING)
    for j in range(int(length//22)):
        t=(j+.5)*length/max(1,int(length//22))
        xx=p1[0]+dx*t/length; yy=p1[1]+dy*t/length
        box("大明宫_墙垛_%02d_%03d"%(i,j),(xx,yy,22.2),(3.6,3.4,2.0),M["wallcap"],daming_anchor,"DM_WALL_MERLON")
# Defensive corner towers at the five exposed vertices; the southern city wall is not duplicated.
for idx,(x,y) in enumerate(D_POLY[1:],1):
    box("大明宫_角楼台基_%02d"%idx,(x,y,7.5),(48,48,11),M["stone"],daming_recon,"DM_CORNER_BASE")
    build_hall("DM_CORNER_TOWER_%02d"%idx,"大明宫角楼_%02d"%idx,x,y,38,38,2.3,8.0,10.0,3,2,M["roof2"],daming_recon,M["plaster"],1,EVIDENCE_RECON)

# Danfeng Gate is the only new element across the shared south wall; archive the duplicated block gates above.
add_axis_court("大明宫_丹凤门内御道",3200,4500,116,550,2.50,M["paving"],daming_recon,"DM_DANFENG_APPROACH")
build_hall("DM_DANFENG_GATE","丹凤门_共享南墙门楼复原",3200,4258,154,46,2.25,7.0,12.0,7,2,M["roof"],daming_recon,M["plaster"],5,EVIDENCE_DAMING)
# Hanyuan Hall complex: documented central location and elevated terrace; exact profile is reconstruction.
add_axis_court("大明宫_含元殿前大朝会广场",3200,4645,780,300,2.38,M["paving"],daming_recon,"DM_HANYUAN_FORECOURT")
# A very broad stepped terrace approximates the archaeological monument's large platform (not a surveyed contour).
for idx,(ww,dd,hh) in enumerate([(324,258,5.5),(300,236,5.5),(276,214,6.5)]):
    z=2.4+sum(v[2] for v in [(324,258,5.5),(300,236,5.5),(276,214,6.5)][:idx])
    box("含元殿_高台_层_%02d"%idx,(3200,4830,z+hh/2),(ww,dd,hh),M["stone"] if idx<2 else M["wallcap"],daming_recon,"DM_HANYUAN_PLATFORM_%02d"%idx,evidence=EVIDENCE_DAMING,confidence="low",note="含元殿高台与龙尾道为考古/官方资料锚点；台基边界、分层、标高和尺寸均为游戏化场景重建。",source=SRC_DAMING)
# Dragon-tail ascent: three broad, stylized parallel stepped runs.
for stair_i,sx in enumerate((3040,3200,3360)):
    nstep=16 if stair_i==1 else 14
    step_depth=9.2
    rise=0.84 if stair_i==1 else 0.88
    for j in range(nstep):
        yy=4655+j*step_depth
        zz=2.6+(j+.5)*rise
        sw=22 if stair_i==1 else 15
        box("含元殿_龙尾道_%d_踏步_%02d"%(stair_i,j),(sx,yy,zz),(sw,step_depth+.8,rise),M["stone"],daming_recon,"DM_HANYUAN_LONGWEI_STEP")
# The hall sits on the terrace; flanking towers represent the paired pavilions associated with the site.
build_hall("DM_HANYUAN_HALL","含元殿_大朝正殿复原",3200,4835,152,82,19.0,5.5,14.5,9,2,M["roof"],daming_recon,M["plaster"],5,EVIDENCE_DAMING)
build_hall("DM_XIANGLUAN_PAVILION","翔鸾阁_西侧楼阁意象复原",3026,4830,42,48,19.0,4.2,12.0,5,2,M["roof2"],daming_recon,M["plaster"],1,EVIDENCE_RECON)
build_hall("DM_QIFENG_PAVILION","栖凤阁_东侧楼阁意象复原",3374,4830,42,48,19.0,4.2,12.0,5,2,M["roof2"],daming_recon,M["plaster"],1,EVIDENCE_RECON)
# Formal courts draw closer and become less monumental northward.
add_axis_court("大明宫_宣政殿前庭",3200,5260,590,210,2.42,M["paving"],daming_recon,"DM_XUANZHENG_COURT")
build_hall("DM_XUANZHENG_HALL","宣政殿_中朝正殿复原",3200,5420,140,82,2.45,8.0,12.0,7,2,M["roof"],daming_recon,M["plaster"],3,EVIDENCE_DAMING)
add_axis_court("大明宫_紫宸殿内朝庭院",3200,5740,500,185,2.42,M["paving"],daming_recon,"DM_ZICHEN_COURT")
build_hall("DM_ZICHEN_HALL","紫宸殿_内朝常朝复原",3200,5890,125,78,2.45,7.0,11.0,7,2,M["roof"],daming_recon,M["plaster"],3,EVIDENCE_DAMING)
# Secondary courts flank the axial route. These are deliberately unlabelled archaeological claims.
for cx,cy,w,d,tag in [(2700,5160,190,122,"西外朝"),(3700,5160,176,112,"东外朝"),(2725,5730,176,112,"西内朝"),(3680,5730,190,122,"东内朝"),(2860,6060,145,92,"西园林院"),(3510,6060,145,92,"东园林院")]:
    for side in (-1,1):
        box("大明宫_院墙横_%s_%s"%(tag,side),(cx,cy+side*d/2,4.2),(w,5.0,4.0),M["earth"],daming_recon,"DM_COURT_WALL")
    for side in (-1,1):
        box("大明宫_院墙纵_%s_%s"%(tag,side),(cx+side*w/2,cy,4.2),(5.0,d,4.0),M["earth"],daming_recon,"DM_COURT_WALL")
    build_hall("DM_SIDE_"+tag,tag+"院落主屋_复原",cx,cy,w*.62,d*.58,2.35,5.0,9.2,5,1,M["roof2"],daming_recon,M["plaster"],1,EVIDENCE_RECON)
    build_hall("DM_ANNEX_"+tag,tag+"配屋_复原",cx-w*.28,cy-d*.20,w*.20,d*.25,2.35,3.2,6.0,3,1,M["roof2"],daming_recon,M["plaster"],1,EVIDENCE_RECON)
# Roofed galleries connect subsidiary courts but avoid filling the main ceremonial sightline.
for sx in (2820,3580):
    for yy in (4930,5480,5980):
        box("大明宫_廊庑墙_%s_%s"%(sx,yy),(sx,yy,6.0),(8,205,7.0),M["plaster"],daming_recon,"DM_GALLERY_WALL")
        add_roof("大明宫_廊庑顶_%s_%s"%(sx,yy),sx,yy,10,18,212,5.0,M["roof2"],daming_recon,"DM_GALLERY_ROOF")
        for j in range(8):
            cylinder("大明宫_廊柱_%s_%s_%s"%(sx,yy,j),(sx,yy-96+j*27.4,6.5),.62,8,M["wood"],daming_recon,"DM_GALLERY_COLUMN")
# Irregular northern Taiye pond, island, tree belt and lakeside pavilions.
pond_points=add_poly_water("太液池_西池水面_游戏园林复原",3240,6250,320,152,2.58,M["water"],daming_recon,"DM_TAIYE_POND",seed=20261011,n=40)
# Raised island drawn as a low faceted mound, with one compact pavilion.
island_poly=[]
for i in range(14):
    a=2*math.pi*i/14
    rr=1+.12*math.sin(3*a)+.06*math.cos(5*a)
    island_poly.append((3240+44*rr*math.cos(a),6250+25*rr*math.sin(a)))
rect_ground("太液池_蓬莱岛_游戏重建",island_poly,3.8,M["grass"],daming_recon,"DM_PENGLAI_ISLAND",EVIDENCE_RECON,SRC_DAMING)
build_hall("DM_ISLAND_PAVILION","太液池_岛上亭榭复原",3240,6250,34,27,3.9,1.0,5.8,3,1,M["roof2"],daming_recon,M["plaster"],1,EVIDENCE_RECON)
for i,(px,py) in enumerate([(2875,6280),(3590,6280),(3190,6440)]):
    build_hall("DM_LAKESIDE_PAVILION_%02d"%i,"太液池_岸边水榭_%02d"%i,px,py,40,32,2.7,1.2,6.2,3,1,M["roof2"],daming_recon,M["plaster"],1,EVIDENCE_RECON)
# Tree groups frame the pool and exterior compounds; central axis remains open.
rng=random.Random(7401)
tree_positions=[(2310,4700),(2370,5100),(2320,5580),(2400,6100),(3880,4600),(3940,5050),(3890,5480),(3650,6250),
                (2940,6150),(3000,6370),(3500,6150),(3560,6370),(2790,6350),(3690,6360)]
for i,(tx,ty) in enumerate(tree_positions):
    add_tree("大明宫_苑林树_%02d"%i,tx,ty,2.2,12+rng.random()*6,daming_recon,"DM_GARDEN_TREE")

# ---------- Cinematic lighting / cameras ----------
def track(obj, target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()


def camera(name, location, target, lens, focus_point, fstop=7.1):
    data=bpy.data.cameras.new(name+"_data")
    data.lens=lens
    data.clip_start=.1
    data.clip_end=8000
    data.dof.use_dof=True
    data.dof.aperture_fstop=fstop
    obj=bpy.data.objects.new(name,data)
    cin_col.objects.link(obj)
    obj.location=location
    track(obj,target)
    focus=bpy.data.objects.new(name+"_focus",None)
    cin_col.objects.link(focus)
    focus.location=focus_point
    focus.hide_render=True
    data.dof.focus_object=focus
    obj["V6_CinematicCamera"]="Camera for V6 palace still; not archaeological evidence."
    return obj


def area_light(name, location, target, power, color, size):
    data=bpy.data.lights.new(name,"AREA")
    data.energy=power
    data.color=color
    data.shape="DISK"
    data.size=size
    ob=bpy.data.objects.new(name,data)
    cin_col.objects.link(ob)
    ob.location=location
    track(ob,target)
    return ob

# Warm late-afternoon key light with cool soft fill; filmic look only, not a historical claim.
ld=bpy.data.lights.new("V6_电影主光_低角暖阳","SUN")
ld.energy=2.0
ld.angle=math.radians(10)
ld.color=(1.0,.78,.57)
sun=bpy.data.objects.new("V6_电影主光_低角暖阳",ld)
cin_col.objects.link(sun)
sun.location=(2500,-4200,4200)
track(sun,(1600,3800,0))
# Broad, soft location fill lights.
area_light("V6_太极宫_暖色轮廓补光",(-400,2450,270),(0,3300,22),1_600_000,(1.0,.68,.42),480)
area_light("V6_太极宫_冷色环境补光",(950,3350,180),(0,3300,24),850_000,(.46,.67,1.0),600)
area_light("V6_大明宫_夕照主补光",(2480,4550,220),(3200,4850,35),2_400_000,(1.0,.72,.43),620)
area_light("V6_大明宫_水面冷色轮廓",(3800,6160,170),(3250,5650,26),1_300_000,(.48,.72,1.0),700)

cam_taiji=camera("V6_Camera_Taiji_承天门望太极殿",(70,2475,7.5),(0,3280,32),58,(0,3230,38),6.3)
cam_daming=camera("V6_Camera_Daming_含元殿大朝会",(2875,4480,43),(3200,4850,34),47,(3200,4840,42),7.1)
cam_daming_aerial=camera("V6_Camera_Daming_太液池轴线总览",(4400,4650,740),(3200,5550,24),54,(3200,5480,18),9.0)

# Render preferences: Eevee for fast, high-resolution local cinematics over the full city background.
scene.render.engine="BLENDER_EEVEE"
try:
    scene.eevee.taa_render_samples=64
except Exception:
    pass
scene.render.resolution_x=1920
scene.render.resolution_y=1080
scene.render.resolution_percentage=90
scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGBA"
scene.render.film_transparent=False
scene.render.image_settings.color_depth="8"
scene.view_settings.view_transform="AgX"
try:
    scene.view_settings.look="AgX - Medium High Contrast"
except Exception:
    pass
scene.view_settings.exposure=0.45
scene.view_settings.gamma=1.0
world=scene.world or bpy.data.worlds.new("V6_电影氛围")
scene.world=world
world.use_nodes=True
bg=world.node_tree.nodes.get("Background")
if bg:
    bg.inputs["Color"].default_value=(0.12,0.16,0.18,1)
    bg.inputs["Strength"].default_value=.42

# Render each local detail frame; city baseline remains present in the scene outside the palace site.
scene.camera=cam_taiji
scene.render.filepath=TAIJI_RENDER
print("V6_RENDER_TAIJI",TAIJI_RENDER,flush=True)
bpy.ops.render.render(write_still=True)
print("V6_TAIJI_DONE",os.path.getsize(TAIJI_RENDER),flush=True)
scene.camera=cam_daming
scene.render.filepath=DAMING_RENDER
print("V6_RENDER_DAMING",DAMING_RENDER,flush=True)
bpy.ops.render.render(write_still=True)
print("V6_DAMING_DONE",os.path.getsize(DAMING_RENDER),flush=True)

# Final editing state opens in the Daming Palace cinematic camera view.
scene.camera=cam_daming
scene.render.filepath=DAMING_RENDER
scene["V6_TaijiEvidenceSummary"]="承天门—太极殿—两仪殿等殿名和前朝/中朝/内朝功能来自公开文史；建筑形式、几何尺度、园林细节是低置信游戏重建。"
scene["V6_DamingEvidenceSummary"]="大明宫城外东北位置、南墙共用、丹凤门—含元殿—宣政殿—紫宸殿序列与太液池园林由公开文史/遗址资料支持；本模型可视建筑细节和未发掘空间均是低置信游戏重建。"
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_perspective="CAMERA"
            area.spaces.active.overlay.show_floor=False
            area.spaces.active.overlay.show_axis_x=False
            area.spaces.active.overlay.show_axis_y=False
            try:
                area.spaces.active.shading.type="MATERIAL"
            except Exception:
                area.spaces.active.shading.type="SOLID"
bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("V6_BLEND_SAVED",OUT_BLEND,os.path.getsize(OUT_BLEND),flush=True)

# Export visible static meshes only. Cameras, lights, type labels, empty anchors and archived proxies are excluded.
for o in bpy.context.selected_objects:
    o.select_set(False)
mesh_objects=[]
for obj in scene.objects:
    if obj.type!="MESH" or obj.hide_render or obj.name.startswith("比例尺_"):
        continue
    if archive_col.name in [c.name for c in obj.users_collection]:
        continue
    obj.select_set(True)
    mesh_objects.append(obj)
if not mesh_objects:
    raise RuntimeError("No visible meshes available for GLB export")
bpy.context.view_layer.objects.active=mesh_objects[0]
print("V6_GLB_EXPORT_MESH_COUNT",len(mesh_objects),flush=True)
bpy.ops.export_scene.gltf(filepath=TMP_GLB,export_format="GLB",use_selection=True,
    export_cameras=False,export_lights=False,export_extras=True,
    export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,
    export_draco_position_quantization=16,export_draco_normal_quantization=10,
    export_draco_texcoord_quantization=12,export_draco_color_quantization=8,
    export_draco_generic_quantization=12)
if not os.path.exists(TMP_GLB) or os.path.getsize(TMP_GLB)<1024*1024:
    raise RuntimeError("Compressed v6 GLB is missing or unexpectedly small")
os.replace(TMP_GLB,OUT_GLB)
print("V6_GLB_SAVED",OUT_GLB,os.path.getsize(OUT_GLB),flush=True)

manifest={
  "project":"唐长安自由探索地图 v6｜太极宫与大明宫电影级局部深化",
  "baseline":"v5_water_system preserved; only v6 file changed",
  "scale":"1 Blender Unit = 1 m",
  "city_footprint_m":[9600,8500],"wards":108,
  "palace_locations":"Taiji Palace remains within north palace/citadel area; Daming Palace remains a separate NE precinct outside the outer city and shares its south boundary with the existing north city wall.",
  "outputs":{"blend":OUT_BLEND,"glb":OUT_GLB,"taiji_cinematic":TAIJI_RENDER,"daming_cinematic":DAMING_RENDER},
  "evidence":{"documented_sequence":"Taiji: Chengtian Gate / Taiji Hall / Liangyi Hall; Daming: Danfeng Gate / Hanyuan Hall / Xuanzheng Hall / Zichen Hall / Taiye Pond.",
               "game_reconstruction":"Precise building coordinates, dimensions, timber framing, roof profiles, ornaments, garden shorelines, pond island, secondary courts, garden trees and cinematic lighting.",
               "wall":"Daming outer palace walls use rammed-earth visual language; south shared wall is not duplicated. Display thickness/height and crenellations remain illustrative."},
  "sources":[SRC_TAIJI,SRC_DAMING,"Daming wall and water research notes: /workspace/changan_fullscale/research_water_walls_sources.md"],
  "deepseek_collaboration":{"model":"deepseek-flash","parallel_specialists":4,"report":"/workspace/changan_fullscale/deepseek_palace_design_review.md"},
  "render_engine":"Blender Eevee Next; 1920x1080 output, 90% render scale; AgX and warm/cool cinematic light mix.",
  "editable_groups":[taiji_anchor.name,taiji_recon.name,daming_anchor.name,daming_recon.name,archive_col.name],
  "limits":"This is a cinematic game reconstruction, not a conservation-grade archaeological reconstruction. Documented names/functions and uncertain geometry are separately tagged on objects."
}
with open(MANIFEST,"w",encoding="utf-8") as f:
    json.dump(manifest,f,ensure_ascii=False,indent=2)

readme=f'''# 唐长安 v6｜太极宫与大明宫局部深化

## 交付

- `{os.path.basename(OUT_BLEND)}`：基于 v5 的可编辑增量工程；v5 原文件保持不变。
- `{os.path.basename(OUT_GLB)}`：Draco 压缩 GLB，包含可见静态网格和对象证据属性。
- `{os.path.basename(TAIJI_RENDER)}`：太极宫低机位轴线电影帧。
- `{os.path.basename(DAMING_RENDER)}`：大明宫含元殿高台电影帧。
- `{os.path.basename(MANIFEST)}`：范围、输出、来源和证据边界清单。
- `deepseek_palace_design_review.md`：4 位并行协作者审阅（仅 deepseek-flash）。

## 场景内容

- **太极宫**：保留现有宫城/皇城外墙与南部官署 v5 几何；细化承天门、前朝仪门、太极殿、两仪殿、甘露殿、配殿、廊庑、水庭和内苑树木。正式序列保持“承天门—太极殿—两仪殿—内廷”的可读节奏。
- **大明宫**：继续位于外郭城东北侧城外；共享南侧外郭北墙，不重复建墙。重建非共用夯土宫墙、丹凤门、含元殿高台和龙尾道、翔鸾/栖凤两侧楼阁意象、宣政殿、紫宸殿、太液池岛屿与岸边水榭。
- 两个宫苑都使用独立集合；旧宫殿代理移入 `00_V5_旧宫殿低模代理_保留可回退_不导出`，可在 Blender 中取消集合隐藏进行比对。

## 考古/复原边界

公开资料支持主要殿名、功能和空间序列；大明宫外置位置、共享南墙、含元殿的轴线地位与高台意象、北部太液池均作为场景锚点。所有逐殿精确坐标、开间数、柱网、屋顶形式、斗栱、颜色/金饰、台基具体标高与边界、园林岸线、岛形及配殿位置，均为电影化游戏复原，不应解释为遗址精确测绘。对象按 `Evidence`、`Confidence`、`EvidenceNote`、`SourceRef` 与 `GameID` 标记。

## 主要来源

1. 中国文化研究院，张珂《美轮美奂的唐三宫》（2020）：<https://chiculture.org.hk/sc/china-five-thousand-years/3442>。支持太极宫和大明宫的主要殿名、功能/序列和大明宫北部园林描述；不提供本模型的逐殿测绘坐标。
2. 文化和旅游部《唐大明宫含元殿遗址保护工程全面竣工》（2005）：<https://www.mct.gov.cn/whzx/whyw/201112/t20111201_707767.htm>。支持含元殿作为大明宫中轴第一座正殿、遗址保护与大朝会背景；文中提到殿址面积约 7 万平方米，模型没有把该报道数字等同于建筑净占地或复原建筑精确尺寸。
3. 大明宫墙基与水系统来源摘记：`research_water_walls_sources.md`、`daming_sources.md`。宫墙夯土和公开墙基数据为材质/边界参考；模型的可见墙高、墙顶、垛口均是游戏尺度。

## 复现

```bash
blender -b `{os.path.basename(BASE)}` --python `{os.path.basename(__file__)}`
```

该脚本另存 v6，不覆盖 v5；生成两张电影近景、v6 Blend、压缩 GLB、JSON 清单。
'''
with open(README,"w",encoding="utf-8") as f:
    f.write(readme)
print("V6_MANIFEST_SAVED",MANIFEST,flush=True)
print("V6_README_SAVED",README,flush=True)
