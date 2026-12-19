#!/usr/bin/env python3
# Incremental V9 build: keep V8 immutable; add dense walkable hero nodes and cinematic renders.
import bpy, math, os, json, random, time, zipfile, gc
from mathutils import Vector

ROOT = "/workspace/changan_fullscale"
SRC = os.path.join(ROOT, "tang_changan_free_explore_v8_cinematic.blend")
OUT = os.path.join(ROOT, "tang_changan_free_explore_v9_explorable_cinematic.blend")
GLB = os.path.join(ROOT, "tang_changan_free_explore_v9_full_world.glb")
TMP_GLB = os.path.join(ROOT, "tang_changan_free_explore_v9_full_world.tmp.glb")
MANIFEST_IN = os.path.join(ROOT, "game_world_manifest_v8.json")
MANIFEST_OUT = os.path.join(ROOT, "game_world_manifest_v9.json")
TILES_DIR = os.path.join(ROOT, "tiles_v9")
TILES_ZIP = os.path.join(ROOT, "tang_changan_v9_world_tiles.zip")
README = os.path.join(ROOT, "README_长安V9超大可探索电影级地图.md")
print("V9_START", SRC, flush=True)
bpy.ops.wm.open_mainfile(filepath=SRC)
scene = bpy.context.scene
scene["Version"] = "v9_explorable_cinematic_high_detail"
scene["V9_Baseline"] = "Incremental from V8; V5-V8 remain immutable. Retains ~9.6 x 8.5 km city, 108 wards, water network, Taiji inside palace-city, Daming northeast outside wall."
scene["V9_EvidencePolicy"] = "Historic names, broad spatial relationships, documented sequences and known archaeological anchors are distinguished from all precise geometry, dimensions, materials, garden details, crowd dressing, camera and lighting treated as low-confidence game reconstruction."
scene["V9_PlayabilityNote"] = "Static Blender/GLB world with 12 spatial exports and route/POI handoff. A standalone game executable, engine collision cooking and baked NavMesh are not included."

# ---------- Collections ----------
def collection(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
    p = parent or scene.collection
    if c.name not in [q.name for q in p.children]: p.children.link(c)
    return c

ROOTCOL = collection("V9_全城可探索与电影级深化_增量")
PALACE = collection("V9A_双宫高细节屋面木构庭院_C游戏重建", ROOTCOL)
MARKET = collection("V9B_东西市烟火与可通行集市_C游戏重建", ROOTCOL)
TEMPLE = collection("V9C_大慈恩寺与大雁塔地标_C游戏重建", ROOTCOL)
QUJIANG = collection("V9D_曲江池岸线桥亭林木_C游戏重建", ROOTCOL)
COURTYARD = collection("V9E_坊内院落生活细节_C游戏重建", ROOTCOL)
CIN = collection("V9F_电影机位灯光雾效_不参与地理证据", ROOTCOL)
GUIDES = collection("V9G_游戏导出与路线辅助_仅元数据", ROOTCOL)

EVIDENCE = "C_low_confidence_game_reconstruction"
EVIDENCE_NOTE = "Specific geometry, dimensions, colors, props and placement are artistic game reconstruction, not archaeological survey or a claim of exact Tang-period form."

# ---------- Materials ----------
def make_mat(name, color, rough=0.72, metal=0.0, noise_scale=None, bump_strength=0.08, bump_distance=0.035, emission=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    rgba = (*color, 1.0)
    m.diffuse_color = rgba
    m.use_nodes = True
    nt = m.node_tree
    bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bs is None: bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = rgba
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    if emission:
        bs.inputs["Emission Color"].default_value = (*emission, 1.0)
        bs.inputs["Emission Strength"].default_value = 0.4
    if noise_scale and not any(n.name == "V9_MicroNoise" for n in nt.nodes):
        tex = nt.nodes.new("ShaderNodeTexNoise"); tex.name = "V9_MicroNoise"
        tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 3.0
        tex.inputs["Roughness"].default_value = 0.68
        bump = nt.nodes.new("ShaderNodeBump"); bump.name = "V9_SubtleBump"
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = bump_distance
        nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bs.inputs["Normal"])
    m["Evidence"] = EVIDENCE
    m["EvidenceNote"] = EVIDENCE_NOTE
    return m

M = {
    "wood": make_mat("V9_深栗木_近景细节", (.19,.055,.032), .56, 0, 24, .11,.025),
    "wood2": make_mat("V9_朱褐漆木_近景细节", (.38,.105,.052), .48, .03, 20,.08,.02),
    "woodlight": make_mat("V9_梁枋暖褐彩饰_重建", (.51,.25,.095), .52, .02, 18,.08,.02),
    "darkwood": make_mat("V9_门窗阴影木", (.075,.045,.03), .74),
    "stone": make_mat("V9_砂岩细纹台基", (.48,.43,.35), .88, 0, 6,.11,.055),
    "stone2": make_mat("V9_石刻压边暖灰", (.62,.56,.45), .80, 0, 12,.08,.03),
    "stone_dark": make_mat("V9_踏痕旧石板", (.30,.34,.34), .92,0,7,.12,.045),
    "plaster": make_mat("V9_土墙与灰泥", (.53,.46,.36), .95,0,18,.16,.08),
    "brick": make_mat("V9_旧砖赭灰", (.36,.205,.13), .9,0,14,.13,.06),
    "roof": make_mat("V9_青灰陶瓦_主殿", (.12,.17,.18), .49,.05,34,.11,.02),
    "roof2": make_mat("V9_青灰瓦脊_明暗变体", (.17,.205,.21), .57,.03,45,.10,.02),
    "roof3": make_mat("V9_暖灰陶瓦_从属殿宇", (.255,.225,.18), .62,.02,38,.1,.025),
    "gold": make_mat("V9_暗金小型脊饰", (.48,.30,.12), .32,.48),
    "bronze": make_mat("V9_旧铜门钉与铰叶", (.36,.22,.095), .34,.55),
    "cloth_red": make_mat("V9_市集布幔朱赭", (.52,.15,.085), .91),
    "cloth_ochre": make_mat("V9_市集布幔麻黄", (.63,.49,.28), .93),
    "cloth_blue": make_mat("V9_市集布幔靛青", (.12,.23,.28), .91),
    "cloth_green": make_mat("V9_市集布幔松青", (.15,.29,.23), .93),
    "paper": make_mat("V9_灯笼暖纸", (.74,.43,.16), .77,0,None,.0,.0,(.38,.12,.025)),
    "ceramic": make_mat("V9_陶罐釉色暖褐", (.36,.18,.095), .35,.06,52,.12,.012),
    "ceramic2": make_mat("V9_青釉陶罐", (.10,.30,.30), .31,.10,42,.10,.015),
    "produce1": make_mat("V9_货物果蔬赭红", (.52,.14,.07), .79),
    "produce2": make_mat("V9_货物果蔬葱绿", (.26,.40,.15), .82),
    "produce3": make_mat("V9_货物谷物金黄", (.68,.47,.16), .84),
    "skin": make_mat("V9_人物肤色占位", (.48,.31,.22), .87),
    "robe_red": make_mat("V9_人物衣料朱赭", (.34,.085,.048), .91),
    "robe_blue": make_mat("V9_人物衣料青灰", (.10,.21,.23), .92),
    "robe_ochre": make_mat("V9_人物衣料赭黄", (.49,.34,.15), .93),
    "robe_green": make_mat("V9_人物衣料松绿", (.14,.27,.19), .93),
    "foliage": make_mat("V9_树冠常绿深部", (.075,.17,.105), .95),
    "foliage2": make_mat("V9_树冠受光青绿", (.22,.34,.17), .93),
    "foliage3": make_mat("V9_树冠暖光变化", (.39,.41,.20), .94),
    "trunk": make_mat("V9_树干纹理", (.23,.14,.075), .95,0,22,.11,.05),
    "water": make_mat("V9_湖渠深青水面电影材质", (.025,.15,.18), .16,.18,7,.06,.012),
    "waterlite": make_mat("V9_水纹微光", (.16,.32,.34), .24,.16),
    "reed": make_mat("V9_芦苇与湿地草", (.31,.37,.14), .9),
}

# ---------- Batch mesh primitives (world-space coordinates) ----------
def mesh_obj(name, verts, faces, materials, coll, gid, face_mats=None, note=EVIDENCE_NOTE, extra=None):
    if not faces: return None
    me = bpy.data.meshes.new(name + "_mesh")
    me.from_pydata(verts, [], faces)
    for mat in materials: me.materials.append(mat)
    me.update()
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    ob["GameID"] = gid; ob["AssetType"] = "batched_static_game_detail"
    ob["Evidence"] = EVIDENCE; ob["Confidence"] = "low"
    ob["EvidenceNote"] = note; ob["Collision"] = "none_visual_only"
    ob["Version"] = "V9"
    if extra:
        for k,v in extra.items(): ob[k] = v
    if face_mats:
        for poly, idx in zip(me.polygons, face_mats): poly.material_index = max(0,min(len(materials)-1,int(idx)))
    return ob

def box_geo(v,f,center,dims,mi=0):
    x,y,z=center; sx,sy,sz=dims; k=len(v)
    v.extend([(x-sx/2,y-sy/2,z-sz/2),(x+sx/2,y-sy/2,z-sz/2),(x+sx/2,y+sy/2,z-sz/2),(x-sx/2,y+sy/2,z-sz/2),
              (x-sx/2,y-sy/2,z+sz/2),(x+sx/2,y-sy/2,z+sz/2),(x+sx/2,y+sy/2,z+sz/2),(x-sx/2,y+sy/2,z+sz/2)])
    f.extend([(k,k+3,k+2,k+1),(k+4,k+5,k+6,k+7),(k,k+1,k+5,k+4),(k+1,k+2,k+6,k+5),(k+2,k+3,k+7,k+6),(k+3,k,k+4,k+7)])
    return [mi]*6

def box_add(v,f,mats,center,dims,mi=0): mats.extend(box_geo(v,f,center,dims,mi))

def cylinder_geo(v,f,center,radius,depth,sides=12,mi=0,axis="Z"):
    x,y,z=center; k=len(v)
    if axis=="Z":
        for zz in (z-depth/2,z+depth/2):
            for i in range(sides):
                a=2*math.pi*i/sides; v.append((x+radius*math.cos(a),y+radius*math.sin(a),zz))
    elif axis=="X":
        for xx in (x-depth/2,x+depth/2):
            for i in range(sides):
                a=2*math.pi*i/sides; v.append((xx,y+radius*math.cos(a),z+radius*math.sin(a)))
    else:
        for yy in (y-depth/2,y+depth/2):
            for i in range(sides):
                a=2*math.pi*i/sides; v.append((x+radius*math.cos(a),yy,z+radius*math.sin(a)))
    f.append(tuple(k+i for i in reversed(range(sides))))
    f.append(tuple(k+sides+i for i in range(sides)))
    for i in range(sides): j=(i+1)%sides; f.append((k+i,k+j,k+sides+j,k+sides+i))
    return [mi]*(sides+2)

def cylinder_add(v,f,mats,center,radius,depth,sides=12,mi=0,axis="Z"):
    mats.extend(cylinder_geo(v,f,center,radius,depth,sides,mi,axis))

def beam_geo(v,f,a,b,radius,sides=8,mi=0):
    a,b=Vector(a),Vector(b); axis=(b-a).normalized()
    ref=Vector((0,0,1)) if abs(axis.z)<.9 else Vector((1,0,0))
    u=axis.cross(ref).normalized()*radius; w=axis.cross(u).normalized()*radius; k=len(v)
    for p in (a,b):
        for j in range(sides): q=p+u*math.cos(2*math.pi*j/sides)+w*math.sin(2*math.pi*j/sides); v.append(tuple(q))
    f.append(tuple(k+j for j in reversed(range(sides)))); f.append(tuple(k+sides+j for j in range(sides)))
    for j in range(sides): f.append((k+j,k+(j+1)%sides,k+sides+(j+1)%sides,k+sides+j))
    return [mi]*(sides+2)

def beam_add(v,f,mats,a,b,radius,sides=8,mi=0): mats.extend(beam_geo(v,f,a,b,radius,sides,mi))

def sphere_geo(v,f,center,radii,segments=8,rings=5,mi=0):
    x,y,z=center; rx,ry,rz=radii; k=len(v)
    v.append((x,y,z-rz))
    for r in range(1,rings):
        phi=-math.pi/2+math.pi*r/rings
        for i in range(segments):
            a=2*math.pi*i/segments
            v.append((x+rx*math.cos(phi)*math.cos(a),y+ry*math.cos(phi)*math.sin(a),z+rz*math.sin(phi)))
    top=len(v); v.append((x,y,z+rz))
    for i in range(segments): f.append((k,k+1+(i+1)%segments,k+1+i))
    for r in range(rings-2):
        row=k+1+r*segments; nxt=row+segments
        for i in range(segments): j=(i+1)%segments; f.append((row+i,row+j,nxt+j,nxt+i))
    row=k+1+(rings-2)*segments
    for i in range(segments): f.append((row+i,row+(i+1)%segments,top))
    return [mi]*((segments)+(rings-2)*segments+(segments))

def sphere_add(v,f,mats,center,radii,segments=8,rings=5,mi=0): mats.extend(sphere_geo(v,f,center,radii,segments,rings,mi))

def transform_xy(cx,cy,x,y,yaw):
    co,si=math.cos(yaw),math.sin(yaw)
    return (cx+co*x-si*y, cy+si*x+co*y)

def lathe_geo(v,f,center,profile,sides=12,mi=0):
    x,y,z=center; k=len(v)
    for zz,rr in profile:
        for i in range(sides):
            a=2*math.pi*i/sides; v.append((x+rr*math.cos(a),y+rr*math.sin(a),z+zz))
    f.append(tuple(k+i for i in reversed(range(sides))))
    for r in range(len(profile)-1):
        a0=k+r*sides; a1=a0+sides
        for i in range(sides): j=(i+1)%sides; f.append((a0+i,a0+j,a1+j,a1+i))
    f.append(tuple(k+(len(profile)-1)*sides+i for i in range(sides)))
    return [mi]*(sides+(len(profile)-1)*sides+sides)

def lathe_add(v,f,mats,center,profile,sides=12,mi=0): mats.extend(lathe_geo(v,f,center,profile,sides,mi))

# ---------- High-detail Tang-inspired game roof ----------
def roof_height(x,y,cx,cy,w,d,eave,rise):
    dx=min(1.0,abs(x-cx)/(w*.5)); dy=min(1.0,abs(y-cy)/(d*.5))
    hip=max(0.0,min(1.0,(dx-.62)/.38))
    lift=1.2*(dx**5)*(dy**4)
    return eave+.48+rise*max(0.0,(1.0-dy)*(1.0-hip))+lift

def add_detailed_roof(name,cx,cy,w,d,eave,rise,coll,game_id,material_variant=0):
    # Rolled roof plane: one dense quad skin, barrel-tile ribs, eave fascia, hip seams and ridge ornaments.
    pv=[]; pf=[]; pm=[]
    nx=max(24,min(48,int(w/4.3))); ny=22
    for j in range(ny+1):
        yy=cy-d*.5+d*j/ny
        for i in range(nx+1):
            xx=cx-w*.5+w*i/nx
            pv.append((xx,yy,roof_height(xx,yy,cx,cy,w,d,eave,rise)))
    for j in range(ny):
        for i in range(nx):
            k=j*(nx+1)+i; pf.append((k,k+1,k+nx+2,k+nx+1)); pm.append(0)
    mesh_obj("V9_"+name+"_举折曲面瓦基层",pv,pf,[M["roof"] if material_variant==0 else M["roof3"]],coll,game_id+"_ROOF_SKIN",pm,
             "Roof curvature, tile course and dimensions are a low-confidence game reconstruction.")
    tv=[]; tf=[]; tm=[]
    rows=max(18,min(58,int(w/4.6))); steps=18; arcs=5; rad=max(.10,min(.19,w/1000))
    for ri in range(rows):
        xx=cx-w*.46+w*.92*(ri+.5)/rows
        for side in (-1,1):
            start=len(tv)
            for j in range(steps+1):
                yy=cy+side*d*.475*j/steps
                zz=roof_height(xx,yy,cx,cy,w,d,eave,rise)+.11
                eps=.16
                dzdx=(roof_height(xx+eps,yy,cx,cy,w,d,eave,rise)-roof_height(xx-eps,yy,cx,cy,w,d,eave,rise))/(2*eps)
                dzdy=(roof_height(xx,yy+eps,cx,cy,w,d,eave,rise)-roof_height(xx,yy-eps,cx,cy,w,d,eave,rise))/(2*eps)
                normal=Vector((-dzdx,-dzdy,1)).normalized()
                across=Vector((1,0,dzdx)).normalized()
                base=Vector((xx,yy,zz))
                for a in range(arcs+1):
                    theta=math.pi*a/arcs
                    p=base+rad*math.cos(theta)*across+rad*math.sin(theta)*normal
                    tv.append(tuple(p))
            rowmat=1 if (ri+material_variant*3)%8==0 else (2 if ri%13==0 else 0)
            for j in range(steps):
                for a in range(arcs):
                    q=start+j*(arcs+1)+a; tf.append((q,q+1,q+arcs+2,q+arcs+1)); tm.append(rowmat)
    mesh_obj("V9_"+name+"_成批筒瓦瓦垄与色差",tv,tf,[M["roof"],M["roof2"],M["roof3"]],coll,game_id+"_BARREL_TILES",tm,
             "Barrel-tile ribs, variation and spacing are visual game reconstruction.")
    rv=[]; rf=[]; rm=[]
    # main ridge plus 4 hip seams; all geometry is batched into one mesh
    ridge_half=w*.32
    beam_add(rv,rf,rm,(cx-ridge_half,cy,eave+rise+.72),(cx+ridge_half,cy,eave+rise+.72),max(.24,w*.0028),10,0)
    for sx in (-1,1):
        for sy in (-1,1):
            a=(cx+sx*ridge_half,cy,eave+rise+.72)
            b=(cx+sx*w*.5,cy+sy*d*.5,roof_height(cx+sx*w*.5,cy+sy*d*.5,cx,cy,w,d,eave,rise)+.45)
            beam_add(rv,rf,rm,a,b,max(.17,w*.0018),8,0)
    for sx in (-1,1):
        px=cx+sx*ridge_half
        cylinder_add(rv,rf,rm,(px,cy,eave+rise+1.25),max(.55,w*.006),1.25,12,1)
        # restrained wing-shaped finials, deliberately stylized and swappable
        beam_add(rv,rf,rm,(px,cy,eave+rise+1.1),(px+sx*2.8,cy,eave+rise+4.0),max(.12,w*.0015),8,1)
        sphere_add(rv,rf,rm,(px+sx*2.8,cy,eave+rise+4.0),(1.0,1.0,1.5),8,5,1)
    mesh_obj("V9_"+name+"_正脊垂脊与鸱尾意象合批",rv,rf,[M["roof2"],M["gold"]],coll,game_id+"_RIDGE_ORNAMENT",rm,
             "Ridge ornaments are stylized, replaceable low-confidence game reconstruction.")
    ev=[]; ef=[]; em=[]
    for sy in (-1,1):
        beam_add(ev,ef,em,(cx-w*.5,cy+sy*d*.5,eave+.48),(cx+w*.5,cy+sy*d*.5,eave+.48),max(.18,w*.0015),8,0)
    for sx in (-1,1):
        beam_add(ev,ef,em,(cx+sx*w*.5,cy-d*.5,eave+.48),(cx+sx*w*.5,cy+d*.5,eave+.48),max(.18,w*.0015),8,0)
    mesh_obj("V9_"+name+"_檐口压边与椽望",ev,ef,[M["wood"],M["woodlight"]],coll,game_id+"_EAVE_FASCIA",em,
             "Eave structure is a game-art interpretation rather than measured construction.")

# Which simplified V6/V7 roof pieces are reversible-hidden and replaced by the detailed roof system.
HALLS = [
    ("TJ_CHENGTIAN_GATE","承天门",0,2620,144,52,2.2,5.5,10.0,2,"承天门_门阙复原"),
    ("TJ_TAIJI_HALL","太极殿",0,3230,215,135,2.4,9.0,13.5,2,"太极殿_中朝大殿复原"),
    ("TJ_LIANGYI_HALL","两仪殿",0,3650,195,126,2.35,8.0,12.0,2,"两仪殿_内朝大殿复原"),
    ("DM_DANFENG_GATE","丹凤门",3200,4258,154,46,2.25,7.0,12.0,2,"丹凤门_共享南墙门楼复原"),
    ("DM_HANYUAN_HALL","含元殿",3200,4835,152,82,19.0,5.5,14.5,2,"含元殿_大朝正殿复原"),
    ("DM_XUANZHENG_HALL","宣政殿",3200,5420,140,82,2.45,8.0,12.0,2,"宣政殿_中朝正殿复原"),
    ("DM_ZICHEN_HALL","紫宸殿",3200,5890,125,78,2.45,7.0,11.0,2,"紫宸殿_内朝常朝复原"),
    ("DM_XIANGLUAN_PAVILION","翔鸾阁",3026,4830,42,48,19.0,4.2,12.0,2,"翔鸾阁_西侧楼阁意象复原"),
    ("DM_QIFENG_PAVILION","栖凤阁",3374,4830,42,48,19.0,4.2,12.0,2,"栖凤阁_东侧楼阁意象复原"),
    ("DM_ISLAND_PAVILION","太液池岛亭",3240,6250,34,27,3.9,1.0,5.8,1,"太液池_岛上亭榭复原"),
]
old_roof_count=0
for ob in bpy.data.objects:
    gid=str(ob.get("GameID","")); nm=ob.name
    for code,title,*rest in HALLS:
        tokens=[code, title]
        if (gid.startswith(code) and ("_ROOF" in gid or "_EAVE_FINIAL" in gid)) or (title in nm and any(s in nm for s in ["瓦面","瓦垄细节","正脊","鸱尾","脊端饰","檐角饰","椽条与檐下木构合批"])):
            if not ob.hide_render:
                ob.hide_render=True; ob["V9_ReplacedBy"]="V9 batched high-detail roof set; original retained for rollback"; old_roof_count+=1
print("V9_ARCHIVE_ROOF_PIECES",old_roof_count,flush=True)

# Palace roofs and structure detail batches.
for hall_i,(code,title,cx,cy,w,d,gz,podium,post_h,tiers,oldtag) in enumerate(HALLS):
    floor=gz+podium; beamz=floor+post_h+2.5; low_eave=beamz+1.8
    for tier in range(tiers):
        if tier==0:
            rw=w*1.13; rd=d*1.10; eave=low_eave; rise=max(5.0,d*.18)
        else:
            rw=w*.82; rd=d*.76; eave=low_eave+d*.19; rise=max(4.0,d*.16)
        add_detailed_roof(title+f"_重檐第{tier+1}层",cx,cy,rw,rd,eave,rise,PALACE,code+f"_V9_ROOF_{tier+1}",(hall_i+tier)%2)
    # Replace block-like brackets with a clear, batched stepped/cantilever profile.
    bv=[]; bf=[]; bm=[]
    bays=9 if w>170 else (7 if w>80 else 5)
    xs=[cx-w*.41+i*(w*.82/bays) for i in range(bays+1)]
    rows=[cy-d*.34,cy+d*.34]
    if d>95: rows.insert(1,cy)
    col_r=max(.7,min(1.5,w/(bays*23.0)))
    for yy in rows:
        for xx in xs:
            z0=floor+post_h+0.5
            s=max(.72,min(1.35,col_r))
            box_add(bv,bf,bm,(xx,yy,z0+0.4),(3.5*s,3.5*s,.9),0)
            # two orthogonal projecting steps, rising inward and out to the eave
            for layer in range(3):
                z=z0+1.0+layer*.58
                span=(3.5+layer*1.45)*s
                depth=(3.0+layer*1.10)*s
                box_add(bv,bf,bm,(xx,yy,z),(span,.62*s,.55*s),1 if layer==2 else 0)
                box_add(bv,bf,bm,(xx,yy,z+.18),(0.62*s,depth,.50*s),1 if layer==1 else 0)
                beam_add(bv,bf,bm,(xx,yy,z-.35*s),(xx,yy-(d*.12),z+.42*s),.16*s,6,0)
            # small end-blocks brighten the timber rhythm without a repeated-object explosion
            for dx in (-1,1):
                box_add(bv,bf,bm,(xx+dx*1.72*s,yy,z0+1.45*s),(.44*s,.72*s,.60*s),1)
    mesh_obj("V9_"+title+"_逐柱云头斗栱系统合批",bv,bf,[M["wood"],M["woodlight"]],PALACE,code+"_DOUGONG_BATCH",bm,
             "Bracket depth, tier count and profile are visual game reconstruction, not an archaeological prescription.")
    # Richer recessed front window grids and door hardware; keep central ceremonial access readable.
    fv=[]; ff=[]; fm=[]; front_y=cy-d*.34; wall_h=post_h*.53
    for j in range(bays):
        xx=(xs[j]+xs[j+1])*.5; bay_w=xs[j+1]-xs[j]
        if abs(xx-cx)<w*.14: continue
        if j%2==0 and bay_w<17: continue
        wy=front_y-1.32; wz=floor+wall_h*.57; ww=bay_w*.62; wh=wall_h*.46
        # dark recess, framed lattice, 7 slender bars and 3 cross rails
        box_add(fv,ff,fm,(xx,wy,wz),(ww,.20,wh),0)
        for sx in (-1,1): box_add(fv,ff,fm,(xx+sx*ww*.52,wy-.12,wz),(.52,.34,wh+.52),1)
        for sz in (-1,1): box_add(fv,ff,fm,(xx,wy-.12,wz+sz*wh*.54),(ww+.52,.34,.52),1)
        for i in range(7): box_add(fv,ff,fm,(xx-ww*.43+i*ww*.143,wy-.22,wz),(.22,.22,wh*.90),1)
        for i in (-1,0,1): box_add(fv,ff,fm,(xx,wy-.24,wz+i*wh*.28),(ww*.95,.22,.24),1)
        for sx in (-1,1):
            # sculpted copper latch/hinge studs, small enough to remain secondary
            for sz in (-1,1): sphere_add(fv,ff,fm,(xx+sx*ww*.46,wy-.30,wz+sz*wh*.43),(.18,.10,.18),8,4,2)
    door_w=max(7.0,w*.095); door_centers=[cx-w*.23,cx,cx+w*.23]
    if w<80: door_centers=[cx]
    for dx in door_centers:
        jambz=floor+wall_h*.34; jamb_y=front_y-1.82
        for sx in (-1,1):
            box_add(fv,ff,fm,(dx+sx*door_w*.55,jamb_y,jambz),(.72,1.0,wall_h*.74),1)
            for q in range(4): sphere_add(fv,ff,fm,(dx+sx*door_w*.34,jamb_y-.58,floor+wall_h*.18+q*wall_h*.135),(.24,.12,.24),8,4,2)
        box_add(fv,ff,fm,(dx,jamb_y,floor+wall_h*.73),(door_w*1.18,1.1,.85),1)
        # panel-in-panel relief, two leaves and diagonal brace profile
        for sx in (-1,1):
            leafx=dx+sx*door_w*.24
            box_add(fv,ff,fm,(leafx,front_y-1.69,floor+wall_h*.34),(door_w*.40,.16,wall_h*.58),3)
            box_add(fv,ff,fm,(leafx,front_y-1.79,floor+wall_h*.34),(door_w*.30,.12,wall_h*.44),0)
            for sz in (-1,1):
                box_add(fv,ff,fm,(leafx,front_y-1.88,floor+wall_h*.34+sz*wall_h*.22),(door_w*.27,.12,.40),1)
            for j in range(3): sphere_add(fv,ff,fm,(leafx+sx*door_w*.10,front_y-1.96,floor+wall_h*.18+j*wall_h*.16),(.20,.10,.20),8,4,2)
    mesh_obj("V9_"+title+"_隔扇门窗格心与铜件合批",fv,ff,[M["darkwood"],M["wood2"],M["bronze"],M["wood"]],PALACE,code+"_FACADE_LATTICE",fm,
             "Door, window and latch pattern are replaceable low-confidence game reconstruction.")
    # Per-tier stone paving tiles around primary axial courts, not the archaeological footprint.
    if title in ("太极殿","含元殿","宣政殿"):
        if title=="太极殿": center=(cx,cy-d*.5-52); size=(260,100); z=2.76
        elif title=="含元殿": center=(cx,4645); size=(380,110); z=2.72
        else: center=(cx,5260); size=(220,72); z=2.70
        rng=random.Random(9000+hall_i); pv=[]; pf=[]; pm=[]
        tw=7.5; td=6.0; nx=max(1,int(size[0]/tw)); ny=max(1,int(size[1]/td))
        for ix in range(nx):
            for iy in range(ny):
                px=center[0]-size[0]/2+(ix+.5)*size[0]/nx
                py=center[1]-size[1]/2+(iy+.5)*size[1]/ny
                jx=rng.uniform(-.20,.20); jy=rng.uniform(-.18,.18)
                mi=1 if rng.random()<.08 else 0
                box_add(pv,pf,pm,(px+jx,py+jy,z),(size[0]/nx-.12,size[1]/ny-.12,.045),mi)
        mesh_obj("V9_"+title+"_御道石板与磨蚀边",pv,pf,[M["stone_dark"],M["stone2"]],PALACE,code+"_COURT_PAVING",pm,
                 "Paving layout and wear are cinematic game dressing, not site survey.")

# ---------- World-wide tree and prop batching ----------
def make_tree_batch(name, positions, coll, gid, seed=1):
    rng=random.Random(seed); tv=[]; tf=[]; tm=[]; fv=[]; ff=[]; fm=[]
    for x,y,z,s,kind in positions:
        h=s*rng.uniform(.78,1.1)
        cylinder_add(tv,tf,tm,(x,y,z+h*.38),s*.075,h*.76,10,0)
        if kind=="cypress":
            # Tall tiered evergreen; four soft, irregular volumes rather than a single cone.
            for i in range(4):
                zz=z+h*(.46+i*.17); rr=s*(.43-i*.065)
                sphere_add(fv,ff,fm,(x+rng.uniform(-.08,.08)*s,y+rng.uniform(-.08,.08)*s,zz),(rr,rr*.88,s*.32),8,5,i%3)
        elif kind=="willow":
            sphere_add(fv,ff,fm,(x,y,z+h*.83),(s*.70,s*.64,s*.48),10,6,1)
            for a in range(5):
                ang=2*math.pi*a/5; dx=math.cos(ang)*s*.48; dy=math.sin(ang)*s*.42
                beam_add(tv,tf,tm,(x,y,z+h*.68),(x+dx,y+dy,z+h*.36),s*.035,6,0)
                sphere_add(fv,ff,fm,(x+dx,y+dy,z+h*.45),(s*.23,s*.22,s*.34),8,5,(a+1)%3)
        else:
            # Broad canopy cluster, suitable for shade trees in courts and along the pond.
            for i in range(7):
                ang=2*math.pi*i/7; rr=s*rng.uniform(.18,.42)
                sphere_add(fv,ff,fm,(x+math.cos(ang)*rr,y+math.sin(ang)*rr,z+h*rng.uniform(.72,1.06)),(s*rng.uniform(.28,.43),s*rng.uniform(.26,.39),s*rng.uniform(.24,.36)),8,5,rng.randrange(3))
            sphere_add(fv,ff,fm,(x,y,z+h*.82),(s*.43,s*.4,s*.38),9,5,1)
    mesh_obj("V9_"+name+"_树干分组",tv,tf,[M["trunk"]],coll,gid+"_TRUNKS",tm)
    mesh_obj("V9_"+name+"_树冠簇团分组",fv,ff,[M["foliage"],M["foliage2"],M["foliage3"]],coll,gid+"_CANOPIES",fm,
             "Species silhouette and placement are game-environment interpretation.")

def add_lantern_batch(name, points, coll, gid):
    v=[]; f=[]; mi=[]
    for x,y,z,h,scale in points:
        cylinder_add(v,f,mi,(x,y,z+h*.22),.13*scale,h*.44,8,0)
        box_add(v,f,mi,(x,y,z+h*.58),(.52*scale,.52*scale,.70*scale),1)
        for zz in (z+h*.24,z+h*.92): cylinder_add(v,f,mi,(x,y,zz),.42*scale,.16*scale,8,2)
        for a in range(4):
            ang=math.pi*a/2
            beam_add(v,f,mi,(x,y,z+h*.58),(x+.34*scale*math.cos(ang),y+.34*scale*math.sin(ang),z+h*.92),.045*scale,6,2)
        # cap with a discreet finial
        cylinder_add(v,f,mi,(x,y,z+h*1.02),.13*scale,.22*scale,8,0)
    return mesh_obj("V9_"+name+"_成组",v,f,[M["wood"],M["paper"],M["bronze"]],coll,gid,mi)

# ---------- Dense, walkable market street vignettes ----------
def build_market(city_name,cx,cy,seed):
    rng=random.Random(seed)
    cloths=[M["cloth_red"],M["cloth_ochre"],M["cloth_blue"],M["cloth_green"]]
    clothv=[[],[],[],[]]; clothf=[[],[],[],[]]
    woodv=[]; woodf=[]; woodm=[]; goods_v=[[],[],[],[]]; goods_f=[[],[],[],[]]; goods_m=[[],[],[],[]]
    people_v=[]; people_f=[]; people_m=[]; people_ct=0
    # Street-facing lanes: maintain a continuous 6 m central walk lane, fill two side bands only.
    stalls=[]
    offsets=[-78,-58,-38,-18,18,38,58,78]
    for off in offsets:
        stalls.extend([(cx+off,cy-20,0),(cx+off,cy+20,math.pi)])
        stalls.extend([(cx-20,cy+off,math.pi/2),(cx+20,cy+off,-math.pi/2)])
    # Cut the central knot out entirely; keep a 12 m path into the cross-street.
    stalls=[(x,y,yaw) for x,y,yaw in stalls if math.hypot(x-cx,y-cy)>34]
    # A few satellite stalls extend the markets into their existing commercial lanes.
    for i in range(10):
        side=-1 if i%2==0 else 1
        stalls.append((cx+side*rng.uniform(135,240),cy+rng.choice([-1,1])*rng.uniform(105,175),rng.choice([0,math.pi/2])))
    stalls=stalls[:42]
    for si,(sx,sy,yaw) in enumerate(stalls):
        ci=rng.randrange(len(cloths))
        # canopy mesh panels have a shallow sag and alternating woven bands
        cols=4; rows=3; width=5.2; depth=3.6; z0=2.55
        start=len(clothv[ci])
        for j in range(rows+1):
            yy=-depth/2+depth*j/rows
            for i in range(cols+1):
                xx=-width/2+width*i/cols
                zz=z0-.15*(1-(2*xx/width)**2)-.08*(1-(2*yy/depth)**2)
                wx,wy=transform_xy(sx,sy,xx,yy,yaw); clothv[ci].append((wx,wy,2.15+zz))
        for j in range(rows):
            for i in range(cols):
                k=start+j*(cols+1)+i; clothf[ci].append((k,k+1,k+cols+2,k+cols+1))
        # poles, leg braces, table and shelf
        for lx in (-2.25,2.25):
            for ly in (-1.45,1.45):
                x,y=transform_xy(sx,sy,lx,ly,yaw)
                cylinder_add(woodv,woodf,woodm,(x,y,2.15+1.35),.085,2.7,8,0)
        for zz in (0.72,1.02):
            x,y=transform_xy(sx,sy,0,0,yaw); box_add(woodv,woodf,woodm,(x,y,2.15+zz),(4.2,1.8,.13),1)
        for lx in (-1.85,1.85):
            for ly in (-.72,.72):
                x,y=transform_xy(sx,sy,lx,ly,yaw); box_add(woodv,woodf,woodm,(x,y,2.15+.43),(.14,.14,.86),0)
        # hanging valance, two rails and short scalloped cloth tabs
        for lx in (-2.3,2.3):
            x,y=transform_xy(sx,sy,lx,-1.68,yaw); beam_add(woodv,woodf,woodm,(x,y,4.65),(transform_xy(sx,sy,lx,1.68,yaw)[0],transform_xy(sx,sy,lx,1.68,yaw)[1],4.65),.075,6,0)
        # produce baskets, low-gloss jars and patterned textiles, all in material batches
        goods=[(sx-1.05,sy,1),(sx-.25,sy-.35,0),(sx+.75,sy+.25,2)]
        for gi,(gx,gy,variant) in enumerate(goods):
            px,py=transform_xy(sx,sy,gx-sx,gy-sy,yaw)
            if variant==1:
                lathe_add(goods_v[1],goods_f[1],goods_m[1],(px,py,2.92),[(0,.32),(.25,.52),(.75,.58),(1.05,.40),(1.2,.20),(1.30,.17)],10,0)
                cylinder_add(goods_v[1],goods_f[1],goods_m[1],(px,py,4.25),.20,.10,10,0)
            else:
                for p in range(5):
                    xx=px+rng.uniform(-.42,.42); yy=py+rng.uniform(-.30,.30); zz=3.15+rng.uniform(0,.35)
                    sphere_add(goods_v[variant],goods_f[variant],goods_m[variant],(xx,yy,zz),(.24,.18,.2),7,4,0)
        # vendor behind counter + two customers alongside; leave open lane in front.
        for pi in range(3):
            px,py=transform_xy(sx,sy,rng.uniform(-1.4,1.4),rng.uniform(1.85,2.65),yaw)
            robe=rng.randrange(4); z=2.15
            lathe_add(people_v,people_f,people_m,(px,py,z),[(0,.29),(.32,.35),(1.0,.27),(1.36,.19)],8,robe)
            sphere_add(people_v,people_f,people_m,(px,py,z+1.55),(.22,.21,.25),8,5,4)
            # cap/cloth hood silhouette
            cylinder_add(people_v,people_f,people_m,(px,py,z+1.81),.25,.12,8,robe)
            for sxarm in (-1,1):
                beam_add(people_v,people_f,people_m,(px+sxarm*.21,py,z+1.2),(px+sxarm*.36,py-.07,z+.92),.07,6,robe)
            people_ct+=1
    for ci in range(4):
        mesh_obj("V9_"+city_name+f"_布棚布幔_变体{ci+1}",clothv[ci],clothf[ci],[cloths[ci]],MARKET,f"MKT-{city_name}-AWNING-{ci}",None,
                 "Market stall cloth colors and form are replaceable game dressing.")
    mesh_obj("V9_"+city_name+"_摊桌棚架木构",woodv,woodf,[M["wood"],M["wood2"]],MARKET,f"MKT-{city_name}-STALLS-WOOD",woodm)
    mats=[M["ceramic"],M["ceramic2"],M["produce1"],M["produce2"]]
    for idx in range(4):
        mesh_obj("V9_"+city_name+f"_货物道具_批次{idx+1}",goods_v[idx],goods_f[idx],[mats[idx]],MARKET,f"MKT-{city_name}-GOODS-{idx}",goods_m[idx])
    mesh_obj("V9_"+city_name+"_静态商贩与行人比例参照",people_v,people_f,[M["robe_red"],M["robe_blue"],M["robe_ochre"],M["robe_green"],M["skin"]],MARKET,f"MKT-{city_name}-STATIC-PEOPLE",people_m,
             "All figures are static scale placeholders with no animation or collision; replace with rigged gameplay NPCs.",{"Count":people_ct,"AnimationStatus":"static placeholder"})
    # Wheel carts, ceramic trade jars, rope bundles and hand lanterns at lane edges.
    cv=[]; cf=[]; cm=[]; cart_pts=[]
    for i in range(10):
        sx=cx+rng.choice([-1,1])*rng.uniform(60,255); sy=cy+rng.choice([-1,1])*rng.uniform(75,190)
        yaw=rng.choice([0,math.pi/2]); cart_pts.append((sx,sy,yaw))
    for sx,sy,yaw in cart_pts:
        x,y=transform_xy(sx,sy,0,0,yaw)
        box_add(cv,cf,cm,(x,y,2.95),(2.6,1.8,.32),0)
        for side in (-1,1):
            px,py=transform_xy(sx,sy,side*1.62,0,yaw); beam_add(cv,cf,cm,(x,y,2.75),(px,py,2.55),.095,6,1)
        for sxw in (-1,1):
            wx,wy=transform_xy(sx,sy,sxw*1.0,0,yaw)
            cylinder_add(cv,cf,cm,(wx,wy,2.75),.62,.18,14,0,"X" if abs(math.cos(yaw))>.5 else "Y")
        for p in (-.45,.45):
            px,py=transform_xy(sx,sy,p,0,yaw); lathe_add(cv,cf,cm,(px,py,3.2),[(0,.25),(.25,.38),(.75,.35),(1.0,.18)],9,2)
    mesh_obj("V9_"+city_name+"_手推货车与车轮_批量",cv,cf,[M["wood"],M["wood2"],M["ceramic"]],MARKET,f"MKT-{city_name}-HANDCARTS",cm)
    # Rebuild open-market courtyard paving at human-readable scale, below the existing shop roofs.
    pv=[]; pf=[]; pm=[]; tile_rng=random.Random(seed+170)
    for ix in range(20):
        for iy in range(16):
            px=cx-60+ix*6.0+tile_rng.uniform(-.12,.12); py=cy-48+iy*6.0+tile_rng.uniform(-.12,.12)
            box_add(pv,pf,pm,(px,py,2.26),(5.82,5.82,.05),1 if tile_rng.random()<.06 else 0)
    mesh_obj("V9_"+city_name+"_十字巷石板路与磨边",pv,pf,[M["stone_dark"],M["stone2"]],MARKET,f"MKT-{city_name}-PAVING",pm)
    lamps=[]
    for off in range(-72,73,24):
        lamps.append((cx+off,cy-57,2.3,4.2,.8)); lamps.append((cx+off,cy+57,2.3,4.2,.8))
    add_lantern_batch(city_name+"_街巷灯架",lamps,MARKET,f"MKT-{city_name}-LANTERNS")
    # A compact crowd of trees at outer perimeter; the 6 m main pedestrian route remains open.
    trees=[]
    for i in range(26):
        x=cx+rng.choice([-1,1])*rng.uniform(240,600); y=cy+rng.uniform(-430,430)
        trees.append((x,y,2.2,rng.uniform(5.5,9.0),rng.choice(["broad","willow"])))
    make_tree_batch(city_name+"_市坊外缘行道树",trees,MARKET,f"MKT-{city_name}-TREES",seed+2)
    return {"stalls":len(stalls),"figures":people_ct,"carts":len(cart_pts),"trees":len(trees)}

MARKET_STATS={"西市":build_market("西市",-2400,-850,3101),"东市":build_market("东市",2400,-850,8102)}
print("V9_MARKETS",MARKET_STATS,flush=True)

# ---------- Pagoda and temple enclosure as a replaceable game reconstruction ----------
def build_pagoda():
    x0,y0=2000.0,-2266.67; floor=2.16
    v=[]; f=[]; mi=[]
    # stepped stone base and ornamental platform courses
    box_add(v,f,mi,(x0,y0,floor+1.15),(64,64,2.3),0)
    box_add(v,f,mi,(x0,y0,floor+2.55),(56,56,.55),1)
    box_add(v,f,mi,(x0,y0,floor+3.05),(50,50,.28),0)
    mesh_obj("V9_大雁塔_多层石台基与压沿",v,f,[M["stone"],M["stone2"]],TEMPLE,"POI_BIG_WILD_GOOSE_PAGODA_BASE",mi,
             "Platform dimensions and ornament are game reconstruction, not a measured archaeological plan.")
    floors=[(13.0,38.0),(10.0,34.0),(8.8,30.5),(7.7,27.0),(6.8,23.7),(6.0,20.7),(5.4,18.0)]
    z=floor+3.2; tower_h=0
    brick_v=[]; brick_f=[]; brick_m=[]; win_v=[]; win_f=[]; win_m=[]
    for idx,(h,w) in enumerate(floors,1):
        # Slightly tapering, square brick tower body; vertical corner pilasters and string courses.
        body_h=h*.72; body_w=w*.73
        box_add(brick_v,brick_f,brick_m,(x0,y0,z+body_h/2),(body_w,body_w,body_h),0)
        for sx in (-1,1):
            for sy in (-1,1):
                cylinder_add(brick_v,brick_f,brick_m,(x0+sx*(body_w/2-.65),y0+sy*(body_w/2-.65),z+body_h/2),.68,body_h+.12,10,1)
        # Courses / corbel belt at floor, and small arched-window recess panels on each elevation.
        for zz in (z+.45,z+body_h-.38):
            box_add(brick_v,brick_f,brick_m,(x0,y0,zz),(body_w+1.5,body_w+1.5,.42),1)
        win_w=max(1.8,body_w*.115); win_h=body_h*.34
        for side in range(4):
            for kpos in (-1,0,1):
                off=kpos*body_w*.25
                if side in (0,1): px=x0+off; py=y0+(-1 if side==0 else 1)*(body_w/2+.12); yaw=0
                else: px=x0+(-1 if side==2 else 1)*(body_w/2+.12); py=y0+off; yaw=math.pi/2
                box_add(win_v,win_f,win_m,(px,py,z+body_h*.54),(win_w,.22,win_h),0)
                for sgn in (-1,1):
                    if side in (0,1): box_add(win_v,win_f,win_m,(px+sgn*win_w*.55,py-.12,z+body_h*.54),(.34,.22,win_h+.34),1)
                    else: box_add(win_v,win_f,win_m,(px-.12,py+sgn*win_w*.55,z+body_h*.54),(.22,.34,win_h+.34),1)
                if side in (0,1):
                    for bx in range(3): box_add(win_v,win_f,win_m,(px-win_w*.35+bx*win_w*.35,py-.19,z+body_h*.54),(.14,.18,win_h*.84),1)
                else:
                    for bx in range(3): box_add(win_v,win_f,win_m,(px-.19,py-win_w*.35+bx*win_w*.35,z+body_h*.54),(.18,.14,win_h*.84),1)
        if idx==1:
            # Deep arched entrance and paired guardian-post silhouette.
            for sx in (-1,1): box_add(win_v,win_f,win_m,(x0+sx*4.4,y0-body_w/2-.2,z+body_h*.26),(1.0,.55,body_h*.52),1)
            box_add(win_v,win_f,win_m,(x0,y0-body_w/2-.22,z+body_h*.08),(7.0,.22,1.2),0)
        # Stylized eave platform on each storey; all courses are rebuildable low-confidence game art.
        eave=z+body_h; roof_w=w; roof_d=w; rise=max(2.8,h*.38)
        add_detailed_roof(f"大雁塔_第{idx}层檐顶",x0,y0,roof_w,roof_d,eave,rise,TEMPLE,"PAGODA_FLOOR_"+str(idx),idx%2)
        z=eave+rise*.72+0.8; tower_h=z-floor
    mesh_obj("V9_大雁塔_砖身角柱与层带",brick_v,brick_f,[M["brick"],M["stone2"]],TEMPLE,"POI_BIG_WILD_GOOSE_PAGODA_BRICK_BODY",brick_m,
             "Tower storey count, openings and ornament are an explicit artistic game variant; not an archaeological assertion.")
    mesh_obj("V9_大雁塔_层间窗龛与格心",win_v,win_f,[M["darkwood"],M["stone2"]],TEMPLE,"POI_BIG_WILD_GOOSE_PAGODA_WINDOWS",win_m)
    # Crown / finial: restrained bronze silhouette.
    fv=[]; ff=[]; fm=[]
    for h,r in [(0,.75),(1.0,.45),(2.4,.32),(4.0,.20),(6.0,.12)]:
        cylinder_add(fv,ff,fm,(x0,y0,z+h),r,.38 if h==0 else .28,10,0)
    beam_add(fv,ff,fm,(x0,y0,z+5.8),(x0,y0,z+10),.11,8,0)
    sphere_add(fv,ff,fm,(x0,y0,z+10.2),(.42,.42,.55),10,6,0)
    mesh_obj("V9_大雁塔_塔刹与鎏金小构件",fv,ff,[M["bronze"]],TEMPLE,"POI_BIG_WILD_GOOSE_PAGODA_CROWN",fm)
    # Walkable monastery approach, gatehouse, side halls and landscaped shaded courts.
    path_v=[]; path_f=[]; path_m=[]
    box_add(path_v,path_f,path_m,(x0,y0-112,2.35),(34,152,.22),0)
    for sgn in (-1,1):
        box_add(path_v,path_f,path_m,(x0+sgn*95,y0-12,2.22),(4,226,.22),1)
        box_add(path_v,path_f,path_m,(x0+sgn*96,y0-12,2.62),(1.2,226,.42),0)
    mesh_obj("V9_大慈恩寺_轴线石径与院落回廊",path_v,path_f,[M["stone_dark"],M["stone2"]],TEMPLE,"TEMPLE_AXIS_PATH",path_m)
    # Gate / prayer halls with richly layered timber, but intentionally generic reconstruction.
    for hall_name,hx,hy,ww,dd,basez in [("寺院南门",x0,y0-205,56,24,2.3),("西配殿",x0-92,y0+2,42,30,2.25),("东配殿",x0+92,y0+2,42,30,2.25)]:
        hv=[]; hf=[]; hm=[]
        box_add(hv,hf,hm,(hx,hy,basez+1.1),(ww*1.02,dd*1.02,2.2),0)
        for row in range(2):
            for j in range(5):
                px=hx-ww*.42+j*(ww*.84/4); py=hy+(row-.5)*dd*.62
                cylinder_add(hv,hf,hm,(px,py,basez+5.0),.62,7.0,10,0)
                box_add(hv,hf,hm,(px,py,basez+8.8),(2.2,2.2,.9),1)
        for zz in (basez+8.0,basez+9.1):
            box_add(hv,hf,hm,(hx,hy+dd*.31,zz),(ww*.91,.9,.75),1)
            box_add(hv,hf,hm,(hx,hy-dd*.31,zz),(ww*.91,.9,.75),1)
        mesh_obj("V9_大慈恩寺_"+hall_name+"_柱网额枋",hv,hf,[M["wood"],M["woodlight"]],TEMPLE,"TEMPLE_"+hall_name+"_TIMBER",hm)
        add_detailed_roof("大慈恩寺_"+hall_name,hx,hy,ww*1.18,dd*1.20,basez+10.0,max(5.5,dd*.22),TEMPLE,"TEMPLE_"+hall_name+"_ROOF")
    # Monastery trees and stone lamps stay outside the central walking line.
    trees=[]
    for i in range(26):
        a=2*math.pi*i/26; rr=210 if i%2==0 else 235
        trees.append((x0+rr*math.cos(a),y0+rr*.68*math.sin(a),2.2,random.Random(500+i).uniform(6.0,10.5),"cypress" if i%3==0 else "broad"))
    make_tree_batch("大慈恩寺_院落乔木",trees,TEMPLE,"TEMPLE_TREE",510)
    lamps=[]
    for i in range(12):
        a=2*math.pi*i/12; lamps.append((x0+95*math.cos(a),y0+95*math.sin(a),2.3,3.8,.9))
    add_lantern_batch("大慈恩寺_步道灯架",lamps,TEMPLE,"TEMPLE_LANTERNS")
    return {"floors":len(floors),"approx_game_height_m":round(tower_h,1),"trees":len(trees)}

PAGODA_STATS=build_pagoda()
print("V9_PAGODA",PAGODA_STATS,flush=True)

# ---------- Qujiang water-park walkability/shoreline dressing ----------
def build_qujiang():
    cx,cy=3600.0,-2833.33; rng=random.Random(61011)
    rocks_v=[]; rocks_f=[]; rocks_m=[]; reeds_v=[]; reeds_f=[]; reeds_m=[]
    # Irregular shore stones on the existing water proxy perimeter.
    for i in range(144):
        a=2*math.pi*i/144; rr=rng.uniform(.99,1.07)
        x=cx+340*rr*math.cos(a); y=cy+226*rr*math.sin(a)
        sz=rng.uniform(.75,2.3); box_add(rocks_v,rocks_f,rocks_m,(x,y,2.75),(sz*1.5,sz,.55),i%2)
        if i%2==0:
            # caged willow tips/reed fans at lower banks, not a ring wall
            bx=x+rng.uniform(-3,3); by=y+rng.uniform(-3,3)
            for j in range(3):
                dx=rng.uniform(-.35,.35); dy=rng.uniform(-.30,.30); h=rng.uniform(1.3,2.6)
                beam_add(reeds_v,reeds_f,reeds_m,(bx,by,2.6),(bx+dx,by+dy,2.6+h),.045,5,0)
                beam_add(reeds_v,reeds_f,reeds_m,(bx+dx,by+dy,2.6+h),(bx+dx*1.8,by+dy*1.8,2.6+h*.7),.032,5,0)
    mesh_obj("V9_曲江池_岸石驳岸与不规则步石",rocks_v,rocks_f,[M["stone"],M["stone2"]],QUJIANG,"QUJIANG_SHORE_STONES",rocks_m,
             "Shoreline, stone size and paths are game-environment reconstruction rather than archaeological survey.")
    mesh_obj("V9_曲江池_芦苇与岸边湿生植物",reeds_v,reeds_f,[M["reed"]],QUJIANG,"QUJIANG_REEDS",reeds_m)
    # Two elegant low-profile footbridges across the narrow ends; keep broad water uninterrupted.
    bridges=[]
    for name,x1,y1,x2,y2,width in [("曲江池东岸栈桥",3600,-3053,3600,-2615,5.5),("曲江池南侧曲桥",3370,-2833,3830,-2833,5.0)]:
        v=[]; f=[]; mi=[]
        length=math.hypot(x2-x1,y2-y1); angle=math.atan2(y2-y1,x2-x1); mid=((x1+x2)/2,(y1+y2)/2)
        # walkway planks, low stringers, piers and paired handrails
        box_add(v,f,mi,(mid[0],mid[1],3.8),(length,width,.34),0)
        for side in (-1,1):
            offx=-math.sin(angle)*side*(width*.44); offy=math.cos(angle)*side*(width*.44)
            beam_add(v,f,mi,(x1+offx,y1+offy,4.75),(x2+offx,y2+offy,4.75),.10,8,1)
            for j in range(int(length//8)+1):
                t=min(1,j*8/length); px=x1+(x2-x1)*t+offx; py=y1+(y2-y1)*t+offy
                cylinder_add(v,f,mi,(px,py,4.28),.11,1.0,8,1)
        for j in range(1,max(2,int(length//24))):
            t=j/max(2,int(length//24)); px=x1+(x2-x1)*t; py=y1+(y2-y1)*t
            cylinder_add(v,f,mi,(px,py,2.8),.34,2.0,10,2)
        mesh_obj("V9_"+name+"_曲木桥面栏杆支撑",v,f,[M["stone_dark"],M["wood"],M["stone"]],QUJIANG,"QUJIANG_BRIDGE_"+name,mi,
                 "Bridge crossing and rail design are gameplay/artistic reconstruction; engine collision must be added separately.")
        bridges.append(name)
    # Several boats along clear lanes, modeled as shallow hulls and oars.
    boats_v=[]; boats_f=[]; boats_m=[]
    for idx,(bx,by,yaw) in enumerate([(cx-145,cy+45,.15),(cx+160,cy-48,math.pi),(cx-60,cy-80,.5),(cx+75,cy+85,2.8)]):
        # keel hull wedge and gunwales
        co,si=math.cos(yaw),math.sin(yaw)
        def pt(x,y): return (bx+co*x-si*y,by+si*x+co*y)
        p=[pt(-6,-1.4),pt(5,-1.4),pt(7,0),pt(5,1.4),pt(-6,1.4)]
        k=len(boats_v); boats_v.extend([(x,y,2.6) for x,y in p]+[(x,y,3.5) for x,y in p])
        boats_f.append(tuple(k+i for i in reversed(range(5)))); boats_m.append(0)
        boats_f.append(tuple(k+5+i for i in range(5))); boats_m.append(1)
        for j in range(5): boats_f.append((k+j,k+(j+1)%5,k+5+(j+1)%5,k+5+j)); boats_m.append(0)
        qx,qy=pt(0,0); cylinder_add(boats_v,boats_f,boats_m,(qx,qy,3.65),.22,.30,8,2)
        for side in (-1,1):
            ax,ay=pt(0.0,side*1.65); ox,oy=pt(5,side*2.5); beam_add(boats_v,boats_f,boats_m,(ax,ay,3.7),(ox,oy,3.3),.07,6,1)
    mesh_obj("V9_曲江池_小舟船体与桨",boats_v,boats_f,[M["wood"],M["wood2"],M["cloth_ochre"]],QUJIANG,"QUJIANG_BOATS",boats_m,
             "Boats and boating activity are optional static game-art dressing.")
    # Natural shaded tree belt avoids an unbroken perimeter ring.
    trees=[]
    for i in range(88):
        a=2*math.pi*i/88+rng.uniform(-.08,.08); rr=rng.uniform(1.06,1.25)
        x=cx+355*rr*math.cos(a); y=cy+245*rr*math.sin(a)
        if abs(math.cos(a))<.4 and i%3: continue
        trees.append((x,y,2.2,rng.uniform(7,12),rng.choice(["willow","broad","cypress"])))
    make_tree_batch("曲江池_柳荫与疏林",trees,QUJIANG,"QUJIANG_TREES",6611)
    lamps=[]
    for i in range(32):
        a=2*math.pi*i/32
        lamps.append((cx+360*math.cos(a),cy+240*math.sin(a),2.4,3.8,.8))
    add_lantern_batch("曲江池_湖岸石灯",lamps,QUJIANG,"QUJIANG_LANTERNS")
    # Subtle broken water glints; thin tubular arcs, kept sparse to avoid a flat neon grid.
    wv=[]; wf=[]; wm=[]
    for i in range(84):
        x=cx+rng.uniform(-245,245); y=cy+rng.uniform(-145,145)
        if ((x-cx)/320)**2+((y-cy)/210)**2>.82: continue
        length=rng.uniform(4,16); yaw=rng.uniform(0,math.pi)
        beam_add(wv,wf,wm,(x,y,2.92),(x+length*math.cos(yaw),y+length*.18*math.sin(yaw),2.92),.028,5,0)
    mesh_obj("V9_曲江池_零散水纹高光",wv,wf,[M["waterlite"]],QUJIANG,"QUJIANG_WATER_GLINTS",wm)
    return {"shore_stones":144,"bridges":len(bridges),"boats":4,"trees":len(trees),"reed_clusters":72,"lanterns":len(lamps)}

QUJIANG_STATS=build_qujiang()
print("V9_QUJIANG",QUJIANG_STATS,flush=True)

# ---------- One residential courtyard with true 1.7m-scale traversal detail ----------
def add_courtyard_vignette():
    x,y=-85.6,-60.8
    v=[]; f=[]; mi=[]
    # drying rack outside the existing water well and outside house wall bounds
    for sx in (-1,1):
        px=x+sx*11.5; py=y+12.0
        beam_add(v,f,mi,(px,py,2.25),(px,py,4.25),.13,7,0)
        for dy in (-1.4,1.4):
            beam_add(v,f,mi,(px,py,3.95),(px,py+dy,4.35),.09,7,1)
    beam_add(v,f,mi,(x+11.5,y+10.6,4.32),(x+11.5,y+13.4,4.32),.06,6,1)
    # courtyard wash stand, low stool, two benches, covered firewood, and reed basket lids
    box_add(v,f,mi,(x+8.2,y-1.5,2.72),(2.8,1.5,.24),1)
    for dx in (-1.1,1.1): cylinder_add(v,f,mi,(x+8.2+dx,y-1.5,2.39),.10,.65,8,0)
    box_add(v,f,mi,(x-9.0,y+6.3,2.70),(3.6,.9,.18),0)
    for dx in (-1.4,1.4): box_add(v,f,mi,(x-9+dx,y+6.3,2.38),(.18,.75,.55),1)
    for j in range(5):
        px=x-16+j*.55; py=y+12.8
        beam_add(v,f,mi,(px,py,2.30),(px+.3,py+.2,3.4),.22,7,0)
    mesh_obj("V9_坊062院落_晾衣洗涤与柴垛生活包",v,f,[M["wood"],M["wood2"]],COURTYARD,"WARD-062-COURTYARD-DAILY-PROPS",mi,
             "Domestic objects are a contemporary game reconstruction, not evidence for a specific excavated courtyard.")
    # domestic baskets, pottery crocks and a low charcoal brazier
    gv=[]; gf=[]; gm=[]
    for cx,cy,mi0 in [(x-3,y+9,0),(x+5,y+7,1),(x+12,y+4,0),(x-12,y+4,1),(x+15,y-6,0)]:
        lathe_add(gv,gf,gm,(cx,cy,2.3),[(0,.38),(.20,.55),(.7,.58),(1.02,.39),(1.16,.18)],10,mi0)
    cylinder_add(gv,gf,gm,(x-4,y-10,2.52),.72,.42,12,2)
    mesh_obj("V9_坊062院落_陶缸水瓮与炭盆",gv,gf,[M["ceramic"],M["ceramic2"],M["stone_dark"]],COURTYARD,"WARD-062-COURTYARD-POTTERY",gm)
    # folded rug/repair mat as a woven low relief surface, kept off the route to the well.
    rv=[]; rf=[]; rm=[]
    box_add(rv,rf,rm,(x+4.0,y-6.0,2.32),(3.2,4.4,.06),0)
    for i in range(5): box_add(rv,rf,rm,(x+2.8+i*.6,y-6.0,2.37),(.07,4.25,.035),1)
    mesh_obj("V9_坊062院落_芦席与编纹",rv,rf,[M["cloth_ochre"],M["cloth_red"]],COURTYARD,"WARD-062-COURTYARD-MAT",rm)

add_courtyard_vignette()

# ---------- Market-approach foliage, court standards and road props ----------
market_edge_trees=[]
for base_x,base_y,seed in [(-2400,-850,1401),(2400,-850,2401),(0,0,4410)]:
    rng=random.Random(seed)
    for i in range(32):
        a=2*math.pi*i/32
        rx=720 if base_x else 240; ry=510 if base_x else 190
        market_edge_trees.append((base_x+rx*math.cos(a),base_y+ry*math.sin(a),2.2,rng.uniform(5,9),"broad" if i%3 else "willow"))
make_tree_batch("主街与市坊外缘疏树",market_edge_trees,ROOTCOL,"STREET_SHADE_TREES",1407)

# Palace court banners / scale figures / ceremonial lanterns as separate, swappable static batches.
flagv=[]; flagf=[]; flagm=[]; pg_people_v=[]; pg_people_f=[]; pg_people_m=[]
robe=[M["robe_red"],M["robe_blue"],M["robe_ochre"],M["robe_green"]]
for idx,(cx,cy,z,angle) in enumerate([(0,3105,2.45,math.pi/2),(0,3175,2.45,math.pi/2),(3200,4600,2.55,math.pi/2),(3200,4690,2.55,math.pi/2)]):
    x=cx-85 if idx<2 else cx-120; y=cy
    beam_add(flagv,flagf,flagm,(x,y,z),(x,y,z+17),.14,8,1)
    for layer in range(3):
        zz=z+8+layer*2.5; wide=5.0-layer*.45
        box_add(flagv,flagf,flagm,(x+wide*.5,y,zz),(wide,.18,2.1),0 if (idx+layer)%2 else 2)
for center_x,center_y,count,seed in [(0,3125,44,121),(3200,4660,52,223),(2000,-2266,36,313),(3600,-2833,28,413)]:
    rng=random.Random(seed)
    for i in range(count):
        a=2*math.pi*i/max(1,count)+rng.uniform(-.12,.12); r=rng.uniform(36,105)
        x=center_x+math.cos(a)*r; y=center_y+math.sin(a)*r; zz=2.45; var=rng.randrange(4)
        # long robe, head, cap, short sleeves; no collision/rigging
        lathe_add(pg_people_v,pg_people_f,pg_people_m,(x,y,zz),[(0,.26),(.22,.34),(1.04,.27),(1.38,.18)],8,var)
        sphere_add(pg_people_v,pg_people_f,pg_people_m,(x,y,zz+1.55),(.21,.21,.24),8,5,4)
        cylinder_add(pg_people_v,pg_people_f,pg_people_m,(x,y,zz+1.79),.24,.13,8,var)
        for sx in (-1,1): beam_add(pg_people_v,pg_people_f,pg_people_m,(x+sx*.20,y,zz+1.17),(x+sx*.35,y-.10,zz+.88),.075,6,var)
mesh_obj("V9_宫苑朝仪与地标参照人物",pg_people_v,pg_people_f,robe+[M["skin"]],PALACE,"PALACE-SCALE-PEOPLE-STATIC",pg_people_m,
         "Static figures are scale references only; replace with animated NPC rigs for gameplay.",{"Count":160,"AnimationStatus":"static scale placeholders"})
mesh_obj("V9_承天含元庭院_仪仗织旗",flagv,flagf,[M["cloth_red"],M["wood"],M["cloth_green"]],PALACE,"PALACE_CEREMONIAL_BANNERS",flagm)
lanterns=[]
for cx,cy,rx,ry,n in [(0,3100,200,58,18),(3200,4645,290,100,26),(3200,5415,210,62,16),(3200,5780,185,60,14)]:
    for i in range(n):
        a=2*math.pi*i/n; lanterns.append((cx+rx*math.cos(a),cy+ry*math.sin(a),2.4,4.2,.88))
add_lantern_batch("两宫御道与朝庭石灯",lanterns,PALACE,"PALACE_COURT_LANTERNS")

# ---------- Film cameras / world light ----------
def aim(cam,target): cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
def make_camera(name,loc,target,lens,focus=None,fstop=8.0):
    data=bpy.data.cameras.new(name+"_data"); data.lens=lens; data.sensor_width=36; data.clip_start=.1; data.clip_end=30000
    data.dof.use_dof=bool(focus)
    if focus:
        data.dof.focus_distance=(Vector(target)-Vector(loc)).length
        data.dof.aperture_fstop=fstop
    ob=bpy.data.objects.new(name,data); CIN.objects.link(ob); ob.location=loc; aim(ob,target)
    ob["V9_CinematicComposition"]="Artistic game camera; not historical or spatial evidence."
    return ob

cams={}
cams["city"]=make_camera("V9_Camera_长安全城_斜俯建立镜头",(10100,-14800,10600),(0,400,30),48,None)
cams["taiji"]=make_camera("V9_Camera_太极宫_人眼中轴",(-32,2930,2.0),(0,3230,40),34,(0,3220,34),6.3)
cams["daming"]=make_camera("V9_Camera_大明宫_含元殿龙尾道人眼镜头",(3185,4540,3.0),(3200,4835,46),32,(3200,4835,46),7.1)
cams["market"]=make_camera("V9_Camera_西市_烟火街巷",(-2475,-1000,2.0),(-2400,-850,4.5),34,(-2400,-850,3),5.6)
cams["pagoda"]=make_camera("V9_Camera_大雁塔_寺院入口仰视",(1885,-2490,2.0),(2000,-2266,47),32,(2000,-2266,40),5.6)
cams["courtyard"]=make_camera("V9_Camera_坊内院落_日常近景",(-85.6,-60.8,11.7),(-85.6,-47,4.2),36,(-85.6,-47,4.2),5.6)
cams["qujiang"]=make_camera("V9_Camera_曲江池_水岸暮色",(3420,-2520,3.0),(3600,-2833,15),35,(3600,-2833,10),6.3)
cams["overview"] = bpy.data.objects.get("Camera_全城正射带标注")
# Clear simplistic stock sun settings for a more shaped golden/cool film split; retain old lights for rollback.
for light in bpy.data.objects:
    if light.type!="LIGHT": continue
    if light.name=="V6_电影主光_低角暖阳":
        light.data.energy=2.2; light.data.angle=math.radians(7); light.data.color=(1.0,.70,.47)
    elif "太极宫_暖色轮廓" in light.name: light.data.energy=580000
    elif "太极宫_冷色环境" in light.name: light.data.energy=170000
    elif "大明宫_夕照" in light.name: light.data.energy=720000
    elif "大明宫_水面冷色" in light.name: light.data.energy=210000
world=scene.world or bpy.data.worlds.new("V9_电影暮色世界")
scene.world=world; world.use_nodes=True
wn=world.node_tree.nodes; bg=next((n for n in wn if n.type=="BACKGROUND"),None)
if bg: bg.inputs["Strength"].default_value=.38
scene.view_settings.view_transform="AgX"
try: scene.view_settings.look="AgX - Medium High Contrast"
except: pass
scene.view_settings.exposure=-.05; scene.view_settings.gamma=1.0

# Save an interactive scene using Eevee for viewport responsiveness; final stills render in Cycles.
scene.render.engine="BLENDER_EEVEE"
try: scene.eevee.taa_render_samples=64
except: pass
scene.render.resolution_x=2200; scene.render.resolution_y=1375; scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"; scene.render.image_settings.color_mode="RGB"; scene.render.image_settings.color_depth="16"
scene.camera=cams["city"]
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_perspective="CAMERA"
            area.spaces.active.overlay.show_floor=False; area.spaces.active.overlay.show_axis_x=False; area.spaces.active.overlay.show_axis_y=False
            try: area.spaces.active.shading.type="MATERIAL"
            except: area.spaces.active.shading.type="SOLID"
bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("V9_BLEND_SAVED",OUT,os.path.getsize(OUT),"objects",len(bpy.data.objects),"meshes",len(bpy.data.meshes),flush=True)

# ---------- Cinematic proof renders: Cycles CPU + denoise; output raw plates for independent grading ----------
raw_files={
 "city":"tang_changan_v9_city_cinematic_raw.png",
 "taiji":"tang_changan_v9_taiji_cinematic_raw.png",
 "daming":"tang_changan_v9_daming_cinematic_raw.png",
 "market":"tang_changan_v9_west_market_cinematic_raw.png",
 "pagoda":"tang_changan_v9_pagoda_cinematic_raw.png",
 "courtyard":"tang_changan_v9_courtyard_cinematic_raw.png",
 "qujiang":"tang_changan_v9_qujiang_cinematic_raw.png",
}
scene.render.engine="CYCLES"; scene.cycles.samples=56; scene.cycles.preview_samples=16; scene.cycles.use_denoising=True
scene.render.use_persistent_data=True
scene.render.threads_mode="FIXED"; scene.render.threads=8
try: scene.cycles.use_adaptive_sampling=True
except: pass
scene.render.resolution_percentage=100
for key,cam in cams.items():
    if key not in raw_files: continue
    scene.camera=cam
    if key=="city":
        scene.render.resolution_x=2200; scene.render.resolution_y=1375; scene.cycles.samples=36
    elif key in ("taiji","daming"):
        scene.render.resolution_x=2560; scene.render.resolution_y=1072; scene.cycles.samples=72
    elif key in ("market","pagoda","courtyard","qujiang"):
        scene.render.resolution_x=1920; scene.render.resolution_y=1080; scene.cycles.samples=64
    scene.render.filepath=os.path.join(ROOT,raw_files[key])
    print("V9_RENDER",key,scene.render.resolution_x,scene.render.resolution_y,scene.cycles.samples,scene.render.filepath,flush=True)
    bpy.ops.render.render(write_still=True)
scene.camera=cams["city"]
scene.render.engine="BLENDER_EEVEE"; scene.render.resolution_x=2200; scene.render.resolution_y=1375
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("V9_RENDERING_DONE",flush=True)

# ---------- Full static GLB export ----------
for ob in bpy.context.selected_objects: ob.select_set(False)
export_objs=[]
for ob in scene.objects:
    if ob.type!="MESH" or ob.hide_render: continue
    if any(c.name.startswith("00_V5_旧宫殿低模代理") for c in ob.users_collection): continue
    ob.select_set(True); export_objs.append(ob)
if not export_objs: raise RuntimeError("V9 GLB export found")
bpy.context.view_layer.objects.active=export_objs[0]
print("V9_FULL_GLB_MESH_OBJECTS",len(export_objs),flush=True)
bpy.ops.export_scene.gltf(filepath=TMP_GLB,export_format="GLB",use_selection=True,export_cameras=False,export_lights=False,export_extras=True,
    export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,export_draco_position_quantization=16,
    export_draco_normal_quantization=10,export_draco_texcoord_quantization=12,export_draco_color_quantization=8,export_draco_generic_quantization=12)
if not os.path.exists(TMP_GLB) or os.path.getsize(TMP_GLB)<1024*1024: raise RuntimeError("V9 full GLB missing or too small")
os.replace(TMP_GLB,GLB)
print("V9_FULL_GLB_SAVED",GLB,os.path.getsize(GLB),flush=True)

# ---------- Spatial GLB streaming tiles; large source meshes are triangle-clipped to each tile ----------
with open(MANIFEST_IN,encoding="utf-8") as f: manifest=json.load(f)
os.makedirs(TILES_DIR,exist_ok=True)

def get_bounds(ob):
    pts=[ob.matrix_world@Vector(corner) for corner in ob.bound_box]
    return (min(p.x for p in pts),max(p.x for p in pts),min(p.y for p in pts),max(p.y for p in pts),min(p.z for p in pts),max(p.z for p in pts))

def clip_plane(poly,axis,bound,keep_less):
    if not poly: return []
    out=[]
    for i in range(len(poly)):
        a=poly[i-1]; b=poly[i]
        ina=(a[axis]<=bound+1e-6) if keep_less else (a[axis]>=bound-1e-6)
        inb=(b[axis]<=bound+1e-6) if keep_less else (b[axis]>=bound-1e-6)
        if ina and inb: out.append(b)
        elif ina and not inb:
            den=b[axis]-a[axis]
            if abs(den)>1e-9:
                t=(bound-a[axis])/den; out.append(tuple(a[k]+t*(b[k]-a[k]) for k in range(3)))
        elif (not ina) and inb:
            den=b[axis]-a[axis]
            if abs(den)>1e-9:
                t=(bound-a[axis])/den; out.append(tuple(a[k]+t*(b[k]-a[k]) for k in range(3)))
            out.append(b)
    return out

def clip_poly_to_tile(poly,b):
    poly=clip_plane(poly,0,b["min_x"],False)
    poly=clip_plane(poly,0,b["max_x"],True)
    poly=clip_plane(poly,1,b["min_y"],False)
    poly=clip_plane(poly,1,b["max_y"],True)
    return poly

def clipped_obj_for_tile(ob,tile_id,bounds,coll):
    srcmesh=ob.data
    if not srcmesh or len(srcmesh.polygons)==0: return None
    srcmesh.calc_loop_triangles()
    outv=[]; outf=[]; outmi=[]; matrix=ob.matrix_world
    for tri in srcmesh.loop_triangles:
        poly=[tuple(matrix@srcmesh.vertices[vi].co) for vi in tri.vertices]
        poly=clip_poly_to_tile(poly,bounds)
        if len(poly)<3: continue
        mi=srcmesh.polygons[tri.polygon_index].material_index
        for i in range(1,len(poly)-1):
            k=len(outv); outv.extend([poly[0],poly[i],poly[i+1]]); outf.append((k,k+1,k+2)); outmi.append(mi)
    if not outf: return None
    me=bpy.data.meshes.new("V9_TILECLIP_"+ob.name[:62]+"_mesh"); me.from_pydata(outv,[],outf)
    mats=list(srcmesh.materials)
    if not mats: mats=[M["stone"]]
    for mat in mats: me.materials.append(mat)
    me.update()
    for p,mi in zip(me.polygons,outmi): p.material_index=max(0,min(len(mats)-1,mi))
    new=bpy.data.objects.new("V9_TILECLIP_"+ob.name[:70]+"_"+tile_id,me); coll.objects.link(new)
    new["GameID"]=str(ob.get("GameID",ob.name))+"_CLIPPED_"+tile_id
    new["Evidence"]=ob.get("Evidence",EVIDENCE); new["Confidence"]=ob.get("Confidence","low")
    new["EvidenceNote"]=ob.get("EvidenceNote",EVIDENCE_NOTE); new["SourceObject"]=ob.name
    return new

# Cache bounds once. Small assets are assigned by center; source triangles that span multiple tiles are clipped.
renderable=[ob for ob in export_objs if ob.type=="MESH"]
object_bounds={ob.name:get_bounds(ob) for ob in renderable}
source_tiles=list(manifest.get("tiles",[]))
tile_results=[]
for tile in source_tiles:
    oldid=tile.get("tile_id","tile")
    tileid=oldid.replace("V7","V9")
    bounds=tile["bounds_m"]
    tilebox=(bounds["min_x"],bounds["max_x"],bounds["min_y"],bounds["max_y"])
    picked=[]; clipped=[]; temp_name="V9_TEMP_EXPORT_"+tileid
    temp=collection(temp_name)
    for ob in renderable:
        bx0,bx1,by0,by1,bz0,bz1=object_bounds[ob.name]
        if bx1<tilebox[0] or bx0>tilebox[1] or by1<tilebox[2] or by0>tilebox[3]: continue
        crosses=(bx0<tilebox[0]-1e-4 or bx1>tilebox[1]+1e-4 or by0<tilebox[2]-1e-4 or by1>tilebox[3]+1e-4)
        large=(bx1-bx0>80 or by1-by0>80)
        if crosses and large:
            new=clipped_obj_for_tile(ob,tileid,bounds,temp)
            if new: clipped.append(new)
        else:
            cx=(bx0+bx1)*.5; cy=(by0+by1)*.5
            if bounds["min_x"]<=cx<=bounds["max_x"] and bounds["min_y"]<=cy<=bounds["max_y"]:
                picked.append(ob)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in picked: ob.select_set(True)
    for ob in clipped: ob.select_set(True)
    all_selected=picked+clipped
    if all_selected:
        bpy.context.view_layer.objects.active=all_selected[0]
        tile_path=os.path.join(TILES_DIR,tileid+".glb")
        print("V9_TILE_EXPORT_START",tileid,"objects",len(picked),"clipped",len(clipped),flush=True)
        bpy.ops.export_scene.gltf(filepath=tile_path,export_format="GLB",use_selection=True,export_cameras=False,export_lights=False,export_extras=True,
            export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,export_draco_position_quantization=16,
            export_draco_normal_quantization=10,export_draco_texcoord_quantization=12,export_draco_color_quantization=8,export_draco_generic_quantization=12)
        if not os.path.exists(tile_path) or os.path.getsize(tile_path)<1024: raise RuntimeError("V9 tile export failed: "+tileid)
        tile["tile_id"]=tileid; tile["glb_path"]="tiles_v9/"+tileid+".glb"
        tile["mesh_object_count"]=len(all_selected); tile["clipped_large_mesh_count"]=len(clipped)
        tile["glb_bytes"]=os.path.getsize(tile_path)
        tile_results.append({"tile_id":tileid,"path":tile_path,"bytes":os.path.getsize(tile_path),"objects":len(all_selected),"clipped":len(clipped)})
    bpy.ops.object.select_all(action="DESELECT")
    for ob in clipped:
        me=ob.data; bpy.data.objects.remove(ob,do_unlink=True)
        if me and me.users==0: bpy.data.meshes.remove(me)
    if temp.name in bpy.data.collections:
        bpy.data.collections.remove(temp)
    gc.collect()
    print("V9_TILE_EXPORT_DONE",tileid,flush=True)
# A portable ZIP bundles all 12 streaming files without modifying the individual GLBs.
with zipfile.ZipFile(TILES_ZIP,"w",zipfile.ZIP_DEFLATED,compresslevel=1) as zf:
    for rec in tile_results: zf.write(rec["path"],arcname="tiles_v9/"+os.path.basename(rec["path"]))
print("V9_TILE_ARCHIVE",TILES_ZIP,os.path.getsize(TILES_ZIP),"count",len(tile_results),flush=True)

# Searchable non-rendering route/node anchors for authoring; actual NavMesh is an engine-side task.
new_pois=[
 {"id":"POI_V9_WEST_MARKET_CROSS","name":"西市·十字巷烟火节点","type":"market_crossing","position_m":[-2400,-850,2.2],"evidence":"C_low_confidence_game_reconstruction","gameplay_anchor":True},
 {"id":"POI_V9_EAST_MARKET_CROSS","name":"东市·十字巷烟火节点","type":"market_crossing","position_m":[2400,-850,2.2],"evidence":"C_low_confidence_game_reconstruction","gameplay_anchor":True},
 {"id":"POI_V9_PAGODA_GATE","name":"大慈恩寺·地标入口","type":"temple_gate","position_m":[2000,-2470,2.2],"evidence":"C_low_confidence_game_reconstruction","gameplay_anchor":True},
 {"id":"POI_V9_QUJIANG_BRIDGE","name":"曲江池·南北栈桥","type":"footbridge","position_m":[3600,-2833.33,3.8],"evidence":"C_low_confidence_game_reconstruction","gameplay_anchor":True},
 {"id":"POI_V9_COURTYARD_LIFE","name":"坊062·院落生活节点","type":"residential_courtyard","position_m":[-85.6,-60.8,2.2],"evidence":"C_low_confidence_game_reconstruction","gameplay_anchor":True},
]
known={p["id"] for p in manifest.get("pois",[])}
for p in new_pois:
    if p["id"] not in known:
        manifest.setdefault("pois",[]).append(p)
        ob=bpy.data.objects.new(p["name"],None); GUIDES.objects.link(ob); ob.location=tuple(p["position_m"])
        ob.empty_display_type="SPHERE"; ob.empty_display_size=6; ob.hide_render=True
        ob["GameID"]=p["id"]; ob["AssetType"]="world_poi_anchor"; ob["Evidence"]=p["evidence"]
        ob["Confidence"]="low"; ob["WorldMapName"]=p["name"]; ob["ExportToGLB"]="manifest/authoring anchor; empty excluded from static mesh GLB"
for route in manifest.get("routes",[]):
    route["navigation_status"]="Recommended route spine; validate traversability and bake NavMesh in target engine."
manifest["project"]="唐长安全城自由探索地图 V9｜超大尺度与高细节电影级增量"
manifest["baseline"]="V9 incrementally preserves V8/V5 city footprint, 108 wards, water and palace boundary relationships; earlier versions are not overwritten."
manifest["coordinate_system"]["engine_handoff"]="World-space meters, X east / Y north / Z up; authoring POIs are not archaeological survey points."
manifest["project_files"]={"blend":OUT,"combined_glb":GLB,"tiles_archive":TILES_ZIP,"city_cinematic":os.path.join(ROOT,"tang_changan_v9_city_cinematic.png"),"palace_taiji":os.path.join(ROOT,"tang_changan_v9_taiji_cinematic.png"),"palace_daming":os.path.join(ROOT,"tang_changan_v9_daming_cinematic.png"),"market":os.path.join(ROOT,"tang_changan_v9_west_market_cinematic.png"),"pagoda":os.path.join(ROOT,"tang_changan_v9_pagoda_cinematic.png"),"courtyard":os.path.join(ROOT,"tang_changan_v9_courtyard_cinematic.png"),"qujiang":os.path.join(ROOT,"tang_changan_v9_qujiang_cinematic.png")}
manifest["content_additions"]={"palace_high_detail_roof_sets":len(HALLS),"barrel_tile_and_hip_ridge_batches":"per roof/tier; joined static meshes", "market_stats":MARKET_STATS,"temple_pagoda":PAGODA_STATS,"qujiang":QUJIANG_STATS,"new_streaming_tiles":len(tile_results),"tile_files":tile_results,"house_objects_preserved":manifest.get("world",{}).get("house_objects"),"v5_to_v8_water_wards_routes_preserved":True}
manifest["tile_export_policy"]="Each tile is a real Draco-compressed GLB. Small static mesh objects are assigned by world-bounds center; large crossing meshes are triangle-clipped to tile bounds. Load neighboring tiles together and validate any original small assets spanning a boundary."
manifest["playability_limit"]="The deliverable is an editable static 3D world, a combined GLB, twelve spatial GLB chunks, POIs and suggested routes. It is not a standalone game executable; target-engine collision cooking, NavMesh generation, player/controller, NPC rigs, LOD/streaming orchestration and gameplay systems remain to be integrated. Static figures are scale placeholders."
with open(MANIFEST_OUT,"w",encoding="utf-8") as f: json.dump(manifest,f,ensure_ascii=False,indent=2)
# Re-save after adding searchable V9 anchors and metadata; no prior version is modified.
scene.camera=cams["city"]
scene.render.engine="BLENDER_EEVEE"; scene.render.resolution_x=2200; scene.render.resolution_y=1375; scene.render.filepath=os.path.join(ROOT,"tang_changan_v9_city_cinematic_raw.png")
bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=OUT)

readme=f'''# 唐长安 V9｜超大可探索电影级地图增量

## 核心交付
- `{os.path.basename(OUT)}`：基于 V8 另存的 Blender 可编辑主工程，打开后为全城斜俯建立镜头。
- `{os.path.basename(GLB)}`：包含整座静态世界的 Draco GLB。
- `{os.path.basename(TILES_ZIP)}`：12 个实际空间分区 GLB 的 ZIP；同时可在 `tiles_v9/` 读取单块文件。
- `{os.path.basename(MANIFEST_OUT)}`：保留 108 坊、既有 POI/路线和 12 个游戏流式分区；补充 V9 POI、资产统计、真实分块 GLB 路径与交接限制。
- `tang_changan_v9_*_cinematic.png`：全城、太极宫、大明宫、西市、寺院塔院、坊内院落、曲江池高分辨率电影静帧。

## 本轮增量
- **整城底图未重排**：延续约 9.6 × 8.5 km、108 坊、约 19,482 栋房屋、4,620 院落、原水系与 POI；太极宫仍在宫城内，大明宫仍位于东北城外并沿用北郭南界关系。V5–V8 文件均未覆盖。
- **宫殿近景**：10 组关键殿门/殿宇和阁亭以成批曲面瓦基层、瓦垄、屋脊/垂脊、檐口、檐下斗栱、格扇窗、门扇和金属细部替换可回退的低模屋顶表现；增铺御道石板与庭院仪仗/灯具。
- **玩家尺度烟火**：东西市新增有通道控制的棚架、货桌、陶罐、货物、手推车、静态行人、灯架和铺地；保留中央 6 m 级通行轴线概念。
- **地标与环境**：大慈恩寺—大雁塔地块新增一座七层比例的游戏形态塔、寺门配殿、路径与树灯；曲江池新增驳岸、栈桥、小舟、芦苇、疏林、湖岸灯和水纹；另加一个坊内院落生活道具样板。
- **可交接空间分区**：输出全城 GLB，并按 manifest 的 12 个 bounds 导出独立 GLB；大范围跨块网格裁三角面，普通小件按包围盒中心归属区块。请在目标引擎同时加载相邻区块并复核边界。

## 历史证据边界
历史名称、城市整体尺度关系、宫殿/寺院的大体位置与已知空间序列作为叙事锚点；逐座建筑的具体坐标、开间、屋顶、构件、塔层高度、铺装、人物、园林岸线、色彩、游线、摄影和灯光均是**低置信度可替换游戏重建**，不是考古实测或遗址复原结论。

## 引擎集成边界
这是一套 Blender 静态世界、合并 GLB、12 个空间区块和 POI/路线元数据，**不是已经运行的游戏**。Unity/Unreal 端仍需完成碰撞体烘焙、NavMesh、区块装卸、玩家控制器、NPC 动画/逻辑、引擎 LOD 及玩法关卡。新增人物目前是无动画、无碰撞比例参照。

## 复建与审阅
- 构建脚本：`{os.path.basename(__file__)}`。
- DeepSeek Flash 的四位专项建议：`deepseek_v9_cinematic_world_review.md`。
- 如要更改视觉方案，请在 V9 副本上修改，切勿覆盖 V5/V8基线。
'''
with open(README,"w",encoding="utf-8") as f: f.write(readme)
print("V9_DONE",json.dumps({"blend":OUT,"blend_bytes":os.path.getsize(OUT),"full_glb":os.path.getsize(GLB),"tiles":len(tile_results),"tile_zip_bytes":os.path.getsize(TILES_ZIP),"manifest":MANIFEST_OUT,"readme":README,"objects":len(bpy.data.objects),"mesh_objects":len(export_objs)},ensure_ascii=False),flush=True)
