#!/usr/bin/env python3
import bpy, math, os, json, zipfile, gc, random
from mathutils import Vector
R='/workspace/changan_fullscale'; BLEND=R+'/tang_changan_free_explore_v9_explorable_cinematic.blend'
GLB=R+'/tang_changan_free_explore_v9_full_world.glb'; MAN=R+'/game_world_manifest_v9.json'
TILES=R+'/tiles_v9'; ZIP=R+'/tang_changan_v9_world_tiles.zip'
bpy.ops.wm.open_mainfile(filepath=BLEND); scene=bpy.context.scene

def M(name):
    m=bpy.data.materials.get(name)
    if not m: raise RuntimeError('Missing material '+name)
    return m
WOOD=M('V9_深栗木_近景细节'); WOOD2=M('V9_朱褐漆木_近景细节'); WLIGHT=M('V9_梁枋暖褐彩饰_重建')
ROOF=M('V9_青灰陶瓦_主殿'); ROOF2=M('V9_青灰瓦脊_明暗变体'); ROOF3=M('V9_暖灰陶瓦_从属殿宇')
CER=M('V9_陶罐釉色暖褐'); CER2=M('V9_青釉陶罐'); R1=M('V9_人物衣料朱赭'); R2=M('V9_人物衣料青灰'); R3=M('V9_人物衣料赭黄'); R4=M('V9_人物衣料松绿'); SKIN=M('V9_人物肤色占位')
CLOTH=[M('V9_市集布幔朱赭'),M('V9_市集布幔麻黄'),M('V9_市集布幔靛青'),M('V9_市集布幔松青')]
def ensure_mat(name,color):
    m=bpy.data.materials.get(name)
    if not m:
        m=bpy.data.materials.new(name);m.diffuse_color=color;m.use_nodes=True
        bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if bs:bs.inputs['Base Color'].default_value=color;bs.inputs['Roughness'].default_value=.74
    return m
PROD=[M('V9_货物果蔬赭红'),ensure_mat('V9_货物果蔬葱绿',(.10,.31,.075,1)),ensure_mat('V9_货物谷物金黄',(.62,.36,.075,1))]

def batch(name,v,f,mats,coll,gid,fm=None,note='V9 visual game reconstruction; replaceable and not measured archaeology.'):
    if not f:return None
    me=bpy.data.meshes.new(name+'_mesh'); me.from_pydata(v,[],f)
    for m in mats: me.materials.append(m)
    me.update(); ob=bpy.data.objects.new(name,me); coll.objects.link(ob)
    ob['GameID']=gid; ob['Version']='V9'; ob['AssetType']='batched_game_detail'
    ob['Evidence']='C_low_confidence_game_reconstruction'; ob['Confidence']='low'; ob['EvidenceNote']=note
    if fm:
        for p,i in zip(me.polygons,fm):p.material_index=max(0,min(len(mats)-1,int(i)))
    return ob

def box(v,f,fm,c,d,mi=0,yaw=0):
    x,y,z=c; sx,sy,sz=d; k=len(v)
    for lx,ly,lz in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:
        xx=lx*sx/2; yy=ly*sy/2; v.append((x+math.cos(yaw)*xx-math.sin(yaw)*yy,y+math.sin(yaw)*xx+math.cos(yaw)*yy,z+lz*sz/2))
    f.extend([(k,k+3,k+2,k+1),(k+4,k+5,k+6,k+7),(k,k+1,k+5,k+4),(k+1,k+2,k+6,k+5),(k+2,k+3,k+7,k+6),(k+3,k,k+4,k+7)]); fm.extend([mi]*6)

def cyl(v,f,fm,c,r,depth,n=10,mi=0):
    x,y,z=c;k=len(v)
    for zz in (z-depth/2,z+depth/2):
        for i in range(n):a=2*math.pi*i/n;v.append((x+r*math.cos(a),y+r*math.sin(a),zz))
    f.append(tuple(k+i for i in reversed(range(n))));fm.append(mi);f.append(tuple(k+n+i for i in range(n)));fm.append(mi)
    for i in range(n):j=(i+1)%n;f.append((k+i,k+j,k+n+j,k+n+i));fm.append(mi)

def beam(v,f,fm,a,b,r,mi=0,n=6):
    a,b=Vector(a),Vector(b);axis=(b-a).normalized();ref=Vector((0,0,1)) if abs(axis.z)<.9 else Vector((1,0,0));u=axis.cross(ref).normalized()*r;w=axis.cross(u).normalized()*r;k=len(v)
    for p in (a,b):
        for j in range(n):q=p+u*math.cos(2*math.pi*j/n)+w*math.sin(2*math.pi*j/n);v.append(tuple(q))
    f.append(tuple(k+j for j in reversed(range(n))));fm.append(mi);f.append(tuple(k+n+j for j in range(n)));fm.append(mi)
    for j in range(n):f.append((k+j,k+(j+1)%n,k+n+(j+1)%n,k+n+j));fm.append(mi)

def sphere(v,f,fm,c,radii,mi=0,seg=8,rings=5):
    x,y,z=c;rx,ry,rz=radii;k=len(v);v.append((x,y,z-rz))
    for rr in range(1,rings):
        phi=-math.pi/2+math.pi*rr/rings
        for i in range(seg):a=2*math.pi*i/seg;v.append((x+rx*math.cos(phi)*math.cos(a),y+ry*math.cos(phi)*math.sin(a),z+rz*math.sin(phi)))
    top=len(v);v.append((x,y,z+rz))
    for i in range(seg):f.append((k,k+1+(i+1)%seg,k+1+i));fm.append(mi)
    for rr in range(rings-2):
        row=k+1+rr*seg;nxt=row+seg
        for i in range(seg):j=(i+1)%seg;f.append((row+i,row+j,nxt+j,nxt+i));fm.append(mi)
    row=k+1+(rings-2)*seg
    for i in range(seg):f.append((row+i,row+(i+1)%seg,top));fm.append(mi)

def lathe(v,f,fm,c,profile,mi=0,n=10):
    x,y,z=c;k=len(v)
    for zz,rr in profile:
        for i in range(n):a=2*math.pi*i/n;v.append((x+rr*math.cos(a),y+rr*math.sin(a),z+zz))
    f.append(tuple(k+i for i in reversed(range(n))));fm.append(mi)
    for rr in range(len(profile)-1):
        aa=k+rr*n;bb=aa+n
        for i in range(n):j=(i+1)%n;f.append((aa+i,aa+j,bb+j,bb+i));fm.append(mi)
    f.append(tuple(k+(len(profile)-1)*n+i for i in range(n)));fm.append(mi)

def roof_z(x,y,cx,cy,w,d,eave,rise):
    dx=min(1.0,abs(x-cx)/(w*.5));dy=min(1.0,abs(y-cy)/(d*.5));hip=max(0,min(1,(dx-.62)/.38));return eave+.48+rise*max(0,(1-dy)*(1-hip))+1.2*dx**5*dy**4

# 1) Rebuild fine roof courses: replace the coarse 4 m-spaced ribs with tighter tile ribs and crosswise courses.
roof_skins=[o for o in bpy.data.objects if o.type=='MESH' and str(o.get('GameID','')).endswith('_ROOF_SKIN') and o.name.startswith('V9_')]
roof_detail_count=0
for skin in roof_skins:
    code=str(skin.get('GameID','')).removesuffix('_ROOF_SKIN')
    old=next((o for o in bpy.data.objects if o.type=='MESH' and o.get('GameID')==code+'_BARREL_TILES'),None)
    if old:old.hide_render=True;old['V9_ReplacedBy']='dense 1.35m tile courses plus transverse tile seams'
    vs=[skin.matrix_world@v.co for v in skin.data.vertices]
    x0=min(p.x for p in vs);x1=max(p.x for p in vs);y0=min(p.y for p in vs);y1=max(p.y for p in vs);z0=min(p.z for p in vs);z1=max(p.z for p in vs)
    cx=(x0+x1)/2;cy=(y0+y1)/2;w=x1-x0;d=y1-y0;eave=z0-.48;rise=max(3,z1-z0)
    v=[];f=[];fm=[];rows=max(24,min(190,int(w/1.35)));steps=16;arcs=4;rad=max(.08,min(.145,w/1800))
    for ri in range(rows):
        x=cx-w*.46+w*.92*(ri+.5)/rows
        for side in (-1,1):
            start=len(v)
            for j in range(steps+1):
                y=cy+side*d*.475*j/steps;z=roof_z(x,y,cx,cy,w,d,eave,rise)+.12;eps=.16
                dx=(roof_z(x+eps,y,cx,cy,w,d,eave,rise)-roof_z(x-eps,y,cx,cy,w,d,eave,rise))/(2*eps)
                dy=(roof_z(x,y+eps,cx,cy,w,d,eave,rise)-roof_z(x,y-eps,cx,cy,w,d,eave,rise))/(2*eps)
                normal=Vector((-dx,-dy,1)).normalized();across=Vector((1,0,dx)).normalized();base=Vector((x,y,z))
                for a in range(arcs+1):
                    ang=math.pi*a/arcs;p=base+rad*math.cos(ang)*across+rad*math.sin(ang)*normal;v.append(tuple(p))
            for j in range(steps):
                for a in range(arcs):
                    k=start+j*(arcs+1)+a;f.append((k,k+1,k+arcs+2,k+arcs+1));fm.append(1 if (ri%11==0) else 0)
    coll=skin.users_collection[0]
    batch('V9_'+skin.name.replace('瓦基层','瓦垄加密版'),v,f,[ROOF,ROOF2],coll,code+'_DENSE_TILE_RIBS',fm)
    # Crosswise tile courses every ~3.5m so the roof reads as ceramic tile, not standing-seam metal.
    cv=[];cf=[];cm=[];spacing=max(2.5,min(4.2,d/24));nline=max(8,int(d*.475/spacing))
    nx=max(28,min(72,int(w/3.4)))
    for side in (-1,1):
        for q in range(1,nline+1):
            y=cy+side*d*.475*q/nline
            pts=[]
            for i in range(nx+1):
                x=cx-w*.49+w*.98*i/nx;pts.append((x,y,roof_z(x,y,cx,cy,w,d,eave,rise)+.28))
            for i in range(nx):beam(cv,cf,cm,pts[i],pts[i+1],.033,0,5)
    batch('V9_'+skin.name.replace('瓦基层','横向瓦当与瓦沟'),cv,cf,[ROOF2],coll,code+'_TRANSVERSE_TILE_COURSES',cm,
          'Fine transverse tile courses are artistic reconstruction for a readable game surface.')
    roof_detail_count+=1
print('V9_FINE_ROOF_SYSTEMS',roof_detail_count,flush=True)

# 2) Dense inset market streets: two orthogonal stall rings, kept outside the open axial walking lane.
market_coll=bpy.data.collections.get('V9B_东西市烟火与可通行集市_C游戏重建')
MARKETS=[('西市',-2400,-850,9101),('东市',2400,-850,9202)]
market_stats={}
for name,cx,cy,seed in MARKETS:
    rng=random.Random(seed);stalls=[]
    for sx in (-1,1):
        for sy in (-1,1):
            for off in (42,56,70,84):stalls.append((cx+sx*off,cy+sy*42,0 if sy<0 else math.pi))
            for off in (56,70,84):stalls.append((cx+sx*42,cy+sy*off,math.pi/2 if sx>0 else -math.pi/2))
    cloth_v=[[],[],[],[]];cloth_f=[[],[],[],[]];cloth_m=[[],[],[],[]]
    wv=[];wf=[];wm=[];gv=[[],[],[]];gf=[[],[],[]];gm=[[],[],[]];pv=[];pf=[];pm=[]
    for si,(sx,sy,yaw) in enumerate(stalls):
        cloth_i=(si+seed)%4;width=5.0;depth=3.45;zroof=4.72;gr=zroof-2.2
        k=len(cloth_v[cloth_i]);nx=4;ny=3
        for j in range(ny+1):
            ly=-depth/2+depth*j/ny
            for i in range(nx+1):
                lx=-width/2+width*i/nx;xx=math.cos(yaw)*lx-math.sin(yaw)*ly;yy=math.sin(yaw)*lx+math.cos(yaw)*ly
                cloth_v[cloth_i].append((sx+xx,sy+yy,zroof-.11*(1-(2*lx/width)**2)-.07*(1-(2*ly/depth)**2)))
        for j in range(ny):
            for i in range(nx):q=k+j*(nx+1)+i;cloth_f[cloth_i].append((q,q+1,q+nx+2,q+nx+1));cloth_m[cloth_i].append(0)
        # wood posts, rails, table, top display boards, tiny shop sign
        for lx in (-2.18,2.18):
            for ly in (-1.45,1.45):
                px=sx+math.cos(yaw)*lx-math.sin(yaw)*ly;py=sy+math.sin(yaw)*lx+math.cos(yaw)*ly
                cyl(wv,wf,wm,(px,py,3.45),.085,2.5,8,0)
        box(wv,wf,wm,(sx,sy,2.92),(4.25,1.65,.17),1,yaw)
        for lx in (-1.85,1.85):
            for ly in (-.67,.67):
                px=sx+math.cos(yaw)*lx-math.sin(yaw)*ly;py=sy+math.sin(yaw)*lx+math.cos(yaw)*ly
                box(wv,wf,wm,(px,py,2.58),(.14,.14,.72),0,yaw)
        box(wv,wf,wm,(sx,sy,4.42),(4.7,.12,.17),1,yaw)
        # hanging scalloped valance and swatches
        for j in range(7):
            lx=-2.1+j*.7;xx=sx+math.cos(yaw)*lx-math.sin(yaw)*(-1.62);yy=sy+math.sin(yaw)*lx+math.cos(yaw)*(-1.62)
            box(wv,wf,wm,(xx,yy,4.46),(.60,.11,.42),0,yaw)
        # glazed trade vessels and baskets/fruit, placed at table height
        for ix,mi in enumerate((0,1,2)):
            lx=(-1.25,0,.98)[ix];ly=rng.uniform(-.27,.27);px=sx+math.cos(yaw)*lx-math.sin(yaw)*ly;py=sy+math.sin(yaw)*lx+math.cos(yaw)*ly
            if ix==0:lathe(gv[0],gf[0],gm[0],(px,py,3.02),[(0,.28),(.20,.43),(.62,.48),(.92,.30),(1.08,.16)],0)
            elif ix==1:lathe(gv[1],gf[1],gm[1],(px,py,3.02),[(0,.32),(.20,.52),(.54,.55),(.82,.38),(1.0,.18)],0)
            else:
                for q in range(6):sphere(gv[2],gf[2],gm[2],(px+rng.uniform(-.35,.35),py+rng.uniform(-.27,.27),3.32+rng.uniform(0,.20)),(.20,.18,.18),q%3)
        # static vendor plus two visitors as replaceable scale placeholders
        for person_i in range(3):
            lx=rng.uniform(-2.5,2.5);ly=2.05+rng.uniform(-.45,.45);px=sx+math.cos(yaw)*lx-math.sin(yaw)*ly;py=sy+math.sin(yaw)*lx+math.cos(yaw)*ly
            robe=(si+person_i)%4
            lathe(pv,pf,pm,(px,py,2.2),[(0,.26),(.22,.34),(1.0,.27),(1.38,.18)],robe)
            sphere(pv,pf,pm,(px,py,3.75),(.21,.20,.24),4)
            cyl(pv,pf,pm,(px,py,3.94),.24,.12,8,robe)
            for ax in (-1,1):beam(pv,pf,pm,(px+ax*.21,py,3.38),(px+ax*.34,py-.07,3.06),.065,robe)
    for ci in range(4):batch('V9_'+name+f'_加密市肆棚幔{ci+1}',cloth_v[ci],cloth_f[ci],[CLOTH[ci]],market_coll,f'MKT-{name}-DENSE-AWNINGS-{ci}',cloth_m[ci])
    batch('V9_'+name+'_加密市肆棚架桌案木构',wv,wf,[WOOD,WOOD2],market_coll,f'MKT-{name}-DENSE-WOOD',wm)
    for i,mat in enumerate((CER,CER2,PROD[0])):batch('V9_'+name+f'_加密货品道具{i+1}',gv[i],gf[i],[mat] if i<2 else PROD,market_coll,f'MKT-{name}-DENSE-GOODS-{i}',gm[i])
    batch('V9_'+name+'_加密商贩与访客参照',pv,pf,[R1,R2,R3,R4,SKIN],market_coll,f'MKT-{name}-DENSE-PEOPLE',pm,
          'Static figures are scale placeholders; use animated NPC rigs in a game engine.')
    # Extra rows of trees on the outer market verge, not along the central crossing.
    market_stats[name]={'additional_stalls':len(stalls),'additional_static_figures':len(stalls)*3}
print('V9_MARKET_DENSE',market_stats,flush=True)

# Tune existing Qujiang water proxy only; do not change urban canals or documented routes.
pond=next((o for o in bpy.data.objects if o.name.startswith('S1002_曲江池水面_')),None)
if pond:
    for idx,slot in enumerate(pond.material_slots):
        if not slot.material:continue
        new=slot.material.copy();new.name='V9_曲江池深青波面电影材质';new.diffuse_color=(.018,.105,.125,1);new.use_nodes=True
        bs=next((n for n in new.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if bs:bs.inputs['Base Color'].default_value=(.018,.105,.125,1);bs.inputs['Roughness'].default_value=.20;bs.inputs['Metallic'].default_value=.10
        slot.material=new
# Hide elevated FONT annotations in cinematic renders (POI labels remain in the manifest and viewport collections).
font_count=0
for ob in bpy.data.objects:
    if ob.type=='FONT' and not ob.hide_render:ob.hide_render=True;ob['V9_RenderNote']='Map label retained in scene for editing; hidden only in cinematic stills';font_count+=1
print('V9_FONT_LABELS_HIDDEN',font_count,flush=True)

# Camera closer to the denser east-west market lanes; retain other validated cameras.
def aim(cam,target):cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects['V9_Camera_西市_烟火街巷'];loc=(-2395,-897,18);target=(-2400,-850,4);cam.location=loc;aim(cam,target);cam.data.lens=40;cam.data.dof.focus_object=None;cam.data.dof.focus_distance=(Vector(target)-Vector(loc)).length;cam.data.dof.aperture_fstop=6.3
# Update renderer stats and preserve separate full-world coordinates.
with open(MAN,encoding='utf-8') as f:manifest=json.load(f)
for name,_x,_y,_seed in MARKETS:
    s=manifest['content_additions']['market_stats'][name]
    s['stalls']+=market_stats[name]['additional_stalls'];s['figures']+=market_stats[name]['additional_static_figures']
manifest['content_additions']['dense_market_additions']=market_stats
manifest['content_additions']['fine_roof_systems']=roof_detail_count
manifest['content_additions']['floating_font_labels_hidden_in_renders']=font_count
scene.camera=bpy.data.objects['V9_Camera_长安全城_斜俯建立镜头'];scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=2200;scene.render.resolution_y=1375
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print('V9_DETAILED_BLEND_SAVED',BLEND,os.path.getsize(BLEND),flush=True)

# Cycle proof renders (all text labels are excluded; map topology remains).
renders=[('city','V9_Camera_长安全城_斜俯建立镜头','tang_changan_v9_city_cinematic_raw.png',2200,1375,36),('taiji','V9_Camera_太极宫_人眼中轴','tang_changan_v9_taiji_cinematic_raw.png',2560,1072,64),('daming','V9_Camera_大明宫_含元殿龙尾道人眼镜头','tang_changan_v9_daming_cinematic_raw.png',2560,1072,64),('market','V9_Camera_西市_烟火街巷','tang_changan_v9_west_market_cinematic_raw.png',1920,1080,64),('pagoda','V9_Camera_大雁塔_寺院入口仰视','tang_changan_v9_pagoda_cinematic_raw.png',1920,1080,64),('courtyard','V9_Camera_坊内院落_日常近景','tang_changan_v9_courtyard_cinematic_raw.png',1920,1080,56),('qujiang','V9_Camera_曲江池_水岸暮色','tang_changan_v9_qujiang_cinematic_raw.png',1920,1080,56)]
scene.render.engine='CYCLES';scene.cycles.use_denoising=True;scene.render.use_persistent_data=True;scene.render.threads_mode='FIXED';scene.render.threads=8
for key,camera,file,w,h,samples in renders:
    scene.camera=bpy.data.objects[camera];scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.resolution_percentage=100;scene.cycles.samples=samples;scene.render.filepath=os.path.join(R,file)
    print('V9_POLISH_RENDER_START',key,flush=True);bpy.ops.render.render(write_still=True);print('V9_POLISH_RENDER_DONE',key,os.path.getsize(scene.render.filepath),flush=True)
scene.camera=bpy.data.objects['V9_Camera_长安全城_斜俯建立镜头'];scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=2200;scene.render.resolution_y=1375;scene.render.filepath=R+'/tang_changan_v9_city_cinematic_raw.png'
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print('V9_DETAIL_RENDERS_DONE',flush=True)

# Re-export consolidated GLB with the denser geometry and corrected pond shader.
meshes=[o for o in scene.objects if o.type=='MESH' and not o.hide_render]
bpy.ops.object.select_all(action='DESELECT')
for o in meshes:o.select_set(True)
if not meshes:raise RuntimeError('No V9 export meshes')
bpy.context.view_layer.objects.active=meshes[0]
tmp=GLB+'.tmp'
print('V9_POLISH_FULL_GLB_START',len(meshes),flush=True)
bpy.ops.export_scene.gltf(filepath=tmp,export_format='GLB',use_selection=True,export_cameras=False,export_lights=False,export_extras=True,
 export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,export_draco_position_quantization=16,
 export_draco_normal_quantization=10,export_draco_texcoord_quantization=12,export_draco_color_quantization=8,export_draco_generic_quantization=12)
if not os.path.exists(tmp) or os.path.getsize(tmp)<1024*1024:raise RuntimeError('Bad V9 full GLB')
os.replace(tmp,GLB);print('V9_POLISH_FULL_GLB_DONE',os.path.getsize(GLB),flush=True)

# Clip large objects to each real tile; regular-scale objects are owned by bounds center.
def get_bounds(ob):
    pts=[ob.matrix_world@Vector(c) for c in ob.bound_box]
    return (min(p.x for p in pts),max(p.x for p in pts),min(p.y for p in pts),max(p.y for p in pts))
def clip_plane(poly,axis,bound,less):
    if not poly:return []
    out=[]
    for i in range(len(poly)):
        a=poly[i-1];b=poly[i]
        ia=a[axis]<=bound+1e-6 if less else a[axis]>=bound-1e-6
        ib=b[axis]<=bound+1e-6 if less else b[axis]>=bound-1e-6
        if ia and ib:out.append(b)
        elif ia!=ib:
            den=b[axis]-a[axis]
            if abs(den)>1e-9:
                t=(bound-a[axis])/den;out.append(tuple(a[k]+t*(b[k]-a[k]) for k in range(3)))
            if ib:out.append(b)
    return out
def clip_to(poly,b):
    for axis,val,less in ((0,b['min_x'],False),(0,b['max_x'],True),(1,b['min_y'],False),(1,b['max_y'],True)):poly=clip_plane(poly,axis,val,less)
    return poly
def make_clip(ob,tileid,b,coll):
    src=ob.data
    if not src or not src.polygons:return None
    src.calc_loop_triangles();v=[];f=[];mis=[];mw=ob.matrix_world
    for tri in src.loop_triangles:
        p=clip_to([tuple(mw@src.vertices[i].co) for i in tri.vertices],b)
        if len(p)<3:continue
        mi=src.polygons[tri.polygon_index].material_index
        for i in range(1,len(p)-1):k=len(v);v.extend((p[0],p[i],p[i+1]));f.append((k,k+1,k+2));mis.append(mi)
    if not f:return None
    me=bpy.data.meshes.new('V9_TILECLIP_'+tileid+'_'+ob.name[:44]);me.from_pydata(v,[],f)
    source_mats=list(src.materials) or [None]
    for mat in source_mats:me.materials.append(mat)
    me.update()
    for p,mi in zip(me.polygons,mis):p.material_index=max(0,min(len(source_mats)-1,mi))
    new=bpy.data.objects.new('V9_TILECLIP_'+tileid+'_'+ob.name[:50],me);coll.objects.link(new);new['GameID']=str(ob.get('GameID',ob.name))+'_CLIPPED_'+tileid
    return new

with open(MAN,encoding='utf-8') as f:manifest=json.load(f)
bounds_cache={o.name:get_bounds(o) for o in meshes}
records=[]
for tile in manifest['tiles']:
    tid=tile['tile_id'];b=tile['bounds_m'];chosen=[];clipped=[]
    tempcol=bpy.data.collections.new('TEMP_EXPORT_'+tid);scene.collection.children.link(tempcol)
    for ob in meshes:
        x0,x1,y0,y1=bounds_cache[ob.name]
        if x1<b['min_x'] or x0>b['max_x'] or y1<b['min_y'] or y0>b['max_y']:continue
        crosses=x0<b['min_x']-1e-5 or x1>b['max_x']+1e-5 or y0<b['min_y']-1e-5 or y1>b['max_y']+1e-5
        if crosses and max(x1-x0,y1-y0)>80:
            q=make_clip(ob,tid,b,tempcol)
            if q:clipped.append(q)
        else:
            cx=(x0+x1)*.5;cy=(y0+y1)*.5
            if b['min_x']<=cx<=b['max_x'] and b['min_y']<=cy<=b['max_y']:chosen.append(ob)
    bpy.ops.object.select_all(action='DESELECT')
    for o in chosen:o.select_set(True)
    for o in clipped:o.select_set(True)
    sel=chosen+clipped
    if not sel:raise RuntimeError('Empty tile: '+tid)
    bpy.context.view_layer.objects.active=sel[0]
    out=os.path.join(TILES,tid+'.glb');print('V9_POLISH_TILE_START',tid,'base',len(chosen),'clip',len(clipped),flush=True)
    bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',use_selection=True,export_cameras=False,export_lights=False,export_extras=True,
      export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,export_draco_position_quantization=16,
      export_draco_normal_quantization=10,export_draco_texcoord_quantization=12,export_draco_color_quantization=8,export_draco_generic_quantization=12)
    if not os.path.exists(out) or os.path.getsize(out)<1024:raise RuntimeError('Tile export error '+tid)
    tile['mesh_object_count']=len(sel);tile['clipped_large_mesh_count']=len(clipped);tile['glb_bytes']=os.path.getsize(out)
    records.append({'tile_id':tid,'path':os.path.join(R,tile['glb_path']),'bytes':os.path.getsize(out),'objects':len(sel),'clipped':len(clipped)})
    bpy.ops.object.select_all(action='DESELECT')
    for o in clipped:
        me=o.data;bpy.data.objects.remove(o,do_unlink=True)
        if me and me.users==0:bpy.data.meshes.remove(me)
    bpy.data.collections.remove(tempcol);gc.collect();print('V9_POLISH_TILE_DONE',tid,flush=True)
with zipfile.ZipFile(ZIP,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as zf:
    for t in manifest['tiles']:
        p=os.path.join(R,t['glb_path']);zf.write(p,arcname=t['glb_path'])
manifest['world']['actual_glb_tile_count']=len(records);manifest['world']['macro_streaming_tiles']=len(records)
manifest['content_additions']['new_streaming_tiles']=len(records);manifest['content_additions']['tile_files']=records
manifest['content_additions']['combined_glb_bytes']=os.path.getsize(GLB);manifest['content_additions']['tile_archive_bytes']=os.path.getsize(ZIP)
manifest['tile_export_policy']='12 non-empty Draco-compressed spatial GLBs: nine city blocks plus three contiguous slices for the northeastern Daming Palace extension. Long meshes are triangle-clipped at tile bounds; small objects are center-owned. Keep adjacent tiles loaded and verify edge continuity in the target engine.'
manifest['project_files']['combined_glb']=GLB;manifest['project_files']['tiles_archive']=ZIP
with open(MAN,'w',encoding='utf-8') as f:json.dump(manifest,f,ensure_ascii=False,indent=2)
# Final save keeps the world camera, interactive Eevee viewport, revised render cameras and font annotations hidden only in render.
scene.camera=bpy.data.objects['V9_Camera_长安全城_斜俯建立镜头'];scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=2200;scene.render.resolution_y=1375
bpy.ops.object.select_all(action='DESELECT');bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print('V9_POLISH_COMPLETE',json.dumps({'blend_bytes':os.path.getsize(BLEND),'glb_bytes':os.path.getsize(GLB),'tiles':len(records),'tile_zip_bytes':os.path.getsize(ZIP),'market':market_stats,'fine_roofs':roof_detail_count},ensure_ascii=False),flush=True)
