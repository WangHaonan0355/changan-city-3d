import bpy, math, os, json, re, random
from mathutils import Vector

ROOT = "/workspace/changan_fullscale"
BASE = os.path.join(ROOT, "tang_changan_free_explore_v6_palaces.blend")
OUT_BLEND = os.path.join(ROOT, "tang_changan_free_explore_v7_ultra_world.blend")
OUT_GLB = os.path.join(ROOT, "tang_changan_free_explore_v7_ultra_world.glb")
TMP_GLB = os.path.join(ROOT, "tang_changan_free_explore_v7_tmp.glb")
CITY_IMG = os.path.join(ROOT, "tang_changan_v7_city_cinematic_raw.png")
TAIJI_IMG = os.path.join(ROOT, "tang_changan_v7_taiji_cinematic_raw.png")
DAMING_IMG = os.path.join(ROOT, "tang_changan_v7_daming_cinematic_raw.png")
GAME_MANIFEST = os.path.join(ROOT, "game_world_manifest_v7.json")
README = os.path.join(ROOT, "README_长安V7开放世界与电影渲染.md")

print("V7_START", BASE, flush=True)
bpy.ops.wm.open_mainfile(filepath=BASE)
scene = bpy.context.scene
scene["Version"] = "v7_ultra_world_cinematic"
scene["V7_Baseline"] = "Built from v6, which preserves v5; v5/v6 source files are unchanged."
scene["V7_World"] = "Approx. 9.6 x 8.5 km; 108 wards; Daming Palace remains an exterior NE appendage sharing the north city wall."
scene["V7_EvidencePolicy"] = "Public sources anchor names, functions, broad sequences and known sites; detailed placement, geometry, paint, garden, figures and game routes are reconstructions."

# Collections are toggleable so visual-only game dressing can be replaced by engine assets.
def ensure_collection(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
    parent = parent or scene.collection
    if c.name not in [ch.name for ch in parent.children]:
        parent.children.link(c)
    return c

root = ensure_collection("V7_开放世界美术与导航增量")
arch = ensure_collection("V7A_宫殿木构与台基细化_C游戏复原", root)
life = ensure_collection("V7B_仪仗与人物比例参照_静态可替换", root)
poi_col = ensure_collection("V7C_开放世界POI锚点_不导出静态网格", root)
rig_col = ensure_collection("V7D_电影镜头与渲染设置_不导出", root)

# Helpers for linked primitives and batched mesh assets.
def set_material(name, color, roughness=0.75, metallic=0.0, emission=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    rgba = (*color, 1.0)
    m.diffuse_color = rgba
    m.use_nodes = True
    bs = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bs:
        bs.inputs["Base Color"].default_value = rgba
        bs.inputs["Roughness"].default_value = roughness
        bs.inputs["Metallic"].default_value = metallic
        if emission:
            bs.inputs["Emission Color"].default_value = (*emission, 1.0)
            bs.inputs["Emission Strength"].default_value = 0.5
    m["V7_EvidenceNote"] = "电影美术色彩与材质变化是游戏重建，不构成考古色彩结论。"
    return m

M_STONE = bpy.data.materials.get("V6_石台基灰米色") or set_material("V7_石构件_暖灰砂岩", (.45,.41,.33), .86)
M_CAP = bpy.data.materials.get("V6_墙顶夯土与石压顶") or M_STONE
M_WOOD = bpy.data.materials.get("V6_深朱栗木构") or set_material("V7_木构_深栗", (.25,.07,.035), .65)
M_WOOD_LIGHT = bpy.data.materials.get("V6_木构朱褐彩饰_重建") or set_material("V7_木构_暖朱褐", (.43,.13,.07), .62)
M_FLAG_RED = set_material("V7_仪仗旗幡_赭红织物_C游戏复原", (.38,.085,.045), .94)
M_FLAG_GREEN = set_material("V7_仪仗旗幡_松绿织物_C游戏复原", (.09,.19,.15), .94)
M_ROBE = [
    set_material("V7_人物衣料_朱砂赭", (.35,.105,.055), .92),
    set_material("V7_人物衣料_松柏青", (.095,.18,.16), .92),
    set_material("V7_人物衣料_土黄褐", (.43,.31,.15), .94),
    set_material("V7_人物衣料_烟灰", (.19,.19,.18), .95),
]
M_SKIN = set_material("V7_人物肤色占位", (.42,.28,.18), .92)

# Fine surface relief on shared materials; restrained so the 1:1 city does not sparkle/noise at LOD.
def add_micro_bump(material, scale, strength, distance):
    if not material or not material.use_nodes or any(n.name == "V7_MicroSurfaceNoise" for n in material.node_tree.nodes):
        return
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    bs = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bs:
        return
    texcoord = nodes.new("ShaderNodeTexCoord"); texcoord.name = "V7_SurfaceCoordinates"
    tex = nodes.new("ShaderNodeTexNoise"); tex.name = "V7_MicroSurfaceNoise"
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 2.0
    tex.inputs["Roughness"].default_value = .65
    bump = nodes.new("ShaderNodeBump"); bump.name = "V7_SubtleRelief"
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = distance
    links.new(texcoord.outputs["Generated"], tex.inputs["Vector"])
    links.new(tex.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bs.inputs["Normal"])

# Warm/cool roof variants across the existing 42 shared house prototypes add authored variation without per-building mesh duplication.
roof_palettes = {
    "V3_瓦当脊筒_灰陶": [(0.105,.135,.15),(0.14,.16,.17),(0.18,.19,.19)],
    "V3_瓦当脊筒_陶褐": [(.20,.12,.075),(.25,.15,.09),(.29,.18,.11)],
}
roof_variant_materials = {}
for base_name, colors in roof_palettes.items():
    base = bpy.data.materials.get(base_name)
    for idx, color in enumerate(colors, 1):
        name = f"V7_{base_name}_{idx:02d}"
        vm = bpy.data.materials.get(name)
        if vm is None:
            vm = base.copy() if base else bpy.data.materials.new(name)
            vm.name = name
        rgba = (*color,1)
        vm.diffuse_color = rgba; vm.use_nodes = True
        bs = next((n for n in vm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bs:
            bs.inputs["Base Color"].default_value = rgba
            bs.inputs["Roughness"].default_value = .83
        vm["V7_EvidenceNote"] = "灰陶/暖陶为视觉变体，不能据此判断遗址屋瓦颜色。"
        roof_variant_materials[(base_name,idx)] = vm

mesh_variation = {}
house_instances = 0
for obj in scene.objects:
    if obj.type != "MESH" or not obj.get("DetailVariantID"):
        continue
    match = re.search(r"_V3_(\d+)$", str(obj.get("DetailVariantID", "")))
    if not match:
        continue
    idx = max(1, min(3, int(match.group(1))))
    mesh = obj.data
    key = mesh.as_pointer()
    if key in mesh_variation:
        continue
    mesh_variation[key] = idx
    for slot_i, old in enumerate(list(mesh.materials)):
        if old and old.name in roof_palettes:
            mesh.materials[slot_i] = roof_variant_materials[(old.name,idx)]
    house_instances += int(mesh.users)
print("V7_ROOF_PROTOTYPE_VARIANTS", len(mesh_variation), "detail_instances_seen", house_instances, flush=True)

city_palette = {
    "V3_瓦垄与瓦缝_阴影": (.07,.085,.09),
    "V3_檐椽与门板_深栗木": (.16,.065,.035),
    "V3_木构磨亮边": (.27,.12,.065),
    "V1_屋顶灰陶瓦": (.15,.17,.17),
    "V1_屋顶暖棕陶瓦": (.27,.17,.11),
    "屋顶_灰陶瓦": (.17,.18,.18),
    "屋顶_暖棕陶瓦": (.28,.18,.12),
    "坊宅墙体_浅灰土": (.52,.44,.34),
    "坊宅墙体_浅褐": (.48,.38,.28),
    "屋顶_宫殿灰瓦": (.10,.16,.17),
}
for material in bpy.data.materials:
    if material.name in city_palette:
        col = (*city_palette[material.name],1)
        material.diffuse_color = col
        if material.use_nodes:
            bs = next((n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bs: bs.inputs["Base Color"].default_value = col
    n=material.name.lower()
    if any(k in n for k in ("瓦","roof","陶瓦")):
        add_micro_bump(material, 70.0, .10, .018)
    elif any(k in n for k in ("夯土","墙体","坊墙","plaster")):
        add_micro_bump(material, 18.0, .08, .025)
    elif any(k in n for k in ("木构","门板","檐椽")):
        add_micro_bump(material, 25.0, .10, .018)

# Curl the ends of the V6 roof eaves upward very slightly to break the perfectly straight silhouette.
roof_mesh_count = 0
for obj in bpy.data.objects:
    if obj.type != "MESH" or not obj.name.endswith("_瓦面"):
        continue
    gid = str(obj.get("GameID", ""))
    if not (gid.startswith("TJ_") or gid.startswith("DM_")):
        continue
    coords = [v.co for v in obj.data.vertices]
    if len(coords) < 4:
        continue
    minx,maxx=min(v.x for v in coords),max(v.x for v in coords)
    miny,maxy=min(v.y for v in coords),max(v.y for v in coords)
    cx,cy=(minx+maxx)/2,(miny+maxy)/2
    hx,hy=max((maxx-minx)/2,1e-4),max((maxy-miny)/2,1e-4)
    changed=False
    for v in obj.data.vertices:
        dx=min(1.0,abs(v.co.x-cx)/hx); dy=min(1.0,abs(v.co.y-cy)/hy)
        if dx>.90 and dy>.90:
            v.co.z += 1.25 * (dx**2) * (dy**2)
            changed=True
    if changed:
        obj.data.update(); obj["V7_EaveTreatment"]="Slightly upturned eave tips; game reconstruction"; roof_mesh_count+=1
print("V7_ROOF_SILHOUETTES_REFINED", roof_mesh_count, flush=True)

# Batched geometry helpers. All coordinates are world-space metres; each batch is a single mesh object.
def add_box_geo(verts, faces, center, dims):
    x,y,z=center; sx,sy,sz=dims; k=len(verts)
    verts.extend([(x-sx/2,y-sy/2,z-sz/2),(x+sx/2,y-sy/2,z-sz/2),(x+sx/2,y+sy/2,z-sz/2),(x-sx/2,y+sy/2,z-sz/2),
                  (x-sx/2,y-sy/2,z+sz/2),(x+sx/2,y-sy/2,z+sz/2),(x+sx/2,y+sy/2,z+sz/2),(x-sx/2,y+sy/2,z+sz/2)])
    faces.extend([(k,k+3,k+2,k+1),(k+4,k+5,k+6,k+7),(k,k+1,k+5,k+4),(k+1,k+2,k+6,k+5),(k+2,k+3,k+7,k+6),(k+3,k,k+4,k+7)])

def add_round_beam(verts, faces, a, b, radius, sides=6):
    a,b=Vector(a),Vector(b); axis=(b-a).normalized()
    ref=Vector((1,0,0)) if abs(axis.dot(Vector((1,0,0))))<.88 else Vector((0,1,0))
    u=axis.cross(ref).normalized()*radius; v=axis.cross(u).normalized()*radius
    k=len(verts)
    for p in (a,b):
        for j in range(sides):
            q=p+u*math.cos(2*math.pi*j/sides)+v*math.sin(2*math.pi*j/sides)
            verts.append(tuple(q))
    faces.append(tuple(k+j for j in reversed(range(sides))))
    faces.append(tuple(k+sides+j for j in range(sides)))
    for j in range(sides): faces.append((k+j,k+(j+1)%sides,k+sides+(j+1)%sides,k+sides+j))

def make_mesh_obj(name, verts, faces, material, collection, gid, note):
    me=bpy.data.meshes.new(name+"_mesh"); me.from_pydata(verts,[],faces); me.materials.append(material); me.update()
    ob=bpy.data.objects.new(name,me); collection.objects.link(ob)
    ob["GameID"]=gid; ob["AssetType"]="palace_detail_batch"; ob["Evidence"]="C_game_reconstruction"; ob["Confidence"]="low"
    ob["EvidenceNote"]=note; ob["Collision"]="none_visual_only"; ob["Version"]="V7"
    return ob

# Compact rafter/bracket lines below each major roof. The mesh is batched per hall to keep object count sane.
halls = [
    ("承天门",0,2620,144,52,2.2,5.5,10.0,2),
    ("太极殿",0,3230,215,135,2.4,9.0,13.5,2),
    ("两仪殿",0,3650,195,126,2.35,8.0,12.0,2),
    ("甘露殿",0,3950,145,88,2.3,6.0,9.2,1),
    ("前朝仪门",0,2840,154,90,2.3,5.0,8.8,2),
    ("丹凤门",3200,4258,154,46,2.25,7.0,12.0,2),
    ("含元殿",3200,4835,152,82,19.0,5.5,14.5,2),
    ("宣政殿",3200,5420,140,82,2.45,8.0,12.0,2),
    ("紫宸殿",3200,5890,125,78,2.45,7.0,11.0,2),
    ("翔鸾阁",3026,4830,42,48,19.0,4.2,12.0,2),
    ("栖凤阁",3374,4830,42,48,19.0,4.2,12.0,2),
    ("太液池岛亭",3240,6250,34,27,3.9,1.0,5.8,1),
]
for tag,x,y,w,d,gz,podium,post_h,tiers in halls:
    rv,rf=[],[]
    floor=gz+podium
    beamz=floor+post_h+2.5
    low_eave=beamz+1.8
    roofs=[(low_eave,w*1.13,d*1.10,max(5.0,d*.18))]
    if tiers>=2: roofs.append((low_eave+d*.19,w*.82,d*.76,max(4.0,d*.16)))
    for eave,rw,rd,rise in roofs:
        span=rw*.88
        count=max(5,min(23,int(rw/7.5)))
        for side in (-1,1):
            for j in range(count+1):
                xx=-span/2+span*j/count
                q=min(1.0,max(0.0,(abs(xx)-rw*.32)/(rw*.18)))
                zc=eave+rise*(1-q)+.45
                ye=y+side*rd*.47
                ze=eave+.45+1.1*(abs(xx)/(rw*.5))**4
                add_round_beam(rv,rf,(x+xx,y,zc),(x+xx,ye,ze),max(.11,min(.22,rw/900)),6)
    if rf:
        make_mesh_obj("V7_"+tag+"_椽条与檐下木构合批",rv,rf,M_WOOD_LIGHT,arch,"PALACE-RAFTER-"+tag,
                      "檐椽、檐口曲线与木构细节为可读性增强的游戏复原；非逐殿遗址测绘。")

# Stone balustrades on a carefully selected set of major terraces; front stair opening is kept clear.
rail_halls=[("太极殿",0,3230,215,135,2.4,9.0), ("两仪殿",0,3650,195,126,2.35,8.0),
            ("含元殿",3200,4835,152,82,19.0,5.5), ("宣政殿",3200,5420,140,82,2.45,8.0),
            ("紫宸殿",3200,5890,125,78,2.45,7.0)]
for tag,x,y,w,d,gz,podium in rail_halls:
    verts,faces=[],[]; top=gz+podium+1.1
    rw=w*1.12; rd=d*1.14; off=4.0
    # Three closed sides and two short front wings with a ceremonial stair gap.
    segments=[((x-rw/2+off,y+rd/2-off),(x+rw/2-off,y+rd/2-off)),
              ((x-rw/2+off,y-rd/2+off),(x-w*.30,y-rd/2+off)),
              ((x+w*.30,y-rd/2+off),(x+rw/2-off,y-rd/2+off)),
              ((x-rw/2+off,y-rd/2+off),(x-rw/2+off,y+rd/2-off)),
              ((x+rw/2-off,y-rd/2+off),(x+rw/2-off,y+rd/2-off))]
    for (x1,y1),(x2,y2) in segments:
        length=math.hypot(x2-x1,y2-y1); n=max(2,int(length/7.0))
        add_box_geo(verts,faces,((x1+x2)/2,(y1+y2)/2,top-.12),(length,.55,.30))
        add_box_geo(verts,faces,((x1+x2)/2,(y1+y2)/2,top-.78),(length,.38,.22))
        for i in range(n+1):
            t=i/n; px=x1+(x2-x1)*t; py=y1+(y2-y1)*t
            add_box_geo(verts,faces,(px,py,top-.51),(.60,.60,.88))
    make_mesh_obj("V7_"+tag+"_台基望柱栏板合批",verts,faces,M_STONE,arch,"PALACE-BALUSTRADE-"+tag,
                  "台基栏板和望柱均为可切换游戏复原，不主张逐殿考古复原位置。")

# Ceremony banners at palace approaches, designed as replaceable low-detail scenic props.
def add_banner(name,x,y,z,height,cloth_w,material):
    v,f=[],[]
    add_round_beam(v,f,(x,y,z),(x,y,z+height),.13,8)
    # two-sided, subtly swept cloth silhouette, with a swallow-tail point
    base=z+height*.48; top=z+height*.96; half=cloth_w*.5
    k=len(v); v.extend([(x,y-.12,base),(x,y-.12,top),(x+half,y-.12,top-.5),(x+half*.86,y-.12,base+.7),(x,y-.12,base+.35),
                       (x,y+.12,base),(x+half*.86,y+.12,base+.7),(x+half,y+.12,top-.5),(x,y+.12,top)])
    f.extend([(k,k+1,k+2,k+3,k+4),(k+5,k+6,k+7,k+8)])
    return make_mesh_obj(name,v,f,material,life,"SCENIC-BANNER-"+name,
                         "宫廷旗幡的具体使用情景、色彩和位置均为可替换游戏美术假设。")
for sx,ma in [(-1,M_FLAG_RED),(1,M_FLAG_GREEN)]:
    add_banner("太极宫_朝仪旗幡_%s"%sx,sx*112,3120,2.5,14,5.5,ma)
    add_banner("大明宫_含元殿仪仗旗幡_%s"%sx,3200+sx*185,4610,2.5,16,6.0,ma)

# Static scale figures are deliberately grouped/replaceable; not collision meshes or gameplay NPCs.
def append_frustum(verts,faces,mids,cx,cy,z0,z1,r0,r1,mat_id,sides=8):
    k=len(verts)
    for z,r in ((z0,r0),(z1,r1)):
        for j in range(sides):
            a=2*math.pi*j/sides
            verts.append((cx+r*math.cos(a),cy+r*math.sin(a),z))
    faces.append(tuple(k+j for j in reversed(range(sides)))); mids.append(mat_id)
    faces.append(tuple(k+sides+j for j in range(sides))); mids.append(mat_id)
    for j in range(sides): faces.append((k+j,k+(j+1)%sides,k+sides+(j+1)%sides,k+sides+j)); mids.append(mat_id)

def add_scale_figure(verts,faces,mids,x,y,z,variant,yaw=0.0):
    # Build local rings then rotate about the figure origin into a simple robe/head/hat silhouette.
    start=len(verts); tempv=[]; tempf=[]; tempi=[]
    append_frustum(tempv,tempf,tempi,0,0,.05,1.15,.30,.22,variant,8)
    append_frustum(tempv,tempf,tempi,0,0,1.18,1.34,.28,.30,variant,8)
    append_frustum(tempv,tempf,tempi,0,0,1.30,1.55,.13,.13,4,8)
    append_frustum(tempv,tempf,tempi,0,0,1.55,1.72,.14,.045,variant,8)
    # Robe sleeves held close to body so they remain distinct but do not block routes.
    add_round_beam(tempv,tempf,(-.22,0,1.15),(-.34,0,.87),.085,6)
    tempi.extend([variant]*len(tempf)-len(tempi)) if False else None
    # add_round_beam appends one cap and seven faces; all belong to robe material
    extra=len(tempf)-len(tempi); tempi.extend([variant]*extra)
    before=len(tempf); add_round_beam(tempv,tempf,(.22,0,1.15),(.34,0,.87),.085,6); tempi.extend([variant]*(len(tempf)-before))
    co,si=math.cos(yaw),math.sin(yaw)
    for vx,vy,vz in tempv:
        verts.append((x+co*vx-si*vy,y+si*vx+co*vy,z+vz))
    faces.extend([tuple(start+i for i in face) for face in tempf]); mids.extend(tempi)

people_v,people_f,people_m=[],[],[]
figure_positions=[]
for yy in (3055,3110,3170,3235,3290):
    for sx in (-1,1): figure_positions.append((sx*24,yy,2.45, (int(abs(yy)//5)+int(sx>0))%4))
for yy in (4660,4705,4750,4795,4835):
    for sx in (-1,1): figure_positions.append((3200+sx*31,yy,2.50, (int(yy//10)+int(sx>0))%4))
for i,(x,y,z,var) in enumerate(figure_positions): add_scale_figure(people_v,people_f,people_m,x,y,z,var,0.0 if i%2 else math.pi)
people_mesh=bpy.data.meshes.new("V7_静态人物比例参照_mesh"); people_mesh.from_pydata(people_v,[],people_f)
for ma in M_ROBE+[M_SKIN]: people_mesh.materials.append(ma)
people_mesh.update()
for poly,mi in zip(people_mesh.polygons,people_m): poly.material_index=mi
people_obj=bpy.data.objects.new("V7_太极宫与大明宫_仪仗人物比例参照_静态占位",people_mesh); life.objects.link(people_obj)
people_obj["GameID"]="SCENIC-SCALE-FIGURES-V7"; people_obj["AssetType"]="static_character_scale_reference"
people_obj["Evidence"]="C_game_reconstruction"; people_obj["Confidence"]="low"; people_obj["Collision"]="none_visual_only"
people_obj["AnimationStatus"]="static visual placeholder; replace with rigged/animated NPCs before gameplay"
people_obj["Count"] = len(figure_positions)

# Create inspectable, searchable POI anchors for the world map; anchors are metadata, not meshes.
if os.path.exists(GAME_MANIFEST):
    with open(GAME_MANIFEST,encoding="utf-8") as f: game_manifest=json.load(f)
else:
    game_manifest={"pois":[]}
for p in game_manifest.get("pois",[]):
    ob=bpy.data.objects.new(p["name"],None); poi_col.objects.link(ob)
    ob.location=tuple(p["position_m"]); ob.empty_display_type="SPHERE"; ob.empty_display_size=24
    ob.hide_render=True
    ob["GameID"]=p["id"]; ob["AssetType"]="world_poi_anchor"; ob["Evidence"]=p.get("evidence","C_game_reconstruction")
    ob["Confidence"]="low"; ob["WorldMapName"]=p["name"]; ob["ExportToGLB"]="metadata manifest only; empty excluded from master mesh GLB"

# Replace the solid world with a controlled amber-horizon / blue-hour gradient.
world=scene.world or bpy.data.worlds.new("V7_电影渐变天幕")
scene.world=world; world.use_nodes=True
nt=world.node_tree; nt.nodes.clear()
output=nt.nodes.new("ShaderNodeOutputWorld"); background=nt.nodes.new("ShaderNodeBackground")
texcoord=nt.nodes.new("ShaderNodeTexCoord"); separate=nt.nodes.new("ShaderNodeSeparateXYZ"); ramp=nt.nodes.new("ShaderNodeValToRGB")
texcoord.location=(-760,0); separate.location=(-540,0); ramp.location=(-300,0); background.location=(-40,0); output.location=(180,0)
nt.links.new(texcoord.outputs["Window"],separate.inputs["Vector"]); nt.links.new(separate.outputs["Y"],ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"],background.inputs["Color"]); nt.links.new(background.outputs["Background"],output.inputs["Surface"])
cr=ramp.color_ramp; cr.elements[0].position=0.0; cr.elements[0].color=(.23,.16,.13,1)
cr.elements[1].position=1.0; cr.elements[1].color=(.035,.075,.14,1)
e=cr.elements.new(.20); e.color=(.54,.29,.17,1)
e=cr.elements.new(.43); e.color=(.23,.23,.27,1)
cr.interpolation="EASE"; background.inputs["Strength"].default_value=.48

# Key/fill balance: warm directional sun, restrained cool fill, and readable shadow depth.
for ob in bpy.data.objects:
    if ob.type!="LIGHT": continue
    if ob.name=="V6_电影主光_低角暖阳":
        ob.data.energy=2.8; ob.data.angle=math.radians(8); ob.data.color=(1.0,.70,.46)
    elif "太极宫_暖色轮廓" in ob.name: ob.data.energy=1_050_000
    elif "太极宫_冷色环境" in ob.name: ob.data.energy=460_000
    elif "大明宫_夕照" in ob.name: ob.data.energy=1_350_000
    elif "大明宫_水面冷色" in ob.name: ob.data.energy=520_000

# Camera helper: 3/4 axis hero lenses and an oblique world establishing camera.
def aim(obj,target): obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
def make_camera(name,loc,target,lens,focus=None,fstop=12.0):
    data=bpy.data.cameras.new(name+"_data"); data.lens=lens; data.clip_start=.1; data.clip_end=30000
    data.dof.use_dof=bool(focus)
    if focus:
        data.dof.aperture_fstop=fstop
        empty=bpy.data.objects.new(name+"_focus",None); rig_col.objects.link(empty); empty.location=focus; empty.hide_render=True
        data.dof.focus_object=empty
    obj=bpy.data.objects.new(name,data); rig_col.objects.link(obj); obj.location=loc; aim(obj,target)
    obj["V7_CinematicCamera"]="Composition is an artistic view, not spatial evidence."
    return obj
cam_city=make_camera("V7_Camera_长安城全景_斜俯",(9800,-14200,12500),(0,350,0),62,None)
cam_taiji=bpy.data.objects.get("V6_Camera_Taiji_承天门望太极殿")
cam_taiji.location=(-140,2930,38); aim(cam_taiji,(0,3230,42)); cam_taiji.data.lens=42; cam_taiji.data.dof.aperture_fstop=12
if cam_taiji.data.dof.focus_object: cam_taiji.data.dof.focus_object.location=(0,3230,45)
cam_daming=bpy.data.objects.get("V6_Camera_Daming_含元殿大朝会")
cam_daming.location=(2630,4530,29); aim(cam_daming,(3200,4820,41)); cam_daming.data.lens=60; cam_daming.data.dof.aperture_fstop=12
if cam_daming.data.dof.focus_object: cam_daming.data.dof.focus_object.location=(3200,4835,44)
cam_taiye=make_camera("V7_Camera_大明宫太液池总览",(4600,4500,1100),(3240,5700,18),48,None)

# Render look-dev and final still quality.
scene.render.engine="BLENDER_EEVEE"
try: scene.eevee.taa_render_samples=64
except Exception: pass
scene.eevee.use_shadows=True
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"; scene.render.image_settings.color_mode="RGB"; scene.render.image_settings.color_depth="16"
scene.view_settings.view_transform="AgX"
try: scene.view_settings.look="AgX - High Contrast"
except Exception: scene.view_settings.look="AgX - Medium High Contrast"
scene.view_settings.exposure=.18; scene.view_settings.gamma=1.0
scene.render.film_transparent=False
scene["V7_RenderNote"]="Eevee, 64 TAA samples; 1.0 BU=1m. Warm/cool cinematic grade is an artistic layer, not historical evidence."
# Leave Blender open in a full-city camera view for live inspection.
scene.camera=cam_city
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_perspective="CAMERA"
            area.spaces.active.overlay.show_floor=False
            area.spaces.active.overlay.show_axis_x=False; area.spaces.active.overlay.show_axis_y=False
            try: area.spaces.active.shading.type="MATERIAL"
            except Exception: area.spaces.active.shading.type="SOLID"
bpy.ops.object.select_all(action="DESELECT")
scene.render.resolution_x=2200; scene.render.resolution_y=1375; scene.render.filepath=CITY_IMG
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("V7_BLEND_SAVED",OUT_BLEND,os.path.getsize(OUT_BLEND),"rafter_roofs",roof_mesh_count,"figure_count",len(figure_positions),flush=True)

# Three stills showcase the whole playable map and both separately placed palace precincts.
scene.camera=cam_city; scene.render.resolution_x=2200; scene.render.resolution_y=1375; scene.render.filepath=CITY_IMG
print("V7_RENDER_CITY",CITY_IMG,flush=True); bpy.ops.render.render(write_still=True)
scene.camera=cam_taiji; scene.render.resolution_x=2560; scene.render.resolution_y=1440; scene.render.filepath=TAIJI_IMG
print("V7_RENDER_TAIJI",TAIJI_IMG,flush=True); bpy.ops.render.render(write_still=True)
scene.camera=cam_daming; scene.render.resolution_x=2560; scene.render.resolution_y=1440; scene.render.filepath=DAMING_IMG
print("V7_RENDER_DAMING",DAMING_IMG,flush=True); bpy.ops.render.render(write_still=True)
scene.camera=cam_city; scene.render.filepath=CITY_IMG

# Export the combined runtime mesh GLB; the navigation/POI manifest remains a separate game-engine handoff.
for obj in bpy.context.selected_objects: obj.select_set(False)
mesh_objects=[]
for obj in scene.objects:
    if obj.type!="MESH" or obj.hide_render or obj.name.startswith("比例尺_"):
        continue
    if any("00_V5_旧宫殿低模代理" in c.name for c in obj.users_collection):
        continue
    obj.select_set(True); mesh_objects.append(obj)
if not mesh_objects: raise RuntimeError("No V7 export meshes found")
bpy.context.view_layer.objects.active=mesh_objects[0]
print("V7_GLB_EXPORT_MESH_COUNT",len(mesh_objects),flush=True)
bpy.ops.export_scene.gltf(filepath=TMP_GLB,export_format="GLB",use_selection=True,export_cameras=False,export_lights=False,export_extras=True,
    export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,export_draco_position_quantization=16,
    export_draco_normal_quantization=10,export_draco_texcoord_quantization=12,export_draco_color_quantization=8,export_draco_generic_quantization=12)
if not os.path.exists(TMP_GLB) or os.path.getsize(TMP_GLB)<1024*1024: raise RuntimeError("V7 GLB missing or too small")
os.replace(TMP_GLB,OUT_GLB)
print("V7_GLB_SAVED",OUT_GLB,os.path.getsize(OUT_GLB),flush=True)

# Refresh handoff manifest with precise project outputs, while retaining tile/nav metadata.
if os.path.exists(GAME_MANIFEST):
    with open(GAME_MANIFEST,encoding="utf-8") as f: game_manifest=json.load(f)
else: game_manifest={"project":"唐长安自由探索地图 V7 游戏交付元数据","pois":[],"routes":[],"tiles":[]}
game_manifest["project"]="唐长安自由探索地图 V7｜开放世界细化与电影渲染"
game_manifest["project_files"]={"blend":OUT_BLEND,"combined_glb":OUT_GLB,"cinematic_city":CITY_IMG,"cinematic_taiji":TAIJI_IMG,"cinematic_daming":DAMING_IMG}
game_manifest["content_additions"]={"curved_eave_roof_meshes":roof_mesh_count,"rafter_detail_batches":len(halls),"stone_balustrade_batches":len(rail_halls),"ceremonial_banner_meshes":4,"static_scale_figure_count":len(figure_positions),"house_roof_material_variants":len(mesh_variation)}
game_manifest["playability_limit"]="The GLB is a detailed static world, not an executable game. Use the 12 tile bounds/POIs to build streaming, collision, NPC animation and engine NavMesh in Unity/Unreal. Static scale figures are placeholders."
with open(GAME_MANIFEST,"w",encoding="utf-8") as f: json.dump(game_manifest,f,ensure_ascii=False,indent=2)

readme=f'''# 唐长安 V7｜开放世界细化与电影渲染

## 可回退版本
- V7 从 V6 另存构建；V6 从 V5 水系版增量构建。**V5 与 V6 文件均未覆盖**。
- 基线保留约 9.6 × 8.5 km 外郭城、108 坊、既有坊宅/市肆/渠系，以及太极宫在北部宫城内、大明宫独立位于东北外侧并共用北郭南界的关系。

## 本版升级
- 太极宫、大明宫主要殿宇增加成批檐椽细节、微翘檐口与台基栏板；保留双宫可切换集合、殿名锚点和证据标签。
- 坊宅共享细节网格按原 3 个造型变体配用灰陶/暖陶材质变体，不为 1.9 万栋房屋逐栋复制高模。
- 增加低数量、可替换的仪仗旗幡和静态人物比例参照；人物仅是无碰撞/无动画占位，不能当作成品 NPC。
- 新增可搜索 POI 锚点、4 条示意探索路线、12 个建议流式分区索引，支持后续接入 Unity/Unreal。
- 输出城市全景与双宫电影级静帧，便于审阅地图规模、空间关系及宫殿近景。

## 交付
- `{os.path.basename(OUT_BLEND)}`：可编辑 Blender 主工程，打开即为全城斜俯视镜头。
- `{os.path.basename(OUT_GLB)}`：Draco 压缩 GLB 全城静态网格，适用于引擎导入/地图浏览。
- `{os.path.basename(CITY_IMG)}`、`{os.path.basename(TAIJI_IMG)}`、`{os.path.basename(DAMING_IMG)}`：渲染原帧（后续另做标题/色彩精修版）。
- `game_world_manifest_v7.json`：108 坊、26 个 POI、探索路线、分区 bounds、游戏引擎落地边界。
- `build_free_explore_v7_cinematic.py`、`build_exploration_manifest_v7.py`：可重复构建脚本。

## 证据与限制
公开资料支持历史名称、功能、若干城界/遗址与大体空间序列；具体坐标、细分开间、屋顶、颜色、旗幡、人物、游览路线及园林景观是低置信度游戏复原。不要把本工程解读为考古精测复原。

目前仍是静态 3D 世界与导览数据：**碰撞、NavMesh、玩家出生/传送、NPC 绑定动画、LOD/遮挡剔除与运行时分区加载需要在目标游戏引擎完成**。V7 已提供适配该流程的 POI、路线和分区数据，未谎称已烘焙成可运行游戏。
'''
with open(README,"w",encoding="utf-8") as f: f.write(readme)
print("V7_DONE",OUT_BLEND,OUT_GLB,GAME_MANIFEST,README,flush=True)
